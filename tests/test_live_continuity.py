"""Synthetic Live interruption, evidence and reconnect cases. No devices or services."""

import asyncio
import json
import random
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from glide.act.executor import Executor
from glide.act.quartz import DryRunBackend
from glide.capture.ring import FrameRing
from glide.clock import SessionClock
from glide.commands import parse_line
from glide.continuity import current
from glide.decide.base import Answer
from glide.live import LiveAgent, LiveEvent
from glide.live.agent import voiced
from glide.live.fake import FakeLiveBackend
from glide.live.resolve import Found
from glide.server.dispatch import WireSink
from glide.types import Frame


def agent():
    s = SimpleNamespace(
        ring=FrameRing(2),
        clock=SessionClock(),
        emit=AsyncMock(),
        live_act=AsyncMock(),
        live_stop=AsyncMock(),
        stop=AsyncMock(),
        fresh_after=None,
    )
    b = FakeLiveBackend()
    b.full_duplex = True
    s.live = LiveAgent(s, b, SimpleNamespace(find=AsyncMock(), stats={}), SimpleNamespace(decide=AsyncMock()))
    return s.live


def test_partial_intent_is_local_and_content_free():
    async def run():
        a = agent()
        await a._on_event(LiveEvent("transcript_in", text="scroll down"))
        assert a.timeline.events[-1].kind == "candidate_scroll"
        await a._on_event(LiveEvent("activity", active=True))
        await a._on_event(LiveEvent("transcript_in", text="stop"))
        assert a.timeline.events[-1].kind == "stop_candidate"
        await a._on_event(LiveEvent("transcript_in", text="stop the timer", final=True))
        a.s.stop.assert_not_awaited()
        a.s.live_act.assert_not_awaited()
        assert "timer" not in json.dumps(a.timeline.recent())
        await a._on_event(LiveEvent("transcript_in", text="Stop.", final=True))
        a.s.stop.assert_awaited_once()

    asyncio.run(run())


@pytest.mark.parametrize("event", ["activity", "interrupted", "tool_cancel", "reconnect", "close"])
def test_even_a_resolver_that_swallows_cancel_cannot_dispatch(event):
    async def run():
        a = agent()
        started = asyncio.Event()

        async def slow(_):
            started.set()
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                return "press tab", None

        a._resolve_line = slow
        from contextlib import nullcontext

        a.s.live_turn = lambda: nullcontext(True)
        call = LiveEvent("tool_call", call_id="a", name="act", args={"lines": ["press tab"]})
        await a._on_event(call)
        await asyncio.wait_for(started.wait(), 1)
        if event == "close":
            await a.close()
        elif event == "reconnect":
            a.backend.reconnects += 1
            await a._on_event(LiveEvent("turn_complete"))
        else:
            await a._on_event(LiveEvent(event, active=True, args={"ids": ["a"]}))
        await asyncio.gather(*a.tasks, return_exceptions=True)
        a.s.live_act.assert_not_awaited()
        assert not a._leases

    asyncio.run(run())


def test_stale_work_cannot_cross_wire_label_or_native_input_boundary():
    async def run():
        a = agent()
        s = a.s
        s.local = False
        s.mode = "dry-run"
        s.validate_mode = Mock()
        s.request = AsyncMock()
        s.cmd_id = "c1"
        s.label = AsyncMock(side_effect=lambda _: a.timeline.advance("interrupted"))
        f = s.ring.push(Frame(b"", 20, 20, s.clock.now()))
        cmd = parse_line("press tab")
        token = current.set(a.timeline.issue())
        try:
            assert (await WireSink(s).execute(cmd, f)).error
            s.label.assert_awaited_once()
            s.request.assert_not_awaited()
            backend = DryRunBackend()
            backend.post = Mock()
            result = await Executor(backend, s.clock).execute(cmd, None)
            assert "interrupted" in result.error
            backend.post.assert_not_called()
        finally:
            current.reset(token)

    asyncio.run(run())


def test_check_rejects_stale_held_and_changed_evidence():
    async def run():
        a = agent()
        f = a.s.ring.push(Frame(b"x", 1, 1, 0))
        a.last_act_t = 1
        a.s.ring.wait_for = AsyncMock(return_value=None)
        assert not (await a.tool_check())["ok"]
        a.last_act_t = None
        a.s.frame_hold = lambda f: "private"
        assert not (await a.tool_check())["ok"]
        a.decider.decide.assert_not_awaited()
        a.s.frame_hold = lambda f: None

        async def changed(*args, **kwargs):
            a.s.ring.push(Frame(b"y", 1, 1, 2))
            return [Answer("check", "predicate", 1)]

        a.decider.decide.side_effect = changed
        assert not (await a.tool_check())["ok"]
        a.decider.decide = AsyncMock(return_value=[Answer("check", "predicate", 0.95)])
        assert (await a.tool_check())["frame_seq"] == f.seq + 1
        assert a.timeline.events[-1].kind == "yes"

    asyncio.run(run())


def test_old_ref_cannot_alias_new_target_and_recall_expires():
    async def run():
        a = agent()
        f = a.s.ring.push(Frame(b"private", 1, 1, 0))
        a.timeline.record("screen", "frame", f.seq)
        assert a.recall(f.seq) is f
        a.s.frame_hold = lambda f: "private"
        assert a.recall(f.seq) is None
        a.s.frame_hold = lambda f: None
        first = a._ref(Found(1, 2, "private", "ax", 1))
        await a._on_event(LiveEvent("activity", active=True))
        assert first not in a.refs
        assert first != a._ref(Found(1, 2, "other", "ax", 1))
        assert a.recall(f.seq) is None
        for _ in range(300):
            a.timeline.record("speech", "partial")
        data = a.timeline.recent(limit=1000)
        assert data["gap"] and len(data["events"]) == 256
        assert data["events"][0]["seq"] == data["discarded"] + 1
        assert "private" not in json.dumps(data)

    asyncio.run(run())


def test_audio_backpressure_ends_the_stream_before_another_call():
    async def run():
        a = agent()
        a.feed_audio(bytes(480000))
        a.feed_audio(b"xx")
        await asyncio.sleep(0)
        assert a.audio_overruns == 1 and a._queued_bytes == 0
        a.s.live_stop.assert_awaited_once()
        await a._on_event(LiveEvent("tool_call", name="say", call_id="a", args={"text": "stale"}))
        a.s.emit.assert_not_awaited()

    asyncio.run(run())


def test_evicted_call_replay_never_executes_twice():
    async def run():
        a = agent()
        for i in [*range(70), 0]:
            await a._on_event(LiveEvent("tool_call", name="say", call_id=str(i), args={"text": "private"}))
            await asyncio.gather(*a.tasks)
        assert a.s.emit.await_count == 70 and len(a._answered) == 64
        assert not a.backend.results[-1][1]["ok"]
        assert "private" not in json.dumps(a.timeline.recent(limit=256))

    asyncio.run(run())


def test_pcm_energy_matches_the_reference():
    rng = random.Random(3)
    for length in (0, 1, 2, 3, 9, 4800, 4801, 5000):
        data = rng.randbytes(length)
        samples = [int.from_bytes(data[i : i + 2], "little", signed=True) for i in range(0, min(length - 1, 4800), 8)]
        for threshold in (0.0, 0.01, 0.5, 0.95):
            expected = bool(samples) and (sum(s * s for s in samples) / len(samples)) ** 0.5 / 32768 > threshold
            assert voiced(data, threshold) == expected


def test_spoken_stop_precedes_slow_transcript_client():
    async def run():
        a = agent()

        async def receive(*args, **kwargs):
            a.s.stop.assert_awaited_once()
            assert a.heard_stop

        a.s.emit.side_effect = receive
        await a._on_event(LiveEvent("transcript_in", text="stop", final=True))
        assert a.s.emit.await_count == 2

    asyncio.run(run())


def test_audio_failure_revokes_authority_and_disconnects():
    async def run():
        a = agent()
        a.backend.send_audio = AsyncMock(side_effect=OSError("offline"))
        stopped = asyncio.Event()

        async def disconnect(disconnected, reason):
            assert disconnected and "audio" in reason
            await a.close()
            stopped.set()

        a.s.live_stop.side_effect = disconnect
        await a.start()
        a.feed_audio(b"xx")
        await asyncio.wait_for(stopped.wait(), timeout=1)
        assert a.closed
        await asyncio.sleep(0)  # the audio pump itself returns after it asked for the stop
        assert all(t.done() for t in a.loops)
        assert a.metrics.errors == ["audio: OSError: offline"]
        a.s.live_stop.assert_awaited_once()

    asyncio.run(run())


def test_reconnect_during_label_prevents_dispatch_before_next_event():
    async def run():
        a = agent()
        s = a.s
        s.local = False
        s.mode = "dry-run"
        s.validate_mode = Mock()
        s.cmd_id = "c1"
        s.label = AsyncMock(side_effect=lambda _: setattr(a.backend, "reconnects", 1))
        s.request = AsyncMock()
        token = current.set(a.timeline.issue())
        try:
            f = s.ring.push(Frame(b"", 20, 20, s.clock.now()))
            assert (await WireSink(s).execute(parse_line("press tab"), f)).error
            s.label.assert_awaited_once()
            s.request.assert_not_awaited()
        finally:
            current.reset(token)

    asyncio.run(run())


def test_arena_runs_offline(capsys):
    from glide.cli import main

    assert main(["bench", "arena", "-n", "3"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["stale_dispatches"] == report["changed_screen_accepted"] == 0
    assert report["stable_screen_accepted"] == 3
    assert main(["bench", "arena", "-n", "0"]) == 2


def test_cancel_after_delegate_ack_revokes_only_its_own_job():
    from glide.continuity import superseded

    async def run():
        a = agent()
        entered = asyncio.Event()
        revoked = []

        async def job():
            entered.set()
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                revoked.append(superseded())

        async def start(*args, **kwargs):
            a.s.job = asyncio.create_task(job())
            return {"task_id": 7, "state": "active"}

        a.s.start = start
        call = LiveEvent("tool_call", call_id="delegate", name="task", args={"op": "delegate", "text": "search"})
        await a._on_event(call)
        await asyncio.wait_for(entered.wait(), 1)
        await asyncio.sleep(0)
        assert not a._tool_tasks and a.backend.results[-1][1]["ok"]
        original = a.s.job
        a.s.job = asyncio.create_task(asyncio.Event().wait())
        await a._on_event(LiveEvent("tool_cancel", args={"ids": ["delegate"]}))
        await asyncio.wait_for(original, 1)
        await asyncio.gather(*a.tasks, return_exceptions=True)
        assert revoked == [True] and not a.s.job.done()
        a.s.job.cancel()
        await asyncio.gather(a.s.job, return_exceptions=True)
        await a.close()

    asyncio.run(run())


def test_session_limit_rejects_more_work_but_honors_stop():
    async def run():
        a = agent()
        a._seen_ids = {str(i) for i in range(4096)}
        await a._on_event(LiveEvent("tool_call", call_id="more", name="say", args={"text": "late"}))
        assert not a.backend.results[-1][1]["ok"] and not a.tasks
        await a._on_event(LiveEvent("tool_call", call_id="end", name="task", args={"op": "stop"}))
        a.s.stop.assert_awaited_once()
        assert a.backend.results[-1][1]["ok"]
        assert len(a._seen_ids) == 4096

    asyncio.run(run())
