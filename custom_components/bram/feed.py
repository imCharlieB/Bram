"""Read-only feed of the entities the owner chose."""
from __future__ import annotations

import asyncio
import json
import logging
import re
import secrets
from collections.abc import Callable, Iterable
from typing import Any

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, State, callback
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_state_change_event

from . import cameras, cooking, gate
from .client import connect
from .const import CONF_FINGERPRINT, CONF_PHONES, CONF_ROOMS, DOMAIN, MOODS
from .details import WITH_PARTS, detail, room_sensors, siblings
from .names import entity_name
from .notifier import set_address
from .oven import Oven
from .queries import answer
from .shared import shared

_LOGGER = logging.getLogger(__name__)
HEARTBEAT = 30
ANSWER_TIMEOUT = 60
_VERSION = re.compile(r"\d{1,4}\.\d{1,4}\.\d{1,4}")
RETRY_MAX = 300
QUEUE_SIZE = 1000

_BINARY = {"moisture": "leak", "smoke": "smoke", "carbon_monoxide": "co", "gas": "gas",
           "heat": "heat", "safety": "hazard", "tamper": "hazard",
           "door": "opening", "window": "opening",
           "opening": "opening", "garage_door": "opening",
           "motion": "motion", "occupancy": "motion", "presence": "motion", "moving": "motion"}
_APPLIANCES = ("water_heater", "vacuum", "lawn_mower", "humidifier")
_OTHER = ("sensor", "weather", "alarm_control_panel", "siren", "input_boolean", "input_select",
          "update", "sun")
_COVER = {"door", "garage", "gate", "window"}


def kind_of(entity_id: str, device_class: str | None) -> str | None:
    """The kind BRAM understands, or None."""
    if entity_id in cooking.ENTITIES:
        return "cooking"  # a burner's hot surface is not a fire alarm, nor the oven a room
    domain = entity_id.split(".", 1)[0]
    if domain in ("person", "lock", "light", "switch", "fan", "climate"):
        return domain
    if domain == "media_player":
        return "media"
    if domain == "assist_satellite":
        return "satellite"
    if domain == "valve":
        return "valve"
    if domain in _APPLIANCES:
        return "appliance"
    if domain == "sensor" and device_class in ("temperature", "humidity"):
        return device_class
    if domain in _OTHER:
        return "other"
    if domain == "binary_sensor":
        return _BINARY.get(device_class or "", "other")
    if domain == "cover" and device_class in _COVER:
        return "opening"
    return None


def network(raw: object) -> dict[str, str] | None:
    """The router's devices from the server: a key and a name each. Data, nothing more."""
    if not isinstance(raw, list) or len(raw) > 2000:
        return None
    found = {}
    for item in raw:
        if (not isinstance(item, dict) or item.keys() != {"key", "name", "where"}
                or not all(isinstance(v, str) and len(v) <= 80 for v in item.values())
                or not item["key"].startswith("router:")):
            return None
        name = " ".join("".join(c if c.isprintable() else " " for c in item["name"]).split())
        where = " ".join(item["where"].split())
        found[item["key"]] = f"{name} on {where}" if where else name
    return found


def _key(version: str) -> tuple[int, ...]:
    return tuple(int(n) for n in re.findall(r"\d+", version))


def say(state: State) -> str:
    """The state, with the numbers that matter for thermostats and readings."""
    if state.state in ("unavailable", "unknown"):
        return state.state
    if state.entity_id.startswith("climate."):
        parts = [state.state]
        for key, word in (("current_temperature", "now"), ("temperature", "set to")):
            if isinstance(value := state.attributes.get(key), (int, float)):
                parts.append(f"{word} {value:g}")
        return ", ".join(parts)
    if state.entity_id.startswith("water_heater."):
        temperature = state.attributes.get("temperature")
        return (f"{state.state}, set to {temperature:g}" if isinstance(temperature, (int, float))
                else state.state)[:60]
    if state.entity_id.startswith(("sensor.", "weather.")):
        return f"{state.state} {state.attributes.get('unit_of_measurement') or ''}".strip()[:60]
    return state.state[:60]


class Feed:
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self._hass = hass
        self._entry = entry
        self._entities: list[str] = shared(hass, entry.options)
        # The only path to an action (A1), with its own checks; off until the owner says.
        self.gate = gate.Gate(hass, entry.options)
        self.gate.changed = self.send_control
        self._acting: set[asyncio.Task] = set()
        # The oven, only by a tap on the owner's phone (A16): its own checks, in oven.py.
        self.oven = Oven(hass, list(entry.options.get(CONF_PHONES, [])),
                         lambda: self._entities,
                         lambda: self.rules is not None and self.rules.someone_home(),
                         lambda: self.gate.stage == "lights" and self.gate.switch, self.note)
        # The bedtime helper chosen under People and times: its on and off, for Learning. It
        # is always sent as the bedtime helper, even when it is also shared.
        self._asleep: list[str] = list(entry.options.get("asleep", []))
        self._kinds: dict[str, str] = {}
        self._rooms: dict[str, str] = entry.options.get(CONF_ROOMS, {})
        self._listeners: list[Callable[[], None]] = []
        self.version: str | None = None
        self.alerts: Any = None  # set during setup
        self.rules: Any = None
        self.learner: Any = None
        self.suggestions: Any = None
        self.outbox: Any = None
        self.problems: Any = None
        self.printers: Any = None
        self.teller: Any = None
        self.camera_watch: Any = None
        self.checks: Any = None
        self.thoughts: Any = None
        self.asked: Any = None  # the owner's reminders and watches, sent to the phones
        self._queue: asyncio.Queue[dict] | None = None
        self._queries: set[asyncio.Task] = set()
        self._asked: dict[str, asyncio.Future[str]] = {}
        self.connected = False
        self.beliefs: dict[str, str] = {}
        self.server_version: str | None = None
        self.mood: str | None = None
        # Cameras the server watches for this home, and each one's latest event (E2).
        self.camera_names: list[str] = []
        self.camera_events: dict[str, dict] = {}
        self.camera_history: dict[str, list[dict]] = {}  # newest first, for the camera card
        self.camera_zones: dict[str, list[str]] = {}  # from Frigate, for the settings
        # Every device the router sees, read by the server, for the security check.
        self.network: dict[str, str] | None = None
        self.router: dict[str, Any] = {"update": False, "version": ""}

    @property
    def entities(self) -> list[str]:
        return self._entities

    def kind(self, entity_id: str) -> str | None:
        return self._kinds.get(entity_id)

    @callback
    def listen(self, listener: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    @callback
    def _notify(self) -> None:
        for listener in list(self._listeners):
            listener()

    @callback
    def send(self, message: dict) -> bool:
        """Queue a message for the server. False if it cannot be sent now."""
        if self._queue is None:
            return False
        try:
            self._queue.put_nowait(message)
        except asyncio.QueueFull:
            return False
        return True

    @callback
    def note(self, key: str, what: str, text: str, source: str, severity: str = "low") -> None:
        """For the server's record. Never needed for an alert to work."""
        if self.outbox is not None:
            self.outbox.note(key, what, text, source, severity)

    @callback
    def act(self, action: str) -> None:
        """A Stop these or Less often, handled as the phone button that was offered."""
        pressed = Event("mobile_app_notification_action", {"action": action})
        for part in (self.alerts, self.rules, self.problems, self.printers, self.teller,
                     self.camera_watch):
            if part is not None:
                part.answered(pressed)

    @callback
    def offer(self, key: str, actions: list[dict[str, str]], source: str,
              text: str = "") -> None:
        """Buttons a phone was given, with the words it was told, so BRAM's page can offer
        the same ones."""
        if self.outbox is not None:
            self.outbox.offer(key, actions, source, text)

    @callback
    def send_printers(self, items: list[dict]) -> bool:
        if not self.connected or self.server_version is None or _key(
                self.server_version) < (0, 27):
            return False
        return self.send({"type": "printers", "items": items[:20]})

    @callback
    def send_printer_look(self, request: dict) -> bool:
        """A print's picture for the owner's model (servers from 0.100). Not kept here."""
        if not self.connected or self.server_version is None or _key(
                self.server_version) < (0, 100):
            return False
        return self.send(request)

    @callback
    def send_watching(self, items: list[dict]) -> bool:
        """What is counting down. Display only."""
        if not self.connected or self.server_version is None or _key(
                self.server_version) < (0, 31):
            return False
        mine = list(items)
        if self.printers is not None:
            mine += self.printers.pending()
        return self.send({"type": "watching", "items": mine[:30]})

    @callback
    def takes_notes(self) -> bool:
        return (self.connected and self.server_version is not None
                and _key(self.server_version) >= (0, 24))

    @callback
    def camera_not_news(self, camera: str, event_id: str, matters: bool = False) -> bool:
        """Does it matter, answered on a phone: the server keeps it to teach the model."""
        if not self.connected or self.server_version is None or _key(
                self.server_version) < (0, 47):
            return False
        return self.send({"type": "camera_learn", "camera": camera, "id": event_id[:80],
                          "matters": matters})

    @callback
    def camera_decided(self, camera: str, event_id: str, sent: bool, why: str) -> None:
        """What was done with a camera event, and why, for BRAM's page (servers from 0.90)."""
        if not self.connected or self.server_version is None or _key(
                self.server_version) < (0, 90):
            return
        self.send({"type": "camera_decided", "camera": camera, "id": event_id[:80],
                   "sent": sent, "why": why[:200]})

    async def ask(self, text: str, conversation: str, person: str = "") -> str:
        """Ask the server. The answer is only ever words to say. Who asked lets memory say
        who told it something (servers from 0.50 on)."""
        key = secrets.token_hex(8)
        waiting = self._asked[key] = self._hass.loop.create_future()
        message = {"type": "ask", "id": key, "text": text[:2000],
                   "conversation": conversation[:64]}
        if person and self.server_version is not None and _key(self.server_version) >= (0, 50):
            message["person"] = person[:64]
        try:
            if not self.send(message):
                return "I can't reach the BRAM Server right now."
            async with asyncio.timeout(ANSWER_TIMEOUT):
                return await waiting
        except TimeoutError:
            return "That took too long. Please try again."
        finally:
            self._asked.pop(key, None)

    @callback
    def _set_connected(self, connected: bool) -> None:
        self.connected = connected
        self.beliefs.clear()
        self.server_version = None
        if not connected:
            for waiting in self._asked.values():
                if not waiting.done():
                    waiting.set_result("I lost contact with the BRAM Server.")
        self._notify()

    async def _query(self, data: dict) -> None:
        try:
            async with asyncio.timeout(15):
                result = await answer(self._hass, self._entry, self._kinds, data["what"],
                                      data["entity_id"])
        except Exception:
            _LOGGER.exception("Could not answer a question from the server")
            result = {"error": "failed"}
        self.send({"type": "result", "id": data["id"], "result": result})

    async def _oven(self, data: dict) -> None:
        """Checked in oven.py; the server only learns whether the phone was asked."""
        result = await self.oven.request(data)
        rid = data.get("id") if isinstance(data.get("id"), str) else ""
        self.send({"type": "acted", "id": rid[:32], **result})

    async def _act(self, data: dict) -> None:
        """Everything is decided by the gate; the server only learns the result."""
        result = await self.gate.run(data)
        rid = data.get("id") if isinstance(data.get("id"), str) else ""
        self.send({"type": "acted", "id": rid[:32], **result})

    @callback
    def send_control(self) -> None:
        """What BRAM may be asked to change now, by name. None while control is off."""
        self.send({"type": "control", "lights": [
            {"entity_id": e, "name": entity_name(self._hass, s)}
            for e in self.gate.lights if (s := self._hass.states.get(e)) is not None]})

    @callback
    def _compare(self) -> None:
        """Show a repair while the two halves of BRAM differ."""
        # Fixes may differ between the two sides; features should not.
        if self.version is None or (
                self.server_version and _key(self.server_version)[:2] == _key(self.version)[:2]):
            ir.async_delete_issue(self._hass, DOMAIN, "version")
            return
        server = self.server_version
        older = server is None or _key(server) < _key(self.version)
        ir.async_create_issue(
            self._hass, DOMAIN, "version", is_fixable=False, severity=ir.IssueSeverity.WARNING,
            translation_key="server_outdated" if older else "integration_outdated",
            translation_placeholders={"server": server or "older", "here": self.version})

    @callback
    def handle_message(self, raw: str) -> None:
        """Accept display-only beliefs about chosen entities. Refuse everything else."""
        try:
            data = json.loads(raw)
        except ValueError:
            data = None
        if (isinstance(data, dict) and data.keys() == {"type", "id", "what", "entity_id"}
                and data["type"] == "query" and isinstance(data["id"], str)
                and len(data["id"]) <= 32 and len(self._queries) < 5):
            # Reads only, and only what the owner turned on.
            task = self._hass.async_create_task(self._query(data), "bram query")
            self._queries.add(task)
            task.add_done_callback(self._queries.discard)
            return
        if (isinstance(data, dict) and data.get("type") == "printer_seen"
                and self.printers is not None):
            # What the owner's model saw in a print's picture: data, checked there.
            self.printers.seen(data)
            return
        if (isinstance(data, dict) and data.keys() == {"type", "url"} and data["type"] == "page"):
            set_address(self._hass, data["url"])  # where a tap on a message opens BRAM's page
            return
        if (isinstance(data, dict) and data.keys() == {"type", "id", "set"}
                and data["type"] == "settings" and isinstance(data["id"], str)
                and len(data["id"]) <= 32):
            # The owner's choices from BRAM's setup guide, confirmed there with their password.
            from .guide import apply
            self.send({"type": "result", "id": data["id"],
                       "result": apply(self._hass, self._entry, data["set"])})
            return
        if isinstance(data, dict) and data.get("type") == "oven" and len(self._acting) < 3:
            task = self._hass.async_create_task(self._oven(data), "bram oven")
            self._acting.add(task)
            task.add_done_callback(self._acting.discard)
            return
        if isinstance(data, dict) and data.get("type") == "action" and len(self._acting) < 3:
            task = self._hass.async_create_task(self._act(data), "bram action")
            self._acting.add(task)
            task.add_done_callback(self._acting.discard)
            return
        if (isinstance(data, dict) and data.keys() == {"type", "id", "text"}
                and data["type"] == "answer" and isinstance(data["id"], str)
                and isinstance(data["text"], str) and data["id"] in self._asked):
            if not self._asked[data["id"]].done():
                self._asked[data["id"]].set_result(data["text"][:4000])
            return
        if (isinstance(data, dict) and data.keys() == {"type", "id"}
                and data["type"] == "noted" and isinstance(data["id"], str)):
            if self.outbox is not None:
                self.outbox.confirmed(data["id"])
            return
        if (isinstance(data, dict) and data.keys() == {"type", "key", "action"}
                and data["type"] == "press" and self.outbox is not None
                and self.outbox.press(data["key"], data["action"])):
            self.act(data["action"])
            return
        if (isinstance(data, dict) and data.keys() == {"type", "id", "key", "answer"}
                and data["type"] == "suggestion_answer" and isinstance(data["id"], str)
                and len(data["id"]) <= 32 and isinstance(data["key"], str)
                and data["answer"] in ("stop", "less", "later", "never")
                and self.suggestions is not None):
            # The owner answering, on BRAM's page or in Telegram, a suggestion this side
            # checked and still holds. Only those; logged with who answered (F3, F4).
            done = self.suggestions.answer_key(data["key"], data["answer"],
                                               "the owner, answering BRAM's questions")
            self.send({"type": "result", "id": data["id"], "result": {"ok": done}})
            return
        if (isinstance(data, dict) and data.keys() == {"type", "key", "why"}
                and data["type"] == "suggest" and self.suggestions is not None):
            # Only a suggestion; nothing changes until an admin answers it (F4).
            self.suggestions.received(data["key"], data["why"])
            return
        if (isinstance(data, dict) and data.keys() == {"type", "items"}
                and data["type"] == "patterns" and self.checks is not None):
            # Patterns from history; each becomes a suggestion an admin answers (F4).
            self.checks.received(data["items"])
            return
        if (isinstance(data, dict) and data.keys() == {"type", "nights", "opens"}
                and data["type"] == "learned" and self.learner is not None):
            # Summaries for suggestions only; the owner approves any change (F4).
            self.learner.received(data["nights"], data["opens"])
            return
        if (isinstance(data, dict) and data.keys() == {"type", "names", "last"}
                and data["type"] == "cameras"):
            found = cameras.names(data["names"])
            if found is not None and isinstance(data["last"], dict):
                self.camera_names = found
                events = {n: cameras.event(e) for n, e in data["last"].items() if n in found}
                self.camera_events = {n: e for n, e in events.items() if e is not None}
                self.camera_history = {n: [e for e in self.camera_history.get(n, [])]
                                       for n in found}
                for n, e in self.camera_events.items():
                    if not any(h["id"] == e["id"] for h in self.camera_history[n]):
                        self.camera_history[n].insert(0, e)
                self._notify()
                return
        if (isinstance(data, dict) and data.keys() == {"type", "items"}
                and data["type"] == "unusual" and self.rules is not None
                and isinstance(data["items"], list) and len(data["items"]) <= 10):
            # Words for a message, about devices the owner shared: data, never orders.
            found = {i["entity_id"]: i["text"][:300] for i in data["items"]
                     if isinstance(i, dict) and i.keys() == {"entity_id", "text"}
                     and isinstance(i["entity_id"], str) and isinstance(i["text"], str)
                     and i["entity_id"] in self._entities}
            if len(found) == len(data["items"]):
                self.rules.unusual = found
                return
        if (isinstance(data, dict) and data.keys() == {"type", "kind", "id", "text"}
                and data["type"] == "asked" and self.asked is not None
                and data["kind"] in ("reminder", "watch") and isinstance(data["id"], str)
                and isinstance(data["text"], str) and 0 < len(data["text"]) <= 300
                and 0 < len(data["id"]) <= 40 and data["id"].isalnum()):
            # A reminder or a watch the owner set: only ever a message (A1, C1).
            task = self._hass.async_create_task(
                self.asked.tell(data["kind"], data["id"], data["text"]))
            self._queries.add(task)
            task.add_done_callback(self._queries.discard)
            return
        if (isinstance(data, dict) and data.keys() == {"type", "id", "text", "about"}
                and data["type"] == "thought" and self.thoughts is not None
                and isinstance(data["text"], str) and isinstance(data["about"], str)
                and 0 < len(data["text"]) <= 300 and len(data["about"]) <= 40):
            # Words from the owner's model: only ever a message, never an order (A1, D1).
            task = self._hass.async_create_task(
                self.thoughts.tell(data["text"], data["about"] or "thought"))
            self._queries.add(task)
            task.add_done_callback(self._queries.discard)
            return
        if (isinstance(data, dict) and data.keys() == {"type", "names"}
                and data["type"] == "camera_judged" and self.camera_watch is not None):
            found = cameras.names(data["names"])
            if found is not None:
                self.camera_watch.judged = set(found)
                return
        if (isinstance(data, dict) and data.keys() == {"type", "patterns"}
                and data["type"] == "camera_quiet" and self.camera_watch is not None):
            found = cameras.patterns(data["patterns"])
            if found is not None:
                self.camera_watch.quiet = found
                return
        if (isinstance(data, dict) and data.keys() == {"type", "devices", "update", "version"}
                and data["type"] == "network"):
            found = network(data["devices"])
            if (found is not None and isinstance(data["update"], bool)
                    and isinstance(data["version"], str) and len(data["version"]) <= 32):
                self.network = found or None
                self.router = {"update": data["update"], "version": " ".join(
                    data["version"].split())}
                return
        if (isinstance(data, dict) and data.keys() == {"type", "cameras"}
                and data["type"] == "camera_setup" and self.camera_watch is not None):
            found = cameras.setups(data["cameras"])
            if found is not None:
                self.camera_watch.from_page(found, self._entities)
                return
        if (isinstance(data, dict) and data.keys() == {"type", "zones"}
                and data["type"] == "camera_zones"):
            found = cameras.zones(data["zones"])
            if found is not None:
                self.camera_zones = found
                return
        if (isinstance(data, dict) and data.keys() == {"type", "camera", "event"}
                and data["type"] == "camera" and data["camera"] in self.camera_names):
            found = cameras.event(data["event"])
            if found is not None:
                self.camera_events[data["camera"]] = found
                kept = self.camera_history.setdefault(data["camera"], [])
                kept[:] = sorted([found, *(e for e in kept if e["id"] != found["id"])],
                                 key=lambda e: -e["start"])[:20]
                if self.camera_watch is not None:
                    self._hass.async_create_task(
                        self.camera_watch.weigh(data["camera"], found), "bram camera")
                self._notify()
                return
        if (isinstance(data, dict) and data.keys() == {"type", "mode"}
                and data["type"] == "mood" and data["mode"] in tuple(MOODS)):
            self.mood = data["mode"]
            self._notify()
            return
        if (isinstance(data, dict) and data.keys() == {"type", "version"}
                and data["type"] == "hello" and isinstance(data["version"], str)
                and _VERSION.fullmatch(data["version"])):
            self.server_version = data["version"]
            self._compare()
            if _key(self.server_version) >= (0, 78):  # older servers do not know it
                self.send({"type": "pets", "on": bool(self._entry.options.get("pets"))})
            if self.outbox is not None:
                self.outbox.reconnected()
            return
        if (isinstance(data, dict) and data.keys() == {"type", "entity_id", "answer"}
                and data["type"] == "belief" and data["entity_id"] in self._entities
                and data["answer"] in ("yes", "no", "unknown")):
            self.beliefs[data["entity_id"]] = data["answer"]
            if self.server_version is None:  # older servers never say
                self._compare()
            self._notify()
            return
        kind = str(data.get("type"))[:20] if isinstance(data, dict) else "?"
        _LOGGER.warning("Refused a server request (%s): %s", kind, gate.decide(data).reason)

    def _state(self, entity_id: str, state: State | None) -> dict[str, str]:
        if state is not None:
            kind = kind_of(entity_id, state.attributes.get("device_class"))
            # A sensor that briefly loses its type must stay what it was known to be.
            if kind and not (kind == "other" and entity_id in self._kinds):
                self._kinds[entity_id] = kind
        # A missing entity is reported as unavailable, never left out (B2).
        if entity_id in self._asleep:
            return {"entity_id": entity_id, "kind": "asleep",
                    "state": state.state[:60] if state is not None else "unavailable",
                    "name": entity_name(self._hass, state) if state is not None else "",
                    "detail": {}}
        return {"entity_id": entity_id, "kind": self._kinds.get(entity_id, "unsupported"),
                "state": say(state) if state is not None else "unavailable",
                "name": entity_name(self._hass, state) if state is not None else "",
                "detail": detail(self._hass, state, self._rooms)}

    def _snapshot(self, entities: Iterable[str]) -> dict:
        return {"type": "snapshot", "version": self.version or "",
                "states": [self._state(e, self._hass.states.get(e)) for e in entities]}

    async def run(self) -> None:
        """Stay connected until cancelled."""
        delay, warned = 5, False
        while True:
            try:
                ws = await connect(
                    async_get_clientsession(self._hass), self._entry.data["host"],
                    self._entry.data["port"], self._entry.data[CONF_FINGERPRINT],
                    self._entry.data["token"])
                async with ws:
                    _LOGGER.info("Connected to the BRAM Server")
                    delay, warned = 5, False
                    self._set_connected(True)
                    try:
                        await self._session(ws)
                    finally:
                        self._set_connected(False)
            except (aiohttp.ClientError, TimeoutError, ConnectionError) as err:
                if not warned:
                    _LOGGER.warning("BRAM Server connection failed: %s", type(err).__name__)
                    warned = True
            await asyncio.sleep(delay)
            delay = min(delay * 2, RETRY_MAX)

    async def _session(self, ws: aiohttp.ClientWebSocketResponse) -> None:
        queue: asyncio.Queue[dict] = asyncio.Queue(QUEUE_SIZE)
        overflow = asyncio.Event()

        @callback
        def changed(event: Event[EventStateChangedData]) -> None:
            try:
                queue.put_nowait({"type": "state", "state": self._state(
                    event.data["entity_id"], event.data["new_state"])})
            except asyncio.QueueFull:
                overflow.set()  # reconnect with a fresh snapshot rather than lose a change

        # Nothing can change between these two lines: neither one awaits.
        unsubscribe = async_track_state_change_event(
            self._hass, list(dict.fromkeys([*self._entities, *self._asleep])), changed)
        # A person's room changes without the person changing.
        rooms: dict[str, list[str]] = {}
        for person in (e for e in self._entities if e.startswith("person.")):
            for sensor in room_sensors(
                    self._hass, self._hass.states.get(person), self._rooms):
                rooms.setdefault(sensor, []).append(person)

        @callback
        def moved(event: Event[EventStateChangedData]) -> None:
            for person in rooms.get(event.data["entity_id"], []):
                self.send({"type": "state", "state": self._state(
                    person, self._hass.states.get(person))})

        # A device's other readings change without the device itself changing.
        for owner in (e for e in self._entities if e.startswith(WITH_PARTS)):
            for part in siblings(self._hass, owner):
                rooms.setdefault(part, []).append(owner)
        stop_rooms = async_track_state_change_event(self._hass, list(rooms), moved)
        snapshot = self._snapshot(list(dict.fromkeys([*self._entities, *self._asleep])))
        self._queue = queue

        async def send() -> None:
            await ws.send_json(snapshot)
            self.send_control()
            while not overflow.is_set():
                try:
                    async with asyncio.timeout(HEARTBEAT):
                        message = await queue.get()
                except TimeoutError:
                    message = {"type": "heartbeat"}
                await ws.send_json(message)

        async def receive() -> None:
            async for message in ws:
                if message.type is aiohttp.WSMsgType.TEXT:
                    self.handle_message(message.data)

        tasks = [asyncio.create_task(send()), asyncio.create_task(receive())]
        try:
            done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            for task in done:
                task.result()
        finally:
            self._queue = None
            unsubscribe()
            stop_rooms()
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
