"""Starting an oven, only with a tap on the owner's phone (A16, A4).

BRAM asks; Home Assistant checks everything here and sends the owner's phones one exact
request, such as "Start Samsung Range: Bake at 325°F for 4 h?". Only a tap on Approve, on the
phone of a Home Assistant admin, within two minutes, once, starts that exact mode, temperature,
and time (A4, A6). It runs only while someone is known to be home and the oven's own remote
control (Smart Control) is on at the oven. Burners and the cooktop are never turned on. Turning
the oven off needs no approval. Nothing from the server or a model reaches a service call
except through these checks (A1).
"""
from __future__ import annotations

import asyncio
import logging
import re
import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.core import Context, Event, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er

from . import cooking
from .gate import start_oven, stop_oven
from .notifier import for_admins, notify

_LOGGER = logging.getLogger(__name__)
APPROVE, REFUSE = "BRAM_OVEN_OK_", "BRAM_OVEN_NO_"
WAIT = 120  # seconds the owner has to tap Approve
CONFIRM = 30  # seconds for the oven to say it is cooking
EXPIRES = 30  # seconds a request from the server may wait
MAX_MINUTES = 12 * 60
# Which control is which, by its name on the oven's device. Never a burner or the cooktop.
NEVER = re.compile(r"burner|cooktop|hob|zone|element", re.I)
ROLES = {
    "mode": ("select", re.compile(r"(cooking|oven) mode|^mode$", re.I)),
    "setpoint": ("number", re.compile(r"set ?point|target temp|oven temp", re.I)),
    "time": ("number", re.compile(r"cook(ing)? time|timer|duration", re.I)),
    "start": ("button", re.compile(r"start", re.I)),
    "stop": ("button", re.compile(r"stop|cancel", re.I)),
    "remote": ("binary_sensor", re.compile(r"smart control|remote control|remote start", re.I)),
}


@dataclass
class _Asked:
    controls: dict[str, str]
    name: str
    mode: str
    temperature: int
    minutes: int
    person: str
    until: float


def _name(hass: HomeAssistant, entity_id: str) -> str:
    state = hass.states.get(entity_id)
    entry = er.async_get(hass).async_get(entity_id)
    return str((state.name if state else "") or (entry.original_name if entry else "") or
               entity_id)


def _length(minutes: int) -> str:
    hours, rest = divmod(minutes, 60)
    return " ".join(p for p in (f"{hours} h" if hours else "", f"{rest} min" if rest else "")
                    if p)


class Oven:
    def __init__(self, hass: HomeAssistant, phones: list[str], shared: Callable[[], list[str]],
                 someone_home: Callable[[], bool], allowed: Callable[[], bool],
                 note: Callable[..., None] = lambda *a: None,
                 clock: Callable[[], float] = time.time) -> None:
        self._hass, self._phones, self._shared = hass, phones, shared
        self._someone_home, self._allowed, self._note, self._clock = (
            someone_home, allowed, note, clock)
        self._asked: dict[str, _Asked] = {}
        self._seen: dict[str, float] = {}

    def ovens(self) -> list[tuple[str, dict[str, str]]]:
        """Each cooking appliance with something shared, and its oven controls by role."""
        shared = set(self._shared())
        found: dict[str, tuple[str, dict[str, str]]] = {}
        registry = er.async_get(self._hass)
        for entity_id in sorted(cooking.ENTITIES):
            device_id, name = cooking.device(self._hass, entity_id)
            if device_id == entity_id:
                continue
            siblings = [e.entity_id for e in er.async_entries_for_device(registry, device_id)]
            if not shared & set(siblings):
                continue
            if device_id in found:
                continue
            controls: dict[str, str] = {}
            for sibling in siblings:
                domain, label = sibling.split(".", 1)[0], _name(self._hass, sibling)
                label = label.removeprefix(name).strip()
                if NEVER.search(label):
                    continue
                for role, (wanted, pattern) in ROLES.items():
                    if domain == wanted and role not in controls and pattern.search(label):
                        controls[role] = sibling
            found[device_id] = (name, controls)
        return [v for v in found.values() if {"mode", "setpoint", "start"} <= v[1].keys()
                or "stop" in v[1]]

    def _why_not(self, controls: dict[str, str]) -> str | None:
        """Every check before asking, and again before starting (A16, B2)."""
        if not self._allowed():
            return "control is off in Home Assistant"
        if not self._someone_home():
            return "no one is known to be home"
        remote = self._hass.states.get(controls.get("remote", ""))
        if remote is None or remote.state != "on":
            return "Smart Control is not on at the oven"
        for role in ("mode", "setpoint", "start"):
            state = self._hass.states.get(controls.get(role, ""))
            # A button is unknown until first pressed; unavailable is unreachable for all.
            if (state is None or state.state == "unavailable"
                    or state.state == "unknown" and role != "start"):
                return "the oven cannot be reached"
        return None

    async def request(self, data: dict) -> dict[str, str]:
        """From the server: start or stop. Checked here; the server only learns the result."""
        now = self._clock()
        self._seen = {k: t for k, t in self._seen.items() if now - t < 600}
        rid, what, person = data.get("id"), data.get("what"), data.get("person")
        expires = data.get("expires")
        if (not isinstance(rid, str) or not 0 < len(rid) <= 32 or rid in self._seen
                or what not in ("start", "stop") or not isinstance(person, str)
                or not 0 < len(person) <= 64 or isinstance(expires, bool)
                or not isinstance(expires, (int, float))
                or not now <= expires <= now + EXPIRES + 5):
            return {"result": "refused", "reason": "not a valid request"}
        self._seen[rid] = now
        ovens = self.ovens()
        if not ovens:
            return {"result": "refused", "reason": "no oven is shared with BRAM"}
        name, controls = ovens[0]
        if what == "stop":
            return await self._stop(name, controls)
        mode, temperature, minutes = data.get("mode"), data.get("temperature"), data.get("minutes")
        if (not isinstance(temperature, int) or isinstance(temperature, bool)
                or not isinstance(minutes, int) or isinstance(minutes, bool)
                or not 1 <= minutes <= MAX_MINUTES or not isinstance(mode, (str, type(None)))):
            return {"result": "refused", "reason": "not a valid request"}
        if (why := self._why_not(controls)) is not None:
            return {"result": "refused", "reason": why}
        chosen = self._mode(controls["mode"], mode)
        if chosen is None:
            return {"result": "refused", "reason": f"the oven has no {mode} mode"}
        setpoint = self._hass.states.get(controls["setpoint"])
        low, high = (setpoint.attributes.get("min", 150), setpoint.attributes.get("max", 550)
                     ) if setpoint else (150, 550)
        if not low <= temperature <= high:
            return {"result": "refused", "reason": f"the oven takes {low} to {high} degrees"}
        unit = setpoint.attributes.get("unit_of_measurement", "°F") if setpoint else "°F"
        token = secrets.token_hex(8)
        self._asked = {k: a for k, a in self._asked.items() if a.until > now}
        self._asked[token] = _Asked(controls, name, chosen, temperature, minutes, person,
                                    now + WAIT)
        said = f"Start {name}: {chosen} at {temperature}{unit} for {_length(minutes)}?"
        sent = await notify(self._hass, await for_admins(self._hass, self._phones),
                            "BRAM: approve the oven", f"{said} Asked by {person}.",
                            f"bram_oven_{token}", safety=False,
                            actions=[{"action": APPROVE + token, "title": "Approve"},
                                     {"action": REFUSE + token, "title": "No"}])
        if not sent:
            self._asked.pop(token, None)
            return {"result": "refused", "reason": "no phone could be asked"}
        self._note(f"oven:{token}", "open", f"Asked: {said}", "message", "medium")
        return {"result": "asked", "reason": said}

    def _mode(self, entity_id: str, wanted: str | None) -> str | None:
        """The oven's own name for the mode asked for, or Bake when none was said."""
        state = self._hass.states.get(entity_id)
        options = [str(o) for o in (state.attributes.get("options") or [])] if state else []
        wanted = (wanted or "bake").casefold()
        return next((o for o in options if o.casefold() == wanted), None) or next(
            (o for o in options if wanted in o.casefold() and "no operation" not in o.casefold()),
            None)

    @callback
    def answered(self, event: Event) -> None:
        """A tap on the phone. Only Approve, on an admin's phone, in time, once (A4)."""
        action = event.data.get("action")
        if not isinstance(action, str) or not action.startswith((APPROVE, REFUSE)):
            return
        token = action.removeprefix(APPROVE).removeprefix(REFUSE)
        asked = self._asked.pop(token, None)  # one tap, once: never again
        if asked is None or action.startswith(REFUSE):
            if asked is not None:
                self._note(f"oven:{token}", "closed", "Not approved", "message", "low")
            return
        self._hass.async_create_task(self._approved(token, asked, event.context),
                                     "bram oven")

    async def _approved(self, token: str, asked: _Asked, context: Context) -> None:
        user = await self._hass.auth.async_get_user(context.user_id) if context.user_id else None
        why = ("it was not approved in time" if self._clock() > asked.until
               else "it was not approved on an admin's phone" if user is None or not user.is_admin
               else self._why_not(asked.controls))
        if why is not None:
            await self._tell(token, f"The oven was not started: {why}.")
            return
        _LOGGER.warning("Starting the oven, approved by %s: %s at %s for %s minutes",
                        user.name if user else "?", asked.mode, asked.temperature, asked.minutes)
        controls, ctx = asked.controls, Context(user_id=context.user_id)
        try:
            await start_oven(self._hass, controls, asked.mode, asked.temperature, asked.minutes,
                             ctx)
        except Exception as err:  # noqa: BLE001 - any failure is told, never hidden
            await self._tell(token, f"The oven did not start: {type(err).__name__}.")
            return
        if await self._cooking(controls, asked.name):
            end = "" if "time" in controls else " Set its timer on the oven: it has no timer here."
            await self._tell(token, f"{asked.name} started: {asked.mode} at {asked.temperature} "
                                    f"for {_length(asked.minutes)}.{end}")
        else:
            await self._tell(token, f"{asked.name} was asked to start but did not say it is "
                                    "cooking. Check the oven.")

    async def _cooking(self, controls: dict[str, str], name: str) -> bool:
        """Read it back: only the oven saying it is cooking counts as started (B1)."""
        any_part = next(iter(controls.values()))
        device_id, _ = cooking.device(self._hass, any_part)
        parts = [e.entity_id for e in er.async_entries_for_device(er.async_get(self._hass),
                                                                  device_id)]
        for _ in range(CONFIRM * 2):
            for entity_id in parts:
                state = self._hass.states.get(entity_id)
                label = _name(self._hass, entity_id)
                if (state is not None and not NEVER.search(label)
                        and cooking.running(entity_id, label, state.state)):
                    return True
            await asyncio.sleep(0.5)
        return False

    async def _stop(self, name: str, controls: dict[str, str]) -> dict[str, str]:
        """Off needs no approval (A16)."""
        if "stop" not in controls:
            return {"result": "refused", "reason": "the oven has no stop control here"}
        try:
            await stop_oven(self._hass, controls["stop"])
        except Exception as err:  # noqa: BLE001
            return {"result": "failed", "reason": type(err).__name__}
        self._note(f"oven:stop:{int(self._clock())}", "sent", f"{name} was turned off",
                   "message", "low")
        return {"result": "done", "reason": f"{name} was turned off"}

    async def _tell(self, token: str, text: str) -> None:
        await notify(self._hass, await for_admins(self._hass, self._phones), "BRAM oven", text,
                     f"bram_oven_{token}", safety=False, actions=[])
        self._note(f"oven:{token}", "sent", text, "message", "low")
        self._note(f"oven:{token}", "closed", "Over", "message", "low")

