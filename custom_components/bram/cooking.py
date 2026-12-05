"""Cooking appliances: a range, an oven, a cooktop.

Everything on one is a cooking reading, never a fire alarm, a room's temperature, or a door of
the house: a burner's hot surface is cooking, the oven at 350 is cooking, and its door is the
oven's. The device is known by its name or model, such as a Samsung range.
"""
from __future__ import annotations

import re

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

NAMED = re.compile(r"(?:^|[^a-z])(?:range|stove|oven|ovens|cooktop|hob|cooker)(?:[^a-z]|$)", re.I)
RUNS = re.compile(r"\b(?:on|active|running|run|cooking|baking|broiling|preheat\w*|heating|roasting|"
                  r"grilling|warming|keep warm)\b")
STOPPED = re.compile(r"\b(?:not running|off|idle|ready|finished|done|paused|stopped|standby|"
                     r"complete\w*|end)\b")
# Parts that are not the appliance cooking: settings, its lamp, its door, its connection.
NOT_COOKING = re.compile(r"smart control|child lock|lamp|light|door|pan detected|hot surface|"
                         r"cloud|energy saving|sound|update|alarm|remote|wi-?fi", re.I)
# Entities that belong to a cooking appliance, found from Home Assistant's registries.
ENTITIES: set[str] = set()


def refresh(hass: HomeAssistant) -> None:
    devices, entities = dr.async_get(hass), er.async_get(hass)
    by_device: dict[str, set[str]] = {}
    for entry in entities.entities.values():
        if entry.device_id:
            by_device.setdefault(entry.device_id, set()).add(entry.entity_id)
    found = set()
    for device_id, owned in by_device.items():
        device = devices.async_get(device_id)
        if device is None:
            continue
        words = " ".join(str(w) for w in (device.name_by_user, device.name, device.model,
                                           getattr(device, "model_id", None)) if w)
        if NAMED.search(words):
            found |= owned
    ENTITIES.clear()
    ENTITIES.update(found)


def running(entity_id: str, name: str, state: str) -> bool:
    """Whether this part of a cooking appliance says it is cooking. Only its state sensors
    count, not a switch, its lamp, or a setting. Unknown is not on, nor off (B2)."""
    if entity_id.split(".", 1)[0] not in ("sensor", "binary_sensor") or NOT_COOKING.search(name):
        return False
    said = " ".join(state.lower().replace("_", " ").split())
    return bool(said) and not STOPPED.search(said) and bool(RUNS.search(said))


def device(hass: HomeAssistant, entity_id: str) -> tuple[str, str]:
    """The appliance an entity is part of: its id and its name."""
    entry = er.async_get(hass).async_get(entity_id)
    found = dr.async_get(hass).async_get(entry.device_id) if entry and entry.device_id else None
    if found is None:
        return entity_id, entity_id
    return found.id, str(found.name_by_user or found.name or entity_id)
