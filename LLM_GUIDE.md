# TextPrism — Universal LLM & Agent Integration Guide

Use this guide to integrate **TextPrism** with **any** LLM, AI coding agent, or orchestration framework — via MCP, OpenAI/Anthropic/JSON-Schema tool calling, Python SDK, CLI, or FastAPI HTTP API — without any vendor lock-in or external LLM API keys.

## 1. Install (Lightweight SDK + Zero-Dependency MCP Server)

```bash
pip install git+https://github.com/Muhammad-Rabieh/TextPrism.git
# Or locally:
pip install -e .
```

Only `pyfiglet` is required. No FastAPI, Playwright, third-party MCP SDK, or 1.3 GB `data/` folder is needed — when `data/` is absent, TextPrism automatically falls back to built-in Unicode emojis.

## 2. Model Context Protocol (MCP — Universal Agent Plug-in)

Plug TextPrism directly into any MCP host (Claude Code/Desktop, Cursor, Windsurf, VS Code Copilot, Zed, OpenAI Agents SDK, Gemini CLI, Cline, OpenCode, etc.):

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

Or run `textprism mcp` / `textprism-mcp`. Exposes tools `textprism_overlay`, `textprism_lookup`, `textprism_shape`, and `textprism_stats`, plus resources `textprism://llms.txt` and `textprism://stats`.

## 3. Universal Tool-Calling Schemas (OpenAI / Anthropic / Gemini / LangChain)

```python
import textprism

# Generate schemas in your LLM framework's native format:
openai_tools = textprism.get_tool_schemas("openai")
anthropic_tools = textprism.get_tool_schemas("anthropic")
mcp_tools = textprism.get_tool_schemas("mcp")
json_tools = textprism.get_tool_schemas("jsonschema")

# Execute any tool call returned by the model:
out = textprism.call_tool(
    "textprism_overlay",
    {"text": "Neural networks learn hierarchical features.", "format": "html", "theme": "magazine"},
)
```

## 4. Non-Destructive Overlay (Preserve Original Text Byte-for-Byte)

Add rich graphics (icons, ASCII diagrams, Mermaid charts, SVGs) to any document **without changing a single character of the original text**:

```python
import textprism

original = """Authentication verifies user identity using cryptographic tokens.

Authorization determines which resources an authenticated user can access."""

# Auto-annotate every paragraph without modifying original text
result = textprism.overlay(original)

assert result.original_text == original  # Guaranteed byte-identical

html_doc = result.to_html(theme="magazine")  # Themes: magazine | dark | dashboard | minimal
md_doc = result.to_markdown()
json_map = result.to_json()
```

## 5. LLM-Supplied Custom Graphics (Mermaid, SVG, ASCII, Notes)

An LLM can attach custom diagrams to specific paragraphs while keeping the original document untouched:

```python
from textprism import TextPrism

tp = TextPrism()
result = tp.overlay(
    original,
    annotations=[
        {
            "paragraph": 0,
            "keywords": ["lock", "key", "shield"],
            "mermaid": "flowchart LR\n  User --> Token --> Verify",
            "note": "Identity verification layer",
        },
        {
            "paragraph": 1,
            "keywords": ["shield", "user"],
            "ascii_box": tp.shape("User -> Role -> Resource", kind="flowchart"),
        },
    ],
)
```

## 6. Direct Icon Lookup & ASCII Art

```python
from textprism import TextPrism

tp = TextPrism()
icon = tp.lookup("rocket")       # SVG/PNG base64 if lexicon present, else {'type': 'unicode', 'char': '🚀'}
box = tp.shape("Hello World", kind="titled_box", title="Note")
flow = tp.shape("Input -> Process -> Output", kind="flowchart")
```

## 7. CLI Usage (Headless)

```bash
textprism overlay document.txt -f html --theme magazine -o annotated.html
textprism overlay document.txt -f markdown -o annotated.md
textprism overlay document.txt -f json --unicode
textprism overlay - -f json --annotations annotations.json < document.txt
textprism lookup rocket
textprism shape "A -> B -> C" --kind flowchart
textprism tools --format openai
textprism mcp
textprism stats
```

## 8. Headless HTTP API (Optional FastAPI Server)

When running `python -m src.app`, any LLM or agent can discover and call TextPrism over HTTP:

- `GET /llms.txt` & `GET /llms-full.txt` — Machine-readable discovery docs (`llmstxt.org`).
- `GET /agent/tools?format=jsonschema|openai|anthropic|mcp` — Universal tool schemas.
- `POST /agent/call` — Execute a tool by name (`{"name": "...", "arguments": {...}}`).
- `POST /overlay` — JSON body `{"text": "...", "annotations": [...], "format": "json|html|markdown", "theme": "magazine|dark|dashboard|minimal", "embed_icons": true}` (preserves `original_text` byte-for-byte).
- `POST /magic-prompt/graphics-only` — Returns an LLM prompt to suggest icons & mixed charts **without** rewriting the text (defaults to `chart_format="auto"` so the LLM picks Mermaid, SVG, or ASCII per section & sentence; pass `ascii`/`mermaid`/`svg` to override).
- `POST /magic-prompt/unified` — Returns an LLM prompt + 150 preferred visual keywords to explain and illustrate text (defaults to `chart_format="auto"` and `style="auto"`: the LLM picks the best narrative style per section from a 13-style catalog — visual, typography, layout, frame, scene, symbolic, emotive, semantic, narrative, qa, dynamic, hybrid, multimodal — and reports its choices via an `AUTO STYLE MIX` line; pass any single style name to lock it).
- `POST /render-magic` — Renders hybrid LLM output (including mixed section `X` and sentence `X.Y` Mermaid/SVG/ASCII charts) into full interactive HTML.
- `POST /export-md` — Exports a folder-structured ZIP (`<Title>/<Title>.md` + `<Title>/assets/`) with all charts, title banner, and dividers pre-rendered to static 2x PNG images.
- `GET /lookup/{word}` and `POST /lookup-many` — Look up visual assets.
- `GET /lexicon` — Return Visual Lexicon counts.

## 9. Agent Discovery Files

| Standard | File |
|---|---|
| Open Agent Instructions | [`AGENTS.md`](AGENTS.md) (`CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md` delegate to it) |
| Open Agent Skills (`agentskills.io`) | [`.agents/skills/textprism/SKILL.md`](.agents/skills/textprism/SKILL.md) |
| `llmstxt.org` Discovery | [`llms.txt`](llms.txt) and [`llms-full.txt`](llms-full.txt) |
