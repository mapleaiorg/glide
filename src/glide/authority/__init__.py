"""Consequence authority for Glide: effect classification, profile-bound
sessions and MAPLE grants (MAPLE-NEXUS-003 §4, §7).

Glide keeps three authorities apart. Observation and interaction stay on the
user's machine. Consequence, the effects a line may cause in the world, is
named (``effects.classify``), checked against the session's profile
(``session.SessionPolicy``) and, when MAPLE is configured, granted by MAPLE's
consequence authority (CAP v1) as a single-use grant bound to the exact
intent and the observed screen state. Every layer can only escalate the
gate's verdict: MAPLE can require more than the local floor, never less.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .consequence import (
        ApproverKey as ApproverKey,
        arguments as arguments,
        classify as classify,
        ConsequenceAuthority as ConsequenceAuthority,
        Effect as Effect,
        EnclaveApproverKey as EnclaveApproverKey,
        Identity as Identity,
        MapleClient as MapleClient,
        MapleError as MapleError,
        Operation as Operation,
        SessionPolicy as SessionPolicy,
        sha256_hex as sha256_hex,
        Ticket as Ticket,
    )

_NAMES = frozenset(
    {
        "ApproverKey",
        "arguments",
        "classify",
        "ConsequenceAuthority",
        "Effect",
        "EnclaveApproverKey",
        "Identity",
        "MapleClient",
        "MapleError",
        "Operation",
        "SessionPolicy",
        "sha256_hex",
        "Ticket",
    }
)


def __getattr__(name: str) -> Any:
    """Load the authority on first use. It needs the safety gate, whose rules
    take time to compile, and the brain answers the app before it loads them
    (`glide.authority.contract` alone must stay cheap to import)."""
    if name not in _NAMES:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from . import consequence

    return getattr(consequence, name)
