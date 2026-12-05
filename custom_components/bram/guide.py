"""BRAM's setup guide: what Home Assistant can offer it, and the owner's choices, applied.

The guide runs on BRAM's page. It asks what BRAM needs to know here (which phones, what to
watch, night hours, which checks) and the owner confirms it there with their password. Only
these settings can be changed this way, each one checked, and every change is written to Home
Assistant's log (A10, as the owner decided on 2026-12-05).
"""
from __future__ import annotations

import logging
import re
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .camera_watch import RULES as CAMERA_RULES
from .const import (
    CONF_ENTITIES,
    CONF_HISTORY,
    CONF_LEARN,
    CONF_PHONES,
    CONF_PRINTERS,
    CONF_PROBLEM_WATCH,
    CONF_PROBLEMS,
    GROUPS,
)
from .discover import find
from .feed import kind_of
from .house_rules import RULES as HOUSE_RULES
from .notifier import owners, phones

_LOGGER = logging.getLogger(__name__)
# The switches the guide may set, and nothing else.
SWITCHES = (*HOUSE_RULES, *CAMERA_RULES, CONF_LEARN, CONF_PROBLEM_WATCH, CONF_PRINTERS,
            CONF_HISTORY, CONF_PROBLEMS)
TIMES = ("night_from", "night_to", "quiet_from", "quiet_to")
TIME = re.compile(r"([01]\d|2[0-3]):[0-5]\d:[0-5]\d")
STAGES = ("messages", "lights")  # lights: BRAM may turn lights on and off when asked
MAX_FOUND = 400


def _area(hass: HomeAssistant, entity_id: str) -> str:
    entry = er.async_get(hass).async_get(entity_id)
    device = dr.async_get(hass).async_get(entry.device_id) if entry and entry.device_id else None
    area_id = (entry.area_id if entry else None) or (device.area_id if device else None)
    area = ar.async_get(hass).async_get_area(area_id) if area_id else None
    return area.name if area else ""


async def info(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Any]:
    """The phones and devices Home Assistant has, and what BRAM's settings are now."""
    known = await owners(hass)
    found = find(hass, [g for g in GROUPS if g != "other"], [])
    chosen = list(entry.options.get(CONF_ENTITIES, []))
    devices = []
    for entity_id in dict.fromkeys([*chosen, *found]):
        state = hass.states.get(entity_id)
        if state is None:
            continue
        kind = kind_of(entity_id, state.attributes.get("device_class")) or "other"
        devices.append({"entity_id": entity_id, "name": str(state.name)[:80], "kind": kind,
                        "what": _what(kind, entity_id, str(state.name),
                                      state.attributes.get("device_class")),
                        "area": _area(hass, entity_id)[:40]})
    options = entry.options
    return {
        "phones": [{"id": p, "person": known.get(p, ("", False))[0][:60]}
                   for p in phones(hass)],
        "devices": devices[:MAX_FOUND],
        # What BRAM recommends watching, from scratch: ticked for the owner, the rest theirs.
        "suggested": recommend(hass, devices),
        "settings": {
            CONF_PHONES: list(options.get(CONF_PHONES, [])),
            CONF_ENTITIES: chosen,
            **{k: options.get(k, "") for k in TIMES},
            "stage": options.get("stage", "messages"),
            **{k: bool(options.get(k, False)) for k in SWITCHES},
        },
    }


# Readings that are not the room's own: a thermostat's setting, a leak sensor's thermometer.
NOT_THE_ROOM = re.compile(r"target|set ?point|cooling|heating|leak|water|battery|cpu|chip|"
                          r"processor|internal|device|ups\b|router|printer|nozzle|bed temp|"
                          r"freezer|fridge|oven|stove|range|cooktop", re.I)
# A phone, a watch, or a test sensor says where someone is, not who is in the room.
NOT_A_ROOM_SENSOR = re.compile(r"phone|ultra|pixel|iphone|galaxy|watch|tablet|test", re.I)
ALWAYS = ("person", "lock", "opening", "leak", "smoke", "co", "gas", "heat", "hazard",
          "climate", "appliance", "valve")


def _what(kind: str, entity_id: str, name: str, device_class: object) -> str:
    """What a device is, in a word anyone knows."""
    if entity_id.startswith("weather."):
        return "Weather"
    if kind == "opening":
        lowered = f"{device_class} {name}".lower()
        return ("Garage door" if "garage" in lowered else "Window" if "window" in lowered
                else "Gate" if "gate" in lowered else "Door")
    return {"person": "Person", "lock": "Lock", "leak": "Water leak", "smoke": "Smoke",
            "co": "Carbon monoxide", "gas": "Gas", "heat": "Heat", "hazard": "Safety",
            "climate": "Thermostat", "temperature": "Temperature", "humidity": "Humidity",
            "motion": "Motion", "cooking": "Stove", "appliance": "Appliance", "valve": "Valve",
            "light": "Light", "switch": "Switch", "fan": "Fan", "media": "Speaker or TV",
            "satellite": "Voice assistant"}.get(
                "temperature" if entity_id.startswith("weather.") else kind, "Other")


def recommend(hass: HomeAssistant, devices: list[dict[str, Any]]) -> list[str]:
    """What BRAM would watch, from scratch, room by room: every door, window, lock, and safety
    sensor, the thermostat, the stove and appliances, and one temperature, one humidity, and
    one motion sensor a room. Not lights, switches, or speakers: those are the owner's to add."""
    registry = er.async_get(hass)
    picked: list[str] = []
    best: dict[tuple[str, str], tuple[int, str]] = {}  # (room, kind): (rank, entity)
    devices_with_humidity = {registry.async_get(d["entity_id"]).device_id for d in devices
                             if d["kind"] == "humidity" and registry.async_get(d["entity_id"])}
    for device in devices:
        entity_id, kind, name = device["entity_id"], device["kind"], device["name"]
        if kind in ALWAYS or entity_id.startswith("weather."):
            picked.append(entity_id)
        elif kind == "cooking":
            # The stove's own states, such as a burner's or the oven's, not its 30 settings.
            if (entity_id.split(".", 1)[0] in ("sensor", "binary_sensor")
                    and re.search(r"state|running", name, re.I)
                    and not re.search(r"hot surface|smart control|child lock", name, re.I)):
                picked.append(entity_id)
        elif kind in ("temperature", "humidity") and not NOT_THE_ROOM.search(name):
            entry = registry.async_get(entity_id)
            # A room sensor reads both: the one with humidity beside it is the room's own.
            rank = 0 if entry and entry.device_id in devices_with_humidity else 1
            key = (device["area"], kind)
            if key not in best or rank < best[key][0]:
                best[key] = (rank, entity_id)
        elif kind == "motion" and not NOT_A_ROOM_SENSOR.search(name):
            rank = 0 if re.search(r"presence|occupancy", name, re.I) else 1
            key = (device["area"], kind)
            if key not in best or rank < best[key][0]:
                best[key] = (rank, entity_id)
    return list(dict.fromkeys([*picked, *(e for _, e in best.values())]))


def apply(hass: HomeAssistant, entry: ConfigEntry, wanted: object) -> dict[str, Any]:
    """The owner's choices from the guide. Anything not allowed, or not valid, refuses all."""
    if not isinstance(wanted, dict) or not wanted:
        return {"result": "refused", "reason": "nothing to change"}
    found: dict[str, Any] = {}
    all_phones = set(phones(hass))
    for key, value in wanted.items():
        if key in SWITCHES and isinstance(value, bool):
            found[key] = value
        elif key in TIMES and isinstance(value, str) and (value == "" or TIME.fullmatch(value)):
            found[key] = value
        elif key == "stage" and value in STAGES:
            found[key] = value
        elif (key == CONF_PHONES and isinstance(value, list) and len(value) <= 20
              and all(isinstance(p, str) and p in all_phones for p in value)):
            found[key] = list(dict.fromkeys(value))
        elif (key == CONF_ENTITIES and isinstance(value, list) and len(value) <= MAX_FOUND
              and all(isinstance(e, str) and (s := hass.states.get(e)) is not None
                      and kind_of(e, s.attributes.get("device_class")) for e in value)):
            found[key] = list(dict.fromkeys(value))
        else:
            return {"result": "refused", "reason": f"cannot set {str(key)[:40]}"}
    before = dict(entry.options)
    changed = [k for k, v in found.items() if before.get(k) != v]
    if not changed:
        return {"result": "done", "reason": "nothing changed"}
    for key in changed:
        # Home Assistant's log: every change BRAM's setup made, and to what (A10).
        shown = (f"{len(found[key])} chosen" if isinstance(found[key], list)
                 else repr(found[key]))
        _LOGGER.warning("BRAM's setup guide changed %s to %s", key, shown)
    hass.config_entries.async_update_entry(entry, options={**before, **found})
    hass.config_entries.async_schedule_reload(entry.entry_id)
    return {"result": "done", "reason": f"{len(changed)} settings changed"}
