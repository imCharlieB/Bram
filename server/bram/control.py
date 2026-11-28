"""Commands to control, read from the owner's own words by fixed patterns. No model is
involved: it cannot request an action, so it cannot be talked into one (A1, D4, F7).

Only the lights and switches Home Assistant says may be asked about, and its gate decides.
"""
from __future__ import annotations

import re
from typing import Any

_LEAD = r"^\s*(?:hey\s+)?(?:bram[,!.]?\s+)?(?:please\s+|can\s+you\s+|could\s+you\s+)?"
_END = r"\s*(?:please)?\s*[.!?]?\s*$"
ON_OFF = re.compile(_LEAD + r"(?:turn|switch|shut)\s+(on|off)\s+(?:the\s+)?(.+?)" + _END, re.I)
NAME_ON_OFF = re.compile(_LEAD + r"(?:turn|switch|shut)\s+(?:the\s+)?(.+?)\s+(on|off)" + _END,
                         re.I)
LEVEL = re.compile(_LEAD + r"(?:dim|set|turn|bring)\s+(?:the\s+)?(.+?)\s+(?:to|at|down\s+to|"
                   r"up\s+to)\s+(\d{1,3})\s*(?:%|percent)?" + _END, re.I)
_STOP = {"the", "light", "lights", "lamp", "switch", "plug", "in", "on", "my", "a", "of"}


def command(text: str) -> tuple[str, str, int | None] | None:
    """(action, what was named, brightness), or None if it is not a command."""
    if found := LEVEL.match(text):
        level = int(found.group(2))
        if level == 0:
            return "turn_off", found.group(1), None
        return "turn_on", found.group(1), level
    if found := ON_OFF.match(text):
        return f"turn_{found.group(1).lower()}", found.group(2), None
    if found := NAME_ON_OFF.match(text):
        return f"turn_{found.group(2).lower()}", found.group(1), None
    return None


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in _STOP}


def which(named: str, lights: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The ones whose names match best. More than one means ask which."""
    wanted = _words(named)
    if not wanted:
        return []
    scored = []
    for light in lights:
        have = _words(str(light.get("name", "")))
        if wanted <= have or have and have <= wanted:
            scored.append((len(wanted & have) / max(len(have | wanted), 1), light))
    if not scored:
        return []
    top = max(s for s, _ in scored)
    return [light for s, light in scored if s == top]


SAID = {"done": "{name} is {what}.",
        "unconfirmed": "I asked, but {name} did not report the change. Check it.",
        "failed": "Home Assistant could not change {name}.",
        "refused": "I can't: {reason}."}


def answer(result: dict | None, name: str, action: str, level: int | None) -> str:
    """Fixed words for what happened, said only once Home Assistant confirmed it (B1)."""
    if not isinstance(result, dict):
        return f"Home Assistant did not answer, so I don't know if {name} changed."
    what = f"on at {level}%" if level is not None else "on" if action == "turn_on" else "off"
    words = SAID.get(str(result.get("result")), "Something went wrong.")
    return words.format(name=name, what=what, reason=str(result.get("reason", ""))[:80])
