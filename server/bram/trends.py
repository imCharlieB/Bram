"""Heating and cooling working harder than it used to, for the same weather. Code only.

Each day, a system's run time is divided by how far the outside was from what it was set to:
hours of cooling for each degree it was warmer outside than the setting. The last 7 full days
are compared with the 4 weeks before them. A clear rise, for the same weather, is how a dirty
filter, low refrigerant, or a failing part often first shows.
"""
from __future__ import annotations

import datetime
import statistics

DAYS = 35  # the last week and the four before it
RECENT = 7
MIN_RECENT, MIN_BEFORE = 3, 10  # days with real work to do, before comparing
MIN_GAP = 3.0  # degrees between outside and the setting, so the day is a real test
HARDER = 1.3  # 30% more run time for each degree
WORK = {"cooling": "cool", "heating": "heat"}


def _set(targets: dict[str, float], action: str) -> float | None:
    """The setting it spent most of the day at: for a range, the edge that action works to."""
    for setting, _ in sorted(targets.items(), key=lambda kv: -kv[1]):
        parts = setting.split(" to ")
        try:
            values = [float(p) for p in parts]
        except ValueError:
            continue
        return max(values) if action == "cooling" else min(values)
    return None


def working_harder(days: list[dict], today: datetime.date) -> list[dict]:
    """From climate_days rows (newest first): systems that ran clearly longer for each degree
    in the last 7 full days than in the 4 weeks before. Days not fully seen are left out."""
    per: dict[tuple[str, str], dict[str, list[float]]] = {}
    for day in days:
        if day["cut"] or day["outside"] is None:
            continue
        ago = (today - datetime.date.fromisoformat(day["day"])).days
        if ago < 1:
            continue  # today is not over
        for action in WORK:
            ran = day["seconds"].get(action, 0) / 3600
            setting = _set(day["targets"], action)
            if setting is None:
                continue
            gap = day["outside"] - setting if action == "cooling" else setting - day["outside"]
            if gap < MIN_GAP or ran <= 0:
                continue
            side = "recent" if ago <= RECENT else "before"
            per.setdefault((day["name"], action), {"recent": [], "before": []})[side].append(
                ran / gap)
    found = []
    for (name, action), seen in per.items():
        if len(seen["recent"]) < MIN_RECENT or len(seen["before"]) < MIN_BEFORE:
            continue
        now, then = statistics.median(seen["recent"]), statistics.median(seen["before"])
        if then > 0 and now / then >= HARDER:
            found.append({"name": name, "action": action, "more": round((now / then - 1) * 100),
                          "days": len(seen["recent"]), "before": len(seen["before"])})
    return sorted(found, key=lambda f: -f["more"])


def harder_text(item: dict) -> str:
    what = "cooling" if item["action"] == "cooling" else "heating"
    return (f"{item['name']} ran {item['more']}% longer {what} for the same weather in the last "
            f"week than in the {item['before']} days before. A dirty filter or a failing part "
            "can do this.")
