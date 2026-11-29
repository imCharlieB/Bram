"""Energy and water use, from the hourly history: per day, per meter. Code only, no model."""
from __future__ import annotations

import datetime
import re
from collections.abc import Iterable
from zoneinfo import ZoneInfo

# Totals that only go up (a meter), in the unit they are shown in, and their scale to it.
TOTALS = {"kWh": ("kWh", 1.0), "Wh": ("kWh", .001), "MWh": ("kWh", 1000.0),
          "gal": ("gal", 1.0), "L": ("L", 1.0), "m³": ("m³", 1.0), "ft³": ("ft³", 1.0)}
# Power now: each hour's average is that hour's energy.
POWER = {"W": .001, "kW": 1.0}
DAYS = 15  # today, and two full weeks before it
_WORDS = re.compile(r"\b(energy|power|consumption|usage|total|today|current|watts?)\b", re.I)


def _base(name: str) -> str:
    """Washer power and Washer energy are the same thing measured two ways."""
    return " ".join(_WORDS.sub(" ", name.lower()).split())


def per_day(hourly: Iterable[tuple[int, str, str, float, float, float, float]],
            zone: ZoneInfo, now: float, days: int = DAYS) -> list[dict]:
    """From hourly rows (device, name, unit, at, lo, avg, hi): each meter's use on each of the
    last days, newest first. A meter that went back to zero is counted from where it restarted,
    and a power reading counts as energy over each hour it was seen."""
    today = datetime.datetime.fromtimestamp(now, zone).date()
    first = today - datetime.timedelta(days=days - 1)
    rows: dict[int, list] = {}
    about: dict[int, tuple[str, str]] = {}
    for device, name, unit, at, lo, avg, hi in hourly:
        if unit in TOTALS or unit in POWER:
            rows.setdefault(device, []).append((at, lo, avg, hi))
            about[device] = (name, unit)
    totals = {_base(about[d][0]) for d in rows if about[d][1] in TOTALS}
    found = []
    for device, seen in rows.items():
        name, unit = about[device]
        if unit in POWER and _base(name) in totals:
            continue  # its meter already counts it
        seen.sort()
        used: dict[datetime.date, float] = {}
        hours: dict[datetime.date, int] = {}
        last = None
        for at, lo, avg, hi in seen:
            day = datetime.datetime.fromtimestamp(at, zone).date()
            if day < first:
                last = hi
                continue
            if unit in POWER:
                amount = max(avg, 0) * POWER[unit]
            else:
                amount = max(hi - lo, 0)
                if last is not None and lo > last:
                    amount += lo - last  # what went by between hours
                amount *= TOTALS[unit][1]
                last = hi
            used[day] = used.get(day, 0) + amount
            hours[day] = hours.get(day, 0) + 1
        if not used:
            continue
        shown = "kWh" if unit in POWER else TOTALS[unit][0]
        series = [round(used.get(today - datetime.timedelta(days=i), 0), 3) for i in range(days)]
        counted = [hours.get(today - datetime.timedelta(days=i), 0) for i in range(days)]
        found.append({"name": name, "unit": shown, "days": series, "hours": counted,
                      "from_power": unit in POWER})
    found.sort(key=lambda m: (m["unit"] != "kWh", -sum(m["days"][1:8])))
    return found


def week(meter: dict) -> tuple[float, float | None]:
    """The last 7 full days' use, and the 7 days before, or None when those were not fully
    seen. Today is left out: half a day would always look like less."""
    now, before = sum(meter["days"][1:8]), meter["days"][8:15]
    full = len(before) == 7 and all(h >= 20 for h in meter["hours"][8:15])
    return now, (sum(before) if full else None)


def _amount(value: float, unit: str) -> str:
    shown = f"{value:,.0f}" if value >= 100 else f"{value:.1f}".rstrip("0").rstrip(".")
    return f"{shown or '0'} {unit}"


def usage_text(meter: dict) -> str:
    """Fixed words for one meter, for chat and the page."""
    this, last = week(meter)
    text = (f"{meter['name']}: {_amount(meter['days'][0], meter['unit'])} today, "
            f"{_amount(meter['days'][1], meter['unit'])} yesterday, "
            f"{_amount(this, meter['unit'])} in the last 7 days")
    if last:
        change = (this - last) / last * 100
        if abs(change) < 5:
            text += ", about the same as the 7 days before"
        else:
            more = "more" if change > 0 else "less"
            text += f", {abs(change):.0f}% {more} than the 7 days before"
    if meter["from_power"]:
        text += " (worked out from its power readings)"
    return text
