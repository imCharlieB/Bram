"""What happens within a few minutes, while everyone is away or at night, told as one story.

A door unlocked at night, then motion in the hall, then a person at the front door: one
message on the phone that grows as each comes, in place of three. It is a guess that they
belong together (B3), and it is said so. Only messages that already go out at once join, and
joining never holds one back: each piece is sent the moment it comes, as now. Safety alerts
are never here (C1, C3).
"""
from __future__ import annotations

import datetime
from collections.abc import Callable
from dataclasses import dataclass, field

from homeassistant.util import dt as dt_util

WINDOW = 300  # seconds from the last piece: within this, the next one joins
MOST = 8  # pieces in one story; the newest are kept
TITLE = "BRAM: possible incident"


@dataclass
class Joined:
    tag: str  # the phone's notification: each piece replaces the one before
    title: str | None = None  # None: the first piece, sent as it is
    text: str = ""
    finding: str | None = None


@dataclass
class _Story:
    mark: str
    last: float
    pieces: list[tuple[float, str]] = field(default_factory=list)


def _clock(at: float) -> str:
    local = dt_util.as_local(datetime.datetime.fromtimestamp(at, datetime.UTC))
    return f"{local.hour % 12 or 12}:{local.minute:02d} {'AM' if local.hour < 12 else 'PM'}"


class Incidents:
    def __init__(self, note: Callable[..., None] = lambda *a: None) -> None:
        self._note = note
        self._story: _Story | None = None

    def join(self, text: str, now: float) -> Joined:
        """One more message that goes out at once. The first of a story is sent as it is; each
        after it, within five minutes of the last, is the whole story so far."""
        story = self._story
        if story is None or now - story.last > WINDOW:
            if story is not None and len(story.pieces) > 1:
                self._note(f"incident:{story.mark}", "closed", "Over", "incident", "low")
            self._story = _Story(f"{int(now)}", now, [(now, text)])
            return Joined(f"bram_story_{self._story.mark}")
        story.pieces = [*story.pieces, (now, text)][-MOST:]
        story.last = now
        lines = "\n".join(f"{_clock(at)}: {said}" for at, said in story.pieces)
        body = f"These came within minutes of each other, so they may be one thing:\n{lines}"
        finding = f"incident:{story.mark}"
        self._note(finding, "open", body, "incident", "medium")
        return Joined(f"bram_story_{story.mark}", TITLE, body, finding)

    def sent(self, joined: Joined) -> None:
        if joined.finding is not None:
            self._note(joined.finding, "sent", f"Phone: {joined.text}", "incident", "low")
