```
 ████████╗███████╗██╗  ██╗████████╗██████╗ ██████╗ ██╗███████╗███╗   ███╗
    ██╔══╝██╔════╝╚██╗██╔╝╚══██╔══╝██╔══██╗██╔══██╗██║██╔════╝████╗ ████║
    ██║   █████╗   ╚███╔╝    ██║   ██████╔╝██████╔╝██║███████╗██╔████╔██║
    ██║   ██╔══╝   ██╔██╗    ██║   ██╔═══╝ ██╔══██╗██║╚════██║██║╚██╔╝██║
    ██║   ███████╗██╔╝ ██╗   ██║   ██║     ██║  ██║██║███████║██║ ╚═╝ ██║
    ╚═╝   ╚══════╝╚═╝  ╚═╝   ╚═╝   ╚═╝     ╚═╝  ╚═╝╚═╝╚══════╝╚═╝     ╚═╝
```

<div align="center">

**Turn any text into a rich, illustrated, interactive visual explanation — instantly.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat-square)](LICENSE)
[![Visual Lexicon](https://img.shields.io/badge/Visual%20Lexicon-77k%2B%20assets-FF6B6B?style=flat-square)](docs/CODE_MAP.md)

</div>

---

## 🔭 What Is TextPrism?

> **TextPrism** is a FastAPI web server + pip-installable Python SDK that feeds text to an LLM and returns a fully-illustrated HTML page — with emoji, inline SVG icons, Mermaid diagrams, topic-adaptive color themes, and magazine-style layouts. No manual design work needed.

```
  Your text                     TextPrism                    Output
─────────────    ─────────────────────────────────────    ────────────────
                                                         ┌──────────────┐
 "Photosynthesis  ──▶  🧠 LLM Prompt (77k vocab hint) ──▶ │🌿 Hero Icon  │
  is the process  ──▶  🎨 Emoji + Icon Mapping         ──▶ │📊 Diagram    │
  by which..."    ──▶  📐 Mermaid Diagram Generation   ──▶ │✨ Animations │
                  ──▶  🎭 Topic Theme (forest/cyber...) ──▶ │🖨 Print-safe │
                  ──▶  📦 SDK Overlay (non-destructive) ──▶ └──────────────┘
```

---

## ✨ Feature Highlights

| 🧩 Feature | What it gives you |
|---|---|
| **77k+ Visual Lexicon** | Clipart SVG, Emoji, Heroicons — auto-matched to any word |
| **8 Topic Themes** | 🩸 Crimson · 🌲 Forest · 💻 Cyber · ⚗️ Lab · 🌌 Cosmos + more |
| **Magazine Layouts** | Hero-left, diagram-top, callout-split — auto-assigned per section |
| **Mermaid Diagrams** | Flowcharts, sequence & ER diagrams with zoom controls |
| **Scroll Animations** | Fade-in on scroll, hover zoom, click-to-zoom lightbox |
| **SDK Overlay** | Non-destructive: original bytes always preserved |
| **Multi-language** | Arabic RTL, English, French, Spanish, German, Japanese |
| **Print-safe** | `@media print` removes all animations automatically |

---

## 🚀 Quickstart

### Option A — Web Server (full visual UI)

```bash
# 1. Clone & install deps
git clone https://github.com/yourname/textprism.git && cd textprism
pip install -r requirements.txt

# 2. Set your Gemini API key
export GEMINI_API_KEY=your_key_here

# 3. Run
uvicorn src.app:app --reload --port 8000
```

Open **http://localhost:8000** → paste any text → get an illustrated explanation.

---

### Option B — Python SDK (zero FastAPI deps)

```python
from textprism import overlay, render_html

# Annotate any text non-destructively  (textprism.overlay)
result = overlay("Photosynthesis converts light into glucose.")

print(result.original_text)   # ← byte-identical to input, always
print(result.to_html())       # ← full illustrated HTML fragment
print(result.to_markdown())   # ← emoji-rich Markdown
print(result.to_json_map())   # ← structured JSON for custom renderers
```

```bash
# CLI usage
echo "Explain quantum entanglement" | python -m textprism.cli overlay - -f html --theme dark
```

---

## 🗂️ Project Layout

```
TextPrism/
├── 🌐 src/
│   ├── app.py              ← FastAPI routes + topic-theme selection
│   ├── emoji_engine.py     ← 77k-asset lookup, vibrancy upgrade, inline SVG
│   └── llm_client.py       ← Gemini API wrapper
├── 📦 textprism/           ← pip-installable SDK
│   ├── core.py             ← Text → VisualDoc pipeline
│   ├── overlay.py          ← Non-destructive OverlayResult
│   ├── ascii_art.py        ← SHAPE_IT ASCII art engine
│   └── renderers/          ← html / markdown / json_map
├── 🎨 templates/
│   └── explanation.html    ← Full visual UI (animations, lightbox, themes)
├── 📚 data/
│   ├── clipart_index.json  ← 76 906 SVG keywords
│   ├── emoji_index.json    ← 328 emoji
│   └── heroicon_index.json ← 710 Heroicons
├── 🧪 tests/               ← 57 tests (pytest)
└── 📖 docs/                ← PROGRESS, CODE_MAP, plans
```

---

## 🎨 Visual Pipeline (deep dive)

```
 Input text
     │
     ▼
 ┌─────────────────────────────────────────────────────────┐
 │  L1  Lexicon Vocab Injection                            │
 │      Top 150 vibrant keywords injected into LLM prompt │
 └───────────────────────┬─────────────────────────────────┘
                         │
                         ▼
 ┌─────────────────────────────────────────────────────────┐
 │  L2  Vibrancy Auto-Upgrade                              │
 │      Dull synonyms swapped for vivid alternatives       │
 └───────────────────────┬─────────────────────────────────┘
                         │
                         ▼
 ┌─────────────────────────────────────────────────────────┐
 │  L3  Hero Illustrations + Inline SVG                   │
 │      136px hero icon per section; tiered inline icons  │
 │      Title 52px · Sentence 36px · Bullet 24px          │
 └───────────────────────┬─────────────────────────────────┘
                         │
                         ▼
 ┌─────────────────────────────────────────────────────────┐
 │  L4  Interactive UI                                     │
 │      Scroll fade-in · Hover zoom · Lightbox · Mermaid  │
 │      zoom controls (+/- /1:1)                          │
 └───────────────────────┬─────────────────────────────────┘
                         │
                         ▼
 ┌─────────────────────────────────────────────────────────┐
 │  L5  Topic-Adaptive Themes                             │
 │      Crimson · Forest · Cyber · Gold · Lab · Clinical  │
 │      Cosmos · Vibrant — chosen by keyword matching     │
 └───────────────────────┬─────────────────────────────────┘
                         │
                         ▼
 ┌─────────────────────────────────────────────────────────┐
 │  L6  Magazine Layout Variants                          │
 │      hero-left · diagram-top · callout-split           │
 └───────────────────────┬─────────────────────────────────┘
                         │
                         ▼
       Illustrated HTML Page  /  SDK OverlayResult
```

---

## 🌈 Topic Themes at a Glance

| Theme | Trigger keywords | Accent |
|---|---|---|
| 🩸 **crimson** | blood, heart, medicine, virus | `#c0392b` |
| 🌲 **forest** | plant, ecology, biology, nature | `#27ae60` |
| 💻 **cyber** | code, network, software, AI | `#2980b9` |
| ⚗️ **lab** | chemistry, atom, reaction, element | `#8e44ad` |
| 🌌 **cosmos** | space, galaxy, orbit, star | `#1a1a2e` |
| 🏆 **gold** | history, civilization, culture | `#f39c12` |
| 🏥 **clinical** | health, anatomy, clinical | `#16a085` |
| ✨ **vibrant** | *(default)* | `#e91e63` |

---

## 📊 Visual Lexicon Stats

| Asset Type | Count | Format |
|---|---|---|
| Clipart SVG keywords | **76 906** | `.svg` |
| Emoji mappings | **328** | Unicode |
| Heroicons | **710** | Inline SVG |
| **Total** | **~78 000** | — |

---

## 🧪 Running Tests

```bash
# Full suite (57 tests)
./venv/bin/python3 -m pytest tests/ -v

# Specific suites
./venv/bin/python3 -m pytest tests/test_sdk_overlay.py          # SDK + overlay
./venv/bin/python3 -m pytest tests/test_comprehensive_suite.py  # Core + visual
./venv/bin/python3 -m pytest tests/test_docs_consistency.py     # Docs integrity
```

---

## 🤖 LLM / Agent Integration

TextPrism is designed to be called **by** LLMs as a tool. See [`LLM_GUIDE.md`](LLM_GUIDE.md) for the full API contract, prompt templates, and examples.

```python
# Minimal SDK call for an LLM tool
from textprism import overlay
result = overlay(llm_output_text)
return result.to_html(theme="magazine")  # or "dark", "dashboard", "minimal"
```

---

## 📄 License

MIT © 2026 — see [LICENSE](LICENSE)

> **TextPrism** — _Every word deserves a picture._
