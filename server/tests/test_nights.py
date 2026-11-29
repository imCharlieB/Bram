import datetime
from zoneinfo import ZoneInfo

from bram.history import History
from bram.nights import MIN_SEEN, quiet_gap, summarize
from bram.world import Event, World

UTC = ZoneInfo("UTC")
NIGHT = datetime.datetime(2026, 1, 4, 18, tzinfo=datetime.UTC).timestamp()  # 6 PM
NOW = NIGHT + 20 * 3600  # 2 PM the next day
ALL = range(int(NIGHT), int(NIGHT + 18 * 3600), 300)


def at(minutes):
    return NIGHT + minutes * 60


def test_longest_quiet_stretch():
    assert quiet_gap([0, 20, 60, 160]) == [300, 800]
    assert quiet_gap([]) is None and quiet_gap([5]) is None
    assert quiet_gap([0, 10, 20]) is None  # no long quiet
    assert quiet_gap([0, 200]) is None  # nobody home


def test_a_watched_night_becomes_its_quiet_stretch():
    changes = [(1, "motion", at(0), "no"), (1, "motion", at(5), "yes"),
               (1, "motion", at(345), "no"), (1, "motion", at(346), "yes"),
               (1, "motion", at(780), "no"), (1, "motion", at(781), "yes")]
    found = summarize(changes, ALL, UTC, NOW)
    assert found["nights"] == {"2026-01-04": [345, 780]}


def test_a_night_not_watched_is_left_out():
    changes = [(1, "motion", at(0), "no"), (1, "motion", at(5), "yes"),
               (1, "motion", at(780), "no"), (1, "motion", at(781), "yes")]
    assert summarize(changes, list(ALL)[:MIN_SEEN - 1], UTC, NOW)["nights"] == {}


def test_motion_ending_is_not_activity_and_unknown_is_not_a_change():
    changes = [(1, "motion", at(0), "no"), (1, "motion", at(10), "yes"),
               (1, "motion", at(300), "no"),  # motion clearing is not someone moving
               (1, "motion", at(400), "unknown"), (1, "motion", at(410), "yes"),
               (1, "motion", at(700), "no"), (1, "motion", at(701), "yes")]
    assert summarize(changes, ALL, UTC, NOW)["nights"] == {"2026-01-04": [10, 700]}


def test_how_long_doors_stay_open_and_unknown_is_not_a_closing():
    changes = [(2, "opening", at(0), "no"), (2, "opening", at(10), "yes"),
               (2, "opening", at(17), "no"), (2, "opening", at(20), "yes"),
               (2, "opening", at(25), "unknown"), (2, "opening", at(30), "no")]
    assert summarize(changes, ALL, UTC, NOW)["opens"] == {"2026-01-04": [7]}
    # A day not over yet is left out.
    assert summarize(changes, ALL, UTC, at(60))["opens"] == {}


def test_history_counts_nights_from_what_it_recorded(tmp_path):
    clock = [NIGHT - 600]
    history = History(tmp_path / "h.db", lambda: True, clock=lambda: clock[0])
    world = World("h1", clock=lambda: clock[0])
    motion = 0
    while clock[0] < NOW:
        minutes = (clock[0] - NIGHT) / 60
        if minutes < 0 or minutes < 345 or minutes >= 780:
            motion += 1  # someone using the lights every minute, except 11:45 PM to 7 AM
            e = Event("h1", "light.hall", "light", "on" if motion % 2 else "off", "Hall", {})
            world.update(e)
            history.record(e, world)
        # The cats: motion all night long, which says nothing about the people.
        cat = Event("h1", "binary_sensor.den", "motion", "on" if int(minutes) % 7 else "off",
                    "Den motion", {})
        world.update(cat)
        history.record(cat, world)
        world.heartbeat()
        history.sample([world])
        clock[0] += 60
    assert history.learning("h1", UTC)["nights"] == {}  # the cats kept every night busy
    history.set_pets("h1", True)
    # The last light is at 11:44 PM, in the 11:40 step; the cats no longer count.
    assert history.learning("h1", UTC)["nights"] == {"2026-01-04": [340, 780]}
    assert history.learning("h2", UTC)["nights"] == {}  # another home's nights stay apart
    history.close()


async def test_sent_to_home_assistant_only_when_it_understands():
    from bram.server import HISTORY, HOUSES, SOCKETS, tell_learning

    class Socket:
        def __init__(self):
            self.sent = []

        async def send_json(self, message):
            self.sent.append(message)

    class Kept:
        on = True

        def learning(self, house_id, zone):
            return {"nights": {"2026-01-04": [345, 780]}, "opens": {}}

    world, ws = World("h1"), Socket()
    app = {SOCKETS: {"h1": ws}, HOUSES: {"h1": (world, None)}, HISTORY: Kept()}
    told = {}
    world.version = "0.33.0"
    await tell_learning(app, "h1", told)
    assert ws.sent == []
    world.version = "0.34.0"
    await tell_learning(app, "h1", told)
    await tell_learning(app, "h1", told)  # unchanged, so not again
    assert ws.sent == [{"type": "learned", "nights": {"2026-01-04": [345, 780]}, "opens": {}}]


async def test_habits_go_to_home_assistant_once_and_only_when_it_understands():
    from bram.server import FINDINGS, HOUSES, SOCKETS, tell_habits

    class Socket:
        def __init__(self):
            self.sent = []

        async def send_json(self, message):
            self.sent.append(message)

    class Found:
        def __init__(self):
            self.asked = set()

        def habits(self, house_id):
            return [] if "rules:k" in self.asked else [("rules:k", "You hid it 3 times.")]

        def suggested(self, house_id, key):
            self.asked.add(key)

    world, ws = World("h1"), Socket()
    app = {SOCKETS: {"h1": ws}, HOUSES: {"h1": (world, None)}, FINDINGS: Found()}
    world.version = "0.36.0"
    await tell_habits(app, "h1")
    assert ws.sent == []
    world.version = "0.37.0"
    await tell_habits(app, "h1")
    await tell_habits(app, "h1")
    assert ws.sent == [{"type": "suggest", "key": "rules:k", "why": "You hid it 3 times."}]


def test_a_sensor_busy_all_night_is_left_out_by_itself():
    """A presence sensor that sees someone breathe in bed must not hide every quiet night."""
    changes, nights = [], 4
    for n in range(nights):
        base = NIGHT + n * 86400
        changes += [(1, "motion", base, "no"), (1, "motion", base + 5 * 60, "yes"),
                    (1, "motion", base + 345 * 60, "no"), (1, "motion", base + 346 * 60, "yes"),
                    (1, "motion", base + 780 * 60, "no"), (1, "motion", base + 781 * 60, "yes")]
        for m in range(0, 18 * 60, 20):  # the bedroom presence sensor, all night long
            changes += [(2, "motion", base + m * 60, "yes"),
                        (2, "motion", base + m * 60 + 60, "no")]
    changes.sort(key=lambda c: (c[0], c[2]))
    seen = range(int(NIGHT), int(NIGHT + nights * 86400), 300)
    why = {}
    found = summarize(changes, seen, UTC, NOW + (nights - 1) * 86400, why)
    assert len(found["nights"]) == nights and why["ignored"] == [2] and why["no_quiet"] == 0
    # With only the busy sensor, nights are not quiet, and the page can say so.
    why = {}
    found = summarize([c for c in changes if c[0] == 2] + [(3, "motion", NIGHT, "no")],
                      seen, UTC, NOW, why)
    assert why["ignored"] == [2]


def test_the_bedtime_helper_says_when_the_night_is():
    """On at bedtime, off on waking: the night, whatever the motion sensors did."""
    changes = [(5, "asleep", at(0), "no"), (5, "asleep", at(290), "yes"),
               (5, "asleep", at(760), "no")]
    for m in range(0, 18 * 60, 20):  # a busy house all night
        changes += [(1, "motion", at(m), "yes"), (1, "motion", at(m + 1), "no")]
    changes.sort(key=lambda c: (c[0], c[2]))
    assert summarize(changes, ALL, UTC, NOW)["nights"] == {"2026-01-04": [290, 760]}
    # Left on for a day: not a night, and the motion sensors decide as before.
    stuck = [(5, "asleep", at(0), "no"), (5, "asleep", at(10), "yes")]
    assert summarize(stuck, ALL, UTC, NOW)["nights"] == {}


def test_with_pets_a_light_that_motion_turned_on_is_not_a_person():
    from bram.nights import summarize
    start = datetime.datetime(2026, 1, 4, 18, tzinfo=UTC).timestamp()

    def at(minutes):
        return start + minutes * 60

    areas = {1: "Kitchen", 2: "Kitchen", 3: "Hall"}
    changes = [(3, "light", at(0), "no"), (3, "light", at(5), "yes"),
               (3, "light", at(340), "no")]  # the people go to bed at 11:40 PM
    for minutes in (420, 540, 660):  # the cats in the kitchen at 1, 3, and 5 AM
        changes += [(1, "motion", at(minutes), "yes"), (1, "motion", at(minutes + 2), "no"),
                    (2, "light", at(minutes + 1), "yes"), (2, "light", at(minutes + 6), "no")]
    changes += [(3, "light", at(780), "yes")]  # 7 AM
    changes.sort(key=lambda c: (c[0], c[2]))
    seen = range(int(at(-60)) // 300 * 300, int(at(1100)), 300)
    now = at(1100)
    assert summarize(changes, seen, UTC, now)["nights"] == {}  # motion: never quiet
    found = summarize(changes, seen, UTC, now, pets=True, areas=areas)["nights"]
    assert found == {"2026-01-04": [340, 780]}
