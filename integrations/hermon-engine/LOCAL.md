# Maple Glide and Hermon local inference

## Preview · native server

Set `provider = "hermon-native:qwen3:0.6b"` for an installed Hermon alias.
The Python brain checks the alias with `/native/api/show` before sending text
or frames. Frames require advertised vision support. The model receives
the prompt and any permitted images through `/native/v1/chat/completions`
on this Mac. No downloaded models, forwarded cloud keys or alternate routes.
The default address is `http://127.0.0.1:11435/native/v1`. To use another
local port, change just the port in `GLIDE_HERMON_NATIVE_BASE_URL`.

The model proposes text. Review, dry run and execution rules are unchanged.
Select this route under `local-only` or an unrestricted profile. The
`hermon-only` policy remains restricted to the pinned SDK harness below.
Offline tests simulate the server. Live screen control is outside this check.

## Experimental · pinned local text harness

Experimental. Use the Hermon Python SDK 0.1.0 from the recorded Hermon revision with the local CPU harness. The operator supplies read-only SDK, native provider and GGUF paths. Pin the SDK source and use its discovery check for the exact Qwen3 model and digest. No provider fallback, network, media, tools or service secrets. The 512-token reference context supports short proposals. Unbounded desktop planning is outside qualification.

The [proposal](../../protocol/stock-proposal.v1.json) must match the resolved integer and pinned capability. A complete SDK response and an independent decision are required before any change. A model never supplies authority, identity, target, policy, state or an executable plan.
