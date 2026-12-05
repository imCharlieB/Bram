"""BRAM's setup guide: what Home Assistant offers it, and only its own settings, each logged."""
import json

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.bram import guide as setup
from custom_components.bram.feed import Feed

pytestmark = pytest.mark.usefixtures("custom")


@pytest.fixture
async def home(hass):
    async_mock_service(hass, "notify", "mobile_app_pixel")
    hass.states.async_set("lock.front", "locked", {"friendly_name": "Front lock"})
    hass.states.async_set("binary_sensor.leak", "off", {"device_class": "moisture",
                                                        "friendly_name": "Laundry leak"})
    entry = MockConfigEntry(domain="bram", options={"entities": ["lock.front"]})
    entry.add_to_hass(hass)
    hass.config_entries.async_schedule_reload = lambda entry_id: None  # no real reload here
    return entry


async def test_the_guide_sees_phones_devices_and_settings(hass, home):
    found = await setup.info(hass, home)
    assert found["phones"] == [{"id": "mobile_app_pixel", "person": ""}]
    assert {d["entity_id"] for d in found["devices"]} >= {"lock.front", "binary_sensor.leak"}
    assert found["settings"]["entities"] == ["lock.front"] and found["settings"]["night"] is False


@pytest.mark.rule("A10")
async def test_the_guide_sets_only_its_own_settings_each_checked_and_logged(hass, home, caplog):
    result = setup.apply(hass, home, {"phones": ["mobile_app_pixel"], "night": True,
                                      "entities": ["lock.front", "binary_sensor.leak"],
                                      "night_from": "22:30:00", "stage": "lights"})
    assert result == {"result": "done", "reason": "5 settings changed"}
    assert home.options["night"] is True and home.options["stage"] == "lights"
    assert "BRAM's setup guide changed night to True" in caplog.text  # Home Assistant's log
    before = dict(home.options)
    for bad in ({"phones": ["mobile_app_someone_else"]}, {"entities": ["light.none"]},
                {"night_from": "25:00:00"}, {"night": "yes"}, {"gate_allow": ["lock.front"]},
                {"stage": "unlock"}, {"night": False, "camera_setup": {}}, {}, "all"):
        assert setup.apply(hass, home, bad)["result"] == "refused"
    assert dict(home.options) == before  # anything not allowed changes nothing at all


@pytest.mark.rule("A10")
async def test_from_the_server_only_as_the_guide(hass, home):
    feed = Feed(hass, home)
    sent = []
    feed.send = lambda m: sent.append(m) or True
    feed.handle_message(json.dumps({"type": "settings", "id": "s1", "set": {"humid": True}}))
    feed.handle_message(json.dumps({"type": "settings", "id": "s2", "set": {"stage": "god"}}))
    await hass.async_block_till_done()
    assert [m["result"]["result"] for m in sent] == ["done", "refused"]
    assert home.options["humid"] is True and "stage" not in home.options


async def test_room_by_room_it_picks_what_matters_and_one_of_each(hass, home):
    from homeassistant.helpers import area_registry as ar
    from homeassistant.helpers import device_registry as dr
    from homeassistant.helpers import entity_registry as er
    owner = MockConfigEntry(domain="test")
    owner.add_to_hass(hass)
    room = ar.async_get(hass).async_create("Bedroom")
    made = {}

    def make(object_id, domain, name, device, **attrs):
        if device not in made:
            made[device] = dr.async_get(hass).async_get_or_create(
                config_entry_id=owner.entry_id, identifiers={("test", device)}, name=device)
            dr.async_get(hass).async_update_device(made[device].id, area_id=room.id)
        er.async_get(hass).async_get_or_create(domain, "test", object_id,
                                               suggested_object_id=object_id,
                                               device_id=made[device].id)
        hass.states.async_set(f"{domain}.{object_id}", "1", {"friendly_name": name, **attrs})

    make("window", "binary_sensor", "Bedroom Window", "contact", device_class="window")
    make("ac_leak", "binary_sensor", "AC Leak", "leak", device_class="moisture")
    make("leak_temp", "sensor", "Leak Sensor Temperature", "leak", device_class="temperature",
         unit_of_measurement="°F")
    make("room_temp", "sensor", "Room Temperature", "room", device_class="temperature",
         unit_of_measurement="°F")
    make("room_humid", "sensor", "Room Humidity", "room", device_class="humidity",
         unit_of_measurement="%")
    make("target", "sensor", "Thermostat Target Temperature", "stat",
         device_class="temperature", unit_of_measurement="°F")
    make("phone", "binary_sensor", "Alex S24 Ultra Presence", "phone", device_class="presence")
    make("radar", "binary_sensor", "Bedroom Presence", "radar", device_class="presence")
    make("ceiling", "light", "Ceiling light", "bulb")
    found = await setup.info(hass, home)
    picked = set(found["suggested"])
    assert {"binary_sensor.window", "binary_sensor.ac_leak", "sensor.room_temp",
            "sensor.room_humid", "binary_sensor.radar"} <= picked
    assert not picked & {"sensor.leak_temp", "sensor.target", "binary_sensor.phone",
                         "light.ceiling"}
    whats = {d["entity_id"]: d["what"] for d in found["devices"]}
    assert (whats["binary_sensor.window"], whats["binary_sensor.ac_leak"],
            whats["light.ceiling"]) == ("Window", "Water leak", "Light")
