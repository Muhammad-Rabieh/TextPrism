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

## 5. CLI Usage

```bash
textprism overlay document.txt -f html -o annotated.html
textprism overlay document.txt -f markdown -o annotated.md
textprism overlay document.txt -f json --unicode
textprism lookup rocket
textprism shape "A -> B -> C" --kind flowchart
```
