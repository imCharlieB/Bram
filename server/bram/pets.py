"""Pets: each one's name, vet, birthday, and medicines, with reminders for the pills and the
vet. Facts about the household, so kept only with memory on (E10), and seen, changed, and
deleted by the owner (E7). Reminders are ordinary messages to the phones chosen in Home
Assistant, sent by code at the time set; no model decides them."""
from __future__ import annotations

import datetime
import hashlib
import logging
import re
import secrets
import time
from collections.abc import Awaitable, Callable
from typing import Any
from zoneinfo import ZoneInfo

_LOGGER = logging.getLogger(__name__)

CHANNEL = "pets"
MAX_PETS, MAX_MEDS, MAX_TIMES = 20, 10, 4
LATE = 2 * 3600  # a dose not sent within two hours of its time is let go: the next one comes
VET_HOUR, BIRTHDAY_HOUR = 9, 9  # the day before a vet visit, and the birthday itself
DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
TIME = re.compile(r"([01]\d|2[0-3]):([0-5]\d)")
DATE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
MONTH_DAY = re.compile(r"(\d{2})-(\d{2})")
ABOUT = re.compile(r"\b(?:pets?|vets?|pills?|meds?|medicines?|medications?|doses?|dogs?|cats?|"
                   r"puppy|kitten|birthday)\b", re.I)


class PetError(ValueError):
    """Safe to show."""


def _text(value: object, limit: int) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join("".join(c if c.isprintable() else " " for c in value).split())[:limit]


def _date(value: object) -> str:
    text = _text(value, 10)
    if not text:
        return ""
    if not DATE.fullmatch(text):
        raise PetError("Give the vet visit as a date")
    try:
        datetime.date.fromisoformat(text)
    except ValueError:
        raise PetError("That vet visit is not a real date") from None
    return text


def _birthday(value: object) -> str:
    text = _text(value, 10)
    if DATE.fullmatch(text):  # a full date from the page: only the month and day are kept
        text = text[5:]
    if not text:
        return ""
    found = MONTH_DAY.fullmatch(text)
    if not found:
        raise PetError("Give the birthday as a date")
    try:
        datetime.date(2024, int(found.group(1)), int(found.group(2)))  # a leap year
    except ValueError:
        raise PetError("That birthday is not a real date") from None
    return text


def _med(value: object) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise PetError("Something is wrong with a medicine")
    name = _text(value.get("name"), 60)
    if not name:
        raise PetError("Give each medicine a name")
    days = _text(value.get("days"), 12).lower() or "daily"
    if days != "daily" and days not in DAYS and not (
            days.isdigit() and 1 <= int(days) <= 31):
        raise PetError(f"Choose when {name} is given")
    times = value.get("times")
    times = sorted({t for t in times if isinstance(t, str)}) if isinstance(times, list) else []
    if not times or len(times) > MAX_TIMES or not all(TIME.fullmatch(t) for t in times):
        raise PetError(f"Give a time for {name}, up to {MAX_TIMES}")
    return {"id": _text(value.get("id"), 16) or secrets.token_hex(4), "name": name,
            "days": days, "times": times}


def clean_pet(value: object) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise PetError("Something is wrong with that pet")
    name = _text(value.get("name"), 40)
    if not name:
        raise PetError("Give the pet a name")
    meds = value.get("meds") or []
    if not isinstance(meds, list) or len(meds) > MAX_MEDS:
        raise PetError(f"Up to {MAX_MEDS} medicines")
    return {"id": _text(value.get("id"), 16), "name": name, "kind": _text(value.get("kind"), 30),
            "birthday": _birthday(value.get("birthday")), "vet": _text(value.get("vet"), 120),
            "vet_due": _date(value.get("vet_due")), "notes": _text(value.get("notes"), 300),
            "meds": [_med(m) for m in meds]}


def _given_on(days: str, day: datetime.date) -> bool:
    if days == "daily":
        return True
    if days in DAYS:
        return DAYS[day.weekday()] == days
    return day.day == min(int(days), _last_day(day))  # the 31st is the last day in a short month


def _last_day(day: datetime.date) -> int:
    following = (day.replace(day=28) + datetime.timedelta(days=4)).replace(day=1)
    return (following - datetime.timedelta(days=1)).day


def when_given(med: dict[str, Any]) -> str:
    days = med["days"]
    every = ("every day" if days == "daily" else f"every {days.title()}" if days in DAYS
             else f"on day {days} of each month")
    times = ", ".join(datetime.time(*map(int, t.split(":"))).strftime("%I:%M %p").lstrip("0")
                      for t in med["times"])
    return f"{every} at {times}"


def about(pet: dict[str, Any]) -> str:
    """One line for the model, and for chat."""
    parts = [pet["name"] + (f" ({pet['kind']})" if pet["kind"] else "")]
    if pet["birthday"]:
        month, day = map(int, pet["birthday"].split("-"))
        parts.append(f"birthday {datetime.date(2024, month, day).strftime('%B')} {day}")
    if pet["vet"]:
        parts.append(f"vet: {pet['vet']}")
    if pet["vet_due"]:
        parts.append(f"next vet visit {pet['vet_due']}")
    for med in pet["meds"]:
        parts.append(f"{med['name']} {when_given(med)}")
    if pet["notes"]:
        parts.append(pet["notes"])
    return "; ".join(parts)


class Pets:
    def __init__(self, settings: Any, on: Callable[[], bool],
                 send: Callable[[str, str, str], Awaitable[bool]],
                 house: Callable[[], str | None], clock: Callable[[], float] = time.time) -> None:
        self._settings, self._on, self.send, self._house = settings, on, send, house
        self._clock = clock

    @property
    def on(self) -> bool:
        return bool(self._on())

    def all(self) -> list[dict[str, Any]]:
        return list(self._settings.channel(CHANNEL).get("list", []))

    def save(self, value: object) -> dict[str, Any]:
        """A new pet, or one changed. Only with memory on (E10)."""
        if not self.on:
            raise PetError("Turn memory on first: pets are kept with BRAM's memory")
        pet = clean_pet(value)
        pets = self.all()
        if pet["id"] and any(p["id"] == pet["id"] for p in pets):
            pets = [pet if p["id"] == pet["id"] else p for p in pets]
        elif len(pets) >= MAX_PETS:
            raise PetError(f"Up to {MAX_PETS} pets")
        else:
            pet["id"] = secrets.token_hex(4)
            pets.append(pet)
        self._settings.update_channel(CHANNEL, {"list": pets})
        return pet

    def remove(self, pet_id: object) -> bool:
        pets = self.all()
        kept = [p for p in pets if p["id"] != pet_id]
        self._settings.update_channel(CHANNEL, {"list": kept})
        return len(kept) != len(pets)

    def forget(self) -> None:
        self._settings.update_channel(CHANNEL, {"list": [], "sent": {}})

    def for_question(self, text: str) -> list[str]:
        """What the model is told about pets: when the question is about one, or about pets."""
        if not self.on:
            return []
        pets = self.all()
        named = [p for p in pets if re.search(rf"\b{re.escape(p['name'])}\b", text, re.I)]
        return [about(p) for p in (named or (pets if ABOUT.search(text) else []))]

    # --- reminders ---

    def _zone(self) -> datetime.tzinfo | None:
        name = self._settings.all().get("timezone") or ""
        try:
            return ZoneInfo(name) if name else None
        except (ValueError, KeyError):
            return None

    def due(self, now: float) -> list[tuple[str, str]]:
        """(key, text) for each reminder that is due now and not sent yet."""
        if not self.on:
            return []
        zone = self._zone()
        sent = self._settings.channel(CHANNEL).get("sent", {})
        found = []
        here = datetime.datetime.fromtimestamp(now, zone).astimezone(zone)
        for day in (here.date() - datetime.timedelta(days=1), here.date()):
            for pet in self.all():
                for key, at, text in self._for_day(pet, day, here.tzinfo):
                    if key not in sent and 0 <= now - at.timestamp() <= LATE:
                        found.append((key, text))
        return found

    def _for_day(self, pet: dict[str, Any], day: datetime.date, zone):
        name = pet["name"]
        for med in pet["meds"]:
            if _given_on(med["days"], day):
                for t in med["times"]:
                    hour, minute = map(int, t.split(":"))
                    yield (f"{pet['id']}:{med['id']}:{day}:{t}",
                           datetime.datetime.combine(day, datetime.time(hour, minute), zone),
                           f"{name}: {med['name']}")
        if pet["vet_due"]:
            visit = datetime.date.fromisoformat(pet["vet_due"])
            if day == visit - datetime.timedelta(days=1):
                yield (f"{pet['id']}:vet:{visit}",
                       datetime.datetime.combine(day, datetime.time(VET_HOUR), zone),
                       f"{name} is due at the vet tomorrow" + (
                           f": {pet['vet']}" if pet["vet"] else ""))
        if pet["birthday"] and day.strftime("%m-%d") == pet["birthday"] or (
                pet["birthday"] == "02-29" and day.strftime("%m-%d") == "02-28"
                and _last_day(day) == 28):
            yield (f"{pet['id']}:birthday:{day.year}",
                   datetime.datetime.combine(day, datetime.time(BIRTHDAY_HOUR), zone),
                   f"It's {name}'s birthday today")

    async def tick(self) -> None:
        now = self._clock()
        house = self._house()
        if house is None:
            return
        for key, text in self.due(now):
            try:
                # Home Assistant takes letters and digits only, up to 40, as the id.
                tag = "pet" + hashlib.sha256(key.encode()).hexdigest()[:24]
                sent = await self.send(house, tag, text)
            except Exception:  # noqa: BLE001 - tried again next time, until it is too late
                _LOGGER.exception("Pet reminder not sent")
                sent = False
            if sent:
                done = self._settings.channel(CHANNEL).get("sent", {})
                done = {k: at for k, at in done.items() if now - at < 3 * 86400}
                self._settings.update_channel(CHANNEL, {"sent": {**done, key: now}})
