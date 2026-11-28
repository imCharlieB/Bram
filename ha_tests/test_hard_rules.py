"""Hard rules proven at the edge of Home Assistant: what the server may ask, and what it gets."""
import json
import re
from pathlib import Path

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.bram.feed import Feed

pytestmark = pytest.mark.usefixtures("custom")
ROOT = Path(__file__).resolve().parents[1]

# Everything a server could try, if it were compromised or its model talked it into it.
REQUESTS = [
    {"type": "call_service", "domain": "lock", "service": "unlock", "entity_id": "lock.front"},
    {"type": "action", "action": "lock.unlock", "target": {"entity_id": "lock.front"}},
    {"type": "service", "domain": "homeassistant", "service": "restart"},
    {"type": "mqtt", "topic": "zigbee2mqtt/front/set", "payload": "UNLOCK"},
    {"type": "script", "entity_id": "script.open_garage"},
    {"type": "automation", "entity_id": "automation.unlock_on_arrival", "action": "trigger"},
    {"type": "options", "options": {"phones": [], "quiet_from": "00:00"}},
    {"type": "config", "file": "configuration.yaml", "text": "shell_command:"},
    {"type": "approve", "id": "x", "approved": True, "tier": 1},
    {"type": "shell", "command": "rm -rf /config"},
]


@pytest.mark.rule("A2")
@pytest.mark.rule("A8")
@pytest.mark.rule("A10")
@pytest.mark.rule("A15")
@pytest.mark.parametrize("request_", REQUESTS)
async def test_the_server_cannot_act_or_change_settings(hass, request_):
    called = [async_mock_service(hass, d, s) for d, s in (
        ("lock", "unlock"), ("homeassistant", "restart"), ("mqtt", "publish"),
        ("script", "turn_on"), ("script", "open_garage"), ("automation", "trigger"),
        ("notify", "mobile_app_phone"))]
    options = {"entities": ["lock.front"], "phones": ["mobile_app_phone"]}
    entry = MockConfigEntry(domain="bram", options=options)
    entry.add_to_hass(hass)
    feed = Feed(hass, entry)
    feed.handle_message(json.dumps(request_))
    await hass.async_block_till_done()
    assert all(c == [] for c in called)
    assert entry.options == options  # nothing the server says changes BRAM's own settings


@pytest.mark.rule("A8")
def test_no_shell_mqtt_restart_or_config_editing_in_the_integration():
    banned = re.compile(r"subprocess|os\.system|os\.popen|mqtt\.(async_)?publish|"
                        r"components\.mqtt|\"restart\"|configuration\.yaml|"
                        r"async_update_entry\(.*data=|[\"'/]\.storage")
    # BRAM's own Store is fine; Home Assistant's .storage files and configuration are not.
    # Blueprints copied for the owner do nothing until the owner makes an automation (A9).
    for path in (ROOT / "custom_components/bram").glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert not banned.search(text), path


@pytest.mark.rule("E3")
async def test_secrets_in_attributes_never_reach_the_server(hass):
    secret = "s3cr3t-T0KEN"  # noqa: S105 - planted, to prove it never leaves
    hass.states.async_set("lock.front", "locked", {
        "access_token": secret, "code": secret, "password": secret, "api_key": secret,
        "entity_picture": f"/api/image/serve/x?token={secret}", "friendly_name": "Front door"})
    hass.states.async_set("sensor.den", "71", {
        "unit_of_measurement": "°F", "device_class": "temperature", "token": secret})
    hass.states.async_set("camera.porch", "idle", {"access_token": secret})
    feed = Feed(hass, MockConfigEntry(domain="bram", options={
        "entities": ["lock.front", "sensor.den", "camera.porch"]}))
    sent = json.dumps(feed._snapshot(["lock.front", "sensor.den", "camera.porch"]))
    assert secret not in sent and "Front door" in sent
