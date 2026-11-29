"""Quiet nights and how long doors stay open, worked out from history. Code only, no model.

The one record of what happened is history. Home Assistant gets these summaries and only
suggests; the owner decides (F4).
"""
from __future__ import annotations

import datetime
from collections.abc import Iterable
from zoneinfo import ZoneInfo

START = 18  # a night is looked at from 6 PM until noon
STEP = 5  # minutes
STEPS = 18 * 60 // STEP
MIN_SEEN = STEPS * 9 // 10  # otherwise the night was not watched well enough
MIN_QUIET, MAX_QUIET = 180, 720
KEEP_DAYS = 60
BUSY_UNTIL, BUSY_HOURS = 6, 4  # busy in 4 of the hours from midnight to 6 AM
MAX_OPENS = 200
KINDS = ("motion", "light", "opening", "lock", "asleep")
# With pets, motion says nothing about the people, nor does a light that motion turned on.
MOTION_LIGHT = 120  # seconds from motion in a room to its light coming on
KNOWN = ("yes", "no")


def quiet_gap(active: Iterable[int]) -> list[int] | None:
    """The longest stretch with nothing happening, between two things that did."""
    points = sorted(set(active))
    gaps = [((b - a) * STEP, a, b) for a, b in zip(points, points[1:], strict=False)]
    if not gaps:
        return None
    size, start, end = max(gaps)
    # Too short is not a night; too long is an empty home or a missed evening.
    return [start * STEP, end * STEP] if MIN_QUIET <= size <= MAX_QUIET else None


def restless(changes: Iterable[tuple[int, str, float, str]], zone: ZoneInfo) -> set[int]:
    """Sensors busy through most nights, such as a presence sensor that sees someone breathe
    in bed. Left out of the quiet, found by BRAM itself, so they cannot hide every night."""
    hours: dict[int, dict[datetime.date, set[int]]] = {}
    last: dict[int, str] = {}
    for device, kind, at, state in changes:
        before, last[device] = last.get(device), state
        if before not in KNOWN or state not in KNOWN or before == state or (
                kind == "motion" and state == "no") or kind == "asleep":
            continue
        when = datetime.datetime.fromtimestamp(at, zone)
        if when.hour < BUSY_UNTIL:
            hours.setdefault(device, {}).setdefault(when.date(), set()).add(when.hour)
    found = set()
    for device, nights in hours.items():
        busy = sum(1 for h in nights.values() if len(h) >= BUSY_HOURS)
        if busy >= 3 and busy * 2 >= len(nights):
            found.add(device)
    return found


def _for_people(changes: list[tuple[int, str, float, str]],
                areas: dict[int, str]) -> list[tuple[int, str, float, str]]:
    """With pets: no motion, and no light that motion in its room turned on, nor its turning
    off again. Lights, doors, locks, and the bedtime helper are what people do."""
    moved: list[tuple[float, str]] = sorted(
        (at, areas.get(d, "")) for d, kind, at, state in changes
        if kind == "motion" and state == "yes" and areas.get(d))
    kept, by_motion = [], set()
    for device, kind, at, state in changes:
        if kind == "motion":
            continue
        if kind == "light":
            room = areas.get(device, "")
            if state == "yes" and room and any(
                    0 <= at - when <= MOTION_LIGHT and where == room for when, where in moved):
                by_motion.add(device)
                continue
            if device in by_motion:
                if state != "yes":
                    by_motion.discard(device)
                continue
        kept.append((device, kind, at, state))
    return kept


def summarize(changes: Iterable[tuple[int, str, float, str]], seen: Iterable[int],
              zone: ZoneInfo, now: float, why: dict | None = None, *,
              pets: bool = False,
              areas: dict[int, str] | None = None) -> dict[str, dict[str, list[int]]]:
    """From changes (device, kind, at, state) in time order per device, and the 5-minute
    slots the server was watching, each finished night's quiet stretch and each finished
    day's door openings in minutes. Lights count only with pets, in place of motion."""
    changes = list(changes)
    changes = (_for_people(changes, areas or {}) if pets
               else [c for c in changes if c[1] != "light"])
    ignored = restless(changes, zone)
    today = datetime.datetime.fromtimestamp(now, zone).date()
    active: list[float] = []
    opens: dict[str, list[int]] = {}
    last: dict[int, str] = {}
    opened: dict[int, float] = {}
    beds: list[tuple[float, float]] = []  # bedtime helper on, then off
    bed_on: dict[int, float] = {}
    for device, kind, at, state in changes:
        if kind == "asleep":
            before, last[device] = last.get(device), state
            if state == "yes" and before != "yes":
                bed_on[device] = at
            elif state == "no" and (began := bed_on.pop(device, None)) is not None:
                beds.append((began, at))
            elif state not in KNOWN:
                bed_on.pop(device, None)  # unknown is never waking up (B2)
            continue
        before, last[device] = last.get(device), state
        if before not in KNOWN or state not in KNOWN or before == state:
            if state not in KNOWN:
                opened.pop(device, None)  # unknown is never a closing (B2)
            continue
        if not (kind == "motion" and state == "no") and device not in ignored:
            active.append(at)
        if kind != "opening":
            continue
        if state == "yes":
            opened[device] = at
        elif (since := opened.pop(device, None)) is not None:
            day = datetime.datetime.fromtimestamp(at, zone).date()
            if day < today:
                minutes = opens.setdefault(day.isoformat(), [])
                if len(minutes) < MAX_OPENS:
                    minutes.append(max(1, round((at - since) / 60)))
    slots = set(seen)
    nights: dict[str, list[int]] = {}
    unwatched = no_quiet = 0
    for back in range(1, KEEP_DAYS + 1):
        day = today - datetime.timedelta(days=back)
        start = datetime.datetime.combine(day, datetime.time(START), zone).timestamp()
        end = datetime.datetime.combine(day + datetime.timedelta(days=1), datetime.time(12),
                                        zone).timestamp()
        if end > now:
            continue
        watched = sum(1 for s in range(int(start // 300) * 300, int(end), 300) if s in slots)
        if watched < MIN_SEEN:
            unwatched += 1 if watched else 0
            continue
        # The owner's bedtime helper says it best: on at bedtime, off on waking.
        slept = [(a, b) for a, b in beds if start <= a and b <= end
                 and MIN_QUIET <= (b - a) / 60 <= MAX_QUIET]
        if slept:
            began, woke = min(a for a, _ in slept), max(b for _, b in slept)
            nights[day.isoformat()] = [round((began - start) / 60), round((woke - start) / 60)]
            continue
        steps = [int((t - start) // (STEP * 60)) for t in active if start <= t < end]
        if gap := quiet_gap(steps):
            nights[day.isoformat()] = gap
        else:
            no_quiet += 1
    if why is not None:
        why.update({"unwatched": unwatched, "no_quiet": no_quiet, "ignored": sorted(ignored)})
    oldest = (today - datetime.timedelta(days=KEEP_DAYS)).isoformat()
    return {"nights": nights, "opens": {d: v for d, v in opens.items() if d >= oldest}}
