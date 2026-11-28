# TextPrism Visual Richness Enhancement Plan

> **Created**: 2026-11-28T15:57:00+02:00  
> **Updated**: 2026-11-28T16:20:00+02:00  
> **Status**: Implemented (All 7 Non-Conflicting Layers Applied)

---

## Problem Statement

TextPrism's output currently feels like **text decorated with small badges** rather than an **illustrated, interactive visual document**. The root causes are:

1. The LLM picks keywords blindly — it has no visibility into the 77,944 available assets.
2. Weak/generic keywords often resolve to monochrome outlines instead of vibrant Tier-A assets.
3. All icons render at a uniform tiny size (28–48px) as `<img>` tags — vibrant SVGs are barely visible.
4. The HTML output is static — no hover details, no animations, no collapsible drilldown, no lightbox, and static Mermaid containers.
5. The color palette is hardcoded — a document about "nature" looks identical to one about "security".
6. Every section uses the identical linear card layout, and the SDK `to_html()` overlay only has one basic layout.

---

## 7 Independent, Non-Conflicting Layers

```
Layer 1: Lexicon Vocabulary Injection       → LLM picks BETTER keywords
Layer 2: Vibrancy Auto-Upgrade              → Engine UPGRADES weak keywords
Layer 3: Hero Illustrations, Tiers & SVG    → Icons become crisp ILLUSTRATIONS
Layer 4: Interactive UI & Print-Safe Motion → Output feels ALIVE (PDF-safe)
Layer 5: Topic-Adaptive Color Theming       → Each document gets its own PALETTE
Layer 6: Magazine Layout Variants           → Sections alternate visual rhythm
Layer 7: SDK Overlay Themes & Dark Mode     → Rich themes for `result.to_html()`
```

### Conflict Matrix — Zero Conflicts ✅

| | L1 Vocab | L2 Upgrade | L3 Heroes/SVG | L4 Interactive | L5 Colors | L6 Layouts | L7 SDK Themes |
|---|---|---|---|---|---|---|---|
| **L1 Vocab** | — | Complements | ✅ | ✅ | ✅ | ✅ | ✅ |
| **L2 Upgrade** | Complements | — | ✅ | ✅ | ✅ | ✅ | ✅ |
| **L3 Heroes/SVG** | ✅ | ✅ | — | ✅ | ✅ | ✅ | ✅ |
| **L4 Interactive** | ✅ | ✅ | ✅ | — | ✅ | ✅ | ✅ |
| **L5 Colors** | ✅ | ✅ | ✅ | ✅ | — | ✅ | ✅ |
| **L6 Layouts** | ✅ | ✅ | ✅ | ✅ | ✅ | — | ✅ |
| **L7 SDK Themes** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |

---

## Layer 1: Lexicon Vocabulary Injection

**Files:** `src/emoji_engine.py`, `src/app.py`

1. Add `EmojiEngine.get_top_vibrant_keywords(n=150)` — scans `clipart_index`, scores paths via `_score_clipart_path()`, filters clean single/two-word concepts, and caches the top `n` keywords at startup.
2. In `/magic-prompt/unified` (and `/magic-prompt/map`), append a `PREFERRED VISUAL KEYWORDS` hint block so the LLM naturally selects words that map to rich Tier-A illustrations.

---

## Layer 2: Vibrancy Auto-Upgrade

**Files:** `src/emoji_engine.py`, `src/app.py`

1. Add `EmojiEngine.upgrade_vibrancy(word, current_result)` — if the matched asset's `visual_score < 60` (monochrome/outline), check an expanded synonym map (e.g., `lock -> shield_color, security`, `document -> scroll_color, page_facing_up_color`, `speed -> rocket, lightning`) and swap if a candidate scores higher.
2. Apply automatically in `lookup()` (when `prefer='vivid'`) or as a post-lookup pass in `parse_hybrid_to_visual_data()`.

---

## Layer 3: Hero Illustrations, Icon Size Tiers & Inline SVG

**Files:** `src/emoji_engine.py`, `textprism/core.py`, `templates/explanation.html`, `textprism/renderers/html.py`

1. **Icon Size Tiers (CSS)**:
   - `.icon-hero`: 120–160px featured section illustration
   - `.icon-title`: 56px document title icons
   - `.icon-sentence`: 36px inline sentence icons
   - `.icon-bullet`: 24px bullet icons
2. **Section Hero Illustration**: Promote the highest-vibrancy `title_icon` in each section to a large hero illustration alongside/above the section header.
3. **Inline SVG Support**: Add a helper to safely sanitize and inline local `.svg` icon markup (stripping `<script>` / `on*` handlers, preserving `viewBox`) so SVGs scale crisply and support CSS hover/theme styling, with `<img>` fallback for PNGs.

---

## Layer 4: Interactive UI & Print-Safe Animations

**Files:** `templates/explanation.html`, `textprism/renderers/html.py`

1. **Scroll-Triggered Fade-In**: `IntersectionObserver` adds `.visible` to `.section-block` / `.tp-row` (with fallback so content is immediately visible if JS is disabled).
2. **Hover-to-Reveal & Zoom**: Sentence icons scale up smoothly on hover and display a tooltip pill with the keyword & asset tier.
3. **Collapsible Section Drilldown**: Section headers include a toggle button/chevron; first 2 sections open by default, remaining sections toggleable (plus "Expand All / Collapse All" control).
4. **Click-to-Zoom Lightbox**: Clicking any hero or sentence illustration opens a native `<dialog>` modal showing the SVG/PNG at large scale with its keyword metadata.
5. **Interactive Mermaid Controls**: Add zoom in / zoom out / reset buttons on `.mermaid-container` blocks and enable Mermaid `securityLevel: 'loose'` click support.
6. **Print/PDF Safety (`@media print`)**: Force `opacity: 1 !important; transform: none !important;` and force all collapsed sections expanded in print mode so Playwright PDF exports remain 100% intact.

---

## Layer 5: Topic-Adaptive Color Theming

**Files:** `src/app.py`, `templates/explanation.html`, `textprism/core.py`, `textprism/renderers/html.py`

1. Define a shared `TOPIC_THEMES` palette map (`crimson` for security, `forest` for nature, `cyber` for tech/AI, `gold` for finance/business, `lab` for science, `clinical` for health, `cosmos` for space, `vibrant` default).
2. Match document/explanation keywords against theme keywords to pick the best theme.
3. Inject chosen CSS variables (`--accent`, `--accent-vibrant`, `--accent2`, `--bg-tint`) into `:root` in both `explanation.html` and SDK `to_html()`.

---

## Layer 6: Magazine Layout Variants

**Files:** `templates/explanation.html`, `src/app.py`

1. Assign a layout variant per section based on content & index:
   - `layout-hero-left`: Large hero illustration floated left, text & sentences beside it
   - `layout-diagram-top`: Full-width Mermaid/ASCII/SVG diagram banner first, text below
   - `layout-callout-split`: Visual card with tinted accent background for short/high-density sections
2. All variants share the same section data structure and collapse/print rules.

---

## Layer 7: SDK Overlay Themes & Dark Mode

**Files:** `textprism/overlay.py`, `textprism/renderers/html.py`

1. Add `theme: str = "magazine"` parameter to `OverlayResult.to_html(title=..., standalone=True, theme="magazine")`.
2. Supported themes:
   - `magazine` (default): Rich illustrated cards, hero icon per paragraph, topic-adaptive accents, animations & lightbox
   - `dark`: Deep slate background with glowing topic accents
   - `dashboard`: Compact grid cards with prominent metrics/diagrams
   - `minimal`: Clean, lightweight two-column layout
3. Non-destructive guarantee remains 100% unchanged (`result.original_text` byte-identical, `.tp-original` untouched).

---

## Implementation Order

```
Step 1 → Layer 1 & 2: Lexicon Vocabulary Injection + Vibrancy Auto-Upgrade   [src/emoji_engine.py, src/app.py]
Step 2 → Layer 5: Topic-Adaptive Color Theming                               [src/app.py, textprism/core.py]
Step 3 → Layer 3 & 6: Hero Illustrations, Inline SVG & Magazine Layouts      [templates/explanation.html, src/app.py]
Step 4 → Layer 4: Interactive CSS/JS (Scroll, Hover, Collapse, Lightbox, Mermaid) [templates/explanation.html]
Step 5 → Layer 7: SDK Overlay Rich Themes, Hero Icons & Dark Mode            [textprism/overlay.py, textprism/renderers/html.py]
Step 6 → Comprehensive Tests                                                 [tests/test_comprehensive_suite.py]
```

---

## Success Criteria

1. ✅ LLM prompts include 150+ curated high-vibrancy keywords from the lexicon
2. ✅ Weak/monochrome keyword matches auto-upgrade to higher-vibrancy alternatives
3. ✅ Section hero illustrations render at ≥120px with crisp inline SVG support
4. ✅ Sections have magazine layout variety, fade-in on scroll, hover zoom/tooltips, collapsible drilldown, `<dialog>` lightbox, and Mermaid zoom controls
5. ✅ `@media print` forces all sections visible and expanded for clean Playwright PDF export
6. ✅ Different document topics produce distinct color palettes
7. ✅ SDK `result.to_html(theme=...)` supports `magazine`, `dark`, `dashboard`, and `minimal` themes while preserving `original_text` byte-for-byte
8. ✅ All existing and new pytest tests pass
