"""Decide what a question needs looked up, and put the answer in plain lines.

Plain rules choose; the model cannot ask for anything.
"""
from __future__ import annotations

import re

HISTORY = re.compile(
    r"\b(when|last|history|often|how many|how long|times|yesterday|today|tonight|overnight|"
    r"week|since|ago|earlier|recently|morning|did|was|were|been)\b", re.I)
PROBLEMS = re.compile(
    r"\b(errors?|logs?|problems?|issues?|repairs?|broken|failing|failed|wrong|batter(y|ies)|"
    r"updates?|unavailable|health)\b", re.I)
# Where someone is, or whether they passed a place on the way.
WHERE = re.compile(r"\b(where\s+(?:is|are|'s)|how\s+far|on\s+(?:his|her|their|the)\s+way|"
                   r"passed|pass(?:ing)?\s+by|gone\s+by|near|close\s+to|almost\s+home|"
                   r"left\s+(?:work|school)|still\s+at)\b", re.I)
# The place in "passed the Walmart yet", "near Target", "close to the gas station".
PLACE = re.compile(r"\b(?:passed|past|pass(?:ing)?\s+by|gone\s+by|near|close\s+to|at|to)\s+"
                   r"(?:the\s+|a\s+|an\s+)?([A-Za-z0-9'&.\- ]{2,40}?)(?:\s+(?:yet|already|"
                   r"on|now|today)\b|[?.!,]|$)", re.I)
NOT_PLACES = {"home", "work", "school", "here", "there", "him", "her", "them", "it", "us", "me"}
# A question about something BRAM found: why, what happened, has it happened before.
ABOUT = re.compile(r"\b(why|what\s+happened|what\s+changed|what\s+caused|cause[ds]?|happened\s+"
                   r"before|again|how\s+often|how\s+many\s+times|keeps?|kept|last\s+night|"
                   r"earlier|yesterday|drop(?:ped|s)?|fail(?:ed|s|ing)?|offline|went\s+down|broke|"
                   r"wrong\s+with|problem\s+with|error)\b", re.I)
SECURITY = re.compile(r"\b(secur\w*|hack\w*|exposed|intru\w*|safe|vulnerab\w*)\b", re.I)
CLIMATE = re.compile(
    r"\b(a/?c|hvac|air ?con\w*|heat(ing|er|ed)?|cool(ing|ed)?|furnace|thermostats?|climate|"
    r"temperatures?|run ?time|trends?)\b", re.I)
# Energy and water used: per day and week, from the meters' history.
USAGE = re.compile(
    r"\b(energy|electric\w*|power\s+(?:use|usage|bill)|kwh|kilowatt\w*|watts?|usage|"
    r"water\s+(?:use|usage|bill)|how\s+much\s+(?:power|water)|bills?|use[ds]?\s+(?:more|less))\b",
    re.I)
# What BRAM has been thinking about by itself.
THINKING = re.compile(r"\b(think\w*|thought\w*|on\s+your\s+mind|noticed|notice|worried|"
                      r"wonder\w*)\b", re.I)
MAX_LOOKUPS = 3


def _text(value: object, limit: int = 160) -> str:
    text = str(value) if isinstance(value, (str, int, float)) else ""
    return " ".join("".join(c if c.isprintable() else " " for c in text).split())[:limit]


def _list(value: object, limit: int) -> list:
    return value[:limit] if isinstance(value, list) else []


def history_lines(name: str, result: dict | None) -> list[str]:
    if result is None or result.get("error"):
        off = result is not None and result.get("error") == "off"
        return [f"History of {name}: " + (
            "turned off; the owner can turn it on in Home Assistant, BRAM, Configure, What BRAM "
            "may look into" if off else "could not be read")]
    changes = _changes(result)
    days = _text(result.get("days"), 4)
    if not changes:
        return [f"History of {name}: no changes recorded in {days} days"]
    counts, totals = result.get("counts"), result.get("totals")
    totals = totals if isinstance(totals, dict) else {}
    total = ", ".join(
        f"{_text(k, 20)} {_text(v, 8)} times, {_text(totals.get(k), 30)} in all"
        for k, v in sorted(counts.items())) if isinstance(counts, dict) else ""
    return [f"History of {name}, newest first, last {days} days. Use these lengths; do not work "
            "out your own: " + "; ".join(f"{c[0]} became {c[1]} {c[2]}" for c in changes),
            f"Totals for {name}: {total}"]


def _changes(result: dict) -> list[list[str]]:
    return [[_text(part, 40) for part in c] for c in _list(result.get("changes"), 20)
            if isinstance(c, list) and len(c) == 3]


def history_facts(name: str, result: dict | None) -> list[str]:
    """Shown beside the answer, straight from Home Assistant."""
    if result is None or result.get("error"):
        return []
    return [f"{name}: {c[1]} {c[0]}, {c[2]}" for c in _changes(result)[:4]]


def problem_lines(name: str, result: dict | None) -> list[str]:
    if result is None or result.get("error"):
        off = result is not None and result.get("error") == "off"
        return [f"Home Assistant problems in {name}: " + (
            "turned off; the owner can turn it on in Home Assistant, BRAM, Configure, What BRAM "
            "may look into" if off else "could not be read")]
    lines = [f"Home Assistant problems in {name}. Any cause you suggest is a guess; say so:"]
    for e in _list(result.get("errors"), 12):
        if isinstance(e, dict):
            lines.append(f"{_text(e.get('level'), 10)} from {_text(e.get('from'), 60)}, "
                         f"{_text(e.get('times'), 8)} times, first {_text(e.get('first'), 30)}, "
                         f"last {_text(e.get('last'), 30)}: {_text(e.get('text'))}")
    if result.get("more_errors"):
        lines.append(f"{_text(result['more_errors'], 6)} more log entries not shown")
    for key, label in (("failed", "Integrations that failed to start"),
                       ("repairs", "Open repairs"), ("low_batteries", "Low batteries"),
                       ("updates", "Updates waiting")):
        found = [_text(x, 80) for x in _list(result.get(key), 10)]
        lines.append(f"{label}: {', '.join(found) or 'none'}")
    lines.append(f"Entities unavailable now: {_text(result.get('unavailable'), 6)}")
    return lines


def _findings(result: dict) -> list[tuple[str, str]]:
    return [(_text(f.get("level"), 10), _text(f.get("text"), 200))
            for f in _list(result.get("findings"), 15) if isinstance(f, dict)]


def security_lines(name: str, result: dict | None) -> list[str]:
    if result is None or result.get("error"):
        off = result is not None and result.get("error") == "off"
        return [f"Security check of {name}: " + (
            "turned off; the owner can turn it on in Home Assistant, BRAM, Configure, What BRAM "
            "may look into" if off else "could not be read")]
    found = _findings(result)
    missed = ", ".join(_text(x, 60) for x in _list(result.get("not_checked"), 20))
    return [f"Security check of {name}, Home Assistant only. Never say it is secure or safe, even "
            "if nothing was found. Answer with these findings first, most serious first, then "
            "what was not checked.",
            *(f"{level}: {text}" for level, text in found),
            *([] if found else ["Nothing found by the checks that ran"]),
            f"Not checked: {missed or 'unknown'}"]


def security_facts(name: str, result: dict | None) -> list[str]:
    if result is None or result.get("error"):
        return []
    found = [f"{name}: {text}" for _, text in _findings(result)[:5]]
    return [*(found or [f"{name}: nothing found by the checks that ran"]),
            f"{name}: does not check your network, router, or passwords"]


def _hours(seconds: float) -> str:
    minutes = round(seconds / 60)
    hours, rest = divmod(minutes, 60)
    return f"{hours} h {rest} min" if hours else f"{rest} min"


def climate_text(entry: dict) -> str:
    ran = ", ".join(f"{_text(a, 20)} {_hours(s)}" for a, s in sorted(entry["seconds"].items()))
    sets = ", ".join(f"{_text(t, 20)} for {_hours(s)}" for t, s in sorted(
        entry["targets"].items(), key=lambda i: -i[1])[:4])
    out = f", outside about {entry['outside']:g}" if entry["outside"] is not None else ""
    cut = " (part of the day was not seen)" if entry["cut"] else ""
    return f"{_text(entry['name'], 60)} {entry['day']}: {ran}; set to {sets}{out}{cut}"


def compare_text(entry: dict) -> str:
    unit = _text(entry["unit"], 5)
    return (f"{_text(entry['area'], 40)}, last 7 days: {_text(entry['climate'], 60)} reads "
            f"{entry['climate_avg']:g}{unit} on average and {_text(entry['sensor'], 60)} "
            f"{entry['sensor_avg']:g}{unit}; the room sensor is {entry['apart']:+g}{unit} apart, "
            f"{entry['most']:g}{unit} at most")


def climate_lines(days: list[dict], pairs: list[dict]) -> list[str]:
    if not days and not pairs:
        return ["Heating and cooling history: nothing recorded yet"]
    return ["Heating and cooling, from BRAM's own history. Use these lengths; do not work out your "
            "own. A day that is missing had no run BRAM saw:",
            *(climate_text(d) for d in days[:30]), *(compare_text(p) for p in pairs[:10])]


def place_in(text: str) -> str:
    """The place a question names, if any, as the owner said it."""
    for found in PLACE.finditer(text):
        name = " ".join(found.group(1).split())
        if name.lower() not in NOT_PLACES:
            return name
    return ""


def where_lines(result: dict | None) -> list[str]:
    if not result or result.get("error") == "off":
        return ["Where people are: turned off; the owner can choose people under Privacy in "
                "Home Assistant"]
    if result.get("error"):
        return ["Where people are: could not be read"]
    lines = []
    for person in _list(result.get("people"), 10):
        if not isinstance(person, dict):
            continue
        name, at = _text(person.get("name"), 60), _text(person.get("at"), 60)
        if at == "home":
            lines.append(f"{name}: home")
            continue
        parts = [f"{name}: {'away' if at in ('not_home', '') else 'at ' + at}"]
        if person.get("from_home"):
            parts.append(f"{_text(person['from_home'], 20)} from home in a straight line")
        if person.get("heading"):
            parts.append(_text(person["heading"], 30))
        lines.append(", ".join(parts))
    return lines or ["Where people are: nobody chosen can be found"]


def place_lines(asked: str, result: dict | None) -> list[str]:
    if not result or result.get("error") == "off":
        return [f"Finding {asked}: looking places up is turned off; the owner can turn on "
                "OpenStreetMap under Privacy in Home Assistant"]
    if result.get("error"):
        return [f"Finding {asked}: the map could not be reached"]
    lines = []
    for place in _list(result.get("places"), 5):
        if not isinstance(place, dict):
            continue
        where = (f"{_text(place.get('name'), 120)}: {_text(place.get('from_home'), 20)} from "
                 f"home, {_text(place.get('from_them'), 20)} from "
                 f"{_text(place.get('person'), 60)}")
        if not place.get("on_the_way"):
            where += ", off to the side of the way home"
        elif place.get("behind"):
            where += ", farther from home than them: most likely already passed"
        else:
            where += ", between them and home: most likely still ahead"
        lines.append(where)
    if not lines:
        return [f"Finding {asked}: none found between them and home"]
    return [*lines, "These are straight-line estimates, not roads. Say they are guesses."]
