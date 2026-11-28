<div align="center">

# 🔮 TextPrism

### *Turn any plain text into a rich, illustrated, interactive visual explanation — instantly*

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-REST_API-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![License: GPL v3](https://img.shields.io/badge/License-GPL_v3-blue?style=for-the-badge&logo=gnu&logoColor=white)](LICENSE)
[![Lexicon](https://img.shields.io/badge/Visual_Lexicon-77%2C944_assets-FF6B6B?style=for-the-badge)](#-visual-lexicon--77944-assets)
[![Tests](https://img.shields.io/badge/Tests-89%2F89_live_%7C_57%2F57_unit-4CAF50?style=for-the-badge)](tests/)

</div>

---

## 🎬 What Does TextPrism Actually Do?

Feed it **any text**. It gives back a **fully-illustrated, themed, interactive HTML page** — icons matched to every concept, Mermaid diagrams auto-generated, animated sections, and a colour theme chosen to match the topic.

> No design work. No manual icon picking. No formatting. All automatic.

### Before → After

<table>
<tr>
<th>📄 You send this plain text</th>
<th>🌈 TextPrism returns this</th>
</tr>
<tr>
<td valign="top">

```
Photosynthesis is the process by
which plants use sunlight, water
and carbon dioxide to produce
oxygen and glucose. It occurs
in the chloroplasts of plant
cells using the green pigment
chlorophyll.
```

</td>
<td valign="top">

```
╭──────────────────────────────────╮
│ 🌿  PHOTOSYNTHESIS               │
│      ━━━━━━━━━━━━━━━━━━━━━━━━━   │
│                                  │
│  🌿  Theme: forest (auto-picked) │
│  🎨  Accent colour: #27ae60      │
│                                  │
│ ▼ Light Reactions           [▾]  │
│   🌊 icon  Water splits → O₂    │
│   ⚡ icon  ATP is synthesized    │
│   ☀️ icon  Photons absorbed      │
│                                  │
│ ▼ Calvin Cycle              [▾]  │
│   🧪 icon  CO₂ fixed to sugars  │
│   🍬 icon  Glucose produced      │
│                                  │
│ ┌── Mermaid diagram ──────────┐  │
│ │ flowchart LR                │  │
│ │  Sun-->Leaf-->ATP-->Glucose  │  │
│ └─────────────────────────────┘  │
│                                  │
│ [🔍 click any icon to zoom]      │
│ [sections collapse on click]     │
│ [fades in as you scroll]         │
╰──────────────────────────────────╯
```

</td>
</tr>
</table>

---

## ✨ What You Actually Get in the Output

Every TextPrism response is built from **7 stacked visual layers**:

| Layer | What it adds to your output |
|:---:|---|
| **L1** 🔡 | **77k-word lexicon** hints injected into the LLM prompt so it picks vivid, illustratable words |
| **L2** ✨ | **Vibrancy engine** — dull synonyms swapped for vivid alternatives before rendering |
| **L3** 🖼️ | **Hero SVG illustration** (136 px) at the top of every section, matched to the topic |
| **L4** 🖱️ | **Interactive UI** — scroll fade-in, hover zoom, click-to-zoom lightbox, Mermaid zoom controls |
| **L5** 🎨 | **Topic-adaptive colour theme** — auto-selected from 8 palettes based on the text content |
| **L6** 📰 | **Magazine layout variants** — hero-left, diagram-top, callout-split, assigned per section |
| **L7** 📦 | **SDK overlay** — non-destructive: your original bytes are always preserved byte-for-byte |

---

## 🎨 8 Auto-Selected Colour Themes

TextPrism reads the topic and picks the right look — no config needed:

| Theme | Trigger keywords | Accent colour |
|---|---|:---:|
| 🩸 **crimson** | blood · heart · medicine · surgery | `#c0392b` |
| 🌲 **forest** | plant · ecology · biology · nature | `#27ae60` |
| 💻 **cyber** | code · network · software · AI · data | `#2980b9` |
| ⚗️ **lab** | chemistry · atom · reaction · element | `#8e44ad` |
| 🌌 **cosmos** | space · galaxy · orbit · star · universe | `#1a1a2e` |
| 🏆 **gold** | history · civilization · culture · empire | `#f39c12` |
| 🏥 **clinical** | health · anatomy · clinical · body | `#16a085` |
| ✨ **vibrant** | *(default for everything else)* | `#e91e63` |

---

## 🔄 How the Full Pipeline Works

```
  Your text                                     Illustrated output
  ─────────                                     ──────────────────

  "The human heart pumps blood                  🩸 crimson theme (auto)
   through four chambers..."        ──────▶     🫀 Hero heart SVG (136px)
                                                📊 Mermaid diagram
                                                [▾] Collapsible sections
                                                🔍 Click-to-zoom icons
                                                ✨ Scroll fade-in animations
```

**Two integration paths:**

```
 PATH A — Human uses the web UI
 ───────────────────────────────────────────────────
  Browser  ──▶  POST /explain  ──▶  HTML page
                (paste text,         (all 7 layers)
                 pick language)


 PATH B — LLM uses TextPrism as a tool
 ───────────────────────────────────────────────────
  Your text
     │
     ▼
  POST /magic-prompt/unified          ← TextPrism builds the prompt
     │  returns: LLM-ready prompt       (with 150 visual keyword hints)
     ▼
  Your LLM  (Gemini / GPT / Claude)
     │  returns: hybrid-format text
     ▼
  POST /render-magic                  ← TextPrism renders the response
     │  returns: illustrated HTML
     ▼
  🌈 Full visual page — icons, diagrams, themes, animations
```

---

## 📦 Visual Lexicon — 77,944 Assets

| Asset type | Count | Format |
|---|---:|---|
| 🎨 Clipart SVG keywords | **76,906** | `.svg` files |
| 😀 Emoji mappings | **328** | Unicode chars |
| 🔷 Heroicons | **710** | Inline SVG |
| **Total searchable vocabulary** | **77,944** | — |

> When the `data/` folder is absent the SDK silently falls back to Unicode emoji — no crashes, no config.

---

## 🚀 Get Started in 2 Minutes

### 🌐 Web UI (full visual experience)

```bash
git clone https://github.com/yourname/textprism.git && cd textprism
pip install -r requirements.txt
export GEMINI_API_KEY=your_key_here
uvicorn src.app:app --reload --port 8000
# → open http://localhost:8000, paste any text, hit Go
```

---

### 🐍 Python SDK (zero server, zero LLM key needed)

```python
from textprism import overlay

text = """The human heart pumps oxygenated blood through four chambers:
the left ventricle, right ventricle, left atrium, and right atrium.
It beats approximately 72 times per minute at rest."""

result = overlay(text)

# Original is ALWAYS preserved byte-for-byte — guaranteed
assert result.original_text == text               # ✅

# Render in any format or theme
result.to_html(theme="magazine")     # 🌈 full illustrated HTML
result.to_html(theme="dark")         # 🌑 dark mode
result.to_html(theme="dashboard")    # 📊 dashboard style
result.to_html(theme="minimal")      # 🧊 clean minimal
result.to_markdown()                 # 📝 emoji-rich Markdown
result.to_json_map()                 # 🗂️  structured JSON

# LLM can attach custom diagrams per paragraph
result = overlay(
    text,
    annotations=[{
        "paragraph": 0,
        "keywords": ["heart", "blood", "pump"],
        "mermaid": "flowchart LR\n  Heart-->Arteries-->Organs-->Veins-->Heart",
        "note": "Closed circulatory loop"
    }]
)
```

---

### 💻 Command Line

```bash
# File → illustrated HTML
textprism overlay report.txt -f html --theme dark -o report.html

# Stdin → Markdown
echo "Black holes warp spacetime so severely that escape velocity exceeds c." \
  | textprism overlay - -f markdown

# Look up an icon for any word
textprism lookup rocket
# → {"type": "openmoji", "src": "data:image/png;base64,..."}

# Generate ASCII art shapes
textprism shape "Input -> Process -> Output" --kind flowchart
# → ┌─────────┐    ┌─────────┐    ┌─────────┐
#   │  Input  │───▶│ Process │───▶│  Output │
#   └─────────┘    └─────────┘    └─────────┘

# Show full lexicon stats
textprism stats
```

---

## 🗂️ Project Structure

```
TextPrism/
├── 🌐 src/
│   ├── app.py              ← FastAPI (12 routes: explain · shape-it · render-magic · export · …)
│   ├── emoji_engine.py     ← 77k-asset lookup, vibrancy upgrade, inline SVG, L1 vocab injection
│   └── llm_client.py       ← Gemini API wrapper
│
├── 📦 textprism/           ← pip-installable SDK (only requires pyfiglet)
│   ├── core.py             ← Text → VisualDoc pipeline
│   ├── overlay.py          ← Non-destructive OverlayResult (byte-identity guarantee)
│   ├── ascii_art.py        ← SHAPE_IT engine: 8 shape kinds
│   ├── cli.py              ← CLI: overlay · lookup · shape · stats
│   └── renderers/
│       ├── html.py         ← 4 HTML themes + topic-adaptive accents + hero icons + lightbox
│       ├── markdown.py     ← Emoji-rich Markdown
│       └── json_map.py     ← Structured JSON
│
├── 🎨 templates/
│   └── explanation.html    ← Full visual UI: hero SVGs · scroll animations · lightbox
│                             · Mermaid zoom (+/-/1:1) · collapsible sections · RTL · print CSS
│
├── 📚 data/                ← 1.3 GB Visual Lexicon (optional — SDK falls back without it)
│   ├── clipart_index.json  ← 76,906 SVG keywords
│   ├── emoji_index.json    ← 328 emoji
│   └── heroicon_index.json ← 710 Heroicons
│
├── 🧪 tests/
│   ├── test_comprehensive_suite.py   ← 57 unit tests (SDK, shapes, routes, visual richness)
│   ├── test_sdk_overlay.py           ← SDK + overlay + all 4 themes
│   ├── test_docs_consistency.py      ← Docs integrity + no broken links
│   └── test_live_comprehensive.py    ← 89 live HTTP tests (A–F: human, LLM, icons, edges)
│
└── 📖 docs/
    ├── CODE_MAP.md              ← Every file, class, and function
    ├── PROGRESS.md              ← Phase-by-phase development log
    └── VISUAL_RICHNESS_PLAN.md  ← The 7-layer visual system design
```

---

## 🧪 Run the Tests

```bash
# Unit tests — 57 checks, no server needed, ~6 s
./venv/bin/python3 -m pytest tests/test_comprehensive_suite.py \
                              tests/test_sdk_overlay.py \
                              tests/test_docs_consistency.py -v

# Live integration tests — 89 checks across all routes, starts server automatically
./venv/bin/python3 tests/test_live_comprehensive.py
```

> **Last result:** 57 / 57 unit ✅ · 89 / 89 live ✅

---

## 🤖 LLM & Agent Integration

TextPrism is designed to be called **by** an LLM as a tool. See [`LLM_GUIDE.md`](LLM_GUIDE.md) for the full API contract, prompt templates, and annotated examples.

```python
# Minimal LLM tool pattern
from textprism import overlay    # uses textprism.overlay internally
result = overlay(llm_output_text)
return result.to_html(theme="magazine")   # or "dark" | "dashboard" | "minimal"
```

---

## 📖 Documentation

| File | Contents |
|---|---|
| [`LLM_GUIDE.md`](LLM_GUIDE.md) | API contract, prompt templates, SDK examples for LLMs |
| [`docs/CODE_MAP.md`](docs/CODE_MAP.md) | Every file, class, and function explained |
| [`docs/PROGRESS.md`](docs/PROGRESS.md) | Phase-by-phase development history |
| [`docs/VISUAL_RICHNESS_PLAN.md`](docs/VISUAL_RICHNESS_PLAN.md) | The 7-layer visual richness system |

---

## 📄 License

**GNU General Public License v3.0** — see [LICENSE](LICENSE)

Free to use, study, modify, and distribute under the same license.

---

<div align="center">

**TextPrism** — *every word deserves a picture*

`text in` &nbsp;→&nbsp; 🔮 &nbsp;→&nbsp; `visual understanding out`

</div>
