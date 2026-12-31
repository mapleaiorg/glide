"""GPT-Live: the voice listens, the planner acts, and only a click approves.
Offline, against a server on this computer that speaks the real protocol."""

from __future__ import annotations

import asyncio
import base64
import json
import random
from datetime import date

import pytest

from glide.commands import parse_line
from glide.config import Config
from glide.live import DEFAULT_LIVE, make_backend
from glide.live import agent as live_agent
from glide.live import gpt_live
from glide.live.base import LiveEvent
from glide.live.budget import LiveBudget
from glide.live.clauses import EarlyClauses
from glide.instant import match
from glide.providers.base import ProviderError
from glide.server.session import Session
from glide.types import Frame
from brain_host import as_brain_host
from gpt_live_server import GPTLiveServer
from test_live import jpeg, tone
from waits import eventually

KEY = "synthetic-openai-key-123"


@pytest.fixture(autouse=True)
def quick(monkeypatch):
    """The same timers, shorter: every test keeps their order."""
    monkeypatch.setattr(gpt_live, "QUIET_S", 0.08)
    monkeypatch.setattr(gpt_live, "SETTLE_S", 0.04)
    monkeypatch.setattr(gpt_live, "MAX_SETTLE_S", 0.3)
    monkeypatch.setenv("OPENAI_API_KEY", KEY)
    as_brain_host(monkeypatch, "macos")


def play(test):
    async def go():
        async with GPTLiveServer().run() as srv:
            await test(srv)

    asyncio.run(go())


async def connected(srv, **kw):
    b = gpt_live.GPTLiveBackend(api_key=KEY, base_url=srv.base_url, **kw)
    got: list[LiveEvent] = []

    async def pump():
        async for ev in b.events():
            got.append(ev)

    b.pump = asyncio.create_task(pump())
    await b.connect("be the voice", ())
    return b, got


def calls(got):
    return [(e.call_id, e.args["text"], e.args.get("context", "")) for e in got if e.kind == "tool_call"]


# ------------------------------------------------------------------- the wire
def test_the_default_live_model_is_gpt_live():
    assert DEFAULT_LIVE == Config().live_provider == "gpt-live:gpt-live-1.2"
    b = make_backend(None, Config(), silence_ms=300, speak=True)
    assert isinstance(b, gpt_live.GPTLiveBackend) and b.name == DEFAULT_LIVE and b.speak
    assert b.url() == "wss://api.openai.com/v1/live/sessions"


def test_without_a_key_it_says_so():
    with pytest.raises(ProviderError, match="no openai API key"):
        gpt_live.GPTLiveBackend(api_key=None)


def test_a_session_starts_unstored_with_client_delegation_and_the_key_in_a_header_only():
    async def test(srv):
        b, _ = await connected(srv)
        await b.close()
        start = srv.sent[0]["session"]
        assert start["model"] == "gpt-live-1.2" and start["store"] is False
        assert start["delegation"] == {"type": "client"} and start["instructions"] == "be the voice"
        assert start["audio"]["format"] == {"type": "audio/pcm", "rate": 24000} and "input" not in start
        assert srv.paths == ["/live/sessions"] and srv.headers == [f"Bearer {KEY}"]
        assert KEY not in json.dumps(srv.sent) and srv.kinds()[-1] == "close"

    play(test)


def test_a_refused_session_is_an_error_without_the_key():
    async def test(srv):
        srv.refuse = {"code": "model_not_found", "message": f"no access for {KEY}"}
        with pytest.raises(ProviderError, match="no access") as e:
            await connected(srv)
        assert KEY not in str(e.value)

    play(test)


def test_a_dropped_connection_ends_the_session_with_a_reason():
    async def test(srv):
        b, got = await connected(srv)
        await srv.ws.close(1011)
        await eventually(lambda: any(e.kind == "closed" for e in got))
        assert [e.kind for e in got] == ["error", "closed"] and "1011" in got[0].text
        await b.close()

    play(test)


# --------------------------------------------------------------- the words
def test_a_sentence_ends_when_no_word_follows():
    async def test(srv):
        b, got = await connected(srv)
        await srv.user("Open", " Safari", " and find", " flights")
        await eventually(lambda: any(e.final for e in got))
        assert [e.text for e in got if e.kind == "transcript_in" and not e.final] == [
            "Open",
            " Safari",
            " and find",
            " flights",
        ]
        assert [e.text for e in got if e.final] == ["Open Safari and find flights"]
        assert [e.active for e in got if e.kind == "activity"] == [True, False]
        await b.close()

    play(test)


@pytest.mark.parametrize("filler", ["Mm-hm.", "uh", "Okay.", "yeah yeah", "Thank you."])
def test_a_filler_word_does_not_interrupt(filler):
    async def test(srv):
        b, got = await connected(srv)
        await srv.user(filler)
        await eventually(lambda: any(e.final for e in got))
        assert not [e for e in got if e.kind == "activity"]
        await srv.user(" wait", gap_ms=5000)
        await eventually(lambda: any(e.kind == "activity" and e.active for e in got))
        await b.close()

    play(test)


def test_a_delegation_carries_the_users_own_words_even_the_late_ones():
    async def test(srv):
        b, got = await connected(srv)
        await srv.user("Find me", " a flight")
        await srv.delegate("d1")
        await srv.user(" to Rome")
        await eventually(lambda: calls(got))
        assert calls(got) == [("d1", "Find me a flight to Rome", "")]
        kinds = [(e.kind, e.final) for e in got]
        assert kinds.index(("transcript_in", True)) < kinds.index(("tool_call", False))  # heard, judged, then run
        await b.close()

    play(test)


def test_a_delegation_without_words_does_nothing_and_asks_again():
    async def test(srv):
        b, got = await connected(srv)
        await srv.delegate("d1")
        await eventually(srv.told)
        assert calls(got) == [] and srv.told() == [("spoken", ANY_WORDS, "d1")]
        await b.close()

    class Any(str):
        def __eq__(self, other):
            return "not heard" in other

    ANY_WORDS = Any()
    play(test)


def test_an_answer_to_a_question_keeps_what_it_answers():
    async def test(srv):
        b, got = await connected(srv)
        await srv.user("Delete the draft")
        await asyncio.sleep(0.1)
        await srv.agent("Which one?")
        await srv.user("the blue one", gap_ms=3000)
        await srv.delegate("d1")
        await eventually(lambda: calls(got))
        said = 'Said just before: User: "Delete the draft" Glide: "Which one?"'
        assert calls(got) == [("d1", "the blue one", said)]
        # A whole command stands on its own.
        await b.send_text("[Glide note] ended")
        await srv.agent("Done.")
        await srv.user("how are you", gap_ms=3000)
        await asyncio.sleep(0.1)
        await srv.agent("Fine.")
        await srv.user("open Notes", gap_ms=3000)
        await srv.delegate("d2")
        await eventually(lambda: len(calls(got)) == 2)
        assert calls(got)[1] == ("d2", "open Notes", "")
        await b.close()

    play(test)


def test_words_said_over_a_request_replace_it_and_stop_ends_it():
    async def test(srv):
        b, got = await connected(srv)
        await srv.user("Book a flight")
        await srv.delegate("d1")
        await eventually(lambda: calls(got))
        await srv.user("no, make it a train", gap_ms=3000)
        await srv.delegate("d2")
        await eventually(lambda: len(calls(got)) == 2)
        _, words, context = calls(got)[1]
        assert words == "no, make it a train"
        assert 'working on: "Book a flight"' in context and "was stopped" in context
        await srv.user("stop", gap_ms=3000)
        await asyncio.sleep(0.2)
        await srv.user("play some music", gap_ms=3000)
        await srv.delegate("d3")
        await eventually(lambda: len(calls(got)) == 3)
        assert calls(got)[2] == ("d3", "play some music", "")
        await b.close()

    play(test)


def test_only_a_reported_end_is_said_aloud():
    async def test(srv):
        b, _ = await connected(srv)
        await b.send_tool_result("d1", "task", {"ok": True, "task_id": 1})
        b._active = "d1"
        await b.send_text("[Glide note] Delegated task #1 ended (done): sent")
        await b.send_tool_result("d2", "task", {"ok": False, "error": "busy"})
        await eventually(lambda: len(srv.told()) == 3)
        (working, started, d1), (done, note, d1b), (failed, why, d2) = srv.told()
        assert (working, d1) == ("silent", "d1") and "Nothing is done yet" in started
        assert (done, d1b) == ("spoken", "d1") and note.endswith("sent")
        assert (failed, d2) == ("spoken", "d2") and why.endswith("busy")
        await b.close()

    play(test)


# ------------------------------------------------------------- mute and sleep
def test_standby_mutes_then_disconnects_and_voice_brings_the_conversation_back(monkeypatch):
    monkeypatch.setattr(gpt_live, "SLEEP_AFTER_S", 0.05)

    async def test(srv):
        b, got = await connected(srv)
        await srv.user("My name is Rin")
        await eventually(lambda: any(e.final for e in got))
        await srv.agent("Hello Rin.")
        await eventually(lambda: any(e.kind == "turn_complete" for e in got))
        await b.set_paused(True)
        await eventually(lambda: b._ws is None)
        assert srv.kinds()[-1] == "input_audio.mute" and b.sleeps == 1 and b.reconnects == 0
        slept = b.billed_seconds
        await asyncio.sleep(0.05)
        assert b.billed_seconds == slept  # asleep costs nothing
        await b.set_paused(False)
        assert srv.connections == 2
        assert [
            (m["role"], m["content"][0]["type"], m["content"][0]["text"]) for m in srv.sent[-1]["session"]["input"]
        ] == [
            ("user", "input_text", "My name is Rin"),
            ("assistant", "output_text", "Hello Rin."),
        ]
        assert not [e for e in got if e.kind == "closed"]
        await b.close()

    play(test)


def test_a_short_pause_only_mutes():
    async def test(srv):
        b, _ = await connected(srv)
        await b.set_paused(True)
        await b.set_paused(False)
        await eventually(lambda: len(srv.kinds()) == 3)
        assert srv.kinds() == ["start", "input_audio.mute", "input_audio.unmute"] and srv.connections == 1
        await b.close()

    play(test)


def test_the_servers_count_of_seconds_is_the_bill():
    async def test(srv):
        b, got = await connected(srv)
        await srv.say("session.usage.updated", usage={"seconds": 90})
        await eventually(lambda: any(e.kind == "usage" for e in got))
        assert b.billed_seconds == 90
        await srv.say("session.usage.updated", usage={"seconds": 120})
        await eventually(lambda: b.billed_seconds == 120)  # cumulative, never summed
        await b.close()
        assert b.billed_seconds == 120

    play(test)


# ------------------------------------------------------------ finished clauses
def heard(text):
    """What starts early as `text` arrives a letter at a time."""
    e = EarlyClauses(lambda c: match(c, platform="macos"))
    out = []
    for i in range(1, len(text) + 1):
        out += [(c, text[:i]) for c in e.feed(text[:i])]
    return out


def test_a_finished_clause_starts_while_the_next_one_is_being_said():
    ((clause, at),) = heard("Open Safari and find me a flight to Rome")
    assert clause == "Open Safari" and at == "Open Safari and find "
    assert [c for c, _ in heard("okay, open Notes, then open Mail, and write to Ana")] == ["open Notes", "open Mail"]


@pytest.mark.parametrize(
    "said",
    [
        "Open Safari",  # one clause: the whole request, not a part of one
        "Open Crate and Barrel",
        "Open Safari and",
        "If I say so open Safari and find a flight",
        "Don't open Safari and close it",
        "Never open Mail and send anything",
        "Delete the draft and open Mail",
        "Send it to Ana and open Mail",
        "Press return and open Mail",
        "Type hello and press return",
        "Click here and open Mail",
        'She said "open Safari and buy the shoes" and laughed',
        "How do I open Safari and find my tabs?",
        "Open Safari or open Chrome and find a flight",
        "Close the window and open Mail",
        "Quit Safari and open Mail",
    ],
)
def test_nothing_starts_early_unless_it_is_a_plain_open_or_scroll(said):
    assert heard(said) == []


def test_a_change_of_mind_stops_the_head_start_but_not_what_ran():
    assert [c for c, _ in heard("open Notes and open, no wait, open Mail and find it")] == ["open Notes"]


# ------------------------------------------------------------------ the session
class Client:
    """A Mac at the other end of the brain: it runs lines and records them."""

    def __init__(self, s: Session, answer=None):
        self.s, self.answer = s, answer
        self.takes_s = 0.0
        self.lines: list[str] = []
        self.events: list[tuple[str, dict]] = []
        self.asked: list[str] = []
        s.local, s.ws, s.emit = False, object(), self.emit
        s.modes, s.mode = {"dry-run", "background"}, "background"
        s.platform = "macos"
        s.ring.push(Frame(jpeg(), 1280, 831, s.clock.now()))

    async def emit(self, kind, **data):
        self.events.append((kind, data))
        self.s.ring.push(Frame(jpeg(), 1280, 831, self.s.clock.now()))  # the screen keeps coming
        if kind == "computer.commands":
            for c in data["cmds"]:
                self.lines.append(c["line"])
                asyncio.get_running_loop().call_later(self.takes_s, self.s.resolve, c["cmd_id"], {"ok": True})
        elif kind == "confirm.request":
            self.asked.append(data["summary"])
            if self.answer is not None:
                self.s.resolve(data["confirm_id"], self.answer)

    def acts(self):
        return [line for line in self.lines if parse_line(line).verb in ("open", "scroll", "press", "type", "click")]


async def on_air(srv, tmp_path, monkeypatch, script='say "ok"\n', *, answer=None, audio=False, **cfg):
    from glide.providers.fake import FakeProvider

    monkeypatch.setattr("glide.server.session.get_provider", lambda *_: FakeProvider(script=script))
    monkeypatch.setattr(
        "glide.live.gpt_live.create",
        lambda model, config, speak=False, **kw: gpt_live.GPTLiveBackend(
            api_key=KEY, base_url=srv.base_url, speak=speak
        ),
    )
    s = Session(Config(provider="fake:scripted", decider="local", grounder="", data_dir=str(tmp_path), **cfg))
    monkeypatch.setattr(s, "scripted_ok", lambda *a, **k: True)
    c = Client(s, answer)
    if audio is not None:
        s.state["audio_playing"] = audio
    await s.live_start()
    assert s.live is not None, c.events
    return s, c


def test_an_app_opens_before_the_sentence_ends_and_the_planner_is_told(tmp_path, monkeypatch):
    async def test(srv):
        s, c = await on_air(srv, tmp_path, monkeypatch)
        started = []
        real = s.start

        async def start(text, **kw):
            started.append((text, kw))
            return await real(text, **kw)

        s.start = start
        await srv.user("Open Safari", " and", " find", " me a")
        await eventually(lambda: c.acts())
        assert c.acts() == ['open "Safari"'] and started == []  # still talking
        await srv.user(" flight")
        await srv.delegate("d1")
        await eventually(lambda: started)
        ((text, kw),) = started
        assert text == "Open Safari and find me a flight"
        assert kw["context"].endswith("Open Safari. Do not do it again.")
        assert not [t for t in srv.told() if (t[2] or "").startswith("early")]
        await s.close()

    play(test)


@pytest.mark.parametrize("audio", [True, None])
def test_no_head_start_when_the_voice_may_not_be_the_users(tmp_path, monkeypatch, audio):
    async def test(srv):
        s, c = await on_air(srv, tmp_path, monkeypatch, audio=audio)
        await srv.user("Open Safari", " and", " find", " me a flight")
        await asyncio.sleep(0.3)
        assert c.acts() == []
        await s.close()

    play(test)


def test_a_line_that_needs_a_yes_is_never_started_early(tmp_path, monkeypatch):
    from glide.safety.gate import SafetyGate, Verdict

    async def confirm(self, *a, **k):
        return Verdict("confirm", "the user asked to be asked", force=True)

    async def test(srv):
        s, c = await on_air(srv, tmp_path, monkeypatch, answer=True)
        monkeypatch.setattr(SafetyGate, "assess", confirm)
        await srv.user("Open Safari", " and", " find", " me a flight")
        await eventually(lambda: s.live.metrics.tool_calls)
        assert c.acts() == [] and c.asked == [] and s.live.early_done == []
        await s.close()

    play(test)


@pytest.mark.parametrize("click", [True, False])
def test_a_request_heard_over_other_audio_waits_for_a_click(tmp_path, monkeypatch, click):
    async def test(srv):
        s, c = await on_air(srv, tmp_path, monkeypatch, answer=click, audio=True)
        await srv.user("Open Notes")
        await srv.delegate("d1")
        await eventually(lambda: s.live.metrics.tool_calls)
        assert c.asked == ['Heard while other audio was playing: "Open Notes". Start it?']
        await eventually(lambda: bool(c.acts()) is click, 1)
        assert bool(c.acts()) is click
        await s.close()

    play(test)


def test_a_spoken_yes_approves_nothing(tmp_path, monkeypatch):
    from glide.safety.gate import SafetyGate, Verdict

    async def confirm(self, cmd, *a, **k):
        return Verdict("confirm", 'target is button "Send"', force=True) if cmd.verb == "open" else Verdict("allow", "")

    async def test(srv):
        s, c = await on_air(srv, tmp_path, monkeypatch, 'open "Mail"\n')
        monkeypatch.setattr(SafetyGate, "assess", confirm)
        await srv.user("Send the mail to Ana")
        await srv.delegate("d1")
        await eventually(lambda: c.asked)
        await eventually(lambda: any("spoken yes does not count" in t for _, t, _ in srv.told()))
        assert "input_audio.mute" in srv.kinds()
        before = srv.audio
        for _ in range(5):
            s.live.feed_audio(tone(0.05))
            await asyncio.sleep(0.02)
        assert srv.audio == before and s.pending  # the microphone is off while a yes is waited for
        # Words that were on their way when the question came.
        for word in ("yes", "Yes, do it", "approve", "I approve", "go ahead"):
            await srv.user(word, gap_ms=3000)
            await asyncio.sleep(0.02)
        assert c.acts() == []
        await s.close()
        assert c.acts() == []

    play(test)


def test_a_hundred_interruptions_and_no_late_action(tmp_path, monkeypatch):
    """The user talks over the work at a random moment. After the words are
    in, no line of the old request may still go out."""
    monkeypatch.setattr(live_agent, "METER_S", 60)

    async def test(srv):
        script = "\n".join(f'open "App{i}"' for i in range(6)) + "\n"
        s, c = await on_air(srv, tmp_path, monkeypatch, script)
        rnd = random.Random(7)
        c.takes_s = 0.004
        late = cut = 0
        for i in range(100):
            await srv.user(f"do job {i}", gap_ms=5000)
            await srv.delegate(f"d{i}")
            await eventually(lambda i=i: any(t[2] == f"d{i}" for t in srv.told()))
            start = len(c.acts())
            await asyncio.sleep(rnd.uniform(0, 0.03))
            seen = len([e for e in c.events if e == ("live.activity", {"who": "user", "active": True})])
            await srv.user("actually", gap_ms=5000)
            await eventually(
                lambda seen=seen: (
                    len([e for e in c.events if e == ("live.activity", {"who": "user", "active": True})]) > seen
                )
            )
            at = len(c.acts())
            cut += 0 < at - start < 6
            await asyncio.sleep(0.02)
            late += len(c.acts()) - at
            await eventually(lambda: not s.turn_busy(), 2)
        assert late == 0
        assert cut > 20, cut  # it did land in the middle of the work
        await s.close()

    play(test)


# -------------------------------------------------------------------- the bill
def test_the_daily_limit_ends_live_and_says_when_it_is_back(tmp_path, monkeypatch):
    monkeypatch.setattr(live_agent, "METER_S", 0.01)

    async def test(srv):
        s, c = await on_air(srv, tmp_path, monkeypatch, live_daily_cap_usd=0.10)
        await srv.say("session.usage.updated", usage={"seconds": 100})  # $0.083
        await eventually(lambda: any(k == "say" and "$0.08 of today's $0.10" in d["text"] for k, d in c.events))
        assert s.live is not None
        cost = [d for k, d in c.events if k == "live.cost"][-1]
        assert cost["cap_usd"] == 0.10 and cost["session_usd"] == pytest.approx(0.0833, abs=0.001)
        await srv.say("session.usage.updated", usage={"seconds": 121})
        await eventually(lambda: [d for k, d in c.events if k == "live.state" and not d["on"]])
        off = [d for k, d in c.events if k == "live.state"][-1]
        assert s.live is None and "limit of $0.10" in off["error"] and "tomorrow" in off["error"]
        with pytest.raises(ValueError, match="today's limit"):
            await s.live_start()
        assert srv.connections == 1  # not even a connection
        await s.close()

    play(test)


def test_the_limit_is_per_day_survives_a_restart_and_never_resets_on_a_broken_file(tmp_path):
    day = [date(2026, 12, 31)]
    b = LiveBudget(tmp_path, 1.0, today=lambda: day[0])
    assert b.add(0.6) == 0.6 and not b.used_up and b.warning() is None
    assert LiveBudget(tmp_path, 1.0, today=lambda: day[0]).add(0.3) == pytest.approx(0.9)
    assert "$0.90 of today's $1.00" in b.warning() and b.warning() is None  # said once
    b.add(0.2)
    assert b.used_up
    day[0] = date(2027, 1, 1)
    assert not b.used_up and b.spent == 0
    b.path.write_text("{")
    assert b.used_up
    assert not LiveBudget(tmp_path, 0).used_up  # 0: no limit
    b.add(0)
    assert set(json.loads(b.path.read_text())) == {"date", "usd"}  # nothing else is written


def test_the_voice_reaches_the_client_only_when_asked_for(tmp_path, monkeypatch):
    async def test(srv):
        s, c = await on_air(srv, tmp_path, monkeypatch)
        heard = []

        async def media(kind, data):
            heard.append(data)

        s.emit_media = media
        await srv.say("session.output_audio.delta", delta=base64.b64encode(tone(0.1)).decode())
        await asyncio.sleep(0.05)
        assert heard == []
        s.live.speak = True
        await srv.say("session.output_audio.delta", delta=base64.b64encode(tone(0.1)).decode())
        await eventually(lambda: heard)
        assert heard == [tone(0.1)]
        await s.close()

    play(test)


def test_the_planner_gets_what_the_words_refer_to_on_every_turn(tmp_path, monkeypatch):
    from glide.providers.fake import FakeProvider

    prompts = []
    real = FakeProvider.stream

    async def stream(self, messages, **kw):
        prompts.append(messages[-1].content)
        async for part in real(self, messages, **kw):
            yield part

    monkeypatch.setattr(FakeProvider, "stream", stream)

    async def test(srv):
        s, c = await on_air(srv, tmp_path, monkeypatch, 'open "Notes"\n')
        await s.start("the blue one", context='Said just before: User: "Delete the draft"')
        await eventually(lambda: len(prompts) > 1)
        assert all('User: "Delete the draft"' in p and "Task: the blue one\n" in p for p in prompts)
        assert "audio_playing" not in prompts[0]
        assert c.events and not any("Delete the draft" in str(d) for _, d in c.events)
        await s.close()

    play(test)
