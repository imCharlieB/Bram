"""Starting an oven only with a tap on an admin's phone (A16, A4)."""
import time

import pytest
from homeassistant.core import Context
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.bram import cooking
from custom_components.bram.gate import start_oven
from custom_components.bram.oven import APPROVE, REFUSE, WAIT, Oven

pytestmark = pytest.mark.usefixtures("custom")
PARTS = {  # object id: (domain, unique id, name)
    "range_cooking_mode": ("select", "mode", "Kitchen Range Cooking mode"),
    "range_setpoint": ("number", "setpoint", "Kitchen Range Setpoint"),
    "range_cook_time": ("number", "time", "Kitchen Range Cook time"),
    "range_start_cooking": ("button", "start", "Kitchen Range Start cooking"),
    "range_stop": ("button", "stop", "Kitchen Range Stop"),
    "range_smart_control": ("binary_sensor", "remote", "Kitchen Range Smart Control"),
    "range_machine_state": ("sensor", "machine", "Kitchen Range Machine state"),
    "range_burner_1_power_level": ("number", "burner", "Kitchen Range Burner 1 power level"),
}


class Env:
    def __init__(self, hass):
        self.hass, self.now, self.home, self.allowed = hass, time.time(), True, True
        self.calls = []
        self.phone = async_mock_service(hass, "notify", "mobile_app_phone")
        for domain, service in (("select", "select_option"), ("number", "set_value"),
                                ("button", "press")):
            hass.services.async_register(domain, service, self._called)

    def _called(self, call):
        self.calls.append((call.domain, call.service, dict(call.data)))
        if call.data.get("entity_id") == "button.range_start_cooking":
            self.state("sensor.range_machine_state", "Running")
        if call.data.get("entity_id") == "button.range_stop":
            self.state("sensor.range_machine_state", "Idle")

    def state(self, entity_id, value, **attrs):
        name = PARTS[entity_id.split(".", 1)[1]][2]
        self.hass.states.async_set(entity_id, value, {"friendly_name": name, **attrs})

    async def start(self):
        owner = MockConfigEntry(domain="smartthings")
        owner.add_to_hass(self.hass)
        device = dr.async_get(self.hass).async_get_or_create(
            config_entry_id=owner.entry_id, identifiers={("smartthings", "range")},
            name="Kitchen Range", model="TP1X_DA-KS-RANGE-0102X")
        for object_id, (domain, unique, _) in PARTS.items():
            er.async_get(self.hass).async_get_or_create(
                domain, "smartthings", unique, suggested_object_id=object_id,
                device_id=device.id)
        cooking.refresh(self.hass)
        self.state("select.range_cooking_mode", "No operation",
                   options=["No operation", "Bake", "Convection bake", "Broil"])
        self.state("number.range_setpoint", "0", min=150, max=550, unit_of_measurement="°F")
        self.state("number.range_cook_time", "0", min=0, max=720)
        self.state("button.range_start_cooking", "unknown")
        self.state("button.range_stop", "unknown")
        self.state("binary_sensor.range_smart_control", "on")
        self.state("sensor.range_machine_state", "Idle")
        self.state("number.range_burner_1_power_level", "0")
        self.oven = Oven(self.hass, ["mobile_app_phone"], lambda: ["sensor.range_machine_state"],
                         lambda: self.home, lambda: self.allowed, clock=lambda: self.now)
        self.stop = self.hass.bus.async_listen("mobile_app_notification_action",
                                               self.oven.answered)
        self.admin = await self.hass.auth.async_create_user("Owner", group_ids=["system-admin"])
        self.guest = await self.hass.auth.async_create_user("Guest", group_ids=["system-users"])
        await self.hass.async_block_till_done()

    async def ask(self, **wanted):
        self.asked = getattr(self, "asked", 0) + 1
        rid = f"r{self.asked}"  # each request new: one seen before is refused
        return await self.oven.request({"id": rid, "what": "start", "mode": "bake",
                                        "temperature": 325, "minutes": 240, "person": "Alex",
                                        "message": "start the oven", "expires": self.now + 20,
                                        **wanted})

    def token(self):
        asking = [c for c in self.phone if c.data["data"]["actions"]][-1]
        return asking.data["data"]["actions"][0]["action"].removeprefix(APPROVE)

    async def tap(self, action, user):
        self.hass.bus.async_fire("mobile_app_notification_action", {"action": action},
                                 context=Context(user_id=user.id))
        await self.hass.async_block_till_done()

    def told(self):
        return [c.data["message"] for c in self.phone]


@pytest.fixture
async def env(hass):
    e = Env(hass)
    await e.start()
    yield e
    e.stop()
    cooking.ENTITIES.clear()


@pytest.mark.rule("A16")
@pytest.mark.rule("A4")
async def test_only_a_tap_on_approve_starts_exactly_what_was_asked(env):
    result = await env.ask()
    assert result == {"result": "asked",
                      "reason": "Start Kitchen Range: Bake at 325°F for 4 h?"}
    assert env.calls == []  # asking is not starting
    assert env.told() == ["Start Kitchen Range: Bake at 325°F for 4 h? Asked by Alex."]
    token = env.token()
    await env.tap(APPROVE + token, env.guest)  # not an admin's phone
    assert env.calls == [] and "not approved on an admin's phone" in env.told()[-1]
    await env.ask()
    token = env.token()
    await env.tap(APPROVE + token[::-1], env.admin)  # altered: not an approval at all
    assert env.calls == []
    await env.tap(APPROVE + token, env.admin)
    assert env.calls == [
        ("select", "select_option", {"entity_id": "select.range_cooking_mode",
                                     "option": "Bake"}),
        ("number", "set_value", {"entity_id": "number.range_setpoint", "value": 325}),
        ("number", "set_value", {"entity_id": "number.range_cook_time", "value": 240}),
        ("button", "press", {"entity_id": "button.range_start_cooking"})]
    assert env.told()[-1] == "Kitchen Range started: Bake at 325 for 4 h."
    await env.tap(APPROVE + token, env.admin)  # once only
    assert len(env.calls) == 4


@pytest.mark.rule("A16")
@pytest.mark.rule("A4")
async def test_late_refused_away_or_without_smart_control_never_starts(env):
    await env.ask()
    token = env.token()
    env.now += WAIT + 1
    await env.tap(APPROVE + token, env.admin)  # too late
    assert env.calls == [] and "not approved in time" in env.told()[-1]
    await env.ask()
    await env.tap(REFUSE + env.token(), env.admin)
    assert env.calls == []
    env.home = False
    assert await env.ask() == {"result": "refused", "reason": "no one is known to be home"}
    env.home = True
    env.state("binary_sensor.range_smart_control", "off")
    assert await env.ask() == {"result": "refused",
                               "reason": "Smart Control is not on at the oven"}
    env.state("binary_sensor.range_smart_control", "on")
    env.allowed = False
    assert (await env.ask())["reason"] == "control is off in Home Assistant"
    env.allowed = True
    # Approved, then someone leaves before the tap: checked again, not started.
    await env.ask()
    token = env.token()
    env.home = False
    await env.tap(APPROVE + token, env.admin)
    assert env.calls == []
    env.home = True
    assert (await env.ask(temperature=900))["result"] == "refused"
    assert (await env.ask(minutes=0))["result"] == "refused"
    assert (await env.ask(mode="sous vide"))["reason"] == "the oven has no sous vide mode"


@pytest.mark.rule("A16")
async def test_a_burner_is_never_turned_on_and_off_needs_no_approval(env):
    (name, controls), = env.oven.ovens()
    assert "burner" not in " ".join(controls.values())
    with pytest.raises(ValueError):
        await start_oven(env.hass, {**controls, "setpoint": "number.range_burner_1_power_level"},
                         "Bake", 325, 60, Context())
    assert env.calls == []
    env.home = False
    env.state("sensor.range_machine_state", "Running")
    result = await env.oven.request({"id": "off1", "what": "stop", "person": "Alex",
                                     "message": "turn the oven off", "expires": env.now + 20})
    assert result == {"result": "done", "reason": "Kitchen Range was turned off"}
    assert env.calls == [("button", "press", {"entity_id": "button.range_stop"})]
