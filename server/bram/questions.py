"""Questions BRAM asks the owner, one at a time, answered in their own words.

BRAM gathers what it would rather ask than guess: a message that keeps going out with nothing
done about it, a device that stopped reporting days ago, a device with no room. The owner
starts the questions on BRAM's page, in Telegram, or out loud, and answers each one. Every
change comes from the owner's own answer, and is said back as it is made (A10). A message is
stopped with the same button the phone offers, the owner's own "stop telling me that" (E8).
Safety is never asked about (C3). Off until the owner turns it on (F8).
"""
from __future__ import annotations

import re
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

from .findings import Findings
from .pairing import Pairing
from .settings import Settings
from .world import World

CHANNEL = "questions"
ASK_AGAIN = 30 * 86400  # a question answered "keep" or skipped comes back after this
SILENT_DAYS = 3  # a device quiet this long is asked about
ANSWERS = (0, 87)  # Home Assistant takes answers to suggestions from this version
SESSION = 10 * 60  # questions stop waiting for an answer after this much silence
REMIND_EVERY = 86400  # at most one reminder a day that questions are waiting
MAX_ROOMS = 3  # rooms asked about at a time, so it is never a long list
MAX_ROOM = 40
SAFETY = ("leak", "smoke", "co", "gas", "heat", "hazard")
ASKABLE = ("lock", "opening", "light", "switch", "fan", "climate", "temperature", "humidity",
           "motion", "media", "appliance", "valve")
DOWN = ("unavailable", "unknown")
# Home Assistant's own small problems already come once a day in one message, and a device
# gone quiet is asked about as a device, so neither is asked about as a message.
ROUTINE = tuple(f"problems:{kind}" for kind in (
    "error:", "repair:", "battery:", "device:", "stuck:", "drops:", "chatter:", "missing:",
    "update:", "backup", "database"))

# What an answer means, by its words. The first that fits wins.
END = re.compile(r"\b(?:that'?s (?:all|it|enough)|stop asking|no more questions|enough|"
                 r"i'?m done|done for now|later|not now|another time)\b", re.I)
SKIP = re.compile(r"\b(?:skip|next|pass|don'?t know|not sure|no idea|ask (?:me )?later)\b",
                  re.I)
LESS = re.compile(r"\b(?:less|fewer|not (?:as|so) often|once (?:a|an|per)|now and then)\b",
                  re.I)
STOP = re.compile(r"\b(?:stop|no more|don'?t (?:tell|send|need)|turn (?:it )?off|quiet|"
                  r"mute|silence|get rid|kill)\b", re.I)
KEEP = re.compile(r"\b(?:keep|leave|fine|ok(?:ay)?|good|yes|yeah|yep|useful|want it)\b", re.I)
GONE = re.compile(r"\b(?:no|nope|not (?:any ?more|using|used)|gone|removed|got rid|sold|"
                  r"broke|dead|threw|retired|don'?t (?:use|have))\b", re.I)
USING = re.compile(r"\b(?:yes|yeah|yep|still|using|in use|keep|need it|battery|fix)\b", re.I)
# "Ask me", "what are your questions?": the owner starts them in their own words.
ASK_ME = re.compile(r"^\W*(?:(?:ok(?:ay)?|sure|yes|go ahead|bram)\W+)*(?:ask (?:me|away)|"
                    r"(?:what are |let'?s hear |go ahead with )?(?:your|the) questions|"
                    r"(?:any|got any|do you have(?: any)?) questions)(?:\W+(?:now|please))?\W*$",
                    re.I)
ROOM = re.compile(r"^(?:it'?s |it is |that'?s |that is )?(?:in |on |at )?(?:the |my |our )?",
                  re.I)


@dataclass
class Question:
    key: str  # what it is about, so it is asked once
    house_id: str
    kind: str  # message | silent | room
    text: str
    about: dict[str, Any] = field(default_factory=dict)


class Questions:
    def __init__(self, settings: Settings, pairing: Pairing,
                 worlds: Callable[[], dict[str, World]], findings: Findings | None = None,
                 answer: Callable[[str, str, str], Awaitable[bool | None]] | None = None,
                 clock: Callable[[], float] = time.time) -> None:
        self._settings, self._pairing, self._worlds = settings, pairing, worlds
        # Sends an answer to Home Assistant: True done, False not held there, None unlinked.
        self._findings, self._answer, self._clock = findings, answer, clock
        self._asking: list[Question] = []
        self._heard = 0.0  # when the last answer came, to end a forgotten session

    def answer_with(self, answer: Callable[[str, str, str], Awaitable[bool | None]]) -> None:
        self._answer = answer

    # --- what BRAM keeps ---

    def _saved(self) -> dict[str, Any]:
        return self._settings.channel(CHANNEL)

    @property
    def on(self) -> bool:
        return bool(self._saved().get("on"))

    def set_on(self, on: bool) -> None:
        self._settings.update_channel(CHANNEL, {"on": bool(on)})
        if not on:
            self._asking = []

    @property
    def remind(self) -> bool:
        return bool(self._saved().get("remind"))

    def set_remind(self, on: bool) -> None:
        self._settings.update_channel(CHANNEL, {"remind": bool(on)})

    def reminder(self) -> str | None:
        """Once a day at most, while questions wait and none are being asked. Marked as
        sent here, so a reminder that cannot be sent is not tried again all day."""
        if not self.on or not self.remind or self.asking:
            return None
        now = self._clock()
        if now - self._saved().get("reminded", 0) < REMIND_EVERY:
            return None
        count = len(self.waiting())
        if not count:
            return None
        self._settings.update_channel(CHANNEL, {"reminded": now})
        return (f"I have {count} question{'' if count == 1 else 's'} for you. Answer when you "
                "like: reply \"ask me\", or use Answer here on BRAM's Home page.")

    def rooms(self, house_id: str) -> dict[str, str]:
        """Rooms the owner gave for devices Home Assistant has none for."""
        return dict(self._saved().get("rooms", {}).get(house_id, {}))

    def retired(self, house_id: str) -> set[str]:
        """Devices the owner said are no longer used, left out of chat."""
        return set(self._saved().get("retired", {}).get(house_id, []))

    def _asked(self, key: str) -> None:
        asked = {k: v for k, v in self._saved().get("asked", {}).items()
                 if self._clock() - v < ASK_AGAIN}
        self._settings.update_channel(CHANNEL, {"asked": {**asked, key: self._clock()}})

    def _keep(self, name: str, house_id: str, value: Any) -> None:
        saved = self._saved().get(name, {})
        homes = {**saved, house_id: value}
        self._settings.update_channel(CHANNEL, {name: homes})

    # --- what to ask ---

    def waiting(self) -> list[Question]:
        """Everything worth asking now, at most a few of each kind."""
        if not self.on:
            return []
        asked = self._saved().get("asked", {})
        now, found = self._clock(), []

        def fresh(key: str) -> bool:
            return now - asked.get(key, 0) >= ASK_AGAIN

        homes = dict(self._pairing.houses())
        # When each device was first seen not reporting. Home Assistant starts its own count
        # again at each restart, so this one is kept here.
        was_down = self._saved().get("down", {})
        down: dict[str, float] = {}
        for house_id, world in self._worlds().items():
            if house_id not in homes or not world.live:
                continue
            answers = _version(world.version) >= ANSWERS  # can take the answer
            for row in (self._findings.offered(house_id)
                        if self._findings is not None and answers else []):
                key = f"message:{house_id}:{row['key']}"
                if fresh(key) and not row["key"].startswith(ROUTINE):
                    times = (f" It went to your phone {row['sent']} times in two weeks."
                             if row["sent"] else "")
                    found.append(Question(
                        key, house_id, "message",
                        f"This message: \"{_short(row['text'])}\".{times} Keep it, stop it, or "
                        "less often?", {"key": row["key"]}))
            retired, rooms = self.retired(house_id), self.rooms(house_id)
            silent, roomless = [], []
            for event in world.all():
                if event.kind not in ASKABLE or event.kind in SAFETY:
                    continue
                name = _short(event.name or event.entity_id, 60)
                since = event.detail.get("since")
                mark = f"{house_id}:{event.entity_id}"
                if event.state in DOWN and isinstance(since, (int, float)):
                    since = down[mark] = min(since, was_down.get(mark, since))
                if (event.state in DOWN and isinstance(since, (int, float))
                        and now - since >= SILENT_DAYS * 86400
                        and event.entity_id not in retired
                        and fresh(f"silent:{house_id}:{event.entity_id}")):
                    days = int((now - since) // 86400)
                    silent.append(Question(
                        f"silent:{house_id}:{event.entity_id}", house_id, "silent",
                        f"{name} has not reported in {days} days. Are you still using it?",
                        {"entity_id": event.entity_id, "name": name}))
                elif (not event.detail.get("area") and event.entity_id not in rooms
                        and event.entity_id not in retired
                        and fresh(f"room:{house_id}:{event.entity_id}")):
                    roomless.append(Question(
                        f"room:{house_id}:{event.entity_id}", house_id, "room",
                        f"Which room is {name} in? Home Assistant has no room for it, so I "
                        "can't find it when you ask about a room.",
                        {"entity_id": event.entity_id, "name": name}))
            found += silent[:3] + roomless[:MAX_ROOMS]
        # Homes not live now keep what was known of them.
        live = {h for h, w in self._worlds().items() if h in homes and w.live}
        down |= {k: v for k, v in was_down.items() if k.partition(":")[0] not in live}
        if down != was_down:
            self._settings.update_channel(CHANNEL, {"down": dict(list(down.items())[-500:])})
        return found

    # --- asking ---

    @property
    def asking(self) -> bool:
        if self._asking and self._clock() - self._heard > SESSION:
            self._asking = []  # forgotten: nothing changes, and it waits for next time
        return bool(self._asking)

    def start(self) -> str:
        """The first question, or why there is none."""
        self._asking = self.waiting()
        self._heard = self._clock()
        if not self._asking:
            return "I have no questions for you right now."
        count = len(self._asking)
        return (f"I have {count} question{'s' * (count != 1)}. Say skip for any you'd rather "
                f"not answer, or that's all to stop. First: {self._asking[0].text}")

    async def answer(self, text: str) -> str | None:
        """What changed, and the next question. None when no question is waiting, so the
        message is an ordinary one."""
        if not self.asking:
            return None
        self._heard = self._clock()
        question = self._asking[0]
        if END.search(text):
            self._asking = []
            return "All right, that's all for now. Nothing else changed."
        said = await self._apply(question, text)
        if said is None:
            return f"Sorry, I didn't get that. {question.text}"
        self._asking.pop(0)
        if not self._asking:
            return f"{said} That was the last one. Thanks."
        return f"{said} Next: {self._asking[0].text}"

    async def _apply(self, question: Question, text: str) -> str | None:
        name = question.about.get("name", "")
        if SKIP.search(text):
            self._asked(question.key)
            return "Skipped."
        if question.kind == "message":
            keep = re.search(r"\b(?:keep|leave)\b", text, re.I)
            choice = ("less" if LESS.search(text) else "keep" if keep
                      else "stop" if STOP.search(text) else "keep" if KEEP.search(text) else None)
            if choice is None:
                return None
            self._asked(question.key)
            if choice == "keep":
                return "Keeping it."
            done = (await self._answer(question.house_id, question.about["key"], choice)
                    if self._answer is not None else None)
            if done is None:
                return ("Home Assistant isn't linked right now, so nothing changed. I'll ask "
                        "again another time.")
            if not done:
                return ("Home Assistant no longer had that one waiting, so nothing changed. "
                        "It may have been answered there already.")
            return ("Done: that message will come at most once a day." if choice == "less"
                    else "Done: that message is stopped. To allow it again, use the BRAM button "
                         "Allow stopped messages in Home Assistant.")
        if question.kind == "silent":
            if GONE.search(text) and not USING.search(text):
                retired = self.retired(question.house_id) | {question.about["entity_id"]}
                self._keep("retired", question.house_id, sorted(retired))
                self._asked(question.key)
                return f"Got it, I'll leave {name} out from now on."
            if USING.search(text):
                self._asked(question.key)
                return f"Keeping {name}. It may need new batteries or to be paired again."
            return None
        if question.kind == "room":
            room = _short(ROOM.sub("", text.strip().rstrip(".!")), MAX_ROOM)
            if not room or len(room.split()) > 4:
                return None
            rooms = {**self.rooms(question.house_id), question.about["entity_id"]: room}
            self._keep("rooms", question.house_id, rooms)
            self._asked(question.key)
            return f"Got it: {name} is in {room}."
        return None


def _version(text: str) -> tuple[int, int]:
    try:
        major, minor = text.split(".")[:2]
        return int(major), int(minor)
    except ValueError:
        return (0, 0)


def _short(text: str, limit: int = 160) -> str:
    return " ".join("".join(c if c.isprintable() else " " for c in str(text)).split())[:limit]
