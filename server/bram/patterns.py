"""Patterns in history that could be a rule: a door, window, or lock that is often still open
or unlocked at the same hour of the evening. Code only, no model.

The owner decides in Home Assistant whether BRAM should check it each night (F4).
"""
from __future__ import annotations

import datetime
import re
import statistics
from collections.abc import Iterable
from itertools import pairwise
from zoneinfo import ZoneInfo

HOURS = (20, 21, 22, 23, 0, 1)  # evening and night, when something left open matters
DAYS = 28
MIN_TIMES = 8  # at least this many nights
MIN_SHARE = 0.4  # and at least this share of the nights it was known
KINDS = ("opening", "lock")
OPEN = "yes"  # history keeps open and unlocked as "yes"


def evening_checks(changes: Iterable[tuple[str, str, str, float, str]], zone: ZoneInfo,
                   now: float) -> list[dict]:
    """From changes (entity, name, kind, at, state), in time order per entity: the latest
    evening hour each door, window, or lock is still often open or unlocked."""
    by_entity: dict[str, list[tuple[float, str]]] = {}
    names: dict[str, tuple[str, str]] = {}
    for entity_id, name, kind, at, state in changes:
        if kind in KINDS:
            by_entity.setdefault(entity_id, []).append((at, state))
            names[entity_id] = (name, kind)
    today = datetime.datetime.fromtimestamp(now, zone).date()
    found = []
    for entity_id, timeline in by_entity.items():
        best = None
        for hour in HOURS:
            yes = known = 0
            for back in range(1, DAYS + 1):
                day = today - datetime.timedelta(days=back - (1 if hour < 12 else 0))
                moment = datetime.datetime.combine(day, datetime.time(hour), zone).timestamp()
                if moment > now:
                    continue
                state = next((s for at, s in reversed(timeline) if at <= moment), None)
                if state in ("yes", "no"):  # unknown is never counted either way (B2)
                    known += 1
                    yes += state == OPEN
            # The latest hour it is still often open: a check then does not nag while the
            # door is still in use in the evening.
            if yes >= MIN_TIMES and yes >= MIN_SHARE * known:
                best = (hour, yes, known)
        if best is not None:
            name, kind = names[entity_id]
            found.append({"entity_id": entity_id, "name": name[:60], "kind": kind,
                          "hour": best[0], "times": best[1], "of": best[2]})
    return sorted(found, key=lambda f: -f["times"])[:10]


LEFT_ON = ("light", "switch", "fan")
SAMPLE = 900  # look every 15 minutes
MIN_DAYS = 5


def left_on_away(changes: Iterable[tuple[str, str, str, float, str]], zone: ZoneInfo,
                 now: float) -> list[dict]:
    """Lights, switches, and fans that were on while everyone was away, on enough days.
    Everyone is away only when every person is known to be away (B2)."""
    timelines: dict[str, list[tuple[float, str]]] = {}
    names: dict[str, tuple[str, str]] = {}
    for entity_id, name, kind, at, state in changes:
        timelines.setdefault(entity_id, []).append((at, state))
        names[entity_id] = (name, kind)
    people = [e for e, (_, kind) in names.items() if kind == "person"]
    things = [e for e, (_, kind) in names.items() if kind in LEFT_ON]
    if not people or not things:
        return []

    def state_at(entity_id: str, moment: float) -> str | None:
        return next((s for at, s in reversed(timelines[entity_id]) if at <= moment), None)

    start = now - DAYS * 86400
    days: dict[str, set[str]] = {e: set() for e in things}
    looked: set[str] = set()
    moment = start - start % SAMPLE + SAMPLE
    while moment < now:
        if all(state_at(p, moment) == "no" for p in people):  # everyone away, known
            day = datetime.datetime.fromtimestamp(moment, zone).date().isoformat()
            looked.add(day)
            for e in things:
                if state_at(e, moment) == "yes" and state_at(e, moment - 600) == "yes":
                    days[e].add(day)  # on for ten minutes while everyone was away
        moment += SAMPLE
    found = [{"entity_id": e, "name": names[e][0][:60], "kind": names[e][1], "hour": -1,
              "times": len(days[e]), "of": len(looked)}
             for e in things if len(days[e]) >= MIN_DAYS]
    return sorted(found, key=lambda f: -f["times"])[:10]


# What is unusual right now: open or unlocked at an hour it never is.
UNUSUAL_DAYS = 28
MIN_KNOWN = 14  # days its state at that hour is known, before "never" means anything
SETTLED = 600  # open this long, so passing through a door is not unusual
LOOKS = (0, 1200, 2400)  # each hour is looked at three times


def unusual(changes: Iterable[tuple[str, str, str, float, str]], zone: ZoneInfo,
            now: float) -> list[dict]:
    """Doors, windows, garage doors, and locks open or unlocked now, for at least ten minutes,
    at an hour of the day when, in the last four weeks, they never were. Code only (B2: an
    unknown state never counts as closed or locked, nor as open)."""
    by_entity: dict[str, list[tuple[float, str]]] = {}
    names: dict[str, tuple[str, str]] = {}
    for entity_id, name, kind, at, state in changes:
        if kind in KINDS:
            by_entity.setdefault(entity_id, []).append((at, state))
            names[entity_id] = (name, kind)
    here = datetime.datetime.fromtimestamp(now, zone)
    found = []
    for entity_id, timeline in by_entity.items():
        last_at, last = timeline[-1]
        if last != OPEN or now - last_at < SETTLED:
            continue
        open_days = known = 0
        for back in range(1, UNUSUAL_DAYS + 1):
            day = (here - datetime.timedelta(days=back)).date()
            start = datetime.datetime.combine(day, datetime.time(here.hour), zone).timestamp()
            seen = [next((s for at, s in reversed(timeline) if at <= start + look), None)
                    for look in LOOKS]
            if any(s in ("yes", "no") for s in seen):
                known += 1
                open_days += any(s == OPEN for s in seen)
        if known >= MIN_KNOWN and open_days == 0:
            name, kind = names[entity_id]
            found.append({"entity_id": entity_id, "name": name[:60], "kind": kind,
                          "hour": here.hour, "days": known, "since": last_at})
    return found[:10]


def unusual_text(item: dict) -> str:
    """Fixed words: what is open, and how BRAM knows it is unusual."""
    if "text" in item:
        return item["text"]
    what = "unlocked" if item["kind"] == "lock" else "open"
    hour = datetime.time(item["hour"]).strftime("%I %p").lstrip("0")
    return (f"{item['name']} is {what} at {hour}. In the last {item['days']} days it was never "
            f"{what} at this hour.")


# An appliance running far longer than it usually does: an oven, a cooktop, a washer.
RUNS = re.compile(r"\b(?:running|run|cooking|baking|broiling|preheat\w*|heating|washing|drying|"
                  r"rinsing|spinning|cleaning|mowing|defrost\w*|sanitiz\w*|steaming)\b")
STOPPED = re.compile(r"\b(?:not running|idle|off|ready|finished|done|paused|stopped|standby|"
                     r"complete\w*|end)\b")
# Plain "on" counts only for an appliance, or something named like one.
ON_NAMES = re.compile(r"\b(?:cooktop|stove|oven|range|burner|washer|dryer|dishwasher|kettle|"
                      r"fryer|iron|heater)\b")
UNKNOWN_STATES = ("", "unknown", "unavailable", "none")
# Parts of a cooking appliance that are not it cooking: its lamp, a setting, its connection.
NOT_COOKING = re.compile(r"smart control|child lock|lamp|light|door|pan detected|hot surface|"
                         r"cloud|energy saving|sound|update|alarm|remote|wi-?fi", re.I)
MIN_RUNS = 5  # finished runs of the same kind before "usually" means anything
LONGER = 2  # times its usual length
AT_LEAST = 1200  # and at least twenty minutes past it, so short things are not news


def run_state(state: str, name: str, kind: str) -> str:
    """run:<what it is doing> while it runs, stop when it is not, unknown when unknown (B2)."""
    said = " ".join(state.lower().replace("_", " ").split())[:40]
    if said in UNKNOWN_STATES:
        return "unknown"
    if kind == "cooking" and NOT_COOKING.search(name):
        return "stop"
    if kind == "cooking" and said == "active":  # an oven on says active, such as a Samsung's
        return f"run:{said}"
    if STOPPED.search(said):
        return "stop"
    if RUNS.search(said) or said == "on" and (kind in ("appliance", "cooking")
                                               or ON_NAMES.search(name.lower())):
        return f"run:{said}"
    return "stop"


def _length(seconds: float) -> str:
    minutes = round(seconds / 60)
    if minutes < 60:
        return f"{minutes} min"
    hours, minutes = divmod(minutes, 60)
    return f"{hours} h {minutes} min" if minutes else f"{hours} h"


def long_runs(changes: Iterable[tuple[str, str, float, str]], now: float) -> list[dict]:
    """From changes (entity, name, at, state), in time order per entity: what is running now
    far longer than its finished runs of the same kind in the last four weeks. A run cut by an
    unknown state is never counted (B2). Code only."""
    by_entity: dict[str, list[tuple[float, str]]] = {}
    names: dict[str, str] = {}
    for entity_id, name, at, state in changes:
        by_entity.setdefault(entity_id, []).append((at, state))
        names[entity_id] = name
    found = []
    for entity_id, timeline in by_entity.items():
        at, state = timeline[-1]
        if not state.startswith("run:"):
            continue
        took = [end - start for (start, was), (end, then) in pairwise(timeline)
                if was == state and then != "unknown" and now - start < UNUSUAL_DAYS * 86400
                and end - start >= 60]
        if len(took) < MIN_RUNS:
            continue
        usual, running = statistics.median(took), now - at
        if running > max(LONGER * usual, usual + AT_LEAST):
            found.append({"entity_id": entity_id, "text": (
                f"{names[entity_id][:60]}: {state[4:]} for {_length(running)}. It usually lasts "
                f"about {_length(usual)}, from the last {len(took)} times.")})
    return found[:10]


# A reading far outside the range it has kept at this hour of the day, for twenty minutes.
STAY_OUT = 4  # five-minute readings in a row


def _number(value: float, unit: str) -> str:
    shown = f"{value:,.0f}" if abs(value) >= 100 else f"{value:.1f}".rstrip("0").rstrip(".")
    if unit in ("%", "\u00b0F", "\u00b0C"):
        return f"{shown}{unit}"
    return f"{shown} {unit}".strip()


def unusual_readings(hourly: Iterable[tuple[int, str, str, float, float, float]],
                     recent: dict[int, list[float]], zone: ZoneInfo,
                     now: float) -> list[dict]:
    """From hourly rows (device, name, unit, at, lo, hi) and each device's latest five-minute
    averages, oldest first: readings well above or below everything they were at this hour in
    the last four weeks, for the last twenty minutes. Code only."""
    hour = datetime.datetime.fromtimestamp(now, zone).hour
    ranges: dict[int, list[tuple[float, float]]] = {}
    names: dict[int, tuple[str, str]] = {}
    for device, name, unit, at, lo, hi in hourly:
        if lo is None or hi is None or now - at > UNUSUAL_DAYS * 86400:
            continue
        if datetime.datetime.fromtimestamp(at, zone).hour == hour:
            ranges.setdefault(device, []).append((lo, hi))
            names[device] = (name, unit)
    found = []
    for device, seen in ranges.items():
        last = recent.get(device, [])[-STAY_OUT:]
        if len(seen) < MIN_KNOWN or len(last) < STAY_OUT:
            continue
        low, high = min(lo for lo, _ in seen), max(hi for _, hi in seen)
        margin = max((high - low) * .25, abs(high) * .05, .5)
        name, unit = names[device]
        if all(v > high + margin for v in last):
            side, edge = "above", high
        elif all(v < low - margin for v in last):
            side, edge = "below", low
        else:
            continue
        at = datetime.time(hour).strftime("%I %p").lstrip("0")
        found.append({"device": device, "text": (
            f"{name} is {_number(last[-1], unit)} at {at}. In the last {len(seen)} days it was "
            f"never {side} {_number(edge, unit)} at this hour.")})
    return found[:10]
