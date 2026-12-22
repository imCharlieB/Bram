import datetime
from unittest.mock import patch

import pytest
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.bram.feed import Feed
from custom_components.bram.home_alerts import DAILY_NOTICES, REPEAT, HomeAlerts

pytestmark = pytest.mark.usefixtures("custom")

LEAK = "binary_sensor.leak"
WET = {"device_class": "moisture", "friendly_name": "Laundry leak"}
START = datetime.datetime(2026, 1, 1, 12, tzinfo=datetime.UTC)


class Env:
    def __init__(self, hass):
        self.hass, self.now, self.to_server = hass, START, []
        self.calls = async_mock_service(hass, "notify", "mobile_app_phone")

    async def start(self, entry=None, **options):
        # Never quiet, unless a test says otherwise: the same time twice (empty follows night).
        self.entry = entry or MockConfigEntry(domain="bram", options={
            "entities": [LEAK], "phones": ["mobile_app_phone"], "quiet_from": "00:00:00",
            "quiet_to": "00:00:00", **options})
        self.feed = Feed(self.hass, self.entry)
        self.feed.connected = True
        self.feed.send = lambda m: self.to_server.append(m) or True
        self.alerts = HomeAlerts(self.hass, self.entry, self.feed)
        self.stop = await self.alerts.start()
        await self.hass.async_block_till_done()

    async def set(self, value, entity=LEAK, attrs=WET):
        if value is None:
            self.hass.states.async_remove(entity)
        else:
            self.hass.states.async_set(entity, value, attrs)
        await self.hass.async_block_till_done()

    async def wait(self, seconds, step=30):
        end = self.now + datetime.timedelta(seconds=seconds)
        while self.now < end:
            self.now = min(self.now + datetime.timedelta(seconds=step), end)
            await self.alerts.run()
        await self.hass.async_block_till_done()

    async def press(self, action):
        self.hass.bus.async_fire("mobile_app_notification_action", {"action": action})
        await self.hass.async_block_till_done()

    def texts(self):
        return [c.data["message"] for c in self.calls]

    def safety(self):
        return [c for c in self.calls if c.data["title"].startswith("BRAM alert")]


@pytest.fixture
async def env(hass):
    e = Env(hass)
    with patch("homeassistant.util.dt.utcnow", side_effect=lambda: e.now), patch(
            "homeassistant.util.dt.now", side_effect=lambda *a: dt_util.as_local(e.now)):
        await e.set("off")
        yield e
        e.stop()
        await hass.async_block_till_done()


def action(call):
    return call.data["data"]["actions"][0]["action"]


@pytest.mark.rule("C1")
@pytest.mark.rule("C2")
@pytest.mark.rule("G3")
async def test_leak_is_sent_at_once_without_the_server(env):
    await env.start()
    env.feed.connected = False
    await env.set("on")
    assert env.texts() == ["Water leak detected: Laundry leak."]
    data = env.calls[0].data["data"]
    assert data["importance"] == "max" and data["priority"] == "high"


async def test_every_message_is_delivered_at_once_not_only_safety(hass):
    # An idle Android phone holds normal-priority pushes, sometimes for hours.
    from custom_components.bram.notifier import notify
    calls = async_mock_service(hass, "notify", "mobile_app_phone")
    assert await notify(hass, ["mobile_app_phone"], "BRAM camera", "A person at the door",
                        "bram_camera_x", safety=False, actions=[])
    data = calls[0].data["data"]
    assert data["priority"] == "high" and data["ttl"] == 0
    assert "importance" not in data and "push" not in data  # not as loud as a safety alert


@pytest.mark.rule("C4")
async def test_repeats_to_limit_then_stops(env):
    await env.start()
    await env.set("on")
    await env.wait(86400, 60)
    assert len(env.calls) == len(REPEAT) + 1


@pytest.mark.parametrize(("device_class", "words"), [
    ("smoke", "Smoke"), ("carbon_monoxide", "CARBON MONOXIDE"), ("gas", "GAS"),
    ("heat", "heat"), ("safety", "Safety problem"), ("tamper", "Safety problem")])
async def test_every_safety_sensor_alerts(env, device_class, words):
    await env.start(entities=["binary_sensor.s"])
    await env.set("on", "binary_sensor.s", {"device_class": device_class})
    assert len(env.safety()) == 1 and words in env.texts()[0]
    await env.wait(150)
    assert len(env.safety()) == 2


@pytest.mark.parametrize("device_class", ["problem", "battery", "power", None])
async def test_other_sensors_do_not(env, device_class):
    await env.start(entities=["binary_sensor.s"])
    await env.set("on", "binary_sensor.s", {"device_class": device_class})
    await env.set("unavailable", "binary_sensor.s", {"device_class": device_class})
    await env.wait(900)
    assert env.calls == []


async def test_acknowledge_stops_and_a_new_leak_starts_again(env):
    await env.start()
    await env.set("on")
    await env.press("BRAM_ACK_wrong")
    await env.wait(150)
    assert len(env.calls) == 2
    await env.press(action(env.calls[0]))
    await env.wait(86400, 600)
    assert len(env.calls) == 2
    await env.set("on", attrs={**WET, "battery": 1})
    assert len(env.calls) == 2
    await env.set("off")
    await env.set("on")
    assert len(env.calls) == 3


@pytest.mark.rule("C4")
async def test_drying_out_ends_the_alert_with_one_message(env):
    """Dry again: told once, and no more reminders or escalation (the owner's decision)."""
    await env.start(escalate=True)
    await env.set("on")
    await env.set("off")
    assert env.texts()[1] == "Laundry leak is dry. No more reminders."
    assert len(env.safety()) == 1
    await env.wait(86400, 600)
    assert len(env.calls) == 2
    assert not any(m.get("type") == "escalate" for m in env.to_server)


async def test_unavailable_does_not_end_the_alert(env):
    await env.start()
    await env.set("on")
    await env.set("unavailable")
    await env.wait(150)
    assert len(env.safety()) == 2  # still reminding: unavailable is never dry (B2)


async def test_acknowledge_on_the_page_stops_it(env):
    """The page's Acknowledge is the phone's, pressed through Home Assistant."""
    pages = []
    await env.start()
    env.feed.offer = lambda key, actions, source, text="": pages.append((key, actions))
    env.feed.alerts = env.alerts
    await env.set("on")
    (key, actions), = pages
    assert key == f"safety:{LEAK}" and actions[0]["title"] == "Acknowledge"
    env.feed.act(actions[0]["action"])
    await env.wait(86400, 600)
    assert len(env.safety()) == 1


async def test_sensor_that_loses_its_type_still_alerts(env):
    await env.start()
    await env.set("on", attrs={})
    assert len(env.safety()) == 1


@pytest.mark.rule("B2")
async def test_unavailable_is_not_dry(env):
    await env.start()
    await env.set("on")
    await env.press(action(env.calls[0]))
    await env.set("unavailable")
    await env.set("on")
    assert len(env.safety()) == 1


@pytest.mark.rule("C3")
async def test_quiet_hours_and_mute_never_hold_back_safety(env):
    await env.start(quiet_from="00:00:00", quiet_to="23:59:00")
    await env.press(f"BRAM_MUTE_{LEAK}")
    await env.set("on")
    assert len(env.safety()) == 1


async def test_survives_restart(env):
    await env.start()
    await env.set("on")
    await env.hass.async_block_till_done()
    env.stop()
    await env.start(env.entry)
    await env.wait(150)
    assert len(env.calls) == 2 and "reminder 1" in env.calls[1].data["title"]


async def test_already_wet_at_startup(env):
    await env.set("on")
    await env.start()
    assert len(env.calls) == 1


async def test_failed_send_is_retried_and_shown_in_home_assistant(env):
    await env.start()
    with patch("custom_components.bram.home_alerts.notify", return_value=False):
        await env.set("on")
    assert env.calls == []
    await env.wait(70)
    assert len(env.calls) == 1


async def test_silent_sensor_waits_tells_once_and_reports_back(env):
    await env.start()
    await env.set("unavailable")
    await env.wait(240)
    await env.set("off")
    await env.wait(3600)
    assert env.calls == []
    await env.set(None)
    await env.wait(86400, 600)
    assert len(env.calls) == 1 and "stopped reporting" in env.texts()[0]
    await env.set("off")
    await env.wait(60)
    assert env.texts()[1] == "Reporting again: Laundry leak is dry"


@pytest.mark.rule("E8")
async def test_mute_stops_silent_notices(env):
    await env.start()
    await env.set("unavailable")
    await env.wait(400)
    await env.press(action(env.calls[0]))
    await env.set("off")
    await env.set("unavailable")
    await env.wait(3600)
    assert len(env.calls) == 1


async def test_stopped_messages_can_be_allowed_again(env):
    await env.start()
    await env.press(f"BRAM_MUTE_{LEAK}")
    env.alerts.allow_all()
    await env.set("unavailable")
    await env.wait(400)
    assert len(env.calls) == 1


@pytest.mark.rule("E8")
async def test_quiet_hours_delay_notices(env):
    local = dt_util.as_local(START).time()
    later = (dt_util.as_local(START) + datetime.timedelta(hours=2)).time()
    await env.start(quiet_from=local.isoformat(), quiet_to=later.isoformat())
    await env.set("unavailable")
    await env.wait(7000, 100)
    assert env.calls == []
    await env.wait(400)
    assert len(env.calls) == 1


@pytest.mark.rule("E8")
async def test_daily_limit(env):
    await env.start()
    for i in range(DAILY_NOTICES + 4):
        env.alerts._notice(f"k{i}", "x", None, False)
        await env.alerts.run()
    await env.wait(60)
    assert len(env.calls) == DAILY_NOTICES


async def test_server_lost_and_back(env):
    await env.start()
    env.feed.connected = False
    env.alerts._server_changed()
    await env.wait(120)
    assert env.calls == []
    await env.wait(120)
    assert "not answering" in env.texts()[0]
    env.feed.connected = True
    env.alerts._server_changed()
    await env.wait(30)
    assert env.texts()[1] == "The BRAM Server is back."


async def test_escalation_is_off_by_default(env):
    await env.start()
    await env.set("on")
    await env.wait(3600)
    assert env.to_server == []


async def test_escalation_only_when_unacknowledged(env):
    await env.start(escalate=True)
    await env.set("on")
    await env.wait(240)
    assert env.to_server == []
    await env.wait(120)
    assert env.to_server == [{"type": "escalate", "entity_id": LEAK}]
    await env.press(action(env.calls[0]))
    assert env.to_server[-1] == {"type": "deescalate", "entity_id": LEAK}


async def test_no_phone_still_shows_in_home_assistant(env):
    await env.start(phones=[])
    with patch("custom_components.bram.notifier.persistent_notification.async_create") as shown:
        await env.set("on")
    assert env.calls == [] and shown.called


async def test_safety_only_phones_get_safety_and_nothing_else(env):
    other = async_mock_service(env.hass, "notify", "mobile_app_other")
    await env.start(safety_phones=["mobile_app_other", "mobile_app_phone"])
    await env.set("unavailable")
    await env.wait(400)
    assert len(env.calls) == 1 and other == []
    await env.set("on")
    assert len(env.safety()) == 1  # once, though it is in both lists
    assert [c.data["message"] for c in other] == ["Water leak detected: Laundry leak."]
    await env.press(action(other[0]))  # anyone may acknowledge
    await env.wait(600)
    assert len(env.safety()) == 1 and len(other) == 1


@pytest.mark.rule("E5")
async def test_sharing_a_person_contacts_nobody(env):
    """Outreach is opt-in per person (E5): a person shared with BRAM, with a phone of their
    own, is told nothing, not even a safety alert, until that phone is chosen for them. BRAM
    enrolls no faces or voices: it has no enrollment at all (see test_not_built.py)."""
    theirs = async_mock_service(env.hass, "notify", "mobile_app_alex_phone")
    env.hass.states.async_set("device_tracker.alex_phone", "home", {"source_type": "gps"})
    env.hass.states.async_set("person.alex", "home", {
        "friendly_name": "Alex", "device_trackers": ["device_tracker.alex_phone"]})
    await env.start(entities=[LEAK, "person.alex", "device_tracker.alex_phone"])
    await env.set("on")
    await env.wait(600)
    assert len(env.safety()) >= 1 and theirs == []


async def test_safety_only_phones_work_alone(env):
    other = async_mock_service(env.hass, "notify", "mobile_app_other")
    await env.start(phones=[], safety_phones=["mobile_app_other"])
    await env.set("on")
    assert len(other) == 1


async def test_only_chosen_safety_sensors(env):
    await env.start(entities=[LEAK, "lock.a", "light.a"])
    await env.set("unlocked", "lock.a", {})
    await env.set("on", "light.a", {})
    await env.set("on", "binary_sensor.other", WET)
    await env.wait(600)
    assert env.calls == []


async def test_several_notices_become_one(env):
    await env.start()
    for i in range(3):
        env.alerts._notice(f"k{i}", f"text {i}", None, False)
    await env.alerts.run()
    assert [c.data["message"] for c in env.calls] == ["text 0\ntext 1\ntext 2"]


@pytest.mark.rule("F1")
async def test_when_unsure_actions_stop_and_safety_goes_on(env):
    import time

    from custom_components.bram.gate import CONF_STAGE
    lights = async_mock_service(env.hass, "light", "turn_off")
    await env.start(entities=[LEAK, "light.kitchen"], **{CONF_STAGE: "lights"})
    env.feed.gate.switch = True
    env.feed.connected = False  # the server is gone
    for unsure in ("unavailable", "unknown"):
        env.hass.states.async_set("light.kitchen", unsure)
        result = await env.feed.gate.run({
            "type": "action", "id": unsure, "entity_id": "light.kitchen", "action": "turn_off",
            "brightness": None, "person": "Owner", "message": "kitchen off",
            "expires": time.time() + 10})
        assert result == {"result": "refused", "reason": "it cannot be reached"}
    env.feed.gate.set_switch(False)  # the off switch, as it starts when its state is unknown
    assert env.feed.gate.lights == []
    await env.set("on")
    assert env.texts() == ["Water leak detected: Laundry leak."] and lights == []



async def test_no_quiet_hours_set_means_quiet_at_night(hass):
    from custom_components.bram.home_alerts import Quiet
    night = Quiet(hass, {"night_from": "22:00:00", "night_to": "06:00:00",
                         "asleep": ["input_boolean.bed"]})
    assert night.active(datetime.time(23)) and not night.active(datetime.time(15))
    hass.states.async_set("input_boolean.bed", "on")  # asleep early: quiet already
    assert night.active(datetime.time(20))
    hass.states.async_set("input_boolean.bed", "unavailable")  # unknown changes nothing (B2)
    assert not night.active(datetime.time(20))
    own = Quiet(hass, {"quiet_from": "21:00:00", "quiet_to": "07:00:00"})
    assert own.active(datetime.time(21, 30)) and not own.active(datetime.time(8))
    never = Quiet(hass, {"quiet_from": "00:00:00", "quiet_to": "00:00:00"})
    assert not never.active(datetime.time(3))


@pytest.mark.rule("C1")
async def test_a_stoves_hot_surface_is_cooking_not_a_fire_alarm(hass, env):
    """A range's burner reports heat while you cook. It is not a heat detector, even if it was
    taken for one before; a heat detector on its own still alerts."""
    from homeassistant.helpers import device_registry as dr
    from homeassistant.helpers import entity_registry as er

    from custom_components.bram import cooking
    from custom_components.bram.feed import kind_of
    burner, fire = "binary_sensor.range_burner_1_hot_surface", "binary_sensor.attic_heat"
    owner = MockConfigEntry(domain="smartthings")
    owner.add_to_hass(hass)
    stove = dr.async_get(hass).async_get_or_create(
        config_entry_id=owner.entry_id, identifiers={("smartthings", "range")},
        manufacturer="Samsung Electronics", name="Kitchen Range", model="TP1X_DA-KS-RANGE-0102X")
    er.async_get(hass).async_get_or_create("binary_sensor", "smartthings", "burner_1",
                                           suggested_object_id="range_burner_1_hot_surface",
                                           device_id=stove.id)
    heat = {"device_class": "heat", "friendly_name": "Burner 1 hot surface"}
    await env.start(entities=[LEAK, burner, fire])
    await env.set("off", burner, heat)  # known as heat before the stove was recognized
    cooking.refresh(hass)
    assert kind_of(burner, "heat") == "cooking"
    await env.set("on", burner, heat)
    await env.wait(60)
    assert env.safety() == []
    await env.set("on", fire, {"device_class": "heat", "friendly_name": "Attic heat"})
    await env.wait(5)
    assert len(env.safety()) == 1
    cooking.ENTITIES.clear()
