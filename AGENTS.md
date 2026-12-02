# AGENTS.md — TextPrism

Canonical, model-agnostic instructions for **any** AI coding agent, MCP client, or LLM tool caller working with or integrating **TextPrism**.

> `CLAUDE.md`, `GEMINI.md`, and `.github/copilot-instructions.md` delegate to this file. For progressive skill discovery, see `.agents/skills/textprism/SKILL.md`. For machine-readable summaries, see `llms.txt` and `llms-full.txt`.

## What This Project Does

TextPrism turns plain text or LLM-generated hybrid explanations into illustrated, interactive HTML, static-image Markdown bundles, PDFs, or JSON annotation maps — while guaranteeing non-destructive overlays (`OverlayResult.original_text` is always byte-identical to input).

## Ways Any LLM or Agent Can Use TextPrism

Choose the lowest-friction interface available in your environment:

1. **Model Context Protocol (MCP) — Zero-Dependency stdio Server** (works with any MCP host: Claude, Cursor, Windsurf, VS Code Copilot, Zed, OpenAI Agents SDK, Gemini CLI, Cline, OpenCode, etc.):
   ```json
   {
     "mcpServers": {
       "textprism": {
         "command": "python3",
         "args": ["-m", "textprism.mcp_server"]
       }
     }
   }
   ```
   Or via CLI entry points: `textprism mcp` / `textprism-mcp`.
   Exposes tools: `textprism_overlay`, `textprism_lookup`, `textprism_shape`, `textprism_stats`, and resources `textprism://llms.txt` & `textprism://stats`.

2. **Universal Function-Calling / Tool-Use Schemas (`textprism.tools`)**:
   ```python
   import textprism

   # Works with OpenAI, Anthropic, MCP, Gemini, LangChain, Vercel AI SDK:
   tools = textprism.get_tool_schemas("openai")     # or "anthropic" | "mcp" | "jsonschema"
   out = textprism.call_tool("textprism_overlay", {"text": "...", "format": "html", "theme": "magazine"})
   ```

3. **In-Process Python SDK (`textprism`)** — zero web server, zero Playwright, no `data/` lexicon required (automatic Unicode fallback):
   ```python
   from textprism import overlay, lookup, shape

   res = overlay(text, annotations=[{"paragraph": 0, "mermaid": "flowchart LR\n  A-->B"}])
   assert res.original_text == text
   html = res.to_html(theme="magazine")  # magazine | dark | dashboard | minimal
   ```

4. **CLI (`textprism` / `python -m textprism.cli`)**:
   - `python -m textprism.cli overlay <file-or-> -f html --theme dark`
   - `python -m textprism.cli overlay - -f json --annotations annotations.json`
   - `python -m textprism.cli lookup <word>`
   - `python -m textprism.cli shape "A -> B -> C" --kind flowchart`
   - `python -m textprism.cli tools --format openai`
   - `python -m textprism.cli mcp`
   - `python -m textprism.cli stats`

5. **Headless HTTP API (`src/app.py`, optional FastAPI server)**:
   - `GET /llms.txt` and `GET /llms-full.txt` — machine-readable discovery docs.
   - `GET /agent/tools?format=jsonschema|openai|anthropic|mcp` and `POST /agent/call` — stateless tool discovery and execution.
   - `POST /overlay` — JSON `{"text", "annotations", "format": "json|html|markdown", "theme"}` (non-destructive).
   - `POST /magic-prompt/graphics-only` — prompt to suggest icons & mixed charts **without** rewriting text (defaults to `chart_format="auto"`).
   - `POST /magic-prompt/unified` — prompt with 150 vibrant lexicon keywords to explain & illustrate text (defaults to `chart_format="auto"` and `style="auto"`, letting the LLM pick mixed Mermaid/SVG/ASCII charts per section `X` and sentence `X.Y`, plus the most suitable narrative style per section from the 13-style catalog).
   - `POST /render-magic` — renders hybrid JSON + `=== CHART SECTION X ===` / `=== CHART SECTION X.Y ===` output into interactive HTML.
   - `POST /export-md` — exports a folder-structured ZIP (`<Title>/<Title>.md` + `<Title>/assets/`) with all charts, title banner, and dividers pre-rendered to 2x static PNGs.

## Context & Token Hygiene (For Coding Agents)

- Read `docs/CODE_MAP.md` first to locate modules before scanning files.
- **Never** recursively read, glob, or pack `data/` (1.1 GB, 77k+ visual assets), `venv/`, `static/vendor/`, or binary PDF/PNG artifacts in `tests/`.
- Keep edits focused and avoid creating unnecessary intermediate planning or scratch files in the repo root.

## Verification Commands

- Offline unit, SDK, agent-standards, edge-case, headless LLM & docs tests (~2–3 min):
  ```bash
  ./venv/bin/python3 -m pytest tests/test_comprehensive_suite.py tests/test_sdk_overlay.py tests/test_headless_llm.py tests/test_agent_standards.py tests/test_edge_cases_headless.py tests/test_docs_consistency.py tests/test_readme_portability.py -v
  ```
- Live HTTP integration tests (starts uvicorn automatically):
  ```bash
  ./venv/bin/python3 tests/test_live_comprehensive.py
  ```
- Real Chromium Playwright GUI tests — core flow + comprehensive browser suite (downloads, selector matrix, legacy format, XSS robustness):
  ```bash
  ./venv/bin/python3 tests/test_gui_playwright.py
  ./venv/bin/python3 -m pytest tests/test_gui_comprehensive.py -v
  ```

## Key Invariants

- Never break `OverlayResult.original_text == original_input`.
- Keep `textprism/` strictly free of FastAPI, Playwright, and third-party MCP runtime dependencies (core dep: `pyfiglet` only).
- Keep `README.md` pure Markdown with safe BMP Unicode only (enforced by `tests/test_readme_portability.py`).
- Update `docs/CODE_MAP.md` and `docs/PROGRESS.md` when adding modules or changing architecture.
