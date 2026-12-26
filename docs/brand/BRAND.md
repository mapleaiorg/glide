# MapleAI Glide brand kit

![Speak. See. Act.](../og.png)

Glide helps you operate desktop apps by voice or text. Preview the plan, ask for guidance or let Glide act with your permission.

## Name and voice

Use **MapleAI Glide** in titles and on first mention, then **Glide**. Keep the command `glide`, distribution `maple-glide`, bundle IDs `org.mapleai.glide.*` and environment prefix `GLIDE_`. The Mac app is Glide.app.

Use “Preview the plan” for Dry-run and “Show me where” for Guide. Explain which provider receives frames before inviting someone to share. Keep the live pointer’s tip aligned to the target. Render new screenshots using synthetic onboarding data.

The Mac companion and its Dock tile use the rounded [MapleSignal](../../app/Sources/GlideApp/MapleSignal.swift) with a folded pointer. To refresh the [Dock artwork](../../assets/glide-dock.png), run `GLIDE_REQUEST_PREVIEW=/tmp app/scripts/test.sh --filter mapleSignalRendersAsADockTile`, copy the resulting `dock.png` to `assets/glide-dock.png`, then run `swift app/scripts/make_icon.swift`. The small menu mark and website retain the flat maple leaf. Keep [credits](../../NOTICE.md) with redistributed software. Trademark clearance remains open.

## Artwork

The paper plane in the maple leaf points toward the next action. Keep the space inside the leaf clear. Keep clear space of at least one quarter of the mark’s width. For small placements use the mark alone. Use the PNG exports to preserve exact text metrics. Use the SVG artwork for scaling, with Helvetica Neue or Arial available.

| Placement | Artwork |
|---|---|
| Symbol | [Vector](glide-mark.svg) · [App icon](glide-icon.png) |
| On light | [SVG](glide-on-light.svg) · [PNG](glide-on-light.png) |
| On dark | [SVG](glide-on-dark.svg) · [PNG](glide-on-dark.png) |
| Social preview or slide cover | [SVG](glide-cover.svg) · [1280 × 640 PNG](../og.png) |

## Color

| Name | Value | Role |
|---|---|---|
| Ink | `#12131B` | Headings and dark surfaces |
| Maple | `#D42A40` | Links on paper |
| Coral | `#FF6265` | Highlights on ink |
| Ember | `#FF864C` | Illustration details |
| Paper | `#FFFAF6` | Light surfaces |

Open [the download page](index.html) locally for a visual overview.
