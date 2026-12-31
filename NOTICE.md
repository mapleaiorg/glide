# NOTICE

MapleAI Glide
Copyright (c) 2026 MapleAI Intelligence Inc. and Maple Glide contributors

This product is a fork of, and includes software developed by, the
**Freefall** project:

- Project: Freefall, an open-source voice and screen computer-use agent
- Source: https://github.com/walidboulanouar/freefall
- Copyright (c) 2026 Freefall contributors
- License: MIT (the full text is in [LICENSE](LICENSE) and is kept unchanged
  apart from the added contributor copyright lines)
- Forked at: upstream `main`, commit `67d375713405aab12cea4bc5eadab121d822af71`
  (18 December 2026), shortly after the upstream v0.3.0 release of
  17 December 2026
- Last merged from upstream: `main`, commit
  `fa158a33c32015ba89e0bc81e23e38678ca09824` (30 December 2026, v0.6.0)

The upstream's copyright notice and permission notice are preserved, as the MIT
License requires. The upstream's git history is preserved in this repository,
so every line that came from Freefall can be traced to its original commit with
`git log` and `git blame`.

## What MapleAI changed

The fork keeps the upstream's working implementation: the perception, planning,
decision, safety gate and execution stack, the macOS app, the Windows and Linux
clients, the protocol and the tests. MapleAI's changes are tracked in git and
summarised here.

### Phase 1: rebrand (this tree)

- Product name Freefall became **MapleAI Glide** ("Glide" for short) across the
  macOS app, the command line, packages, installers, the website and the docs.
- Code identifiers: the Python package `freefall` is now `glide` (distribution
  `maple-glide`, command `glide`); Swift targets `FreefallCore`,
  `FreefallClient`, `FreefallApp` and `freefall-client` are now `GlideCore`,
  `GlideClient`, `GlideApp` and `glide-client`; Rust crates `freefall-*` are now
  `glide-*`; environment variables `FREEFALL_*` are now `GLIDE_*`; the data
  folders `~/.freefall` and `~/Library/Application Support/Freefall` are now
  `~/.glide` and `~/Library/Application Support/Glide`.
- Bundle and package identifiers moved from `ai.freefall.*` to
  `org.mapleai.glide.*`. The Windows installer has new upgrade and component
  GUIDs, so MapleAI Glide installs side by side with Freefall and never upgrades
  or removes it.
- Repository, release, update and website addresses moved from
  `walidboulanouar/freefall` to `mapleaiorg/glide`.
- The upstream's sponsor placement and the upstream site's search-engine
  verification file were removed; they belong to the upstream.
- Parts that concern the upstream project itself are left out of each merge: its
  sponsors page and issue form, its list of look-alike sites, its website's
  Linux landing page, and the bot that closes pull requests without a demo video.
- Upstream release notes were moved, unchanged, to
  [docs/upstream/freefall-release-notes/](docs/upstream/freefall-release-notes/).

### MapleAI additions

- Ecosystem documentation: [ARCHITECTURE.md](ARCHITECTURE.md),
  [AGENTS.md](AGENTS.md), [docs/ROADMAP.md](docs/ROADMAP.md) and the documents
  under `docs/ecosystem`, `docs/profiles`, `docs/security`, `docs/research`,
  `docs/product` and `docs/brand`.
- **Glide Profiles** preview: a versioned profile format, its JSON Schema, a
  validator that enforces the safety floor, the `glide profile` command and
  reference profiles under [profiles/](profiles/).
- Integration contracts for MAPLE and Hermon under
  [integrations/](integrations/).
- New MapleAI Glide logo, favicon and Linux icon.

## Things that still carry upstream state

- `src/glide/update_keys.json` ships with no update-signing key, as it did
  upstream, so `glide update` verifies and installs nothing. MapleAI Glide
  releases need MapleAI's own Ed25519 key (kept off GitHub) before built-in
  updates work. This is the first task of roadmap phase 2.
- The Mac screenshots use synthetic onboarding scenes. The brand kit and interactive mode preview are original to this fork.
- [BENCHMARKS.md](BENCHMARKS.md) includes upstream measurements. Re-run them on the target build before making performance claims.

## Shared contributions

Guide coaching, safer startup behavior and related tests incorporate work from [LFNU Praxis](https://github.com/lfnu/praxis/commit/d3ed8d1), a downstream fork of Glide. Copyright (c) 2026 LFNU Praxis contributors, MIT. The desktop and runtime remain MapleAI Glide. University profiles, integrations and branding stay downstream.

## Third-party components

Third-party dependencies keep their own licenses. Python dependencies are
pinned in `pyproject.toml` and hashed in `scripts/brain-lock*.txt`; Rust
dependencies are pinned in `clients/Cargo.toml` and `clients/Cargo.lock` and
checked by `cargo-deny` (`clients/deny.toml`). The optional pointer lane talks
to Dexter-1 by Steelman Labs (Apache 2.0), which is not bundled. Optional
on-device speech models (NVIDIA Parakeet and Canary, CC BY 4.0; OpenAI Whisper,
MIT) are downloaded by the user and are not bundled.

## Names

"MapleAI Glide", "MapleAI", "MAPLE" and "Hermon" are names used by MapleAI
Intelligence Inc. "Freefall" is the name of the upstream project and is used
here only to credit it. Nothing in this repository implies that the Freefall
contributors endorse MapleAI Glide.
