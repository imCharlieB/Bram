"""Who gets which message: Home Assistant's own matters go to its admins' phones."""
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.bram.notifier import notify, owners


async def phone(hass, name, person, admin):
    entry = MockConfigEntry(domain="mobile_app", data={"device_name": name})
    entry.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={("mobile_app", name)}, name=name)
    tracker = er.async_get(hass).async_get_or_create(
        "device_tracker", "mobile_app", name, device_id=device.id, config_entry=entry)
    user = await hass.auth.async_create_user(person, group_ids=["system-admin" if admin
                                                                else "system-users"])
    hass.states.async_set(f"person.{person.lower()}", "home", {
        "friendly_name": person, "user_id": user.id, "device_trackers": [tracker.entity_id]})


async def test_home_assistant_matters_go_to_admins(hass):
    await phone(hass, "Alex Phone", "Alex", admin=True)
    await phone(hass, "Sam Phone", "Sam", admin=False)
    alex = async_mock_service(hass, "notify", "mobile_app_alex_phone")
    sam = async_mock_service(hass, "notify", "mobile_app_sam_phone")
    assert await owners(hass) == {"mobile_app_alex_phone": ("Alex", True),
                                  "mobile_app_sam_phone": ("Sam", False)}
    both = ["mobile_app_alex_phone", "mobile_app_sam_phone"]
    await notify(hass, both, "BRAM", "Zigbee: 3 devices offline", "t", safety=False, actions=[],
                 admins=True)
    assert (len(alex), len(sam)) == (1, 0)
    await notify(hass, both, "BRAM", "Back door is open", "t", safety=False, actions=[])
    assert (len(alex), len(sam)) == (2, 1)  # the house is everyone's
    await notify(hass, ["mobile_app_sam_phone"], "BRAM", "Zigbee", "t", safety=False,
                 actions=[], admins=True)
    assert len(sam) == 2  # no admin's phone chosen: everyone chosen still hears it
