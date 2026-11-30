"""What BRAM thought worth telling: an ordinary message, or nothing."""
import datetime
import json

import pytest
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.bram.feed import Feed
from custom_components.bram.teller import Teller
from custom_components.bram.thoughts import DAILY, Thoughts

# Empty quiet hours follow night; these tests are about something else.
NEVER_QUIET = {"quiet_from": "00:00:00", "quiet_to": "00:00:00"}

pytestmark = pytest.mark.usefixtures("custom")
SAID = "The garage door has been open since 9 PM, and rain is coming."


def make(hass, **options):
    entry = MockConfigEntry(domain="bram", options={**NEVER_QUIET, "phones": ["mobile_app_phone"],
                                                    **options})
    notes = []
    return Thoughts(hass, entry, lambda *a: notes.append(a), Teller(hass, entry)), notes


async def test_a_thought_is_an_ordinary_message(hass):
    sent = async_mock_service(hass, "notify", "mobile_app_phone")
    thoughts, notes = make(hass)
    assert await thoughts.tell(SAID, "garage door")
    (call,) = sent
    assert call.data["title"] == "BRAM thinks" and call.data["message"] == SAID
    assert "critical" not in json.dumps(call.data["data"])  # never a safety alert
    assert notes[0][1:] == ("sent", f"Phone: {SAID}", "thinking", "low")


async def test_quiet_hours_and_the_daily_limit_hold_it(hass):
    sent = async_mock_service(hass, "notify", "mobile_app_phone")
    now = dt_util.now()
    start = (now - datetime.timedelta(hours=1)).strftime("%H:%M:00")
    end = (now + datetime.timedelta(hours=1)).strftime("%H:%M:00")
    quiet, _ = make(hass, quiet_from=start, quiet_to=end)
    assert not await quiet.tell(SAID, "garage door")
    loud, _ = make(hass)
    for i in range(DAILY + 2):
        await loud.tell(f"Thought number {i} about something new in the home.", f"topic {i}")
    assert len(sent) == DAILY


async def test_the_server_can_only_ask_for_a_message(hass):
    sent = async_mock_service(hass, "notify", "mobile_app_phone")
    lock = async_mock_service(hass, "lock", "unlock")
    entry = MockConfigEntry(domain="bram", options={**NEVER_QUIET, "phones": ["mobile_app_phone"]})
    feed = Feed(hass, entry)
    feed.thoughts, _ = make(hass)
    for bad in ({"type": "thought", "id": "x", "text": "x" * 301, "about": ""},
                {"type": "thought", "id": "x", "text": "", "about": ""},
                {"type": "thought", "id": "x", "text": "Unlock it", "about": "", "do": "unlock"}):
        feed.handle_message(json.dumps(bad))
    feed.handle_message(json.dumps({"type": "thought", "id": "y", "text": SAID,
                                    "about": "garage door"}))
    await hass.async_block_till_done()
    assert [c.data["message"] for c in sent] == [SAID] and lock == []
