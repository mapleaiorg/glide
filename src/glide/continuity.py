"""Live ownership and bounded, content-free recall. No execution authority."""

from __future__ import annotations

import asyncio
import uuid
from collections import deque
from collections.abc import Callable
from contextvars import ContextVar
from dataclasses import asdict, dataclass

from .clock import SessionClock


@dataclass(frozen=True, slots=True)
class Observation:
    seq: int
    generation: int
    mono: float
    wall: float
    source: str
    kind: str
    call: int
    frame: int


@dataclass(slots=True)
class Lease:
    owner: Timeline
    generation: int
    call: int
    revoked: bool = False


# create_task and to_thread carry the issuing lease into nested planning,
# target resolution, confirmation, and dispatch. Unrelated sessions never share it.
current: ContextVar[Lease | None] = ContextVar("glide_live_call", default=None)


def superseded() -> bool:
    lease = current.get()
    return lease is not None and (
        lease.revoked or lease.generation != lease.owner.generation or not lease.owner.connected()
    )


def checkpoint() -> None:
    if superseded():
        raise asyncio.CancelledError


class Timeline:
    """One writer on the session loop. Never store provider IDs, text or pixels."""

    def __init__(self, clock: SessionClock, connected: Callable[[], bool]):
        self.connected = connected
        self.clock = clock
        self.session = uuid.uuid4().hex
        self.generation = self.seq = 0
        self.events: deque[Observation] = deque(maxlen=256)

    def record(self, source: str, kind: str, frame: int = 0) -> int:
        lease = current.get()
        own = lease and lease.owner is self
        now = self.clock.now()
        self.seq += 1
        self.events.append(
            Observation(
                self.seq,
                lease.generation if own else self.generation,
                now,
                self.clock.wall(now),
                source,
                kind,
                lease.call if own else 0,
                frame,
            )
        )
        return self.seq

    def issue(self) -> Lease:
        return Lease(self, self.generation, self.record("agent", "proposed"))

    def advance(self, reason: str) -> None:
        self.generation += 1
        # This boundary belongs to the new turn, even inside a task-stop tool.
        token = current.set(None)
        try:
            self.record("session", reason)
        finally:
            current.reset(token)

    def recent(self, *, after: int = 0, limit: int = 32) -> dict:
        """Local pagination. Sequence gaps are explicit after eviction."""
        first = self.seq - len(self.events)
        selected = [e for e in self.events if e.seq > after][: max(0, min(limit, 256))]
        return {
            "session": self.session,
            "generation": self.generation,
            "through": self.seq,
            "discarded": first,
            "gap": after < first,
            "privacy": "metadata",
            "events": [dict(asdict(e), id=f"{self.session}-{e.seq}") for e in selected],
        }
