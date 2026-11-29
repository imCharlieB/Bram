"""What BRAM thought worth telling, sent as an ordinary message.

The words come from the owner's model, through the server: they are only ever a message. Quiet
hours hold them, at most a few a day go out, and what keeps coming to nothing is told less by
itself (F4). Never a safety alert, and nothing is done because of one (A1, C1).
"""
from __future__ import annotations

import hashlib
from collections.abc import Callable
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .const import CONF_PHONES, CONF_QUIET_FROM, CONF_QUIET_TO
from .home_alerts import within
from .notifier import notify

DAILY = 6
DAY = 86400


def _mark(about: str) -> str:
    return hashlib.sha256(about.encode()).hexdigest()[:12]


class Thoughts:
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry,
                 note: Callable[..., None], teller: Any) -> None:
        self._hass, self._note, self._teller = hass, note, teller
        self._phones: list[str] = entry.options.get(CONF_PHONES, [])
        self._quiet = (entry.options.get(CONF_QUIET_FROM), entry.options.get(CONF_QUIET_TO))
        self._sent: list[float] = []

    async def tell(self, text: str, about: str) -> bool:
        """Send it now, or not at all: a thought that waits is stale. It stays on BRAM's page."""
        now = dt_util.utcnow().timestamp()
        self._sent = [t for t in self._sent if now - t < DAY]
        key, finding = f"thought:{about}", f"thinking:{_mark(about)}"
        if (not self._phones or len(self._sent) >= DAILY
                or within(self._quiet, dt_util.now().time())):
            return False
        if self._teller is not None and not self._teller.allow(
                key, text, finding=finding, source="thinking"):
            return False
        actions = self._teller.actions(key) if self._teller is not None else []
        if not await notify(self._hass, self._phones, "BRAM thinks", text,
                            f"bram_thought_{_mark(about)}", safety=False, actions=actions,
                            finding=finding):
            return False
        self._sent.append(now)
        if self._teller is not None:
            self._teller.told(key, text)
            self._teller.offer(finding, actions, "thinking")
        self._note(finding, "sent", f"Phone: {text}", "thinking", "low")
        return True
