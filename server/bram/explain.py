"""Why a finding happened and what to do, in fixed words. No model: the cause is the usual one
for its kind, and the rest comes from BRAM's own record of what happened."""
from __future__ import annotations

from typing import Any

# (source, kind): the usual cause, and what to do, in order.
WHY: dict[tuple[str, str], tuple[str, list[str]]] = {
    ("problems", "integration"): (
        "The integration could not start. Usually a device or service it talks to is off or "
        "unreachable, or its sign-in expired.",
        ["Open Settings > Devices & services in Home Assistant and read the integration's "
         "message.", "Check the device or service is on and reachable.",
         "Choose Reload on the integration. If it asks you to sign in again, do so."]),
    ("problems", "error"): (
        "The same part keeps failing, most often because something it talks to is off or "
        "unreachable.",
        ["Read the error under Settings > System > Logs in Home Assistant.",
         "Check the device or address it names is on.",
         "If you turned that device off on purpose, such as a printer, this is expected."]),
    ("problems", "repair"): (
        "Home Assistant raised a repair for something it needs you to do.",
        ["Open Settings > System > Repairs in Home Assistant and follow its steps."]),
    ("problems", "battery"): (
        "A battery is low. When it runs out, the device goes silent.",
        ["Replace or charge it soon."]),
    ("problems", "gone"): (
        "Every device of one integration stopped at once. Usually its hub, bridge, or network "
        "is down.",
        ["Check the hub or bridge has power and network.",
         "Restart it, then reload its integration."]),
    ("problems", "device"): (
        "The device stopped answering: power, battery, out of range, or its network.",
        ["Check it has power or battery.",
         "Move it closer to its hub or router, or restart it."]),
    ("problems", "stuck"): (
        "A sensor has not changed in a long time, so it may be frozen.",
        ["Check it still reacts, such as by opening the door it watches.",
         "Replace its battery, or pair it again."]),
    ("problems", "drops"): (
        "The device keeps going offline and coming back. Usually a weak signal, a low "
        "battery, or a power supply that cuts out.",
        ["Move it closer to its hub or router, or add a repeater between them.",
         "Replace its battery, or try another power supply."]),
    ("problems", "chatter"): (
        "A door or window sensor keeps flipping between open and closed, much faster than "
        "anyone opens it.",
        ["Check its magnet sits close and lined up with the sensor.",
         "Replace its battery, or the sensor."]),
    ("problems", "automation"): (
        "An automation is off or failed when it last ran.",
        ["Open it under Settings > Automations in Home Assistant and look at its traces."]),
    ("problems", "missing"): (
        "Something still uses a device or entity that no longer exists.",
        ["Fix or remove it in the automation or script it names."]),
    ("problems", "trouble"): (
        "The device reports a problem itself.",
        ["Check the device's own app or display."]),
    ("problems", "backup"): (
        "There is no recent backup of Home Assistant.",
        ["Make one under Settings > System > Backups, and turn on automatic backups."]),
    ("problems", "update"): (
        "An update is waiting.",
        ["Read its release notes, then update under Settings > Updates."]),
    ("problems", "disk"): (
        "Home Assistant's disk is almost full. A full disk stops history and can stop "
        "Home Assistant.",
        ["Delete old backups.", "Keep less history in the recorder, or give it more space."]),
    ("problems", "database"): (
        "Home Assistant's history database is large.",
        ["Keep fewer days of history in the recorder."]),
    ("security", "new"): (
        "Something new appeared that BRAM had not seen before.",
        ["If you just added it, there is nothing to do.",
         "If you do not know it, look it up by name in your router or Home Assistant, and "
         "remove or block it."]),
    ("security", "many_admins"): (
        "Several people can change everything in Home Assistant.",
        ["Make people who do not need it regular users, under Settings > People."]),
    ("security", "old_tokens"): (
        "Old access tokens still work.",
        ["Delete the ones you no longer use, on your Home Assistant profile page."]),
    ("security", "failed_login"): (
        "Someone typed a wrong password, or a device is still using old sign-in details.",
        ["Check the address in Home Assistant's notification. If it was not you, change your "
         "password and turn on two-factor sign-in."]),
    ("security", "bypass"): (
        "Some networks can sign in without a password.",
        ["Remove trusted networks unless you need them."]),
    ("security", "exposed"): (
        "A voice assistant can use a lock or alarm.",
        ["Under Settings > Voice assistants > Expose, turn it off, or require a PIN."]),
    ("security", "webhooks"): (
        "Automations can be started from the internet by anyone who knows their address.",
        ["Make those webhooks local only, or remove them."]),
    ("security", "offline"): (
        "These devices have been unavailable for a while. A car is often just asleep.",
        ["Check the ones that should be on: power, battery, and network."]),
    ("security", "joining"): (
        "Zigbee is open for new devices to join.",
        ["Close joining when you are done pairing."]),
    ("security", "plain_http"): (
        "Home Assistant's outside address is not encrypted.",
        ["Use Home Assistant Cloud, or set up HTTPS, before using it outside your home."]),
    ("security", "upnp"): (
        "UPnP can open ports on your router by itself.",
        ["Turn UPnP off on the router unless something needs it."]),
    ("security", "updates"): (
        "Updates are waiting, some may fix security problems.",
        ["Update under Settings > Updates."]),
    ("security", "zwave_weak"): (
        "A Z-Wave lock joined without S2 security, so its signal is easier to copy.",
        ["Remove the lock and add it again with S2."]),
    ("security", "router_update"): (
        "Your router has an update waiting.",
        ["Install it from the router's own page."]),
    ("security", "guest_wifi"): (
        "Your guest network may reach your home devices.",
        ["Keep guests on their own network, apart from your devices."]),
    ("security", "apps_unprotected"): (
        "Some apps run with protection mode off and can control the whole machine.",
        ["Turn protection mode back on for apps that do not need it."]),
    ("security", "apps_ports"): (
        "Some apps listen on the host's network.",
        ["Close ports you do not use in each app's settings."]),
    ("rules", "night"): ("A lock is unlocked during your night hours.",
                         ["Lock it, or check who is up."]),
    ("rules", "away"): ("Something is open or unlocked while everyone BRAM tracks is away.",
                        ["Check it from a camera, or ask someone nearby."]),
    ("rules", "left_open"): ("A door or window has stayed open longer than you set.",
                             ["Close it, or turn up Left open under What BRAM watches."]),
    ("rules", "offline"): ("A lock or door sensor stopped reporting: battery, range, or its hub.",
                           ["Check its battery and its hub."]),
    ("rules", "open_night"): ("A door or window is open during your night hours.",
                              ["Close it if it should not be."]),
    ("rules", "open_climate"): ("Heating or cooling is running with a door or window open.",
                                ["Close it, or pause the heating or cooling."]),
    ("rules", "motion_away"): (
        "Motion while nobody BRAM tracks is home: a pet, a visitor, someone's phone not "
        "reporting home, or someone who should not be there.",
        ["Check a camera, or ask someone nearby.",
         "If it is a pet, leave that sensor out of Motion while away."]),
    ("rules", "too_hot"): ("A room is hotter than your limit.",
                           ["Check the heating, cooling, and windows there."]),
    ("rules", "too_cold"): ("A room is colder than your limit.",
                            ["Check the heating, and any open windows there."]),
    ("rules", "freezing"): ("A room is near freezing, so pipes there could freeze.",
                            ["Turn the heat up there now."]),
    ("rules", "humid"): ("A room is more humid than your limit, which can grow mold.",
                         ["Run a fan or dehumidifier, or open a window."]),
    ("rules", "check"): ("Your nightly check found it still open or unlocked.",
                         ["Close or lock it."]),
    ("rules", "left_on"): ("It is on while everyone BRAM tracks is away.",
                           ["Turn it off from the Home Assistant app if it should be off."]),
    ("silent", ""): (
        "A safety sensor stopped reporting, so BRAM cannot tell whether it would go off.",
        ["Check its battery and its hub.", "Press its test button once it reports again."]),
    ("printers", ""): ("The printer reported this itself.",
                       ["Check the printer's screen or app."]),
    ("monitors", ""): ("It stopped answering on your network.",
                       ["Check it has power and network.", "Restart it, or its container."]),
    ("connection", ""): (
        "Home Assistant and the BRAM Server cannot reach each other.",
        ["Check both are running and on the same version.",
         "Check the server's address and port in the integration."]),
}

JUST_BEFORE = 15 * 60
PAST = 14 * 86400


def _kind(finding: dict[str, Any]) -> str:
    parts = str(finding.get("key", "")).split(":")
    return parts[1] if len(parts) > 1 else ""


def _minutes(seconds: float) -> str:
    minutes = max(1, round(seconds / 60))
    if minutes < 90:
        return f"{minutes} minute{'s' * (minutes != 1)}"
    hours = round(minutes / 60)
    return f"{hours} hours" if hours < 48 else f"{round(hours / 24)} days"


def cause_of(finding: dict[str, Any]) -> str:
    source = str(finding.get("source", ""))
    return (WHY.get((source, _kind(finding))) or WHY.get((source, "")) or ("", []))[0]


def explain(finding: dict[str, Any], story: list[dict[str, Any]],
            nearby: list[dict[str, Any]], now: float) -> dict[str, Any]:
    """The usual cause and what to do; how often it happened and how it ended; and what else
    started just before it. story: its own record, newest first. nearby: other findings."""
    source = str(finding.get("source", ""))
    cause, steps = WHY.get((source, _kind(finding))) or WHY.get((source, "")) or ("", [])
    steps = list(steps)
    opened = sorted(s["at"] for s in story if s["what"] == "open" and now - s["at"] < PAST)
    spans, start = [], None
    for part in sorted(story, key=lambda s: s["at"]):
        if part["what"] == "open":
            start = part["at"]
        elif part["what"] == "closed" and start is not None:
            spans.append(part["at"] - start)
            start = None
    pattern = ""
    if len(opened) > 1:
        pattern = f"It happened {len(opened)} times in two weeks."
    if spans:
        usual = sorted(spans)[len(spans) // 2]
        pattern += (f" It ended after about {_minutes(usual)}" +
                    (" each time." if len(spans) > 1 else ".") if pattern else
                    f"Last time it ended after about {_minutes(usual)}.")
    began = opened[-1] if opened else finding.get("first", now)
    before = [n["text"] for n in nearby
              if n["id"] != finding.get("id") and n.get("house_id") == finding.get("house_id")
              and 0 <= began - n["first"] <= JUST_BEFORE][:3]
    return {"cause": cause, "steps": steps, "pattern": pattern.strip(), "before": before}
