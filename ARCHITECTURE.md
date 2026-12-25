# MapleAI Glide architecture

## Live session continuity

[Interruption and verification](docs/architecture/live-continuity.md) describes
how a Live call loses authority, which observations can support a check and
how to replay the concurrency tests. The session timeline is local to the
brain. The desktop wire contract is unchanged.

## GLIDE-NEXUS-002 · Operation admission

[GLA-016](docs/architecture/GLA-016.md) describes operation.v1 negotiation,
managed desktop restrictions and single-use Mac document binding. The
[mission experiment](integrations/maple-runtime/MISSIONS.md) uses the MAPLE
reference supervisor and its signed WorldLine evidence for local reservations.
Only a separate CAP path may change the synthetic receiving bin. Neither
fixture provides permission to inject desktop input.

## Experimental path in GLIDE-NEXUS-001

The [GLA series](docs/architecture/README.md) and [decision record](docs/architecture/ADR-001.md)
describe the source preview. The receiving desk does not extend the desktop command schema.
The desktop brain now projects authorized observations into a bounded world.
The inventory demo has its own local proposal schema and shares the gate's
human review and CAP path. It cannot call an OS executor.

```text
typed receipt → bounded grammar → qualified HKP → Hermon proposal → preview
    → SafetyGate.review → MAPLE CAP → SQLite effect → read-only check
    → compare receipt with verified ledger and witness checkpoints
```

The receiving desk stops at one synthetic CAP effect. General teaching and
production native adapters remain open.

This document describes Glide as it runs today, the architecture it is growing
into, and the rules that keep the two connected. It is written for engineers
and for AI coding agents working in this repository (see also
[AGENTS.md](AGENTS.md)).

Status words used below: **Shipping** (in this tree and tested), **Preview**
(in this tree, not yet wired into the runtime), **Planned** (designed here, not
built).

---

## 1. What Glide is responsible for

Glide observes and operates computer applications through authorised
interaction. It owns:

- **Perception**: screen frames, audio, accessibility trees, the focused app.
- **Interaction**: voice, text, the on-screen companion, confirmations, stop.
- **Execution**: accessibility actions, background input, real mouse and
  keyboard, opening apps, links and files.
- **The local safety floor**: the rules no model, profile or remote service can
  switch off.

Glide does **not** own: neural inference (Hermon Engine), knowledge semantics
(Hermon Knowledge), mission planning and scheduling (MAPLE Runtime and
Harness), organisation-wide policy (Maple Guard) or long-term provenance
(WorldLine). It integrates with those when they are present and works without
them when they are not. See
[docs/ecosystem/MAPLEAI-HERMON-INTEGRATION.md](docs/ecosystem/MAPLEAI-HERMON-INTEGRATION.md).

---

## 2. Today: one brain, one client per OS (Shipping)

```mermaid
flowchart LR
    subgraph Client["Client (per OS)"]
        CAP[Capture<br/>change-gated frames]
        MIC[Push to talk / Live audio]
        AX[Accessibility reader]
        EXE[Executor<br/>AX actions · background input · drive]
        UI[Companion overlay<br/>confirm pill · Esc twice]
    end
    subgraph Brain["Brain (Python, local)"]
        STT[Speech to text]
        INST[Instant commands<br/>no model]
        PLAN[Planner model<br/>one command per line]
        DEC[Decision model<br/>for me? done? risky?]
        GATE[Safety gate<br/>deny rules · risk · confirmation]
        TASKS[Task store<br/>SQLite]
        MCP[MCP server]
    end
    CAP -- frames --> PLAN
    MIC -- audio --> STT --> INST --> GATE
    STT --> PLAN
    AX -- element tables --> PLAN
    PLAN -- each line as written --> GATE
    DEC --> GATE
    GATE -- approved lines --> EXE
    EXE -- observed results --> PLAN
    UI -. stop / take over .-> EXE
    MCP --> PLAN
    MCP --> GATE
```

- **The protocol** is one WebSocket per session at
  `ws://127.0.0.1:8765/v1/session`, specified as JSON Schema in
  [protocol/glide-protocol.v1.json](protocol/glide-protocol.v1.json) and checked
  against the Python brain, the Swift client and both Rust crates by tests.
- **The brain** (`src/glide`) plans, decides and gates. It runs on the user's
  machine. Provider adapters are thin HTTP clients with no vendor SDKs.
- **Clients** capture, read accessibility and act: the macOS app in Swift
  (`app/`), Windows and Linux in Rust (`clients/windows`, `clients/linux`), with
  shared Rust session, safety and privacy code in `clients/core`.
- **The Rust brain** (`clients/brain/*`) is being ported one part at a time:
  the deny and key-combination rules (`gate`), the command grammar and draw
  lines (`lines`), and Python string and regex compatibility (`pycompat`).
  The [native runtime](docs/rust-runtime.md) connects these crates to the
  Python process and handles stream retries, spoken target selection and
  instant actions. A standalone reviewer exposes the same static checkpoints
  to agents without opening a desktop session or authorizing input.
  Parity tests run the same generated cases through both implementations.

### Module map

| Concern | Python brain | macOS client | Windows / Linux clients |
|---|---|---|---|
| Capture | `capture/` (gate, ring, displays) | `GlideClient/Capture.swift`, `FrameGate.swift` | `windows/src/win/capture.rs`, `linux/src/portal*.rs`, `x11.rs` |
| Voice | `audio/` (VAD, STT, on-device speech) | `GlideClient/Audio.swift`, `OnDeviceSpeech.swift` | via the brain |
| Accessibility | `elements.py`, `act/ax.py` | `GlideClient/AX.swift`, `Elements.swift` | `windows` UIA, `linux/src/atspi_dbus.rs` |
| Planning | `brain/` (loop, prompt, stream guard) | – | – |
| Decisions | `decide/` | – | – |
| Models | `providers/` | – | – |
| Live mode | `live/` | `GlideClient/LiveSupport.swift` | – |
| Safety | `safety/` (gate, kill switch, egress, acting lock) | `InputTap.swift`, `SecureFieldMask.swift` | `core` safety, `brain/gate` |
| Execution | `act/` | `GlideClient/Executor.swift`, `InjectedInput.swift` | `windows` / `linux` backends |
| Sessions | `server/` | `GlideClient/ClientSession.swift` | `core/src/runner.rs` |
| Agents | `mcp/` | – | – |
| Profiles | `profiles/` (Preview) | – | – |

---

## 3. Target: the MapleAI loop (Planned, grown incrementally)

```mermaid
flowchart TD
    U["Human<br/>voice · text · gesture"] --> G["MapleAI Glide<br/>interaction runtime"]
    G --> P["Glide perception<br/>screen · audio · accessibility"]
    P --> H["Hermon Intelligence<br/>Engine · Knowledge · models"]
    K["Glide Profiles<br/>knowledge packs · capabilities · policy"] --> H
    K --> M
    H --> C["Hermon Knowledge Compiler<br/>HKO · KIR · HKP"]
    C --> M["MAPLE mission runtime<br/>MIR · Harness · IABI"]
    M --> A["Maple Guard and Resonance<br/>authority · policy · approval"]
    A --> X["Glide execution<br/>native API · semantic adapter · AX · vision · coordinates"]
    X --> D["Applications<br/>web · documents · CAD · enterprise"]
    X --> S["WorldLine<br/>revision · evidence · recovery"]
    S --> V["Verification<br/>outcome · evidence · qualification"]
    V --> G
```

**Observe → Understand → Resolve knowledge → Compile mission → Authorise →
Execute → Verify → Learn.**

The central design decision is the separation of two kinds of machinery:

1. **Probabilistic intelligence** decides what the user wants and proposes how
   to do it (planner, decision model, Hermon).
2. **Deterministic, governed execution** decides whether an action may happen
   and records what did happen (safety gate, Maple Guard, executor, WorldLine).

Models propose; code disposes. No model output reaches the executor without
passing a gate implemented in code, and that holds in every phase.

### Two paths, one runtime

| Path | Used for | Needs MAPLE / Hermon |
|---|---|---|
| **Fast local path** (today's loop) | Navigation, reading, drafting, everyday app use, instant commands | No |
| **Mission path** (phase 5) | Multi-step work with consequential effects, evidence and recovery | Yes, when enabled by a profile |

The fast path is never blocked on the mission path. A profile or an
organisation can require the mission path for named consequential
capabilities; it cannot slow down "scroll down".

---

## 4. Trust boundaries

```
 ┌──────────────────────────── user's machine ────────────────────────────┐
 │  OS permissions: Screen Recording · Accessibility · Microphone · Input │
 │  ┌─────────────── client (Swift / Rust) ───────────────┐               │
 │  │ capture · AX · executor · kill switch · secure-field │◄─ TB1         │
 │  │ masking · consent before first frame                 │               │
 │  └──────────────▲──────────────────────────────────────┘               │
 │                 │ loopback WebSocket, owner token        ◄─ TB2         │
 │  ┌──────────────┴─────────── brain (Python) ───────────┐               │
 │  │ planner · decider · SAFETY GATE · tasks · MCP        │◄─ TB3         │
 │  └──────────────┬──────────────────────────────────────┘               │
 └─────────────────┼──────────────────────────────────────────────────────┘
                   │ HTTPS to providers the user picked    ◄─ TB4
                   ▼
      model providers · Hermon (optional) · MAPLE (optional)
```

| Boundary | What crosses it | What protects it |
|---|---|---|
| TB1: OS ↔ client | Pixels, accessibility text, input events | OS permissions granted to Glide itself; secure fields never read and masked in frames; Esc twice; user input wins |
| TB2: client ↔ brain | Frames, audio, command lines | Loopback only; owner token and nonce proof; protocol schema with unknown fields rejected |
| TB3: brain ↔ model output | Untrusted text that looks like commands | Command grammar parser; safety gate deny rules; risk decisions; confirmations; the acting lock |
| TB4: brain ↔ network | Frames, text, audio to providers | Disclosure before the first frame; per-provider egress rules; cleartext refused except loopback; keys only in process environment |
| TB5 (CLI preview): profile ↔ runtime | Declared capabilities, knowledge, policy | Schema, signature, safety floor that profiles cannot lower |
| TB6 (preview) Glide ↔ MAPLE | CAP intent, approval, grant and receipt | Binds identity, target, arguments and observed state. Mission evidence remains planned. |

The **three authorities** (observation, interaction, consequence) are
specified in [docs/security/AUTHORITY-MODEL.md](docs/security/AUTHORITY-MODEL.md).

---

## 5. Interaction priority: semantic before pixels

When Glide executes an operation it prefers, in order:

1. A qualified **native application API**.
2. A qualified **semantic capability adapter** (from a profile or integration).
3. The **accessibility tree** (`press #N`, `type #N`, `focus #N`): shipping.
4. **Verified visual grounding** (pointer lane, grounding models): shipping.
5. **Coordinates** as a controlled fallback: shipping, guarded by the gate.

A higher rung is not automatically safer: every rung passes the same authority
and effect checks. See
[docs/research/SEMANTIC-COMPUTER-INTERACTION.md](docs/research/SEMANTIC-COMPUTER-INTERACTION.md).

---

## 6. Target repository shape

The plan for `mapleaiorg/glide` is a Rust-first trust boundary with the working
Python brain kept as long as it earns its place. **Working code is not moved to
match this picture.** Parts move only when a port is complete and passes the
same parity tests.

```
glide/
├── app/                      macOS client (Swift); later apps/macos
├── clients/                  Rust workspace: protocol, core, windows, linux, brain/*
│   └── brain/                Rust brain, ported part by part with parity tests
├── src/glide/                Python brain (planner, decisions, providers, gate)
│   └── profiles/             Glide Profiles loader and validator (Preview)
├── protocol/                 client-brain wire contract (JSON Schema)
├── profiles/                 reference Glide Profiles
├── integrations/             MAPLE and Hermon integration contracts
│   ├── maple-runtime/
│   ├── hermon-engine/
│   ├── hermon-infra/
│   └── hermon-knowledge/
├── docs/                     ecosystem, profiles, security, research, product, brand, site
├── packaging/  scripts/  tests/  benchmarks/
└── ARCHITECTURE.md  AGENTS.md  NOTICE.md  LICENSE  README.md
```

Planned crate names as the Rust side grows: `glide-protocol` and
`glide-client-core` (exist today), `glide-gate` and `glide-lines` (exist
today), then `glide-perception`, `glide-execution`, `glide-policy-adapter`,
`glide-profile` and `glide-sdk`. The principle from the wider MapleAI codebase
applies: few crates, each with a clear boundary, rather than a sprawl.

---

## 7. Invariants

These hold in every phase. A change that breaks one is a bug, whatever else it
improves.

1. **Code gates every action.** No line from any model, MCP client, profile or
   remote service reaches an executor without passing the safety gate.
2. **The safety floor cannot be lowered from outside the machine.** Profiles,
   remote configuration and MCP clients can add confirmations and
   restrictions, never remove the floor (sending, deleting, paying, credentials,
   quitting apps, closing windows).
3. **The user can always stop it.** Esc twice stops everything; user input
   takes over in Drive and Dry-run modes; held keys are released.
4. **Disclosure before the first frame.** No frame leaves the machine before
   the user has been told which services receive it.
5. **Protect secrets.** Keep provider tokens outside model context and
   logs. Optional software approver keys are private files. Prefer hardware
   custody and follow [the security notes](SECURITY.md).

6. **Local first.** Basic use needs no MapleAI account and no network beyond
   the model the user picked; with a local model, nothing leaves the machine.
7. **One protocol, checked everywhere.** The wire contract is the schema, and
   every implementation is tested against it.
8. **Parity before replacement.** A Rust port replaces Python code only after
   generated parity cases agree.
