"""Hearing and speaking through Wyoming servers (Whisper, Piper) on the owner's network.

Audio is held in memory only while it is being handled (E10). What is heard is treated
exactly like typed text and can never approve anything (A6).
"""
from __future__ import annotations

import asyncio
import io
import json
import logging
import wave
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx

from .local_model import check_local
from .models.base import ModelError
from .settings import Settings

_LOGGER = logging.getLogger(__name__)

RATE = 16000
MAX_SECONDS = 30
MAX_AUDIO = RATE * 2 * MAX_SECONDS
MAX_SPEAK = 1500
MAX_REPLY = 20_000_000
MAX_EVENT = 4_000_000
TIMEOUT = 60
PORTS = {"hear": 10300, "speak": 10200}
NAMES = {"hear": "whisper", "speak": "piper"}
FIND_TIMEOUT = 5
MAX_VOICES = 400


class SpeechError(Exception):
    """Safe to show."""


async def check_address(kind: str, address: object) -> str:
    """Clean HOST:PORT, only on the owner's own network."""
    if not isinstance(address, str) or not address.strip():
        raise SpeechError("Enter an address like HOST:PORT")
    text = address.strip().removeprefix("tcp://")
    try:
        url = await check_local(f"http://{text}", PORTS[kind])
    except ModelError as err:
        raise SpeechError(str(err)) from None
    return url.removeprefix("http://")


async def _write(writer: asyncio.StreamWriter, kind: str, data: dict | None = None,
                 payload: bytes = b"") -> None:
    header: dict = {"type": kind, "data": data or {}}
    if payload:
        header["payload_length"] = len(payload)
    writer.write(json.dumps(header).encode() + b"\n" + payload)
    await writer.drain()


async def _read(reader: asyncio.StreamReader) -> tuple[str, dict, bytes]:
    line = await reader.readline()
    if not line:
        raise SpeechError("The speech server closed the connection")
    header = json.loads(line)
    if not isinstance(header, dict) or not isinstance(header.get("type"), str):
        raise ValueError("bad event")
    data = header.get("data") or {}
    sizes = [header.get(k) or 0 for k in ("data_length", "payload_length")]
    if not isinstance(data, dict) or any(
            not isinstance(n, int) or not 0 <= n <= MAX_EVENT for n in sizes):
        raise ValueError("bad event")
    if sizes[0]:
        more = json.loads(await reader.readexactly(sizes[0]))
        if not isinstance(more, dict):
            raise ValueError("bad event")
        data = {**data, **more}
    return header["type"], data, await reader.readexactly(sizes[1]) if sizes[1] else b""


@asynccontextmanager
async def _connect(kind: str, address: str) -> AsyncIterator[
        tuple[asyncio.StreamReader, asyncio.StreamWriter]]:
    address = await check_address(kind, address)
    host, _, port = address.rpartition(":")
    writer = None
    try:
        async with asyncio.timeout(TIMEOUT):
            reader, writer = await asyncio.open_connection(
                host.strip("[]"), int(port), limit=MAX_EVENT)
            yield reader, writer
    except TimeoutError:
        raise SpeechError("The speech server took too long") from None
    except (OSError, asyncio.IncompleteReadError):
        raise SpeechError("The speech server did not answer") from None
    except ValueError:
        raise SpeechError("That does not look like a Wyoming speech server") from None
    finally:
        if writer is not None:
            writer.close()


async def describe(kind: str, address: str) -> dict | None:
    """What a Wyoming server offers, or None if there is none of this kind there."""
    try:
        async with asyncio.timeout(FIND_TIMEOUT), _connect(kind, address) as (reader, writer):
            await _write(writer, "describe")
            for _ in range(5):
                event, data, _ = await _read(reader)
                if event == "info":
                    return _offers(kind, data)
    except (SpeechError, TimeoutError):
        pass
    return None


def _offers(kind: str, info: dict) -> dict | None:
    services = info.get("asr" if kind == "hear" else "tts")
    services = [s for s in services if isinstance(s, dict)] if isinstance(services, list) else []
    if not services:
        return None
    name = services[0].get("name")
    voices = []
    for service in services:
        models = service.get("voices") or service.get("models") or []
        for model in models if isinstance(models, list) else []:
            if not isinstance(model, dict) or not valid_voice(model.get("name")):
                continue
            languages = model.get("languages")
            language = languages[0] if isinstance(languages, list) and languages else ""
            voices.append({"name": model["name"], "ready": model.get("installed") is True,
                           "language": str(language)[:12]})
    voices.sort(key=lambda v: (not v["ready"], v["language"], v["name"]))
    return {"name": str(name)[:40], "voices": voices[:MAX_VOICES] if kind == "speak" else []}


def valid_voice(name: object) -> bool:
    return isinstance(name, str) and 0 < len(name) <= 80 and all(
        c.isalnum() or c in "_-." for c in name)


async def find(host: str) -> dict:
    """Look in the usual places: beside BRAM, and on the machine it runs on."""
    async def look(kind: str) -> dict | None:
        places = [f"{NAMES[kind]}:{PORTS[kind]}", f"{host}:{PORTS[kind]}",
                  f"host.docker.internal:{PORTS[kind]}"]
        offers = await asyncio.gather(*(describe(kind, p) for p in places))
        return next(({"address": p, **o} for p, o in zip(places, offers, strict=True) if o), None)

    hear, speak = await asyncio.gather(look("hear"), look("speak"))
    return {"hear": hear, "speak": speak, "server": await find_server(host)}


async def transcribe(address: str, pcm: bytes) -> str:
    """16 kHz, 16-bit, mono sound to text."""
    if not pcm or len(pcm) > MAX_AUDIO or len(pcm) % 2:
        raise SpeechError(f"Record up to {MAX_SECONDS} seconds")
    shape = {"rate": RATE, "width": 2, "channels": 1}
    async with _connect("hear", address) as (reader, writer):
        await _write(writer, "transcribe", {})
        await _write(writer, "audio-start", shape)
        for start in range(0, len(pcm), 32000):
            await _write(writer, "audio-chunk", shape, pcm[start:start + 32000])
        await _write(writer, "audio-stop", {})
        while True:
            kind, data, _ = await _read(reader)
            if kind == "transcript":
                text = data.get("text")
                if not isinstance(text, str):
                    raise ValueError("bad transcript")
                return " ".join(text.split())[:2000]
            if kind == "error":
                raise SpeechError("The speech server reported an error")


async def synthesize(address: str, text: str, voice: str = "") -> bytes:
    """Text to a WAV file."""
    text = " ".join(text.split())[:MAX_SPEAK]
    if not text:
        raise SpeechError("There is nothing to say")
    request: dict = {"text": text}
    if voice:
        request["voice"] = {"name": voice}
    out, shape, size = io.BytesIO(), None, 0
    frames: list[bytes] = []
    async with _connect("speak", address) as (reader, writer):
        await _write(writer, "synthesize", request)
        while True:
            kind, data, payload = await _read(reader)
            if kind == "audio-start":
                shape = tuple(data.get(k) for k in ("channels", "width", "rate"))
                if (any(not isinstance(v, int) for v in shape) or shape[0] not in (1, 2)
                        or shape[1] not in (1, 2, 4) or not 8000 <= shape[2] <= 48000):
                    raise ValueError("bad audio")
            elif kind == "audio-chunk":
                size += len(payload)
                if shape is None or size > MAX_REPLY:
                    raise ValueError("bad audio")
                frames.append(payload)
            elif kind == "audio-stop":
                break
            elif kind == "error":
                raise SpeechError("The speech server reported an error")
    if shape is None or not frames:
        raise SpeechError("The speech server sent no sound")
    with wave.open(out, "wb") as file:
        file.setnchannels(shape[0])
        file.setsampwidth(shape[1])
        file.setframerate(shape[2])
        file.writeframes(b"".join(frames))
    return out.getvalue()

# --- a voice server that speaks OpenAI's speech format: Kokoro, Chatterbox, and others ---

VOICE_TIMEOUT = 120  # seconds: a cloned voice on a Mac can take a while


async def check_voice_server(address: object) -> str:
    """A voice server on the owner's own network, such as http://HOST:8880 for Kokoro."""
    if not isinstance(address, str) or not address.strip():
        raise SpeechError("Enter the voice server's address, such as http://HOST:8880")
    text = address.strip().rstrip("/").removesuffix("/v1/audio/speech").removesuffix("/v1")
    if not text.startswith(("http://", "https://")):
        text = f"http://{text}"
    try:
        return (await check_local(text, 8880)).rstrip("/")
    except ModelError as err:
        raise SpeechError(str(err)) from None


async def synthesize_server(url: str, text: str, voice: str, model: str = "") -> bytes:
    """Text to a WAV file, from a voice server: POST /v1/audio/speech, as OpenAI's API."""
    text = " ".join(text.split())[:MAX_SPEAK]
    if not text:
        raise SpeechError("There is nothing to say")
    body = {"model": model or "tts-1", "input": text, "voice": voice or "default",
            "response_format": "wav"}
    try:
        async with httpx.AsyncClient(timeout=VOICE_TIMEOUT, follow_redirects=False) as client:
            reply = await client.post(f"{url}/v1/audio/speech", json=body)
    except httpx.TimeoutException:
        raise SpeechError(f"The voice server took over {VOICE_TIMEOUT} seconds") from None
    except httpx.HTTPError as err:
        raise SpeechError(f"The voice server at {url} could not be reached "
                          f"({type(err).__name__})") from None
    if reply.status_code != 200:
        raise SpeechError(f"The voice server said no ({reply.status_code}). Check the voice name")
    audio = reply.content
    if len(audio) > MAX_REPLY or audio[:4] != b"RIFF" or audio[8:12] != b"WAVE":
        raise SpeechError("The voice server did not send a WAV sound")
    return audio


async def server_voices(url: str) -> list[str] | None:
    """The voices a voice server offers, or None if nothing answers there. Kokoro lists them at
    /v1/audio/voices, others at /v1/voices; a server that lists none still counts."""
    try:
        async with httpx.AsyncClient(timeout=FIND_TIMEOUT, follow_redirects=False) as client:
            for path in ("/v1/audio/voices", "/v1/voices", "/voices"):
                try:
                    reply = await client.get(url + path)
                except httpx.HTTPError:
                    return None
                if reply.status_code != 200:
                    continue
                try:
                    data = reply.json()
                except ValueError:
                    continue
                items = data.get("voices", data.get("data", [])) if isinstance(data, dict) else data
                names = []
                for item in items if isinstance(items, list) else []:
                    name = item if isinstance(item, str) else (
                        item.get("name") or item.get("id") if isinstance(item, dict) else None)
                    if valid_voice(name):
                        names.append(name)
                return sorted(set(names))[:MAX_VOICES]
            return []
    except httpx.HTTPError:
        return None


async def find_server(host: str) -> dict | None:
    """A voice server in the usual places: Kokoro beside BRAM, or on the machine it runs on."""
    places = ["http://kokoro:8880", f"http://{host}:8880", "http://host.docker.internal:8880"]
    found = await asyncio.gather(*(server_voices(p) for p in places))
    return next(({"address": p, "voices": v} for p, v in zip(places, found, strict=True)
                 if v is not None), None)


class Speech:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._lock = asyncio.Lock()
        self.problem = ""  # why the voice server did not speak the last time, if it did not

    def config(self) -> dict:
        c = self._settings.channel("speech")
        return {"hear": c.get("hear", ""), "speak": c.get("speak", ""),
                "voice": c.get("voice", ""), "server": c.get("server", ""),
                "server_voice": c.get("server_voice", ""),
                # the last voice server used, still offered after going back to Piper
                "server_known": c.get("server") or c.get("server_known", "")}

    async def use_server(self, body: dict) -> None:
        """A voice server such as Kokoro or Chatterbox, or none to go back to Piper."""
        url = await check_voice_server(body["server"]) if body.get("server") else ""
        voice = body.get("server_voice") or ""
        if voice and not valid_voice(voice):
            raise SpeechError("That voice name is not valid")
        self._settings.update_channel("speech", {"server": url, "server_voice": voice})

    async def preview_server(self, address: str, voice: str) -> bytes:
        if voice and not valid_voice(voice):
            raise SpeechError("That voice name is not valid")
        url = await check_voice_server(address)
        return await synthesize_server(url, "Good evening. I am BRAM, at your service.", voice)

    async def save(self, body: dict) -> None:
        """Whisper, Piper and its voice, and a voice server and its voice, all at once."""
        values = {k: await check_address(k, body[k]) if body.get(k) else "" for k in PORTS}
        voices = {k: body.get(k) or "" for k in ("voice", "server_voice")}
        if any(v and not valid_voice(v) for v in voices.values()):
            raise SpeechError("That voice name is not valid")
        server = await check_voice_server(body["server"]) if body.get("server") else ""
        known = server or (await check_voice_server(body["server_known"])
                           if body.get("server_known") else "")
        self._settings.update_channel("speech", {**values, **voices, "server": server,
                                                 "server_known": known, "chosen": True})

    def chosen(self) -> bool:
        """Whether voice was ever set up or turned off. Until then BRAM may set it up itself."""
        return bool(self._settings.channel("speech").get("chosen"))

    async def hear(self, pcm: bytes) -> str:
        address = self.config()["hear"]
        if not address:
            raise SpeechError("Hearing is not set up")
        async with self._lock:
            return await transcribe(address, pcm)

    async def speak(self, text: str) -> bytes:
        self.problem = ""
        c = self.config()
        if c["server"]:  # a voice server, such as Kokoro or a cloned voice
            try:
                async with self._lock:
                    return await synthesize_server(c["server"], text, c["server_voice"])
            except SpeechError as err:
                if not c["speak"]:
                    raise  # nothing to fall back to
                # Stopped, such as while its GPU is busy with something else: Piper speaks,
                # and the page says why.
                self.problem = str(err)
                _LOGGER.warning("The voice server did not speak, so Piper did: %s", err)
        if not c["speak"]:
            raise SpeechError("Speaking is not set up")
        async with self._lock:
            return await synthesize(c["speak"], text, c["voice"])

    async def preview(self, address: str, voice: str) -> bytes:
        if voice and not valid_voice(voice):
            raise SpeechError("That voice name is not valid")
        async with self._lock:
            return await synthesize(address, "Good evening. I am BRAM, at your service.", voice)
