"""Glide has no way to turn confirmations off. Upstream's gate lets most asks
through with `confirmations=False`; here the argument changes no verdict. The
upstream tests that still read the difference use the `forced_asks_only`
fixture (tests/conftest.py), which exists only in the tests."""

from __future__ import annotations

import asyncio
import inspect

import pytest

import glide.safety.gate as gate_module
from brain_host import as_brain_host
from glide.commands import parse_line
from glide.decide.fake import FakeDecider
from glide.safety.gate import GATE_FLOOR, SafetyGate

PLATFORMS = ["macos", "windows", "linux"]
LINES = ["press return", "press cmd+delete", "press cmd+q", "press alt+f4", "scroll 10 10 0 100"]


def _verdict(monkeypatch, platform: str, line: str, confirmations: bool, confirm=None, **kw):
    as_brain_host(monkeypatch, platform)
    g = SafetyGate(
        FakeDecider({"risk": 4}), live=True, confirmations=confirmations, confirm=confirm, platform=platform, **kw
    )
    return asyncio.run(g.check(parse_line(line), None, "tidy up"))


@pytest.mark.parametrize("profile", ["", GATE_FLOOR])
@pytest.mark.parametrize("platform", PLATFORMS)
@pytest.mark.parametrize("line", LINES)
def test_a_gate_built_with_confirmations_off_still_asks(monkeypatch, platform, line, profile):
    kw = {"profile": profile} if profile else {}
    asked = []

    async def confirm(cmd, verdict):
        asked.append(cmd.as_written)
        return False

    on = _verdict(monkeypatch, platform, line, True, confirm, **kw)
    seen, asked[:] = list(asked), []
    off = _verdict(monkeypatch, platform, line, False, confirm, **kw)
    assert (off.action, asked) == (on.action, seen)


@pytest.mark.parametrize("platform", PLATFORMS)
def test_nobody_to_ask_means_no(monkeypatch, platform):
    assert (
        _verdict(monkeypatch, platform, "press cmd+q" if platform == "macos" else "press alt+f4", False).action
        == "deny"
    )


def test_the_gate_has_no_path_that_allows_because_confirmations_are_off():
    assert "(confirmations off)" not in inspect.getsource(gate_module)
