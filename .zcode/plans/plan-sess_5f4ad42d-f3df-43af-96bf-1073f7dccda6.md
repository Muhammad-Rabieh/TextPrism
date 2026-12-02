# Implementation Plan: `Auto` (AI-Decides) Default Chart Mode, Mixed Sentence Charts & Static-Image Markdown Folder Export

## Context
Currently, TextPrism forces users to choose a single global chart format (`ascii`, `mermaid`, or `svg`, defaulting to `ascii`) for the entire document across both **Explain & Map with AI** (`/magic-prompt/unified`) and **Add Graphics Only (Keep Text)** (`/magic-prompt/graphics-only`). In practice, different paragraphs and sentences suit different visuals (e.g., Mermaid for flows/sequences/timelines, SVG for infographics/comparisons/layers, ASCII for callouts/layouts/code structures). Additionally:
- Sentence-level chart blocks (`=== CHART SECTION X.Y ===`) are parsed as ASCII-only (`<pre class="ascii-sentence">`) instead of supporting Mermaid and SVG.
- Markdown export (`POST /export-md`) embeds raw ` ```mermaid `, ` ```xml ` (broken SVG in Markdown viewers), and ` ``` ` ASCII blocks rather than rendering them to static images inside a self-contained folder bundle.

This plan introduces **`Auto` (AI Decides)** as the new default across both modes, upgrades sentence-level visuals to full mixed types (Mermaid / SVG / ASCII), and upgrades Markdown export into a clean folder-structured ZIP where all charts, banners, callouts, flows, and dividers are rendered as static PNG images in `assets/`.

---

## Architecture & Implementation Steps

### 1. `Auto` (AI Decides) Default Chart Mode (Backend Prompts & Frontend UI)

- **Shared chart-rules builder in [src/app.py](/home/muhammad/PRoJeCTs/TextPrism/src/app.py):**
  - Extract a helper `build_chart_rules(chart_format: str, mode: str)` reused by `/magic-prompt/unified`, `/magic-prompt/graphics-only`, and `/magic-prompt/map`.
  - Change default `chart_format` from `"ascii"` to `"auto"` across all three endpoints (keeping `"ascii"`, `"mermaid"`, `"svg"` as explicit manual overrides).
  - In `"auto"` mode, instruct the LLM with:
    1. **Mandatory section coverage:** Every section MUST have at least one visual block (`=== CHART SECTION X ===`).
    2. **Content → Format Decision Matrix:**
       - **Mermaid (` ```mermaid `):** processes, workflows, causality (`flowchart`), interactions (`sequenceDiagram`), state lifecycles (`stateDiagram-v2`), chronology (`timeline`, `gantt`), hierarchies (`mindmap`), schemas (`classDiagram`, `erDiagram`), proportions (`pie`).
       - **SVG (` ```svg `):** custom infographics, layered architectures, metric/comparison cards, gauges, spatial metaphors (requiring explicit `viewBox="0 0 W H"`, readable font sizes, clean contrast, and no `<script>`/external links).
       - **ASCII (` ```text `):** terminal/CLI layouts, code/data structures, formulas, crisp callout boxes, compact side-by-side comparisons.
    3. **Format variety:** Actively match each section's format to its content rather than defaulting every section to one format.
    4. **Sentence-level mixed visuals (`=== CHART SECTION X.Y ===`):** Explicitly allow Mermaid, SVG, or ASCII for individual sentences whenever a specific sentence conveys a distinct micro-process, numeric comparison, formula, or contrast (compact, 0–1 per section as warranted).
    5. **Unified markers:** Standardize `auto` output on `=== CHART SECTION X ===` and `=== CHART SECTION X.Y ===` with explicit fenced blocks (` ```mermaid `, ` ```svg `, ` ```text `).

- **Frontend selector & JS wiring ([templates/index.html](/home/muhammad/PRoJeCTs/TextPrism/templates/index.html), [static/style.css](/home/muhammad/PRoJeCTs/TextPrism/static/style.css), [static/script.js](/home/muhammad/PRoJeCTs/TextPrism/static/script.js)):**
  - Add **`Auto`** as the first, active default pill in `#chart-format-selector`: `Auto` | `ASCII` | `Mermaid` | `SVG` (using `/icons/heroicons/sparkles.svg`).
  - Update `#chart-format-selector .format-option` `min-width` in `static/style.css` (e.g. `82px`) and add `.format-option.active[data-value="auto"] .format-icon` rule so all 4 pills sit cleanly on one row without crowding action buttons.
  - Update fallback default in `static/script.js` from `'ascii'` / `'ASCII'` to `'auto'` / `'AUTO'`.

---

### 2. Full Mixed Chart Types at Sentence Level (`X.Y`)

- **Parser & sanitizer ([src/app.py](/home/muhammad/PRoJeCTs/TextPrism/src/app.py)):**
  - Add a shared `clean_chart_block(raw_block: str) -> tuple[str, str]` helper reusing `detect_chart_type()` (`src/app.py:862`), `normalize_mermaid()` (`src/app.py:803`), `normalize_ascii()` (`src/utils.py`), and SVG `<script>`/`on*=` stripping (matching `src/emoji_engine.py:207–208`).
  - Use `clean_chart_block()` for **both** section-level (`sec_key = str(idx + 1)`) and sentence-level (`ai_key = f"{idx+1}.{s_idx+1}"`) blocks in `parse_hybrid_to_visual_data()`.
  - Add `'chart_type': sent_chart_type` to each sentence dictionary in `processed_sentences` (defaulting to `'ascii'` for shape-generated ASCII callouts/boxes).

- **Template rendering ([templates/explanation.html](/home/muhammad/PRoJeCTs/TextPrism/templates/explanation.html)):**
  - Upgrade the sentence visual block (`lines 659–661`) to branch on `sent.chart_type`:
    - `'mermaid'`: compact `.mermaid-container.mermaid-sentence` (inherits existing zoom controls, Mermaid auto-render, and `break-inside: avoid` for PDF).
    - `'svg'`: compact `.svg-container.svg-sentence` (`max-width: 100%`, `break-inside: avoid`).
    - `'ascii'`: existing `<pre class="ascii-sentence">{{ sent.ascii }}</pre>`.
  - Add compact `.mermaid-sentence` / `.svg-sentence` CSS rules inside `templates/explanation.html` so inline sentence charts look balanced in HTML preview, downloaded HTML, and Playwright PDF export.

---

### 3. Self-Contained Markdown Folder Export with Static Chart Images (`POST /export-md`)

- **Dedicated Playwright batch chart-to-PNG module ([src/chart_renderer.py](/home/muhammad/PRoJeCTs/TextPrism/src/chart_renderer.py) — new file):**
  - Kept strictly inside `src/` (never `textprism/`, preserving the `AGENTS.md` invariant that `textprism/` has no Playwright dependency).
  - Exposes `async def render_charts_to_pngs(items: list[dict], out_dir: Path) -> dict[str, str]`, where each item has `id`, `chart_type` (`"mermaid" | "svg" | "ascii"`), and `content`.
  - **Single-pass batch rendering:** Builds one self-contained HTML page with all chart items placed in `.tp-capture[data-id="..."]` cards styled cleanly for crisp readability (styled monospace card for ASCII banners/dividers/boxes so box borders never wrap; full SVG container with `viewBox`/size normalization; Mermaid container rendered via local `static/vendor/mermaid.min.js` with CDN fallback).
  - Launches headless Chromium once via `playwright.async_api.async_playwright` at `device_scale_factor=2` (Retina clarity), waits for Mermaid rendering to settle (`document.querySelectorAll('.mermaid svg')`), and screenshots each `.tp-capture` element tightly to `out_dir / f"{id}.png"`.
  - **Graceful per-item fallback:** If an individual chart fails to render (e.g., invalid LLM Mermaid syntax or missing browser binary), skips that ID and returns only successfully rendered PNGs so `/export-md` falls back to a fenced code block for that item instead of failing.

- **Local offline Mermaid bundle ([static/vendor/mermaid.min.js](/home/muhammad/PRoJeCTs/TextPrism/static/vendor/mermaid.min.js)):**
  - Save a pinned Mermaid v10 minified bundle locally so `src/chart_renderer.py` renders Mermaid charts fast and reliably with zero network dependency (with CDN fallback if missing).

- **Upgraded `/export-md` ZIP folder layout ([src/app.py](/home/muhammad/PRoJeCTs/TextPrism/src/app.py)):**
  - Collect **all** visual blocks into the batch render queue:
    - Title ASCII banner (`title_banner.png`)
    - Summary/explanation ASCII block if present (`summary_visual.png`)
    - Per-section decorative `ascii_separator` (`sec_{i}_separator.png`)
    - Per-section main chart — Mermaid / SVG / ASCII (`sec_{i}_chart.png`)
    - Per-sentence mixed chart — Mermaid / SVG / ASCII (`sec_{i}_sent_{j}_chart.png`)
    - Per-section `ascii_callout` (`sec_{i}_callout.png`) and `ascii_flow` (`sec_{i}_flow.png`)
  - Render all queued visuals in one `await render_charts_to_pngs(...)` call into `assets/`.
  - Emit standard relative Markdown image links (`![...](assets/<name>.png)`) for every rendered visual, falling back to fenced code blocks only if a specific visual could not be rendered.
  - Keep inline icons as compact `<img src="assets/..." width="24">` beside sentences/headings so icons remain icon-sized.
  - Package the ZIP under a single named root folder so extraction never scatters files:
    ```text
    <BaseName>/
    ├── <BaseName>.md
    └── assets/
        ├── <icon files...>
        ├── title_banner.png
        ├── sec_1_chart.png
        ├── sec_1_sent_2_chart.png
        └── ...
    ```
  - Update `FileResponse` download filename to `f"{base_name}.zip"` (and keep `static/script.js` download working seamlessly).

---

### 4. Documentation & Invariants Updates
- Update [docs/CODE_MAP.md](/home/muhammad/PRoJeCTs/TextPrism/docs/CODE_MAP.md) to register `src/chart_renderer.py` and the `auto` chart selection & static-image Markdown export flow.
- Update [docs/PROGRESS.md](/home/muhammad/PRoJeCTs/TextPrism/docs/PROGRESS.md) with Phase 10 (Smart `Auto` Chart Mode, Sentence-Level Mixed Charts & Static-Image Markdown Bundle).
- Update [AGENTS.md](/home/muhammad/PRoJeCTs/TextPrism/AGENTS.md) and [LLM_GUIDE.md](/home/muhammad/PRoJeCTs/TextPrism/LLM_GUIDE.md) to note `chart_format="auto"` as default on magic-prompt endpoints.

---

## Verification Plan
1. **Unit & Integration Tests (pytest):**
   - Add tests in [tests/test_comprehensive_suite.py](/home/muhammad/PRoJeCTs/TextPrism/tests/test_comprehensive_suite.py) and [tests/test_headless_llm.py](/home/muhammad/PRoJeCTs/TextPrism/tests/test_headless_llm.py) verifying:
     - Default `chart_format="auto"` on `/magic-prompt/unified`, `/magic-prompt/graphics-only`, and `/magic-prompt/map` includes the decision matrix, mandatory section coverage, and `=== CHART SECTION X.Y ===` sentence guidance.
     - Explicit `ascii` / `mermaid` / `svg` overrides still work.
     - `parse_hybrid_to_visual_data()` + `/render-magic` properly parse, sanitize, and render mixed Mermaid, SVG, and ASCII at **both** section (`X`) and sentence (`X.Y`) levels.
     - `POST /export-md` produces a folder-structured ZIP (`<BaseName>/<BaseName>.md` + `<BaseName>/assets/*.png`) with non-empty valid PNG files (PNG magic header `\x89PNG`) for title banner, dividers, section charts, and sentence charts, and valid relative Markdown links matching the ZIP entries.
   - Run full offline verification suite:
     ```bash
     ./venv/bin/python3 -m pytest tests/test_comprehensive_suite.py tests/test_sdk_overlay.py tests/test_headless_llm.py tests/test_docs_consistency.py tests/test_readme_portability.py -v
     ```
2. **Live HTTP & Real Chromium GUI Verification:**
   - Update & run [tests/test_gui_playwright.py](/home/muhammad/PRoJeCTs/TextPrism/tests/test_gui_playwright.py) to verify `Auto` is active by default on the homepage, renders mixed section + sentence visuals with zero console/image errors, and exports cleanly.
   - Run [tests/test_live_comprehensive.py](/home/muhammad/PRoJeCTs/TextPrism/tests/test_live_comprehensive.py).
