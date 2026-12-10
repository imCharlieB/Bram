"""The owner's floor plan: a picture of the house, and a box on it for each room.

The picture is kept only on this server and is never shown to a model. Each box is the share
of the picture it covers, so it fits the picture at any size. Rooms are named as Home
Assistant names its areas, which is how a room lights up.
"""
from __future__ import annotations

import base64
import secrets
from typing import Any

from .settings import Settings

CHANNEL, PICTURE = "plan", "plan_picture"
MAX_BYTES = 4_000_000
MAX_ROOMS = 60
MAX_NAME = 60
SMALLEST = 0.01  # a box narrower or shorter than this share of the picture is a slip


class PlanError(ValueError):
    pass


def kind_of(raw: bytes) -> str:
    """What a picture is, judged by its first bytes; "" when it is not one."""
    for magic, kind in ((b"\xff\xd8\xff", "image/jpeg"), (b"\x89PNG\r\n\x1a\n", "image/png")):
        if raw.startswith(magic):
            return kind
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "image/webp"
    return ""


def boxes(rooms: object) -> dict[str, list[float]]:
    """Rooms as the page sends them, checked: a name, and a box inside the picture."""
    if not isinstance(rooms, dict) or len(rooms) > MAX_ROOMS:
        raise PlanError("Too many rooms")
    found: dict[str, list[float]] = {}
    for name, box in rooms.items():
        if not isinstance(name, str) or not name.strip() or len(name) > MAX_NAME:
            raise PlanError("A room needs a name")
        if (not isinstance(box, list) or len(box) != 4
                or not all(type(v) in (int, float) for v in box)):
            raise PlanError(f"The box for {name[:MAX_NAME]} is not a box")
        x, y, w, h = (float(v) for v in box)
        if not (0 <= x < 1 and 0 <= y < 1 and w >= SMALLEST and h >= SMALLEST
                and x + w <= 1.0001 and y + h <= 1.0001):
            raise PlanError(f"The box for {name[:MAX_NAME]} is outside the picture")
        found[name.strip()] = [round(x, 4), round(y, 4), round(w, 4), round(h, 4)]
    return found


class FloorPlan:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._cached: tuple[str, bytes, str] | None = None

    def view(self) -> dict[str, Any]:
        saved = self._settings.channel(CHANNEL)
        return {"picture": saved.get("picture", ""), "rooms": saved.get("rooms", {})}

    def picture(self) -> tuple[bytes, str]:
        """The picture and its kind, or nothing when there is none."""
        tag = self._settings.channel(CHANNEL).get("picture", "")
        if not tag:
            return b"", ""
        if self._cached is None or self._cached[0] != tag:
            data = self._settings.channel(PICTURE).get("data", "")
            raw = base64.b64decode(data) if data else b""
            self._cached = (tag, raw, kind_of(raw))
        return self._cached[1], self._cached[2]

    def set_picture(self, raw: bytes) -> dict[str, Any]:
        """A new picture. The boxes are kept, so a clearer picture of the same plan keeps
        its rooms; Remove clears both."""
        if len(raw) > MAX_BYTES:
            raise PlanError("That picture is too big. Use one under 4 MB")
        if not kind_of(raw):
            raise PlanError("That is not a picture BRAM can use. Use a JPEG, PNG, or WebP")
        self._settings.update_channel(PICTURE, {"data": base64.b64encode(raw).decode()})
        self._settings.update_channel(CHANNEL, {"picture": secrets.token_hex(8)})
        return self.view()

    def set_rooms(self, rooms: object) -> dict[str, Any]:
        if not self._settings.channel(CHANNEL).get("picture"):
            raise PlanError("Add a picture of the house first")
        self._settings.update_channel(CHANNEL, {"rooms": boxes(rooms)})
        return self.view()

    def remove(self) -> None:
        self._settings.update_channel(CHANNEL, {"picture": "", "rooms": {}})
        self._settings.update_channel(PICTURE, {"data": ""})
        self._cached = None
