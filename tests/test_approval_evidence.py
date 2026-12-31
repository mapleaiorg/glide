"""A yes counts for the screen the user saw (WireGate.ask, safety/binding.py)."""

import asyncio
from types import SimpleNamespace

import pytest

from glide.commands import parse_line
from glide.elements import ElementStore, parse_table
from glide.safety.gate import Verdict
from glide.server.dispatch import WireGate


def table(seq, to, body=""):
    rows = [
        {"n": 1, "role": "AXTextField", "name": "To", "value": to, "x": 10, "y": 10, "w": 80, "h": 20},
        {"n": 2, "role": "AXTextArea", "name": "Body", "value": body, "x": 10, "y": 40, "w": 80, "h": 60},
        {"n": 3, "role": "AXButton", "name": "Send", "value": "", "x": 10, "y": 110, "w": 40, "h": 20},
    ]
    return parse_table({"table": f"t{seq}", "frame_seq": seq, "frame": [200, 200], "elements": rows})


def ask(first, *, acted=None, before=None, during=None):
    """One question about pressing Send. `before` arrives just after it was
    due, `during` while the user reads it. Returns the answer and each
    question."""
    asked = []

    async def run():
        store = ElementStore()
        store.put(first)

        async def request(key, kind, timeout, **data):
            asked.append(data["summary"])
            if during is not None and len(asked) == 1:
                store.put(during)
            return True

        async def label(text):
            pass

        s = SimpleNamespace(elements=store, target_app="Mail", cmd_id="1", request=request, label=label)
        gate = SimpleNamespace(s=s, held=set(), acted_seq=acted)
        cmd = parse_line("press #3", width=200, height=200, elements=first)
        task = asyncio.create_task(WireGate.ask(gate, cmd, Verdict("confirm", 'target is button "Send"')))
        if before is not None:
            await asyncio.sleep(0.05)
            store.put(before)
        return await asyncio.wait_for(task, 5)

    return asyncio.run(run()), asked


def test_the_agents_own_typing_landing_late_is_not_a_change():
    yes, asked = ask(table(4, "ana@example.com"), acted=4, before=table(5, "ana@example.com", "On my way"))
    assert yes and len(asked) == 1


@pytest.mark.parametrize("acted", [None, 3])
def test_a_recipient_that_changes_under_the_question_is_asked_again(acted):
    yes, asked = ask(table(4, "ana@example.com"), acted=acted, during=table(5, "eve@example.com"))
    assert yes and len(asked) == 2
    assert "Changed while you decided" in asked[1] and "eve@example.com" in asked[1]
