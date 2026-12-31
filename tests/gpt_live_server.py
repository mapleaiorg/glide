"""A GPT-Live server on this computer: the event names, required fields and
order of the real API (openai-python 3.77, types/live), and nothing it says
that the real one does not. It closes with an error on a client message the
real one would refuse."""

from __future__ import annotations

import asyncio
import contextlib
import json

from websockets.asyncio.server import serve

SESSION = {"model", "instructions", "audio", "delegation", "input", "speech_eagerness", "store"}
CLIENT = {
    "session.start": {"session"},
    "session.close": set(),
    "session.input_audio.append": {"audio"},
    "session.input_audio.mute": set(),
    "session.input_audio.unmute": set(),
    "session.commentary.append": {"content", "delegation_id"},
    "session.thinking.append": {"content", "delegation_id"},
}


class GPTLiveServer:
    def __init__(self):
        self.connections = 0
        self.sent: list[dict] = []  # what the client sent, audio left out
        self.audio = 0
        self.headers: list[str] = []
        self.paths: list[str] = []
        self.ws = None
        self.ms = 0  # the session's audio clock
        self.refuse: dict | None = None

    @contextlib.asynccontextmanager
    async def run(self):
        async with serve(self._session, "127.0.0.1", 0) as srv:
            self.port = srv.sockets[0].getsockname()[1]
            yield self

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    async def _session(self, ws) -> None:
        self.connections += 1
        self.headers.append(ws.request.headers.get("Authorization", ""))
        self.paths.append(ws.request.path)
        started = False
        async for raw in ws:
            ev = json.loads(raw)
            kind = ev.pop("type", None)
            if kind not in CLIENT or set(ev) != CLIENT[kind] or (kind == "session.start") == started:
                await ws.send(json.dumps({"type": "error", "error": {"code": "invalid", "message": f"bad {kind}"}}))
                return
            if kind == "session.input_audio.append":
                self.audio += 1
                continue
            if "content" in ev:
                assert 0 < len(ev["content"]) <= 2000
            self.sent.append({"type": kind, **ev})
            if kind == "session.start":
                assert set(ev["session"]) <= SESSION, set(ev["session"]) - SESSION
                if self.refuse:
                    await ws.send(json.dumps({"type": "error", "error": self.refuse}))
                    return
                started, self.ws = True, ws
                await ws.send(json.dumps({"type": "session.started", "session": {"id": "s"}}))
            elif kind == "session.close":
                await self.say("session.closed", reason="close_requested", usage={"seconds": 1})
                return

    async def say(self, kind: str, **data) -> None:
        with contextlib.suppress(Exception):
            await self.ws.send(json.dumps({"type": kind, **data}))

    async def user(self, *words: str, gap_ms: int = 0) -> None:
        """The user speaks: one transcript delta for each piece."""
        self.ms += gap_ms
        for piece in words:
            await self.say("session.input_transcript.delta", delta=piece, start_ms=self.ms, end_ms=self.ms + 200)
            self.ms += 200
            await asyncio.sleep(0)

    async def agent(self, text: str) -> None:
        await self.say("session.output_transcript.delta", delta=text, start_ms=self.ms, end_ms=self.ms + 200)
        self.ms += 200

    async def delegate(self, ident: str) -> None:
        await self.say("session.delegation.created", delegation={"id": ident, "target": "client"}, offset_ms=self.ms)

    def kinds(self) -> list[str]:
        return [e["type"].removeprefix("session.") for e in self.sent]

    def told(self) -> list[tuple[str, str, str | None]]:
        """(spoken or silent, the words, the delegation)."""
        names = {"session.commentary.append": "spoken", "session.thinking.append": "silent"}
        return [(names[e["type"]], e["content"], e["delegation_id"]) for e in self.sent if e["type"] in names]
