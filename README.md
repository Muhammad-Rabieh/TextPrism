<div align="center">

```
╔══════════════════════════════════════════════════════════════════╗
║                                                                  ║
║   ████████╗███████╗██╗  ██╗████████╗    ██████╗ ██████╗ ██╗    ║
║      ██╔══╝██╔════╝╚██╗██╔╝╚══██╔══╝    ██╔══██╗██╔══██╗██║    ║
║      ██║   █████╗   ╚███╔╝    ██║       ██████╔╝██████╔╝██║    ║
║      ██║   ██╔══╝   ██╔██╗    ██║       ██╔═══╝ ██╔══██╗██║    ║
║      ██║   ███████╗██╔╝ ██╗   ██║       ██║     ██║  ██║██║    ║
║      ╚═╝   ╚══════╝╚═╝  ╚═╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝╚═╝    ║
║                                                                  ║
║        🌈  Turn Any Text Into a Visual Experience  🌈           ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝
```

**Feed text in. Get a stunning, illustrated, interactive visual explanation out.**

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-REST_API-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue?style=for-the-badge&logo=gnu&logoColor=white)](LICENSE)
[![Visual Lexicon](https://img.shields.io/badge/Visual_Lexicon-77k%2B_assets-FF6B6B?style=for-the-badge)](docs/CODE_MAP.md)
[![Tests](https://img.shields.io/badge/Tests-89%2F89_live_%7C_57%2F57_unit-4CAF50?style=for-the-badge)](tests/)

</div>

---

## 🔭 What Does It Do? (In 10 Seconds)

```
  YOU TYPE THIS:                        YOU GET THIS:
  ─────────────                         ─────────────────────────────────────
                                        ╭────────────────────────────────╮
  "Photosynthesis is the process        │  🌿 PHOTOSYNTHESIS              │
   by which plants convert              │  ─────────────────────────────  │
   sunlight into glucose using          │  ☀️ → 🌿 → ⚡ → 🍬             │
   chlorophyll in their                 │                                 │
   chloroplasts."                       │  [Section 1 ▼] Light Reactions  │
                                        │   🌊 Water splits → O₂ released │
              ──────────▶              │   ⚡ ATP is synthesized          │
                                        │                                 │
                                        │  [Section 2 ▼] Calvin Cycle     │
                                        │   🧪 CO₂ fixed into sugars      │
                                        │                                 │
                                        │  ┌──────────────────────────┐  │
                                        │  │flowchart LR              │  │
                                        │  │  Sun→Leaf→ATP→Glucose    │  │
                                        │  └──────────────────────────┘  │
                                        ╰────────────────────────────────╯
```

> **No design skills needed. No manual icon picking. No formatting work.**
> TextPrism does it all — icons, diagrams, colors, layouts, animations — automatically.

---

## ✨ What Makes It Special

<table>
<tr>
<td width="50%">

### 🎨 Visual Richness — 7 Layers
Every output is built from 7 stacked visual layers:

```
L1 ── 77k-word Lexicon Vocab Injection
L2 ── Vibrancy Auto-Upgrade Engine
L3 ── Hero Illustrations (136px SVG)
L4 ── Interactive UI (lightbox, zoom)
L5 ── Topic-Adaptive Color Themes
L6 ── Magazine Layout Variants
L7 ── SDK Overlay (4 themes)
```

</td>
<td width="50%">

### 🧠 Works With Any LLM
TextPrism generates the exact prompt to send to your LLM, then renders its output:

```
Your text
  │
  ▼
/magic-prompt/unified  ◀── gives you
  │                        the prompt
  ▼
  LLM (Gemini / GPT / etc.)
  │
  ▼
/render-magic  ◀── renders the
  │                LLM's response
  ▼
Illustrated HTML Page ✨
```

</td>
</tr>
</table>

---

## 🌈 Topic Themes — Auto-Selected, Zero Config

TextPrism reads your text and picks the right visual theme automatically:

```
  🩸 crimson   │  blood · heart · medicine · surgery
  🌲 forest    │  plant · ecology · biology · nature
  💻 cyber     │  code · network · software · AI · data
  ⚗️  lab       │  chemistry · atom · reaction · element
  🌌 cosmos    │  space · galaxy · orbit · star · universe
  🏆 gold      │  history · civilization · culture · empire
  🏥 clinical  │  health · anatomy · clinical · body
  ✨ vibrant   │  default — rich pink/purple, works for anything
```

---

## 📦 Visual Lexicon — 77,944 Assets

```
┌─────────────────────────────────────────────────────┐
│          VISUAL LEXICON BREAKDOWN                   │
│                                                     │
│  🎨 Clipart SVGs ─────────────── 76,906 keywords   │
│  😀 Emoji mappings ────────────────── 328 keywords  │
│  🔷 Heroicons (inline SVG) ───────── 710 keywords   │
│                                                     │
│  Total searchable vocabulary:  77,944 words         │
└─────────────────────────────────────────────────────┘
```

---

## 🚀 Get Started in 2 Minutes

### 🌐 Option A — Full Web UI

```bash
# 1  Clone & install
git clone https://github.com/yourname/textprism.git
cd textprism
pip install -r requirements.txt

# 2  Add your Gemini API key
export GEMINI_API_KEY=your_key_here

# 3  Launch
uvicorn src.app:app --reload --port 8000
```

**→ Open http://localhost:8000, paste any text, hit Go.**

---

### 🐍 Option B — Pure Python SDK (no server needed)

```python
from textprism import overlay

# Feed it any text
result = overlay("""
    The human heart pumps oxygenated blood through four chambers.
    It beats approximately 72 times per minute at rest.
""")

# Original text — ALWAYS byte-identical, never modified
assert result.original_text == original  # ✅ Guaranteed

# Render in any format
print(result.to_html(theme="magazine"))    # 🌈 Full illustrated HTML
print(result.to_html(theme="dark"))        # 🌑 Dark mode
print(result.to_html(theme="dashboard"))   # 📊 Data dashboard style
print(result.to_markdown())               # 📝 Emoji-rich Markdown
print(result.to_json_map())               # 🗂️ JSON for custom renderers
```

**→ No FastAPI. No Playwright. No `data/` folder required** — falls back to Unicode emoji automatically.

---

### 💻 Option C — Command Line

```bash
# Annotate a file → beautiful HTML
textprism overlay mytext.txt -f html --theme dark -o output.html

# Annotate from stdin → Markdown
echo "Quantum entanglement links particles across space." | textprism overlay - -f markdown

# Look up a word's visual icon
textprism lookup rocket

# Generate ASCII art shapes
textprism shape "Input -> Process -> Output" --kind flowchart

# Show lexicon stats
textprism stats
```

---

## 🗺️ How the Full Pipeline Works

```
 ┌─────────────────────────────────────────────────────────────────┐
 │                     HUMAN / LLM USER                           │
 │                   pastes or sends text                         │
 └───────────────────────────┬─────────────────────────────────────┘
                             │
              ┌──────────────▼──────────────┐
              │   POST /magic-prompt/unified │  ← Ask TextPrism for
              │   returns: LLM-ready prompt  │    the right prompt
              └──────────────┬──────────────┘
                             │
              ┌──────────────▼──────────────┐
              │        YOUR LLM             │  ← Gemini, GPT, Claude…
              │   returns: Hybrid format    │
              └──────────────┬──────────────┘
                             │
              ┌──────────────▼──────────────┐
              │   POST /render-magic         │  ← TextPrism renders it
              │   returns: Illustrated HTML  │
              └──────────────┬──────────────┘
                             │
 ┌───────────────────────────▼─────────────────────────────────────┐
 │   🌿 Hero Icon  │  ✨ Animated sections  │  🔍 Click-to-zoom    │
 │   📊 Diagram    │  🎨 Topic colour theme │  🖨️  Print-safe CSS   │
 │   🗂️ Collapsible │  📰 Magazine layout    │  🌍 Arabic RTL        │
 └─────────────────────────────────────────────────────────────────┘
```

---

## 🗂️ Project Layout

```
TextPrism/
│
├── 🌐 src/
│   ├── app.py              ← FastAPI server (all 12 routes)
│   ├── emoji_engine.py     ← 77k-asset lookup + vibrancy upgrade
│   └── llm_client.py       ← Gemini API wrapper
│
├── 📦 textprism/           ← pip-installable Python SDK
│   ├── core.py             ← Text → VisualDoc pipeline
│   ├── overlay.py          ← Non-destructive OverlayResult
│   ├── ascii_art.py        ← SHAPE_IT engine (8 shape kinds)
│   ├── cli.py              ← Command-line interface
│   └── renderers/
│       ├── html.py         ← 4 HTML themes (magazine/dark/dashboard/minimal)
│       ├── markdown.py     ← Emoji-rich Markdown renderer
│       └── json_map.py     ← Structured JSON renderer
│
├── 🎨 templates/
│   └── explanation.html    ← Full visual UI
│                             (scroll animations · lightbox · Mermaid zoom)
│
├── 📚 data/                ← 1.3 GB Visual Lexicon (optional)
│   ├── clipart_index.json  ← 76,906 SVG keywords
│   ├── emoji_index.json    ← 328 emoji
│   └── heroicon_index.json ← 710 Heroicons
│
├── 🧪 tests/
│   ├── test_comprehensive_suite.py   ← 57 unit tests
│   ├── test_sdk_overlay.py           ← SDK + overlay
│   ├── test_docs_consistency.py      ← Docs integrity
│   └── test_live_comprehensive.py    ← 89 live HTTP tests
│
└── 📖 docs/
    ├── CODE_MAP.md          ← Full code reference
    ├── PROGRESS.md          ← Development history
    └── VISUAL_RICHNESS_PLAN.md
```

---

## 🧪 Run the Tests

```bash
# Unit tests (57 — no server needed)
./venv/bin/python3 -m pytest tests/test_comprehensive_suite.py tests/test_sdk_overlay.py tests/test_docs_consistency.py -v

# Live integration tests (89 — starts server automatically)
./venv/bin/python3 tests/test_live_comprehensive.py
```

**Last result: 57/57 unit ✅ · 89/89 live ✅**

---

## 🤖 LLM & Agent Integration

TextPrism is built to be called **by** an LLM as a tool. See [`LLM_GUIDE.md`](LLM_GUIDE.md) for the full API contract, prompt templates, and annotated examples.

```python
# Minimal pattern for an LLM tool
from textprism import overlay                    # (uses textprism.overlay internally)
result = overlay(llm_output_text)
return result.to_html(theme="magazine")          # or "dark" | "dashboard" | "minimal"
```

---

## 📖 More Docs

| Document | What's in it |
|---|---|
| [`LLM_GUIDE.md`](LLM_GUIDE.md) | API contract, prompt templates, SDK examples |
| [`docs/CODE_MAP.md`](docs/CODE_MAP.md) | Every file, class, and function |
| [`docs/PROGRESS.md`](docs/PROGRESS.md) | Phase-by-phase development log |
| [`docs/VISUAL_RICHNESS_PLAN.md`](docs/VISUAL_RICHNESS_PLAN.md) | The 7-layer visual system design |

---

## 📄 License

**GNU General Public License v3.0** — see [LICENSE](LICENSE)

> Free to use, modify, and distribute under the same license.

---

<div align="center">

**TextPrism** — _Every word deserves a picture._

```
  ✦  text in  →  🌈 visual magic  →  understanding out  ✦
```

</div>
