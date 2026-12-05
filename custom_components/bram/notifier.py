"""The only code that calls a Home Assistant service, and only to notify chosen phones.

It takes no input from the server or a model.
"""
from __future__ import annotations

from urllib.parse import quote, urlsplit

from homeassistant.components import persistent_notification
from homeassistant.core import HomeAssistant

PREFIX = "mobile_app_"
PAGE = "bram_page"  # BRAM's page, from the address the owner entered at setup


def set_page(hass: HomeAssistant, host: str, port: int) -> None:
    hass.data[PAGE] = f"https://{host}:{port}/"


def set_address(hass: HomeAssistant, url: object) -> bool:
    """The address the owner opens BRAM's page at, from BRAM's page. https and a host only."""
    if not isinstance(url, str) or len(url) > 200:
        return False
    parts = urlsplit(url)
    if (parts.scheme != "https" or not parts.hostname or parts.username or parts.password
            or parts.path not in ("", "/") or parts.query or parts.fragment):
        return False
    hass.data[PAGE] = f"https://{parts.netloc}/"
    return True


def link(hass: HomeAssistant, finding: str | None) -> str | None:
    """Where a tap goes: that finding on BRAM's page, or Findings."""
    page = hass.data.get(PAGE)
    if page is None:
        return None
    return page + ("#finding=" + quote(finding, safe="") if finding else "#findings")


def phones(hass: HomeAssistant) -> list[str]:
    return sorted(s for s in hass.services.async_services_for_domain("notify")
                  if s.startswith(PREFIX))


async def owners(hass: HomeAssistant) -> dict[str, tuple[str, bool]]:
    """Each phone's person, and whether that person is a Home Assistant admin, through the
    phone's own tracker. Phones with no person are left out."""
    from homeassistant.helpers import device_registry as dr
    from homeassistant.helpers import entity_registry as er
    from homeassistant.util import slugify

    devices, entities = dr.async_get(hass), er.async_get(hass)
    trackers: dict[str, str] = {}  # device_tracker entity: phone
    for entry in hass.config_entries.async_entries("mobile_app"):
        name = entry.data.get("device_name")
        if not isinstance(name, str):
            continue
        phone = PREFIX + slugify(name)
        for device in dr.async_entries_for_config_entry(devices, entry.entry_id):
            for entity in er.async_entries_for_device(entities, device.id):
                if entity.domain == "device_tracker":
                    trackers[entity.entity_id] = phone
    found: dict[str, tuple[str, bool]] = {}
    for person in hass.states.async_all("person"):
        user_id = person.attributes.get("user_id")
        user = await hass.auth.async_get_user(user_id) if isinstance(user_id, str) else None
        name = str(person.attributes.get("friendly_name") or person.entity_id)
        for tracker in person.attributes.get("device_trackers") or []:
            if tracker in trackers:
                found[trackers[tracker]] = (name, bool(user and user.is_admin))
    return found


async def for_admins(hass: HomeAssistant, targets: list[str]) -> list[str]:
    """Of the chosen phones, those of Home Assistant admins: problems with Home Assistant, the
    security check, printers, and suggestions are theirs to act on. If no chosen phone is known
    to be an admin's, all of them, as before."""
    known = await owners(hass)
    kept = [t for t in targets if known.get(t, ("", False))[1]]
    return kept or targets


async def notify(hass: HomeAssistant, targets: list[str], title: str, text: str, tag: str, *,
                 safety: bool, actions: list[dict[str, str]], finding: str | None = None,
                 url: str | None = None, image: str | None = None,
                 admins: bool = False) -> bool:
    """Send to every chosen phone. True if at least one accepted it. A url that starts with /
    opens that page of the Home Assistant app; an image that starts with / is a picture from
    Home Assistant itself, such as the Frigate integration's. With admins, only the phones of
    Home Assistant admins, if any are known."""
    if admins and not safety:
        targets = await for_admins(hass, targets)
    # Delivered at once: an Android phone holds normal-priority pushes while it is idle, and
    # a camera message hours late is no use. This changes when it arrives, not how loud it is.
    data: dict = {"tag": tag, "actions": actions, "ttl": 0, "priority": "high"}
    if image is not None and image.startswith("/api/"):
        data["image"] = image
    if (url := url or link(hass, finding)) is not None:
        data |= {"url": url, "clickAction": url}  # iPhone, Android
    if safety:
        data |= {"ttl": 0, "priority": "high", "channel": "BRAM safety", "importance": "max",
                 "push": {"interruption-level": "critical",
                          "sound": {"name": "default", "critical": 1, "volume": 1.0}}}
        # Also shown inside Home Assistant, in case no phone can be reached.
        persistent_notification.async_create(hass, text, title, tag)
    sent = False
    for target in targets:
        if not target.startswith(PREFIX):
            continue
        try:
            await hass.services.async_call("notify", target, {
                "title": title, "message": text, "data": data}, blocking=True)
            sent = True
        except Exception:  # noqa: BLE001, S112 - one phone must not stop the others
            continue
    return sent


def dismiss(hass: HomeAssistant, tag: str) -> None:
    persistent_notification.async_dismiss(hass, tag)
