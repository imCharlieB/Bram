"""A read-only diagnostics key the owner makes (E9). It reads what helps find a fault, never
conversations, memories, pictures, or secrets, and it expires."""
from __future__ import annotations

import collections
import hashlib
import hmac
import json
import logging
import re
import secrets
import time
from collections.abc import Callable
from typing import Any

from .settings import Settings

CHANNEL = "diagnostics"
LIFETIME = 7 * 86400
PREFIX = "bramdiag_"
KEPT_LOG = 200
HIDDEN = "[hidden]"
# Channel values with these names are secrets, or point at one (an ntfy topic is its password).
SECRET_NAMES = ("token", "key", "secret", "pin", "password", "topic", "reply", "user_id",
                "phone_url")
NOT_READ = ("plan_picture",)  # a picture: never in the report, so nothing in it to hide
# Audit entries whose reason is the owner's own words: shown, with the words left out.
PERSONAL = {"reminders", "watches", "chat"}
PERSONAL_DECISIONS = {"reminder cancelled", "watch removed", "watch saved"}
SHORTEST = 4  # shorter values would hide ordinary words
TOKENS = (re.compile(r"\d{5,15}:[A-Za-z0-9_-]{30,60}"),  # a Telegram bot token
          re.compile(r"\b(?:sk|xai|AIza)[A-Za-z0-9_-]{16,}"),  # cloud model keys
          re.compile(re.escape(PREFIX) + r"[A-Za-z0-9_-]+"))


class Recent(logging.Handler):
    """The server's latest warnings and errors, in memory only."""

    def __init__(self) -> None:
        super().__init__(logging.WARNING)
        self.lines: collections.deque[dict[str, Any]] = collections.deque(maxlen=KEPT_LOG)

    def emit(self, record: logging.LogRecord) -> None:
        try:
            text = record.getMessage()
        except Exception:  # noqa: BLE001 - a bad log call must not break logging
            text = str(record.msg)
        if record.exc_info and record.exc_info[0] is not None:
            text += f" ({record.exc_info[0].__name__})"  # the type only: tracebacks hold values
        self.lines.append({"at": record.created, "level": record.levelname,
                           "where": record.name, "text": text[:500]})


RECENT = Recent()


def _secret_values(value: object, name: str = "") -> list[str]:
    if isinstance(value, dict):
        return [s for k, v in value.items() for s in _secret_values(v, str(k))]
    if isinstance(value, list):
        return [s for v in value for s in _secret_values(v, name)]
    if value is None or isinstance(value, bool):
        return []
    text = str(value)
    if any(part in name.lower() for part in SECRET_NAMES) and len(text) >= SHORTEST:
        return [text]
    return []


def scrub(data: object, secret: list[str]) -> object:
    """Every secret blanked, wherever it turns up: in a setting, a log line, or the audit."""
    text = json.dumps(data)
    for value in sorted(set(secret), key=len, reverse=True):
        text = text.replace(json.dumps(value)[1:-1], HIDDEN)
    for pattern in TOKENS:
        text = pattern.sub(HIDDEN, text)
    return json.loads(text)


def _hash(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


class Keys:
    """One key at a time. Only its hash is kept."""

    def __init__(self, settings: Settings, clock: Callable[[], float] = time.time) -> None:
        self._settings, self._clock = settings, clock

    def status(self) -> dict[str, Any]:
        c = self._settings.channel(CHANNEL)
        live = bool(c.get("hash")) and self._clock() < c.get("expires", 0)
        return {"on": live, "expires": c.get("expires") if live else None,
                "made": c.get("made") if live else None, "used": c.get("used") if live else None}

    def make(self) -> tuple[str, float]:
        key = PREFIX + secrets.token_urlsafe(32)
        now = self._clock()
        self._settings.update_channel(CHANNEL, {"hash": _hash(key), "made": now,
                                                "expires": now + LIFETIME, "used": None})
        return key, now + LIFETIME

    def remove(self) -> None:
        self._settings.update_channel(CHANNEL, {"hash": "", "expires": 0, "used": None})

    def check(self, header: str) -> bool:
        c = self._settings.channel(CHANNEL)
        key = header.removeprefix("Bearer ").strip()
        if (not c.get("hash") or self._clock() >= c.get("expires", 0)
                or not key.startswith(PREFIX)):
            return False
        if not hmac.compare_digest(_hash(key), c["hash"]):
            return False
        self._settings.update_channel(CHANNEL, {"used": self._clock()})
        return True


def _strings(value: object) -> list[str]:
    if isinstance(value, dict):
        return [s for v in value.values() for s in _strings(v)]
    if isinstance(value, list):
        return [s for v in value for s in _strings(v)]
    return [str(value)] if isinstance(value, str | int) and len(str(value)) >= SHORTEST else []


def secrets_of(settings: Settings) -> list[str]:
    """Every secret BRAM holds, so none can leak through the report."""
    found = [s for name in settings.channel_names() if name not in NOT_READ
             for s in _secret_values(settings.channel(name))]
    found += _strings(settings.factor() or {})
    record = settings.login_record()
    if record:
        try:
            parts = json.loads(record)
        except ValueError:
            parts = []
        found += [p for p in parts if isinstance(p, str) and len(p) >= 16]
    return found


def private_reason(trigger: str, decision: str) -> bool:
    return trigger in PERSONAL or decision in PERSONAL_DECISIONS
