"""Where chosen people are, and places by name: distances and directions, never coordinates."""
import json

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.bram.places import SEARCH, near, where
from custom_components.bram.queries import answer

pytestmark = pytest.mark.usefixtures("custom")
HOME = (40.0, -75.0)


@pytest.fixture
async def mom(hass):
    hass.config.latitude, hass.config.longitude = HOME
    # About 3.3 km north of home.
    hass.states.async_set("person.mom", "not_home", {
        "friendly_name": "Mom", "latitude": 40.03, "longitude": -75.0})
    hass.states.async_set("person.dad", "home", {"friendly_name": "Dad"})


async def test_off_until_people_are_chosen(hass, mom):
    entry = MockConfigEntry(domain="bram", options={})
    assert await answer(hass, entry, {}, "where", "") == {"error": "off"}
    assert await answer(hass, entry, {}, "place", "Walmart") == {"error": "off"}


async def test_where_without_coordinates(hass, mom):
    entry = MockConfigEntry(domain="bram", options={"locate": ["person.mom", "person.dad"]})
    found = await where(hass, entry)
    assert found["people"][0] == {"name": "Mom", "at": "not_home", "from_home": "3.3 km"}
    assert found["people"][1] == {"name": "Dad", "at": "home"}
    assert "40.03" not in json.dumps(found)


async def test_a_place_behind_or_ahead_on_the_way_home(hass, mom, aioclient_mock):
    aioclient_mock.get(SEARCH, json=[
        {"lat": "40.05", "lon": "-75.0", "display_name": "Walmart, North Road"},  # behind her
        {"lat": "40.01", "lon": "-75.0", "display_name": "Walmart, Main Street"},  # ahead
        {"lat": "40.03", "lon": "-74.9", "display_name": "Walmart, East Pike"}])  # off the way
    off = MockConfigEntry(domain="bram", options={"locate": ["person.mom"]})
    assert await near(hass, off, "Walmart") == {"error": "off"}  # the map has its own switch
    entry = MockConfigEntry(domain="bram", options={"locate": ["person.mom"],
                                                    "map_lookup": True})
    found = (await near(hass, entry, "Walmart"))["places"]
    by_name = {p["name"]: p for p in found}
    assert by_name["Walmart, North Road"]["behind"] and by_name["Walmart, North Road"][
        "on_the_way"]
    assert not by_name["Walmart, Main Street"]["behind"]
    assert not by_name["Walmart, East Pike"]["on_the_way"]
    sent = aioclient_mock.mock_calls[0][1]
    assert sent.query["q"] == "Walmart" and "40.03" not in str(sent)  # rounded area only
