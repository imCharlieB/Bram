"""The owner's floor plan: a picture kept on the server, and a box per room on it."""
import pytest

from bram.floorplan import FloorPlan, PlanError, boxes, kind_of
from bram.settings import Settings

PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 64


@pytest.fixture
def plan(tmp_path):
    settings = Settings(tmp_path / "s.db")
    yield FloorPlan(settings)
    settings.close()


def test_only_pictures_are_kept(plan):
    assert kind_of(PNG) == "image/png" and kind_of(b"\xff\xd8\xff\xe0") == "image/jpeg"
    assert kind_of(b"RIFF\0\0\0\0WEBPVP8 ") == "image/webp"
    for bad in (b"<svg onload=x>", b"GIF89a", b"", b"%PDF-1.7"):
        with pytest.raises(PlanError):
            plan.set_picture(bad)
    with pytest.raises(PlanError):
        plan.set_picture(PNG + b"\0" * 4_000_000)
    assert plan.view() == {"picture": "", "rooms": {}} and plan.picture() == (b"", "")


def test_a_picture_and_its_rooms(plan):
    with pytest.raises(PlanError):
        plan.set_rooms({"Kitchen": [0, 0, .5, .5]})  # no picture yet
    first = plan.set_picture(PNG)["picture"]
    assert plan.picture() == (PNG, "image/png")
    plan.set_rooms({" Kitchen ": [0, 0, .5, .5], "Den": [0.5, 0.5, 0.5, 0.5]})
    assert plan.view()["rooms"] == {"Kitchen": [0, 0, .5, .5], "Den": [.5, .5, .5, .5]}
    # A clearer picture keeps the rooms, and gets a new tag so the page shows it.
    again = plan.set_picture(PNG + b"1")
    assert again["picture"] != first and again["rooms"]["Kitchen"] == [0, 0, .5, .5]
    assert plan.picture()[0] == PNG + b"1"
    plan.remove()
    assert plan.view() == {"picture": "", "rooms": {}} and plan.picture() == (b"", "")


@pytest.mark.parametrize("rooms", [
    [], {"": [0, 0, .5, .5]}, {"x" * 61: [0, 0, .5, .5]}, {"A": [0, 0, .5]},
    {"A": [0, 0, "1", .5]}, {"A": [0, 0, True, .5]}, {"A": [-.1, 0, .5, .5]},
    {"A": [.6, 0, .5, .5]}, {"A": [0, 0, 0, .5]}, {"A": [0, 1, .5, .5]},
    {str(i): [0, 0, .5, .5] for i in range(61)}])
def test_boxes_must_be_inside_the_picture(rooms):
    with pytest.raises(PlanError):
        boxes(rooms)
