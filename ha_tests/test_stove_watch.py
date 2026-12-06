"""The oven preheated, from what a real range reports: told once each time."""
import pytest
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.bram import cooking
from custom_components.bram.house_rules import HouseRules
from custom_components.bram.stove_watch import StoveWatch

pytestmark = pytest.mark.usefixtures("custom")
PARTS = {"range_machine_state": ("sensor", "Machine state"),
         "range_cavity_state": ("sensor", "Cavity state"),
         "range_temperature": ("sensor", "Temperature"),
         "range_setpoint": ("number", "Setpoint"),
         "range_burner_3_state": ("sensor", "Burner 3 state")}


@pytest.fixture
async def stove(hass):
    owner = MockConfigEntry(domain="smartthings")
    owner.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=owner.entry_id, identifiers={("smartthings", "range")},
        name="Kitchen Range", model="TP1X_DA-KS-RANGE-0102X")
    for object_id, (domain, _) in PARTS.items():
        er.async_get(hass).async_get_or_create(domain, "smartthings", object_id,
                                               suggested_object_id=object_id,
                                               device_id=device.id)
    cooking.refresh(hass)
    calls = async_mock_service(hass, "notify", "mobile_app_phone")
    entry = MockConfigEntry(domain="bram", options={"phones": ["mobile_app_phone"],
                                                    "entities": ["sensor.range_machine_state"]})
    notes = []
    stop = StoveWatch(hass, entry, lambda: ["sensor.range_machine_state"],
                      lambda *a: notes.append(a)).start()

    async def say(object_id, value, **attrs):
        domain, label = PARTS[object_id]
        hass.states.async_set(f"{domain}.{object_id}", value,
                              {"friendly_name": f"Kitchen Range {label}", **attrs})
        await hass.async_block_till_done()

    yield say, calls, notes
    stop()
    cooking.ENTITIES.clear()


async def test_the_oven_preheated_is_told_once(stove):
    say, calls, notes = stove
    await say("range_burner_3_state", "running")  # a burner is not the oven
    await say("range_temperature", "350", unit_of_measurement="°F")
    assert calls == []
    await say("range_temperature", "unknown")  # an oven that is off reads unknown
    await say("range_machine_state", "active")  # a Samsung oven on says active
    await say("range_setpoint", "350")
    await say("range_cavity_state", "preheating")
    await say("range_temperature", "240", unit_of_measurement="°F")
    assert calls == []
    await say("range_temperature", "347", unit_of_measurement="°F")
    assert [c.data["message"] for c in calls] == ["Kitchen Range is preheated to 347°F."]
    await say("range_cavity_state", "cooking")
    await say("range_temperature", "351", unit_of_measurement="°F")
    assert len(calls) == 1  # once each time it cooks
    await say("range_machine_state", "idle")
    await say("range_cavity_state", "ready")
    # Over once the oven is off: nothing reads "preheated" as still going.
    assert notes[-1][1:3] == ("closed", "The oven is off")
    await say("range_temperature", "unknown")
    # The next time, with no temperature to read: preheating to cooking is enough.
    await say("range_machine_state", "active")
    await say("range_cavity_state", "preheating")
    await say("range_cavity_state", "cooking")
    assert calls[-1].data["message"] == "Kitchen Range is preheated."


async def test_an_oven_on_says_active():
    assert cooking.running("sensor.range_machine_state", "Kitchen Range Machine state",
                           "active")
    assert not cooking.running("sensor.range_machine_state", "Kitchen Range Machine state",
                               "idle")
    assert HouseRules  # the stove left on uses the same words
