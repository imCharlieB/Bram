"""The owner's off switch for control (A13). Off by default, and it works with the server and
the model both down, because it lives here and the gate reads it here."""
from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .entity import BramEntity


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry,
                            async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    async_add_entities([ControlSwitch(entry, "control")])


class ControlSwitch(BramEntity, SwitchEntity, RestoreEntity):
    _attr_name = "Let BRAM control"
    _attr_icon = "mdi:lightbulb-auto"

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        gate = self._feed.gate
        # On by itself when the owner turns control on; after that, as they left it.
        fresh = last is None or last.last_changed.timestamp() < gate.turned_on
        gate.set_switch(gate.stage == "lights" if fresh else last.state == "on")

    @property
    def is_on(self) -> bool:
        return self._feed.gate.switch

    async def async_turn_on(self, **kwargs: Any) -> None:
        self._feed.gate.set_switch(True)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        self._feed.gate.set_switch(False)
        self.async_write_ha_state()
