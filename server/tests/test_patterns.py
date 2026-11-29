"""Patterns that could be a nightly check: found by code from history, never by a model."""
import datetime
from zoneinfo import ZoneInfo

from bram.patterns import evening_checks

ZONE = ZoneInfo("America/Chicago")
NOW = datetime.datetime(2026, 11, 27, 15, tzinfo=ZONE).timestamp()


def night(days_ago, hour, minute=0):
    day = datetime.date(2026, 11, 27) - datetime.timedelta(days=days_ago)
    return datetime.datetime.combine(day, datetime.time(hour, minute), ZONE).timestamp()


def test_a_garage_often_open_late_is_a_pattern():
    changes = []
    for back in range(1, 29):
        changes.append(("cover.garage", "Garage door", "opening", night(back, 18), "yes"))
        if back % 3:  # two of every three nights it is shut only at midnight
            changes.append(("cover.garage", "Garage door", "opening", night(back, 23, 50),
                            "no"))
        else:
            changes.append(("cover.garage", "Garage door", "opening", night(back, 20, 30),
                            "no"))
        changes.append(("lock.front", "Front door", "lock", night(back, 21), "no"))
    changes.sort(key=lambda c: (c[0], c[3]))
    (found,) = evening_checks(changes, ZONE, NOW)
    assert found["entity_id"] == "cover.garage" and found["hour"] == 23  # the latest hour
    assert found["times"] == 19 and found["of"] == 28  # every night but each third


def test_unknown_never_counts_and_rare_is_not_a_pattern():
    changes = [("lock.back", "Back door", "lock", night(back, 22), "unknown")
               for back in range(1, 29)]
    changes += [("lock.back", "Back door", "lock", night(2, 21), "yes"),
                ("lock.back", "Back door", "lock", night(2, 23), "no")]
    assert evening_checks(sorted(changes, key=lambda c: c[3]), ZONE, NOW) == []


def test_a_light_left_on_while_everyone_is_away():
    from bram.patterns import left_on_away
    changes = []
    for back in range(1, 29):
        changes += [("person.al", "Al", "person", night(back, 8), "no"),
                    ("person.al", "Al", "person", night(back, 17), "yes")]
        if back % 2:  # every other day the kitchen light stays on after Al leaves
            changes += [("light.kitchen", "Kitchen light", "light", night(back, 7), "yes"),
                        ("light.kitchen", "Kitchen light", "light", night(back, 18), "no")]
        changes += [("light.porch", "Porch light", "light", night(back, 7, 55), "yes"),
                    ("light.porch", "Porch light", "light", night(back, 8, 5), "no")]
    changes.sort(key=lambda c: (c[0], c[3]))
    (found,) = left_on_away(changes, ZONE, NOW)
    assert found["entity_id"] == "light.kitchen" and found["hour"] == -1
    assert found["times"] == 14  # the porch light went off within ten minutes: not counted


def test_open_at_an_hour_it_never_is_is_unusual():
    from bram.patterns import unusual, unusual_text
    changes = []
    for back in range(1, 29):  # open every afternoon from 4 to 5, shut the rest of the day
        changes += [("cover.garage", "Garage door", "opening", night(back, 16), "yes"),
                    ("cover.garage", "Garage door", "opening", night(back, 17), "no")]
    late = night(0, 2, 5)  # tonight, open at 2 AM
    changes.append(("cover.garage", "Garage door", "opening", late, "yes"))
    changes.sort(key=lambda c: (c[0], c[3]))
    (found,) = unusual(changes, ZONE, late + 900)
    assert found["entity_id"] == "cover.garage" and found["hour"] == 2 and found["days"] == 27
    assert unusual_text(found) == ("Garage door is open at 2 AM. In the last 27 days it was "
                                   "never open at this hour.")
    assert unusual(changes, ZONE, late + 300) == []  # not yet ten minutes: maybe passing through
    usual = [c for c in changes if c[3] != late]
    usual.append(("cover.garage", "Garage door", "opening", night(0, 16, 10), "yes"))
    usual.sort(key=lambda c: (c[0], c[3]))
    assert unusual(usual, ZONE, night(0, 16, 30)) == []  # open when it usually is
    assert unusual(changes[-5:], ZONE, late + 900) == []  # too little history to know


def test_a_reading_far_from_its_usual_at_this_hour_is_unusual():
    from bram.patterns import unusual_readings, unusual_text

    now = night(0, 3, 20)  # 3 AM today
    # A freezer: between -2 and 1 at 3 AM for 20 nights. Power: 100 to 300 W.
    hourly = [(1, "Freezer", "°F", night(d, 3), -2.0, 1.0) for d in range(1, 21)]
    hourly += [(2, "Power", "W", night(d, 3), 100.0, 300.0) for d in range(1, 21)]
    recent = {1: [14.0, 15.0, 15.5, 16.0], 2: [150.0, 160.0, 170.0, 180.0]}
    (found,) = unusual_readings(hourly, recent, ZONE, now)
    assert found["device"] == 1
    assert unusual_text(found) == ("Freezer is 16°F at 3 AM. In the last 20 days it was "
                                   "never above 1°F at this hour.")
    # Big power in the night, below too.
    recent = {2: [2500.0] * 4}
    (found,) = unusual_readings(hourly, recent, ZONE, now)
    assert "Power is 2,500 W" in found["text"]
    assert unusual_readings(hourly, {2: [20.0] * 4}, ZONE, now)[0]["text"].count("below")
    # Only a moment out, just past its edge, or too little history: nothing.
    assert unusual_readings(hourly, {1: [0.0, 0.0, 0.0, 16.0]}, ZONE, now) == []
    assert unusual_readings(hourly, {1: [1.5] * 4}, ZONE, now) == []
    assert unusual_readings(hourly[:10], {1: [16.0] * 4}, ZONE, now) == []
