"""Tells about new security findings. Fixed text, no model, no server. Off by default."""
from __future__ import annotations

import datetime
from collections.abc import Callable
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import CONF_PHONES, CONF_SECURITY_WATCH, DOMAIN
from .home_alerts import Quiet, waits
from .notifier import notify
from .security import check

EVERY = datetime.timedelta(minutes=10)  # a new device while everyone is away is not an hour old
DAY = 86400
OFFLINE = "offline:"


class SecurityWatch:
    """Checks every 10 minutes and tells once about anything new. Off by default."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry,
                 note: Callable[..., None] = lambda *a: None,
                 away: Callable[[], bool] = lambda: False,
                 router: Callable[[], tuple] = lambda: (None, {}),
                 teller: Any = None) -> None:
        self._away, self._router, self._teller = away, router, teller
        self._current: set[str] = set()
        self._note = note
        self._hass = hass
        self._on: bool = entry.options.get(CONF_SECURITY_WATCH, False)
        self._phones: list[str] = entry.options.get(CONF_PHONES, [])
        self._quiet = Quiet(hass, entry.options)
        self._important = entry.options.get("quiet_important", False)
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}.security")
        self._known: dict[str, list[str]] | None = None
        self._told: set[str] = set()
        # When each device was last told as offline. One that sleeps and wakes, such as a car,
        # is told once a day at most.
        self._offline_at: dict[str, float] = {}

    async def start(self) -> Callable[[], None]:
        saved = await self._store.async_load() or {}
        self._known, self._told = saved.get("known"), set(saved.get("told", []))
        self._offline_at = saved.get("offline_at", {})
        if not self._on:
            return lambda: None
        return async_track_time_interval(self._hass, self._tick, EVERY)

    async def _tick(self, now: datetime.datetime) -> None:
        await self.run()

    async def run(self) -> None:
        result = await check(self._hass, self._known, self._away(), self._router())
        first = self._known is None
        new = [f for f in result["findings"] if f["key"] not in self._told]
        current = {f["key"] for f in result["findings"]}
        for item in result["findings"]:
            self._note(f"security:{item['key']}", "open", item["text"], "security", item["level"])
        for key in self._told - current:
            self._note(f"security:{key}", "closed", "Over", "security", "low")
        if self._teller is not None:
            for key in self._current - current:
                self._teller.ended(f"security:{key}")
        self._current = current
        # What BRAM learned by itself may hold a routine one back for now (F4); never high.
        held = set() if first or self._teller is None else {
            f["key"] for f in new if f["level"] != "high" and not self._teller.allow(
                f"security:{f['key']}", f["text"], finding=f"security:{f['key']}",
                source="security", asks_again=True)}
        # Quiet hours hold what is not urgent, or not important if the owner chose that.
        if not first:
            held |= {f["key"] for f in new if waits(self._quiet, f["level"], self._important)}
        new = [f for f in new if f["key"] not in held]
        now = dt_util.utcnow().timestamp()
        self._offline_at = {n: at for n, at in self._offline_at.items() if now - at < DAY}
        # Offline again, but each was told within a day: back and gone again is not news.
        new = [f for f in new if not f["key"].startswith(OFFLINE)
               or not set(f["key"][len(OFFLINE):].split(",")) <= self._offline_at.keys()]
        # What was there at the start is listed when asked, not announced.
        if new and not first:
            if not self._phones:
                return
            text = "\n".join(f["text"] for f in new[:6])
            if not await notify(self._hass, self._phones, "BRAM security check", text,
                                "bram_security", safety=False, admins=True, actions=[]):
                return  # tried again next hour, with nothing forgotten
            for item in new:
                self._note(f"security:{item['key']}", "sent", f"Phone: {item['text']}",
                           "security", item["level"])
                if item["key"].startswith(OFFLINE):
                    self._offline_at.update(
                        dict.fromkeys(item["key"][len(OFFLINE):].split(","), now))
        if "Accounts and tokens" in result["not_checked"] and first:
            return  # learning from an empty list would call every account new
        self._told = current - held
        # A kind that could not be looked at this time is not learned from an empty list.
        self._known = {kind: sorted(set(ids) | set((self._known or {}).get(kind, [])))
                       for kind, ids in result["ids"].items()
                       if ids or kind in (self._known or {})}
        await self._store.async_save({"known": self._known, "told": sorted(self._told),
                                      "offline_at": self._offline_at})
