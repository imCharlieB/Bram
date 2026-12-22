"""BRAM Server. Watches and sends messages. Controls nothing."""
from __future__ import annotations

import argparse
import asyncio
import base64
import json
import logging
import os
import secrets
import signal
import sys
import time
from collections.abc import Callable
from importlib.metadata import version
from pathlib import Path
from zoneinfo import ZoneInfo

from aiohttp import WSCloseCode, WSMsgType, web

from .alerts import Alerts
from .audit import Audit
from .cameras import FrigateError
from .chat import MAX_TEXT, Busy, Chat
from .diagnostics import RECENT
from .findings import Findings
from .history import History, number
from .memory import Memory
from .models.base import ModelError
from .monitors import Monitors
from .pairing import CODE_LIFETIME, Pairing, ensure_certificate
from .patterns import unusual_text
from .personality import MODES
from .settings import Settings
from .thinking import Thinker
from .trends import harder_text
from .watch import NOTABLE, Watcher, named
from .web import ConfigPage, _older
from .world import Event, World

_LOGGER = logging.getLogger("bram")

PAIRING = web.AppKey("pairing", Pairing)
AUDIT = web.AppKey("audit", Audit)
HOUSES = web.AppKey("houses", dict)
SOCKETS = web.AppKey("sockets", dict)
ALERTS = web.AppKey("alerts", Alerts)
MONITORS = web.AppKey("monitors", Monitors)
TASKS = web.AppKey("tasks", list)
CHAT = web.AppKey("chat", Chat)
CONFIG = web.AppKey("config", ConfigPage)
ASKED = web.AppKey("asked", dict)
SETTINGS = web.AppKey("settings", Settings)
ASK_TIMEOUT = 12
HISTORY = web.AppKey("history", History)
FINDINGS = web.AppKey("findings", Findings)
NUMBERS = ("now", "humidity", "target", "low", "high")
WORDS = ("unit", "action", "mode", "preset", "fan")
MAX_PAGES = 60
PRINTERS = web.AppKey("printers", dict)
WATCHING = web.AppKey("watching", dict)
ASKED_FROM = (0, 101)  # Home Assistant sends reminders and watches from this version
THINKER = web.AppKey("thinker", Thinker)
# Changes worth a thought soon. Not motion or readings, which change all the time.
THINK_ABOUT = ("person", "opening", "lock", "valve", "asleep", "leak", "smoke", "co", "gas",
               "heat", "hazard")
CONTROLS = web.AppKey("controls", dict)  # house: the lights it says may be asked about
ACT_TIMEOUT = 15
WATCH_KINDS = ("rule", "printer", "night", "problem")
PRINTER_STATES = ("printing", "paused", "finished", "failed", "stopped", "idle", "off",
                  "unknown", "failing")
PRINTER_NUMBERS = ("progress", "left", "nozzle", "nozzle2", "nozzle_target", "nozzle2_target",
                   "bed", "bed_target", "chamber", "weight")


def _detail(raw: object) -> dict:
    """Only what is expected, and short."""
    if not isinstance(raw, dict):
        return {}
    found: dict = {}
    for key, limit in (("area", 40), ("floor", 40), ("text", 160), ("picture", 16)):
        if isinstance(raw.get(key), str):
            found[key] = raw[key][:limit]
    values = raw.get("values")
    if isinstance(values, dict):
        found["values"] = {}
        for key in NUMBERS:
            if (value := number(values.get(key))) is not None:
                found["values"][key] = value
        for key in WORDS:
            if isinstance(values.get(key), str):
                found["values"][key] = values[key][:40]
    lines = raw.get("parts")
    if isinstance(lines, list):
        found["parts"] = [[str(a)[:40], str(b)[:30]] for a, b in
                          (p for p in lines[:12] if isinstance(p, list) and len(p) == 2)]
    since = raw.get("since")
    if isinstance(since, (int, float)) and not isinstance(since, bool) and 0 < since < 1e11:
        found["since"] = float(since)
    return found


def _printer(raw: object) -> dict:
    """Only what is expected, and short."""
    if not isinstance(raw, dict) or raw.get("state") not in PRINTER_STATES:
        raise ValueError("bad printer")
    found: dict = {"state": raw["state"], "problem": raw.get("problem") is True}
    for key, limit in (("id", 64), ("name", 40), ("area", 40), ("file", 80), ("unit", 5),
                       ("problem_text", 160)):
        if isinstance(raw.get(key), str):
            found[key] = raw[key][:limit]
    for key in PRINTER_NUMBERS:
        if (value := number(raw.get(key))) is not None:
            found[key] = value
    return found


def _watching(raw: object) -> dict:
    if not isinstance(raw, dict) or raw.get("kind") not in WATCH_KINDS:
        raise ValueError("bad watching")
    text = raw.get("text")
    if not isinstance(text, str):
        raise ValueError("bad watching")
    found: dict = {"kind": raw["kind"], "text": " ".join(text.split())[:120],
                   "told": raw.get("told") is True}
    for key in ("since", "due"):
        if (value := number(raw.get(key))) is not None and 0 < value < 1e11:
            found[key] = value
    return found


def _event(house_id: str, raw: object) -> Event:
    if not isinstance(raw, dict):
        raise ValueError("state must be an object")
    values = [raw.get(k) for k in ("entity_id", "kind", "state")]
    if not all(isinstance(v, str) and len(v) <= 255 for v in values):
        raise ValueError("bad state")
    # The house comes from the token, never from the message (E4).
    name = raw.get("name")
    return Event(house_id, *values, name[:100] if isinstance(name, str) else "",
                 _detail(raw.get("detail")))


async def _pair(request: web.Request) -> web.Response:
    try:
        secret = (await request.json())["secret"]
    except (ValueError, KeyError, TypeError):
        raise web.HTTPBadRequest from None
    result = request.app[PAIRING].redeem(secret) if isinstance(secret, str) else None
    if result is None:
        raise web.HTTPForbidden
    house_id, token = result
    request.app[AUDIT].record(house_id, "pairing", "paired", "valid one-time code", "ok")
    return web.json_response({"house_id": house_id, "token": token})


async def _feed(request: web.Request) -> web.WebSocketResponse:
    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    house_id = request.app[PAIRING].house_for(token) if scheme == "Bearer" and token else None
    if house_id is None:
        raise web.HTTPUnauthorized
    audit, sockets = request.app[AUDIT], request.app[SOCKETS]
    ws = web.WebSocketResponse(max_msg_size=1_000_000, heartbeat=30)
    await ws.prepare(request)
    # Only the newest connection counts for a house.
    old = sockets.get(house_id)
    sockets[house_id] = ws
    if old is not None:
        await old.close(code=WSCloseCode.POLICY_VIOLATION, message=b"replaced")
    world, watcher = request.app[HOUSES].setdefault(house_id, _new_house(house_id, audit))
    world.disconnected()
    audit.record(house_id, "feed", "connected", "valid token", "ok")
    await ws.send_json({"type": "hello", "version": version("bram-core")})
    if request.app.get(SETTINGS) is not None:
        mode = request.app[SETTINGS].all()["personality"]
        await ws.send_json({"type": "mood", "mode": mode})
    ready, questions = False, set()
    try:
        async for message in ws:
            # Replaced, or unpaired by the owner.
            if sockets.get(house_id) is not ws or request.app[PAIRING].house_for(token) is None:
                break
            if message.type is not WSMsgType.TEXT:
                break
            try:
                data = json.loads(message.data)
                kind = data.get("type") if isinstance(data, dict) else None
                if kind == "snapshot":
                    world.disconnected()
                    world.heartbeat()
                    theirs = data.get("version")
                    world.version = theirs[:20] if isinstance(theirs, str) else ""
                    events = [_event(house_id, s) for s in data["states"]]
                    for event in events:
                        watcher.handle(event)
                        _remember(request.app, event, world)
                        await _belief(ws, world, event)
                    ready = True
                    if request.app.get(CONFIG) is not None:
                        await request.app[CONFIG].tell_cameras(house_id)
                        await request.app[CONFIG].tell_router(house_id)
                        await request.app[CONFIG].tell_page(house_id)
                    if request.app.get(ALERTS) is not None:
                        request.app[ALERTS].house_up(house_id, _name(request.app, house_id))
                elif kind == "state" and ready:
                    event = _event(house_id, data.get("state"))
                    watcher.handle(event)
                    _remember(request.app, event, world)
                    if event.kind in THINK_ABOUT and request.app.get(THINKER) is not None:
                        request.app[THINKER].changed(house_id)  # think about it soon
                    await _belief(ws, world, event)
                elif kind in ("escalate", "deescalate") and ready:
                    _escalate(request.app, world.event(data.get("entity_id")), kind)
                elif kind == "result" and ready:
                    waiting = request.app[ASKED].get((house_id, data.get("id")))
                    if waiting is not None and not waiting.done():
                        waiting.set_result(data.get("result"))
                elif kind == "mood" and ready:
                    # Wording only, so the house may choose it.
                    if data.get("mode") in tuple(MODES) and request.app.get(SETTINGS) is not None:
                        request.app[SETTINGS].update({"personality": data["mode"]})
                        audit.record(house_id, "mood", "mood changed", data["mode"], "ok")
                        await _tell_mood(request.app)
                elif kind == "ask" and ready:
                    # Answered on the side, so a slow model never holds up the feed.
                    task = asyncio.create_task(_answer(request.app, ws, house_id, data))
                    questions.add(task)
                    task.add_done_callback(questions.discard)
                elif kind == "printers" and ready:
                    items = data["items"]
                    if not isinstance(items, list) or len(items) > 20:
                        raise ValueError("bad printers")
                    request.app[PRINTERS][house_id] = [_printer(i) for i in items]
                elif kind == "watching" and ready:
                    items = data["items"]
                    if not isinstance(items, list) or len(items) > 30:
                        raise ValueError("bad watching")
                    request.app[WATCHING][house_id] = [_watching(i) for i in items]
                elif kind == "note" and ready:
                    uid = data.get("id")
                    if request.app.get(FINDINGS) is not None:
                        try:
                            request.app[FINDINGS].from_home(house_id, data)
                        except ValueError:
                            pass  # confirmed below, or it would come back forever
                    # A camera message told or held: Home on BRAM's page shows that event.
                    key = data.get("key")
                    if (data.get("source") == "cameras" and data.get("what") in ("sent", "held")
                            and isinstance(key, str) and request.app.get(CONFIG) is not None
                            and request.app[CONFIG].cameras.house() == house_id):
                        request.app[CONFIG].cameras.mark_told(key.split(":")[1:2][0]
                                                              if ":" in key else "")
                    if isinstance(uid, str):
                        await ws.send_json({"type": "noted", "id": uid[:32]})
                elif kind == "camera_learn" and ready:
                    # Does it matter, answered on a phone. Only for this home's own cameras.
                    config = request.app.get(CONFIG)
                    if config is not None and config.cameras.house() == house_id:
                        try:
                            config.cameras.learn(data.get("camera"), data.get("id"),
                                                 data.get("matters"))
                        except FrigateError:
                            pass  # the event is gone
                elif kind == "printer_look" and ready:
                    # A print's picture, from Home Assistant: the owner's model looks (E2: the
                    # owner turned it on there). The picture is not kept.
                    config = request.app.get(CONFIG)
                    if config is not None and len(request.app[ASKED]) < 50:
                        task = asyncio.create_task(_look_at_print(request.app, ws, data))
                        request.app[TASKS].append(task)
                        task.add_done_callback(lambda t, a=request.app: a[TASKS].remove(t)
                                               if t in a[TASKS] else None)
                elif kind == "camera_decided" and ready:
                    # What Home Assistant did with a camera event, and why, for BRAM's page.
                    config = request.app.get(CONFIG)
                    if config is not None and config.cameras.house() == house_id:
                        config.cameras.decide(data.get("camera"), data.get("id"),
                                              data.get("sent"), data.get("why"))
                elif kind == "camera_quiet_add" and ready:
                    # Not news, pressed on a phone. Only for this home's own cameras.
                    config = request.app.get(CONFIG)
                    if config is not None and config.cameras.house() == house_id:
                        try:
                            config.cameras.keep_quiet(data.get("camera"), data.get("id"), "")
                        except FrigateError:
                            pass  # the event is gone; Home Assistant already keeps quiet
                        else:
                            audit.record(house_id, "camera", "camera not news", "from a phone",
                                         "ok")
                            await config.tell_cameras(house_id)
                elif kind == "control" and ready:
                    # Names only, for matching the owner's words. Home Assistant still decides.
                    lights = data.get("lights")
                    if not isinstance(lights, list) or len(lights) > 50:
                        raise ValueError("bad control")
                    request.app[CONTROLS][house_id] = [
                        {"entity_id": i["entity_id"][:255], "name": str(i.get("name", ""))[:100]}
                        for i in lights if isinstance(i, dict) and isinstance(
                            i.get("entity_id"), str)
                        and i["entity_id"].startswith(("light.", "switch."))]
                elif kind == "acted" and ready:
                    waiting = request.app[ASKED].get((house_id, data.get("id")))
                    if waiting is not None and not waiting.done():
                        waiting.set_result({"result": data.get("result"),
                                            "reason": data.get("reason")})
                elif kind == "pets":
                    # How nights are learned in this home; nothing else changes. It may come
                    # before the first snapshot.
                    if request.app.get(HISTORY) is not None:
                        request.app[HISTORY].set_pets(house_id, data.get("on") is True)
                elif kind == "heartbeat" and ready:
                    world.heartbeat()
                else:
                    raise ValueError("unexpected message")
            except ConnectionError:
                break
            except (ValueError, KeyError, TypeError):
                await ws.close(code=WSCloseCode.UNSUPPORTED_DATA)
                break
    finally:
        for task in questions:
            task.cancel()
        if sockets.get(house_id) is ws:
            del sockets[house_id]
            world.disconnected()
            request.app[PRINTERS].pop(house_id, None)
            request.app[WATCHING].pop(house_id, None)
            if request.app.get(HISTORY) is not None:
                request.app[HISTORY].lost(house_id)
            audit.record(house_id, "feed", "disconnected", "connection closed", "state unknown")
            # Not when the owner removed the house.
            if request.app.get(ALERTS) is not None and request.app[PAIRING].house_for(token):
                request.app[ALERTS].house_down(house_id, _name(request.app, house_id))
    return ws


def _remember(app: web.Application, event: Event, world: World) -> None:
    if app.get(HISTORY) is not None:
        app[HISTORY].record(event, world)


async def _keep(app: web.Application) -> None:
    """Once a minute, note the readings. Now and then, bring in what is already known."""
    tries: dict[int, float] = {}
    told: dict[str, tuple] = {}
    checked: dict[str, tuple] = {}
    unusual_told: dict[str, tuple] = {}
    while True:
        await asyncio.sleep(60)
        try:
            app[HISTORY].sample([w for w, _ in app[HOUSES].values()])
            mind_space(app)
            for house_id in list(app[SOCKETS]):
                await bring_past(app, house_id, tries)
                await tell_learning(app, house_id, told)
                await tell_habits(app, house_id)
                await tell_checks(app, house_id, checked)
                await tell_unusual(app, house_id, unusual_told)
        except Exception as err:  # noqa: BLE001 - history must never stop the server
            _LOGGER.warning(f"History could not be kept: {type(err).__name__}")


def mind_space(app: web.Application) -> None:
    """Ask once when history is nearly full. Say so if old detail had to give way."""
    alerts, cleanup = app.get(ALERTS), app[CONFIG].cleanup
    if alerts is None or cleanup is None:
        return
    text = cleanup.should_ask()
    if text is not None and app[HISTORY].shortened:
        text += " The limit was reached, so the oldest 5-minute readings are now hourly."
    if text is not None:
        alerts.raise_alert("server", "storage", text, safety=False)
    else:
        alerts.clear("server", "storage", safety=False)


async def tell_learning(app: web.Application, house_id: str, told: dict[str, tuple]) -> None:
    """Quiet nights and door times from history, for Learning in Home Assistant to judge."""
    ws, house = app[SOCKETS].get(house_id), app[HOUSES].get(house_id)
    if ws is None or house is None or _older(house[0].version, (0, 34)):
        return
    history = app[HISTORY]
    zone = ZoneInfo(app[SETTINGS].all()["timezone"] or "UTC") if SETTINGS in app else ZoneInfo(
        "UTC")
    found = history.learning(house_id, zone) if history.on else {"nights": {}, "opens": {}}
    # Again when it changes, when Home Assistant reconnects, and once an hour.
    mark = (id(ws), int(time.time() // 3600), json.dumps(found, sort_keys=True))
    if told.get(house_id) == mark:
        return
    try:
        await ws.send_json({"type": "learned", **found})
    except ConnectionError:
        return
    told[house_id] = mark


async def tell_checks(app: web.Application, house_id: str, told: dict[str, tuple]) -> None:
    """Doors and locks often still open late: patterns Home Assistant may suggest as checks.
    Only a suggestion; an admin approves each there (F4)."""
    ws, house = app[SOCKETS].get(house_id), app[HOUSES].get(house_id)
    if ws is None or house is None or _older(house[0].version, (0, 51)) or SETTINGS not in app:
        return
    history = app[HISTORY]
    if not history.on:
        return
    zone = ZoneInfo(app[SETTINGS].all()["timezone"] or "UTC")
    found = history.checks(house_id, zone)
    mark = (id(ws), int(time.time() // 3600), json.dumps(found, sort_keys=True))
    if told.get(house_id) == mark:
        return
    try:
        await ws.send_json({"type": "patterns", "items": found})
    except ConnectionError:
        return
    told[house_id] = mark


async def tell_unusual(app: web.Application, house_id: str, told: dict[str, tuple]) -> None:
    """What is unusual for this hour (open, unlocked, or a reading), for Home Assistant to
    tell, if the owner turned that on there (F4)."""
    ws, house = app[SOCKETS].get(house_id), app[HOUSES].get(house_id)
    if ws is None or house is None or _older(house[0].version, (0, 72)) or SETTINGS not in app:
        return
    history = app[HISTORY]
    if not history.on:
        return
    zone = ZoneInfo(app[SETTINGS].all()["timezone"] or "UTC")
    items = [{"entity_id": i["entity_id"], "text": unusual_text(i)}
             for i in history.unusual(house_id, zone)]
    mark = (id(ws), json.dumps(items, sort_keys=True))
    if told.get(house_id) == mark:
        return
    try:
        await ws.send_json({"type": "unusual", "items": items})
    except ConnectionError:
        return
    told[house_id] = mark


async def tell_habits(app: web.Application, house_id: str) -> None:
    """Suggestions from what the owner does. Home Assistant checks each and an admin answers."""
    ws, house, findings = app[SOCKETS].get(house_id), app[HOUSES].get(house_id), app.get(FINDINGS)
    if ws is None or house is None or findings is None or _older(house[0].version, (0, 37)):
        return
    for key, why in findings.habits(house_id)[:3]:
        try:
            await ws.send_json({"type": "suggest", "key": key, "why": why})
        except ConnectionError:
            return
        findings.suggested(house_id, key)


async def bring_past(app: web.Application, house_id: str, tries: dict[int, float]) -> None:
    house = app[HOUSES].get(house_id)
    meters = house is not None and not _older(house[0].version, (0, 75))  # sends meter totals
    for device, entity_id in app[HISTORY].to_import(house_id, meters):
        if time.monotonic() - tries.get(device, -1e9) < 3600:
            continue
        tries[device] = time.monotonic()
        for page in range(MAX_PAGES):
            result = await ask_house(app, house_id, f"statistics:{page}", entity_id)
            if result is None or "error" in result:
                break
            app[HISTORY].add_past(device, result.get("rows"))
            if not result.get("more"):
                app[HISTORY].imported(device, meters)
                break


async def _tell_mood(app: web.Application) -> None:
    message = {"type": "mood", "mode": app[SETTINGS].all()["personality"]}
    for ws in list(app[SOCKETS].values()):
        try:
            await ws.send_json(message)
        except ConnectionError:
            continue


async def send_house(app: web.Application, house_id: str, message: dict) -> bool:
    ws = app[SOCKETS].get(house_id)
    if ws is None:
        return False
    try:
        await ws.send_json(message)
    except ConnectionError:
        return False
    return True


async def ask_house(app: web.Application, house_id: str, what: str,
                    entity_id: str = "") -> dict | None:
    """Ask Home Assistant one of its two allowed questions. None if it did not answer."""
    ws = app[SOCKETS].get(house_id)
    if ws is None:
        return None
    key = (house_id, secrets.token_hex(8))
    waiting = app[ASKED][key] = asyncio.get_running_loop().create_future()
    try:
        await ws.send_json({"type": "query", "id": key[1], "what": what, "entity_id": entity_id})
        async with asyncio.timeout(ASK_TIMEOUT):
            result = await waiting
    except (TimeoutError, ConnectionError):
        return None
    finally:
        app[ASKED].pop(key, None)
    return result if isinstance(result, dict) else None


async def settings_house(app: web.Application, house_id: str, wanted: dict) -> dict | None:
    """The owner's choices from the setup guide, for Home Assistant, which checks and applies
    them and logs each change (A10). None when it is not linked or did not answer."""
    ws = app[SOCKETS].get(house_id)
    if ws is None:
        return None
    rid = (house_id, secrets.token_hex(8))
    waiting = app[ASKED][rid] = asyncio.get_running_loop().create_future()
    try:
        await ws.send_json({"type": "settings", "id": rid[1], "set": wanted})
        async with asyncio.timeout(ASK_TIMEOUT):
            result = await waiting
    except (TimeoutError, ConnectionError):
        return None
    finally:
        app[ASKED].pop(rid, None)
    return result if isinstance(result, dict) else None


async def _look_at_print(app: web.Application, ws: web.WebSocketResponse, data: dict) -> None:
    """The owner's model looks at a print's picture and says if it failed. Only a sure answer
    from a clear picture can tell the owner; Home Assistant decides."""
    key, image = data.get("id"), data.get("image")
    if not isinstance(key, str) or len(key) > 80 or not isinstance(image, str):
        return
    try:
        picture = base64.b64decode(image, validate=True)
    except ValueError:
        return
    progress = data.get("progress")
    seen = await app[CONFIG].look_at_print(picture, str(data.get("printer", ""))[:40],
                                           progress if isinstance(progress, int | float) else None)
    if seen is None:
        return
    try:
        await ws.send_json({"type": "printer_seen", "id": key, **seen})
    except ConnectionError:
        pass


async def answer_house(app: web.Application, house_id: str, key: str,
                       answer: str) -> bool | None:
    """The owner's answer to a suggestion. Home Assistant takes it only for one it holds:
    True when it did, False when it did not, None when it is not linked."""
    ws = app[SOCKETS].get(house_id)
    if ws is None:
        return None
    rid = (house_id, secrets.token_hex(8))
    waiting = app[ASKED][rid] = asyncio.get_running_loop().create_future()
    try:
        await ws.send_json({"type": "suggestion_answer", "id": rid[1], "key": key[:255],
                            "answer": answer})
        async with asyncio.timeout(ASK_TIMEOUT):
            result = await waiting
    except (TimeoutError, ConnectionError):
        return None
    finally:
        app[ASKED].pop(rid, None)
    return bool(isinstance(result, dict) and result.get("ok") is True)


async def act_house(app: web.Application, house_id: str, entity_id: str, action: str,
                    brightness: int | None, person: str, message: str) -> dict | None:
    """Ask Home Assistant's gate to act. It decides; this only asks and waits (A1, D1)."""
    ws = app[SOCKETS].get(house_id)
    if ws is None:
        return None
    key = (house_id, secrets.token_hex(8))
    waiting = app[ASKED][key] = asyncio.get_running_loop().create_future()
    request = {"type": "action", "id": key[1], "entity_id": entity_id, "action": action,
               "brightness": brightness, "person": person[:64], "message": message[:500],
               "expires": time.time() + 20}
    try:
        await ws.send_json(request)
        async with asyncio.timeout(ACT_TIMEOUT):
            result = await waiting
    except (TimeoutError, ConnectionError):
        result = None
    finally:
        app[ASKED].pop(key, None)
    # Every decision is recorded: who, what, why, and what happened (F3).
    app[AUDIT].record(house_id, f"asked by {person[:64]}", f"{action} {entity_id}",
                      str((result or {}).get("reason") or "no answer")[:120],
                      str((result or {}).get("result") or "no answer")[:40],
                      approver="the owner's picked lights")
    return result if isinstance(result, dict) else None


async def oven_house(app: web.Application, house_id: str, wanted: dict, person: str,
                     message: str) -> dict | None:
    """Ask Home Assistant about the oven. Starting only sends the owner's phone a request to
    approve; Home Assistant checks everything (A16). This only asks and waits."""
    ws = app[SOCKETS].get(house_id)
    if ws is None:
        return None
    key = (house_id, secrets.token_hex(8))
    waiting = app[ASKED][key] = asyncio.get_running_loop().create_future()
    request = {"type": "oven", "id": key[1], "what": wanted["what"],
               "mode": wanted.get("mode"), "temperature": wanted.get("temperature"),
               "minutes": wanted.get("minutes"), "person": person[:64],
               "message": message[:500], "expires": time.time() + 20}
    try:
        await ws.send_json(request)
        async with asyncio.timeout(ACT_TIMEOUT):
            result = await waiting
    except (TimeoutError, ConnectionError):
        result = None
    finally:
        app[ASKED].pop(key, None)
    app[AUDIT].record(house_id, f"asked by {person[:64]}", f"oven {wanted['what']}",
                      str((result or {}).get("reason") or "no answer")[:120],
                      str((result or {}).get("result") or "no answer")[:40],
                      approver="a tap on the owner's phone" if wanted["what"] == "start"
                      else "none needed to turn off")
    return result if isinstance(result, dict) else None


async def _answer(app: web.Application, ws: web.WebSocketResponse, house_id: str,
                  data: dict) -> None:
    question, text, talk = data.get("id"), data.get("text"), data.get("conversation")
    if not all(isinstance(v, str) and len(v) <= n
               for v, n in ((question, 64), (talk, 64), (text, MAX_TEXT))):
        return
    if app.get(CHAT) is None:
        reply = "Chat is not available."
    else:
        try:
            person = data.get("person") if isinstance(data.get("person"), str) else ""
            reply = (await app[CHAT].ask(f"ha:{house_id}:{talk}", text, house=house_id,
                                         person=person[:64])).text
        except Busy:
            reply = "I'm still thinking about something else. Try again in a moment."
        except ModelError:
            reply = "I can't think right now. My model is not answering."
    try:
        await ws.send_json({"type": "answer", "id": question, "text": reply})
    except ConnectionError:
        pass


def _escalate(app: web.Application, event: Event | None, kind: str) -> None:
    """A home alert nobody acknowledged, if the owner turned this on in Home Assistant."""
    if event is None or event.kind not in NOTABLE or app.get(ALERTS) is None:
        return
    if kind == "escalate":
        text = f"{named(NOTABLE[event.kind], event)} Not acknowledged in Home Assistant."
        app[ALERTS].raise_alert(event.house_id, event.entity_id, text, safety=True)
    else:
        app[ALERTS].settle(event.house_id, event.entity_id)


def _name(app: web.Application, house_id: str) -> str:
    return dict(app[PAIRING].houses()).get(house_id, "home")


async def _start(app: web.Application) -> None:
    # A house that does not come back after a server restart is also down.
    for house_id, name in app[PAIRING].houses():
        app[ALERTS].house_down(house_id, name)
    app[TASKS] += [asyncio.create_task(c.listen()) for c in app[ALERTS].channels]
    app[TASKS].append(asyncio.create_task(app[ALERTS].run()))
    app[TASKS].append(asyncio.create_task(app[MONITORS].run()))
    app[TASKS].append(asyncio.create_task(app[CONFIG].cameras.run()))
    app[TASKS].append(asyncio.create_task(app[CONFIG].router.run()))
    if app.get(HISTORY) is not None:
        app[TASKS].append(asyncio.create_task(_keep(app)))
    if app.get(THINKER) is not None:
        app[TASKS].append(asyncio.create_task(_think(app)))
    if app.get(CONFIG) is not None:
        app[TASKS].append(asyncio.create_task(_remind(app)))
        app[TASKS].append(asyncio.create_task(_asked(app)))


async def _asked(app: web.Application) -> None:
    """The owner's reminders and watches, checked every half minute. Never stops the server."""
    while True:
        await asyncio.sleep(30)
        for part in (app[CONFIG].reminders, app[CONFIG].watches, app[CONFIG].pets):
            try:
                await part.tick()
            except Exception as err:  # noqa: BLE001 - one bad one must not stop the rest
                _LOGGER.warning(f"Reminders or watches skipped: {type(err).__name__}")


async def _tell_asked(app: web.Application, kind: str, house_id: str, key: str,
                      text: str) -> bool:
    """A reminder or a watch the owner set: Home Assistant sends it as an ordinary message."""
    ws, house = app[SOCKETS].get(house_id), app[HOUSES].get(house_id)
    if ws is None or house is None or _older(house[0].version, ASKED_FROM):
        return False
    try:
        await ws.send_json({"type": "asked", "kind": kind, "id": key, "text": text[:300]})
    except ConnectionError:
        return False
    app[AUDIT].record(house_id, "reminders" if kind == "reminder" else "watches", "asked to tell",
                      text[:200], "sent to Home Assistant")
    return True


async def _remind(app: web.Application) -> None:
    """Questions waiting: a reminder at most once a day, if the owner asked for one."""
    while True:
        await asyncio.sleep(300)
        try:
            await app[CONFIG].remind_questions(app[SETTINGS].channel("telegram").get("quiet", {}))
        except Exception as err:  # noqa: BLE001 - a reminder must never stop the server
            _LOGGER.warning(f"Question reminder skipped: {type(err).__name__}")


async def _think(app: web.Application) -> None:
    """BRAM thinks on its own, when the owner turned that on. Never stops the server."""
    while True:
        await asyncio.sleep(30)
        try:
            await app[THINKER].tick()
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning(f"Thinking stopped for now: {type(err).__name__}")


def _facts(app: web.Application, house_id: str) -> list[str]:
    """What the model sees when it thinks: the house as chat sees it, and what BRAM found."""
    chat, history, findings = app[CHAT], app.get(HISTORY), app.get(FINDINGS)
    extra: list[str] = []
    if history is not None and history.on:
        zone = chat._zone()
        extra += [f"Unusual for the hour: {unusual_text(i)}"
                  for i in history.unusual(house_id, zone)]
        extra += [f"Working harder: {harder_text(i)}" for i in history.harder(house_id, zone)]
    if findings is not None:
        # Only what was confirmed lately, with how long ago: an old note is not the house now.
        now = time.time()
        extra += [f"Finding noted earlier (first {_ago(now - r['first'])}, last confirmed "
                  f"{_ago(now - r['last'])}): {r['text']}"
                  for r in findings.list("open", house_id=house_id, limit=12)
                  if now - r["last"] < FRESH][:8]
    return chat._report("", chat._states(house_id), house_id, extra).split("\n")


FRESH = 6 * 3600  # a finding not confirmed for this long is left out of thinking


def _ago(seconds: float) -> str:
    minutes = max(0, round(seconds / 60))
    if minutes < 90:
        return f"{minutes} minutes ago"
    if minutes < 2880:
        return f"{round(minutes / 60)} hours ago"
    return f"{round(minutes / 1440)} days ago"


async def _tell_thought(app: web.Application, house_id: str, text: str, about: str) -> bool:
    """A thought worth telling goes to Home Assistant, which sends it as an ordinary message,
    or not at all. Never a safety alert (C1)."""
    ws, house = app[SOCKETS].get(house_id), app[HOUSES].get(house_id)
    if ws is None or house is None or _older(house[0].version, (0, 79)):
        return False
    try:
        await ws.send_json({"type": "thought", "id": secrets.token_hex(6), "text": text,
                            "about": about})
    except ConnectionError:
        return False
    app[AUDIT].record(house_id, "thinking", "asked to tell", text[:200], "sent to Home Assistant")
    return True


async def _stop(app: web.Application) -> None:
    for task in app[TASKS]:
        task.cancel()
    await asyncio.gather(*app[TASKS], return_exceptions=True)
    await app[CONFIG].cameras.close()
    await app[CONFIG].router.close()


async def _belief(ws: web.WebSocketResponse, world: World, event: Event) -> None:
    """Tell Home Assistant what BRAM now believes. For display only; nothing is stored."""
    await ws.send_json({"type": "belief", "entity_id": event.entity_id,
                        "answer": world.check(event.entity_id)})


def _log_house(houses: list[tuple[str, str]], wanted: str | None) -> str:
    ids = [h[0] for h in houses]
    if wanted is None and len(ids) == 1:
        return ids[0]
    if wanted in ids:
        return wanted
    listing = "\n".join(f"  {i} {name}" for i, name in houses) or "  (none)"
    raise SystemExit(f"Choose a paired house:\n{listing}")


def _new_house(house_id: str, audit: Audit) -> tuple[World, Watcher]:
    world = World(house_id)
    return world, Watcher(world, audit)


async def _health(request: web.Request) -> web.Response:
    return web.json_response({"ok": True})


async def _shutdown(app: web.Application) -> None:
    for ws in list(app[SOCKETS].values()):
        await ws.close(code=WSCloseCode.GOING_AWAY)


def make_app(pairing: Pairing, audit: Audit, settings: Settings | None = None,
             fingerprint: str = "", alerts: Alerts | None = None,
             clock: Callable[[], float] = time.monotonic,
             history: History | None = None,
             findings: Findings | None = None,
             memory: Memory | None = None) -> web.Application:
    app = web.Application(client_max_size=4096)
    app[PAIRING], app[AUDIT], app[HOUSES], app[SOCKETS] = pairing, audit, {}, {}
    app[ASKED], app[PRINTERS], app[WATCHING], app[CONTROLS] = {}, {}, {}, {}
    if history is not None:
        app[HISTORY] = history
    if findings is not None:
        app[FINDINGS] = findings
        if alerts is not None:
            alerts.findings = findings
    app.router.add_post("/pair", _pair)
    app.router.add_get("/feed", _feed)
    app.router.add_get("/health", _health)
    if settings is not None:
        async def disconnect(house_id: str) -> None:
            ws = app[SOCKETS].get(house_id)
            if ws is not None:
                await ws.close(code=WSCloseCode.POLICY_VIOLATION, message=b"unpaired")

        page = ConfigPage(settings, pairing, audit, fingerprint, lambda: set(app[SOCKETS]),
                          disconnect, alerts,
                          lambda: {k: v[0] for k, v in app[HOUSES].items()}, clock,
                          lambda *a: ask_house(app, *a), lambda: _tell_mood(app), history,
                          findings, app[PRINTERS], app[WATCHING],
                          lambda *a: send_house(app, *a), memory=memory)
        app[SETTINGS] = settings
        if alerts is not None:
            app[ALERTS], app[TASKS] = alerts, []
            alerts.channels = [page.ntfy, page.telegram]
            app[MONITORS] = page.monitors
            app.on_startup.append(_start)
            app.on_cleanup.append(_stop)
        app[CHAT], app[CONFIG] = page.chat, page
        page.chat.act = lambda *a: act_house(app, *a)
        page.chat.oven = lambda *a: oven_house(app, *a)
        page.questions.answer_with(lambda *a: answer_house(app, *a))
        page.setup_send = lambda *a: settings_house(app, *a)
        page.chat.controls = lambda house: app[CONTROLS].get(house, [])
        page.chat.factor_on = lambda: settings.factor() is not None
        app[THINKER] = page.thinker = Thinker(
            settings, lambda house: _facts(app, house),
            lambda *a: _tell_thought(app, *a), lambda: list(app[SOCKETS]))
        page.chat.thoughts = app[THINKER].recent
        page.reminders.send = lambda *a: _tell_asked(app, "reminder", *a)
        page.pets.send = lambda *a: _tell_asked(app, "reminder", *a)
        page.watches.send = lambda *a: _tell_asked(app, "watch", *a)
        app.add_routes(page.routes())
    app.on_shutdown.append(_shutdown)
    return app


async def _serve(host: str, port: int, data: Path) -> None:
    # Warnings still go to the container's log; the latest also to the diagnostics key.
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    logging.getLogger().addHandler(RECENT)
    context, fingerprint = ensure_certificate(data)
    database = data / "bram.db"
    audit, settings = Audit(database), Settings(database)
    alerts = Alerts(database, audit, lambda channel: settings.channel(channel).get("quiet", {}))
    history = History(database, lambda: settings.all()["keep_history"],
                      lambda: settings.all()["history_limit_mb"])
    if not history.healthy:
        audit.record("server", "database", "database damaged", "quick check failed", "problem")
        _LOGGER.warning("The database failed its check. Restore a backup.")
    # Memory is off until the owner turns it on; with it off nothing is written (E10).
    memory = Memory(database, lambda: bool(settings.channel("memory").get("on")))
    app = make_app(Pairing(database), audit, settings, fingerprint, alerts, history=history,
                   findings=Findings(
                       database, keep_prints=lambda: settings.all()["keep_history"]),
                   memory=memory)
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, host, port, ssl_context=context).start()
    stop = asyncio.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            asyncio.get_running_loop().add_signal_handler(sig, stop.set)
        except NotImplementedError:  # Windows
            pass
    print(f"BRAM Server listening on port {port} (cannot control anything)")
    try:
        await stop.wait()
    finally:
        await runner.cleanup()
        history.close()


def main() -> None:
    p = argparse.ArgumentParser(prog="bram-server")
    p.add_argument("--data", default="data", type=Path)
    sub = p.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run")
    run.add_argument("--host", default="0.0.0.0")  # noqa: S104 - TLS and a token are required
    run.add_argument("--port", type=int, default=8765)
    sub.add_parser("pair").add_argument("--name", required=True)
    sub.add_parser("reset-login")
    sub.add_parser("houses")
    sub.add_parser("unpair").add_argument("house_id")
    log = sub.add_parser("log")
    log.add_argument("house_id", nargs="?")
    log.add_argument("--json", action="store_true")
    args = p.parse_args()
    os.umask(0o077)  # only this user may read the key and database
    _, fingerprint = ensure_certificate(args.data)
    database = args.data / "bram.db"
    if args.command == "run":
        try:
            asyncio.run(_serve(args.host, args.port, args.data))
        except KeyboardInterrupt:
            return
    elif args.command == "pair":
        print(Pairing(database).new_code(args.name, fingerprint))
        print(f"Enter this code in Home Assistant within {CODE_LIFETIME // 60} minutes. "
              "It works once.")
    elif args.command == "reset-login":
        Settings(database).reset_login()
        print("Login removed. Restart the server, then open the config page to make a new one.")
    elif args.command == "houses":
        for house_id, name in Pairing(database).houses():
            print(house_id, name)
    elif args.command == "unpair":
        if not Pairing(database).remove(args.house_id):
            sys.exit("No such house")
        print("Removed.")
    elif args.command == "log":
        for row in Audit(database).entries(_log_house(Pairing(database).houses(), args.house_id)):
            if args.json:
                print(json.dumps(row))
            else:
                at = time.strftime("%Y-%m-%d %H:%M:%S %Z", time.localtime(row["at"]))
                print(f"{at}  {row['decision']:<12}  {row['trigger']}: {row['reason']}")


if __name__ == "__main__":
    main()
