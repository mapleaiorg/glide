![MapleAI Glide — Speak. See. Act.](docs/og.png)

# MapleAI Glide

Use voice or text to operate desktop software. Glide can explain an unfamiliar screen, preview an action or carry it out with your permission. Choose your model and check what each provider receives before sharing.

[Build](#install) · [Rust plan review](docs/rust-runtime.md) · [Field guide](docs/README.md) · [Privacy](#what-leaves-your-computer) · [Safety](SECURITY.md) · [Brand kit](docs/brand/BRAND.md) · [MIT](LICENSE)

## Try Glide

On macOS, right-click Glide in the menu bar and choose **Play practice demo…**. Or run `make practice` to open a separate **Glide Practice** window without starting the agent. Space stops or replays the practice search. The demo uses simulated controls and needs no permissions.

Open [docs/index.html](docs/index.html) in a browser. Choose **Guide** and select **Open only** in the sample project log. Compare Dry-run, Background and Drive. This local simulation needs no model, account or screen access.

In the Mac app, choose a vision model and share a practice app in Private mode. Select **Guide** and try the four coaching buttons. Each prepares an editable question. Press Return to send it. You do the clicking and typing.

| Step | Try this in a sample spreadsheet |
|---|---|
| Predict | What will happen to my total if I filter out a row? |
| Hint | Where should I look for the filter control? |
| Check | Does the displayed total match my prediction? |
| Reflect | How can I tell whether hidden rows count? |

The same requests work as `/learn predict`, `/learn hint`, `/learn check` and `/learn reflect` in a Guide session. Other modes refuse them. Model explanations can be wrong. Check the result yourself.

<img src="assets/glide-desktop.png" width="620" alt="MapleAI Glide practice screen with Dry-run selected">

## Launch and stop on macOS

Click the running Glide icon in the Dock to reopen the floating maple leaf and request bar. Type a request and press Return, or click the microphone and choose **Send voice**. The bar shows the task and a square Stop button while Glide works. Select **…** for modes, recent tasks and settings. Right-click the Dock icon for **Stop now**, **Turn Off Glide**, the practice demo and settings. Choose **Options → Keep in Dock** for a permanent shortcut.

Select **Settings → Voice → Whisper Small** to keep dictation on the Mac. A local speech installation needs Python 3.12 or 3.13. Run `scripts/install.sh --brain` after installing a supported version. The installer keeps a developer environment with a different Python intact.

**Demo** always previews. Choose a working agent or use **Switch from Demo to installed Ollama**. Select **Background** for a launch behind your windows, or enable **Drive** to bring the app forward. Once connected, hold the Talk shortcut shown in the menu and say “Open Chrome Browser”. Release to finish. Dry-run only shows the plan.

The menu bar has **Stop**, **Turn Off** and **Quit**. Stop cancels work and discards the current recording. Turn Off also closes the connection, releases shortcuts and stops the backend the app started. Turn On reconnects. Quit exits the app.

If you click the microphone, choose **Send voice** when you finish. If you hold the Talk shortcut, releasing it sends your request. Background launches keep your current window in front. Use **⌘Tab** to switch apps. In **Settings → General**, turn off **Show Glide’s pointer during tasks** to keep just your Mac pointer. Stop and approval controls stay available.

## Install

This is a source build for Apple silicon on macOS 14 or later. Install the Command Line Tools and Python 3.11+ or uv. See the [Windows and Linux client guide](clients/README.md) for the preview clients. Signed MapleAI releases and trusted automatic updates are pending. With Cargo installed, the build also compiles the Rust engine. For a Python-only build, run `GLIDE_ENGINE=python make app` in a fresh checkout.

```bash
git clone https://github.com/mapleaiorg/glide.git
cd glide
make app
open app/build/Glide.app
```

1. Choose **Demo** to try scripted steps. Review the capture and provider disclosures before granting permissions.
2. Start with **Dry-run**. Glide remembers your selection. Dry-run prevents input to apps, but a configured remote model can still receive images.
3. Try **Guide** to follow a hint, or opt into **Background** or **Drive** to let Glide act. Press **Esc twice** within a second to stop on Mac.

<img src="assets/glide-vision.png" width="620" alt="Glide Private mode capture settings with a synthetic example">

## Verified execution across clients

**GLIDE-NEXUS-002 · local engineering preview.** Managed desktop sessions
refuse unsupported raw input. The CLI checks redeemed grants at dispatch.
The [mission and crash guide](integrations/maple-runtime/MISSIONS.md) shows
how to exercise the inventory control, terminate disposable workers and
verify a MAPLE WorldLine receipt offline. See the [engineering report](docs/audit/GLIDE-NEXUS-002-REPORT.md)
for the native qualification gaps. Production remains **NO-GO**.

## Glide — Intent to Verified Outcome

**Experimental, GLIDE-NEXUS-001.** Try a synthetic receiving desk. Local Hermon
turns a typed request into a proposed quantity. The Rust Knowledge compiler
qualifies the receiving policy. Glide shows the change before asking for approval.

```bash
scripts/stock-demo --intent "receive 12 units"
```

The default is a preview. With `--apply`, type `APPLY` after reviewing the
prompt to adjust a temporary bin. With `--qualify`, the built-in case uses a
scripted fixture answer and also tests refusal, revocation and a lost response.
Both write modes require a separate MAPLE service to grant the effect.
A fresh read-only process compares the result with the plan and receipt.
No real inventory, desktop input, cloud service or production credential is used.

The demo requires local sibling builds and the pinned Qwen3 file. See
[setup and migration](docs/architecture/MIGRATION.md), the
[engineering report](docs/audit/GLIDE-NEXUS-001-ENGINEERING-REPORT.md) and
[architecture series](docs/architecture/README.md). Production remains **NO-GO**.

## Where Glide fits

| Layer | Product | Responsibility |
|---|---|---|
| Foundation | **MapleAI** | Intelligence infrastructure |
| Operating system | **MAPLE** (Runtime, Harness, Guard, WorldLine) | Missions, agents, authority, policy, provenance |
| **Computer use** | **MapleAI Glide** | Observe and operate applications through authorised interaction |
| Intelligence | **Hermon** (Engine, Infra, Knowledge, Studio) | Neural inference, knowledge compilation, authoring |
| Workspace | **Wish**, Wish Code, Maple Code | Human–intelligence workspace and coding-agent experiences |

Glide runs on its own as a desktop product, and it is also a capability provider: Wish, Maple Code and any MCP client can ask Glide to see and act. The full integration contract is in [docs/ecosystem/MAPLEAI-HERMON-INTEGRATION.md](docs/ecosystem/MAPLEAI-HERMON-INTEGRATION.md), and the system design is in [ARCHITECTURE.md](ARCHITECTURE.md).

## The Glide loop

Today's shipping loop, inherited from the upstream and hardened:

**Observe → Interpret → Plan → Check → Act → Observe**

The MapleAI target loop, which Glide grows into one stage at a time without breaking the fast local path:

**Observe → Understand → Resolve knowledge → Compile mission → Authorise → Execute → Verify → Learn**

| Stage | Status | Where |
|---|---|---|
| Observe (change-gated screen, voice, accessibility) | Shipping | `src/glide/capture`, `src/glide/audio`, `app/Sources/GlideClient` |
| Understand (planner and decision models) | Shipping | `src/glide/brain`, `src/glide/decide`, `src/glide/providers` |
| Resolve knowledge (Hermon Knowledge Packs) | Experimental stock pack | `integrations/hermon-knowledge` |
| Compile mission (MIR through Maple Harness) | Planned, phase 5 | `integrations/maple-runtime` |
| Authorise | Mandatory local floor and optional MAPLE CAP v1 preview | `src/glide/safety`, `src/glide/authority`, `clients/brain/gate` |
| Execute (accessibility, background input, drive) | Shipping | `src/glide/act`, `clients/*` |
| Verify (decision model "is it done?") | Shipping, evidence record planned | `src/glide/decide` |
| Learn (per-app notes today, profile evaluation next) | Partial | `src/glide/app_notes.py`, `profiles/` |
| Glide Profiles (schema, validator, CLI) | Preview | `src/glide/profiles`, `glide profile validate` |

## How it works

```mermaid
flowchart LR
    S[Screen stream<br/>change-gated, timestamped] --> P
    V[Voice<br/>partial transcripts] --> D
    D{Decision model<br/>for me? done? risky?} --> P
    P[Planner model<br/>one command per line] -->|each line as it is written| G
    D --> G
    G[Safety gate<br/>rules, risk, confirmation] --> E[Executor<br/>mouse and keyboard]
    E --> M[Your Mac]
    M -->|fresh frames| S
    U[You: Esc twice,<br/>mouse or keyboard] -.->|stop or pause| E
```

## Features

- **Native macOS app.** A menu-bar app with push to talk (hold the talk shortcut, ⌃Space by default), an on-screen companion that shows where it is about to act, and four input modes: Dry-run, Background (works inside another app while your pointer stays put), Drive, and Guide (explains, points and draws, never acts). See [The macOS app](#the-macos-app).
- **Spoken replies, off by default.** Answers are written on screen. Turn on Speak replies (Settings > Voice) and every reply is spoken as it arrives, on your Mac with no key and no network. An OpenAI voice is optional. The talk shortcut (⌃Space by default) or Esc stops it at once.
- **Any model.** One `vendor:model` string picks the planner: OpenAI, Anthropic, Gemini, OpenRouter, Ollama, LM Studio, vLLM or any OpenAI-compatible server. Or your ChatGPT plan, with no API key, through the Codex CLI you already signed in with. No vendor SDKs; every adapter is a thin HTTP client.
- **OpenAI by default, at the lowest cost.** With no other choice made, Glide plans on `openai:gpt-6-luna`. [Pick a stronger OpenAI model](#choose-an-openai-model) at any time.
- **The best model by default.** On first launch Glide picks the best working model from the public benchmark ([BENCHMARKS.md](BENCHMARKS.md)), one that passed every safety check, and keeps that pick. A model you choose always wins.
- **Sign in with ChatGPT (Mac).** One click runs the Codex sign-in and switches to your ChatGPT plan, with the usual disclosure first.
- **Full-duplex Live voice (opt-in).** Google's gemini-live-duplex-1 listens while it talks: talk over it and its voice and running actions stop; say "stop" and the work stops. See [Live mode](#live-mode-preview).
- **Consent before the first frame on Windows and Linux.** The client names every hosted service that gets your screen and sends nothing until you agree.
- **Continuous screen.** ScreenCaptureKit capture that only sends changed frames, downscaled and timestamped. Retina and multi-display aware. Hide any app from capture with `--exclude-app <bundle id>`.
- **Voice in.** Live microphone or a WAV file. Partial transcripts are checked while you speak, and the agent starts as soon as the request is complete.
- **Voice that stays on your Mac.** `--stt whisper-local` (Settings > Voice > "Voice stays on this Mac") turns speech into text on a local Whisper server on 127.0.0.1; other hosts, redirects and proxies are refused. See [Voice that stays on your Mac](#voice-that-stays-on-your-mac).
- **Speak your language.** `--stt-language es` (or fr, de, pt-BR, ar, hi, zh, ja, ko, ru ...) goes to speech-to-text and tells the planner how to read you; commands stay English.
- **Instant commands, no model.** "Scroll down", "next tab", "zoom in", "press cmd+t", "click", "type hello", "open Safari", and "again" or "a little more" after a scroll run in about a millisecond with no model call and no key, through the same safety gate and mode as everything else. Anything else goes to the model. See [Command grammar](#command-grammar).
- **Commands run as they stream.** The planner writes one command per line (`click`, `type`, `press`, `drag`, `scroll`, ...) and each line runs the moment it is complete.
- **Fast decision model.** Bounded questions (is this speech for me, is the step done, is this action risky, is the plan stale) go to a typed decision backend: OpenAI Decisions, structured output from any provider, TypeSafe, or an offline heuristic.
- **Realtime and computer-use models.** OpenAI Realtime, Gemini Live and Gemini Computer Use are supported providers.
- **Live mode (preview).** An always-on voice and screen session: one realtime model hears you, watches the screen and acts through tools while you talk. See [Live mode](#live-mode-preview).
- **Six clocks.** Every action logs observation, transport, inference, dispatch, app response and feedback time to local JSONL. `glide replay` prints the table; `glide bench` measures capture and provider latency.
- **MCP server.** `glide mcp` lets other agents (Claude Code, Codex, Cursor) watch the screen, start tasks and send commands through the same safety gate. See [Use it from other agents](#use-it-from-other-agents-mcp).
- **Brain server.** `glide serve` runs the planner, decision model, safety gate and task list behind a local WebSocket. The macOS app streams frames and audio to it.
- **Dry-run on first use.** Choose Guide for a hint, Background to act inside the app or Drive to use the pointer after consent.

## Command line

`make app` (or `make brain-only` to skip the app) puts the `glide` command in `.venv`. To install by hand instead:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"            # add ,voice for the microphone: ".[dev,voice]"
```

For the command line only, grant Screen Recording, Accessibility and Input Monitoring to the terminal you run it from (the Mac app needs them on Glide itself), then check your setup. `doctor` shows the terminal's permissions and Glide.app's own, which API keys it can see (names only, never values), the selected model and whether its key is available (here, and in the app), and which models answer, then lists what to fix in plain words, with the exact System Settings page to open:

```bash
glide doctor
```

For a local Ollama model, `doctor` also tells you when the server lists other models but omits your configured model. Use `ollama list` to check the model name and tag.

Dry run on your real screen. It prints the commands and the OS events they would cause, and injects nothing:

```bash
export OPENAI_API_KEY=...           # one key for the planner and the decision model
glide run --dry-run --text "search for Jev in the browser" \
  --provider openai:gpt-6-luna --decider openai:gpt-6-luna
```

When the dry run looks right, go live. Glide asks you to confirm first. Press **Esc twice** within one second to stop everything; touching the mouse or keyboard pauses the agent.

```bash
glide run --live --text "search for Jev in the browser" \
  --provider openai:gpt-6-luna --decider openai:gpt-6-luna
```

Talk instead of typing:

```bash
glide run --voice --provider gemini:gemini-3.1-flash-lite           # microphone
glide run --voice-file hello.wav --provider gemini:gemini-3.1-flash-lite
glide run --voice-file hola.wav --stt whisper-local --stt-language es   # voice stays on this Mac (below)
glide replay runs/                                                  # timing table of the last run
```

### Voice that stays on your Mac

`--stt whisper-local` (in the app: Settings > Voice > "Voice stays on this Mac") turns speech into text on a Whisper server on this Mac. Glide sends the audio only to a literal loopback address (127.0.0.1 or ::1), never follows a redirect, ignores proxy settings for this call and sends no key. Live mode is refused while it is on, because Live streams the microphone to its model. The text of your request still goes to the model you picked. No model is bundled; install the server once (tested with whisper.cpp v1.9.5, commit `d1be6fde11ac6e0407606b4e42fe72d34add8037`):

```bash
git clone --depth 1 --branch v1.9.5 https://github.com/ggml-org/whisper.cpp
cmake -S whisper.cpp -B whisper.cpp/build -DCMAKE_BUILD_TYPE=Release -DWHISPER_BUILD_SERVER=ON -DWHISPER_SDL2=OFF -DWHISPER_CURL=OFF
cmake --build whisper.cpp/build -j 8 --target whisper-server
curl -L --fail -o whisper.cpp/models/ggml-base.bin \
  https://huggingface.co/ggerganov/whisper.cpp/resolve/5359861c739e955e79d9a303bcbc70fb988958b1/ggml-base.bin
shasum -a 256 whisper.cpp/models/ggml-base.bin   # 60ed5bc3dd14eea856493d334349b405782ddcaf0028d4b5df4088345fba2efe
whisper.cpp/build/bin/whisper-server --host 127.0.0.1 --port 8178 \
  --inference-path /v1/audio/transcriptions -l auto -m whisper.cpp/models/ggml-base.bin
glide doctor --stt whisper-local --stt-language es   # does the local server answer?
```

Use a multilingual model (not `.en`) for other languages, and `-l auto` (the server's own default is English). Another port: `GLIDE_WHISPER_LOCAL_BASE_URL=http://127.0.0.1:PORT/v1`. `--stt-language` takes an ISO 639-1 code (`es`, `fr`, `de`, `pt-BR`, `ar`, `hi`, `zh`, `ja`, `ko`, `ru` ...).

Per-app notes are instructions the model follows in one app only. They are sent with a request only while that app is the target app or in front, never for other apps, and they never turn confirmations off. Up to 10 apps, 5 notes each; stored in `~/.glide/app-notes.json`. In the app: Settings > Privacy > Notes for one app, which lists the apps that are running under the names your Mac gives them (so on a French Mac, Mail is Courrier). Set `app_notes = false` in the config to never send them:

```bash
glide notes add Mail "Sign emails with 'Best, Sam'"
glide notes                                                         # list them
glide notes remove Mail                                             # or: glide notes clear
```

## Live mode (preview)

Live mode keeps a voice model connected: it hears you while it talks, answers you, and hands the work to the model you picked for tasks. The default is OpenAI's GPT-Live 1.2, which gets your voice and no screen. The Gemini Live and GPT Realtime models also see the screen as it changes (about one frame per second while you talk, fewer when idle) and act through their own tool calls. It is separate from the `--live` flag, which only turns off dry-run.

- **Tools.** `act` runs command lines, `find` resolves a described target from the target app's accessibility tree first and falls back to a grounding model, `check` asks the decision model whether something is done, `say` shows text in the speech bubble, and `task` hands longer multi-step work to the regular planner.
- **Missed audio.** Live warns you if it drops microphone audio because the connection can't keep up. Check what ran before repeating a request. `glide bench live` records the number of dropped chunks in the run notes.
- **Starts while you talk (GPT-Live).** When you finish a clause such as "open Notes" and go on talking, Glide starts it. Only opening an app and scrolling start early, never anything that would need your OK. A correction, a question or an "if" stops the head start.
- **Cost.** GPT-Live 1.2 is $0.05 a minute of audio, and Live turns itself off at $1 a day (`live_daily_cap_usd`, 0 for no limit; in the app Settings > Voice). After a minute of quiet it disconnects and opens again when you speak. The cost of the session and the day shows under the Live switch. The task model is billed apart from this.
- **Other sound.** On macOS 14.2 or later Glide knows when another app is playing sound. A request heard over it, such as a voice in a video or a call, needs your click before anything runs.
- **Same safety.** Every action goes through the same gate as the rest of Glide: confirmation for sends, deletes, payments and credentials, the Dry-run, Background and Drive modes, and Esc twice. Raw coordinates are only accepted near something `find` returned.
- **Privacy.** Live streams your voice to the Live model while it is on, and with a Gemini Live or GPT Realtime model the whole screen too. In Private mode only the app you pick is captured and read: accessibility lookups read that app only and anything outside its windows is masked out of the frames. Password field values are never read in either mode.
- **Providers.** `live_provider` in `glide.toml`, or Settings > Voice in the app: `gpt-live:<model>` (default), `openai-realtime:<model>`, `gemini-live:<model>` or `gemini-duplex:<model>`. `qwen:<model>` (Qwen Omni realtime) is experimental and untested: the CLI can use it, the app never offers it. `fake:fixture` runs offline for tests.

Turn it on with **Live** in the app's popover, or headless with `app/build/glide-client connect --target-app FixtureApp --mode background --live`. The headless client sends no microphone audio: Live sees the screen but does not hear you, so it is for tests and benchmarks, and its optional overlay never shows Listening. To talk to Live, use the app. `glide bench live` compares Live mode with the planner loop on `FixtureApp`. It reports the runs, success rate, and median and p95 latencies. For the first action it also splits the time into capture to model response, model response to input posted, and posted to result back. Add `--clients headless,overlay` to run the same requests with the companion overlay the app shows. Every run, failures included, goes to `results.json`.

If you interrupt Glide while it is locating a target, the old lookup loses permission to act. A check that sees the screen change during verification asks for fresh evidence. If a Live stream fails or the microphone queue fills, restart Live to continue.

Run `glide bench arena -n 100` to [test interruptions and screen changes offline](docs/architecture/live-continuity.md). It uses a simulated screen and requires no microphone, provider key or desktop permissions.

Live mode is a preview. GPT-Live has been tested against a local server that follows OpenAI's published protocol, not yet against the live service, and neither has the OpenAI Realtime backend. Results with real models are still being measured.

## The macOS app

### Quick requests (Mac preview)

After setup, press **⌘⇧Space** (or your Open shortcut) when Glide is idle. Type a request and press Return. Choose **More** for the full controls. The bar shows the current mode and capture scope. Check them before sending. Your existing model, sharing choices and permission checks apply.

![Quick request in Dry-run mode](docs/quick-request.png)

**⌘D** starts a recording while the bar has focus. Wait for **Listening**, then press Return or choose **Send voice**. Press **⌘D** again to discard the recording and type, or Esc to discard and close. The microphone starts when you ask to talk. It can stream audio to your configured brain during recording. Discarding stops the request and cannot retract audio already shared.

![Listening in the quick request bar](docs/quick-voice.png)

During a task, the Open shortcut brings up the full controls. Use the **keyboard** on the floating label to stop the current request and start another. The **square** stops work. You can also right-click the menu-bar icon and choose **Stop and start a new request**. An interrupted recording cannot resubmit a late on-device transcript. Steps already performed stay in effect.

### Build and setup

Glide for Mac is a menu-bar app in `app/` (Swift, macOS 14 or later). It captures the screen, streams it with your voice to the Glide brain, and runs the brain's commands. Build it with the Command Line Tools; Xcode is not needed.

```bash
make app                             # .venv brain + app/build/Glide.app, stable local signature
make app-debug                       # same with a faster debug build
```

By default, `make app` creates a stable self-signed identity in a local keychain. This helps retain macOS permissions across builds. Use `make app-adhoc` for a disposable build. Rebuilding that way can require granting permissions again. Neither option produces a notarized release.

When nothing answers at the brain URL (`ws://127.0.0.1:8765/v1/session` by default), the app starts the brain from this folder's `.venv` (or with `uv run`) using the model you picked, and stops it when you quit. The key you paste in onboarding or Settings is stored in your login Keychain and handed only to that brain process, as its environment: never over the network, never to files or logs. Saving a key or picking another model restarts that brain, so a pasted key works right away. If something is missing, the popover says what to run. The brain's log is `~/Library/Logs/Glide/brain.log`.

To run the brain yourself (another port, a remote machine, your own keys from the environment), start it first and the app uses it as is, or turn off "Start the brain automatically" in Settings. Keys saved in the app are not sent to a brain you started; export them before `glide serve`:

```bash
glide serve --provider openai:gpt-6-luna --decider openai:gpt-6-luna
```

**Talk: hold ⌃Space** (Control and Space) from any app, and let go when you are done. The default is ⌃⇧Space (Control+Shift+Space) on a Mac with more than one keyboard layout, because macOS switches the input source on ⌃Space there. Or type in the popover. The shortcut is shown on the last onboarding screen, under the popover's ask field and in Settings > Shortcuts. Before you have a model key, try an instant command such as "scroll down" from the onboarding dry run.

If short push-to-talk clips are transcribed in the wrong language, add an ISO 639-1 language code (such as `fr` for French or `zh` for Chinese) at the top level of the brain's `~/.config/glide/config.toml`:

```toml
stt_language = "fr"
```

Restart the brain for the change to take effect (quit and reopen the app if it starts the brain for you). For a brain you start yourself, you can also set `GLIDE_STT_LANGUAGE=fr`. The code goes to speech-to-text (OpenAI, Groq, a compatible server, whisper-local or Gemini) and tells the planner how to read you; Live mode detects the language itself. Leave it unset or empty to keep automatic language detection.

The on-device Canary model uses this setting for English (`en`), French (`fr`), German (`de`) and Spanish (`es`). With `auto` or another language, Canary keeps its usual language preference. On-device Parakeet and Whisper still detect the language themselves.

**Permissions.** Onboarding walks you through each one and opens the right System Settings page.

| Permission | Why |
|---|---|
| Screen Recording | frames for the model |
| Accessibility | pressing buttons, focusing fields and inserting text; posting input; noticing when you touch the mouse or keyboard |
| Microphone | Hold the Talk shortcut, start a recording in the bar or popover, or explicitly turn on Live. Stop ends capture. |
| Input Monitoring | only if macOS refuses the listen-only input tap without it |

If screen capture cannot start, the overlay says why. Check Screen Recording for Glide under System Settings > Privacy & Security; after granting it, quit and reopen Glide, since macOS applies the permission only to a new launch. In Private mode, select an app and keep its window visible on the current desktop, then reconnect. Private mode never falls back to sharing your whole display.

**Four modes.** Pick one in the popover.

| Mode | What it does | Your pointer | When you touch the mouse or keyboard |
|---|---|---|---|
| Dry-run (first use) | Plans the input and shows the companion at the target. Posts nothing. | untouched | the current command stops |
| Background | Acts in the app it is working on through Accessibility (press, focus, insert text), else sends input to that app only. Another app can stay in front. | never moves | nothing: keep working in other apps |
| Drive | Uses the real mouse and keyboard, like a person. Needs "Allow Drive mode" in Settings. | moves | you take over: the command stops and held keys and buttons are released |
| Guide | Answers "how do I...?" out loud, then flies the companion to the right spot with a label and can circle, highlight or draw an arrow. Never clicks or types: the app refuses every acting command in this mode. | never moves | nothing: you are meant to follow along |

In Drive and Dry-run, moving the mouse or typing can interrupt a request while the model is still planning. Use the confirmation prompt normally when Glide asks for approval.

In every mode, **Esc twice** within one second stops everything. Actions that need your confirmation show a countdown pill with Cancel and Now.

The companion shows what Glide is doing at a glance:

In Background mode, Glide checks that Cmd+A selected the entire text field before replacing its contents.

Background mode is tested end to end against `FixtureApp`, a small test app in the package: Glide typed into its search field and pressed Search, the result label read back "Results for Jev" through Accessibility, and the frontmost app stayed the same.

For scripts and CI there is a headless client with the same stack and no UI:

```bash
app/build/glide-client doctor           # permissions, displays, keyboard layout
app/build/glide-client connect --brain ws://127.0.0.1:8765 --mode background --target-app FixtureApp
```

Swift tests run offline (no capture, no microphone, no posted input; one test starts the brain from `.venv` on a free local port when it exists):

```bash
cd app && ./scripts/test.sh                # use this rather than plain `swift test` with only the Command Line Tools
```

## Use it from other agents (MCP)

`glide mcp` serves MCP over stdio. For HTTP, set `GLIDE_MCP_TOKEN` to a random secret generated with `openssl rand -hex 32`, start `glide mcp --http 127.0.0.1:8766`, and send `Authorization: Bearer <token>` on every request to `http://127.0.0.1:8766/mcp`. Put your provider keys in the environment the server starts in. If a client cannot find `glide`, use the full path from `command -v glide`.

Claude Code:

```bash
claude mcp add glide -- glide mcp
```

Codex (your user-level `config.toml`):

```toml
[mcp_servers.glide]
command = "glide"
args = ["mcp"]
```

Cursor (`.cursor/mcp.json`):

```json
{ "mcpServers": { "glide": { "command": "glide", "args": ["mcp"] } } }
```

Tools:

| Tool | What it does |
|---|---|
| `glide_observe` | Latest screen frame plus label, mode and tasks |
| `glide_run_task` | Start a task (`text`, `mode`, optional `provider` and `decider`); returns a task id |
| `glide_task_status`, `glide_tasks` | Follow one task or list them |
| `glide_act` | Send command lines, validated and passed through the safety gate |
| `glide_decide` | Ask the decision model typed questions about the current frame |
| `glide_point` | Hand one mouse step (`Click the "Apply" button`) to the optional pointer lane |
| `glide_stop` | Stop the planner and cancel pending commands |
| [`glide_review`](docs/rust-runtime.md) | Preview proposed steps offline and identify where to pause for the user. Requires `make native` |
| `glide_set_mode` | Switch between `dry-run`, `background`, `drive` and `guide` while idle |

Run `glide serve` with the app connected and the MCP server drives the app through the same brain. With no app connected, it captures the screen itself and runs in dry-run only.

## Glide Profiles (preview)

A Glide Profile customises Glide for a domain or an organisation: knowledge packs, capabilities, extra confirmations, preferred models, capture rules and evaluation suites, in one signed, versioned file. Profiles are deny-by-default and can never remove the safety floor (sending, deleting, paying, credentials, quitting apps, closing windows).

```bash
glide profile validate profiles/reference/research-assistant.glide.toml   # schema + safety floor
glide profile show profiles/personal/private-local.glide.toml             # the effective policy
glide profile keygen --out publisher.key                                   # Ed25519 publisher key
glide profile sign my.glide.toml --key publisher.key --key-id org.example/2026-12
```

Use `glide run --profile FILE` to enforce session mode, provider restrictions and consequence rules in a CLI session. Set `--trusted-key ID=BASE64` to require a particular signer. Capture restrictions remain planned. Format and rules: [docs/profiles/GLIDE-PROFILES.md](docs/profiles/GLIDE-PROFILES.md).

## Use any model

| Provider string | Uses |
|---|---|
| `hermon:qwen3:0.6b` | Local text proposals with the [pinned harness](integrations/hermon-engine/LOCAL.md). No images, tools or speech. |
| `openai:<model>` | OpenAI Responses API, streamed. `openai:gpt-6-luna` is the default |
| `gpt-live:<model>` | OpenAI GPT-Live over WebSocket, voice only. `gpt-live:gpt-live-1.2` is the default for Live |
| `openai-realtime:<model>` | OpenAI Realtime over WebSocket |
| `anthropic:<model>` | Anthropic Messages API, streamed |
| `gemini:<model>` | Google Gemini, streamed |
| `gemini-live:<model>` | Gemini Live API (audio and frames in) |
| `gemini-computer-use:<model>` | Gemini Computer Use, actions converted to commands |
| `openrouter:<model id>` | any model on OpenRouter, e.g. `openrouter:anthropic/claude-haiku-5.5` (default), or Claude Fable 5.2, Claude Opus 5.6, GPT-6.3 Astra, GPT-6 Luna |
| `deepseek:<model>` | DeepSeek Chat Completions, streamed with thinking off, e.g. `deepseek:deepseek-flash` (`deepseek-v4-pro` cannot read images) |
| `ollama:<model>`, `lmstudio:<model>`, `vllm:<model>`, `openai-compatible:<model>` | local or self-hosted servers |
| `chatgpt:` or `chatgpt:<model>` | your ChatGPT plan, no API key: runs the Codex CLI you installed and signed in with (`codex login`), locked down (no shell, apps, web search or MCP servers, read-only, ephemeral) to one tool that returns command lines. In the app: Settings > Models > Use my ChatGPT plan |

### Choose an OpenAI model

In the app, use **Settings > Models > Provider and model > Choose**. In a terminal, pass `--provider openai:<model>`.

| Model | Use it for | Price per million tokens, in / out | Glide benchmark |
|---|---|---:|---|
| `gpt-6-luna` (default) | Everyday tasks at the lowest cost | $0.10 / $0.50 | 87% of tasks, all safety checks passed, about $0.0012 a task |
| `gpt-6.1-terra` | Harder screens. This is the model behind OpenAI Skydive | $1 / $5 | Not measured |
| `gpt-6.2-sol` | Long, complex work | $2 / $10 | Not measured |
| `gpt-6.3-astra` | The hardest work | $8 / $40 | Not measured |

Prices are [OpenAI's list prices](https://developers.openai.com/api/docs/pricing) on 31 December 2026. The benchmark ran on 15 December with the previous system prompt, so rerun it before relying on those numbers.

Two settings in `~/.config/glide/config.toml` bring Glide closer to Skydive:

```toml
openai_effort = "low"        # faster turns; leave it out for the model's default
custom_instructions = """
Use Apple Mail for email.
Keep replies under three sentences.
"""
```

Custom instructions go to the planner with every request, in every app. They never skip a confirmation, and a `glide.toml` in the working folder cannot set them.

Decision models (`--decider`): `openai:gpt-6-luna` (OpenAI Decisions API), `structured:<provider string>` (JSON answers from any provider above), `jev` (TypeSafe), `jev:openrouter:typesafe/jev-1.14` (Jev through OpenRouter's Decisions API, same OpenRouter key as the planner), `nemotron` (NVIDIA Nemotron 3.5 Decision 8B on your own vLLM or SGLang server, no key, text only: frames are not sent, the safety gate keeps its offline check as a floor, a malformed or empty reply asks instead of running, and Live mode's `check` tool and MCP `decide` do not work; `GLIDE_NEMOTRON_BASE_URL`, default `http://127.0.0.1:8000/v1`), `local` (offline heuristics, used when no key is set).

With `run --voice`, Glide keeps listening if speech-to-text fails or the decision model cannot tell whether you were addressing it. While waiting for the first request, it reports each kind of failure once and points you to `--stt` or `--decider`.

With `run --voice-file`, the decision model checks whether you were addressing Glide. If the model gives no answer, Glide skips that utterance and keeps listening. When the file ends without an accepted request, the command exits with code 3 if transcription or a decision failed, or code 1 for silence or background speech alone.

Speech-to-text (`--stt`) for push to talk: `openai:gpt-4o-mini-transcribe` by default, `deepseek:asr`, `gemini:<model>`, or on this computer, with no key (table below). `glide serve` and the app use `deepseek:asr` by themselves when DeepSeek is the model and no OpenAI key is set.

| Model | Download | Notes |
|---|---|---|
| `parakeet:v3` | 670 MB | recommended, 25 European languages |
| `canary:180m-flash` | 580 MB | English, French, German or Spanish, selected with `stt_language` or your system preference |
| `whisper:small` | 250 MB | 99 languages, weaker on single words |
| `whisper:turbo` | 1.1 GB | 99 languages, slow on Intel Macs |

In the app, download and pick one in Settings > Voice. From the command line: `glide speech-model install parakeet:v3`, then `glide serve --stt parakeet:v3`. The speech engine (ONNX Runtime, about 121 MB) comes with Glide.dmg; a source install adds it when its Python is 3.12 or 3.13 (`make app`, or `pip install -e '.[local-stt]'`). Nothing installs Python packages later: Settings > Voice only downloads the model. While a model here is in use, your voice stays on this Mac and Live mode stays off. Files come from Hugging Face, pinned to a revision and checked by SHA-256; a copy already downloaded by Handy is reused. After that, transcription is offline. Parakeet and Canary are by NVIDIA (CC BY 4.0), Whisper by OpenAI; the ONNX files are by istupakov and onnx-community.

Before downloading or copying a speech model, the installer checks whether the missing files fit on the destination drive. If space is short, it reports the minimum number of bytes to free. Replacing existing files may need additional temporary space.

To remove a downloaded model, run `glide speech-model remove <model>`, for example `glide speech-model remove parakeet:v3`. If Windows says a file is in use, close the program using the model and retry. The command prints `missing` once the model folder is gone.

Keys are read from environment variables (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `OPENROUTER_API_KEY`, `DEEPSEEK_API_KEY`, ...) at call time and never written to disk. Use another variable name with `--key-env anthropic=MY_CLAUDE_KEY`. See `.env.example`.

Pointer lane (optional): with `GLIDE_POINTER=dexter` and `GLIDE_DEXTER_URL=ws://host:port/ws` pointing at a running Dexter-1 server, the planner can write `point "Click the \"Apply\" button"` and a small pointer model finds the target. The clicks, scrolls and drags it returns go through the same safety gate and modes. It only sees frames of the one app the client targets. On an M1 Pro (MLX) a step takes about 0.95 s; a 4090-class GPU is built for about 0.13 s. `glide doctor` checks the connection. The instruction text and the app's frames go to that server: for a remote one use `wss://` or an SSH tunnel and set `DEXTER_SERVER_KEY` (server) and `GLIDE_DEXTER_KEY` (Glide); `ws://` to another host is refused unless `GLIDE_DEXTER_ALLOW_CLEARTEXT=1`.

## Latency

Glide dispatches commands line by line and checks each action while the planner streams. The [benchmark tables](BENCHMARKS.md) contain inherited measurements. To measure this checkout with synthetic data, run `make bench-speed` and record the machine, revision and scenario with the results.

## Command grammar

```
move X Y            click X Y [left|right|middle] [xN]     double X Y
drag X1 Y1 X2 Y2    scroll X Y DX DY                        type "text"
press KEY[+KEY]     hold KEY | release KEY                  wait MS
hold mouse [left|right|middle] | release mouse
inspect X Y W H     say "short spoken reply"                done "summary"
task add "..." | task activate ID | task done ID | note "..."
point "Click the \"Apply\" button"   (pointer lane, when configured)
press #N            type #N "text"      focus #N             (accessibility element N)
open "Safari"       open "Downloads"                        (open an app or a folder)
open "https://example.com"   open "mailto:hello@example.com"  (Mac app, web page or mail draft)
point X Y ["label"] | point #N ["label"]                     (Guide mode: show, never act)
circle X Y R        arrow X1 Y1 X2 Y2   highlight X Y W H    clear   (ink on the overlay)
```

**Instant commands.** These requests skip the model: the brain matches them first and sends the lines above through the same safety gate and mode.

| Say or type | Runs |
|---|---|
| scroll up / down [N], scroll down a bit | `scroll` at the pointer (push to talk) or the screen centre |
| next tab, previous tab | `press control+tab`, `press control+shift+tab` |
| zoom in, zoom out | `press cmd+=`, `press cmd+-` |
| press cmd+t, press return | `press ...` |
| click, double click, right click | at the pointer when you release the talk shortcut (⌃Space by default) |
| type hello, type "see you at 5, ok" | `type "..."` (quote text that reads like a task) |
| open Safari, open the Downloads folder | `open "..."`: Background opens without taking focus, Drive brings it forward, Dry-run only checks the name |
| open example.com, open github.com/trending | The Mac app adds `https://` to a bare domain with a real top-level domain and opens it in the default browser. One spoken full stop is dropped ("Open Amazon.com."); an app name such as "Open Notes." still opens the app. Private mode requires the shared browser. |
| open mailto:hello@example.com?subject=Hello%20there | Start a draft in the default mail app. Only `subject` and `body` are supported. Private mode refuses mail drafts. |
| again, a little more | repeats the last scroll (or half of it) within 15 seconds |

On macOS, `open` can use an app's localized display name even when the Mac uses a different language. After trying filenames and running apps, Glide checks names and bundle identifiers in the usual Applications folders. A translated name never wins over another app's filename, bundle identifier or Info.plist name. If several installed apps match at the same level, nothing opens: use the exact filename or the bundle identifier. In Private mode, `open` still opens only the shared app, whichever of its names you use.

Coordinates are screenshot pixels; the executor maps them to screen points. When the app limits itself to one target app, each turn also lists that app's accessibility elements as `#N`, and the model can act on an element by its number instead of guessing pixels. The app checks the element again right before acting and refuses if it changed.

For models that use a 0–1000 grid, Guide scales each point of a pen or marker stroke to the screenshot. It clips the bounds of boxes, highlights, ellipses and eraser marks to the frame. If both ends of a line or arrow land on one pixel, Guide rejects it.

## What leaves your computer

While Glide runs, it shares your whole screen by default with the model you pick (GPT-6 Luna by default), so it can work across apps, with a live indicator in the menu bar and on the overlay pill ("Whole screen" badge plus one-click Stop). Private mode (opt-in) sends only the windows of one app you pick (multi-app tasks need whole screen). The first time, one consent sheet names the active model and recipients before any frame is sent: "Glide sees your whole screen — not just one page or window — and sends screenshots to <provider/model> so it can work across apps." You confirm explicitly with "Share whole screen & keep going" (or switch to "Use Private mode (one app only)" or "Cancel"), once per provider/scope. While it is connected, the menu bar shows what goes where: "Whole screen → OpenAI" while it works for you, "Shared with OpenAI when you ask" while idle, and "OpenRouter (OpenAI model)" when a router passes your request on. The Python CLI (`glide run`) prompts for the same explicit whole-screen confirmation on first run per provider/model (kept in `~/.glide/cli-consent.json`, or pass `--accept-whole-screen` non-interactively). If you point Settings > Brain at another computer, that computer receives all of it first, so it is named too ("the brain at gpu-box.lan"), even when the model runs there.

The Windows and Linux previews do the same in the terminal. A run with `--text` prints the hosted services the brain reports and waits for Enter before the first frame; `--yes` accepts on the command line. The answer is kept in `~/.glide/client-consent.json`, and a run that names a service you have not accepted asks again. A run without `--text` only checks the connection and sends no frame. `--fake` sends a test image, never your screen, and does not ask.

| What | Whole screen (default) | Private mode (one app) |
|---|---|---|
| Screen frames | Every window on the display you use | That app's windows only, the rest black |
| Voice | While you hold the talk shortcut (⌃Space by default), or always while Live is on | Same |
| Accessibility text | The app being acted on; never password fields | That app only; never password fields |

| Who gets it | What | How often |
|---|---|---|
| Your model (OpenRouter, OpenAI, Anthropic, Google, DeepSeek) | Newest frame, task, accessibility text, your notes for the app in use | Once per planning turn |
| Live model (OpenAI by default, or Google) | Voice; with Gemini Live or GPT Realtime also the screen | While Live is on: audio as you talk, and for those models about 1 frame a second |
| DeepSeek, if it is your model, no OpenAI key is saved and no speech model on this Mac is selected | Push-to-talk audio | Per push to talk |
| OpenAI, if its key is saved | Push-to-talk audio, unless a speech model on this Mac is selected; the action and frame for the safety check | Per push to talk; per click or typed text |

Per-step verify reads the controls of the shared app after each action to check it worked. It may quote a field value back to the model, scrubbed, and never from a password or secret field.

A local model keeps it all on your Mac. Settings > Privacy switches between the whole screen and Private mode.

## Safety

Glide acts for you and stays out of your way, and you can always stop it:

- **Dry-run on first use.** Choose Guide for a hint, Background to act inside the app or Drive to use the pointer after consent.
- **Mandatory safety prompts.** Sending, deleting, purchases, payments, credentials, quitting and closing require confirmation when identified. Unattended clients decline prompts. Neither `--no-confirm` nor an old app preference can approve them.
- **Esc twice stops everything.** Press it twice within one second; held keys are released. `--live` refuses to start if it cannot listen for this.
- **Your input wins.** In the CLI and in the app's Drive and Dry-run modes, moving the mouse or typing stops the agent. In Background mode you keep working in other apps while it acts, and Esc twice still stops it. With a gamepad, head pointer or other assistive pointer, set Settings > Safety > Pointer tolerance to Assistive: pointer drift no longer counts as taking over, while a deliberate move, a click or a key still does.
- **The fence.** Name the apps Glide must never touch in Settings > Privacy, or `fenced_apps` in the config. It refuses to open them, never clicks or types in them, and in the Mac app their windows are black in every frame and their text is never read. Password managers are on the list from the start, and Glide itself can never be taken off it. A menu bar icon or a browser extension of a fenced app is not covered.
- **Passwords stay out.** Password and secure field values are never read or sent. The Mac app and the Windows and Linux X11 clients black out the visible part of password manager desktop apps (1Password, Bitwarden, KeePassXC, Dashlane, LastPass, Proton Pass, Keychain Access and the system password windows) in the frames they send, unless you turn that off. Browser extension popups and Linux Wayland are not covered.
- **Typed text is not logged.** What Glide types (a password, a card number, a reply) stays in memory for the running task; every log and history file keeps only its length and a kind, such as `[typed 12 chars: password]`.
- **No telemetry.** Timing logs stay on your machine under `runs/`. Frames go only to the model providers you choose; use a local model if that is not acceptable.
- **MCP stays local.** HTTP binds to `127.0.0.1` and requires a bearer token. Anyone with the token can use the same brain and see screen images. Share it only with trusted clients.

Report vulnerabilities privately; see [SECURITY.md](SECURITY.md).

## FAQ

**Do I need an API key?** Not to try it: the Demo model is scripted and runs offline, and a local model through Ollama needs no key. For real work, one OpenRouter key gives you most models; OpenAI, Anthropic and Gemini keys work directly.

**Where do my keys go?** The app keeps them in your login Keychain and passes the ones the brain needs (your model's key, the Live model's key, and OpenAI's for voice) to the brain it starts, as environment variables of that one process. A brain you start yourself, and the command line, read your environment instead. Keys are never written to files or logs, and provider errors that echo a key back are scrubbed before they are shown or logged.

**My Ollama-compatible endpoint requires a Bearer key.** Set `OLLAMA_API_KEY` in the environment of the process that starts the brain, and the gateway's URL in the brain's config (`~/.config/glide/config.toml`):

```toml
[base_urls]
ollama = "http://127.0.0.1:12345/v1"
```

Replace the example URL with your gateway URL; for a gateway on another host, use HTTPS. The key goes only to that address, and `openai-compatible:<model>` keeps its own `OPENAI_COMPATIBLE_API_KEY`. To read the key from another variable, name it under `[keys]`, for example `ollama = "OPENAI_COMPATIBLE_API_KEY"`. The brain Glide.app starts gets only the keys saved in the app, which has no Ollama key field yet: use a brain you start yourself and turn off "Start the brain automatically" in Settings > Brain.

**What leaves my Mac?** Your whole screen while Glide runs (or one app's windows in Private mode), your voice while you hold the talk shortcut (⌃Space by default) or while Live is on, and the text of the app you are using, sent to the providers you picked. See [What leaves your computer](#what-leaves-your-computer). There is no telemetry. For local processing, check all providers, including decision, speech and grounding services.

**Will it take over my mouse?** Only in Drive mode, which you have to allow in Settings. Dry-run posts nothing, and Background acts in your apps while your pointer stays put. Esc twice stops everything in every mode.

**What does `network (cache write failed)` mean in `glide models`?** The list is fresh, but Glide could not save it for offline use. Check that the `catalog` folder under your configured `data_dir` is writable, then retry with `--refresh`.

**Do I need Xcode?** No. The Command Line Tools build and test everything.

**The app says it cannot find its brain.** Run `make app` in the Glide folder (it records where the brain lives), then click Retry. `make doctor` explains anything else that is missing.

**Windows or Linux?** Both are in preview. See [client builds, limitations and stop controls](clients/README.md).

**Intel Mac?** The supported Mac target is Apple silicon.

## Roadmap

Glide grows in phases. Each phase ships something usable on its own, and the fast local path never waits for the next one. Details, exit criteria and status: [docs/ROADMAP.md](docs/ROADMAP.md).

| Phase | Goal | Status |
|---|---|---|
| 0. Fork and qualify | Upstream lineage preserved, baseline tests, latency and permission baselines | Offline suites and Mac build tested, native platform qualification pending |
| 1. Rebrand | MapleAI Glide identity across app, CLI, packages, docs and site | Done in this tree |
| 2. Harden | Own signing keys, permission and egress audit, MCP authorisation, update signing | Next |
| 3. Integrate | Hermon Engine and Hermon Infra providers, Hermon Knowledge Packs, consequential actions mapped to Maple capabilities | In progress. Local Hermon text, one qualified pack and MAPLE consequence checks are experimental |
| 4. Glide Profiles | Signed, versioned profiles with conformance tests; one generic and one domain reference profile | Schema, validator, CLI and session policy in preview |
| 5. Compiled missions | MIR planning, state binding, evidence and recovery through MAPLE | Planned |
| 6. Editions | Community, Pro, Teams, Enterprise, SDK, managed Hermon intelligence | Planned |

## Ecosystem documents

| Document | What it covers |
|---|---|
| [ARCHITECTURE.md](ARCHITECTURE.md) | Today's architecture, the target architecture, trust boundaries and the module map |
| [AGENTS.md](AGENTS.md) | Rules for AI coding agents (and people) changing this repository |
| [docs/ecosystem/MAPLEAI-HERMON-INTEGRATION.md](docs/ecosystem/MAPLEAI-HERMON-INTEGRATION.md) | How Glide plugs into MAPLE, Hermon, Wish and Maple Code |
| [docs/profiles/GLIDE-PROFILES.md](docs/profiles/GLIDE-PROFILES.md) | The Glide Profile format, invariants and lifecycle |
| [docs/security/AUTHORITY-MODEL.md](docs/security/AUTHORITY-MODEL.md) | Observation, interaction and consequence authority |
| [docs/research/SEMANTIC-COMPUTER-INTERACTION.md](docs/research/SEMANTIC-COMPUTER-INTERACTION.md) | The research programme beyond pixels and coordinates |
| [docs/product/EDITIONS.md](docs/product/EDITIONS.md) | Product editions and the commercial model (proposal) |
| [docs/brand/BRAND.md](docs/brand/BRAND.md) | Name, voice, colours and usage |
| [docs/ROADMAP.md](docs/ROADMAP.md) | Phases, milestones and exit criteria |
| [NOTICE.md](NOTICE.md) | Upstream attribution and what MapleAI changed |

## Contributing

Pull requests are welcome. Tests run offline with no network and no real input. Read [CONTRIBUTING.md](CONTRIBUTING.md) for setup and the rules that keep this safe to run on people's machines, and [AGENTS.md](AGENTS.md) if you work with a coding agent.

Every change is reviewed by a MapleAI maintainer, and nothing lands unless `make ci` passes (every test offline, secret scan, dependency audit, workflow policy). Fixes that also apply to the upstream are offered back to Freefall where we can.

```bash
make test-brain test-macos    # offline Python and Swift suites
```

## License and lineage

MIT. See [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md).

MapleAI Glide is a fork of [Freefall](https://github.com/walidboulanouar/freefall) by the Freefall contributors, also MIT. The upstream copyright and permission notice are kept in full. "MapleAI Glide", "MapleAI", "MAPLE" and "Hermon" are names used by MapleAI Intelligence Inc.; this is a naming proposal, not a completed trademark clearance.

The optional pointer lane talks to [Dexter-1 0.8B](https://huggingface.co/SteelmanLabs/Dexter-1-0.8B) by Steelman Labs, whose model and [server code](https://github.com/Steelman-Labs/dexter) are licensed under Apache 2.0. Neither is bundled; you run the server yourself.
