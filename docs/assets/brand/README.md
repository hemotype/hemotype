# Hemotype brand

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="banner-dark.svg">
  <img src="banner-light.svg" alt="Hemotype logo: a smiling blood drop with angle-bracket eyes, the word hemotype, and the tagline Typed web APIs for Blood." width="640">
</picture>

Tagline: **Typed web APIs for Blood.**

## Files

| File | Use |
| --- | --- |
| `logo.svg`, `logo-dark.svg` | Hemo + wordmark, for light and dark pages |
| `mark.svg`, `mark-dark.svg` | Hemo alone (avatars, small spots) |
| `banner-light.svg`, `banner-dark.svg` | 1280x320 header with tagline |
| `favicon.svg`, `favicon-32.png` | Simplified Hemo (drop and eyes only) |
| `social-preview.png` | 1280x640, dark, for the repository social preview |
| `mascot.svg`, `mascot-dark.svg` | Hemo with a second highlight, for docs pages |
| `tokens.json` | Colours, checked with `contrast.py` |

On GitHub, switch by theme:

```html
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/brand/logo-dark.svg">
  <img src="docs/assets/brand/logo.svg" alt="Hemotype" width="290">
</picture>
```

## Name

- Prose and images: **Hemotype**.
- Code, CLI, package names, URLs: `hemotype`. The lowercase monospace wordmark is the only place the lowercase
  name appears in a logo, like a code identifier.
- Never "HemoType", "hemoType" or "Hemo Type".
- Never describe Hemotype as a copy, clone, replica or port of FastAPI. Write "similar to FastAPI".

## Hemo is the mark and the mascot

Hemo, a friendly blood drop with `< >` eyes and a smile, is the logo mark. The same character is the mascot.

- Show the full lockup (Hemo + wordmark) in README headers, banners, the social preview and docs home.
- Show the wordmark alone only where a face would be noise, such as a one-line text footer. Prefer the lockup.
- Show Hemo alone (mark) where the name is already next to it: avatars, docs sidebar, list bullets.
- Use the mascot files in README headers and docs pages (empty states, tutorials, "next step" cards).
- Never use Hemo in error messages, problem details or logs. Errors stay plain.
- At 16 px use `favicon.svg`: drop and eyes only, no smile, no highlight.

## Clear space and sizes

- Clear space: half the drop's width on every side.
- Minimum size: lockup 120 px wide; mark 24 px high (use the favicon below that); favicon 16 px.
- Do not stretch, rotate, recolour or add shadows. Do not change the eyes to anything but `< >`.

## Colours

| Role | Hex | On | Contrast |
| --- | --- | --- | --- |
| Drop on dark | `#F2493B` | `#0d1117` | 5.22:1 |
| Drop on light | `#C62A1D` | `#ffffff` | 5.60:1 |
| Ink on light | `#1C1917` | `#ffffff` | 17.49:1 |
| Ink on dark | `#FAFAF9` | `#0d1117` | 18.12:1 |
| Muted on light (tagline) | `#57534E` | `#ffffff` | 7.63:1 |
| Muted on dark (tagline) | `#A8A29E` | `#0d1117` | 7.50:1 |
| Eyes and mouth, dark | `#0d1117` | `#F2493B` | 5.22:1 |
| Eyes and mouth, light | `#ffffff` | `#C62A1D` | 5.60:1 |

The red stays away from Blood's own crimson (`#dc1f3a` on `#0a0a0a`) and from FastAPI's teal (`#009688`). Do not use them.

Do: use the dark drop on dark backgrounds and the light drop on light ones.
Don't: put `#F2493B` on white (3.6:1 only) or `#C62A1D` on near-black.

## Fonts

Text in the SVGs is converted to outlines, so it renders the same everywhere.

- Wordmark: JetBrains Mono Bold, SIL OFL 1.1, https://github.com/JetBrains/JetBrainsMono
- Tagline: Inter Medium, SIL OFL 1.1, https://github.com/rsms/inter (v3.19)

No Apple system fonts are embedded.

## Voice

Direct, not curt. Exact, not pedantic. Warm, not chatty.

| Do | Don't |
| --- | --- |
| "Run `hemotype dev`, then open `/docs`." | "Simply start the server." |
| "The request body must have an `id` integer." | "Invalid input." |
| "Startup time is measured in the benchmark report (link)." | "Blazing fast startup." |
| "This is not supported yet. See the limits page." | "Per RFC 9110 section 15.5.1, the semantics of..." |
| "Nice, the server is up." (once, in a tutorial) | "Awesome!!! You're going to love this, let's dive in!" |

Short sentences. Every claim has a link, a test name or a number. No superlatives.

## Regenerate

```sh
python3 scripts/render_brand.py     # social-preview.png and favicon-32.png from the SVGs
```

The SVGs come from `scripts/build_brand_svgs.py` (needs `fonttools` and the two fonts in `FONT_DIR`):

```sh
FONT_DIR=/path/to/fonts uv run --with fonttools python3 scripts/build_brand_svgs.py
```

Tests: `uv run --with pillow python3 scripts/test_render_brand.py`.
