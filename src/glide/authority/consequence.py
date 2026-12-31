"""The consequence authority: classify an effect, check the session's profile,
and settle MAPLE grants. The package docstring has the design."""

from __future__ import annotations

import asyncio
import hashlib
import time
from collections.abc import Callable
import uuid
from dataclasses import dataclass, field
from typing import Any

from ..commands import Command
from ..safety.gate import Verdict
from .effects import Effect, classify
from .maple import ApproverKey, EnclaveApproverKey, MapleClient, MapleError, approval_message, canonical_json
from .session import SessionPolicy, escalate

__all__ = [
    "ApproverKey",
    "ConsequenceAuthority",
    "EnclaveApproverKey",
    "Effect",
    "Identity",
    "MapleClient",
    "MapleError",
    "SessionPolicy",
    "classify",
]


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class Identity:
    tenant: str
    principal: str
    agent: str
    session: str
    # MAPLE's binding of this session to a live Hermon Infra credential.
    # Identity-bound tenants refuse intents without it (MAPLE-NEXUS-004 §3).
    binding: str | None = None

    def fields(self) -> dict[str, str]:
        return {k: v for k, v in self.__dict__.items() if v is not None}


@dataclass(frozen=True)
class Operation:
    """An internal adapter request. No wire parser accepts this type."""

    effect: Effect
    arguments: bytes


def arguments(subject: Command | Operation) -> str:
    if isinstance(subject, Operation):
        return sha256_hex(subject.arguments)
    return sha256_hex(canonical_json({"verb": subject.verb, "args": subject.args, "raw": subject.raw}))


@dataclass
class Ticket:
    effect: Effect
    intent: dict[str, Any]
    intent_digest: str = ""
    challenge: str | None = None
    standing_secs: int = 0
    grant: dict[str, Any] | None = None
    redeemed: bool = False
    dispatched: bool = False


@dataclass
class ConsequenceAuthority:
    policy: SessionPolicy = field(default_factory=SessionPolicy)
    maple: MapleClient | None = None
    identity: Identity | None = None
    approver: ApproverKey | EnclaveApproverKey | None = None
    state: str = ""
    current_state: Callable[[], str] | None = None
    records: list[dict[str, Any]] = field(default_factory=list)
    tickets: dict[int, Ticket] = field(default_factory=dict)

    def observe(self, frame: Any) -> None:
        """The observed state the next decisions rest on: a digest of the
        frame the model saw. Never the frame itself."""
        jpeg = getattr(frame, "jpeg", None)
        self.state = sha256_hex(bytes(jpeg)) if isinstance(jpeg, (bytes, bytearray)) and jpeg else ""

    def _note(self, event: str, **kw: Any) -> None:
        del self.records[:-255]
        self.records.append({"event": event, **kw})

    async def _call(self, request: dict[str, Any]) -> dict[str, Any]:
        assert self.maple is not None
        return await asyncio.to_thread(self.maple.call, request)

    async def before(self, cmd: Command | Operation, v: Verdict, live: bool) -> Verdict:
        """Before the user is asked: profile policy, then MAPLE's decision."""
        effect = cmd.effect if isinstance(cmd, Operation) else classify(cmd, v)
        v = self.policy.apply(effect, v)
        if effect is None or v.action == "deny" or not live:
            return v
        if self.maple is None and self.identity is None:
            return v
        if self.maple is None or self.identity is None:
            return escalate(v, "deny", "MAPLE identity or authority unavailable")
        if not self.state or id(cmd) in self.tickets:
            return escalate(v, "deny", "unobserved state or outstanding grant")
        digest = arguments(cmd)
        intent = {
            "request_id": uuid.uuid4().hex,
            **self.identity.fields(),
            "profile": self.policy.profile_id,
            "capability": effect.capability,
            "target": effect.target if isinstance(cmd, Operation) else f"{cmd.verb}:{digest}",
            "args_digest": digest,
            "pre_state_digest": self.state,
        }
        ticket = Ticket(effect, intent)
        try:
            r = await self._call({"op": "intend", "intent": intent})
        except MapleError as exc:
            self._note("unavailable", capability=effect.capability, error=str(exc))
            return escalate(v, "deny", f"MAPLE could not authorize {effect.capability}: {exc}")
        ticket.intent_digest = r.get("intent_digest", "")
        if (
            not isinstance(ticket.intent_digest, str)
            or len(ticket.intent_digest) != 64
            or not set(ticket.intent_digest) <= set("0123456789abcdef")
        ):
            return escalate(v, "deny", "missing MAPLE intent digest")
        decision = r.get("decision")
        self._note("decision", capability=effect.capability, decision=decision, reason=r.get("reason"))
        if decision == "grant" and isinstance(r.get("grant"), dict):
            ticket.grant = r["grant"]
        elif decision == "approval_required" and isinstance(r.get("challenge"), str):
            ticket.challenge = r["challenge"]
            if not ticket.challenge or r.get("standing_secs", 0) != 0:
                return escalate(v, "deny", "Glide requires a fresh MAPLE challenge")
            v = escalate(v, "confirm", f"MAPLE requires your approval for {effect.capability}", note=True)
        else:
            return escalate(v, "deny", f"MAPLE denied {effect.capability}: {r.get('reason', 'no reason')}")
        self.tickets[id(cmd)] = ticket
        return v

    def check(self, cmd: Command | Operation) -> None:
        """Recheck after human input, signing and the final asynchronous hop."""
        ticket = self.tickets.get(id(cmd))
        if ticket is None:
            return
        current = self.current_state() if self.current_state else self.state
        if (
            not current
            or current != ticket.intent["pre_state_digest"]
            or arguments(cmd) != ticket.intent["args_digest"]
        ):
            raise MapleError("observed state changed or arguments changed")
        if ticket.grant is not None:
            g = ticket.grant
            if not isinstance(g, dict) or not isinstance(g.get("grant_id"), str) or not g["grant_id"]:
                raise MapleError("invalid grant")
            if type(g.get("expires_at")) is not int or time.time() >= g["expires_at"]:
                raise MapleError("expired grant")
            if g.get("intent_digest") != ticket.intent_digest or any(
                g.get(k) != ticket.intent[k] for k in ("tenant", "principal", "agent", "capability", "target")
            ):
                raise MapleError("grant for a different intent")

    def begin_dispatch(self, cmd: Command | Operation) -> None:
        """Consume the local permission synchronously immediately before execution.

        check() is also used during approval, when no grant may exist yet.
        Only this stricter boundary can transition a ticket to dispatched.
        """
        ticket = self.tickets.get(id(cmd))
        if ticket is None and isinstance(cmd, Command):
            if self.maple is None and self.identity is None:
                return  # Local profile, no managed transport.
            if cmd.verb == "release" or classify(cmd, Verdict("allow")) is None:
                return  # In particular, never prevent emergency key release.
        if not self.maple or not self.identity or not ticket or not ticket.redeemed or not ticket.grant:
            raise MapleError("missing redeemed grant")
        if ticket.dispatched:
            raise MapleError("replayed dispatch")
        if (
            any(ticket.intent.get(k) != v for k, v in self.identity.fields().items())
            or ticket.intent.get("binding") != self.identity.binding
            or ticket.intent.get("profile") != self.policy.profile_id
        ):
            raise MapleError("dispatch identity changed")
        self.check(cmd)
        ticket.dispatched = True

    async def settle(self, cmd: Command | Operation, v: Verdict) -> Verdict:
        """After the user answered: approve with the user's key, then redeem
        the grant at the consequence boundary, right before the line runs."""
        ticket = self.tickets.get(id(cmd))
        if ticket is None:
            return v
        if v.action != "allow":
            self.tickets.pop(id(cmd), None)
            self._note("abandoned", capability=ticket.effect.capability)
            return v
        cap = ticket.effect.capability
        try:
            self.check(cmd)
            if ticket.grant is None:
                if not v.reason.endswith("(confirmed by user)") or self.approver is None:
                    raise MapleError("approval needs the user's own yes and an enrolled approver key")
                pre = ticket.intent["pre_state_digest"]
                sig = await asyncio.to_thread(
                    self.approver.sign,
                    approval_message(ticket.intent_digest, ticket.challenge or "", pre, ticket.standing_secs),
                )
                r = await self._call(
                    {
                        "op": "approve",
                        "challenge": ticket.challenge,
                        "approver_key": self.approver.public_hex,
                        "pre_state_digest": pre,
                        "signature": sig,
                    }
                )
                ticket.grant = r["grant"]
                self._note("approved", capability=cap)
            self.check(cmd)
            redeemed = await self._call(
                {
                    "op": "redeem",
                    "grant_id": ticket.grant["grant_id"],
                    "intent_digest": ticket.intent_digest,
                    "pre_state_digest": self.state,
                }
            )
            if redeemed.get("grant_id") != ticket.grant["grant_id"]:
                raise MapleError("redemption mismatch")
            ticket.redeemed = True
            self.check(cmd)
        except (MapleError, KeyError, TypeError) as exc:
            if ticket.redeemed:
                await self.after(cmd, "stopped after redemption")
            self.tickets.pop(id(cmd), None)
            self._note("refused", capability=cap, error=str(exc))
            return Verdict("deny", f"{v.reason}; MAPLE refused {cap}: {exc}", v.risk, v.decision_ms, v.backend)
        self._note("redeemed", capability=cap, grant_id=ticket.grant["grant_id"])
        return Verdict(
            "allow",
            f"{v.reason} (MAPLE grant {ticket.grant['grant_id'][:8]})",
            v.risk,
            v.decision_ms,
            v.backend,
            fast=v.fast,
        )

    async def after(
        self, cmd: Command | Operation, error: str | None, *, verified: bool = False
    ) -> dict[str, Any] | None:
        """Report what happened. The effect already happened (or not), so a
        failure here is recorded, never raised."""
        ticket = self.tickets.pop(id(cmd), None)
        if ticket is None or not ticket.redeemed or ticket.grant is None:
            return None
        outcome = "done" if error is None else ("interrupted" if "stop" in error.lower() else "failed")
        try:
            r = await self._call(
                {
                    "op": "report",
                    "grant_id": ticket.grant["grant_id"],
                    "outcome": outcome,
                    "post_state_digest": self.state,
                    "verified": verified and error is None,
                    "detail": "" if error is None else "local operation failed",
                }
            )
        except MapleError as exc:
            self._note("report_failed", capability=ticket.effect.capability, error=str(exc))
            return None
        receipt = r.get("receipt")
        if not isinstance(receipt, dict):
            self._note("report_failed", capability=ticket.effect.capability)
            return None
        self._note("receipt", capability=ticket.effect.capability, outcome=outcome, seq=(receipt or {}).get("seq"))
        return receipt
