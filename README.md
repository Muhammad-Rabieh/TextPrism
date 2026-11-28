# ◆ TextPrism

**Turn plain text into colorful, illustrated, interactive HTML — automatically.**

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-Web_UI_%26_API-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Visual Lexicon](https://img.shields.io/badge/Visual_Lexicon-77%2C944_Assets-FF6B6B?style=for-the-badge)](#-visual-lexicon--77944-assets)
[![Themes](https://img.shields.io/badge/Auto_Themes-8_Color_Palettes-8E44AD?style=for-the-badge)](#-8-auto-selected-colour-themes)
[![License: GPL v3](https://img.shields.io/badge/License-GPL_v3-2563EB?style=for-the-badge&logo=gnu&logoColor=white)](LICENSE)
[![Tests](https://img.shields.io/badge/Tests-69_Unit_%7C_89_Live-16A34A?style=for-the-badge)](tests/)

> [!TIP]
> **No design work. No manual icon picking. No API key required.**
> Paste any plain text → TextPrism matches icons from **77,944 visual assets**, generates **diagrams & ASCII frames**, picks a **topic color theme**, and keeps your **original text 100% untouched**.

![TextPrism Web UI](assets/readme/landing_page.png)

---

## ■ What Does TextPrism Do? (10-Second Example)

**Input (Plain Text):**

```text
The human heart pumps oxygenated blood through four chambers.
It beats 72 times per minute to keep the body alive.
```

**Output (What TextPrism Generates Automatically):**

```text
+-----------------------------------------------------------------------+
|  [Theme: Crimson #c0392b]   [Hero Icon: Heart SVG]   [Layout: Split]  |
+-----------------------------------------------------------------------+
|  ► Title Banner & Topic Summary Icons                                 |
|  ► Sentence 1  [Heart Icon]   The human heart pumps oxygenated blood  |
|  ► Sentence 2  [Clock Icon]   It beats 72 times per minute...         |
|  ► Diagram     [Mermaid / ASCII Flowchart of the Circulatory Loop]    |
|  ► Interactive Click-to-Zoom Lightbox + Collapsible Sections + PDF    |
+-----------------------------------------------------------------------+
```

| ► What You Give It | ◆ What TextPrism Gives Back | Output Formats |
|:---|:---|:---|
| Plain text, notes, or articles | Illustrated, themed HTML page with matched icons | ![HTML](https://img.shields.io/badge/HTML-Magazine_%7C_Dark-2563EB?style=flat-square) |
| LLM / AI explanations | Granular per-sentence icons + Mermaid / SVG charts | ![Markdown](https://img.shields.io/badge/Markdown-ZIP_%2B_Assets-0D9488?style=flat-square) |
| Technical docs or tutorials | Auto-detected palette + hero SVGs + ASCII flowcharts | ![JSON](https://img.shields.io/badge/JSON-Structured_Map-D97706?style=flat-square) |
| Any text via Python SDK | Non-destructive overlay (byte-identical original) | ![PDF](https://img.shields.io/badge/PDF-Print_Ready-DC2626?style=flat-square) |

> [!IMPORTANT]
> **Non-Destructive Guarantee:** `OverlayResult.original_text` is ALWAYS byte-for-byte identical to your input text.

---

## ■ Visual Showcase

**► 1. 77,944 Icons Auto-Mapped + ASCII Frames**

![Icon and ASCII Showcase](assets/readme/ascii_showcase.png)

**► 2. Auto-Generated Mermaid Diagrams**

![Mermaid Diagram Showcase](assets/readme/mermaid_showcase.png)

**► 3. Scalable SVG Infographics Per Topic**

![SVG Diagram Showcase](assets/readme/svg_diagram_example.svg)

---

## ■ Run Locally — One Command

> [!NOTE]
> **Works out of the box with zero API keys.** Uses the local 77k Visual Lexicon by default, and lets you copy-paste prompts to any free AI chat (ChatGPT, Claude, Gemini) manually.

```bash
git clone https://github.com/Muhammad-Rabieh/TextPrism.git && cd TextPrism && python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt && python -m src.app
```

► Open **http://localhost:8000** in your browser — done!

**Windows (PowerShell):**

```powershell
git clone https://github.com/Muhammad-Rabieh/TextPrism.git; cd TextPrism; python -m venv venv; .\venv\Scripts\Activate.ps1; pip install -r requirements.txt; python -m src.app
```

| Mode | Badge | How to Use |
|:---|:---|:---|
| **Add Graphics Only (Keep Text)** | ![No AI Needed](https://img.shields.io/badge/Instant-No_AI_Needed-16A34A?style=flat-square) | Paste text → click **Add Graphics Only** → icons & diagrams attached, text untouched |
| **Explain & Map with AI** | ![AI Magic](https://img.shields.io/badge/AI_Magic-No_API_Key-7C3AED?style=flat-square) | Click **Generate Magic Prompt** → paste in ChatGPT/Claude → paste reply back → **Render** |
| **Auto-AI (Optional)** | ![Auto AI](https://img.shields.io/badge/Optional-Gemini_%2F_Ollama-2563EB?style=flat-square) | Copy `.env.example` → `.env` and add `GEMINI_API_KEY` or `OLLAMA_HOST` |

---

## ■ 7-Layer Visual Richness Pipeline

```text
+-------------------------------------------------------------------+
|  [ Your Plain Text ]                                              |
+-------------------------------------------------------------------+
         │
         ▼
+-------------------------------------------------------------------+
|  ◆ TextPrism Engine                                               |
|  ├── L1 · 77k lexicon keyword hints injected into LLM prompt      |
|  ├── L2 · Vibrancy engine upgrades dull words                     |
|  ├── L3 · Hero SVG illustration per section (136 px)              |
|  ├── L4 · Scroll fade-in · hover zoom · lightbox                  |
|  ├── L5 · Topic-adaptive colour theme (8 palettes)                |
|  ├── L6 · Magazine layout variants per section                    |
|  └── L7 · Original bytes preserved forever                        |
+-------------------------------------------------------------------+
         │
         ▼
+-------------------------------------------------------------------+
|  ★ Illustrated, Interactive HTML / Markdown / JSON Output         |
+-------------------------------------------------------------------+
```

| Layer | Badge | What It Adds |
|:---:|:---|:---|
| **L1** | ![L1](https://img.shields.io/badge/L1-Lexicon_Hints-2563EB?style=flat-square) | 77k-word lexicon hints in LLM prompt so it picks visualisable words |
| **L2** | ![L2](https://img.shields.io/badge/L2-Vibrancy_Engine-7C3AED?style=flat-square) | Dull synonyms swapped for vivid, colorful illustrations |
| **L3** | ![L3](https://img.shields.io/badge/L3-Hero_SVG-EC4899?style=flat-square) | Hero SVG illustration (136 px) at the top of every section |
| **L4** | ![L4](https://img.shields.io/badge/L4-Interactive_UI-0D9488?style=flat-square) | Scroll fade-in, hover zoom, click-to-zoom lightbox, Mermaid zoom |
| **L5** | ![L5](https://img.shields.io/badge/L5-Topic_Theme-D97706?style=flat-square) | Topic-adaptive colour theme — auto-selected from 8 palettes |
| **L6** | ![L6](https://img.shields.io/badge/L6-Magazine_Layout-16A34A?style=flat-square) | Layout variants (`hero-left`, `diagram-top`, `callout-split`) |
| **L7** | ![L7](https://img.shields.io/badge/L7-Byte_Identity-DC2626?style=flat-square) | Non-destructive SDK overlay — original text preserved byte-for-byte |

---

## ■ Two Usage Paths

```text
[ PATH A — Human uses the Web UI ]
  Browser  ──►  POST /explain  ──►  Illustrated HTML Page
                (paste text,        (icons, diagrams,
                 pick language)      themes, animations)

[ PATH B — LLM uses TextPrism as a tool ]
  Your text
      │
      ▼
  POST /magic-prompt/unified   ◄── Builds prompt (150 visual keyword hints)
      │  returns: LLM-ready prompt
      ▼
  Your LLM (Gemini / GPT / Claude)
      │  returns: hybrid-format text
      ▼
  POST /render-magic           ◄── Renders the response
      │  returns: illustrated HTML
      ▼
  Full visual page — icons, diagrams, themes, animations
```

---

## ■ 8 Auto-Selected Colour Themes

TextPrism reads the topic and picks the right palette **automatically**:

| Theme Swatch | Trigger Keywords | Hex Accent |
|:---|:---|:---:|
| ![crimson](https://img.shields.io/badge/crimson-blood_%7C_heart_%7C_security-c0392b?style=for-the-badge) | blood, heart, medicine, surgery, danger | `#c0392b` |
| ![forest](https://img.shields.io/badge/forest-plant_%7C_ecology_%7C_nature-27ae60?style=for-the-badge) | plant, ecology, biology, nature, leaf | `#27ae60` |
| ![cyber](https://img.shields.io/badge/cyber-code_%7C_network_%7C_AI-2980b9?style=for-the-badge) | code, network, software, AI, database | `#2980b9` |
| ![lab](https://img.shields.io/badge/lab-chemistry_%7C_atom_%7C_dna-8e44ad?style=for-the-badge) | chemistry, atom, reaction, element, dna | `#8e44ad` |
| ![cosmos](https://img.shields.io/badge/cosmos-space_%7C_galaxy_%7C_star-1a1a2e?style=for-the-badge) | space, galaxy, orbit, star, universe | `#1a1a2e` |
| ![gold](https://img.shields.io/badge/gold-history_%7C_culture_%7C_finance-f39c12?style=for-the-badge) | history, civilization, culture, empire | `#f39c12` |
| ![clinical](https://img.shields.io/badge/clinical-health_%7C_anatomy_%7C_body-16a085?style=for-the-badge) | health, anatomy, clinical, body, doctor | `#16a085` |
| ![vibrant](https://img.shields.io/badge/vibrant-default_palette-e91e63?style=for-the-badge) | *(default for everything else)* | `#e91e63` |

---

## ■ Visual Lexicon — 77,944 Assets

| Asset Type | Count | Format |
|:---|---:|:---:|
| • Clipart SVG keywords | **76,906** | `.svg` |
| • Emoji mappings | **328** | Unicode / OpenMoji PNG |
| • Heroicons | **710** | Inline SVG |
| ★ **Total searchable vocabulary** | **77,944** | — |

> • When the `data/` folder is absent the SDK silently falls back to built-in Unicode symbols — no crashes, no config needed.

---

## ■ Python SDK — Zero Server, Zero LLM Key

```python
from textprism import overlay  # uses textprism.overlay internally

text = """The human heart pumps oxygenated blood through four chambers:
the left ventricle, right ventricle, left atrium, and right atrium.
It beats approximately 72 times per minute at rest."""

result = overlay(text)

# ✓ Original is ALWAYS preserved byte-for-byte
assert result.original_text == text

# ► Render in any format or theme
result.to_html(theme="magazine")     # full illustrated HTML
result.to_html(theme="dark")         # dark mode
result.to_html(theme="dashboard")    # dashboard style
result.to_html(theme="minimal")      # clean minimal
result.to_markdown()                 # Markdown with visual annotations
result.to_json_map()                 # structured JSON map

# ► LLM can attach custom diagrams per paragraph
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

## ■ Command Line

```bash
# ► File → illustrated HTML
textprism overlay report.txt -f html --theme dark -o report.html

# ► Stdin → Markdown
echo "Black holes warp spacetime so severely that escape velocity exceeds c." \
  | textprism overlay - -f markdown

# ► Look up an icon for any word
textprism lookup rocket

# ► Generate ASCII art shapes
textprism shape "Input -> Process -> Output" --kind flowchart

# ► Show full lexicon stats
textprism stats
```

---

## ■ Project Structure

```text
TextPrism/
├── textprism/                 ◄ pip-installable SDK
│   ├── core.py                ◄ Text → VisualDoc pipeline
│   ├── overlay.py             ◄ Non-destructive OverlayResult (byte-identity guarantee)
│   ├── ascii_art.py           ◄ SHAPE_IT engine: 8 shape kinds
│   ├── cli.py                 ◄ CLI: overlay, lookup, shape, stats
│   └── renderers/             ◄ html (4 themes), markdown, json_map
├── src/
│   ├── app.py                 ◄ FastAPI server (explain, shape-it, render-magic...)
│   ├── emoji_engine.py        ◄ 77k-asset lookup, vibrancy upgrade, inline SVG
│   └── llm_client.py          ◄ Gemini API wrapper
├── templates/
│   └── explanation.html       ◄ Full visual UI (hero SVGs, animations, lightbox)
├── data/                      ◄ 1.3 GB Visual Lexicon (optional — SDK works without it)
├── tests/                     ◄ Unit, SDK, docs consistency, live HTTP tests
└── docs/                      ◄ CODE_MAP, PROGRESS, VISUAL_RICHNESS_PLAN, LAUNCH_GUIDE
```

---

## ■ Run the Tests

```bash
# ✓ Unit, headless LLM & docs tests — offline (~10 s)
./venv/bin/python3 -m pytest tests/test_comprehensive_suite.py \
                              tests/test_sdk_overlay.py \
                              tests/test_headless_llm.py \
                              tests/test_docs_consistency.py \
                              tests/test_readme_portability.py -v

# ► Live integration tests — 89 checks across all routes (starts server automatically)
./venv/bin/python3 tests/test_live_comprehensive.py
```

---

## ■ LLM & Agent Integration

TextPrism is designed to be called **by** an LLM as a tool. See [`LLM_GUIDE.md`](LLM_GUIDE.md) for the full API contract, prompt templates, and annotated examples. See [`llms.txt`](llms.txt) and [`AGENTS.md`](AGENTS.md) for machine-readable agent instructions.

```python
# Minimal LLM tool pattern (textprism.overlay)
from textprism import overlay
result = overlay(llm_output_text)
return result.to_html(theme="magazine")   # or "dark" | "dashboard" | "minimal"
```

---

## ■ Documentation

| File | Contents |
|:---|:---|
| [`LLM_GUIDE.md`](LLM_GUIDE.md) | API contract, prompt templates, SDK examples for LLMs |
| [`llms.txt`](llms.txt) | Machine-readable repository summary for LLMs |
| [`AGENTS.md`](AGENTS.md) | Instructions for AI coding agents |
| [`docs/CODE_MAP.md`](docs/CODE_MAP.md) | Every file, class, and function explained |
| [`docs/PROGRESS.md`](docs/PROGRESS.md) | Phase-by-phase development history |
| [`docs/VISUAL_RICHNESS_PLAN.md`](docs/VISUAL_RICHNESS_PLAN.md) | The 7-layer visual richness system |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | How to contribute and run tests |

---

## ■ License

**GNU General Public License v3.0** — see [LICENSE](LICENSE)

✓ Free to use, study, modify, and distribute under the same license.

---

★ *TextPrism* · [Issues](https://github.com/Muhammad-Rabieh/TextPrism/issues) · [Discussions](https://github.com/Muhammad-Rabieh/TextPrism/discussions)
