"""Reminders the owner asks for in chat, such as "remind me in an hour to take the turkey out".
The time is read by code, never by the model. Each one is kept on disk, so a restart or an update
does not lose it, and it goes to the phones through Home Assistant as an ordinary message."""
from __future__ import annotations

import datetime
import logging
import re
import secrets
import time
from collections.abc import Awaitable, Callable
from typing import Any
from zoneinfo import ZoneInfo

_LOGGER = logging.getLogger(__name__)

LIMIT = 50  # waiting at once
MAX_TEXT = 200
GIVE_UP = 86400  # Home Assistant away a whole day after its time: dropped, and logged
MAX_AHEAD = 366 * 86400

WORDS = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
         "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
         "fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40, "forty-five": 45, "fifty": 50,
         "ninety": 90, "a couple of": 2, "a few": 3}
UNITS = {"min": 60, "minute": 60, "hr": 3600, "hour": 3600, "day": 86400}
_NUMBER = r"(\d+(?:\.\d+)?|" + "|".join(sorted(map(re.escape, WORDS), key=len, reverse=True)) + ")"

ASK = re.compile(r"^\s*(?:hey\s+bram[,\s]+)?(?:please\s+|can\s+you\s+|could\s+you\s+)?"
                 r"remind\s+me\s+(.+?)\s*[.!?]*\s*$", re.I | re.S)
IN = re.compile(r"\b(?:in|after)\s+(?:(half\s+an?)\s+hour|" + _NUMBER
                + r"\s+(mins?|minutes?|hrs?|hours?|days?)(?:\s+and\s+a\s+half)?)\b", re.I)
AT = re.compile(r"\b(?:(tomorrow|tonight|today)\s+)?(?:at\s+)?(?:(noon|midnight)|"
                r"(\d{1,2})(?::(\d{2}))?\s*(a\.?m\.?|p\.?m\.?)?)(?:\s+(tomorrow|tonight|today))?"
                r"(?=\s|$|[,.!?])", re.I)
AT_LEAD = re.compile(r"\b(?:at|by)\s+", re.I)
LIST = re.compile(r"^\s*(?:what\s+(?:are\s+)?(?:my\s+)?reminders(?:\s+do\s+i\s+have)?|"
                  r"(?:list|show)\s+(?:me\s+)?(?:my\s+)?reminders|any\s+reminders|"
                  r"what\s+reminders\s+do\s+i\s+have)\s*[?.!]*\s*$", re.I)
CANCEL = re.compile(r"^\s*(?:cancel|delete|remove|forget|stop)\s+(?:the\s+|my\s+|that\s+)?"
                    r"(?:(all)\s+(?:my\s+|of\s+my\s+)?reminders|(?:reminder\s+(?:to|about)\s+)?"
                    r"(.+?)\s*(?:reminder)?)\s*[.!?]*\s*$", re.I)


def _plain(text: str, limit: int) -> str:
    return " ".join("".join(c if c.isprintable() else " " for c in text).split())[:limit]


def when_and_what(rest: str, now: datetime.datetime) -> tuple[datetime.datetime, str] | None:
    """When the reminder is due, and what it is about, from the words after "remind me".
    None when no time is given: BRAM asks for one rather than guessing."""
    found = IN.search(rest)
    if found is not None:
        if found.group(1):
            seconds = 1800.0
        else:
            amount, unit = found.group(2).lower(), found.group(3).lower()
            number = float(amount) if amount[0].isdigit() else float(WORDS[amount])
            if "and a half" in found.group(0).lower():
                number += .5
            seconds = number * next(v for k, v in UNITS.items() if unit.startswith(k))
        if not 0 < seconds <= MAX_AHEAD:
            return None
        due = now + datetime.timedelta(seconds=seconds)
    else:
        found = next((m for m in AT.finditer(rest) if _is_time(m, rest)), None)
        if found is None:
            return None
        day = (found.group(1) or found.group(6) or "").lower()
        if found.group(2):
            hour, minute = 12, 0
            half = "pm" if found.group(2).lower() == "noon" else "am"
        else:
            hour, minute = int(found.group(3)), int(found.group(4) or 0)
            half = (found.group(5) or "").lower().replace(".", "") or None
            if hour > 23 or minute > 59 or (half and not 1 <= hour <= 12):
                return None
        due = _next(now, hour, minute, half, day)
    what = _plain((rest[:found.start()] + " " + rest[found.end():]), MAX_TEXT)
    what = re.sub(r"^(?:to|that|about|of)\s+", "", what, flags=re.I)
    what = re.sub(r"\s+(?:to|that|about)$", "", what, flags=re.I).strip(" ,.")
    return (due, what) if what else None


def _is_time(found: re.Match, rest: str) -> bool:
    """A bare number is a time only after "at" or "by", or with am, pm, noon, or a day word."""
    if found.group(2) or found.group(5) or found.group(1) or found.group(6):
        return True
    return bool(AT_LEAD.search(rest[max(0, found.start() - 4):found.start() + 3]))


def _next(now: datetime.datetime, hour: int, minute: int, half: str | None,
          day: str) -> datetime.datetime:
    if half == "pm" and hour != 12:
        hour += 12
    elif half == "am" and hour == 12:
        hour = 0
    hours = [hour] if half or hour == 0 or hour > 12 else [hour, (hour + 12) % 24]
    if day == "tonight":
        hours = [h for h in hours if h >= 12 or h < 4] or hours
    start = now + datetime.timedelta(days=1) if day == "tomorrow" else now
    options = []
    for h in hours:
        moment = start.replace(hour=h, minute=minute, second=0, microsecond=0)
        if day == "tomorrow":
            moment = moment.replace(year=start.year, month=start.month, day=start.day)
        elif moment <= now:
            moment += datetime.timedelta(days=1)
        options.append(moment)
    return min(options)


def spoken(due: datetime.datetime, now: datetime.datetime) -> str:
    clock = due.strftime("%I:%M %p").lstrip("0")
    if due.date() == now.date():
        return f"at {clock}"
    if due.date() == (now + datetime.timedelta(days=1)).date():
        return f"tomorrow at {clock}"
    return f"on {due.strftime('%A, %B')} {due.day} at {clock}"


class Reminders:
    def __init__(self, settings: Any, send: Callable[[str, str, str], Awaitable[bool]],
                 clock: Callable[[], float] = time.time) -> None:
        self._settings, self.send, self._clock = settings, send, clock

    def _zone(self) -> datetime.tzinfo | None:
        name = self._settings.all().get("timezone") or ""
        try:
            return ZoneInfo(name) if name else None
        except (ValueError, KeyError):
            return None

    def now(self) -> datetime.datetime:
        return datetime.datetime.fromtimestamp(self._clock(), self._zone()).astimezone(
            self._zone())

    def waiting(self, house: str | None = None) -> list[dict]:
        items = self._settings.channel("reminders").get("list", [])
        return sorted((r for r in items if house is None or r["house"] == house),
                      key=lambda r: r["at"])

    def _save(self, items: list[dict]) -> None:
        self._settings.update_channel("reminders", {"list": items})

    def add(self, house: str, person: str, what: str, due: datetime.datetime) -> dict:
        items = self.waiting()
        if len(items) >= LIMIT:
            raise ValueError(f"At most {LIMIT} reminders can wait at once")
        item = {"id": secrets.token_hex(6), "house": house, "person": _plain(person, 64),
                "text": _plain(what, MAX_TEXT), "at": due.timestamp(), "made": self._clock()}
        self._save([*items, item])
        return item

    def cancel(self, reminder_id: object) -> dict | None:
        items = self.waiting()
        gone = next((r for r in items if r["id"] == reminder_id), None)
        if gone is not None:
            self._save([r for r in items if r["id"] != reminder_id])
        return gone

    def answer(self, text: str, house: str | None, person: str) -> str | None:
        """A reminder asked for, listed, or cancelled in chat: answered by code. None when the
        words are not about reminders."""
        if LIST.match(text):
            items = self.waiting(house)
            if not items:
                return "You have no reminders waiting."
            now = self.now()
            return "Your reminders: " + "; ".join(
                f"{spoken(datetime.datetime.fromtimestamp(r['at'], now.tzinfo), now)}, "
                f"{r['text']}" for r in items[:10]) + "."
        if (said := ASK.match(text)) is not None:
            if house is None:
                return "Connect a home first: reminders go to its phones."
            now = self.now()
            found = when_and_what(said.group(1), now)
            if found is None:
                return ("When should I remind you? Say it with a time, such as \"remind me in "
                        "20 minutes to check the oven\" or \"remind me at 9 PM to lock up\".")
            due, what = found
            try:
                self.add(house, person, what, due)
            except ValueError as err:
                return str(err) + "."
            when = spoken(due, now)
            return f"OK. {when[0].upper() + when[1:]} I'll remind you: {what}."
        if (said := CANCEL.match(text)) is not None and "remind" in text.lower():
            items = self.waiting(house)
            if said.group(1):
                for item in items:
                    self.cancel(item["id"])
                return f"Cancelled {len(items)} reminder{'s' * (len(items) != 1)}."
            words = set(re.findall(r"[a-z0-9]+", (said.group(2) or "").lower())) - {
                "the", "my", "a", "to", "reminder", "about"}
            matches = [r for r in items if words & set(re.findall(r"[a-z0-9]+",
                                                                   r["text"].lower()))]
            if len(matches) != 1:
                return ("I couldn't tell which reminder you meant. Say \"what are my reminders\" "
                        "to hear them.") if items else "You have no reminders waiting."
            self.cancel(matches[0]["id"])
            return f"Cancelled: {matches[0]['text']}."
        return None

    async def tick(self) -> None:
        """Send what is due. One that cannot be sent now is tried again, up to a day late."""
        now = self._clock()
        for item in [r for r in self.waiting() if r["at"] <= now]:
            try:
                sent = await self.send(item["house"], item["id"], item["text"])
            except Exception:  # noqa: BLE001 - tried again next time
                _LOGGER.exception("Reminder not sent")
                sent = False
            if sent or now - item["at"] > GIVE_UP:
                if not sent:
                    _LOGGER.warning("A reminder could not be sent for a day and was dropped")
                self.cancel(item["id"])
