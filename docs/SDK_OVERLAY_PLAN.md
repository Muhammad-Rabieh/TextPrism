# TextPrism SDK & Non-Destructive Overlay — Implementation Plan

> **Created**: 2026-11-28T15:22:00+02:00  
> **Status**: Implemented (2026-11-28) — Verified with 35 passing tests in `tests/test_comprehensive_suite.py` and `tests/test_sdk_overlay.py`

## 🎯 Goals

### Goal 1: LLM-Friendly SDK (`textprism` Python package)
Make TextPrism usable as a **pip-installable library** that any LLM can call programmatically — without running the FastAPI server, and without needing the full 1.3 GB visual lexicon installed locally.

### Goal 2: Non-Destructive Graphics Overlay
Add rich visual annotations (icons, ASCII art, Mermaid diagrams) to any document or text **without changing the original text**. The original content passes through untouched; graphics are layered on top/beside it as a separate annotation layer.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    textprism (SDK)                        │
│                                                           │
│  ┌──────────────┐  ┌───────────────┐  ┌──────────────┐  │
│  │ annotate()   │  │ overlay()     │  │ lookup()     │  │
│  │ (auto-enrich)│  │ (non-destruct)│  │ (icon search)│  │
│  └──────┬───────┘  └──────┬────────┘  └──────┬───────┘  │
│         │                 │                   │          │
│  ┌──────▼─────────────────▼───────────────────▼──────┐  │
│  │              Core Engines (refactored)              │  │
│  │  emoji_engine.py │ shape_it.py │ utils.py          │  │
│  └──────────────────┬────────────────────────────────┘  │
│                     │                                    │
│  ┌──────────────────▼────────────────────────────────┐  │
│  │          Data Layer (graceful degradation)          │  │
│  │  Has lexicon? → Full icons (90k assets)            │  │
│  │  No lexicon?  → Unicode emoji fallback (built-in)  │  │
│  └────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘

Overlay Output Formats:
  ├── HTML   (original text + visual annotations side-by-side)
  ├── Markdown (original preserved, graphics in annotation blocks)
  └── JSON Annotation Map (position → graphic, for any renderer)
```

---

## 📦 Deliverables

### Phase 1: SDK Foundation
1. **`textprism/__init__.py`** — Clean public API
2. **`textprism/core.py`** — `TextPrism` class: stateless engine wrapping emoji_engine + shape_it
3. **`textprism/overlay.py`** — `Overlay` class: non-destructive annotation builder
4. **`textprism/fallback.py`** — Unicode emoji fallback when lexicon isn't installed
5. **`pyproject.toml`** — pip-installable package with minimal deps (no FastAPI/Playwright needed)
6. **`textprism/cli.py`** — Simple CLI: `textprism annotate input.txt -o output.html`

### Phase 2: Overlay System
7. **Annotation Map format** — JSON schema: `{ paragraphs: [{ original_text, annotations: [{position, type, asset}] }] }`
8. **HTML Overlay renderer** — Wraps original text in `<span>` containers with annotation `<aside>` elements
9. **Markdown Overlay renderer** — Inserts graphics as block quotes / image refs between original paragraphs (original lines untouched)

### Phase 3: Integration
10. **Update `src/app.py`** — Import from `textprism` package instead of raw module imports
11. **LLM instruction prompt** — A single-file prompt that any LLM can use to call the SDK
12. **Examples** — Jupyter notebook + script demos

---

## 🔑 Key Design Decisions

### Non-Destructive Overlay: How It Works

The overlay system treats the original document as **immutable input**. It produces a **separate annotation layer**:

```python
from textprism import TextPrism

tp = TextPrism()

# Original text is NEVER modified
original = "Machine learning is a subset of AI that learns from data."

# overlay() returns annotations keyed by paragraph/sentence position
result = tp.overlay(original)

# result.original_text == original  (untouched)
# result.annotations == [
#   { "paragraph": 0, "sentence": 0, 
#     "icons": [{"keyword": "brain", "src": "data:image/svg+xml;base64,..."}],
#     "ascii_box": "╔══════════╗\n║ ML → AI  ║\n╚══════════╝",
#     "keywords": ["machine_learning", "data", "intelligence"] }
# ]

# Render: original text + graphics combined (original text unchanged in output)
html = result.to_html()      # <div class="original">...</div><aside class="annotations">...</aside>
md   = result.to_markdown()   # Original paragraphs + annotation blocks below each
json_map = result.to_json()   # Pure data for custom renderers
```

### Graceful Degradation (No Lexicon)

```python
tp = TextPrism()  # Auto-detects if data/ dir exists

# If lexicon is installed → full 90k vibrant icons
tp.lookup("rocket")  # → {'type': 'clipart', 'src': 'data:image/svg...', ...}

# If lexicon is NOT installed → Unicode emoji fallback
tp.lookup("rocket")  # → {'type': 'emoji', 'char': '🚀', 'keyword': 'rocket'}
```

### Minimal Dependencies for SDK

```
# SDK-only (textprism package):
pyfiglet          # ASCII art banners

# Full server (existing app.py):  
fastapi, uvicorn, playwright, ...  # Only needed for web UI
```

---

## 📁 New File Structure

```
TextPrism/
├── textprism/              # NEW: pip-installable SDK package
│   ├── __init__.py         # Public API: TextPrism, Overlay
│   ├── core.py             # TextPrism class (wraps engines)
│   ├── overlay.py          # Non-destructive annotation overlay
│   ├── fallback.py         # Unicode emoji fallback table
│   ├── renderers/
│   │   ├── __init__.py
│   │   ├── html.py         # HTML overlay renderer
│   │   ├── markdown.py     # Markdown overlay renderer
│   │   └── json_map.py     # JSON annotation map renderer
│   └── cli.py              # CLI entrypoint
├── pyproject.toml          # NEW: package config
├── src/                    # EXISTING: web server (unchanged)
│   ├── app.py              # Updated to import from textprism/
│   ├── emoji_engine.py     # (stays, SDK wraps it)
│   ├── shape_it.py         # (stays, SDK wraps it)
│   └── utils.py            # (stays, SDK wraps it)
└── ...
```

---

## ✅ Success Criteria

1. `pip install .` works in any Python 3.9+ environment
2. `from textprism import TextPrism; tp = TextPrism(); result = tp.overlay("Hello world")` works without FastAPI/server
3. `result.original_text` is **byte-identical** to input (non-destructive guarantee)
4. Works with zero lexicon data (Unicode fallback)
5. Works with full lexicon data (vibrant icons)
6. Existing `src/app.py` web server continues to work unchanged

---
*Plan for TextPrism SDK & Non-Destructive Overlay*
