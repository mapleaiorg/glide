"""What an approval was for.

The user approves a line because of what is on the screen beside it: who a
message goes to, how much a purchase costs. If that changes between the
question and the yes, the yes was for something else. The gate keeps this
evidence with the question and compares it before the line runs.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any

from ..commands import element_name, element_role, quote

EDITABLE = {"AXTextField", "AXTextArea", "AXSearchField", "AXComboBox", "AXPopUpButton"}
# Text that says who or how much: an email address, a price, a long number.
WHO_OR_HOW_MUCH = re.compile(
    r"[\w.+-]+@[\w-]+\.\w+|[$\u20ac\u00a3\u00a5\u20b9]\s?\d|\d[\d.,]*\s?(?:USD|EUR|GBP|CNY|JPY)\b|\+?\d[\d ()-]{7,}\d"
)
SHOWN = 60
MAX_CHANGES = 3


def evidence(table: Any, target: dict | None = None) -> dict[str, str] | None:
    """Named fields, prices and addresses on the screen, and the control the
    line lands on. None without an element table: there is nothing to compare."""
    if table is None:
        return None
    out: dict[str, str] = {}
    for el in table.elements.values():
        name, value = element_name(el), el.get("value") or ""
        if el["role"] in EDITABLE:
            out[f"{name or element_role(el)}"] = value
        elif WHO_OR_HOW_MUCH.search(value or name):
            out[f"text at {el['x']},{el['y']}"] = value or name
        if el.get("dialog"):
            out["dialog"] = el["dialog"]
    if target is not None:
        out["target"] = f"{element_role(target)} {quote(element_name(target))}"
    return out


def changes(before: dict[str, str] | None, after: dict[str, str] | None) -> list[str]:
    """What is different now, in plain words, most telling first."""
    if before is None or after is None or before == after:
        return []
    out = []
    for name in [*before, *(k for k in after if k not in before)]:
        was, now = before.get(name), after.get(name)
        if was == now:
            continue
        shown = "it" if name.startswith("text at") else name
        if now is None:
            out.append(f"{shown} is gone (it was {quote(was[:SHOWN])})" if was else f"{shown} is gone")
        else:
            out.append(f"{shown} is now {quote(now[:SHOWN])}" + (f", was {quote(was[:SHOWN])}" if was else ""))
    return out[:MAX_CHANGES]


def recipients(before: dict[str, str] | None) -> Iterable[str]:
    """The addresses and amounts to show beside the question itself."""
    for name, value in (before or {}).items():
        if name not in ("target", "dialog") and value and WHO_OR_HOW_MUCH.search(value):
            yield quote(value[:SHOWN]) if name.startswith("text at") else f"{name} {quote(value[:SHOWN])}"
