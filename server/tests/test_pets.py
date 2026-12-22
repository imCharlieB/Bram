"""Pets: kept only with memory on, and reminders for pills, the vet, and birthdays, sent once
each at their time by code."""
import datetime

import pytest

from bram.pets import LATE, PetError, Pets, about, clean_pet
from bram.settings import Settings

REX = {"name": "Rex", "kind": "dog", "birthday": "2019-03-14", "vet": "Dr. Kim, 555-0100",
       "vet_due": "2027-01-10",
       "meds": [{"name": "heartworm pill", "days": "1", "times": ["08:00"]},
                {"name": "insulin", "days": "daily", "times": ["08:00", "20:00"]}]}


class Env:
    def __init__(self, path):
        self.on, self.sent, self.now = True, [], 0.0
        self.settings = Settings(path)
        self.settings.update({"timezone": "America/Chicago"})
        self.pets = Pets(self.settings, lambda: self.on, self.send, lambda: "h1",
                         clock=lambda: self.now)

    async def send(self, house, key, text):
        assert key.isalnum() and len(key) <= 40  # what Home Assistant accepts as the id
        self.sent.append(text)
        return True

    def at(self, text):
        zone = datetime.timezone(datetime.timedelta(hours=-6))  # Chicago in winter
        self.now = datetime.datetime.fromisoformat(text).replace(tzinfo=zone).timestamp()


@pytest.fixture
def env(tmp_path):
    e = Env(tmp_path / "b.db")
    yield e
    e.settings.close()


@pytest.mark.rule("E10")
def test_kept_only_with_memory_on(env):
    env.on = False
    with pytest.raises(PetError, match="Turn memory on"):
        env.pets.save(REX)
    assert env.pets.all() == [] and env.pets.for_question("When is Rex due at the vet?") == []


@pytest.mark.rule("E7")
def test_seen_changed_and_deleted(env):
    rex = env.pets.save(REX)
    assert rex["birthday"] == "03-14"  # the year is not kept
    env.pets.save({**rex, "vet": "Dr. Lee"})
    (kept,) = env.pets.all()
    assert kept["vet"] == "Dr. Lee" and kept["id"] == rex["id"]
    assert env.pets.remove(rex["id"]) and env.pets.all() == []


@pytest.mark.parametrize(("bad", "says"), [
    ({"name": ""}, "name"), ({"name": "Rex", "birthday": "2019-02-30"}, "not a real date"),
    ({"name": "Rex", "meds": [{"name": "pill", "times": []}]}, "time"),
    ({"name": "Rex", "meds": [{"name": "pill", "days": "someday", "times": ["08:00"]}]}, "when"),
    ({"name": "Rex", "meds": [{"name": "pill", "times": ["8 AM"]}]}, "time")])
def test_what_is_refused(bad, says):
    with pytest.raises(PetError, match=says):
        clean_pet(bad)


async def test_pills_vet_and_birthday_are_reminded_once_each(env):
    env.pets.save(REX)
    env.at("2027-01-01T07:59:00")
    await env.pets.tick()
    assert env.sent == []
    env.at("2027-01-01T08:00:30")
    await env.pets.tick()
    await env.pets.tick()  # once each
    assert sorted(env.sent) == ["Rex: heartworm pill", "Rex: insulin"]
    env.at("2027-01-02T08:00:30")  # the 2nd: insulin only
    await env.pets.tick()
    assert env.sent[-1] == "Rex: insulin" and len(env.sent) == 3
    env.at("2027-01-09T09:00:30")
    await env.pets.tick()
    assert "Rex is due at the vet tomorrow: Dr. Kim, 555-0100" in env.sent
    env.at("2027-03-14T09:00:30")
    await env.pets.tick()
    assert "It's Rex's birthday today" in env.sent


async def test_a_dose_too_late_is_let_go(env):
    env.pets.save(REX)
    env.at("2027-01-02T08:00:00")
    env.now += LATE + 60  # Home Assistant was away all morning
    await env.pets.tick()
    assert env.sent == []


def test_the_31st_is_the_last_day_of_a_short_month(env):
    env.pets.save({"name": "Luna", "meds": [{"name": "flea drops", "days": "31",
                                              "times": ["09:00"]}]})
    env.at("2027-02-28T09:01:00")
    assert [text for _, text in env.pets.due(env.now)] == ["Luna: flea drops"]


def test_the_model_hears_about_the_pet_asked_about(env):
    env.pets.save(REX)
    env.pets.save({"name": "Luna", "kind": "cat"})
    (said,) = env.pets.for_question("When is Rex due at the vet?")
    assert said.startswith("Rex (dog); birthday March 14; vet: Dr. Kim, 555-0100")
    assert "insulin every day at 8:00 AM, 8:00 PM" in said
    assert len(env.pets.for_question("Do any of the pets take medicine?")) == 2
    assert env.pets.for_question("Is the garage open?") == []
    assert about(env.pets.all()[1]) == "Luna (cat)"
