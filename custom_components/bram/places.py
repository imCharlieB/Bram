"""Where the people the owner chose are, in distances and directions, and places near them.

Exact coordinates never leave Home Assistant: the server gets distances, a direction, and zone
or place names. Off until the owner chooses people under Privacy. Looking a place up by name
asks OpenStreetMap, an outside service, and has its own switch, off by default (E1).
"""
from __future__ import annotations

import datetime
import math
from typing import Any

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.recorder import get_instance
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_system import METRIC_SYSTEM

CONF_LOCATE = "locate"  # person entities the owner chose
CONF_MAP = "map_lookup"  # may ask OpenStreetMap for a place by name
SEARCH = "https://nominatim.openstreetmap.org/search"
AGENT = "BRAM home assistant integration"  # no personal details (OpenStreetMap asks for one)
BEFORE = datetime.timedelta(minutes=10)  # where they were, for the direction
MOVED = 0.2  # km: less than this is not moving
CORRIDOR = 3.0  # km either side of the straight way home that counts as on the way
MAX_PLACES = 5


def _km(a: tuple[float, float], b: tuple[float, float]) -> float:
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 6371 * 2 * math.asin(min(1.0, math.sqrt(h)))


def _flat(point: tuple[float, float], home: tuple[float, float]) -> tuple[float, float]:
    """Kilometres east and north of home: flat is close enough over a drive home."""
    return ((point[1] - home[1]) * 111.32 * math.cos(math.radians(home[0])),
            (point[0] - home[0]) * 110.57)


def _along(place: tuple[float, float], person: tuple[float, float],
           home: tuple[float, float]) -> tuple[float, float]:
    """How far along the straight line from home toward the person a place is, and how far
    to the side of that line, in kilometres."""
    px, py = _flat(person, home)
    qx, qy = _flat(place, home)
    length = math.hypot(px, py) or 1e-9
    return (qx * px + qy * py) / length, abs(qx * py - qy * px) / length


def _point(state: State | None) -> tuple[float, float] | None:
    if state is None:
        return None
    lat, lon = state.attributes.get("latitude"), state.attributes.get("longitude")
    if isinstance(lat, (int, float)) and isinstance(lon, (int, float)):
        return float(lat), float(lon)
    return None


def _home(hass: HomeAssistant) -> tuple[float, float]:
    return float(hass.config.latitude), float(hass.config.longitude)


def _say(hass: HomeAssistant, km: float) -> str:
    if hass.config.units is METRIC_SYSTEM:
        return f"{km:.1f} km"
    return f"{km * 0.621371:.1f} miles"


async def _earlier(hass: HomeAssistant, entity_id: str) -> tuple[float, float] | None:
    """Where a person was about ten minutes ago, from Home Assistant's own history."""
    if "recorder" not in hass.config.components:
        return None
    from homeassistant.components.recorder import history as recorded

    start = dt_util.utcnow() - BEFORE
    found = await get_instance(hass).async_add_executor_job(
        lambda: recorded.state_changes_during_period(
            hass, start - datetime.timedelta(minutes=5), start, entity_id=entity_id,
            include_start_time_state=True))
    states = found.get(entity_id, [])
    return _point(states[-1]) if states else None


async def where(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Any]:
    chosen = entry.options.get(CONF_LOCATE, [])
    if not chosen:
        return {"error": "off"}
    home, people = _home(hass), []
    for entity_id in chosen:
        state = hass.states.get(entity_id)
        if state is None:
            continue
        found: dict[str, Any] = {"name": state.name, "at": state.state}
        if (now := _point(state)) is not None and state.state != "home":
            away = _km(now, home)
            found["from_home"] = _say(hass, away)
            if (then := await _earlier(hass, entity_id)) is not None:
                change = _km(then, home) - away
                found["heading"] = ("toward home" if change > MOVED else "away from home"
                                    if change < -MOVED else "not moving much")
        people.append(found)
    return {"people": people}


async def near(hass: HomeAssistant, entry: ConfigEntry, text: str) -> dict[str, Any]:
    """A place by name near a chosen person: how far, and whether it is behind them on the
    straight way home. Only the place's name and an area around them are sent."""
    if not entry.options.get(CONF_MAP):
        return {"error": "off"}
    chosen = entry.options.get(CONF_LOCATE, [])
    home, places = _home(hass), []
    for entity_id in chosen:
        state = hass.states.get(entity_id)
        if (spot := _point(state)) is None or state is None or state.state == "home":
            continue
        # The box around them and home, made a little bigger and rounded, so no exact spot.
        south, north = sorted((spot[0], home[0]))
        west, east = sorted((spot[1], home[1]))
        pad = 0.1
        box = ",".join(f"{v:.2f}" for v in (west - pad, north + pad, east + pad, south - pad))
        try:
            async with async_get_clientsession(hass).get(
                    SEARCH, params={"q": text[:80], "format": "jsonv2", "viewbox": box,
                                    "bounded": "1", "limit": "10"},
                    headers={"User-Agent": AGENT}, timeout=aiohttp.ClientTimeout(total=10),
            ) as response:
                found = await response.json() if response.status == 200 else []
        except (aiohttp.ClientError, TimeoutError, ValueError):
            return {"error": "failed"}
        away = _km(spot, home)
        for item in found if isinstance(found, list) else []:
            try:
                place = (float(item["lat"]), float(item["lon"]))
            except (KeyError, TypeError, ValueError):
                continue
            from_home, from_them = _km(place, home), _km(place, spot)
            along, side = _along(place, spot, home)
            places.append({
                "name": str(item.get("display_name", text))[:120], "person": state.name,
                "from_home": _say(hass, from_home), "from_them": _say(hass, from_them),
                # Near the straight line between them and home, or the way they came.
                "on_the_way": side <= CORRIDOR and along >= 0,
                "behind": along > away, "sort": from_them})
    places.sort(key=lambda p: p.pop("sort"))
    return {"places": places[:MAX_PLACES]}
