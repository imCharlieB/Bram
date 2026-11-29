import datetime
from zoneinfo import ZoneInfo

from bram.usage import per_day, usage_text, week

ZONE = ZoneInfo("America/Chicago")
TODAY = datetime.date(2026, 11, 27)
NOW = datetime.datetime.combine(TODAY, datetime.time(12), ZONE).timestamp()


def hour(days_ago, h):
    day = TODAY - datetime.timedelta(days=days_ago)
    return datetime.datetime.combine(day, datetime.time(h), ZONE).timestamp()


def meter(device, name, unit, per_hour, days=15, start=1000.0, reset_at=None):
    """A meter going up by per_hour each hour, oldest first."""
    rows, value = [], start
    for d in range(days - 1, -1, -1):
        for h in range(24):
            at = hour(d, h)
            if at >= NOW:
                break
            lo = value
            value += per_hour
            if reset_at == (d, h):
                lo, value = 0.0, per_hour
            rows.append((device, name, unit, at, lo, (lo + value) / 2, value))
    return rows


def test_a_meter_counts_what_went_by_each_day():
    rows = meter(1, "House energy", "kWh", .5)
    (house,) = per_day(rows, ZONE, NOW)
    assert house["unit"] == "kWh"
    assert house["days"][0] == 6.0  # 12 hours so far today
    assert house["days"][1] == 12.0
    this, last = week(house)
    assert this == 84 and last == 84
    assert usage_text(house) == ("House energy: 6 kWh today, 12 kWh yesterday, 84 kWh in the "
                                 "last 7 days, about the same as the 7 days before")


def test_a_meter_that_restarts_is_not_a_loss():
    rows = meter(1, "House energy", "kWh", .5, reset_at=(1, 10))
    (house,) = per_day(rows, ZONE, NOW)
    assert house["days"][1] == 12.0


def test_watt_hours_and_power_readings():
    rows = meter(1, "Dryer energy", "Wh", 100.0)
    hours = [hour(d, h) for d in range(3) for h in range(24) if hour(d, h) <= NOW]
    rows += [(2, "Dryer power", "W", at, 0, 2000.0, 3000) for at in hours]
    rows += [(3, "Fridge power", "W", at, 0, 100.0, 300) for at in hours]
    found = per_day(rows, ZONE, NOW)
    assert [m["name"] for m in found] == ["Dryer energy", "Fridge power"]  # dryer counted once
    dryer, fridge = found
    assert dryer["days"][1] == 2.4  # 24 hours of 100 Wh
    assert fridge["days"][1] == 2.4  # 100 W for 24 hours
    assert fridge["from_power"]
    assert usage_text(fridge).endswith("(worked out from its power readings)")


def test_more_than_before():
    # Two weeks back at half a kWh an hour, then the last 8 days at twice that.
    late = [r for r in meter(1, "House energy", "kWh", .5) if r[3] < hour(7, 0)]
    value = late[-1][6]
    for d in range(7, -1, -1):
        for h in range(24):
            if hour(d, h) >= NOW:
                break
            late.append((1, "House energy", "kWh", hour(d, h), value, value + .5, value + 1))
            value += 1
    (house,) = per_day(late, ZONE, NOW)
    assert usage_text(house).endswith(
        "168 kWh in the last 7 days, 100% more than the 7 days before")


def test_water_without_two_weeks():
    rows = meter(1, "Water", "gal", 5.0, days=9)
    rows += [(1, "Water", "gal", hour(0, 12) + 1, 0, 0, 0)]  # ignored: no more than seen
    (water,) = per_day(rows, ZONE, NOW)
    assert water["unit"] == "gal"
    this, last = week(water)
    assert last is None  # the 7 days before were not seen
    assert "than the 7 days before" not in usage_text(water)


def test_other_units_are_not_usage():
    rows = [(1, "Freezer", "°F", hour(0, 1), 0, 1, 2), (2, "Battery", "%", hour(0, 1), 50, 50, 50)]
    assert per_day(rows, ZONE, NOW) == []
