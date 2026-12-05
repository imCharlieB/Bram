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
