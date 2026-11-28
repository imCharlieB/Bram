"""What the owner shared, less what they turned off in Home Assistant itself."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .const import CONF_ENTITIES


def of_devices(hass: HomeAssistant, devices: list[str]) -> list[str]:
    """Every reading of the chosen devices, less settings, diagnostics, and what is off."""
    registry = er.async_get(hass)
    return sorted(e.entity_id for d in devices for e in er.async_entries_for_device(registry, d)
                  if e.disabled_by is None and e.entity_category not in (
                      EntityCategory.CONFIG, EntityCategory.DIAGNOSTIC))


def disabled(hass: HomeAssistant, options: Mapping[str, Any]) -> list[str]:
    registry = er.async_get(hass)
    return [e for e in options.get(CONF_ENTITIES, [])
            if (entry := registry.async_get(e)) is not None and entry.disabled_by is not None]


def shared(hass: HomeAssistant, options: Mapping[str, Any]) -> list[str]:
    off = set(disabled(hass, options))
    return [e for e in options.get(CONF_ENTITIES, []) if e not in off]


def missing(hass: HomeAssistant, options: Mapping[str, Any]) -> list[str]:
    """Neither in the registry nor reporting: deleted, as far as anyone can tell."""
    registry = er.async_get(hass)
    return [e for e in options.get(CONF_ENTITIES, [])
            if registry.async_get(e) is None and hass.states.get(e) is None]
