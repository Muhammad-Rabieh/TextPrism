# TextPrism Code Map

A quick-reference guide to the components of the TextPrism Visual Mapping Engine.

## 🏗️ Core Architecture

| Component | File | Responsibility |
| :--- | :--- | :--- |
| **SDK Entry** | [textprism/__init__.py](../textprism/__init__.py) | Pip-installable LLM-friendly SDK (`overlay()`, `lookup()`, `shape()`, `get_tool_schemas()`, `call_tool()`). |
| **SDK Core** | [textprism/core.py](../textprism/core.py) | `TextPrism` class with automatic lexicon/Unicode fallback. |
| **Overlay Engine** | [textprism/overlay.py](../textprism/overlay.py) | Non-destructive paragraph slicing & annotation layer. |
| **Overlay Renderers** | [textprism/renderers/](../textprism/renderers/) | HTML, Markdown, and JSON annotation map renderers. |
| **Universal Tools** | [textprism/tools.py](../textprism/tools.py) | Model-agnostic tool schemas (OpenAI, Anthropic, MCP, JSON Schema) and `call_tool()` dispatcher. |
| **MCP Server** | [textprism/mcp_server.py](../textprism/mcp_server.py) | Zero-dependency Model Context Protocol (MCP) JSON-RPC 2.0 stdio server (`textprism-mcp` / `textprism mcp`). |
| **Orchestrator** | [app.py](../src/app.py) | FastAPI server, AI orchestration (`auto` smart chart prompts), PDF & static-image Markdown ZIP export. |
| **Chart PNG Renderer** | [chart_renderer.py](../src/chart_renderer.py) | Always-PNG batched headless Chromium renderer converting Mermaid, SVG & ASCII visuals to proportionally-scaled 2x PNGs (for HTML, PDF, and Markdown bundles), content-hash cache, code-card fallback & SVG sanitization. |
| **Lexicon Engine** | [emoji_engine.py](../src/emoji_engine.py) | Keyword association, Vibrancy Ranking, 90k+ asset lookup. |
| **ASCII Engine** | [shape_it.py](../src/shape_it.py) | Programmatic ASCII art drawing (boxes, banners, flows). |
| **Utilities** | [utils.py](../src/utils.py) | String normalization, file system helpers. |

## 📁 Directory Structure

-   `textprism/`: Standalone pip-installable SDK (`__init__.py`, `core.py`, `overlay.py`, `fallback.py`, `ascii_art.py`, `tools.py`, `mcp_server.py`, `utils.py`, `cli.py`, `renderers/`).
-   `.agents/skills/textprism/SKILL.md`: Open Agent Skills (`agentskills.io`) definition for automatic cross-agent discovery.
-   `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`, `llms.txt`, `llms-full.txt`: Vendor-neutral agent instructions and `llmstxt.org` discovery files.
-   `data/`: The Visual Lexicon (1.3 GB). Includes `clipart/`, `icons/`, and `clipart_index.json`. Optional for the SDK, which falls back to `textprism/fallback.py`.
-   `docs/`:
    | File | Responsibility |
    | :--- | :--- |
    | `PROGRESS.md` | Phase tracking and completion status. |
    | `SDK_OVERLAY_PLAN.md` | Architecture & plan for the SDK and Non-Destructive Overlay. |
    | `VISUAL_RICHNESS_PLAN.md` | 7-layer plan for vibrancy, hero illustrations, themes, and interactivity. |
    | `FUTURE_PLAN.md` | Roadmap for modular refactoring and upcoming features. |
    | `WORKFLOW.md` | Development standards, Git hooks, and PR guidelines. |
    | `CODE_MAP.md` | This document. |
-   `LLM_GUIDE.md`: Zero-setup quickstart for LLMs using the `textprism` SDK & CLI.
-   `static/`: Frontend assets (`style.css`, `script.js`).
-   `templates/`: Jinja2 templates for UI (`index.html`) and documents (`explanation.html`).
-   `tests/`: Verification suite, including `test_comprehensive_suite.py`, `test_sdk_overlay.py`, `test_headless_llm.py`, `test_docs_consistency.py`, `test_readme_portability.py`, and `test_e2e_exports.py`.

## 🛠️ Key Logic Flows

1.  **SDK Non-Destructive Overlay**: `textprism.overlay()` -> `split_paragraphs_preserving_offsets()` -> `OverlayResult` -> `.to_html()` / `.to_markdown()` / `.to_json()` (with automatic stemming + Unicode fallback via `textprism/fallback.py` if `data/` is absent).
2.  **Headless HTTP & CLI**: `POST /overlay` (JSON/HTML/Markdown), `POST /magic-prompt/graphics-only`, `POST /magic-prompt/unified`, and `python -m textprism.cli overlay - -f json --annotations ...`.
3.  **Web Input Parsing**: `app.py` -> `parse_hybrid_to_visual_data()`
4.  **Keyword Mapping**: `app.py` -> `EmojiEngine.lookup_many()` -> `upgrade_vibrancy()` -> `fallback_lookup()`
5.  **Drawing**: `shape_it.py` / `textprism/ascii_art.py` -> programmatic functions called by rendering engines.
6.  **Export**:
    -   **PDF**: Headless Playwright/Chromium print-to-pdf.
    -   **Markdown**: Folder-structured ZIP (`<BaseName>/<BaseName>.md` + `<BaseName>/assets/`) with batched 2x PNG rendering of all Mermaid, SVG, and ASCII charts/banners/dividers via `src/chart_renderer.py` + local `static/vendor/mermaid.min.js`.

---
*Last Updated: 2026-12-01*
