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
# The oven, in the owner's own words. Starting it is only ever asked of their phone (A16).
OVEN_OFF = re.compile(_LEAD + r"(?:turn\s+(?:the\s+)?oven\s+off|turn\s+off\s+(?:the\s+)?oven|"
                      r"(?:stop|cancel|shut\s+off)\s+(?:the\s+)?oven)\b", re.I)
OVEN_START = re.compile(_LEAD + r"(?:start|set|preheat|turn\s+on|heat|put)\b.*\boven\b", re.I)
_DEGREES = re.compile(r"\b(\d{3})\s*(?:°\s*f?|degrees?|deg|f)?\b", re.I)
_HOURS = re.compile(r"\b(\d+(?:\.\d+)?|an?|one|two|three|four|five|six)\s*(?:and\s+a\s+half\s+)?"
                    r"(?:hours?|hrs?|h)\b(\s+and\s+a\s+half)?", re.I)
_MINUTES = re.compile(r"\b(\d+)\s*(?:minutes?|mins?)\b", re.I)
_SPOKEN = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}
MODES = ("convection bake", "convection roast", "air fry", "keep warm", "bake", "roast",
         "broil", "warm", "proof", "dehydrate")
YES = re.compile(r"^\s*(?:yes|yeah|yep|sure|ok(?:ay)?|do it|go ahead|please do|start it)"
                 r"\b[\s.!]*$", re.I)
# What BRAM says to offer it, so "yes" can mean exactly that and nothing else.
OFFERED = re.compile(r'say\s+"(start the oven at [^"]+)"', re.I)


def oven_command(text: str) -> dict[str, Any] | None:
    """Start or stop the oven, with its temperature, minutes, and mode, read by code."""
    if OVEN_OFF.match(text):
        return {"what": "stop"}
    if not OVEN_START.match(text):
        return None
    degrees = next((int(d) for d in _DEGREES.findall(text) if 150 <= int(d) <= 550), None)
    minutes = 0
    if found := _HOURS.search(text):
        count = found.group(1).lower()
        hours = float(_SPOKEN.get(count, 0) or count)
        if "half" in found.group(0).lower():
            hours += 0.5
        minutes += round(hours * 60)
    if found := _MINUTES.search(text):
        minutes += int(found.group(1))
    lowered = text.lower()
    mode = next((m for m in MODES if m in lowered), None)
    return {"what": "start", "temperature": degrees, "minutes": minutes or None, "mode": mode}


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
