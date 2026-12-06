import datetime
from unittest.mock import patch

import pytest
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.bram.house_rules import DAILY, HouseRules

pytestmark = pytest.mark.usefixtures("custom")

LOCK, DOOR, ALEX, SAM = "lock.front", "binary_sensor.back", "person.alex", "person.sam"
ALL = {"night": True, "away": True, "left_open": True, "offline": True}


class Env:
    def __init__(self, hass):
        self.hass, self.now = hass, datetime.datetime(2026, 1, 1, 20, tzinfo=datetime.UTC)
        self.calls = async_mock_service(hass, "notify", "mobile_app_phone")

    async def start(self, entry=None, **options):
        self.entry = entry or MockConfigEntry(domain="bram", options={
            "entities": [LOCK, DOOR, ALEX, SAM], "phones": ["mobile_app_phone"],
            "night_from": "22:00:00", "night_to": "06:00:00", "open_minutes": 10, **options})
        self.rules = HouseRules(self.hass, self.entry)
        self.stop = await self.rules.start()

    async def set(self, entity, value):
        attrs = {"friendly_name": {LOCK: "Front lock", DOOR: "Back door",
                                   MOTION: "Hall motion"}.get(entity, entity)}
        if entity == DOOR:
            attrs["device_class"] = "door"
        if entity == MOTION:
            attrs["device_class"] = "motion"
        self.hass.states.async_set(entity, value, attrs)
        await self.hass.async_block_till_done()

    def clock(self, hour):
        local = dt_util.as_local(self.now)
        target = local.replace(hour=hour, minute=0, second=0)
        self.now = dt_util.as_utc(target if target > local
                                  else target + datetime.timedelta(days=1))

    async def wait(self, minutes):
        for _ in range(int(minutes * 2)):
            self.now += datetime.timedelta(seconds=30)
            await self.rules.run()
        await self.hass.async_block_till_done()

    def texts(self):
        return [c.data["message"] for c in self.calls]


@pytest.fixture
async def env(hass):
    e = Env(hass)
    with patch("homeassistant.util.dt.utcnow", side_effect=lambda: e.now), patch(
            "homeassistant.util.dt.now", side_effect=lambda *a: dt_util.as_local(e.now)):
        e.clock(14)
        for entity, value in ((LOCK, "locked"), (DOOR, "off"), (ALEX, "home"), (SAM, "home")):
            await e.set(entity, value)
        yield e
        e.stop()
        await hass.async_block_till_done()


async def test_everything_is_off_by_default(env):
    await env.start()
    await env.set(LOCK, "unlocked")
    await env.set(DOOR, "on")
    env.clock(23)
    await env.wait(60)
    assert env.calls == []


async def test_lock_at_night_once_even_in_quiet_hours(env):
    await env.start(**ALL, quiet_from="21:00:00", quiet_to="07:00:00")
    await env.set(LOCK, "unlocked")
    await env.wait(30)
    assert env.calls == []
    env.clock(23)
    await env.wait(60)
    assert env.texts() == ["Front lock is unlocked, and it's night."]
    await env.set(LOCK, "locked")
    await env.wait(1)
    await env.set(LOCK, "unlocked")
    await env.wait(5)
    assert len(env.calls) == 2


async def test_brief_unlock_is_not_news(env):
    await env.start(**ALL)
    env.clock(23)
    await env.set(LOCK, "unlocked")
    await env.wait(1)
    await env.set(LOCK, "locked")
    await env.wait(10)
    assert env.calls == []


async def test_away_needs_every_person_known_away(env):
    await env.start(**ALL)
    await env.set(LOCK, "unlocked")
    await env.set(ALEX, "not_home")
    await env.wait(10)
    await env.set(SAM, "unavailable")
    await env.wait(10)
    assert env.calls == []
    await env.set(SAM, "Work")
    await env.wait(10)
    assert env.texts() == ["Front lock is unlocked, and everyone I track is away."]


async def test_no_people_means_never_away(env):
    await env.start(**ALL, entities=[LOCK])
    await env.set(LOCK, "unlocked")
    await env.wait(60)
    assert env.calls == []


async def test_door_left_open(env):
    await env.start(**ALL)
    await env.set(DOOR, "on")
    await env.wait(9)
    assert env.calls == []
    await env.wait(60)
    assert env.texts() == ["Back door has been open for 10 minutes."]


async def test_routine_rules_wait_for_quiet_hours(env):
    await env.start(**ALL, quiet_from="13:00:00", quiet_to="16:00:00")
    await env.set(DOOR, "on")
    await env.wait(60)
    assert env.calls == []
    await env.wait(70)
    assert len(env.calls) == 1


@pytest.mark.parametrize("value", ["unavailable", "unknown"])
async def test_offline_lock_is_told_and_is_not_locked(env, value):
    await env.start(**ALL)
    await env.set(LOCK, value)
    await env.wait(4)
    assert env.calls == []
    await env.wait(30)
    assert env.texts() == ["I can't see Front lock. It is offline."]


async def test_stop_these_and_allow_again(env):
    await env.start(**ALL)
    await env.set(DOOR, "on")
    await env.wait(15)
    action = env.calls[0].data["data"]["actions"][0]["action"]
    for bad in ("BRAM_QUIET_left_open:lock.other", "BRAM_QUIET_x:" + DOOR, "BRAM_QUIET_"):
        env.hass.bus.async_fire("mobile_app_notification_action", {"action": bad})
    env.hass.bus.async_fire("mobile_app_notification_action", {"action": action})
    await env.hass.async_block_till_done()
    assert env.rules._muted == [f"left_open:{DOOR}"]
    await env.set(DOOR, "off")
    await env.set(DOOR, "on")
    await env.wait(15)
    assert len(env.calls) == 1
    env.rules.allow_all()
    await env.wait(1)
    assert len(env.calls) == 2


async def test_restart_does_not_repeat(env):
    await env.start(**ALL)
    await env.set(DOOR, "on")
    await env.wait(15)
    await env.rules._store.async_save({"kinds": env.rules._kinds, "muted": [],
                                       "told": sorted(env.rules._told)})
    env.stop()
    await env.start(env.entry)
    await env.wait(30)
    assert len(env.calls) == 1


async def test_door_that_loses_its_type_is_still_watched(env):
    await env.start(**ALL)
    await env.rules.run()
    env.hass.states.async_set(DOOR, "on", {})
    await env.wait(15)
    assert len(env.calls) == 1


async def test_daily_limit(env):
    await env.start(**ALL)
    for _ in range(DAILY + 5):
        await env.set(DOOR, "on")
        await env.wait(11)
        await env.set(DOOR, "off")
        await env.wait(0.5)
    assert len(env.calls) == DAILY


async def test_failed_send_is_tried_again(env):
    await env.start(**ALL)
    await env.set(DOOR, "on")
    with patch("custom_components.bram.house_rules.notify", return_value=False):
        await env.wait(15)
    await env.wait(1)
    assert len(env.calls) == 1


async def test_several_routine_messages_become_one(env):
    doors = [f"cover.d{i}" for i in range(4)]
    await env.start(entities=doors, offline=True)
    for door in doors:
        env.hass.states.async_set(door, "closed", {"device_class": "garage"})
    await env.wait(1)
    for door in doors:
        env.hass.states.async_set(door, "unavailable", {"device_class": "garage"})
    await env.wait(10)
    assert env.texts() == ["I can't see these. They are offline: d0, d1, d2, and d3."]
    assert env.calls[0].data["data"]["actions"] == []



async def test_windows_can_be_left_out(env):
    await env.start(left_open=True, away=True, open_windows=False)
    env.hass.states.async_set(DOOR, "on", {"device_class": "window", "friendly_name": "Window"})
    await env.wait(30)
    assert env.calls == []
    for person in (ALEX, SAM):
        await env.set(person, "not_home")
    await env.wait(5)
    assert env.texts() == ["Window is open, and everyone I track is away."]


MOTION, HEAT, HUMID, AC = ("binary_sensor.hall_motion", "sensor.attic", "sensor.bath_humidity",
                           "climate.home")
MORE = [LOCK, DOOR, ALEX, SAM, MOTION, HEAT, HUMID, AC]


async def more(env, **options):
    await env.start(MockConfigEntry(domain="bram", options={
        "entities": MORE, "phones": ["mobile_app_phone"], "night_from": "22:00:00",
        "night_to": "06:00:00", "open_minutes": 10, **options}))


async def test_open_at_night_even_in_quiet_hours(env):
    await more(env, open_night=True, quiet_from="21:00:00", quiet_to="07:00:00")
    await env.set(DOOR, "on")
    await env.wait(5)
    assert env.calls == []
    env.clock(23)
    await env.wait(5)
    assert env.texts() == ["Back door is open, and it's night."]


async def test_open_while_cooling(env):
    await more(env, open_climate=True)
    env.hass.states.async_set(AC, "cool", {"friendly_name": "Thermostat",
                                           "hvac_action": "idle"})
    await env.set(DOOR, "on")
    await env.wait(15)
    assert env.calls == []
    env.hass.states.async_set(AC, "cool", {"friendly_name": "Thermostat",
                                           "hvac_action": "cooling"})
    await env.wait(9)
    assert env.calls == []
    await env.wait(2)
    assert env.texts() == ["Back door has been open for 10 minutes while Thermostat is cooling."]


async def test_motion_while_away_once_until_someone_is_home(env):
    await more(env, motion_away=True)
    await env.set(ALEX, "not_home")
    await env.set(SAM, "not_home")
    for value in ("on", "off", "on", "off"):
        await env.set(MOTION, value)
        await env.wait(1)
    assert env.texts() == ["Motion at Hall motion while everyone I track is away."]
    await env.set(SAM, "home")
    await env.wait(1)
    await env.set(SAM, "not_home")
    await env.set(MOTION, "on")
    await env.wait(1)
    assert len(env.texts()) == 2


async def test_motion_with_someone_home_is_not_news(env):
    await more(env, motion_away=True)
    await env.set(MOTION, "on")
    await env.wait(5)
    assert env.calls == []


async def temperature(env, value, unit="°F", entity=HEAT):
    env.hass.states.async_set(entity, value, {"device_class": "temperature",
                                              "unit_of_measurement": unit,
                                              "friendly_name": "Attic"})
    await env.hass.async_block_till_done()


async def test_too_hot_must_last_and_uses_the_homes_unit(env):
    await more(env, too_hot=True)  # tests run in Celsius: 29 by default
    await temperature(env, "90")  # 32 C
    await env.wait(29)
    assert env.calls == []
    await env.wait(2)
    assert env.texts() == ["Attic is 32°C, above your 29°C limit."]


@pytest.mark.parametrize("value", ["unavailable", "unknown", "abc", "90"])
async def test_unknown_or_left_out_is_never_too_hot(env, value):
    await more(env, too_hot=True, comfort_skip=[HEAT] if value == "90" else [])
    await temperature(env, value)
    await env.wait(40)
    assert env.calls == []


async def test_near_freezing_ignores_quiet_hours(env):
    await more(env, freezing=True, too_cold=True, quiet_from="00:00:00", quiet_to="23:59:00")
    await temperature(env, "1", "°C")
    await env.wait(16)
    assert env.texts() == ["Attic is 1°C, near freezing. Pipes may freeze."]


async def test_a_thermostats_own_reading_counts(env):
    await more(env, too_cold=True, cold_below=18)
    env.hass.states.async_set(AC, "heat", {"friendly_name": "Thermostat",
                                           "current_temperature": 16})
    await env.wait(31)
    assert env.texts() == ["Thermostat is 16°C, below your 18°C limit."]


async def test_humid(env):
    await more(env, humid=True)
    env.hass.states.async_set(HUMID, "82", {"device_class": "humidity",
                                            "unit_of_measurement": "%",
                                            "friendly_name": "Bathroom"})
    await env.wait(31)
    assert env.texts() == ["Bathroom is 82% humid, above your 70% limit."]


async def test_humid_coming_and_going_is_told_once_a_day(env):
    """A reading around its limit all day: one message, not one each time it crosses."""
    await more(env, humid=True)
    attrs = {"device_class": "humidity", "unit_of_measurement": "%", "friendly_name": "Bathroom"}
    for _ in range(4):
        env.hass.states.async_set(HUMID, "74", attrs)
        await env.wait(31)
        env.hass.states.async_set(HUMID, "69", attrs)
        await env.wait(60)
    assert len(env.calls) == 1
    env.now += datetime.timedelta(days=1)
    env.hass.states.async_set(HUMID, "74", attrs)
    await env.wait(31)
    assert len(env.calls) == 2  # a new day: news again


async def test_a_restart_with_sensors_not_back_yet_does_not_repeat(env):
    await more(env, humid=True)
    attrs = {"device_class": "humidity", "unit_of_measurement": "%", "friendly_name": "Bathroom"}
    env.hass.states.async_set(HUMID, "82", attrs)
    await env.wait(31)
    await env.rules._store.async_save({"kinds": env.rules._kinds, "muted": [],
                                       "told": sorted(env.rules._told)})
    env.stop()
    env.hass.states.async_set(HUMID, "unavailable", attrs)
    await env.start(env.entry)
    await env.wait(2)
    env.hass.states.async_set(HUMID, "82", attrs)
    await env.wait(40)
    assert len(env.calls) == 1


async def test_asleep_helper_makes_it_night(env):
    await env.start(night=True, asleep=["input_boolean.asleep"])
    env.hass.states.async_set("input_boolean.asleep", "on")
    await env.set(LOCK, "unlocked")
    await env.wait(3)  # 2 PM, outside night hours, but someone is asleep
    assert env.texts() == ["Front lock is unlocked, and it's night."]
    env.hass.states.async_set("input_boolean.asleep", "unavailable")
    assert not env.rules.is_night()  # unknown changes nothing; the hours still count


async def test_everything_open_when_everyone_leaves_is_one_message(env):
    windows = ["binary_sensor.w1", "binary_sensor.w2"]
    await env.start(entities=[*windows, ALEX], away=True)
    for window, name in zip(windows, ("My window", "Mom's window"), strict=True):
        env.hass.states.async_set(window, "on", {"device_class": "window",
                                                 "friendly_name": name})
    await env.set(ALEX, "not_home")
    await env.wait(5)
    assert env.texts() == [
        "Everyone I track is away, and these are open or unlocked: My window and Mom's window."]



@pytest.mark.rule("F4")
async def test_unusual_hours_are_told_only_when_turned_on(env):
    said = "Back door is open at 2 PM. In the last 27 days it was never open at this hour."
    await env.start()
    env.rules.unusual = {DOOR: said}
    await env.set(DOOR, "on")
    await env.wait(1)
    assert env.texts() == []  # learned, so off until the owner turns it on
    env.stop()
    await env.start(unusual=True)
    env.rules.unusual = {DOOR: said}
    await env.wait(1)
    assert env.texts() == [said]
    await env.set(DOOR, "off")  # shut again: nothing more
    env.rules.unusual = {}
    await env.wait(1)
    assert len(env.texts()) == 1


async def test_an_unusual_reading_is_told(env):
    said = "Attic is 41°C at 3 AM. In the last 20 days it was never above 30°C at this hour."
    await more(env, unusual=True)
    await temperature(env, "41", "°C")
    env.rules.unusual = {HEAT: said}
    await env.wait(1)
    assert env.texts() == [said]


async def test_leaving_out_one_reading_leaves_out_its_whole_device(hass, env):
    from homeassistant.helpers import device_registry as dr
    from homeassistant.helpers import entity_registry as er
    from pytest_homeassistant_custom_component.common import MockConfigEntry as Entry
    owner = Entry(domain="test")
    owner.add_to_hass(hass)
    yard = dr.async_get(hass).async_get_or_create(config_entry_id=owner.entry_id,
                                                  identifiers={("t", "yard")}, name="Yard")
    for entity in (HEAT, HUMID):  # the outdoor sensor's temperature and its humidity
        er.async_get(hass).async_get_or_create("sensor", "t", entity, device_id=yard.id,
                                               suggested_object_id=entity.split(".")[1])
    await more(env, too_hot=True, humid=True, comfort_skip=[HEAT])  # only the temperature picked
    await temperature(env, "90")
    hass.states.async_set(HUMID, "95", {"device_class": "humidity", "unit_of_measurement": "%"})
    await env.wait(40)
    assert env.calls == []
    assert not [f for f in env.rules._facts() if f[1] in (HEAT, HUMID)]  # not watched at all


async def test_watching_shows_night_mode_only_while_it_is_night(env):
    reports = []
    await env.start(**ALL)
    env.rules._report = lambda items: reports.append(items) or True
    await env.wait(1)  # 14:00: not night, so not watched for
    assert not any(i["kind"] == "night" for r in reports for i in r)
    env.clock(23)
    await env.wait(1)
    assert {"kind": "night", "text": "Night mode: every lock is checked"} in reports[-1]
    env.clock(9)
    await env.wait(1)
    assert not any(i["kind"] == "night" for i in reports[-1])


async def test_what_happens_within_minutes_at_night_is_one_story(hass, env):
    """The lock unlocked at night, then a person at the front door: one message that grows,
    marked as a guess (B3). Each piece goes out the moment it comes."""
    from custom_components.bram.camera_watch import CameraWatch
    from custom_components.bram.incidents import TITLE, Incidents
    notes = []
    incidents = Incidents(lambda *a: notes.append(a))
    entry = MockConfigEntry(domain="bram", options={
        "entities": [LOCK, DOOR, ALEX, SAM], "phones": ["mobile_app_phone"],
        "night_from": "22:00:00", "night_to": "06:00:00", "open_minutes": 10,
        "camera_night": True, **ALL})
    env.entry = entry
    env.rules = HouseRules(hass, entry, incidents=incidents)
    env.stop = await env.rules.start()
    hass.config.components.add("frigate")
    cameras = CameraWatch(hass, entry, env.rules.everyone_away, env.rules.is_night,
                          incidents=incidents)
    await cameras.start()

    def person(i):
        return {"id": f"e{i}", "label": "person", "who": "", "zones": [],
                "start": env.now.timestamp(), "end": None, "picture": True, "summary": "x"}

    env.clock(23)
    await env.set(LOCK, "unlocked")
    await env.wait(3)
    assert env.texts() == ["Front lock is unlocked, and it's night."]  # at once, as before
    first = env.calls[0].data
    await cameras.weigh("front_door", person(1))
    await hass.async_block_till_done()
    second = env.calls[1].data
    assert second["title"] == TITLE and second["data"]["tag"] == first["data"]["tag"]
    lines = second["message"].splitlines()
    assert lines[0].startswith("These came within minutes of each other, so they may be")
    assert lines[1].endswith(": Front lock is unlocked, and it's night.")
    assert lines[2].endswith(": Someone at front door, and it's night.")
    assert second["data"]["image"].startswith("/api/frigate/")  # the picture still comes
    assert any(n[0].startswith("incident:") and n[1] == "open" for n in notes)
    # Long after: a new story, told on its own.
    env.now += datetime.timedelta(minutes=40)
    await cameras.weigh("yard", person(2))
    await hass.async_block_till_done()
    third = env.calls[2].data
    assert third["title"] == "BRAM camera" and third["data"]["tag"] != first["data"]["tag"]
    cameras.stop()


async def test_the_stove_left_on_when_everyone_leaves_or_someone_goes_to_sleep(hass, env):
    from homeassistant.helpers import device_registry as dr
    from homeassistant.helpers import entity_registry as er

    from custom_components.bram import cooking
    owner = MockConfigEntry(domain="smartthings")
    owner.add_to_hass(hass)
    stove = dr.async_get(hass).async_get_or_create(
        config_entry_id=owner.entry_id, identifiers={("smartthings", "range")},
        name="Samsung Range", model="TP1X_DA-KS-RANGE-0102X")
    parts = {}
    for key, object_id in (("burner", "samsung_range_burner_2_state"),
                           ("lamp", "samsung_range_lamp"),
                           ("control", "samsung_range_smart_control")):
        domain = "sensor" if key == "burner" else "binary_sensor"
        parts[key] = er.async_get(hass).async_get_or_create(
            domain, "smartthings", key, suggested_object_id=object_id,
            device_id=stove.id).entity_id
    cooking.refresh(hass)
    asleep = "input_boolean.bedtime"
    await env.start(entities=[LOCK, DOOR, ALEX, SAM, *parts.values()], asleep=[asleep],
                    cooking_on=True)
    hass.states.async_set(parts["lamp"], "on", {"friendly_name": "Samsung Range Lamp"})
    hass.states.async_set(parts["control"], "on", {"friendly_name": "Samsung Range Smart Control"})
    await env.set(parts["burner"], "running")
    hass.states.async_set(parts["burner"], "running",
                          {"friendly_name": "Samsung Range Burner 2 state"})
    await env.set(asleep, "off")
    await env.wait(5)
    assert env.calls == []  # cooking while home and awake is not news
    await env.set(ALEX, "not_home")
    await env.set(SAM, "not_home")
    await env.wait(3)
    assert env.texts() == ["Samsung Range is on (Burner 2), and everyone I track is away."]
    await env.set(ALEX, "home")
    await env.set(asleep, "on")
    await env.wait(3)
    assert env.texts()[-1] == "Samsung Range is on (Burner 2), and someone is going to sleep."
    hass.states.async_set(parts["burner"], "ready",
                          {"friendly_name": "Samsung Range Burner 2 state"})
    await env.wait(5)
    assert len(env.calls) == 2  # the lamp and Smart Control are not the stove cooking
    cooking.ENTITIES.clear()
