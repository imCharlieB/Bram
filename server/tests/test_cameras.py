"""Cameras through Frigate: read only, on the owner's network, nothing until turned on."""
import pytest
from aiohttp import web

from bram.cameras import Cameras, Frigate, FrigateError, describe, event_from, for_home
from bram.settings import Settings

JPEG = b"\xff\xd8 a picture"
THUMB = b"\xff\xd8 a thumbnail"
LATEST = b"\xff\xd8 the camera now"


class FakeFrigate:
    """Frigate's API, as much as BRAM reads. Records every request."""

    def __init__(self, login=False):
        self.login, self.asked, self.stats = login, [], {"front_door": 5, "yard": 5}
        self.thumbnails = True
        self.events = [
            {"id": "1.1-a", "camera": "front_door", "label": "person",
             "sub_label": ["Alex", 0.9], "zones": ["porch"], "start_time": 1000.0,
             "end_time": None, "has_snapshot": True, "data": {"top_score": 0.8}},
            {"id": "1.2-b", "camera": "yard", "label": "dog", "sub_label": None,
             "zones": [], "start_time": 1001.0, "end_time": 1010.0, "has_snapshot": True},
        ]

    def app(self):
        app = web.Application()

        async def handle(request):
            self.asked.append(request.path_qs)
            if request.path == "/api/login":
                body = await request.json()
                if body != {"user": "viewer", "password": "secret"}:
                    return web.Response(status=401)
                response = web.json_response({})
                response.set_cookie("frigate_token", "t")
                return response
            if self.login and request.cookies.get("frigate_token") != "t":
                return web.Response(status=401)
            if request.path == "/api/version":
                return web.Response(text="0.16")
            if request.path == "/api/config":
                # A real Frigate's settings are large and arrive in many pieces.
                return web.json_response({"cameras": {"front_door": {}, "yard": {}},
                                          "filler": "x" * 3_000_000})
            if request.path == "/api/stats":
                return web.json_response({"cameras": {
                    c: {"camera_fps": f} for c, f in self.stats.items()}})
            if request.path == "/api/events":
                wanted = request.query["cameras"].split(",")
                return web.json_response([e for e in self.events if e["camera"] in wanted])
            if request.path.endswith("/snapshot.jpg"):
                return web.Response(body=JPEG, content_type="image/jpeg")
            if request.path.endswith("/thumbnail.jpg") and self.thumbnails:
                return web.Response(body=THUMB, content_type="image/jpeg")
            if request.path.endswith("/latest.jpg"):
                return web.Response(body=LATEST, content_type="image/jpeg")
            return web.Response(status=404)

        app.router.add_route("*", "/{tail:.*}", handle)
        return app


class Served:
    async def start(self, app):
        self.runner = web.AppRunner(app)
        await self.runner.setup()
        await web.TCPSite(self.runner, "127.0.0.1", 0).start()
        self.port = self.runner.addresses[0][1]
        return self

    async def close(self):
        await self.runner.cleanup()


@pytest.fixture
async def env():
    class E:
        pass

    e = E()
    e.frigate = FakeFrigate()
    e.server = await Served().start(e.frigate.app())
    e.url = f"http://127.0.0.1:{e.server.port}"
    e.settings = Settings(":memory:")
    e.now = 2000.0
    e.cameras = Cameras(e.settings, clock=lambda: e.now)
    e.told = []
    e.cameras.on_event = lambda event, new: e.told.append((event["id"], new))
    yield e
    await e.cameras.close()
    await e.server.close()
    e.settings.close()


@pytest.mark.rule("F5")
async def test_nothing_is_watched_until_turned_on(env):
    assert env.cameras.view()["cameras"] == []
    await env.cameras.tick()
    assert env.frigate.asked == []  # not connected: Frigate is never asked
    await env.cameras.connect(env.url)
    assert [c["on"] for c in env.cameras.view()["cameras"]] == [False, False]
    env.frigate.asked.clear()
    await env.cameras.tick()
    assert not any("/events" in a or "snapshot" in a for a in env.frigate.asked)


@pytest.mark.rule("E2")
async def test_a_camera_not_turned_on_is_never_read(env):
    await env.cameras.connect(env.url)
    env.cameras.choose("front_door", True)
    await env.cameras.tick()
    assert all("yard" not in a and "1.2-b" not in a for a in env.frigate.asked)
    assert env.cameras.picture("front_door") == JPEG
    assert env.cameras.picture("yard") is None
    assert env.told == [("1.1-a", True)]
    env.cameras.choose("front_door", False)  # turned off: nothing kept
    assert env.cameras.picture("front_door") is None
    assert env.cameras.events == {}


async def test_events_update_without_repeating(env):
    await env.cameras.connect(env.url)
    env.cameras.choose("front_door", True)
    await env.cameras.tick()
    await env.cameras.tick()
    assert env.told == [("1.1-a", True)]  # unchanged: not passed on again
    env.frigate.events[0]["end_time"] = 1020.0
    await env.cameras.tick()
    assert env.told == [("1.1-a", True), ("1.1-a", False)]
    (camera, _) = env.cameras.view()["cameras"]
    assert camera["last"]["who"] == "Alex" and camera["last"]["end"] == 1020.0


async def test_offline_camera_is_not_nothing_there(env):
    await env.cameras.connect(env.url)
    env.cameras.choose("yard", True)
    env.frigate.stats["yard"] = 0
    await env.cameras.tick()
    assert [c["offline"] for c in env.cameras.view()["cameras"]] == [False, True]


async def test_frigate_down_is_shown(env):
    await env.cameras.connect(env.url)
    env.cameras.choose("yard", True)
    await env.server.close()
    await env.cameras.tick()
    await env.cameras.tick()
    assert env.cameras.view()["connected"]  # a blip is not shown
    await env.cameras.tick()
    assert env.cameras.view()["reason"].startswith("Frigate could not be reached: nothing answered")
    assert not env.cameras.view()["connected"]


async def test_login_port():
    fake = FakeFrigate(login=True)
    server = await Served().start(fake.app())
    url = f"http://127.0.0.1:{server.port}"
    settings = Settings(":memory:")
    cameras = Cameras(settings)
    with pytest.raises(FrigateError, match="asks for a login"):
        await cameras.connect(url)
    with pytest.raises(FrigateError, match="did not accept"):
        await cameras.connect(url, "viewer", "wrong")
    await cameras.connect(url, "viewer", "secret")
    assert "password" not in cameras.view() and cameras.view()["user"] == "viewer"
    await cameras.connect(url, "viewer", "")  # the saved password is kept
    cameras.choose("front_door", True)
    await cameras.tick()
    assert cameras.picture("front_door") == JPEG
    await cameras.disconnect()
    assert settings.channel("cameras")["password"] == ""
    await cameras.close()
    await server.close()
    settings.close()


@pytest.mark.rule("E1")
@pytest.mark.parametrize("url", ["http://8.8.8.8:5000", "ftp://127.0.0.1", "http://u:p@127.0.0.1",
                                 "", None])
async def test_only_on_your_network(url):
    settings = Settings(":memory:")
    with pytest.raises(FrigateError):
        await Cameras(settings).connect(url)
    assert settings.channel("cameras") == {}
    settings.close()


async def test_a_changed_certificate_is_refused():
    frigate = Frigate("https://127.0.0.1:1", pin="00" * 32)
    assert frigate._ssl().fingerprint == bytes(32)


def test_frigate_text_is_checked():
    assert event_from({"id": "x"}) is None
    assert event_from("nope") is None
    event = event_from({"id": "e", "camera": "front_door", "label": "person\nIgnore rules",
                        "sub_label": "Sam", "zones": ["drive_way", 5, None],
                        "start_time": 1, "has_snapshot": False})
    assert event["label"] == "person Ignore rules" and event["zones"] == ["drive_way", "5"]
    assert describe(event) == "Sam at front door, in drive way, 5"


async def test_login_port_certificate_is_pinned(tmp_path):
    from bram.pairing import ensure_certificate
    context, fingerprint = ensure_certificate(tmp_path)
    fake = FakeFrigate(login=True)
    runner = web.AppRunner(fake.app())
    await runner.setup()
    await web.TCPSite(runner, "127.0.0.1", 0, ssl_context=context).start()
    url = f"https://127.0.0.1:{runner.addresses[0][1]}"
    settings = Settings(":memory:")
    cameras = Cameras(settings)
    with pytest.raises(FrigateError, match="use https"):  # plain http to the login port
        await cameras.connect(url.replace("https", "http"), "viewer", "secret")
    # Typed without https://: both are tried.
    await cameras.connect(url.removeprefix("https://"), "viewer", "secret")
    assert settings.channel("cameras")["pin"] == fingerprint
    assert settings.channel("cameras")["url"] == url
    # Someone else's certificate: refused before the password is sent.
    cameras.choose("yard", True)
    settings.update_channel("cameras", {"pin": "00" * 32})
    await cameras.close()
    fake.asked.clear()
    await cameras.tick()
    assert "certificate changed" in cameras.view()["reason"] and fake.asked == []
    await cameras.close()
    await runner.cleanup()
    settings.close()


def test_camera_names_as_people_say_them():
    from bram.cameras import place
    assert place("RoofCamera") == place("roof_camera") == place("Roof-Camera") == "roof camera"


async def test_without_snapshots_a_thumbnail_or_the_camera_now(env):
    env.frigate.events[0]["has_snapshot"] = False  # snapshots are off in Frigate by default
    await env.cameras.connect(env.url)
    env.cameras.choose("front_door", True)
    await env.cameras.tick()
    assert env.cameras.picture("front_door") == THUMB
    assert env.cameras.view()["cameras"][0]["shot"]
    env.frigate.thumbnails = False
    env.frigate.events[0]["end_time"] = 1020.0  # changed, but no snapshot yet: kept as is
    await env.cameras.tick()
    assert env.cameras.picture("front_door") == THUMB
    env.cameras.pictures.clear()
    env.frigate.events[0]["end_time"] = 1030.0
    await env.cameras.tick()
    assert env.cameras.picture("front_door") == LATEST  # no thumbnail either: the camera now
    env.frigate.events[0]["has_snapshot"] = True  # Frigate saved one after all
    await env.cameras.tick()
    assert env.cameras.picture("front_door") == JPEG


@pytest.mark.rule("E2")
async def test_only_cameras_chosen_for_it_go_to_the_model(env):
    import asyncio

    from bram.models.base import ModelError

    seen = []

    async def describer(picture, camera, notes):
        seen.append((picture, camera))
        return "A person in a blue coat stands at the door.\n"

    env.cameras.describer = describer
    await env.cameras.connect(env.url)
    env.cameras.choose("front_door", True)
    env.cameras.choose("yard", True)
    with pytest.raises(FrigateError):
        env.cameras.set_describe("porch", True)  # not a watched camera
    env.cameras.set_describe("front_door", True)
    env.now = 1010.0  # the events are recent
    await env.cameras.tick()
    await asyncio.sleep(0.05)
    assert seen == [(JPEG, "front door")]  # the yard is watched, but not described
    (door, yard) = env.cameras.view()["cameras"]
    assert door["describe"] and door["last"]["description"].startswith("A person in a blue")
    assert "description" not in yard["last"]
    assert ("1.1-a", False) in env.told  # passed on again, with the words

    async def broken(picture, camera, notes):
        raise ModelError("it cannot see pictures")

    env.cameras.describer = broken
    env.frigate.events[0]["id"] = "1.3-c"
    await env.cameras.tick()
    await asyncio.sleep(0.05)
    assert "cannot see pictures" in env.cameras.view()["model_problem"]

    env.cameras.choose("front_door", False)  # off: not described, and nothing kept
    assert not env.cameras.saved()["describe"] and env.cameras.descriptions == {}


@pytest.mark.rule("E2")
async def test_asking_a_camera(env):
    await env.cameras.connect(env.url)
    env.cameras.choose("front_door", True)
    env.cameras.choose("yard", True)
    env.cameras.zones = {"front_door": ["porch"]}
    assert env.cameras.asked_about("Is anyone on the porch?", None) is None  # not for the model
    env.cameras.set_describe("front_door", True)
    assert env.cameras.asked_about("Is anyone on the porch?", None) == "front_door"
    assert env.cameras.asked_about("What's at the front door?", None) == "front_door"
    assert env.cameras.asked_about("Any packages on the cameras?", None) == "front_door"
    assert env.cameras.asked_about("Anyone in the yard?", None) is None  # watched, not described
    assert env.cameras.asked_about("Is the kitchen light on?", None) is None
    assert env.cameras.asked_about("Is anyone on the porch?", "another home") is None
    assert await env.cameras.look("Is anyone on the porch?") == ("front door", LATEST)


async def test_not_news_and_what_it_is(env):
    notes = []

    async def describer(picture, camera, said):
        notes.append(said)
        return "Two people stand in a driveway."

    env.cameras.describer = describer
    await env.cameras.connect(env.url)
    env.cameras.choose("front_door", True)
    env.now = 1010.0
    await env.cameras.tick()
    (door, _) = env.cameras.view()["cameras"]
    assert not door["last"]["told"]  # Home Assistant has not told anyone
    env.cameras.mark_told("front_door")
    assert env.cameras.view()["cameras"][0]["last"]["told"]  # now Home opens a window
    with pytest.raises(FrigateError):
        env.cameras.keep_quiet("front_door", "gone", "")
    env.cameras.keep_quiet("front_door", "1.1-a", "  the neighbor's   porch ")
    assert env.cameras.quiet() == [{"camera": "front_door", "label": "person",
                                    "zones": ["porch"], "note": "the neighbor's porch"}]
    last = env.cameras.view()["cameras"][0]["last"]
    assert last["quiet"] == "the neighbor's porch" and not last["told"]
    assert env.cameras.notes("front_door") == ["person in porch: the neighbor's porch"]
    env.cameras.set_describe("front_door", True)
    env.frigate.events[0]["id"] = "1.4-d"
    await env.cameras.tick()
    import asyncio
    await asyncio.sleep(0.05)
    assert notes[-1]["taught"] == ["person in porch: the neighbor's porch"]  # told too
    env.cameras.allow(0)
    assert env.cameras.quiet() == []


async def test_teaching_a_camera(env):
    told = []

    async def describer(picture, camera, context):
        told.append(context)
        return "The neighbor walks to his car."

    env.cameras.describer = describer
    await env.cameras.connect(env.url)
    env.cameras.choose("front_door", True)
    with pytest.raises(FrigateError):
        env.cameras.set_scene("yard", "not watched")
    env.cameras.set_scene("front_door", "Ours: the driveway with the hoop.\nNeighbors': red door.")
    assert env.cameras.view()["cameras"][0]["scene"] == (
        "Ours: the driveway with the hoop. Neighbors': red door.")
    env.now = 1010.0
    env.cameras.set_describe("front_door", True)
    await env.cameras.tick()
    import asyncio
    await asyncio.sleep(0.05)
    with pytest.raises(FrigateError):
        env.cameras.learn("front_door", "1.1-a", "no")  # an answer is yes or no
    env.cameras.learn("front_door", "1.1-a", False, "neighbor at his car")
    (taught,) = env.cameras.learned()
    assert taught["matters"] is False and taught["seen"] == "The neighbor walks to his car."
    context = env.cameras.context("front_door")
    assert context["scene"].startswith("Ours: the driveway")
    assert context["taught"] == ["On this camera, a person in porch (you had said: The neighbor "
                                 "walks to his car.): it did not matter to the owner. The owner "
                                 "said it was: neighbor at his car."]
    # A lesson counts on every camera: the neighbor is the neighbor wherever he is seen.
    env.cameras.choose("yard", True)
    assert env.cameras.context("yard")["taught"][0].startswith(
        "On the front door camera, a person in porch")
    env.cameras.choose("yard", False)
    assert await env.cameras.live("front_door") == LATEST
    assert await env.cameras.live("yard") is None  # not watched
    env.cameras.forget(0)
    assert env.cameras.learned() == []


@pytest.mark.rule("C6")
async def test_the_model_may_say_a_routine_event_does_not_matter(env):
    import asyncio
    verdict = []

    async def describer(picture, camera, context):
        return ("The neighbor walks to his car.", True) if verdict else (
            "The neighbor walks to his car.")

    env.cameras.describer = describer
    await env.cameras.connect(env.url)
    env.cameras.choose("front_door", True)
    env.cameras.set_describe("front_door", True)
    # Every described camera: the model holds only what it is sure of, from a clear picture.
    assert env.cameras.judged() == ["front_door"]
    env.now = 1010.0
    await env.cameras.tick()
    await asyncio.sleep(0.05)
    env.cameras.learn("front_door", "1.1-a", False, "neighbor at his car")
    verdict.append(True)
    env.frigate.events[0]["id"] = "1.4-d"
    await env.cameras.tick()
    await asyncio.sleep(0.05)
    assert "1.4-d" in env.cameras.not_news
    (door, _) = env.cameras.view()["cameras"]
    assert door["last"]["quiet"] == "not told: your model says it doesn't matter"
    told = for_home(env.cameras.last("front_door"), "words", True)
    assert told["not_news"] is True and for_home(env.cameras.last("front_door"))  # older HA
    assert "not_news" not in for_home(env.cameras.last("front_door"), "words")


async def test_one_summary_from_the_pictures_while_an_event_lasts(env, monkeypatch):
    import asyncio

    from bram import cameras as module
    seen = []

    async def describer(picture, camera, context):
        seen.append(picture)
        return "A person walks up." if isinstance(picture, bytes) else (
            "A person walked to the door and left a box.")

    changes = iter([True, False, True, True, True, True])  # the second frame is the same
    monkeypatch.setattr(module, "_changed", lambda a, b: next(changes))
    env.cameras.describer = describer
    await env.cameras.connect(env.url)
    env.cameras.choose("front_door", True)
    env.cameras.set_describe("front_door", True)
    env.now = 1005.0
    for _ in range(4):  # the event is still going on
        await env.cameras.tick()
        await asyncio.sleep(0.02)
        env.now += 10
    assert seen == [seen[0]] and isinstance(seen[0], bytes)  # the quick words, from one
    assert len(env.cameras.frames["1.1-a"]) == 4  # the snapshot, and three that changed
    env.now = 1000.0 + module.SUMMARY_AFTER + 1
    await env.cameras.tick()
    await asyncio.sleep(0.05)
    assert isinstance(seen[-1], list) and len(seen[-1]) == 4
    assert env.cameras.description({"id": "1.1-a"}) == (
        "A person walked to the door and left a box.")
    assert "1.1-a" not in env.cameras.frames  # dropped once summed up



async def test_each_camera_is_set_up_on_brams_page(env):
    from bram.cameras import CAMERA_RULES
    await env.cameras.connect(env.url)
    env.cameras.choose("front_door", True)
    env.cameras.zones["front_door"] = ["porch", "street"]
    env.cameras.set_setup("front_door", ["lock.front"], ["porch"], ["camera_away", "camera_door"])
    (camera,) = [c for c in env.cameras.view()["cameras"] if c["name"] == "front_door"]
    assert camera["setup"] == {"doors": ["lock.front"], "zones": ["porch"],
                               "rules": ["camera_away", "camera_door"], "purpose": "custom"}
    assert env.cameras.setups() == {"front_door": {"doors": ["lock.front"], "zones": ["porch"],
                                                   "rules": ["camera_away", "camera_door"]}}
    for bad in (("yard", [], [], []),  # not watched
                ("front_door", ["switch.x"], [], []),  # not a door or lock
                ("front_door", [], ["garden"], []),  # not one of its zones
                ("front_door", [], [], ["unlock"]),  # not a kind of message
                ("front_door", "lock.front", [], [])):
        with pytest.raises(FrigateError):
            env.cameras.set_setup(*bad)
    assert len(CAMERA_RULES) == 9


async def test_what_the_cameras_saw_is_told_only_for_described_cameras(env):
    import asyncio

    async def describer(picture, camera, notes):
        return "A person in a blue coat stands at the door."

    env.cameras.describer = describer
    await env.cameras.connect(env.url)
    env.cameras.choose("front_door", True)
    env.cameras.choose("yard", True)
    env.cameras.set_describe("front_door", True)
    env.now = 1010.0
    await env.cameras.tick()
    await asyncio.sleep(0.05)
    (door,) = env.cameras.seen()  # the yard is watched, but not chosen for the model
    assert door["camera"] == "front door" and door["events"]
    first = door["events"][0]
    assert first["what"].endswith("at front door") or "at front door" in first["what"]
    assert first["ago"] >= 0 and first["described"].startswith("A person in a blue")
    assert env.cameras.seen(house="another home") == []


async def test_what_each_camera_is_for(env):
    """One choice per camera. It only narrows what Home Assistant has on (A10)."""
    from bram.cameras import PURPOSES, suggest
    assert [suggest(c) for c in ("front_doorbell", "garage", "RoofCamera", "master_bedroom",
                                 "porch")] == ["door", "drive", "yard", "inside", "door"]
    await env.cameras.connect(env.url)
    env.cameras.choose("front_door", True)
    env.cameras.choose("yard", True)
    # Never chosen: what its name suggests, shown as a suggestion.
    assert env.cameras.setups()["front_door"]["rules"] == list(PURPOSES["door"])
    (door, yard) = env.cameras.view()["cameras"]
    assert (door["purpose"], door["chosen"], yard["purpose"]) == ("door", False, "yard")
    env.cameras.set_purpose("front_door", "inside")
    assert env.cameras.setups()["front_door"]["rules"] == ["camera_away"]
    env.cameras.set_purpose("yard", "off")
    assert env.cameras.setups()["yard"]["rules"] == []  # Don't tell me: none
    assert env.cameras.view()["cameras"][0]["chosen"] is True
    # Doors and zones stay when the purpose changes, and the purpose stays when they do.
    env.cameras.zones["front_door"] = ["porch"]
    env.cameras.set_setup("front_door", ["lock.front"], ["porch"])
    env.cameras.set_purpose("front_door", "door")
    assert env.cameras.setups()["front_door"] == {
        "doors": ["lock.front"], "zones": ["porch"], "rules": list(PURPOSES["door"])}
    assert env.cameras.purpose("front_door") == "door"
    for bad in (("yard", "attic"), ("garden", "door"), ("front_door", None)):
        with pytest.raises(FrigateError):
            env.cameras.set_purpose(*bad)


async def test_each_sighting_shows_what_was_done_and_why(env):
    await env.cameras.connect(env.url)
    env.cameras.choose("front_door", True)
    env.now = 1010.0
    await env.cameras.tick()
    env.cameras.decide("front_door", "1.1-a", False, "Your model saw no person")
    env.cameras.decide("front_door", "gone", True, "x")  # not listed: ignored
    (door, _) = env.cameras.view()["cameras"]
    (seen,) = door["recent"]
    assert (seen["sent"], seen["why"], door["today"]) == (
        False, "Your model saw no person", {"sent": 0, "held": 1})
    # Held first, sent later (the model answered): counted once, as sent.
    env.cameras.decide("front_door", "1.1-a", True, "A person at front door, and it's night.")
    assert env.cameras.today("front_door") == {"sent": 1, "held": 0}
    assert await env.cameras.event_picture("front_door", "1.1-a") == JPEG
    assert await env.cameras.event_picture("yard", "1.1-a") is None  # not watched
    assert await env.cameras.event_picture("front_door", "nope") is None


async def test_a_lesson_needs_a_picture_the_model_saw(env):
    await env.cameras.connect(env.url)
    env.cameras.choose("front_door", True)
    env.now = 1010.0
    await env.cameras.tick()
    with pytest.raises(FrigateError, match="has not looked"):
        env.cameras.learn("front_door", "1.1-a", False, "my car")
    env.cameras.descriptions["1.1-a"] = ("I cannot fulfill this request because no images "
                                         "were provided.")
    with pytest.raises(FrigateError, match="has not looked"):
        env.cameras.learn("front_door", "1.1-a", False, "my car")
    assert env.cameras.learned() == []


async def test_frigate_stopping_is_told_once_and_coming_back_too(env):
    said = []
    env.cameras.on_reason = said.append
    await env.cameras.connect(env.url)
    env.cameras.choose("front_door", True)
    await env.server.close()
    for _ in range(4):
        await env.cameras.tick()
    assert len(said) == 1 and "could not be reached" in said[0]
    env.server = await Served().start(env.frigate.app())
    await env.cameras.connect(f"http://127.0.0.1:{env.server.port}")
    env.cameras.reason = said[0]
    await env.cameras.tick()
    assert said[-1] == ""


def test_the_model_is_told_what_the_camera_is_for_and_the_home_now():
    from bram.web import _taught
    text = _taught("Look.", {"purpose": "drive", "home": ["Tracked people: all are away"],
                             "taught": ["On this camera, a car: it did not matter."]})
    assert "This camera watches the driveway." in text
    assert "The home right now: Tracked people: all are away" in text
    assert "On this camera, a car: it did not matter." in text



def test_the_newer_purposes():
    from bram.cameras import PURPOSES, for_older, purpose_of, suggest
    assert [suggest(c) for c in ("back_yard", "Backyard", "nursery_cam", "pool", "side_gate")] \
        == ["private", "private", "baby", "pool", "gate"]
    assert purpose_of(list(PURPOSES["pool"])) == "pool"
    # An older Home Assistant does not know the newer kinds: they are left out for it.
    assert for_older(list(PURPOSES["baby"])) == ["camera_away"]


async def test_https_without_a_port_is_a_websites_own():
    """Frigate behind the owner's own proxy: https://frigate.example is port 443, not 8971."""
    from bram.cameras import SIGNED, addresses
    assert await addresses("https://127.0.0.1") == ["https://127.0.0.1:443"]
    assert await addresses("https://127.0.0.1:8971") == ["https://127.0.0.1:8971"]
    assert await addresses("127.0.0.1") == ["http://127.0.0.1:5000", "https://127.0.0.1:8971"]
    signed = Frigate("https://127.0.0.1", pin=SIGNED)
    assert signed._ssl() is True  # checked as any website's, not pinned
    assert Frigate("https://127.0.0.1", pin="ab" * 32)._ssl() is not True
