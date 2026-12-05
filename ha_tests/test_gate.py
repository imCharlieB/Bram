"""Control, stage one: the lights the owner picked, and nothing else. Each check is a hard rule."""
import json
import re
from pathlib import Path

import pytest
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.bram.feed import Feed
from custom_components.bram.gate import EXPIRES, PER_MINUTE, Gate

pytestmark = pytest.mark.usefixtures("custom")
ROOT = Path(__file__).resolve().parents[1]
ON = {"stage": "lights", "entities": ["light.kitchen"]}


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def ask(entity="light.kitchen", action="turn_off", brightness=None, rid="r1", clock=None,
        **extra):
    return {"type": "action", "id": rid, "entity_id": entity, "action": action,
            "brightness": brightness, "person": "Owner", "message": "turn off the kitchen",
            "expires": (clock.now if clock else 1000.0) + 20, **extra}


@pytest.fixture
async def lights(hass):
    def change(call):
        state = "off" if call.service == "turn_off" else "on"
        level = round(call.data.get("brightness_pct", 100) * 255 / 100)
        hass.states.async_set(call.data["entity_id"], state, {"brightness": level})

    calls = []
    for service in ("turn_on", "turn_off"):
        hass.services.async_register(
            "light", service, lambda call: (calls.append(call), change(call)))
    hass.states.async_set("light.kitchen", "on", {"brightness": 255})
    hass.states.async_set("light.porch", "on")
    return calls


def gate(hass, options=ON, switch=True):
    clock = Clock()
    g = Gate(hass, options, clock)
    g.switch = switch
    return g, clock


@pytest.mark.rule("B1")
async def test_a_picked_light_is_changed_and_confirmed(hass, lights):
    g, clock = gate(hass)
    assert await g.run(ask(clock=clock)) == {"result": "done", "reason": "a light you shared"}
    assert hass.states.get("light.kitchen").state == "off"
    assert (await g.run(ask(action="turn_on", brightness=30, rid="r2", clock=clock)))[
        "result"] == "done"
    assert hass.states.get("light.kitchen").attributes["brightness"] == 76


@pytest.mark.rule("B1")
async def test_a_light_that_ignores_the_command_is_unconfirmed(hass):
    hass.services.async_register("light", "turn_off", lambda call: None)  # does nothing
    hass.states.async_set("light.kitchen", "on")
    g, clock = gate(hass)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr("custom_components.bram.gate.CONFIRM", 0.25)
        result = await g.run(ask(clock=clock))
    assert result["result"] == "unconfirmed"


@pytest.mark.rule("A2")
@pytest.mark.rule("A3")
@pytest.mark.parametrize("request_", [
    ask(entity="light.porch"),  # not shared
    ask(entity="lock.front", action="unlock"),  # never at this stage, whatever is picked
    ask(entity="cover.garage", action="open_cover"),
    ask(action="toggle"),  # not an action BRAM may take
    ask(entity="script.anything"), ask(entity="automation.x", action="trigger")])
async def test_denied_unless_picked_and_a_light(hass, lights, request_):
    g, _ = gate(hass, {**ON, "entities": ["light.kitchen", "lock.front", "cover.garage"]})
    assert (await g.run(request_))["result"] == "refused" and lights == []


@pytest.mark.rule("A7")
async def test_a_light_that_can_run_other_things_is_refused(hass, lights):
    er.async_get(hass).async_get_or_create("light", "template", "d", suggested_object_id="desk")
    hass.states.async_set("light.desk", "on")
    g, clock = gate(hass, {**ON, "entities": ["light.desk"]})
    assert await g.run(ask(entity="light.desk", clock=clock)) == {"result": "refused",
                                             "reason": "it can reach other devices"}


@pytest.mark.rule("A13")
@pytest.mark.rule("F6")
async def test_off_until_the_stage_and_the_off_switch_are_both_on(hass, lights):
    for options, switch in (({**ON, "stage": "messages"}, True), (ON, False), ({}, True)):
        g, clock = gate(hass, options, switch)
        assert (await g.run(ask(clock=clock)))["result"] == "refused"
        assert g.lights == []
    assert lights == []


@pytest.mark.rule("D1")
@pytest.mark.rule("F2")
async def test_needs_a_person_and_their_words_expires_and_is_never_replayed(hass, lights):
    g, clock = gate(hass)
    assert (await g.run(ask(clock=clock, person="")))["reason"] == "malformed"
    assert (await g.run(ask(clock=clock, message="")))["reason"] == "malformed"
    old = ask(clock=clock)
    clock.now += EXPIRES + 1
    assert (await g.run(old))["reason"] == "expired"
    fresh = ask(rid="r9", clock=clock)
    assert (await g.run(fresh))["result"] == "done"
    assert (await g.run(fresh))["reason"] == "already used"


@pytest.mark.rule("A12")
async def test_limits_bounds_and_loops(hass, lights):
    g, clock = gate(hass)
    for bad in (0, 101, "50", True):
        assert (await g.run(ask(action="turn_on", brightness=bad, clock=clock)))[
            "reason"] == "brightness out of range"
    for i in range(PER_MINUTE):
        assert (await g.run(ask(action=("turn_on", "turn_off")[i % 2], rid=f"m{i}",
                                clock=clock)))["result"] == "done"
    assert (await g.run(ask(rid="x", clock=clock)))["reason"] == "too many in a minute"
    for i in range(4):
        clock.now += 61
        await g.run(ask(action=("turn_on", "turn_off")[i % 2], rid=f"n{i}", clock=clock))
    assert (await g.run(ask(rid="y", clock=clock)))["reason"] == "it keeps being changed"


@pytest.mark.rule("A10")
async def test_the_server_cannot_turn_control_on(hass, lights):
    entry = MockConfigEntry(domain="bram", options={"entities": []})
    feed = Feed(hass, entry)
    for raw in ({"type": "options", "options": ON}, {"type": "control", "lights": ["light.a"]},
                {"type": "stage", "stage": "lights"}):
        feed.handle_message(json.dumps(raw))
    feed.handle_message(json.dumps(ask()))
    await hass.async_block_till_done()
    assert feed.gate.stage == "messages" and not feed.gate.switch and lights == []
    assert entry.options == {"entities": []}


@pytest.mark.rule("A8")
def test_the_gate_can_call_only_light_and_switch_services():
    text = (ROOT / "custom_components/bram/gate.py").read_text(encoding="utf-8")
    # Lights and switches, and the oven's own controls after a tap on Approve (A16).
    assert re.findall(r"async_call\((\S+)", text) == [
        "domain,", '"select",', '"number",', '"number",', '"button",', '"button",']
    assert re.search(r'DOMAINS = \("light", "switch"\)', text)


@pytest.mark.rule("A3")
async def test_a_switch_that_may_open_or_heat_is_refused(hass, lights):
    from homeassistant.helpers import device_registry as dr
    for service in ("turn_on", "turn_off"):
        hass.services.async_register("switch", service, lambda call: lights.append(call))
    entry = MockConfigEntry(domain="test")
    entry.add_to_hass(hass)
    relay = dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id,
                                                   identifiers={("t", "relay")}, name="Relay 1")
    er.async_get(hass).async_get_or_create("switch", "t", "r", device_id=relay.id,
                                           suggested_object_id="relay_1")
    er.async_get(hass).async_get_or_create("cover", "t", "c", device_id=relay.id,
                                           suggested_object_id="relay_1_cover")
    for name in ("switch.relay_1", "switch.garage_opener", "switch.space_heater"):
        hass.states.async_set(name, "off")
    g, clock = gate(hass, {**ON, "entities": [
        "switch.relay_1", "switch.garage_opener", "switch.space_heater", "switch.tv"]})
    for i, name in enumerate(("switch.relay_1", "switch.garage_opener", "switch.space_heater")):
        assert (await g.run(ask(entity=name, action="turn_on", rid=f"s{i}", clock=clock)))[
            "reason"] == "it may open, unlock, or heat something"
    assert lights == []
    hass.states.async_set("switch.tv", "off")
    hass.services.async_register(
        "switch", "turn_on", lambda call: hass.states.async_set("switch.tv", "on"))
    assert (await g.run(ask(entity="switch.tv", action="turn_on", rid="tv", clock=clock)))[
        "result"] == "done"
