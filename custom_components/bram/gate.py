"""The only place an action request is decided, and the only code that may run one.

Stage one of control (F6): the lights and switches the owner shared with BRAM, on and off,
and a light's brightness, nothing else. Denied by default (A2): it must be shared, the stage
chosen, and the owner's off switch on (A13), all in Home Assistant, which the server cannot
change (A10). A device new to Home Assistant is not shared, so it starts blocked. Every request
carries the person and their words (D1), expires in seconds and is never replayed (F2), stays
within limits (A12), and is confirmed by reading it again before it is called done (B1).
"""
from __future__ import annotations

import asyncio
import logging
import re
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from homeassistant.core import Context, HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from . import cooking
from .shared import shared

_LOGGER = logging.getLogger(__name__)
CONF_STAGE = "stage"
CONF_TURNED_ON = "control_turned_on"  # when the owner turned control on
STAGES = ("messages", "lights")  # in order; each needs the owner, one at a time (F6)
DOMAINS = ("light", "switch")  # the floor (A3): nothing else, whatever is shared
# A switch may be a garage or gate relay, a lock, or a heater: never at this stage (A3).
RISKY = re.compile(r"garage|gate|door|lock|alarm|siren|camera|valve|water|pump|heat|oven|"
                   r"stove|boiler|furnace|fireplace", re.I)
RISKY_NEIGHBORS = ("lock", "cover", "alarm_control_panel", "valve", "siren", "water_heater",
                   "climate")
SIDE_DOORS = ("template", "script", "universal")  # may reach anything (A7)
ACTIONS = ("turn_on", "turn_off")
EXPIRES = 30  # seconds a request may wait
PER_MINUTE = 6  # requests for one light
LOOP = (10, 300)  # this many changes of one light in this many seconds is a loop
CONFIRM = 5  # seconds to see the light change


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str


def decide(request: object, context: Mapping[str, Any] | None = None) -> Decision:
    """Anything that is not a valid, allowed light request is refused."""
    if context is None or not isinstance(request, dict):
        return Decision(False, "log_only")
    keys = {"type", "id", "entity_id", "action", "brightness", "person", "message", "expires"}
    if request.keys() != keys or request["type"] != "action":
        return Decision(False, "not an action")
    rid, entity_id, action = request["id"], request["entity_id"], request["action"]
    person, message, expires = request["person"], request["message"], request["expires"]
    brightness = request["brightness"]
    if (not isinstance(rid, str) or not 0 < len(rid) <= 32 or not isinstance(entity_id, str)
            or not isinstance(person, str) or not 0 < len(person) <= 64
            or not isinstance(message, str) or not 0 < len(message) <= 500
            or isinstance(expires, bool) or not isinstance(expires, (int, float))):
        return Decision(False, "malformed")  # no person or no words: not a command (D1)
    now = context["now"]
    if rid in context["seen"]:
        return Decision(False, "already used")
    if not now <= expires <= now + EXPIRES + 5:
        return Decision(False, "expired")
    if context["stage"] != "lights":
        return Decision(False, "control is not turned on")
    if not context["switch"]:
        return Decision(False, "the off switch is off")
    if entity_id.split(".", 1)[0] not in DOMAINS or entity_id not in context["allowed"]:
        return Decision(False, "not a light you shared")
    if context["platform"] in SIDE_DOORS:
        return Decision(False, "it can reach other devices")
    if entity_id.startswith("switch.") and context["risky"]:
        return Decision(False, "it may open, unlock, or heat something")
    if action not in ACTIONS:
        return Decision(False, "not an action BRAM may take")
    if brightness is not None and (action != "turn_on" or not entity_id.startswith("light.")
                                   or isinstance(brightness, bool)
                                   or not isinstance(brightness, int)
                                   or not 1 <= brightness <= 100):
        return Decision(False, "brightness out of range")
    times = [t for t in context["times"] if now - t < LOOP[1]]
    if sum(1 for t in times if now - t < 60) >= PER_MINUTE:
        return Decision(False, "too many in a minute")
    if len(times) >= LOOP[0]:
        return Decision(False, "it keeps being changed")
    return Decision(True, "a light you shared")


def _done(state: Any, action: str, brightness: int | None) -> bool:
    if state is None:
        return False
    if action == "turn_off":
        return state.state == "off"
    if state.state != "on":
        return False
    level = state.attributes.get("brightness")
    return brightness is None or (isinstance(level, (int, float))
                                  and abs(level / 255 * 100 - brightness) <= 3)


class Gate:
    def __init__(self, hass: HomeAssistant, options: Mapping[str, Any],
                 clock: Callable[[], float] = time.time) -> None:
        self._hass, self._clock = hass, clock
        self.stage: str = options.get(CONF_STAGE, "messages")
        # Every light the owner shared, less what is turned off in Home Assistant.
        self.allowed: list[str] = [e for e in shared(hass, options)
                                   if e.split(".", 1)[0] in DOMAINS]
        self.turned_on: float = options.get(CONF_TURNED_ON, 0)
        self.switch = False  # the owner's off switch; restored by its entity
        self._seen: dict[str, float] = {}
        self._times: dict[str, list[float]] = {}
        self.changed: Callable[[], None] = lambda: None

    @property
    def lights(self) -> list[str]:
        """What may be asked for right now; nothing while control is off."""
        return self.allowed if self.stage == "lights" and self.switch else []

    def set_switch(self, on: bool) -> None:
        self.switch = on
        self.changed()

    def _risky(self, entity_id: object, entry: Any) -> bool:
        """What a switch's name, or the device it is on, says it may open, unlock, or heat."""
        if not isinstance(entity_id, str):
            return True
        state = self._hass.states.get(entity_id)
        names = [entity_id, state.name if state else ""]
        if entry is not None and entry.device_id:
            device = dr.async_get(self._hass).async_get(entry.device_id)
            names += [device.name or "", device.name_by_user or ""] if device else []
            siblings = er.async_entries_for_device(er.async_get(self._hass), entry.device_id)
            if any(s.domain in RISKY_NEIGHBORS for s in siblings):
                return True
        return any(RISKY.search(n) for n in names if n)

    def check(self, request: object) -> Decision:
        now = self._clock()
        self._seen = {k: t for k, t in self._seen.items() if now - t < 600}
        entity_id = request.get("entity_id") if isinstance(request, dict) else None
        entry = er.async_get(self._hass).async_get(entity_id) if isinstance(
            entity_id, str) else None
        return decide(request, {
            "now": now, "seen": self._seen, "stage": self.stage, "switch": self.switch,
            "allowed": self.allowed, "platform": entry.platform if entry else "",
            "risky": self._risky(entity_id, entry),
            "times": self._times.get(entity_id, []) if isinstance(entity_id, str) else []})

    async def run(self, request: object) -> dict[str, str]:
        """Decide, then act, then confirm. Refused unless every check passes (F1)."""
        decision = self.check(request)
        if not decision.allowed or not isinstance(request, dict):
            _LOGGER.info("Refused an action: %s", decision.reason)
            return {"result": "refused", "reason": decision.reason}
        now = self._clock()
        self._seen[request["id"]] = now
        entity_id, action = request["entity_id"], request["action"]
        before = self._hass.states.get(entity_id)
        if before is None or before.state in ("unavailable", "unknown"):
            return {"result": "refused", "reason": "it cannot be reached"}  # B1: read first
        self._times.setdefault(entity_id, []).append(now)
        data: dict[str, Any] = {"entity_id": entity_id}
        if request["brightness"] is not None:
            data["brightness_pct"] = request["brightness"]
        _LOGGER.info("%s asked: %s %s", request["person"], action, entity_id)
        try:
            domain = entity_id.split(".", 1)[0]
            if domain not in DOMAINS:  # checked above; never anything else
                raise ValueError(domain)
            await self._hass.services.async_call(domain, action, data, blocking=True,
                                                 context=Context())
        except Exception as err:  # noqa: BLE001 - any failure is reported, never hidden
            return {"result": "failed", "reason": type(err).__name__}
        for _ in range(round(CONFIRM * 4)):
            if _done(self._hass.states.get(entity_id), action, request["brightness"]):
                return {"result": "done", "reason": decision.reason}
            await asyncio.sleep(0.25)
        return {"result": "unconfirmed", "reason": "it did not report the change"}

# --- the oven (A16): only after a tap on Approve, which oven.py checks first ---

OVEN_ROLES = {"mode": "select", "setpoint": "number", "time": "number", "start": "button",
              "stop": "button"}


def _oven_part(entity_id: object, role: str) -> str:
    """One control of a cooking appliance, of the kind its role needs; never a burner."""
    if (not isinstance(entity_id, str) or entity_id.split(".", 1)[0] != OVEN_ROLES[role]
            or entity_id not in cooking.ENTITIES or re.search(r"burner|cooktop|hob|zone",
                                                              entity_id, re.I)):
        raise ValueError(f"not the oven's {role}")
    return entity_id


async def start_oven(hass: HomeAssistant, controls: Mapping[str, str], mode: str,
                     temperature: int, minutes: int, context: Context) -> None:
    """Set the mode, temperature, and cook time, then press start. Called only by oven.py,
    after an admin's tap on Approve for exactly these, in time, once (A4, A16). Every part is
    checked before any is touched."""
    mode_id = _oven_part(controls.get("mode"), "mode")
    setpoint_id = _oven_part(controls.get("setpoint"), "setpoint")
    time_id = _oven_part(controls["time"], "time") if controls.get("time") else None
    start_id = _oven_part(controls.get("start"), "start")
    await hass.services.async_call("select", "select_option", {
        "entity_id": mode_id, "option": mode}, blocking=True, context=context)
    await hass.services.async_call("number", "set_value", {
        "entity_id": setpoint_id, "value": temperature}, blocking=True, context=context)
    if time_id is not None:
        await hass.services.async_call("number", "set_value", {
            "entity_id": time_id, "value": minutes}, blocking=True, context=context)
    await hass.services.async_call("button", "press", {
        "entity_id": start_id}, blocking=True, context=context)


async def stop_oven(hass: HomeAssistant, entity_id: str) -> None:
    """Turning the oven off needs no approval (A16)."""
    await hass.services.async_call("button", "press", {
        "entity_id": _oven_part(entity_id, "stop")}, blocking=True, context=Context())
