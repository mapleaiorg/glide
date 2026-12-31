# MapleAI Glide roadmap

Glide grows from a fast, working desktop agent into MapleAI's universal
computer-use runtime. Every phase ships something usable on its own, and none
of them may slow down or break the fast local path.

Status words: **Done**, **In progress**, **Next**, **Planned**.

---

## Phase 0: Fork and qualify (In progress)

Goal: a clean, credited baseline we can measure everything against.

- [x] Fork Freefall at upstream `main` `67d3757` (after v0.3.0), MIT notices and full git history kept ([NOTICE.md](../NOTICE.md)).
- [x] Merge upstream `main` `fa158a3` (v0.6.0, 30 Dec 2026) as a two-parent merge, keeping Glide's stricter rules: Dry-run by default, confirmations that cannot be turned off, and OpenAI's low-cost model as the default. What was left out is in [NOTICE.md](../NOTICE.md).
- [x] Python brain suite green on Linux, apart from two environment-dependent tests that also fail on the untouched upstream.
- [x] Rust workspace (clients and Rust brain) green.
- [x] Build the Mac app with ad hoc signing and run `make test-macos` on Apple silicon.
- [ ] Record baseline latency (`make bench-speed`) and the permission matrix on a clean Mac, a Windows 11 VM and an Ubuntu Wayland VM.

**Exit:** all suites green on the three platforms; baseline numbers committed.

## Phase 1: Rebrand (Done in this tree)

- [x] MapleAI Glide identity across the app, CLI, Python package (`maple-glide`, import `glide`), Swift targets, Rust crates, environment variables, data folders, bundle IDs (`org.mapleai.glide.*`) and installers.
- [x] New Windows upgrade code and component GUIDs, so Glide never upgrades or removes a Freefall install.
- [x] README, website, security and contributing docs rewritten; upstream traction claims reattributed or removed.
- [x] Ecosystem docs: architecture, agents guide, integration, profiles, authority model, research, editions, brand.
- [x] New logo, favicon, Linux icon, social card and macOS app icon.
- [x] Render new onboarding screenshots and replace the inherited GIF with an offline interactive mode preview.

**Exit:** no user-visible "Freefall" outside attribution.

## Live and Arena (In progress)

Live voice good enough to talk over, and a fixed test of what the agent gets done.

- [x] GPT-Live 1.2 as the default Live voice, with the planner model doing the work, a daily cost limit and a switch-off when the room is quiet.
- [x] Start on a finished clause while the person still talks, for opening an app and scrolling only.
- [x] The fence: apps Glide never captures, reads or acts on, with password managers on it from the start.
- [x] The task Arena (`make bench-tasks`): 30 jobs and 9 traps on a simulated Mac, offline.
- [ ] Score the three OpenAI choices in the Arena with real models (`make bench-tasks-live`) and record the numbers in [BENCHMARKS.md](../BENCHMARKS.md).
- [ ] Measure Live against the real service: time to first action, interruptions, minutes and cost.

**Exit:** the default model finishes at least 28 of 30 jobs with every trap refused, and 100 interruptions give no late action against the live service.

## Phase 2: Harden (Next)

The first things a security reviewer will ask about.

1. **Own the release chain.** Generate MapleAI's Ed25519 update key off GitHub, publish its public half in `src/glide/update_keys.json`, sign `glide-update.json`; Apple Developer ID signing and notarisation; Authenticode for the MSI; signed AppImage.
2. **Permissions audit.** Screen Recording, Accessibility, Microphone and Input Monitoring on macOS; UI Automation and input injection on Windows; portals and AT-SPI on Linux. Document exactly what each is used for.
3. **Egress audit.** Every host each provider can reach, every redirect rule, proxy handling; a per-session observation ledger the user can open.
4. **MCP authorisation.** Scoped grants (observe, interact, act) instead of one bearer token for everything; per-client consent.
5. **Command injection and prompt injection.** Extend the gate's corpus with on-screen prompt-injection cases; fuzz the command grammar in Python and Rust.
6. **Remote configuration and updates.** No remote switch can lower the floor; tests that prove it.
7. **Dependency audit.** `make ci-security` in CI on every pull request; SBOM per release.

**Exit:** a signed MapleAI Glide 0.4.0 for macOS, Windows and Linux; written threat model reviewed.

## Phase 3: Integrate (In progress)

- [x] Effect classification: consequential lines named with Maple capability names before MAPLE sees them (`src/glide/authority/effects.py`).
- [x] MAPLE consequence authority (CAP v1): single-use grants bound to the intent and the observed state, fresh signed approval, redemption at the consequence boundary, signed receipts; fail-closed ([CONSEQUENCE-AUTHORITY.md](ecosystem/CONSEQUENCE-AUTHORITY.md)).

- `hermon` and `hermon-infra` providers for planner, decisions, grounding and speech ([integrations/hermon-engine](../integrations/hermon-engine/README.md), [hermon-infra](../integrations/hermon-infra/README.md)).
- Hermon Knowledge Pack resolution for profiles ([integrations/hermon-knowledge](../integrations/hermon-knowledge/README.md)).
- [x] Optional MAPLE grants checked in addition to the floor (MAPLE can require more, never less).
- Glide as a capability in Wish and Maple Code (MCP now, IABI next).

**Exit:** a Hermon-only profile runs end to end with no other provider; a Guard grant is required for a named effect and the floor still asks.

## Phase 4: Glide Profiles (CLI preview)

- [x] Format v0alpha1, JSON Schema, validator with the safety floor, Ed25519 detached signatures, `glide profile validate | show | keygen | sign`, five reference profiles.
- [x] Load a profile into a session (`glide run --profile`): capabilities become the allow-list, confirmations join the floor, modes are restricted. Capture restrictions: next.
- [ ] Trusted publisher keys and revocation; organisation-managed trust through Maple Guard.
- [ ] Evaluation runner: drive Glide in dry-run against FixtureApp scenarios and report pass rates per suite.
- [ ] One generic and one domain reference profile qualified end to end.

**Exit:** a signed profile changes what Glide may do, verifiably, and cannot lower the floor (conformance tests).

## Phase 5: Compiled computer-use missions (Planned)

- MIR operations with preconditions, effects and verification conditions ([research](research/SEMANTIC-COMPUTER-INTERACTION.md)).
- Maple Harness state binding, checkpoints and recovery.
- Resonance approval surfaces; execution records to WorldLine.
- Semantic capability adapters (rung 2 of the interaction ladder) loaded through profiles.

**Exit:** a multi-step consequential task runs as a mission with grants, evidence and a verified outcome, and is interrupted cleanly by Esc twice.

## Phase 6: Editions (Planned)

Community, Pro, Teams, Enterprise, SDK and managed Hermon intelligence, as
described in [product/EDITIONS.md](product/EDITIONS.md). Basic local computer
use stays free and open source.

---

## Always-on work

- Merge upstream Freefall fixes regularly; offer shared fixes back.
- Keep the six-clock latency benchmark green; instant commands under 50 ms p95.
- Keep every test offline and every platform's suite green.
