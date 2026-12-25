# MapleAI Glide Live interruption and verification

Live preview · [Recorded comparison](../audit/live-continuity.json) · [Regression tests](../../tests/test_live_continuity.py)

If you say “stop” while Glide is locating a button, a delayed answer from
the locator must never start a click. If you switch windows while Glide is
checking the result, the answer for the old screen can no longer establish
success. Both failures were reproducible in the previous implementation.

## What changed after reviewing MiniSkydive

We compared Glide at `8a1a0c4` with MiniSkydive at `3979e60`. These are
independent Glide implementations. There is no new runtime dependency.

| MiniSkydive source under `src/skydive_agent/` | Existing Glide path | Decision |
|---|---|---|
| `agent/runtime.py` prepares speech shortcuts while execution continues and shares a cancellation event. | `live/agent.py` already has independent media and tool tasks. | Keep those streams. Mark partial intents locally and check ownership immediately before dispatch, including after cancellation has been caught. |
| `agent/reflector.py` combines action results with a later view. | Live already offers a `check` tool. | Make a positive answer depend on a fresh, shareable observation that remains valid during inference. |
| `context/history_store.py` indexes timestamped actions and saved frames. | `capture/ring.py` retains recent frames and `world.py` versions observed objects. | Reference the existing ring by sequence. Keep only a short metadata timeline in memory. |
| The separate `skydive-arena` exercises interactive tasks. | Glide has fixture and speech latency benches. | Add deterministic, adversarial concurrency probes that run on a developer laptop without permissions or keys. |

## How a turn ends

1. The local speech path recognizes possible shortcut kinds. Voice activity
   increases capture cadence. Partial words alone never authorize input.
   A final standalone stop takes priority over transcript delivery. A duplex
   speech start interrupts active work independently of transcript content.
2. Each tool inherits the Live session's generation and a revocable call
   record. A new duplex utterance, provider interruption, stop, observed
   reconnect or shutdown invalidates prior work and clears target references.
   A provider can also cancel a single call. A delegated task retains its own
   record after acknowledgement.
3. A resolver may ignore cancellation. Glide checks again after resolution,
   in the planner, after the client status update and before posting local
   input. Cleanup can still release held input. A command already delivered
   to the operating system cannot be recalled. Existing confirmations,
   the kill switch, dry-run defaults and managed input restrictions still apply.
4. An interrupted action or reconnect requires a newer observation for
   screen tools. The next frame update uses the full authorized view. A
   `check` waits up to 1.2 seconds for a frame more than 150 ms after
   the last completed Live action. A held view, a changed frame during
   inference or an overlapping Live action invalidates the result. The
   reported frame sequence identifies the evidence. This check is requested
   by the Live model and does not independently certify every action.

The local Rust extension can compute the PCM16LE energy used for pacing.
Older builds fall back to the same Python calculation. Both sample every
fourth value from at most 100 ms at 24 kHz. This is an activity hint, not a
speech recognizer.

## Limits and data handling

- A Live session accepts up to 16 concurrent tool calls. It remembers up to
  4,096 distinct provider call IDs and caches 64 answers. Replays outside
  that cache fail closed. Restart Live at the session limit. Calls without
  IDs are still interruptible but cannot be deduplicated by ID.
- The microphone queue holds at most 500 chunks or 480,000 bytes. On overflow
  Glide drops the whole queue and disconnects. Unexpected stream loss also
  ends Live. Restart Live to continue after checking the connection.
- `agent.timeline.recent(after=seq, limit=32)` returns a page in sequence
  order. Use the last event's sequence as the next cursor. A gap indicates
  eviction from the 256-event window. The timeline carries time, source,
  kind, session, generation, call and frame references. It omits provider
  IDs, transcripts, arguments, results and pixels. Live benchmark trace
  files now contain this object instead of the raw diagnostic list.
- `agent.recall(seq)` is a local lookup for a full frame already shared in
  this generation, still in the ring and still shareable. It grants no
  permission to act. No new recording is saved. Live still streams speech
  and authorized images to the selected provider. Existing in-memory
  diagnostic samples can contain text and tool arguments.

## Reproduce the two races

```sh
make venv
GLIDE_ENGINE=python .venv/bin/glide bench arena -n 100
make native
GLIDE_ENGINE=rust .venv/bin/glide bench arena -n 100
```

The first probe blocks target resolution until interrupted, then returns
a plausible target anyway. The counter measures calls to a fake action
sink before any real client, gate or OS input. The second changes a frame
inside a fake verifier that always answers yes, then repeats with a stable
screen as a control. The command emits JSON and exits nonzero on a violation.

| Result in 100 trials | Previous main | Updated Live |
|---|---:|---:|
| Late requests reaching the fake action sink | 100 | 0 |
| Changed-screen answers accepted | 100 | 0 |
| Stable-screen answers accepted | 100 | 100 |

Both recorded runs used the same Python harness and interpreter with the
source path switched between revisions. The timing covers receipt of the
synthetic activity event through tool exit. It excludes speech detection,
network delay and physical input. These forced races do not estimate how
often users encounter them. Provider qualification, durable opt-in recall,
proactive screen watching and interactive task scoring remain separate work.
