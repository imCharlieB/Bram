import datetime

from bram.trends import harder_text, working_harder

TODAY = datetime.date(2026, 7, 30)


def day(ago, hours, outside, target="73", action="cooling", name="Living room AC", cut=False):
    return {"day": (TODAY - datetime.timedelta(days=ago)).isoformat(), "name": name,
            "area": "Living room", "seconds": {action: hours * 3600, "idle": 3600},
            "targets": {target: 80000}, "starts": 5, "cut": cut, "outside": outside}


def month(recent_hours, before_hours=6.0, outside=85.0):
    # 12 degrees over the setting every day: 0.5 hours a degree before.
    return ([day(a, recent_hours, outside) for a in range(1, 8)]
            + [day(a, before_hours, outside) for a in range(8, 36)])


def test_running_longer_for_the_same_weather_is_noticed():
    (found,) = working_harder(month(8.4), TODAY)  # 0.7 hours a degree: 40% more
    assert found["more"] == 40
    assert harder_text(found) == (
        "Living room AC ran 40% longer cooling for the same weather in the last week than in "
        "the 28 days before. A dirty filter or a failing part can do this.")


def test_hotter_weather_is_not_working_harder():
    hot = [day(a, 12.0, 97.0) for a in range(1, 8)]  # twice the hours, twice the degrees
    before = [day(a, 6.0, 85.0) for a in range(8, 36)]
    assert working_harder(hot + before, TODAY) == []


def test_small_changes_mild_days_and_little_history_are_not_noticed():
    assert working_harder(month(7.0), TODAY) == []  # 17% more
    mild = [day(a, 3.0, 74.0) for a in range(1, 8)] + month(6.0)[7:]  # 1 degree: not a test
    assert working_harder(mild, TODAY) == []
    assert working_harder(month(8.4)[:15], TODAY) == []  # 8 days before: too few
    cut = [day(a, 8.4, 85.0, cut=True) for a in range(1, 8)] + month(6.0)[7:]
    assert working_harder(cut, TODAY) == []  # not all seen


def test_heating_and_a_range():
    days = ([day(a, 9.0, 30.0, "66 to 76", "heating", "Furnace") for a in range(1, 8)]
            + [day(a, 6.0, 30.0, "66 to 76", "heating", "Furnace") for a in range(8, 30)])
    (found,) = working_harder(days, TODAY)
    assert (found["name"], found["action"], found["more"]) == ("Furnace", "heating", 50)
    assert "longer heating" in harder_text(found)
