# TextPrism — LLM Quickstart Guide

Use this guide when integrating **TextPrism** programmatically without running the FastAPI web server or installing the 1.3 GB visual lexicon.

## 1. Install (Lightweight SDK Only)

```bash
pip install git+https://github.com/Muhammad-Rabieh/TextPrism.git
# Or locally:
pip install -e .
```

Only `pyfiglet` is required. No FastAPI, Playwright, or 1.3 GB `data/` folder is needed — when `data/` is absent, TextPrism automatically falls back to built-in Unicode emojis.

## 2. Non-Destructive Overlay (Preserve Original Text)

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

## 3. LLM-Supplied Custom Graphics (Mermaid, SVG, ASCII, Notes)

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

## 4. Direct Icon Lookup & ASCII Art

```python
from textprism import TextPrism

tp = TextPrism()
icon = tp.lookup("rocket")       # SVG/PNG base64 if lexicon present, else {'type': 'unicode', 'char': '🚀'}
box = tp.shape("Hello World", kind="titled_box", title="Note")
flow = tp.shape("Input -> Process -> Output", kind="flowchart")
```

## 5. CLI Usage (Headless)

```bash
textprism overlay document.txt -f html --theme magazine -o annotated.html
textprism overlay document.txt -f markdown -o annotated.md
textprism overlay document.txt -f json --unicode
textprism overlay - -f json --annotations annotations.json < document.txt
textprism lookup rocket
textprism shape "A -> B -> C" --kind flowchart
textprism stats
```

## 6. Headless HTTP API (Optional FastAPI Server)

When running `python -m src.app`, LLMs can call TextPrism completely headless via JSON endpoints:

- `POST /overlay` — JSON body `{"text": "...", "annotations": [...], "format": "json|html|markdown", "theme": "magazine|dark|dashboard|minimal", "embed_icons": true}` (preserves `original_text` byte-for-byte).
- `POST /magic-prompt/graphics-only` — Returns an LLM prompt to suggest icons/diagrams **without** rewriting the text.
- `POST /magic-prompt/unified` — Returns an LLM prompt + 150 preferred visual keywords to explain and illustrate text.
- `POST /render-magic` — Renders hybrid LLM output into full interactive HTML.
- `GET /lookup/{word}` and `POST /lookup-many` — Look up visual assets.
- `GET /lexicon` — Return Visual Lexicon counts.
