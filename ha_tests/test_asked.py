"""Reminders and watches the owner set: an ordinary message to their phones, or nothing."""
import json

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.bram.asked import DAILY, Asked
from custom_components.bram.feed import Feed

pytestmark = pytest.mark.usefixtures("custom")


def make(hass, **options):
    entry = MockConfigEntry(domain="bram", options={"phones": ["mobile_app_phone"], **options})
    notes = []
    return Feed(hass, entry), Asked(hass, entry, lambda *a: notes.append(a[:2])), notes


async def test_a_reminder_and_a_watch_reach_the_phones_even_in_quiet_hours(hass):
    sent = async_mock_service(hass, "notify", "mobile_app_phone")
    feed, feed.asked, notes = make(hass, quiet_from="00:00:00", quiet_to="23:59:59")
    feed.handle_message(json.dumps({"type": "asked", "kind": "reminder", "id": "abc123",
                                    "text": "take the turkey out"}))
    feed.handle_message(json.dumps({"type": "asked", "kind": "watch", "id": "def456",
                                    "text": "Garage door is open."}))
    await hass.async_block_till_done()
    assert [(c.data["title"], c.data["message"]) for c in sent] == [
        ("BRAM reminder", "take the turkey out"), ("BRAM watch", "Garage door is open.")]
    assert ("reminders:abc123", "sent") in notes and ("watches:def456", "sent") in notes


async def test_the_server_can_only_ask_for_a_message(hass):
    sent = async_mock_service(hass, "notify", "mobile_app_phone")
    lock = async_mock_service(hass, "lock", "unlock")
    feed, feed.asked, _ = make(hass)
    for bad in ({"type": "asked", "kind": "unlock", "id": "a", "text": "x"},
                {"type": "asked", "kind": "reminder", "id": "a", "text": "x" * 301},
                {"type": "asked", "kind": "reminder", "id": "a/b", "text": "x"},
                {"type": "asked", "kind": "reminder", "id": "a", "text": "x", "do": "unlock"},
                {"type": "asked", "kind": "reminder", "id": "a", "text": ""}):
        feed.handle_message(json.dumps(bad))
    await hass.async_block_till_done()
    assert sent == [] and lock == []


async def test_a_daily_limit(hass):
    sent = async_mock_service(hass, "notify", "mobile_app_phone")
    _, asked, _ = make(hass)
    for i in range(DAILY + 3):
        await asked.tell("reminder", f"r{i}", f"Reminder {i}")
    assert len(sent) == DAILY
