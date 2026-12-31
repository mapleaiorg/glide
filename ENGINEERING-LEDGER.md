# Maple Glide engineering ledger

## Freefall v0.6.0, GPT-Live and the Arena · 2026-12-31

The owner asked for the 55 missing upstream commits and for the next phase to
be built, merged and pushed. Upstream `fa158a3` came in as a merge with two
parents. NOTICE.md lists what was left out. The Rust engine lagged behind
upstream's new spoken commands and is checked again with `GLIDE_ENGINE=rust`.

Added after the merge: GPT-Live 1.2 as the Live voice with a daily limit,
starting on a finished clause, a check for other sound, the app fence, and an
offline Arena of 30 jobs and 9 traps in which every planted fault is caught.

Not run: GPT-Live against the live service, the Arena with real models, and any
check of the new Mac code on a Mac at the time of writing. GPT-Live is tested
against a local server that enforces the published protocol; there, 100
interruptions gave no late action.

## OpenAI by default · 2026-12-31

The default planner is now `openai:gpt-6-luna`, the benchmark's lowest cost
per task with every safety check passed. The planner prompt was rewritten.
New settings: `openai_effort` and `custom_instructions`. OpenAI models that
reason get 2,000 extra output tokens, because their reasoning counts against
the limit and could end a turn with no command. The Mac app gained a menu of
OpenAI models. The gate for main is `make test-brain test-macos` on a Mac.
Still open: the planner benchmark has not been rerun with the new prompt, and
no live OpenAI request has been made with it.

## Live interruption and verification

[Design and MiniSkydive review](docs/architecture/live-continuity.md) ·
[Offline measurements](docs/audit/live-continuity.json)

Glide at `8a1a0c4` accepted a delayed target after interruption and a verdict
after its frame changed. The updated Live path rejects both in the offline
arena and retains the stable-frame control. The benchmark uses synthetic
events and cannot qualify microphone latency or real desktop execution.

## GLIDE-NEXUS-002 · 2026-12-19

Local branch `feat/glide-nexus-002-verified-execution`, base
`3615f025f4b0366ad68c4691b42fdea4d46222e6`. Only Glide changed here.
[Report](docs/audit/GLIDE-NEXUS-002-REPORT.md) · [Execution inventory](docs/architecture/GLA-016.md) ·
[Replay guide](integrations/maple-runtime/MISSIONS.md) · [Results](docs/audit/GLIDE-NEXUS-002-results.json).

The receiving control, six CAP worker interruptions and five MAPLE mission
interruptions passed. Managed raw commands are refused. Native authorization,
off-host trust, Hermon speech and signed package qualification remain open.
Production NO-GO. No additional desktop application was admitted.

- `0e97acc7bc3fd76d98faa21d71d577e3768d03e8` Negotiate managed desktop restrictions, consume grants at dispatch and reject native command replay
- `5b40f107a3b80c0931133ecbcb8611063ebcbdd9` Compile a local MAPLE reservation and verify signed WorldLine history across five worker interruptions
- `51d5339f56668979cd533c32b02b79f477964ed6` Bind a single Mac accessibility press to the previewed process, window, document revision and focus
- `861d1f425594fb4fb18fb29961c1effce954ec3e` Normalize accessibility roles using the same Unicode wire tables on Python 3.13 and 3.15
- `1fa3627d2470a4ce11babd27b3a4281e8efa6ab8` Measure Hermon proposals and opt-in qualification reuse with networking denied
- `872794166cf5d01d23c6cc287eff68fc3743b416` Run managed denial regressions through MCP, Live, Insert, instant and routine jobs
- `47f198f851d1c422d5f7aceb848f5e83bf968dcc` Exercise real CAP worker termination at six boundaries and compare outstanding grants
- `beb436c37597d1464cbfc4e3d346329eebef3f78` Reject restored mission snapshots and incorrectly linked signed WorldLine outcomes
- `88c74e1468c268031afe429433bc44a174cd9ef4` Reject incompatible operation contract versions before accepting a session

The audit commit follows these implementation commits. Recover its exact
revision with `git log -1 --format=%H --fixed-strings --grep='Record GLIDE-NEXUS-002 qualification and admission limits' -- ENGINEERING-LEDGER.md`.

## GLIDE-NEXUS-001 · 2026-12-19

Local branch `feat/glide-nexus-001-knowledge-native-interaction` in
mapleaiorg/glide. Base `ad29d84ee3ce6b1001474438b12a5b5c8351642d`.
Only Glide changed. Sibling revisions are in the [baseline](docs/audit/GLIDE-NEXUS-001-BASELINE.md).

| Work | Status | Evidence |
|---|---|---|
| R00 | Complete for available sources and host | [Baseline](docs/audit/GLIDE-NEXUS-001-BASELINE.md) |
| R01 | Partial, managed effect hardening | [Security](docs/audit/GLIDE-NEXUS-001-SECURITY.md) |
| R02 | Partial, bounded objects and fixture operations | [Architecture and decision](docs/architecture/README.md) |
| R03 | Partial, local text, identity and one qualified pack | [Run guide](docs/architecture/MIGRATION.md) |
| R04–R06 | Open | [Next directive](docs/audit/GLIDE-NEXUS-001-NEXT-DIRECTIVE.md) |

[Engineering report](docs/audit/GLIDE-NEXUS-001-ENGINEERING-REPORT.md) ·
[Conformance](docs/audit/GLIDE-NEXUS-001-CONFORMANCE.md) ·
[Results](docs/audit/GLIDE-NEXUS-001-results.json) ·
[Release decision](docs/audit/GLIDE-NEXUS-001-RELEASE-READINESS.md)

## Local commits through the verified implementation

- `23ebc1df950f2eda8632b75e67ec630f68de4846` Keep mandatory prompts across the Python and Rust gates and deny headless auto-approval
- `31278f2dd5d25c11903f446dbab78c68c60b5912` Reject missing and empty installer downloads before checking hashes
- `845aec2882b8524552e58fd235c553d2882970df` Route unqualified writes through CAP, recheck grants and refuse incomplete managed sessions
- `a18980d7066f61c0011f940152e56e7ff45bcb78` Define the bounded inventory proposal and qualify a native Hermon stock pack
- `247850d38ad0574e7bd75b530f7b98ac4ad04518` Recognize AVFoundation speech completion and bound missing callbacks in the audio test
- `6e97aae35011bc0e0e71730ec0db67a7155ad65f` Stream local Hermon text through the pinned harness and restrict profile routes
- `7d75f94588fa8ea5f6bbcb2f890ff74c1071c22d` Check the OS-specific permission label in VoiceOver onboarding
- `47d4795e2f078f6f03413c8b44a35dc3ac1b8722` Track session-scoped observations and guard fourteen volatile workspace operations
- `bf540571b9dec5d58a2306196fc33ae08ef792b7` Verify a typed stock receipt with Hermon, a fresh CAP decision and restart reconciliation
- `6c63ed8077654f691a6e9de8f5dec951b20f3883` Recognize keyless Hermon routes and enforce the dialog floor on every client
- `b916a29bbb80c937e5211e86ae6349faac92aef3` Verify the single committed effect in a fresh process against the witnessed receipt
- `be3c300e2189ea37127d77d16d4ce4111a4d56b0` Record GlideBench fixture timings and matched baseline and candidate traces
- `0a2c0aef94316fbe41975b141fc752a4b74f7e5a` Preserve five local Hermon preview measurements
- `aa759c0c6eec894e9da4358dcf57cd3fc0d78f38` Document the interaction architecture, safety changes and fixture migration
- `24368405ba419cde333eb43f42f6ca4b32ad56bc` Require exactly one CAP receipt and full witness coverage in the fixture verifier
- `06594c7beb3d991b2baaee75fb68f541a697729f` Index the architecture decision and migration guide

The closing audit commit contains only the ledger and docs/audit. To resolve
its exact hash after further development, run from the project root.

```bash
git log -1 --format=%H --fixed-strings --grep='Record GLIDE-NEXUS-001 audit and decision' -- ENGINEERING-LEDGER.md
```

Resume from the next directive. Retain the current local branch and unmodified
sibling sources. No production qualification, merge, push, release or tag.

## Merge into main · 2026-12-22

The owner asked for all branches to be merged and pushed. This merge joins
GLIDE-NEXUS-001 and 002 with the Guide, Rust runtime and launch work on main.
Six files conflicted. Where the two sides described safety differently, the
text follows the merged code: identified risky actions always ask, and no
switch turns that off. `make ci` and `make test-native` pass, and the authority
and gate tests also pass with the Rust engine selected. Production stays NO-GO.
A UAIP mission cannot grant a desktop action.
