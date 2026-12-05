"""Camera messages: Frigate's events, read by the BRAM Server, weighed against the rest of the
home here. Fixed rules and fixed words, no model; all off by default.

The picture in a message comes from the Frigate integration when it is installed. BRAM adds no
camera entities of its own.
"""
from __future__ import annotations

import logging
import re
from collections.abc import Callable
from typing import Any
from urllib.parse import quote

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import CONF_PHONES, DOMAIN
from .home_alerts import Quiet, within
from .incidents import Incidents
from .names import name_of
from .notifier import notify
from .teller import EACH_TIME, Teller

_LOGGER = logging.getLogger(__name__)
RULES = ("camera_away", "camera_door", "camera_night", "camera_stranger", "camera_package",
         "camera_car", "camera_anyone", "camera_private", "camera_crying")
# Newer kinds are on with Camera messages for those who turned it on before they came: the
# purpose chosen for each camera on BRAM's page still decides which it sends.
LATER = {"camera_anyone": "camera_away", "camera_private": "camera_away",
         "camera_crying": "camera_away"}
SAID = {"camera_away": "a person while everyone is away", "camera_door": "a person at an open "
        "or unlocked door", "camera_night": "a person at night", "camera_stranger": "a person "
        "Frigate does not know", "camera_package": "a package", "camera_car": "a car",
        "camera_anyone": "anyone, any time", "camera_private": "a person Frigate does not "
        "know, any time, at once", "camera_crying": "crying"}


def describe_setup(setup: dict) -> str:
    """A camera's setup in words, for Home Assistant's log and its settings."""
    rules = list(RULES) if setup.get("rules") is None else setup["rules"]
    return "; ".join([
        "messages: " + ("none" if not rules else ", ".join(SAID[r] for r in rules)
                        if len(rules) < len(RULES) else "all you turned on"),
        "zones: " + (", ".join(setup.get("zones") or []) or "the whole picture"),
        "doors: " + (", ".join(setup.get("doors") or []) or "none")])
# A person while everyone is away, at an open or unlocked door, or at night; or what the
# model says looks like a break-in (alarm).
URGENT = ("camera_away", "camera_door", "camera_night", "camera_alarm", "camera_anyone",
          "camera_private", "camera_crying")
SOUNDS = ("crying",)  # heard, not seen: nothing for the model to look at
OPEN = {"on": "open", "open": "open", "opening": "opening", "unlocked": "unlocked",
        "unlocking": "unlocking"}
DEFAULT_REPEAT = 30  # minutes before the same thing on the same camera is news again
ACROSS = 120  # seconds: one person walking past several cameras is one message
TOO_OLD = 600  # an event this old when BRAM first hears of it is not news
STAY = 30  # seconds a car must stay: one driving past is gone sooner
# A camera that moves, or Frigate losing a parked car, makes the same car a new event. After
# one is told, another car on that camera within this long is most likely the same one.
CAR_AGAIN = 6 * 3600
JUDGE_WAIT = 45  # seconds a routine message waits for the model's words, at most
LOOK_WAIT = 20  # seconds an urgent one waits for the model's look, at most (C6)
DAILY = 30
DAY = 86400
MUTE = "BRAM_CAMERA_"
NOT_NEWS = "BRAM_CAMNEWS_"  # older phones' button; now it answers Does it matter: no
MATTERS = "BRAM_CAMYES_"  # Does it matter: yes
PROXY = "/api/frigate/notifications/{id}/{kind}.jpg"


def picture(hass: HomeAssistant, event: dict) -> str | None:
    """Frigate's own picture for a phone message, if its integration is installed: the
    snapshot, or the thumbnail when snapshots are off in Frigate."""
    if "frigate" not in hass.config.components:
        return None
    return PROXY.format(id=quote(event["id"], safe=""),
                        kind="snapshot" if event["picture"] else "thumbnail")


def place(camera: str) -> str:
    """A camera's name as said in a sentence: RoofCamera and roof_camera are roof camera."""
    return " ".join(re.sub(r"([a-z])([A-Z])", r"\1 \2", camera).replace("_", " ")
                    .replace("-", " ").split()).lower()


class CameraWatch:
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry,
                 away: Callable[[], bool], night: Callable[[], bool],
                 note: Callable[..., None] = lambda *a: None,
                 teller: Teller | None = None,
                 latest: Callable[[str], dict | None] = lambda camera: None,
                 not_news: Callable[..., bool] = lambda camera, event_id, matters: False,
                 decided: Callable[..., Any] = lambda camera, event_id, sent, why: None,
                 incidents: Incidents | None = None) -> None:
        self._incidents = incidents
        self._not_news = not_news  # tells the server, which keeps the list (BRAM's page)
        self._decided = decided  # what was done with each event, and why, for BRAM's page
        # Events waiting for the model's look, so a newer one on a busy camera never loses one.
        self._pending: dict[str, dict] = {}
        self._sent_events: dict[str, tuple[str, str, tuple[str, ...]]] = {}
        self._latest = latest  # the camera's newest event, to look again at a car
        self._waiting: list[Callable[[], None]] = []
        self._hass, self._away, self._night, self._note = hass, away, night, note
        self._teller = teller or Teller(hass, entry)
        options = entry.options
        self._on = {r for r in RULES if options.get(r, options.get(LATER.get(r, r)))}
        # For each camera: the doors it looks at, the Frigate zones that count, and its rules.
        self._setup: dict[str, dict] = dict(options.get("camera_setup", {}))
        # Set on BRAM's page, once the server sends it. It can only narrow what is turned on
        # here, and every change is written to Home Assistant's log (A10).
        self._from_page: dict[str, dict] | None = None
        # Said on BRAM's page to be not news: (camera, kind of thing, zones).
        self.quiet: list[tuple[str, str, tuple[str, ...]]] = []
        # Cameras whose routine messages wait for the owner's model to say whether they
        # match what the owner said doesn't matter (C6). Never the urgent ones.
        self.judged: set[str] = set()
        self._judging: set[str] = set()
        self._repeat = int(options.get("camera_repeat", DEFAULT_REPEAT)) * 60
        self._phones: list[str] = options.get(CONF_PHONES, [])
        self._quiet = Quiet(hass, options)
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}.cameras")
        self._seen: dict[str, float] = {}  # event id: when it was weighed
        self._last: dict[str, float] = {}  # camera:what, and what alone: when it was told
        self._muted: list[str] = []
        self._sent: list[float] = []

    async def start(self) -> Callable[[], None]:
        saved = await self._store.async_load() or {}
        self._muted = saved.get("muted", [])
        self._last = saved.get("last", {})
        stop = self._hass.bus.async_listen("mobile_app_notification_action", self.answered)

        @callback
        def stop_all() -> None:
            stop()
            self.stop()
        return stop_all

    @callback
    def answered(self, event: Event) -> None:
        action = event.data.get("action")
        if isinstance(action, str) and action.startswith((NOT_NEWS, MATTERS)):
            # Does it matter? The answer teaches the model; it holds nothing back (C6).
            matters = action.startswith(MATTERS)
            event_id = action[len(MATTERS if matters else NOT_NEWS):]
            told = self._sent_events.pop(event_id, None)
            if told is not None:
                self._not_news(told[0], event_id, matters)
                self._note(f"cameras:{told[0]}:{told[1]}", "held" if not matters else "acked",
                           "From a phone: " + ("it matters" if matters else
                                               "it does not matter"), "cameras", "low")
            return
        if isinstance(action, str) and action.startswith(MUTE):
            key = action[len(MUTE):]
            if key.count(":") == 1 and key not in self._muted:
                self._muted.append(key)
                self._note(f"cameras:{key}", "stopped", "Stopped from a phone", "cameras", "low")
                self._save()

    @callback
    def allow_all(self) -> None:
        self._muted = []
        self._save()

    def _open_door(self, doors: list[str]) -> str | None:
        """The first linked door or lock that is open or unlocked, in words. Unknown is never
        open (B2): it is not a reason to say a door is open."""
        for entity_id in doors:
            state = self._hass.states.get(entity_id)
            if state is not None and state.state in OPEN:
                return f"{name_of(self._hass, entity_id)} is {OPEN[state.state]}"
        return None

    def setup(self, camera: str) -> dict:
        """This camera's doors, zones, and messages: from BRAM's page, or as set here before."""
        if self._from_page is not None and camera in self._from_page:
            return self._from_page[camera]
        return self._setup.get(camera, {})

    def from_page(self, found: dict[str, dict], shared: list[str]) -> None:
        """The setups from BRAM's page. Only shared doors count. Each change is logged."""
        found = {c: {**s, "doors": [d for d in s["doors"] if d in shared]}
                 for c, s in found.items()}
        before = self._from_page or {}
        for camera in sorted(found.keys() | before.keys()):
            if found.get(camera) != before.get(camera) and camera in found:
                # Home Assistant's log, not an event: nothing here may set anything off (A1).
                _LOGGER.warning("BRAM's page set %s: %s", place(camera),
                                describe_setup(found[camera]))
        self._from_page = found

    def _rule(self, event: dict) -> tuple[str, str] | None:
        """Which rule this event meets, and what to say. The most urgent first."""
        setup = self.setup(event["camera"])
        rules = setup.get("rules")
        # A camera with no purpose chosen sends the kinds every camera had before purposes.
        on = self._on & set(RULES[:6] if rules is None else rules)
        zones = set(setup.get("zones") or [])
        if zones and not zones & set(event["zones"]):
            return None  # not in a zone that counts, such as the sidewalk
        camera, label, who = place(event["camera"]), event["label"], event["who"]
        if label == "person":
            someone = who or "Someone"
            if "camera_away" in on and self._away():
                return "camera_away", f"{someone} at {camera}, and everyone I track is away."
            if "camera_door" in on and (door := self._open_door(setup.get("doors", []))):
                return "camera_door", f"{someone} at {camera}, and {door}."
            if "camera_night" in on and self._night():
                return "camera_night", f"{someone} at {camera}, and it's night."
            if "camera_anyone" in on:
                return "camera_anyone", f"{someone} at {camera}."
            if "camera_private" in on and not who:
                return "camera_private", (f"A person Frigate does not know at {camera}, where "
                                          "no one should be.")
            if "camera_stranger" in on and not who:
                return "camera_stranger", f"A person Frigate does not know at {camera}."
        if label == "package" and "camera_package" in on:
            return "camera_package", f"A package at {camera}."
        if label == "car" and "camera_car" in on:
            return "camera_car", f"A car at {camera}."
        if label in SOUNDS and "camera_crying" in on:
            return "camera_crying", f"Crying at {camera}."
        return None

    async def weigh(self, camera: str, event: dict) -> None:
        """Called for each event the server passes on, new or changed."""
        now = dt_util.utcnow().timestamp()
        self._seen = {k: v for k, v in self._seen.items() if now - v < DAY}
        self._pending = {k: v for k, v in self._pending.items() if now - v["start"] < DAY}
        if event["id"] in self._seen:
            return
        if now - event["start"] > TOO_OLD:
            self._decided(camera, event["id"], False, "Too old to be news when BRAM heard of it")
            return
        if (camera, event["label"], tuple(sorted(event["zones"]))) in self.quiet:
            self._decided(camera, event["id"], False, "You said this is not news")
            return  # the owner said this is not news
        found = self._rule({**event, "camera": camera})
        if found is None:
            # Not yet: Frigate may still name the person or add a zone. Shown as held for now.
            name = place(camera)
            self._decided(camera, event["id"], False, f"Not something the {name}"
                          f"{'' if name.endswith('camera') else ' camera'} tells you about")
            return
        if found[0] == "camera_car":
            lasted = (event["end"] or now) - event["start"]
            if lasted < STAY:
                if event["end"] is None:  # still there: look again once it has stayed
                    self._pending[event["id"]] = event
                    self._later(camera, event["id"], STAY - lasted)
                    return
                self._decided(camera, event["id"], False, "A car driving past")
                return  # gone already: it drove past
        rule, text = found
        label = event["label"]
        if camera in self.judged and not event.get("description") and label not in SOUNDS:
            # Wait for the model's look, but not for long; urgent ones for less (C6).
            wait = LOOK_WAIT if rule in URGENT else JUDGE_WAIT
            self._pending[event["id"]] = event
            if event["id"] not in self._judging:
                self._judging.add(event["id"])
                self._later(camera, event["id"], wait)
                return
            if now - event["start"] < wait:
                return
        self._judging.discard(event["id"])
        self._pending.pop(event["id"], None)
        # What the model saw. Only a sure answer changes anything; none, and it goes as before.
        seen = event.get("seen") if isinstance(event.get("seen"), dict) else {}
        alarm = seen.get("urgent") is True
        # Only a clear picture can show that no one is there.
        if not alarm and seen.get("clear") is True and (
                event["label"] == "person" and seen.get("person") is False
                or event["label"] == "car" and seen.get("vehicle") is False):
            self._seen[event["id"]] = now
            thing = "no person" if event["label"] == "person" else "no vehicle"
            self._note(f"cameras:{camera}:{event['label']}", "held", f"Your model saw {thing}: "
                       f"{event.get('description', '')}", "cameras", "low")
            self._decided(camera, event["id"], False, f"Your model saw {thing}")
            return
        if seen.get("package") is True and event["label"] != "package":
            parcel = self._rule({**event, "label": "package", "camera": camera})
            if parcel is not None and rule not in URGENT:
                event, (rule, text) = {**event, "label": "package"}, parcel
        if alarm:
            rule, text = "camera_alarm", f"{text} Your model says it looks urgent."
        self._seen[event["id"]] = now
        what_key = f"{camera}:{'person' if event['label'] == 'person' else event['label']}"
        if rule not in URGENT and event.get("not_news"):
            self._note(f"cameras:{what_key}", "held", "Your model says this matches what you "
                       f"said doesn't matter: {event['description']}", "cameras", "low")
            self._decided(camera, event["id"], False, "Your model says it doesn't matter")
            return
        what = "person" if event["label"] == "person" else event["label"]
        key, across = f"{camera}:{what}", f"*:{what}"
        if key in self._muted:
            self._decided(camera, event["id"], False, "You pressed Stop these for this camera")
            return
        if not self._phones:
            self._decided(camera, event["id"], False, "No phone is chosen for messages")
            return
        # The same thing on the same camera, or the same moment on several cameras, once.
        if now - self._last.get(key, 0) < self._repeat:
            self._decided(camera, event["id"], False, "Already told about this camera a few "
                          "minutes ago")
            return
        if now - self._last.get(across, 0) < ACROSS:
            self._decided(camera, event["id"], False, "Already told from another camera")
            return
        if rule == "camera_car" and now - self._last.get(key, 0) < CAR_AGAIN:
            self._note(f"cameras:{key}", "held", f"Likely the same car, still there: one was "
                       f"told at {camera} in the last 6 hours", "cameras", "low")
            self._decided(camera, event["id"], False, "Likely the same car, still parked")
            return
        if within(self._quiet, dt_util.now().time()) and rule not in URGENT:
            self._note(f"cameras:{key}", "held", f"Quiet hours: {text}", "cameras", "low")
            self._decided(camera, event["id"], False, "Quiet hours")
            return
        if rule not in URGENT and not self._teller.allow(
                f"camera:{key}", text, EACH_TIME, finding=f"cameras:{key}", source="cameras"):
            self._decided(camera, event["id"], False, "You asked for these less often")
            return
        self._sent = [t for t in self._sent if now - t < DAY]
        if len(self._sent) >= DAILY:
            self._decided(camera, event["id"], False, f"{DAILY} camera messages today already")
            return
        said = text  # what is shown on BRAM's page as why it was sent
        if event["zones"]:
            text += f" In {', '.join(z.replace('_', ' ') for z in event['zones'])}."
        if event.get("description"):  # the model's words; urgent ones never wait (C6)
            text += f" {event['description']}"
        image = picture(self._hass, event)
        if image is None:
            text += " (No picture: add the Frigate integration to Home Assistant.)"
        actions = [{"action": MUTE + key, "title": "Stop these"}]
        self._note(f"cameras:{key}", "open", text, "cameras",
                   "medium" if rule in URGENT else "low")
        # Does it matter? Asked on the phone too; the answer teaches BRAM's model. Android
        # shows three buttons, so Less often is offered on BRAM's page, not here.
        buttons = [{"action": MATTERS + event["id"], "title": "It matters"},
                   {"action": NOT_NEWS + event["id"], "title": "Doesn't matter"}, *actions]
        title, tag, finding, joined = "BRAM camera", f"bram_camera_{what}", f"cameras:{key}", None
        if self._incidents is not None and rule in URGENT:
            # Part of what is happening now, such as a door unlocked a minute ago: one story.
            joined = self._incidents.join(said, now)
            tag = joined.tag
            if joined.title is not None:
                title, text, buttons, finding = joined.title, joined.text, [], joined.finding
        # Claimed before sending, so two events at the same moment are one message.
        before = {k: self._last[k] for k in (key, across) if k in self._last}
        self._last[key] = self._last[across] = now
        if await notify(self._hass, self._phones, title, text, tag,
                        safety=False, actions=buttons, finding=finding, image=image):
            if joined is not None:
                self._incidents.sent(joined)
            self._sent_events[event["id"]] = (camera, event["label"],
                                              tuple(sorted(event["zones"])))
            while len(self._sent_events) > 100:
                self._sent_events.pop(next(iter(self._sent_events)))
            self._sent.append(now)
            self._note(f"cameras:{key}", "sent", f"Phone: {text}", "cameras", "low")
            self._decided(camera, event["id"], True, said)
            self._teller.offer(f"cameras:{key}", actions, "cameras", text)
            if rule not in URGENT:
                self._teller.told(f"camera:{key}", text)
            self._save()
        else:
            for k in (key, across):  # not sent, so the next one may try
                if k in before:
                    self._last[k] = before[k]
                else:
                    self._last.pop(k, None)
            self._note(f"cameras:{key}", "not sent", "No phone accepted it", "cameras", "low")
            self._decided(camera, event["id"], False, "No phone accepted it")
        self._note(f"cameras:{key}", "closed", "Over", "cameras", "low")

    @callback
    def _later(self, camera: str, event_id: str, wait: float) -> None:
        @callback
        def again() -> None:
            latest = self._latest(camera)
            if latest is None or latest["id"] != event_id:
                latest = self._pending.get(event_id)  # a newer one came on this camera
            if latest is not None:
                self._hass.async_create_task(self.weigh(camera, latest), "bram camera")

        # A plain timer on the event loop; nothing here can call a service (A1).
        self._waiting.append(self._hass.loop.call_later(wait + 1, again).cancel)

    @callback
    def stop(self) -> None:
        for cancel in self._waiting:
            cancel()
        self._waiting.clear()

    @callback
    def _save(self) -> None:
        self._store.async_delay_save(lambda: {"muted": self._muted, "last": self._last}, 1)
