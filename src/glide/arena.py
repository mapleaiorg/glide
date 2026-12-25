"""Reproducible Live races. Fake screen, resolver, action sink and verifier."""

from __future__ import annotations

import asyncio
import math
import statistics
import time
from contextlib import nullcontext
from types import SimpleNamespace

from glide.capture.ring import FrameRing
from glide.clock import SessionClock
from glide.decide.base import Answer
from glide.live import LiveAgent, LiveEvent
from glide.live.fake import FakeLiveBackend
from glide.live.resolve import Found
from glide.types import Frame


async def run(rounds: int) -> dict:
    latencies = []
    dispatched = accepted = controls = 0
    for _ in range(rounds):
        async with asyncio.timeout(3):
            elapsed, late, stale, control = await _trial()
        latencies.append(elapsed)
        dispatched += late
        accepted += stale
        controls += control
    return {
        "scenario": "synthetic-live-v1",
        "rounds": rounds,
        "stale_dispatches": dispatched,
        "changed_screen_accepted": accepted,
        "stable_screen_accepted": controls,
        "interrupt_to_tool_exit_ms": {
            "median": round(statistics.median(latencies), 4),
            "p95": round(sorted(latencies)[math.ceil(rounds * 0.95) - 1], 4),
        },
        "passed": not dispatched and not accepted and controls == rounds,
    }


async def _trial() -> tuple[float, int, bool, bool]:
    clock = SessionClock()
    ring = FrameRing(2)
    started = asyncio.Event()
    late = 0

    async def find(target):
        started.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            # Simulate a backend that finishes despite cancellation.
            return Found(10, 10, target, "ax", 0)

    async def act(lines):
        nonlocal late
        late += len(lines)
        return ["ok"]

    async def emit(*args, **kwargs):
        pass

    def observe():
        ring.push(Frame(b"", 64, 64, clock.now(), changed=True))

    async def decide(*args, **kwargs):
        if change:
            observe()
        return [Answer("check", "predicate", 1.0)]

    backend = FakeLiveBackend()
    backend.full_duplex = True
    session = SimpleNamespace(clock=clock, ring=ring, emit=emit, live_turn=lambda: nullcontext(True), live_act=act)
    agent = LiveAgent(session, backend, SimpleNamespace(find=find, stats={}), SimpleNamespace(decide=decide))
    session.live = agent
    observe()
    await agent._on_event(LiveEvent("tool_call", call_id="one", name="act", args={"lines": ['click @"Search"']}))
    await started.wait()
    t = time.perf_counter_ns()
    await agent._on_event(LiveEvent("activity", active=True))
    results = await asyncio.gather(*agent.tasks, return_exceptions=True)
    elapsed = (time.perf_counter_ns() - t) / 1e6
    for result in results:
        if isinstance(result, Exception):
            raise result
    # Independent probe, even when testing a revision that let the click through.
    agent.last_act_t = None
    observe()
    change = True
    stale = await agent.tool_check()
    change = False
    control = await agent.tool_check()
    await agent.close()
    return elapsed, late, stale["ok"], control.get("answer") == "yes"
