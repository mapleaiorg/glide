"""Glide Profiles: versioned declarations that customise Glide for a domain.

A profile names the experience, knowledge packs, capabilities, policies,
models and evaluation one deployment of Glide uses (docs/profiles/GLIDE-PROFILES.md).
It declares; it is never trusted authority:

- Every profile is deny-by-default (`authority.denyByDefault = true`).
- A profile can add confirmations and denials. It can never remove the
  safety floor (SAFETY_FLOOR): sending, deleting, paying, entering
  credentials, quitting apps and closing windows always ask.
- Unknown fields are rejected, so a field that would switch something off
  cannot be smuggled in under a new name.

Preview status: this module validates and explains profiles, and verifies
detached Ed25519 signatures against a key the caller trusts.
`glide run --profile` loads one into a session through
`glide.authority.session.SessionPolicy` (roadmap phase 4).

Profiles are TOML (`*.glide.toml`, the same format as Glide's config) or JSON
(`*.glide.json`); both map to the same JSON Schema
(`glide-profile.v0alpha1.schema.json`).
"""

from __future__ import annotations

import base64
import binascii
import json
import os
import tomllib
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

API_VERSION = "mapleai.org/glide/v0alpha1"
KIND = "GlideProfile"
SCHEMA_FILE = "glide-profile.v0alpha1.schema.json"

# Effects that always ask the user, whatever a profile says. Mirrors the
# safety gate's confirmations that no setting removes.
SAFETY_FLOOR: tuple[str, ...] = (
    "app.quit",
    "credential.enter",
    "data.delete",
    "external.send",
    "payment.submit",
    "window.close",
)

# Provider vendors that run on this machine (local-only policy).
LOCAL_VENDORS = frozenset(
    {"hermon", "hermon-native", "ollama", "lmstudio", "vllm", "fake", "local", "nemotron", "whisper-local"}
)
HERMON_VENDORS = frozenset({"hermon", "hermon-infra"})


class ProfileError(Exception):
    """A profile file that cannot be read or parsed."""


@dataclass
class Report:
    """The outcome of validating one profile."""

    path: str
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    signature: str = "unsigned"  # unsigned | verified | untrusted | invalid
    profile: dict[str, Any] | None = None

    @property
    def ok(self) -> bool:
        return not self.errors and self.signature != "invalid"

    def as_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "path": self.path,
            "ok": self.ok,
            "errors": self.errors,
            "warnings": self.warnings,
            "signature": self.signature,
        }
        if self.profile is not None and not self.errors:
            out["effective"] = effective_policy(self.profile)
        return out


@lru_cache(maxsize=1)
def schema() -> dict[str, Any]:
    return json.loads((Path(__file__).with_name(SCHEMA_FILE)).read_text(encoding="utf-8"))


def load(path: str | os.PathLike[str]) -> dict[str, Any]:
    """Parse a TOML or JSON profile. Raises ProfileError."""
    p = Path(path)
    try:
        raw = p.read_bytes()
    except OSError as exc:
        raise ProfileError(f"{p}: cannot read ({exc.strerror or exc})") from None
    if len(raw) > 256 * 1024:
        raise ProfileError(f"{p}: larger than 256 KB")
    try:
        if p.suffix == ".json":
            doc = json.loads(raw.decode("utf-8"))
        else:
            doc = tomllib.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:  # TOMLDecodeError and JSONDecodeError are ValueErrors
        raise ProfileError(f"{p}: not valid {'JSON' if p.suffix == '.json' else 'TOML'}: {exc}") from None
    if not isinstance(doc, dict):
        raise ProfileError(f"{p}: the top level must be a table")
    return doc


def _schema_errors(doc: dict[str, Any]) -> list[str]:
    from jsonschema import Draft202012Validator

    v = Draft202012Validator(schema())
    out = []
    for e in sorted(v.iter_errors(doc), key=lambda e: [str(x) for x in e.absolute_path]):
        where = ".".join(str(x) for x in e.absolute_path) or "(top level)"
        out.append(f"{where}: {e.message}")
    return out


def _vendor(spec: str) -> str:
    return spec.split(":", 1)[0]


def check(doc: dict[str, Any]) -> tuple[list[str], list[str]]:
    """(errors, warnings) for a parsed profile: the schema, then the rules a
    schema cannot say."""
    errors = _schema_errors(doc)
    if errors:
        return errors, []
    warnings: list[str] = []
    caps = doc.get("capabilities", {})
    required = set(caps.get("required", []))
    optional = set(caps.get("optional", []))
    auth = doc["authority"]
    deny = set(auth.get("deny", []))
    for c in sorted(required & optional):
        errors.append(f"capabilities: {c} is both required and optional")
    for c in sorted(deny & (required | optional)):
        errors.append(f"authority.deny: {c} is denied and also listed as a capability")
    intel = doc.get("intelligence", {})
    policy = intel.get("providerPolicy", "any")
    specs = list(intel.get("preferredModels", [])) + ([intel["decider"]] if "decider" in intel else [])
    obs = doc.get("observation", {})
    if policy == "local-only":
        for s in specs:
            if _vendor(s) not in LOCAL_VENDORS:
                errors.append(f"intelligence: {s} is not a model on this machine, and providerPolicy is local-only")
        if obs.get("remoteFrames") is True:
            errors.append("observation.remoteFrames: true contradicts providerPolicy local-only")
    if policy == "hermon-only":
        for s in specs:
            if _vendor(s) not in HERMON_VENDORS:
                errors.append(f"intelligence: {s} is not a Hermon provider, and providerPolicy is hermon-only")
    if policy in ("hermon-only", "hermon-preferred"):
        warnings.append("intelligence: phase 3 supports local Hermon Qwen3 text only and requires a configured SDK")
    if obs.get("remoteFrames") is False and policy == "any":
        warnings.append("observation.remoteFrames is false: only models on this machine can see the screen")
    packs = [p["id"] for p in intel.get("knowledgePacks", [])]
    for dup in sorted({p for p in packs if packs.count(p) > 1}):
        errors.append(f"intelligence.knowledgePacks: {dup} is listed more than once")
    if packs:
        warnings.append("intelligence.knowledgePacks: Hermon Knowledge Packs are resolved from roadmap phase 3")
    if obs.get("capture") == "app" and not obs.get("targetApps"):
        errors.append("observation: capture 'app' (Private mode) needs at least one targetApps entry")
    for app in sorted(set(obs.get("targetApps", [])) & set(obs.get("excludeApps", []))):
        errors.append(f"observation: {app} is both a target and excluded")
    ex = doc.get("execution", {})
    modes = ex.get("allowedModes")
    if modes is not None and ex.get("defaultMode") and ex["defaultMode"] not in modes:
        errors.append(f"execution.defaultMode: {ex['defaultMode']} is not in allowedModes")
    if "drive" in (modes or []) or ex.get("defaultMode") == "drive":
        warnings.append("execution: Drive mode still needs the user's own 'Allow Drive mode' setting")
    if ex.get("missionPath") in ("consequential", "always"):
        warnings.append("execution.missionPath: the MAPLE mission path arrives in roadmap phase 5")
    confirm = set(auth.get("confirmationRequired", []))
    redundant = sorted(confirm & set(SAFETY_FLOOR))
    if redundant:
        warnings.append("authority.confirmationRequired: " + ", ".join(redundant) + " always ask (safety floor)")
    return errors, warnings


def effective_policy(doc: dict[str, Any]) -> dict[str, Any]:
    """What a valid profile means once Glide's own floor is applied."""
    auth = doc.get("authority", {})
    caps = doc.get("capabilities", {})
    intel = doc.get("intelligence", {})
    obs = doc.get("observation", {})
    ex = doc.get("execution", {})
    return {
        "id": doc["metadata"]["id"],
        "version": doc["metadata"]["version"],
        "publisher": doc["metadata"]["publisher"],
        "displayName": doc.get("experience", {}).get("displayName", doc["metadata"]["id"]),
        "capabilities": sorted(set(caps.get("required", [])) | set(caps.get("optional", []))),
        "denied": sorted(auth.get("deny", [])),
        "alwaysConfirm": sorted(set(SAFETY_FLOOR) | set(auth.get("confirmationRequired", []))),
        "providerPolicy": intel.get("providerPolicy", "any"),
        "knowledgePacks": [f"{p['id']}@{p['version']}" for p in intel.get("knowledgePacks", [])],
        "capture": obs.get("capture", "screen"),
        "remoteFrames": obs.get("remoteFrames", intel.get("providerPolicy") != "local-only"),
        "allowedModes": ex.get("allowedModes", ["dry-run", "background", "drive", "guide"]),
        "dryRunFirst": ex.get("dryRunFirst", False),
        "missionPath": ex.get("missionPath", "never"),
    }


def canonical_bytes(doc: dict[str, Any]) -> bytes:
    """The bytes a signature covers: the parsed profile as sorted, compact
    UTF-8 JSON. TOML and JSON spellings of one profile sign the same."""
    return json.dumps(doc, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _b64(text: str, what: str, size: int) -> bytes:
    try:
        raw = base64.b64decode(text.strip(), validate=True)
    except (binascii.Error, ValueError):
        raise ProfileError(f"{what} is not base64") from None
    if len(raw) != size:
        raise ProfileError(f"{what} must be {size} bytes")
    return raw


def signature_path(path: str | os.PathLike[str]) -> Path:
    return Path(str(path) + ".sig")


def sign(doc: dict[str, Any], private_key_b64: str, key_id: str) -> dict[str, str]:
    """A detached signature record for `doc` (publisher tooling and tests)."""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    key = Ed25519PrivateKey.from_private_bytes(_b64(private_key_b64, "private key", 32))
    sig = key.sign(canonical_bytes(doc))
    return {"algorithm": "ed25519", "keyId": key_id, "value": base64.b64encode(sig).decode()}


def verify(doc: dict[str, Any], record: dict[str, Any], trusted: dict[str, str]) -> str:
    """'verified', 'untrusted' (key not in `trusted`) or 'invalid'.
    `trusted` maps key ids to base64 Ed25519 public keys."""
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    if not isinstance(record, dict) or record.get("algorithm") != "ed25519":
        return "invalid"
    pub = trusted.get(str(record.get("keyId", "")))
    if pub is None:
        return "untrusted"
    try:
        key = Ed25519PublicKey.from_public_bytes(_b64(pub, "public key", 32))
        key.verify(_b64(str(record.get("value", "")), "signature", 64), canonical_bytes(doc))
    except (InvalidSignature, ProfileError):
        return "invalid"
    return "verified"


def new_keypair() -> tuple[str, str]:
    """(private, public) Ed25519 keys as base64."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    k = Ed25519PrivateKey.generate()
    priv = k.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption())
    pub = k.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return base64.b64encode(priv).decode(), base64.b64encode(pub).decode()


def validate_file(path: str | os.PathLike[str], trusted: dict[str, str] | None = None) -> Report:
    """Load, check and (with trusted keys) verify one profile file."""
    rep = Report(path=str(path))
    try:
        doc = load(path)
    except ProfileError as exc:
        rep.errors.append(str(exc))
        return rep
    rep.profile = doc
    rep.errors, rep.warnings = check(doc)
    sig = signature_path(path)
    if sig.is_file():
        try:
            record = json.loads(sig.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            rep.signature = "invalid"
            return rep
        rep.signature = verify(doc, record, trusted or {})
    return rep


def add_parser(sub) -> None:
    p = sub.add_parser("profile", help="Glide Profiles (preview): validate, explain and sign profile files")
    psub = p.add_subparsers(dest="profile_cmd", required=True)
    v = psub.add_parser("validate", help="check profiles against the schema and the safety floor")
    v.add_argument("paths", nargs="+", metavar="PROFILE")
    v.add_argument(
        "--trusted-key", action="append", default=[], metavar="ID=BASE64", help="a publisher key to verify .sig files"
    )
    v.add_argument("--json", action="store_true", help="one JSON object per profile")
    v.set_defaults(func=cmd_profile)
    s = psub.add_parser("show", help="print what a profile means once Glide's safety floor is applied")
    s.add_argument("path", metavar="PROFILE")
    s.set_defaults(func=cmd_profile)
    k = psub.add_parser("keygen", help="make an Ed25519 publisher key pair (private key file is created 0600)")
    k.add_argument("--out", required=True, metavar="FILE", help="where to write the private key")
    k.set_defaults(func=cmd_profile)
    g = psub.add_parser("sign", help="write PROFILE.sig, a detached Ed25519 signature")
    g.add_argument("path", metavar="PROFILE")
    g.add_argument("--key", required=True, metavar="FILE", help="private key file from `glide profile keygen`")
    g.add_argument("--key-id", required=True, metavar="ID")
    g.set_defaults(func=cmd_profile)


def _trusted(items: list[str]) -> dict[str, str]:
    out = {}
    for item in items:
        kid, sep, key = item.partition("=")
        if not sep or not kid or not key:
            raise ProfileError(f"--trusted-key wants ID=BASE64, got {item!r}")
        out[kid] = key
    return out


def cmd_profile(args) -> int:
    import sys

    try:
        if args.profile_cmd == "validate":
            trusted = _trusted(args.trusted_key)
            bad = 0
            for path in args.paths:
                rep = validate_file(path, trusted)
                bad += not rep.ok
                if args.json:
                    print(json.dumps(rep.as_dict(), ensure_ascii=False))
                    continue
                print(f"{'ok' if rep.ok else 'FAIL'}  {path}  (signature: {rep.signature})")
                for e in rep.errors:
                    print(f"  error: {e}")
                for w in rep.warnings:
                    print(f"  note: {w}")
            return 1 if bad else 0
        if args.profile_cmd == "show":
            rep = validate_file(args.path)
            if rep.errors or rep.profile is None:
                for e in rep.errors:
                    print(f"error: {e}", file=sys.stderr)
                return 1
            print(json.dumps(effective_policy(rep.profile), indent=2, ensure_ascii=False))
            return 0
        if args.profile_cmd == "keygen":
            priv, pub = new_keypair()
            fd = os.open(args.out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w") as fh:
                fh.write(priv + "\n")
            print(pub)
            return 0
        if args.profile_cmd == "sign":
            rep = validate_file(args.path)
            if rep.errors or rep.profile is None:
                for e in rep.errors:
                    print(f"error: {e}", file=sys.stderr)
                print("error: only a valid profile can be signed", file=sys.stderr)
                return 1
            record = sign(rep.profile, Path(args.key).read_text(encoding="utf-8"), args.key_id)
            signature_path(args.path).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
            print(signature_path(args.path))
            return 0
    except (ProfileError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 2
