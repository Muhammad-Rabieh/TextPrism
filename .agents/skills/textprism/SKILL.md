---
name: textprism
description: Turn plain text or structured explanations into illustrated, interactive HTML, static-image Markdown bundles, JSON annotation maps, or SHAPE_IT ASCII art via TextPrism's Python SDK, CLI, MCP server, or FastAPI HTTP API while preserving original text byte-for-byte. Use whenever asked to visualize text, attach icons/Mermaid/SVG/ASCII diagrams non-destructively, look up visual lexicon icons, or export illustrated documents.
---

# TextPrism Agent Skill

Use TextPrism through whichever interface is most direct in your environment — no vendor-specific SDK or external LLM API key is required.

## Quick Decision Guide

- **Need non-destructive graphics on existing text (preserve every character)?**
  Use `textprism.overlay()` (SDK), `textprism_overlay` (MCP/tool call), `textprism overlay` (CLI), or `POST /overlay` (HTTP).
- **Need an LLM-guided explanation or rich mixed-chart render (Mermaid + SVG + ASCII per section and per sentence)?**
  Use `POST /magic-prompt/unified` (rewrite + explain) or `POST /magic-prompt/graphics-only` (keep text verbatim), both defaulting to `chart_format="auto"`, then render via `POST /render-magic` or export a static-image Markdown folder ZIP via `POST /export-md`.
- **Need a single icon or ASCII diagram?**
  Use `textprism.lookup(word)` / `textprism_lookup` or `textprism.shape(content, kind=...)` / `textprism_shape`.

## Interface Reference

### 1. MCP Server (Zero External Dependencies)
Start with `python3 -m textprism.mcp_server` (or `textprism mcp` / `textprism-mcp`).
Available tools:
- `textprism_overlay(text, annotations?, format="json"|"html"|"markdown", theme="magazine"|"dark"|"dashboard"|"minimal", include_ascii?, embed_icons?, prefer_unicode?)`
- `textprism_lookup(word, embed?, prefer_unicode?)`
- `textprism_shape(content, kind?, style?, title?)`
- `textprism_stats()`

### 2. Python SDK & Universal Tool Schemas
```python
import textprism

# Non-destructive overlay (guaranteed byte-identical original_text)
res = textprism.overlay(
    text,
    annotations=[{
        "paragraph": 0,
        "keywords": ["rocket", "server"],
        "mermaid": "flowchart LR\n  A[Input] --> B[Output]",
        "note": "Pipeline summary",
    }],
)
assert res.original_text == text
html = res.to_html(theme="magazine")  # magazine | dark | dashboard | minimal

# Universal tool-use schemas for OpenAI / Anthropic / MCP / JSON Schema
schemas = textprism.get_tool_schemas("openai")  # or "anthropic" | "mcp" | "jsonschema"
result = textprism.call_tool("textprism_lookup", {"word": "rocket"})
```

### 3. CLI
```bash
python -m textprism.cli overlay - -f html --theme magazine < input.txt > out.html
python -m textprism.cli overlay - -f json --annotations annotations.json < input.txt
python -m textprism.cli lookup rocket
python -m textprism.cli shape "Input -> Process -> Output" --kind flowchart
python -m textprism.cli tools --format openai
python -m textprism.cli stats
```

### 4. Headless FastAPI Server (`python -m src.app`)
- Discovery: `GET /llms.txt`, `GET /llms-full.txt`, `GET /agent/tools?format=openai`
- Tool call: `POST /agent/call` with `{"name": "...", "arguments": {...}}`
- Overlay: `POST /overlay` with `{"text": "...", "annotations": [...], "format": "json|html|markdown", "theme": "..."}`
- Magic prompts: `POST /magic-prompt/unified`, `POST /magic-prompt/graphics-only` (default `chart_format="auto"` picks Mermaid, SVG, or ASCII per section `X` and sentence `X.Y`)
- Render & export: `POST /render-magic` (HTML), `POST /export-md` (ZIP `<Title>/<Title>.md` + `<Title>/assets/*.png`), `POST /export-pdf` (PDF)

## Invariants
- Never mutate `OverlayResult.original_text`.
- Never scan or read `data/` (77k+ assets) into LLM context.
- Keep `textprism/` free of FastAPI/Playwright dependencies.
