"""Camera messages: fixed rules, the rest of the home, once, and the Frigate picture."""
import datetime
from unittest.mock import patch

import pytest
from homeassistant.core import Event
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.bram.camera_watch import CameraWatch

pytestmark = pytest.mark.usefixtures("custom")
START = datetime.datetime(2026, 1, 1, 15, tzinfo=datetime.UTC)


def event(i, label="person", who="", zones=(), at=None):
    return {"id": f"e{i}", "label": label, "who": who, "zones": list(zones),
            "start": (at or START).timestamp(), "end": None, "picture": True,
            "summary": "x"}


class Env:
    def __init__(self, hass):
        self.hass, self.now, self.away, self.night = hass, START, False, False
        self.calls = async_mock_service(hass, "notify", "mobile_app_phone")
        self.notes, self.decided = [], []
        hass.config.components.add("frigate")  # its picture in every message

    async def start(self, **options):
        entry = MockConfigEntry(domain="bram", options={"phones": ["mobile_app_phone"],
                                                        **options})
        self.watch = CameraWatch(self.hass, entry, lambda: self.away, lambda: self.night,
                                 lambda *a: self.notes.append(a),
                                 decided=lambda *a: self.decided.append(a))
        await self.watch.start()

    async def see(self, camera, raw):
        await self.watch.weigh(camera, raw)
        await self.hass.async_block_till_done()

    def texts(self):
        return [c.data["message"] for c in self.calls]


@pytest.fixture
async def env(hass):
    e = Env(hass)
    with patch("homeassistant.util.dt.utcnow", side_effect=lambda: e.now), patch(
            "homeassistant.util.dt.now", side_effect=lambda *a: dt_util.as_local(e.now)):
        yield e


@pytest.mark.rule("F5")
async def test_nothing_until_turned_on(env):
    await env.start()
    env.away = env.night = True
    await env.see("front_door", event(1))
    await env.see("porch", event(2, "package"))
    assert env.calls == []


async def test_person_while_away(env):
    await env.start(camera_away=True)
    await env.see("front_door", event(1))
    assert env.calls == []  # someone is home
    env.away = True
    await env.see("front_door", event(2, who="Alex", zones=["porch"]))
    assert env.texts() == ["Alex at front door, and everyone I track is away. In porch."]
    data = env.calls[0].data["data"]
    assert data["tag"] == "bram_camera_person"
    # Android shows three buttons: Does it matter, both ways, then Stop these.
    assert [a["title"] for a in data["actions"]] == ["It matters", "Doesn't matter",
                                                     "Stop these"]
    assert data["actions"][2]["action"] == "BRAM_CAMERA_front_door:person"
    # What was done with each, and why, for BRAM's page.
    assert env.decided == [
        ("front_door", "e1", False, "Not something the front door camera tells you about"),
        ("front_door", "e2", True, "Alex at front door, and everyone I track is away.")]


async def test_without_the_frigate_integration_the_message_says_why_no_picture(hass, env):
    hass.config.components.remove("frigate")
    await env.start(camera_package=True)
    await env.see("porch", event(1, "package"))
    assert "image" not in env.calls[0].data["data"]
    assert env.texts() == ["A package at porch. (No picture: add the Frigate integration to "
                           "Home Assistant.)"]


async def test_picture_from_the_frigate_integration(hass, env):
    await env.start(camera_package=True)
    await env.see("porch", event("1.5-ab", "package"))
    assert env.calls[0].data["data"]["image"] == "/api/frigate/notifications/e1.5-ab/snapshot.jpg"
    env.now += __import__("datetime").timedelta(hours=1)
    await env.see("porch", {**event("2", "package", at=env.now), "picture": False})
    assert env.calls[1].data["data"]["image"] == "/api/frigate/notifications/e2/thumbnail.jpg"


async def test_once_per_camera_and_across_cameras(env):
    await env.start(camera_night=True, camera_repeat=30)
    env.night = True
    await env.see("front_door", event(1))
    await env.see("front_door", event(1))  # the same event, updated
    env.now += datetime.timedelta(seconds=30)
    await env.see("driveway", event(2, at=env.now))  # walking past another camera
    env.now += datetime.timedelta(minutes=10)
    await env.see("front_door", event(3, at=env.now))  # same camera, too soon
    await env.see("driveway", event(4, at=env.now))  # another camera, later: news
    env.now += datetime.timedelta(minutes=31)
    await env.see("front_door", event(5, at=env.now))
    assert env.texts() == ["Someone at front door, and it's night.",
                           "Someone at driveway, and it's night.",
                           "Someone at front door, and it's night."]


async def test_two_events_at_the_same_moment_are_one_message(hass, env):
    import asyncio
    await env.start(camera_night=True)
    env.night = True
    sent = []

    async def slow_phone(hass, targets, title, text, *args, **kw):
        await asyncio.sleep(0.01)  # a real phone takes a moment to accept it
        sent.append(text)
        return True

    with patch("custom_components.bram.camera_watch.notify", slow_phone):
        await asyncio.gather(env.watch.weigh("garage", event(1)),
                             env.watch.weigh("garage", event(2)))
    assert sent == ["Someone at garage, and it's night."]


async def test_stranger_and_known_people(env):
    await env.start(camera_stranger=True)
    await env.see("front_door", event(1, who="Alex"))
    await env.see("yard", event(2))
    assert env.texts() == ["A person Frigate does not know at yard."]


async def test_quiet_hours_hold_routine_but_not_urgent(env):
    await env.start(camera_package=True, camera_away=True, quiet_from="00:00:00",
                    quiet_to="23:59:00")
    await env.see("porch", event(1, "package"))
    assert env.calls == [] and any(n[1] == "held" for n in env.notes)
    env.away = True
    await env.see("porch", event(2))
    assert len(env.calls) == 1


async def test_old_events_are_not_news(env):
    await env.start(camera_package=True)
    await env.see("porch", event(1, "package", at=START - datetime.timedelta(hours=1)))
    assert env.calls == []


async def test_stop_these(hass, env):
    await env.start(camera_package=True, camera_repeat=1)
    await env.see("porch", event(1, "package"))
    env.watch.answered(Event("mobile_app_notification_action",
                             {"action": "BRAM_CAMERA_porch:package"}))
    env.now += datetime.timedelta(hours=2)
    await env.see("porch", event(2, "package", at=env.now))
    assert len(env.calls) == 1
    env.watch.allow_all()
    await env.see("porch", event(3, "package", at=env.now))
    assert len(env.calls) == 2


async def test_person_at_an_open_or_unlocked_door(hass, env):
    hass.states.async_set("lock.front", "locked", {"friendly_name": "Front lock"})
    await env.start(camera_door=True, camera_setup={"front_door": {"doors": ["lock.front"]}})
    await env.see("front_door", event(1))
    assert env.calls == []
    hass.states.async_set("lock.front", "unlocked", {"friendly_name": "Front lock"})
    await env.see("front_door", event(2))
    await env.see("yard", event(3))  # not linked to that lock
    assert env.texts() == ["Someone at front door, and Front lock is unlocked."]
    hass.states.async_set("lock.front", "unavailable")
    env.now += datetime.timedelta(hours=1)
    await env.see("front_door", event(4, at=env.now))  # unknown is never open (B2)
    assert len(env.calls) == 1


async def test_a_car_must_stay_in_its_zone(hass, env):
    await env.start(camera_car=True, camera_setup={"driveway": {"zones": ["driveway"]}})
    passing = {**event(1, "car", zones=["street"]), "end": (START.timestamp() + 60)}
    await env.see("driveway", passing)  # outside the zones that count
    quick = {**event(2, "car", zones=["driveway"]), "end": START.timestamp() + 5}
    await env.see("driveway", quick)  # gone in 5 seconds: drove past
    assert env.calls == []
    stays = event(3, "car", zones=["driveway"])
    await env.see("driveway", stays)  # just arrived: not yet, but looked at again later
    assert env.calls == [] and len(env.watch._waiting) == 1
    env.watch.stop()
    env.now += datetime.timedelta(seconds=40)
    await env.see("driveway", stays)  # the second look: it stayed
    assert env.texts() == ["A car at driveway. In driveway."]


@pytest.mark.rule("A10")
async def test_brams_page_sets_each_camera_and_can_only_narrow(hass, env, caplog):
    await env.start(camera_package=True, camera_stranger=False, entities=["lock.front"])
    env.watch.from_page({"porch": {"doors": ["lock.front", "lock.not_shared"], "zones": [],
                                   "rules": ["camera_package", "camera_stranger"]}},
                        ["lock.front"])
    await hass.async_block_till_done()
    assert env.watch.setup("porch")["doors"] == ["lock.front"]  # only what is shared
    await env.see("porch", event(1))  # a stranger: turned off in Home Assistant, so never
    await env.see("porch", event(2, "package"))
    assert env.texts() == ["A package at porch."]
    assert ("BRAM's page set porch: messages: a package, a person Frigate does not know; "
            "zones: the whole picture; doors: lock.front") in caplog.text
    env.watch.from_page({"porch": {"doors": [], "zones": [], "rules": []}}, [])
    env.now += datetime.timedelta(hours=1)  # past the wait before the same message again
    await env.see("porch", event(3, "package", at=env.now))  # Don't tell me: none
    assert len(env.texts()) == 1
    assert env.decided[-1] == ("porch", "e3", False,
                               "Not something the porch camera tells you about")


async def test_each_camera_its_own_messages(env):
    await env.start(camera_package=True, camera_stranger=True,
                    camera_setup={"porch": {"rules": ["camera_package"]}})
    await env.see("porch", event(1))  # strangers are not for this camera
    await env.see("porch", event(2, "package"))
    await env.see("RoofCamera", event(4, "car"))  # its name already says camera
    assert env.decided[-1][3] == "Not something the roof camera tells you about"
    await env.see("yard", event(3))  # every message for a camera not set up
    assert env.texts() == ["A package at porch.", "A person Frigate does not know at yard."]


async def test_the_models_words_when_ready(env):
    await env.start(camera_package=True)
    await env.see("porch", {**event(1, "package"), "description": "A brown box by the mat."})
    assert env.texts() == ["A package at porch. A brown box by the mat."]


async def test_not_news_is_never_told(env):
    await env.start(camera_stranger=True)
    env.watch.quiet = [("yard", "person", ())]
    await env.see("yard", event(1))  # a person outside every zone: the neighbors
    await env.see("yard", event(2, zones=["path"]))  # on the owner's path: still news
    assert env.texts() == ["A person Frigate does not know at yard. In path."]


@pytest.mark.rule("C6")
async def test_does_it_matter_from_a_phone(env):
    told = []
    await env.start(camera_package=True, camera_repeat=1)
    env.watch._not_news = lambda *args: told.append(args) or True
    await env.see("porch", event(1, "package", zones=["steps"]))
    buttons = env.calls[0].data["data"]["actions"]
    assert buttons[:2] == [{"action": "BRAM_CAMYES_e1", "title": "It matters"},
                            {"action": "BRAM_CAMNEWS_e1", "title": "Doesn't matter"}]
    env.watch.answered(Event("mobile_app_notification_action", {"action": "BRAM_CAMNEWS_e1"}))
    env.watch.answered(Event("mobile_app_notification_action", {"action": "BRAM_CAMNEWS_e9"}))
    assert told == [("porch", "e1", False)]  # an event it never sent is ignored
    env.now += datetime.timedelta(hours=1)
    await env.see("porch", event(2, "package", zones=["steps"], at=env.now))
    assert len(env.calls) == 2  # it teaches the model; it holds nothing back


@pytest.mark.rule("C6")
async def test_the_model_may_hold_back_only_routine_camera_messages(env):
    await env.start(camera_package=True, camera_away=True)
    env.watch.judged = {"porch"}
    await env.see("porch", event(1, "package"))  # routine: waits for the model's words
    assert env.calls == [] and len(env.watch._waiting) == 1
    await env.see("porch", {**event(1, "package"), "description": "Our recycling bin.",
                            "not_news": True})
    assert env.calls == []  # the model says it is what the owner said doesn't matter
    assert "doesn't matter: Our recycling bin." in env.notes[-1][2]
    env.away = True
    await env.see("porch", {**event(2), "description": "The neighbor.", "not_news": True})
    # A person while away never waits and is never held, whatever the model says.
    assert env.texts() == ["Someone at porch, and everyone I track is away. The neighbor."]
    env.watch.stop()


@pytest.mark.rule("C6")
async def test_a_slow_model_never_holds_a_routine_message_for_long(env):
    await env.start(camera_package=True)
    env.watch.judged = {"porch"}
    await env.see("porch", event(1, "package"))
    assert env.calls == []
    env.watch.stop()
    env.now += datetime.timedelta(seconds=50)
    await env.see("porch", event(1, "package"))  # no words came: told anyway
    assert env.texts() == ["A package at porch."]


async def test_a_parked_car_seen_again_is_not_told_again(hass, env):
    await env.start(camera_car=True, camera_repeat=1)
    first = {**event(1, "car", zones=["driveway"]), "end": START.timestamp() + 60}
    await env.see("roof", first)
    assert len(env.texts()) == 1
    env.now += datetime.timedelta(hours=2)  # the camera moved and came back: a new event
    again = {**event(2, "car", zones=["driveway"], at=env.now),
             "end": env.now.timestamp() + 60}
    await env.see("roof", again)
    assert len(env.texts()) == 1 and "same car" in env.notes[-1][2]
    env.now += datetime.timedelta(hours=5)
    later = {**event(3, "car", zones=["driveway"], at=env.now), "end": env.now.timestamp() + 60}
    await env.see("roof", later)
    assert len(env.texts()) == 2


def looked(i, label="person", at=None, **seen):
    return {**event(i, label, at=at), "description": "Words.", "seen": seen}


@pytest.mark.rule("C6")
async def test_an_animal_frigate_took_for_a_person_is_no_message_day_or_night(env):
    await env.start(camera_stranger=True, camera_night=True, camera_repeat=1)
    env.watch.judged = {"porch"}
    await env.see("porch", looked(1, clear=True, person=False, package=False, urgent=False))
    env.night = True
    await env.see("porch", looked(2, clear=True, person=False, package=False, urgent=False))
    assert env.calls == []  # a cat at night wakes no one
    assert "Your model saw no person" in env.notes[-1][2]  # still listed, with its picture


@pytest.mark.rule("C6")
async def test_unsure_or_no_answer_goes_out_as_before(env):
    await env.start(camera_stranger=True, camera_repeat=1)
    env.watch.judged = {"porch"}
    await env.see("porch", looked(1))  # the model gave no sure answer
    env.now += datetime.timedelta(minutes=2)
    # "No person" in a picture it could not see well proves nothing: told.
    await env.see("porch", looked(3, at=env.now, clear=False, person=False, urgent=False))
    env.now += datetime.timedelta(minutes=2)
    await env.see("porch", looked(2, at=env.now, person=True, urgent=False))
    assert len(env.calls) == 3


@pytest.mark.rule("C6")
async def test_an_urgent_message_waits_for_the_look_twenty_seconds_at_most(env):
    await env.start(camera_night=True)
    env.night = True
    env.watch.judged = {"porch"}
    await env.see("porch", event(1))
    assert env.calls == []  # waiting for the model's look
    env.watch.stop()
    env.now += datetime.timedelta(seconds=21)
    await env.see("porch", event(1))  # no look came: told anyway
    assert env.texts() == ["Someone at porch, and it's night."]


async def test_a_package_the_model_sees_is_told_as_a_package(env):
    await env.start(camera_stranger=True, camera_package=True)
    env.watch.judged = {"porch"}
    await env.see("porch", looked(1, person=True, package=True, urgent=False))
    assert env.texts()[0].startswith("A package at porch.")


@pytest.mark.rule("C6")
async def test_the_model_can_make_it_urgent_even_in_quiet_hours(env):
    await env.start(camera_stranger=True, quiet_from="00:00:00", quiet_to="23:59:00")
    env.watch.judged = {"porch"}
    await env.see("porch", looked(1, person=True, urgent=True))
    assert env.texts() == ["A person Frigate does not know at porch. Your model says it looks "
                           "urgent. Words."]


@pytest.mark.rule("C6")
async def test_a_newer_event_on_a_busy_camera_never_loses_one_waiting_for_the_model(hass, env):
    """A person at night waits for the model's look; the cat comes next on the same camera;
    the model never answers. The person is still told, not dropped."""
    timers = []
    await env.start(camera_night=True)
    env.night = True
    env.watch.judged = {"porch"}
    cat = event(2, "cat", at=env.now)
    env.watch._latest = lambda camera: cat  # the newest event on that camera is the cat
    with patch.object(hass.loop, "call_later", lambda wait, again: timers.append(again) or
                      type("T", (), {"cancel": lambda self: None})()):
        await env.see("porch", event(1))
    assert env.calls == []  # waiting for the model's look
    env.now += datetime.timedelta(seconds=21)
    for again in timers:
        again()
    await hass.async_block_till_done()
    assert env.texts() == ["Someone at porch, and it's night."]
    assert env.decided[-1] == ("porch", "e1", True, "Someone at porch, and it's night.")


async def test_a_back_yard_a_pool_and_a_babys_crying(env):
    """Purposes from BRAM's page: a stranger in the back yard at once, even in quiet hours, and
    family only at night; anyone at the pool; crying, heard not seen, never waits for a look."""
    # Camera messages on in Home Assistant: every kind; each camera's purpose narrows it.
    await env.start(camera_away=True, camera_night=True, camera_door=True,
                    quiet_from="00:00:00", quiet_to="23:59:00")
    env.watch.from_page({
        "yard": {"doors": [], "zones": [], "rules": ["camera_away", "camera_door",
                                                     "camera_night", "camera_private"]},
        "pool": {"doors": [], "zones": [], "rules": ["camera_anyone"]},
        "nursery": {"doors": [], "zones": [], "rules": ["camera_away", "camera_private",
                                                        "camera_crying"]}}, [])
    env.watch.judged = {"yard", "pool", "nursery"}
    await env.see("yard", {**event(1, who="Alex"), "description": "Alex mows."})
    assert env.calls == []  # family by day
    await env.see("yard", {**event(2), "description": "A man by the fence."})
    env.now += datetime.timedelta(minutes=3)  # not the same moment as the yard
    await env.see("pool", {**event(3, who="Alex", at=env.now), "description": "Alex swims."})
    env.now += datetime.timedelta(minutes=3)
    await env.see("nursery", event(4, "crying", at=env.now))  # no picture to wait for
    assert env.texts() == [
        "A person Frigate does not know at yard, where no one should be. A man by the fence.",
        "Alex at pool. Alex swims.", "Crying at nursery."]
    env.night = True
    env.now += datetime.timedelta(hours=1)
    await env.see("yard", {**event(5, who="Alex", at=env.now), "description": "Alex."})
    assert env.texts()[-1] == "Alex at yard, and it's night. Alex."
