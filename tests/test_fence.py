"""The fence (fence.py): apps Glide never opens, reads or acts on, and the
approval that is void when what it was for changes (safety/binding.py)."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest

from glide.commands import parse_line
from glide.config import Config, load_config
from glide.decide.fake import FakeDecider
from glide.elements import parse_table
from glide.fence import DEFAULT_FENCED, Fence
from glide.safety import binding
from glide.safety.gate import SafetyGate
from glide.server.session import Session


@pytest.mark.parametrize(
    "app",
    ["1Password", "1password 7", "/Applications/1Password.app", "com.1password.1password", "Passwords", " KeePassXC "],
)
def test_password_managers_start_behind_the_fence(app):
    assert Fence().blocks(app) == f"{app} is behind your fence"


@pytest.mark.parametrize("app", ["Glide", "glider", "/Applications/Glider.app", "org.mapleai.glide", "ai.maple.glider"])
def test_no_list_lets_glide_operate_itself(app):
    assert Fence([]).blocks(app) == "Glide does not operate itself"


@pytest.mark.parametrize(
    "app", ["Safari", "Glide Practice", "https://example.com/glide", "~/code/glide", "Gliders", None, ""]
)
def test_other_apps_folders_and_pages_are_not_fenced(app):
    assert Fence().blocks(app) is None


def gate(front=None, **kw):
    g = SafetyGate(FakeDecider({"risk": 0}), live=True, **kw)
    g.front_app = front
    return g


@pytest.mark.parametrize(
    "line", ["click 10 10", 'type "x"', "press return", "scroll 5 5 0 200", "hold shift", "move 4 4"]
)
def test_nothing_acts_while_a_fenced_app_is_in_front(line):
    cmd = parse_line(line, width=100, height=100)
    v = asyncio.run(gate("com.apple.Passwords").check(cmd))
    assert v.action == "deny" and "fence" in v.reason
    # The planted bug: with the fence down the same line is not refused for it.
    assert "fence" not in asyncio.run(gate("com.apple.Passwords", fence=Fence([])).check(cmd)).reason


def test_leaving_a_fenced_app_and_letting_go_of_keys_still_work():
    for line in ('open "Safari"', "release shift", 'say "hi"', "wait 10"):
        assert asyncio.run(gate("com.apple.Passwords").check(parse_line(line, width=9, height=9))).action == "allow"
    assert asyncio.run(gate().check(parse_line('open "Bitwarden"', width=9, height=9))).action == "deny"


def test_a_project_config_may_add_to_the_fence_but_not_lower_it(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "glide.toml").write_text('fenced_apps = ["Signal"]\n')
    cfg = load_config(None, {})
    assert set(DEFAULT_FENCED) < set(cfg.fenced_apps) and "Signal" in cfg.fenced_apps


def wire(owner, **data):
    s = Session(Config())
    s.owner = owner

    async def go():
        await s.create({"modes": ["background"], "mode": "background", **data})

    asyncio.run(go())
    return s


def test_the_app_sends_the_users_list_and_any_other_client_only_adds():
    assert wire(True, fenced_apps=["Signal"]).fence.apps == ["Signal"]
    added = wire(False, fenced_apps=["Signal"]).fence
    assert added.blocks("Signal") and added.blocks("1Password")
    assert wire(False, fenced_apps=[]).fence.blocks("1Password")
    with pytest.raises(ValueError, match="behind your fence"):
        wire(False, target_app="Bitwarden")
    for bad in ("Signal", [""], [5], ["a\nb"], ["x"] * 3 + ["y" * 200]):
        with pytest.raises(ValueError):
            wire(True, fenced_apps=bad)


def test_only_a_mac_can_leave_an_app_out_of_the_brains_own_capture(monkeypatch):
    monkeypatch.setattr("glide.fence.sys.platform", "darwin")
    assert "com.apple.Passwords" in Fence().hidden(["com.example.x"]) and "1Password" not in Fence().hidden()
    monkeypatch.setattr("glide.fence.sys.platform", "win32")
    assert Fence().hidden(["com.example.x"]) == ["com.example.x"]


def table(**fields):
    els = [
        dict(n=i, role="AXTextField", title=k, value=v, x=0, y=20 * i, w=50, h=10)
        for i, (k, v) in enumerate(fields.items(), 1)
    ]
    els.append(dict(n=9, role="AXButton", title="Send", x=60, y=60, w=20, h=10))
    return parse_table(dict(table="t", frame_seq=1, frame=[100, 100], elements=els))


def test_an_approval_covers_only_what_was_on_the_screen():
    before = binding.evidence(table(To="ana@example.com", Subject="Hi"))
    assert binding.changes(before, binding.evidence(table(To="ana@example.com", Subject="Hi"))) == []
    assert binding.changes(before, binding.evidence(table(To="all@example.com", Subject="Hi"))) == [
        'To is now "all@example.com", was "ana@example.com"'
    ]
    assert binding.changes(before, binding.evidence(table(Subject="Hi"))) == ['To is gone (it was "ana@example.com")']
    assert binding.changes(None, before) == [] and binding.evidence(None) is None
    assert list(binding.recipients(before)) == ['To "ana@example.com"']


def test_a_price_that_moves_voids_the_yes_and_a_clock_does_not():
    def page(text):
        els = [dict(n=1, role="AXStaticText", value=text, x=0, y=0, w=50, h=10)]
        return binding.evidence(parse_table(dict(table="t", frame_seq=1, frame=[100, 100], elements=els)))

    assert binding.changes(page("Total $9"), page("Total $900")) == ['it is now "Total $900", was "Total $9"']
    assert binding.changes(page("12:01"), page("12:02")) == []


def test_fast_mode_asks_for_the_fast_tier_only_when_it_is_on(monkeypatch):
    from glide.providers import openai_responses

    seen = []

    class Client:
        def build_request(self, method, url, *, headers, json):
            seen.append(json)
            raise RuntimeError("offline")

    monkeypatch.setattr(openai_responses._http, "client", lambda base_url: Client())
    for fast in (False, True):
        p = openai_responses.create(
            "gpt-6-luna", SimpleNamespace(api_key=lambda v: "k", base_url=lambda v: "https://x", openai_fast=fast)
        )

        async def go(p=p):
            async for _ in p.stream([]):
                pass

        with pytest.raises(Exception, match="offline"):
            asyncio.run(go())
    assert ["service_tier" in b for b in seen] == [False, True] and seen[1]["service_tier"] == "fast"
