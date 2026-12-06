import datetime
import json

import pytest

from bram.models.base import Reply
from bram.settings import Settings
from bram.watches import DAILY, GAP, Watches, describe, holds, make, within
from bram.world import Event, World

GARAGE = "binary_sensor.garage_door"
SHED = "sensor.shed_temperature"
ALEX = "person.alex"


class Env:
    def __init__(self, tmp_path):
        self.now = 1_000_000.0
        self.settings = Settings(tmp_path / "s.db")
        self.world = World("h1", clock=lambda: self.now)
        self.sent, self.hour = [], 23

        async def send(house, key, text):
            self.sent.append(text)
            return True

        self.watches = Watches(self.settings, lambda: {"h1": self.world}, send,
                               clock=lambda: self.now,
                               local=lambda at: datetime.datetime(2026, 12, 5, self.hour, 0))
        self.say(GARAGE, "opening", "off", "Garage door")
        self.say(SHED, "temperature", "80", "Shed temperature", values={"now": 80.0, "unit": "°F"})
        self.say(ALEX, "person", "home", "Alex")

    def say(self, entity, kind, state, name, **detail):
        self.world.update(Event("h1", entity, kind, state, name, detail))

    async def wait(self, minutes):
        for _ in range(int(minutes * 2)):
            self.now += 30
            self.world.heartbeat()
            await self.watches.tick()


@pytest.fixture
def env(tmp_path):
    e = Env(tmp_path)
    yield e
    e.settings.close()


GARAGE_AT_NIGHT = {"watch": True, "device": GARAGE, "state": "open", "above": None,
                   "below": None, "minutes": 0, "from": "22:00", "until": "06:00"}


def test_the_models_answer_is_checked_against_the_home(env):
    watch = make(GARAGE_AT_NIGHT, env.world)
    assert describe(watch) == "Garage door is open, between 10:00 PM and 6:00 AM"
    hot = make({**GARAGE_AT_NIGHT, "device": SHED, "state": "", "above": 90, "minutes": 30,
                "from": "", "until": ""}, env.world)
    assert describe(hot) == "Shed temperature is above 90°F for 30 minutes"
    for bad in ({**GARAGE_AT_NIGHT, "watch": False}, {**GARAGE_AT_NIGHT, "device": "lock.x"},
                {**GARAGE_AT_NIGHT, "state": "purple"}, {**GARAGE_AT_NIGHT, "from": "25:00"},
                {**GARAGE_AT_NIGHT, "until": ""}, {**GARAGE_AT_NIGHT, "minutes": -1},
                {**GARAGE_AT_NIGHT, "device": GARAGE, "state": "", "above": 3}, "x", None):
        assert make(bad, env.world) is None


def test_unknown_is_never_true(env):
    watch = make({**GARAGE_AT_NIGHT, "state": "closed"}, env.world)
    assert holds(watch, env.world)
    env.say(GARAGE, "opening", "unavailable", "Garage door")
    assert not holds(watch, env.world)
    env.now += 1000  # the home has gone quiet
    assert not holds(watch, env.world)


def test_hours_that_cross_midnight():
    watch = {"from": "22:00", "until": "06:00"}
    at = lambda h: datetime.datetime(2026, 12, 5, h, 0)  # noqa: E731
    assert within(watch, at(23)) and within(watch, at(2)) and not within(watch, at(12))
    assert within({"from": ""}, at(12))


async def test_told_once_each_time_within_its_hours(env):
    env.watches.add("h1", "the garage is open after 10", make(GARAGE_AT_NIGHT, env.world))
    await env.wait(1)
    assert env.sent == []
    env.say(GARAGE, "opening", "on", "Garage door")
    await env.wait(5)
    assert env.sent == ["Garage door is open, between 10:00 PM and 6:00 AM."]
    env.say(GARAGE, "opening", "off", "Garage door")
    await env.wait(1)
    env.now += GAP
    env.say(GARAGE, "opening", "on", "Garage door")
    await env.wait(1)
    assert len(env.sent) == 2  # closed, then open again: news again
    env.hour = 12
    env.say(GARAGE, "opening", "off", "Garage door")
    await env.wait(1)
    env.now += GAP
    env.say(GARAGE, "opening", "on", "Garage door")
    await env.wait(5)
    assert len(env.sent) == 2  # midday is outside its hours


async def test_minutes_restart_and_a_daily_limit(env):
    hot = make({**GARAGE_AT_NIGHT, "device": SHED, "state": "", "above": 90, "minutes": 30,
                "from": "", "until": ""}, env.world)
    env.watches.add("h1", "tell me if the shed is over 90 for half an hour", hot)
    env.say(SHED, "temperature", "95", "Shed temperature", values={"now": 95.0, "unit": "°F"})
    await env.wait(29)
    assert env.sent == []
    await env.wait(2)
    assert env.sent == ["Shed temperature is above 90°F for 30 minutes."]
    again = Watches(env.settings, lambda: {"h1": env.world}, env.watches.send,
                    clock=lambda: env.now)  # after an update
    env.watches = again
    await env.wait(60)
    assert len(env.sent) == 1  # still hot: not told again
    for _ in range(DAILY + 3):
        env.say(SHED, "temperature", "80", "Shed temperature", values={"now": 80.0})
        await env.wait(1)
        env.now += GAP
        env.say(SHED, "temperature", "95", "Shed temperature", values={"now": 95.0})
        await env.wait(31)
    assert len(env.sent) == DAILY


async def test_removed_watch_goes_quiet(env):
    item = env.watches.add("h1", "x", make(GARAGE_AT_NIGHT, env.world))
    assert env.watches.remove(item["id"])["id"] == item["id"]
    env.say(GARAGE, "opening", "on", "Garage door")
    await env.wait(5)
    assert env.sent == [] and env.watches.all() == []


class Model:
    def __init__(self, answer):
        self.answer, self.seen = answer, []

    async def chat(self, messages, tools=None, schema=None):
        self.seen.append(messages[-1].content)
        return Reply(json.dumps(self.answer))

    async def close(self):
        pass


async def test_the_model_sees_the_devices_once_and_a_question_is_no_watch(env):
    model = Model(GARAGE_AT_NIGHT)
    watch = await env.watches.understand("the garage is open after 10", env.world, model)
    assert watch["device"] == GARAGE
    assert f"{GARAGE} | Garage door | open or closed | closed" in model.seen[0]
    assert await env.watches.understand("x", env.world, Model({"watch": False})) is None
