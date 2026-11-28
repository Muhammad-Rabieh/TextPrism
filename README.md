<div align="center">

# TextPrism

### *Turn any plain text into a rich, illustrated, interactive visual explanation — instantly*

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-REST_API-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![License: GPL v3](https://img.shields.io/badge/License-GPL_v3-blue?style=for-the-badge&logo=gnu&logoColor=white)](LICENSE)
[![Lexicon](https://img.shields.io/badge/Visual_Lexicon-77%2C944_assets-FF6B6B?style=for-the-badge)](#-visual-lexicon--77944-assets)
[![Tests](https://img.shields.io/badge/Tests-89%2F89_live_%7C_57%2F57_unit-4CAF50?style=for-the-badge)](tests/)

</div>

---

## Visual Showcase

### 1. The Web UI — Paste Text, Get Illustrated Explanations
![TextPrism Landing Page](assets/readme/landing_page.png)

### 2. Scalable Vector Infographics & Diagrams
![SVG Diagram Showcase](assets/readme/svg_diagram_example.svg)

### 3. 77k+ Icon Mapping & SHAPE_IT ASCII Frames
![Icon and ASCII Showcase](assets/readme/ascii_showcase.png)

### 4. Interactive Mermaid Diagrams
![Mermaid Diagram Showcase](assets/readme/mermaid_showcase.png)

---

## What Does TextPrism Actually Do?

Feed it **any plain text**. It gives back a **fully-illustrated, themed, interactive HTML page** — icons matched to every concept from a 77,944-asset lexicon, Mermaid diagrams auto-generated, animated collapsible sections, and a colour theme chosen to match the topic.

> No design work. No manual icon picking. No formatting. All automatic.

---

## 7-Layer Visual Richness Pipeline

Every TextPrism output is built from **7 stacked visual layers**:

| Layer | What it adds to your output |
|:---:|---|
| **L1** | **77k-word lexicon hints** injected into the LLM prompt so it picks vivid, illustratable words |
| **L2** | **Vibrancy engine** — dull synonyms swapped for vivid alternatives before rendering |
| **L3** | **Hero SVG illustration** (136 px) at the top of every section, matched to the topic |
| **L4** | **Interactive UI** — scroll fade-in, hover zoom, click-to-zoom lightbox, Mermaid zoom controls |
| **L5** | **Topic-adaptive colour theme** — auto-selected from 8 palettes based on the text content |
| **L6** | **Magazine layout variants** — `hero-left`, `diagram-top`, `callout-split` assigned per section |
| **L7** | **SDK overlay** — non-destructive: your original bytes are always preserved byte-for-byte |

---

## 8 Auto-Selected Colour Themes

TextPrism reads the topic and picks the right palette automatically:

| Theme | Trigger keywords | Accent colour |
|---|---|---|
| **crimson** | blood, heart, medicine, surgery | `#c0392b` |
| **forest** | plant, ecology, biology, nature | `#27ae60` |
| **cyber** | code, network, software, AI, data | `#2980b9` |
| **lab** | chemistry, atom, reaction, element | `#8e44ad` |
| **cosmos** | space, galaxy, orbit, star, universe | `#1a1a2e` |
| **gold** | history, civilization, culture, empire | `#f39c12` |
| **clinical** | health, anatomy, clinical, body | `#16a085` |
| **vibrant** | *(default for everything else)* | `#e91e63` |

---

## How the Full Pipeline Works

```
 PATH A — Human uses the Web UI
 ──────────────────────────────────────────────────────────
  Browser  -->  POST /explain  -->  Illustrated HTML Page
                (paste text,        (all 7 visual layers)
                 pick language)


 PATH B — LLM uses TextPrism as a tool
 ──────────────────────────────────────────────────────────
  Your text
     |
     v
  POST /magic-prompt/unified         <-- TextPrism builds the prompt
     |  returns: LLM-ready prompt        (with 150 visual keyword hints)
     v
  Your LLM (Gemini / GPT / Claude)
     |  returns: hybrid-format text
     v
  POST /render-magic                 <-- TextPrism renders the response
     |  returns: illustrated HTML
     v
  Full visual page — icons, diagrams, themes, animations
```

---

## Visual Lexicon — 77,944 Assets

| Asset type | Count | Format |
|---|---:|---|
| Clipart SVG keywords | **76,906** | `.svg` files |
| Emoji mappings | **328** | Unicode / OpenMoji PNG |
| Heroicons | **710** | Inline SVG |
| **Total searchable vocabulary** | **77,944** | — |

> When the `data/` folder is absent the SDK silently falls back to Unicode emoji — no crashes, no config.

---

## Run Locally in 3 Steps (For Humans)

**No API key required to start!** TextPrism works out of the box with its local 77k-asset Visual Lexicon, and also lets you copy-paste prompts to/from any free AI chat (ChatGPT, Claude, Gemini).

### 1. Clone & create a virtual environment

```bash
git clone https://github.com/Muhammad-Rabieh/TextPrism.git
cd TextPrism

# Linux / macOS
python3 -m venv venv && source venv/bin/activate

# Windows (PowerShell)
# python -m venv venv
# .\venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```bash
pip install -r requirements.txt

# Optional: only needed if you want PDF export
playwright install chromium
```

### 3. Start the app & open your browser

```bash
python -m src.app
```

Now open **[http://localhost:8000](http://localhost:8000)** in your browser:
1. **Instant Visual Mode:** Paste any text, choose a language, and click **Explain**.
2. **AI Magic Mode (no API key needed):** Click **Generate Magic Prompt**, copy it into ChatGPT / Claude / Gemini, paste the reply back into TextPrism, and render.
3. **Optional Auto-AI (`.env`):** Copy `.env.example` to `.env` and add `GEMINI_API_KEY` or `OLLAMA_HOST` if you want one-click automatic AI generation.

### Python SDK (zero server, zero LLM key needed)

```python
from textprism import overlay

text = """The human heart pumps oxygenated blood through four chambers:
the left ventricle, right ventricle, left atrium, and right atrium.
It beats approximately 72 times per minute at rest."""

result = overlay(text)

# Original is ALWAYS preserved byte-for-byte
assert result.original_text == text

# Render in any format or theme
result.to_html(theme="magazine")     # full illustrated HTML
result.to_html(theme="dark")         # dark mode
result.to_html(theme="dashboard")    # dashboard style
result.to_html(theme="minimal")      # clean minimal
result.to_markdown()                 # Markdown with visual annotations
result.to_json_map()                 # structured JSON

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

### Command Line

```bash
# File -> illustrated HTML
textprism overlay report.txt -f html --theme dark -o report.html

# Stdin -> Markdown
echo "Black holes warp spacetime so severely that escape velocity exceeds c." \
  | textprism overlay - -f markdown

# Look up an icon for any word
textprism lookup rocket

# Generate ASCII art shapes
textprism shape "Input -> Process -> Output" --kind flowchart

# Show full lexicon stats
textprism stats
```

---

## Project Structure

```
TextPrism/
├── src/
│   ├── app.py              <- FastAPI server (explain, shape-it, render-magic, export, ...)
│   ├── emoji_engine.py     <- 77k-asset lookup, vibrancy upgrade, inline SVG, L1 vocab injection
│   └── llm_client.py       <- Gemini API wrapper
├── textprism/              <- pip-installable SDK (only requires pyfiglet)
│   ├── core.py             <- Text -> VisualDoc pipeline
│   ├── overlay.py          <- Non-destructive OverlayResult (byte-identity guarantee)
│   ├── ascii_art.py        <- SHAPE_IT engine: 8 shape kinds
│   ├── cli.py              <- CLI: overlay, lookup, shape, stats
│   └── renderers/          <- html (4 themes), markdown, json_map
├── templates/
│   └── explanation.html    <- Full visual UI (hero SVGs, scroll animations, lightbox, Mermaid zoom)
├── data/                   <- 1.3 GB Visual Lexicon (optional — SDK falls back without it)
├── tests/                  <- Unit, SDK, docs consistency, and live HTTP integration tests
└── docs/                   <- CODE_MAP, PROGRESS, VISUAL_RICHNESS_PLAN, LAUNCH_GUIDE
```

---

## Run the Tests

```bash
# Unit & docs tests — 57 checks, offline
./venv/bin/python3 -m pytest tests/test_comprehensive_suite.py \
                              tests/test_sdk_overlay.py \
                              tests/test_docs_consistency.py -v

# Live integration tests — 89 checks across all routes (starts server automatically)
./venv/bin/python3 tests/test_live_comprehensive.py
```

---

## LLM & Agent Integration

TextPrism is designed to be called **by** an LLM as a tool. See [`LLM_GUIDE.md`](LLM_GUIDE.md) for the full API contract, prompt templates, and annotated examples, and [`llms.txt`](llms.txt) / [`AGENTS.md`](AGENTS.md) for machine-readable agent instructions.

```python
# Minimal LLM tool pattern (textprism.overlay)
from textprism import overlay
result = overlay(llm_output_text)
return result.to_html(theme="magazine")   # or "dark" | "dashboard" | "minimal"
```

---

## Documentation

| File | Contents |
|---|---|
| [`LLM_GUIDE.md`](LLM_GUIDE.md) | API contract, prompt templates, SDK examples for LLMs |
| [`llms.txt`](llms.txt) | Machine-readable repository summary for LLMs |
| [`AGENTS.md`](AGENTS.md) | Instructions for AI coding agents |
| [`docs/CODE_MAP.md`](docs/CODE_MAP.md) | Every file, class, and function explained |
| [`docs/PROGRESS.md`](docs/PROGRESS.md) | Phase-by-phase development history |
| [`docs/VISUAL_RICHNESS_PLAN.md`](docs/VISUAL_RICHNESS_PLAN.md) | The 7-layer visual richness system |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | How to contribute and run tests |

---

## License

**GNU General Public License v3.0** — see [LICENSE](LICENSE)

Free to use, study, modify, and distribute under the same license.
