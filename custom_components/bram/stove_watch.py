"""The oven preheated: told once each time it comes up to temperature.

Code only, from the oven's own states. It is preheated when its temperature reaches what it
is set to, or when its cavity goes from preheating to cooking, as a Samsung range's does. On
for any stove you share; quiet hours hold it, since it is never urgent.
"""
from __future__ import annotations

import re
from collections.abc import Callable

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_STATE_CHANGED
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from . import cooking
from .const import CONF_PHONES
from .home_alerts import Quiet, within
from .notifier import notify

PREHEAT = re.compile(r"preheat", re.I)
COOKING = re.compile(r"\b(?:cooking|baking|roasting|broiling)\b", re.I)
OVEN = re.compile(r"cavity|oven|machine", re.I)
CLOSE = 5  # degrees short of the setting that still count as there


def _number(value: object) -> float | None:
    try:
        return float(str(value))
    except ValueError:
        return None


class StoveWatch:
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, shared: Callable[[], list[str]],
                 note: Callable[..., None] = lambda *a: None) -> None:
        self._hass, self._shared, self._note = hass, shared, note
        self._phones: list[str] = entry.options.get(CONF_PHONES, [])
        self._quiet = Quiet(hass, entry.options)
        self._told: set[str] = set()  # devices told this time they cook

    def start(self) -> Callable[[], None]:
        return self._hass.bus.async_listen(EVENT_STATE_CHANGED, self._changed)

    def _parts(self, device_id: str) -> list[str]:
        return [e.entity_id for e in er.async_entries_for_device(er.async_get(self._hass),
                                                                device_id)]

    @callback
    def _changed(self, event: Event) -> None:
        entity_id = event.data.get("entity_id")
        if entity_id not in cooking.ENTITIES:
            return
        device_id, name = cooking.device(self._hass, entity_id)
        parts = self._parts(device_id)
        if device_id == entity_id or not set(parts) & set(self._shared()):
            return
        # The oven's own parts, by their names without the appliance's: never a burner.
        oven_on = any((s := self._hass.states.get(p)) is not None
                      and OVEN.search(s.name.removeprefix(name))
                      and cooking.running(p, s.name, s.state) for p in parts)
        if not oven_on:
            if device_id in self._told:  # off: over, and the next time is news again
                self._told.discard(device_id)
                self._note(f"stove:{device_id}", "closed", "The oven is off", "rules", "low")
            return
        if device_id in self._told:
            return
        old, new = event.data.get("old_state"), event.data.get("new_state")
        moved = (old is not None and new is not None and PREHEAT.search(old.state)
                 and COOKING.search(new.state))
        now, wanted, unit = self._temperatures(parts)
        if not (moved or (now is not None and wanted is not None and wanted > 100
                          and now >= wanted - CLOSE)):
            return
        self._told.add(device_id)
        at = f" to {round(now)}{unit}" if now is not None else ""
        text = f"{name} is preheated{at}."
        self._note(f"stove:{device_id}", "open", text, "rules", "low")
        if within(self._quiet, dt_util.now().time()) or not self._phones:
            self._note(f"stove:{device_id}", "held", f"Quiet hours: {text}", "rules", "low")
            return
        self._hass.async_create_task(notify(self._hass, self._phones, "BRAM kitchen", text,
                                            f"bram_stove_{device_id}", safety=False,
                                            actions=[]), "bram stove")
        self._note(f"stove:{device_id}", "sent", f"Phone: {text}", "rules", "low")

    def _temperatures(self, parts: list[str]) -> tuple[float | None, float | None, str]:
        """The oven's temperature now, what it is set to, and the unit. Unknown is None (B2)."""
        now = wanted = None
        unit = "°F"
        for entity_id in parts:
            state = self._hass.states.get(entity_id)
            if state is None or re.search(r"burner|cooktop", state.name, re.I):
                continue
            domain = entity_id.split(".", 1)[0]
            if domain == "number" and re.search(r"set ?point|target", state.name, re.I):
                wanted = _number(state.state)
            elif (domain == "sensor" and re.search(r"temperature", state.name, re.I)
                  and state.attributes.get("unit_of_measurement") in ("°F", "°C")):
                now, unit = _number(state.state), state.attributes["unit_of_measurement"]
        return now, wanted, unit
