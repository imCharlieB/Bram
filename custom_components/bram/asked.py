"""What the owner asked to be told: a reminder they set, or a watch they made, both in chat.

The server says when; Home Assistant sends it to the phones as an ordinary message. The owner
asked for it, so quiet hours do not hold it. Never a safety alert, and nothing is done because
of one (A1, C1). Fixed titles; the words were written by code on the server.
"""
from __future__ import annotations

from collections.abc import Callable

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .const import CONF_PHONES
from .notifier import notify

DAILY = 40  # all reminders and watches together, a day at most
DAY = 86400
TITLES = {"reminder": "BRAM reminder", "watch": "BRAM watch"}
SOURCES = {"reminder": "reminders", "watch": "watches"}  # as BRAM's Findings know them


class Asked:
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry,
                 note: Callable[..., None]) -> None:
        self._hass, self._note = hass, note
        self._phones: list[str] = entry.options.get(CONF_PHONES, [])
        self._sent: list[float] = []

    async def tell(self, kind: str, key: str, text: str) -> bool:
        now = dt_util.utcnow().timestamp()
        self._sent = [t for t in self._sent if now - t < DAY]
        if kind not in TITLES or not self._phones or len(self._sent) >= DAILY:
            return False
        source = SOURCES[kind]
        finding = f"{source}:{key}"
        if not await notify(self._hass, self._phones, TITLES[kind], text, f"bram_{kind}_{key}",
                            safety=False, actions=[], finding=finding):
            return False
        self._sent.append(now)
        self._note(finding, "open", text, source, "low")
        self._note(finding, "sent", f"Phone: {text}", source, "low")
        if kind == "reminder":
            self._note(finding, "closed", "Reminded", source, "low")
        return True
