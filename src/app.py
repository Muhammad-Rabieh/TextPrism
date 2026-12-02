#!/usr/bin/env python3
"""
TextPrism — FastAPI Backend (app.py)
================================================
Web server that orchestrates the visual explanation pipeline:
1. Serves the frontend UI
2. Accepts document text via POST
3. Uses SHAPE_IT + Visual Lexicon to generate annotated HTML
4. Serves OpenMoji PNGs and Heroicon SVGs

Part of TextPrism.
"""

import os
import sys
import json
import re
import traceback
import subprocess
from fastapi import FastAPI, Request, Form, BackgroundTasks
from fastapi.responses import HTMLResponse, JSONResponse, Response, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from dotenv import load_dotenv
import requests
import tempfile
import shutil
import zipfile
from pathlib import Path

# Add src to sys.path to allow sibling imports after reorganization
SRC_DIR = os.path.dirname(os.path.abspath(__file__))
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from shape_it import (
    draw_box, draw_titled_box, draw_pyramid, draw_diamond,
    draw_flowchart, draw_vertical_flow, draw_separator,
    draw_banner, draw_callout, draw_table, draw_arrow,
    draw_hierarchy, draw_triangle, BOX_STYLES
)
from emoji_engine import EmojiEngine
from utils import normalize_ascii
from chart_renderer import (
    render_charts_to_png_files,
    render_charts_to_data_uris,
    ensure_chromium_available,
    ChartRenderUnavailable,
    sanitize_svg_markup,
    launch_chromium,
)

# ─────────────────────────────────────────────────────────────
# Config
# ─────────────────────────────────────────────────────────────

load_dotenv()
# app.py is now in src/
SRC_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SRC_DIR)
DATA_DIR = os.path.join(PROJECT_ROOT, 'data')
# GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") # Removed

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "mistral:7b-instruct-q4_K_M")

# if GEMINI_API_KEY: # Removed
#     try: # Removed
#         genai.configure(api_key=GEMINI_API_KEY) # Removed
#         # Using flash for speed/cost effectiveness for mapping tasks # Removed
#         llm_model = genai.GenerativeModel('gemini-1.5-flash') # Removed
#         print("✅ Gemini AI initialized for semantic mapping") # Removed
#     except Exception as e: # Removed
#         print(f"⚠️ Failed to initialize Gemini: {e}") # Removed
#         llm_model = None # Removed
# else: # Removed
#     llm_model = None # Removed
#     print("ℹ️ GEMINI_API_KEY not found. Using heuristic mapping.") # Removed

app = FastAPI(
    title="Text Explain — Visual Lexicon for Semantic Text Annotation",
    description="Explain documents using SHAPE_IT ASCII, OpenMoji, and Heroicons",
    version="1.0.0",
)

# Mount static asset directories
app.mount("/static", StaticFiles(directory=os.path.join(PROJECT_ROOT, "static")), name="static")
app.mount("/icons/openmoji", StaticFiles(directory=os.path.join(DATA_DIR, "icons", "openmoji")), name="openmoji")
app.mount("/icons/heroicons", StaticFiles(directory=os.path.join(DATA_DIR, "icons", "heroicons")), name="heroicons")
app.mount("/clipart", StaticFiles(directory=os.path.join(DATA_DIR, "clipart")), name="clipart")
# Ensure output directory exists before mounting
os.makedirs(os.path.join(PROJECT_ROOT, "output"), exist_ok=True)
app.mount("/output", StaticFiles(directory=os.path.join(PROJECT_ROOT, "output")), name="output")

templates = Jinja2Templates(directory=os.path.join(PROJECT_ROOT, "templates"))

# Initialize the Visual Lexicon Engine
engine = EmojiEngine()

TOPIC_THEMES = {
    "crimson": {
        "keywords": {"security", "lock", "shield", "encryption", "password", "auth", "firewall", "danger", "attack", "protect"},
        "accent": "#dc2626", "accent_vibrant": "#ef4444", "accent2": "#f97316", "bg_tint": "#fef2f2",
    },
    "forest": {
        "keywords": {"nature", "tree", "plant", "water", "earth", "forest", "green", "ecology", "climate", "leaf", "grow"},
        "accent": "#16a34a", "accent_vibrant": "#10b981", "accent2": "#0d9488", "bg_tint": "#f0fdf4",
    },
    "cyber": {
        "keywords": {"code", "computer", "software", "ai", "algorithm", "network", "database", "server", "api", "cloud", "robot"},
        "accent": "#2563eb", "accent_vibrant": "#06b6d4", "accent2": "#6366f1", "bg_tint": "#eff6ff",
    },
    "gold": {
        "keywords": {"finance", "money", "bank", "business", "market", "profit", "economy", "trade", "dollar", "invest"},
        "accent": "#d97706", "accent_vibrant": "#f59e0b", "accent2": "#b45309", "bg_tint": "#fffbeb",
    },
    "lab": {
        "keywords": {"science", "atom", "dna", "experiment", "physics", "chemistry", "research", "lab", "brain", "neural"},
        "accent": "#7c3aed", "accent_vibrant": "#a855f7", "accent2": "#ec4899", "bg_tint": "#faf5ff",
    },
    "clinical": {
        "keywords": {"health", "medical", "hospital", "medicine", "doctor", "patient", "care", "biology"},
        "accent": "#0891b2", "accent_vibrant": "#14b8a6", "accent2": "#0284c7", "bg_tint": "#ecfeff",
    },
    "cosmos": {
        "keywords": {"space", "rocket", "planet", "star", "orbit", "galaxy", "universe", "moon", "sun", "astronomy"},
        "accent": "#6d28d9", "accent_vibrant": "#4f46e5", "accent2": "#ec4899", "bg_tint": "#f5f3ff",
    },
}

DEFAULT_THEME = {
    "name": "vibrant",
    "accent": "#3b82f6", "accent_vibrant": "#7c3aed", "accent2": "#10b981", "bg_tint": "#f8fafc",
}


def select_topic_theme(keywords):
    """Pick the best-matching topic color theme from a list of keywords."""
    kw_set = {str(k).lower().strip() for k in (keywords or []) if k}
    best_name = "vibrant"
    best_hits = 0
    for name, cfg in TOPIC_THEMES.items():
        hits = len(kw_set & cfg["keywords"])
        if hits > best_hits:
            best_hits = hits
            best_name = name
    if best_name == "vibrant":
        return dict(DEFAULT_THEME)
    chosen = dict(TOPIC_THEMES[best_name])
    chosen["name"] = best_name
    return chosen


def assign_layout_variant(idx, section):
    """Alternate magazine layout variants per section for visual rhythm."""
    if section.get("ascii_box") and section.get("chart_type") in ("mermaid", "svg"):
        return "layout-diagram-top"
    variants = ("layout-hero-left", "layout-callout-split", "layout-hero-left")
    return variants[idx % len(variants)]


# ─────────────────────────────────────────────────────────────
# Routes
# ─────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Serve the main UI page."""
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/explain", response_class=HTMLResponse)
async def explain(
    request: Request,
    text: str = Form(...),
    ai_tier: str = Form("heuristic"),
    language: str = Form("english"),
):
    """
    Accept document text and return a visual explanation HTML (Always-PNG charts).
    """
    sections = parse_text_into_sections(text)
    visual_sections = []
    for section in sections:
        visual = generate_visual_section(section, ai_tier=ai_tier)
        visual_sections.append(visual)

    title = sections[0].get('title', "Document Explanation") if sections else "Document Explanation"

    summary_text = sections[0].get('content', text[:200]) if sections else text[:200]
    summary_keywords = get_semantic_keywords_ai(summary_text, count=5, tier=ai_tier)
    summary_icons = engine.lookup_many(summary_keywords, embed=True)
    for idx, sec in enumerate(visual_sections):
        sec['layout_variant'] = assign_layout_variant(idx, sec)
    theme = select_topic_theme(summary_keywords)

    visual_data = {
        "title": title,
        "title_ascii": "",
        "explanation_ascii": "",
        "sections": visual_sections,
        "theme": theme,
    }
    try:
        await attach_chart_pngs(visual_data)
    except ChartRenderUnavailable as e:
        print(f"❌ Chart renderer unavailable: {e}")
        return JSONResponse({"error": str(e)}, status_code=503)

    return templates.TemplateResponse("explanation.html", {
        "request": request,
        "title": title,
        "explanation_text": summary_text,
        "explanation_icons": summary_icons,
        "explanation_png": visual_data.get("explanation_png"),
        "title_banner_png": visual_data.get("title_banner_png"),
        "summary_text": summary_text,
        "summary_icons": summary_icons,
        "sections": visual_sections,
        "original_text": text,
        "language": language,
        "theme": theme,
    })


@app.post("/overlay-html", response_class=HTMLResponse)
async def overlay_html(text: str = Form(...), theme: str = Form("magazine")):
    """Non-destructive mode: attach graphics/icons while keeping original text untouched."""
    from textprism import overlay as sdk_overlay

    result = sdk_overlay(text)
    return HTMLResponse(content=result.to_html(standalone=True, theme=theme))


@app.post("/overlay")
async def overlay_api(request: Request):
    """
    Headless JSON API for LLMs and agents: attach non-destructive graphics
    to `text` and return JSON, HTML, or Markdown.
    """
    from textprism import overlay as sdk_overlay

    data = await request.json()
    text = data.get("text", "")
    if not isinstance(text, str) or not text.strip():
        return JSONResponse({"error": "Missing or empty 'text' field"}, status_code=400)

    annotations = data.get("annotations")
    fmt = str(data.get("format", "json")).lower()
    theme = str(data.get("theme", "magazine")).lower()
    include_ascii = bool(data.get("include_ascii", True))
    embed_icons = bool(data.get("embed_icons", True))

    result = sdk_overlay(
        text,
        annotations=annotations,
        include_ascii=include_ascii,
        embed_icons=embed_icons,
    )

    if fmt == "html":
        return HTMLResponse(content=result.to_html(standalone=True, theme=theme))
    if fmt in ("markdown", "md"):
        return Response(content=result.to_markdown(), media_type="text/markdown; charset=utf-8")
    return JSONResponse(content=result.to_dict())


@app.get("/llms.txt")
async def serve_llms_txt():
    """Serve machine-readable llms.txt discovery file (llmstxt.org standard)."""
    path = Path(PROJECT_ROOT) / "llms.txt"
    if not path.is_file():
        return Response(content="llms.txt not found", status_code=404, media_type="text/plain; charset=utf-8")
    return Response(content=path.read_text(encoding="utf-8"), media_type="text/plain; charset=utf-8")


@app.get("/llms-full.txt")
async def serve_llms_full_txt():
    """Serve full self-contained llms-full.txt reference (llmstxt.org standard)."""
    path = Path(PROJECT_ROOT) / "llms-full.txt"
    if not path.is_file():
        return Response(content="llms-full.txt not found", status_code=404, media_type="text/plain; charset=utf-8")
    return Response(content=path.read_text(encoding="utf-8"), media_type="text/plain; charset=utf-8")


@app.get("/agent/tools", response_class=JSONResponse)
async def agent_tools(format: str = "jsonschema"):
    """Return universal LLM tool schemas (`jsonschema`, `mcp`, `openai`, or `anthropic`)."""
    from textprism.tools import get_tool_schemas

    try:
        schemas = get_tool_schemas(format=format)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    return JSONResponse({"format": format.lower(), "tools": schemas})


@app.post("/agent/call", response_class=JSONResponse)
async def agent_call(request: Request):
    """Execute a TextPrism tool by name using universal JSON tool-call payloads."""
    from textprism.tools import call_tool

    data = await request.json()
    name = data.get("name", "")
    arguments = data.get("arguments") or {}
    if not isinstance(name, str) or not name:
        return JSONResponse({"error": "Missing required 'name' field"}, status_code=400)
    try:
        result = call_tool(name, arguments)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    return JSONResponse({"name": name, "result": result})


@app.post("/shape-it", response_class=JSONResponse)
async def shape_it_api(
    content: str = Form(""),
    shape: str = Form("box"),
    style: str = Form("double"),
    font: str = Form("standard"),
):
    """Generate SHAPE_IT ASCII art for given text."""
    result = ""
    try:
        if shape == "box":
            result = draw_box(content, style=style)
        elif shape == "titled_box":
            parts = content.split("|", 1)
            title = parts[0].strip()
            body = parts[1].strip() if len(parts) > 1 else ""
            result = draw_titled_box(title, body, style=style)
        elif shape == "banner":
            result = draw_banner(content, font=font)
        elif shape == "callout":
            result = draw_callout(content)
        elif shape == "separator":
            result = draw_separator(content, width=50, style=style)
        elif shape == "pyramid":
            try:
                height = int(content)
            except ValueError:
                height = 5
            result = draw_pyramid(height)
        elif shape == "diamond":
            try:
                height = int(content)
            except ValueError:
                height = 7
            result = draw_diamond(height)
        elif shape == "flowchart":
            steps = [s.strip() for s in content.split("→") if s.strip()]
            if not steps:
                steps = [s.strip() for s in content.split(",") if s.strip()]
            result = draw_flowchart(steps)
        elif shape == "vertical_flow":
            steps = [s.strip() for s in content.split("→") if s.strip()]
            if not steps:
                steps = [s.strip() for s in content.split(",") if s.strip()]
            result = draw_vertical_flow(steps)
        elif shape == "table":
            # Format: header1,header2|row1col1,row1col2|row2col1,row2col2
            parts = content.split("|")
            headers = [h.strip() for h in parts[0].split(",")]
            rows = [[c.strip() for c in row.split(",")] for row in parts[1:] if row.strip()]
            result = draw_table(headers, rows)
        elif shape == "hierarchy":
            items = [s.strip() for s in content.split(",") if s.strip()]
            result = draw_hierarchy(items)
        elif shape == "arrow":
            result = draw_arrow(direction='right', length=20, label=content)
        else:
            result = draw_box(content, style=style)
    except Exception as e:
        result = f"Error generating shape: {str(e)}"

    return {"ascii": result, "shape": shape}


def build_chart_rules(chart_format: str = "auto", mode: str = "unified") -> str:
    """
    Build chart generation instructions for Magic Prompt endpoints.

    Supports:
    - `auto` (default): LLM picks the best format (Mermaid, SVG, or ASCII) per
      section AND optionally per sentence based on content. Every section MUST
      receive at least one visual block.
    - `mermaid` / `svg` / `ascii`: explicit single-format manual overrides.
    """
    fmt = (chart_format or "auto").strip().lower()
    marker_prefix = "IDEA SECTION" if mode == "map" else "CHART SECTION"
    ascii_marker = "IDEA SECTION" if mode == "map" else "ASCII SECTION"
    start_num = 4 if mode == "map" else (7 if mode == "graphics_only" else 8)

    output_hygiene = (
        f"{start_num - 1}. **CLEAN BLOCK OUTPUT:** Output ONLY the raw chart code inside each code fence. Do NOT add any headers, labels, or captions around blocks (e.g. no \"Code snippet\", \"Plaintext\", or title lines before the code).\n"
    )
    start_num += 1

    if fmt == "mermaid":
        n1, n2, n3, n4, n5 = start_num, start_num + 1, start_num + 2, start_num + 3, start_num + 4
        return rf"""
RULES FOR THE CHARTS:
{output_hygiene}{n1}. Use your creative judgment to create a highly detailed **Mermaid.js** diagram for EVERY section.
{n2}. **VARIETY: Choose the most suitable Mermaid type (flowchart, sequenceDiagram, pie, classDiagram, stateDiagram-v2, gantt, erDiagram, journey, gitGraph, mindmap, timeline, etc.) depending on the content.**
{n3}. **CRITICAL: DO NOT put the Mermaid code inside the JSON.**
{n4}. Instead, AFTER the JSON block, output each section's Mermaid code wrapped in ```mermaid ... ``` code fences.
{n5}. Separate them by `=== {marker_prefix} X ===` markers (and optionally `=== {marker_prefix} X.Y ===` for a standout sentence).
"""

    if fmt == "svg":
        n1, n2, n3, n4, n5 = start_num, start_num + 1, start_num + 2, start_num + 3, start_num + 4
        return rf"""
RULES FOR THE CHARTS:
{output_hygiene}{n1}. Use your creative judgment to draw a highly detailed **SVG** diagram or infographic for EVERY section.
{n2}. **VARIETY: Choose any SVG chart type or infographic style that best illustrates the concepts. Always include `viewBox="0 0 W H"`, readable fonts, high contrast, and NO `<script>` tags or external URLs.**
{n3}. **CRITICAL: DO NOT put the SVG code inside the JSON.**
{n4}. Instead, AFTER the JSON block, output each section's SVG code wrapped in ```svg ... ``` code fences.
{n5}. Separate them by `=== {marker_prefix} X ===` markers (and optionally `=== {marker_prefix} X.Y ===` for a standout sentence).
"""

    if fmt == "ascii":
        n1, n2, n3, n4 = start_num, start_num + 1, start_num + 2, start_num + 3
        return rf"""
RULES FOR THE ASCII ART:
{output_hygiene}{n1}. Use your creative judgment to draw a clean layout, box, or flowchart for EVERY section using the shape-it ASCII style.
{n2}. **CRITICAL: DO NOT put the ASCII art inside the JSON.**
{n3}. Instead, AFTER the JSON block, output each section's ASCII art wrapped in ```text ... ``` code fences.
{n4}. Separate them by `=== {ascii_marker} X ===` markers (and optionally `=== {ascii_marker} X.Y ===` for a standout sentence).
"""

    # Default: AUTO (AI decides best visual format per section AND per sentence)
    n1, n2, n3, n4, n5, n6 = (
        start_num,
        start_num + 1,
        start_num + 2,
        start_num + 3,
        start_num + 4,
        start_num + 5,
    )
    return rf"""
RULES FOR THE CHARTS (AUTO — SMART PER-SECTION & PER-SENTENCE VISUAL SELECTION):
{output_hygiene}{n1}. **MANDATORY SECTION VISUAL:** EVERY section MUST have at least one visual chart block (`=== {marker_prefix} X ===`). Choose the single most suitable format (**Mermaid.js**, **SVG**, or **ASCII**) for each section based on its content:
   - **Mermaid (` ```mermaid `):** Best for processes, workflows, causality (`flowchart`), actor/system interactions (`sequenceDiagram`), state lifecycles (`stateDiagram-v2`), chronology (`timeline`, `gantt`), concept trees (`mindmap`), schemas (`classDiagram`, `erDiagram`), and proportions (`pie`).
   - **SVG (` ```svg `):** Best for custom infographics, layered architectures, metric/comparison cards, gauges, visual analogies, and spatial layouts. Always include `viewBox="0 0 W H"`, clear high-contrast colors, readable text, and NO `<script>` tags or external URLs.
   - **ASCII (` ```text `):** Best for terminal/CLI layouts, code/data structures, formulas, crisp callout boxes, and compact side-by-side comparisons.
{n2}. **FORMAT VARIETY:** Match each section's format to its meaning rather than forcing every section into the same format. Mix Mermaid, SVG, and ASCII naturally when sections cover different kinds of ideas.
{n3}. **SENTENCE-LEVEL MIXED VISUALS (OPTIONAL):** Whenever a specific sentence conveys a distinct micro-process, numerical comparison, formula, or visual contrast, you may ALSO attach a compact sentence-level chart in **any format (Mermaid, SVG, or ASCII)** using `=== {marker_prefix} X.Y ===` (where `X` is the 1-based section number and `Y` is the 1-based sentence number). Keep sentence visuals concise (0-1 per section as warranted).
{n4}. **CRITICAL: DO NOT put any Mermaid, SVG, or ASCII chart code inside the JSON.**
{n5}. Instead, AFTER the JSON block, output each chart wrapped in its matching code fence (` ```mermaid `, ` ```svg `, or ` ```text `).
{n6}. Separate every visual block clearly using `=== {marker_prefix} X ===` for sections and `=== {marker_prefix} X.Y ===` for sentences.
"""


def build_style_rules(chart_format: str = "auto", style: str = "visual", mode: str = "unified") -> str:
    """
    Build explanation style instructions for Magic Prompt endpoints.

    Supports:
    - `auto` (default when chart_format/style are 'auto'): LLM picks the most
      suitable narrative style PER SECTION from the full 13-style catalog,
      based on the content of that section. An `AUTO STYLE MIX` summary line is
      required after the JSON for transparency and debugging.
    - Any explicit style (`visual`, `typography`, `layout`, `frame`, `scene`,
      `symbolic`, `emotive`, `semantic`, `narrative`, `qa`, `dynamic`,
      `hybrid`, `multimodal`): locked to that single style for all sections.
    """
    chosen = (style or "visual").strip().lower()

    style_catalog = {
        "visual": """STYLE: VISUAL / ILLUSTRATIVE (Icon-Annotated Explanation)
- Write clear, informative explanations for each idea.
- Every sentence starts with a [keyword] tag for icon mapping.
- Bullets are concise supporting details.""",
        "typography": """STYLE: TYPOGRAPHY-BASED
- Focus heavily on titles, headings, and aesthetic emphasis.
- Use bolding, italics, and varied heading levels to structure the explanation.
- Keep the text structural and deeply organized.""",
        "layout": """STYLE: LAYOUT & SPATIAL ARRANGEMENT
- Focus on structure, hierarchy, and patterns (like organizational charts).
- Use indentation, bulleted trees, and clear spatial separation to explain concepts.""",
        "frame": """STYLE: FRAME-BASED (Sequential Panels)
- Structure each idea section as a PANEL or SCENE in a sequence.
- Title each section as a panel header: "[icon] Panel 1: The Setup", "[icon] Panel 2: The Conflict", etc.
- Each sentence is a caption for that panel. Keep sentences short and punchy (max 20 words each).
- Bullets are scene notes or stage directions.""",
        "scene": """STYLE: SCENE-BASED / ILLUSTRATIVE
- Best for storytelling and visual metaphors.
- Describe the environment, the characters (even abstract ones), and the setting for each concept.
- Make the reader visualize a specific scenario taking place.""",
        "symbolic": """STYLE: SYMBOLIC / ICONIC
- Use emojis or shorthand for quick representation of emotions or objects.
- Integrate relevant emojis directly into the sentences to reinforce the meaning.
- Keep the text highly visual and icon-heavy.""",
        "emotive": """STYLE: EMOTIVE / STYLISTIC ENHANCEMENTS
- Focus on tone, intensity, and emotional resonance.
- Use exclamation points, capitalization for emphasis, and passionate vocabulary.
- The explanation should feel urgent, exciting, and deeply engaging.""",
        "semantic": """STYLE: SEMANTIC / CONCEPTUAL
- Conveys logical relationships, like a mind map or an infographic.
- Explicitly state relationships (e.g., "A causes B", "X is a subset of Y").
- Use highly structured, tightly coupled definitions and logical derivations.""",
        "narrative": """STYLE: NARRATIVE (Storytelling-Driven)
- Write the explanation as a flowing story. Use first-person or third-person narrative voice.
- Each idea section should feel like a chapter with a beginning, middle, and end.
- Use vivid transitions between sentences: "This leads to...", "As a result...", "The story unfolds with..."
- Bullets should read as story facts, not technical specs.""",
        "qa": """STYLE: Q&A (Socratic Dialogue)
- For every idea, start the section title as a Question: "[icon] What is X?", "[icon] Why does Y matter?"
- Answer the question across 3-5 sentences in a direct, conversational tone.
- Each bullet is a follow-up "Did you know?" fact.
- Use "You" to address the reader directly.""",
        "dynamic": """STYLE: INTERACTIVE / DYNAMIC
- Write as if the text is actively changing or responding to the user.
- Use phrasing like "Imagine if you clicked this...", "Watch as this transforms...", "Hover over this concept to reveal...".
- Make the explanation feel like a living, digital interface.""",
        "hybrid": """STYLE: INTERACTIVE / HYBRID (Text Adventure)
- Write the explanation as a branching story, map, or text adventure.
- "You enter the room of Concept X. To your left, you see..."
- Describe paths, choices, and exploratory mapping.""",
        "multimodal": """STYLE: MULTIMODAL PEDAGOGICAL MAPPING
- This is a specialized, integrated combination of three distinct layers.
- Layer 1: Technical source code snippets or strict pseudo-code.
- Layer 2: Concrete numerical data or specific metrics.
- Layer 3: Visual state descriptions (how the system looks at this exact moment).
- Ensure every section hits all three layers comprehensively.""",
    }

    if chosen in style_catalog:
        return "\n" + style_catalog[chosen] + "\n"

    # Default: AUTO STYLE (AI decides the most suitable style PER SECTION)
    auto_choice_lines = []
    for idx, (key, block) in enumerate(style_catalog.items(), start=1):
        label = block.splitlines()[0].replace("STYLE: ", "")
        auto_choice_lines.append(f"   {idx}. {label} — use when: {AUTO_STYLE_HINTS[key]}")
    auto_choices = "\n".join(auto_choice_lines)

    return rf"""
STYLE: AUTO (SMART PER-SECTION NARRATIVE STYLE SELECTION)
- For EVERY section, choose the single most suitable narrative style from the catalog below based on that section's content and intent. Different sections MAY use different styles when the content genuinely calls for it.
- Continue to satisfy ALL other rules (granular [keyword] mapping, JSON structure, chart blocks) regardless of style chosen.
- **STYLE TRANSPARENCY:** After the JSON block and BEFORE the first chart section, add a single line in the exact format:
  `AUTO STYLE MIX: 1=<style-name>; 2=<style-name>; ...` (section number = chosen style name).
AVAILABLE STYLE CATALOG:
{auto_choices}
"""


AUTO_STYLE_HINTS = {
    "visual": "balanced default for clear, icon-annotated explanations of factual or expository content.",
    "typography": "reference material, checklists, or documents where headings and hierarchical emphasis aid scanning.",
    "layout": "organizational structures, architectures, taxonomies, or anything with strong hierarchy/spatial relationships.",
    "frame": "sequences of events, step-by-step stories, tutorials, or processes that unfold panel by panel.",
    "scene": "vivid metaphors, physical scenarios, or concepts best understood by imagining a concrete place or moment.",
    "symbolic": "quick-scan summaries, social-style content, or emotionally-charged lists that benefit from dense emoji cues.",
    "emotive": "persuasive, motivational, or high-stakes content where urgency and passion improve engagement.",
    "semantic": "definitions, logical derivations, cause-effect chains, or rigorous conceptual relationships.",
    "narrative": "histories, biographies, case studies, or any content with a natural beginning-middle-end arc.",
    "qa": "FAQs, common misconceptions, Socratic teaching, or content naturally framed as questions and answers.",
    "dynamic": "product demos, UI/UX walkthroughs, simulations, or interactive concepts that respond to user actions.",
    "hybrid": "decision trees, game-like scenarios, branching choices, or choose-your-own-path explanations.",
    "multimodal": "engineering or scientific content combining code, metrics, and visual state (all three layers at once).",
}


@app.post("/magic-prompt/unified", response_class=JSONResponse)
async def get_magic_prompt_unified(request: Request):
    """Unified Phase: Generate a prompt to both structure text and map icons in one go."""
    data = await request.json()
    text = data.get("text", "")
    chart_format = data.get("chart_format", "auto")
    style = data.get("style", "auto")   # auto | visual | typography | layout | frame | scene | symbolic | emotive | semantic | narrative | qa | dynamic | hybrid | multimodal
    language = data.get("language", "english")  # english | arabic

    chart_rules = build_chart_rules(chart_format, mode="unified")
    style_rules = build_style_rules(chart_format=chart_format, style=style, mode="unified")

    language_rules = ""
    if language == "arabic":
        language_rules = """
LANGUAGE: ARABIC OUTPUT (مخرجات عربية)
- Write the ENTIRE explanation in Modern Standard Arabic (MSM / الفصحى).
- This includes: the document title, all section titles, all sentence content, and all bullet points.
- The JSON `title`, `explanation`, all `content` fields, and all `bullets` MUST be in Arabic.
- Keep [keyword] tags in English (e.g., [rocket], [shield]) because they are used for icon lookup only.
- Do NOT mix Arabic and English sentences. Each sentence must be fully in one language.
- CRITICAL: Write Arabic text right-to-left naturally. Do not add any RTL markers manually.
"""
    else:
        language_rules = """
LANGUAGE: ENGLISH OUTPUT (Default)
- Write the entire explanation in clear, professional English.
"""

    top_kws = engine.get_top_vibrant_keywords(150)
    vocab_hint = ""
    if top_kws:
        vocab_hint = "\nPREFERRED VISUAL KEYWORDS (map to our richest, most colorful illustrations — prefer these when fitting):\n" + ", ".join(top_kws) + "\n"

    prompt = fr"""
I want you to act as a Document Architect. Your job is to take the text below and transform it into a vibrant, high-impact **Visual Explanation** in a **Single Phase**.
**CRITICAL: Your goal is an in-depth EXPLANATION, not a summary. Provide a detailed narrative for each part so the reader truly learns the material.**

I want you to output a **Hybrid Format**: a single JSON object followed by raw coded chart blocks.
Crucially, I want you to perform **Granular Semantic Mapping** — identifying a visual keyword for EVERY sentence using an inline tag.


RULES FOR THE EXPLANATION: 
{style_rules}
{language_rules}
{vocab_hint}

1. Identify every distinct **idea or concept** present in the text. Create one section per idea — there is NO minimum or maximum number of sections; let the content decide. A short text may yield 2 ideas; a rich article may yield 10 or more.
2. For each idea, provide a short, descriptive title that names the idea.
3. For the content of each idea, write 3-6 sentences of **in-depth explanation**. Ensure you cover nuances, causes, and effects.
4. **STRICT VISUAL PARITY: At the start of EVERY sentence, insert exactly ONE general keyword in square brackets [keyword].**
5. **GENERAL KEYWORDS: Use high-level English nouns like [rocket], [shield], [engine]. NO implementation details like 'doodle_'.**
6. **IDEA PARITY: EVERY idea title MUST have its own [keyword] tag at the start.**
7. Separate supporting details into bullet points.
{chart_rules}

REQUIRED JSON STRUCTURE:
```json
{{
  "title": "Main Document Title",
  "explanation": "[vision] Detailed overall explanation starting with a keyword tag.",
  "explanation_keywords": ["keyword1", "keyword2"],
  "sections": [
    {{
      "title": "[keyword] Idea Title",
      "content": "[keyword] Detailed sentence providing explanation. [keyword] Further detail expanding on the point.",
      "bullets": ["Supporting detail 1", "Supporting detail 2"]
    }}
  ]
}}
```

TEXT TO TRANSFORM:
{text[:10000]}
"""
    return {"prompt": prompt.strip()}


@app.post("/magic-prompt/graphics-only", response_class=JSONResponse)
async def get_magic_prompt_graphics_only(request: Request):
    """Generate a prompt for an LLM to suggest icons & diagrams WITHOUT modifying the original text."""
    data = await request.json()
    text = data.get("text", "")
    chart_format = data.get("chart_format", "auto")
    language = data.get("language", "english")

    chart_rules = build_chart_rules(chart_format, mode="graphics_only")

    lang_note = (
        "- Keep all [keyword] tags in English (e.g., [rocket], [heart]), while keeping the Arabic original sentences untouched.\n"
        "- ARABIC NOTE: The original text is in Arabic. Do NOT translate, transliterate, or rewrite it — annotate it in place."
        if language == "arabic"
        else "- Keep all [keyword] tags as general English nouns (e.g., [heart], [rocket], [shield])."
    )

    top_kws = engine.get_top_vibrant_keywords(150)
    vocab_hint = ""
    if top_kws:
        vocab_hint = "\nPREFERRED VISUAL KEYWORDS (prefer these for the richest illustrations):\n" + ", ".join(top_kws) + "\n"

    prompt = fr"""
I want you to act as a **Visual Graphics Annotator** (NOT a writer or editor).
Your job is to analyze the text below and suggest **related icons and visual diagrams** while keeping the user's original text **100% VERBATIM (word-for-word, without rewriting, summarizing, or deleting any word)**.

STRICT RULES — NON-DESTRUCTIVE GRAPHICS ONLY:
1. **ZERO TEXT MODIFICATION**: Every sentence from the original text MUST appear word-for-word in `sections[].content`. Do NOT paraphrase, expand, or omit sentences.
2. Group consecutive original sentences into logical sections and give each section a short descriptive `[keyword] Section Title`.
3. **SENTENCE ICON MAPPING**: At the start of EVERY original sentence, insert exactly ONE `[keyword]` tag representing the best visual icon for that sentence.
4. {lang_note}
5. In `"explanation"`, copy the first 1-2 original sentences verbatim with a `[vision]` or topic `[keyword]` tag at the start, and list 3-5 topic keywords in `"explanation_keywords"`.
6. Output a **Hybrid Format**: a single JSON object followed by coded chart blocks.
{vocab_hint}
{chart_rules}

REQUIRED JSON STRUCTURE:
```json
{{
  "title": "Short Document Title",
  "explanation": "[keyword] Verbatim opening sentence(s) from the original text.",
  "explanation_keywords": ["keyword1", "keyword2", "keyword3"],
  "sections": [
    {{
      "title": "[keyword] Section Title",
      "content": "[keyword] Exact original sentence 1. [keyword] Exact original sentence 2.",
      "bullets": []
    }}
  ]
}}
```

ORIGINAL TEXT TO ANNOTATE (DO NOT MODIFY ITS WORDS):
{text[:10000]}
"""
    return {"prompt": prompt.strip()}


@app.post("/magic-prompt/distill", response_class=JSONResponse)
async def get_magic_prompt_distill(request: Request):
    """Legacy Phase 1: Use unified instead."""
    return await get_magic_prompt_unified(request)



@app.post("/magic-prompt", response_class=JSONResponse)
async def magic_prompt_fallback(request: Request):
    """Fallback alias for older frontend versions."""
    return await get_magic_prompt_distill(request)


@app.post("/magic-prompt/map", response_class=JSONResponse)
async def get_magic_prompt_map(request: Request):
    """Phase 2: Generate a prompt to map distilled text to our Visual Lexicon JSON."""
    data = await request.json()
    distilled_text = data.get("text", "")
    chart_format = data.get("chart_format", "auto")
    style = data.get("style", "auto")
    language = data.get("language", "english")

    chart_rules = build_chart_rules(chart_format, mode="map")
    style_rules = build_style_rules(chart_format=chart_format, style=style, mode="map")

    language_rules = ""
    if language == "arabic":
        language_rules = """
LANGUAGE: ARABIC OUTPUT (مخرجات عربية)
- Write the ENTIRE script in Arabic.
"""
    else:
        language_rules = "LANGUAGE: ENGLISH OUTPUT"

    prompt = f"""
You are a Visual Document Architect. Map the following text to our Visual Lexicon JSON format.

RULES:
{style_rules}
{language_rules}
1. Identify every distinct **idea or concept** present in the text. Create one section per idea — there is NO minimum or maximum; let the content decide.
2. For each idea, provide a short, descriptive title that names the idea.
3. For each idea, write 3-5 explanation sentences providing full depth.
{chart_rules}

HYBRID STRUCTURE TO FOLLOW:

```json
{{
  "title": "Document Title",
  "explanation": "[vision] Detailed explanation of the document's core purpose and scope.",
  "explanation_keywords": ["vibrant1", "vibrant2"],
  "sections": [
    {{
      "title": "[keyword] Idea Title",
      "sentences": [
        {{
          "text": "The primary insight explained thoroughly.",
          "keyword": "vivid_concept1"
        }},
        {{
          "text": "Detailed supporting sentence that provides necessary depth.",
          "keyword": "depth"
        }}
      ],
      "bullets": ["Supporting detail.", "Key nuance."]
    }}
  ]
}}
```

=== IDEA SECTION 1 ===
```text
THE DRAWING/CHART FOR THIS IDEA
```

TEXT TO MAP:
{distilled_text[:10000]}
"""
    return {"prompt": prompt.strip()}


def extract_json_balanced(text):
    """
    Finds and extracts the first balanced JSON object { ... } from a string.
    This is highly resilient to conversational text or ASCII art surrounding the JSON.
    """
    start_idx = text.find('{')
    if start_idx == -1:
        return None

    count = 0
    for i in range(start_idx, len(text)):
        if text[i] == '{':
            count += 1
        elif text[i] == '}':
            count -= 1
            if count == 0:
                return text[start_idx:i+1]
    return None

def clean_json_garbage(json_str):
    """Deep cleanup for common LLM JSON mistakes like trailing commas."""
    # Remove trailing commas before closing braces/brackets
    json_str = re.sub(r',\s*([\]}])', r'\1', json_str)
    # Strip raw C0 control characters (invalid inside JSON strings; LLMs emit them)
    json_str = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', json_str)
    # Ensure quotes are double for basic JSON
    if "'" in json_str and '"' not in json_str:
        json_str = json_str.replace("'", '"')
    return json_str

def extract_rich_tags(text):
    """
    Extracts [keyword] or [keyword] [shape: something] tags from text.
    Returns (cleaned_text, list_of_keywords, list_of_shapes).
    """
    if not text:
        return "", [], []
    
    # Matches [keyword] followed optionally by [shape: shape_name]
    # Also matches standalone [shape: shape_name] or [keyword]
    pattern = re.compile(r'\[([^\]]+)\]')
    
    keywords = []
    shapes = []
    
    def tag_replacer(match):
        raw_inner = match.group(1).strip()
        if raw_inner.lower().startswith("shape:"):
            shape_val = raw_inner[6:].strip()
            if shape_val:
                shapes.append(shape_val)
            return ""
        else:
            keywords.append(raw_inner)
            return ""

    # Clear out the tags and collect them
    clean_text = pattern.sub(tag_replacer, text).strip()
    # Collapse multiple spaces
    clean_text = re.sub(r'\s+', ' ', clean_text)
    
    return clean_text, keywords, shapes

def extract_inline_tags(text):
    """Legacy wrapper for extract_rich_tags."""
    clean, kws, _ = extract_rich_tags(text)
    return clean, kws

@app.get("/lookup/{word}", response_class=JSONResponse)
async def lookup_word(word: str, prefer: str = "emoji"):
    """Look up a word in the visual lexicon."""
    result = engine.lookup(word, prefer=prefer)
    return result

@app.post("/lookup-many", response_class=JSONResponse)
async def lookup_many(words: str = Form(...)):
    """Look up multiple words (comma-separated)."""
    word_list = [w.strip() for w in words.split(",") if w.strip()]
    results = engine.lookup_many(word_list)
    return {"results": results}

@app.get("/lexicon", response_class=JSONResponse)
async def get_lexicon():
    """Return Visual Lexicon stats."""
    return engine.stats()

def normalize_mermaid(content):
    """
    Ensure Mermaid graphs have a newline after the diagram type (e.g. flowchart TD).
    This fixes parse errors when LLMs put the first node on the same line.
    """
    if not content:
        return content
    
    # Strip fences / noise if they somehow got through
    c = strip_chart_noise(content)
    
    if not c:
        return content

    first_line = c.splitlines()[0].strip()
    mermaid_types = [
        'graph', 'flowchart', 'sequencediagram', 'pie', 'classdiagram', 
        'statediagram', 'statediagram-v2', 'gantt', 'erdiagram', 'journey', 
        'gitgraph', 'mindmap', 'timeline', 'quadrantchart', 'sankey', 'xychart'
    ]

    # LLMs often HTML-escape ampersands/brackets inside Mermaid labels; Mermaid
    # would render the entities literally, so decode them back to raw characters.
    entity_map = {'&amp;': '&', '&lt;': '<', '&gt;': '>', '&quot;': '"', '&#39;': "'"}
    for ent, ch in entity_map.items():
        if ent in c:
            c = c.replace(ent, ch)

    # Trim trailing whitespace per line so diagrams render cleanly
    c = "\n".join(line.rstrip() for line in c.splitlines())
    
    # Check if the first line starts with a mermaid type but contains more text
    lower_first = first_line.lower()
    for mtype in mermaid_types:
        if lower_first.startswith(mtype):
            # If there's content after the type on the same line, insert a newline
            type_len = len(mtype)
            # Handle cases like "graph TD" vs "graphTD"
            remainder = first_line[type_len:].strip()
            
            # Special case for "flowchart TD" etc. where TD is part of the type
            # but if there is MORE after that, we need a newline.
            # Most common graph intro is "graph [DIR]" or "flowchart [DIR]"
            words = lower_first.split()
            if len(words) > 1:
                # If there are more than 2 words, or if the 2nd word doesn't look like an orientation
                # (TD, LR, etc.), it's likely node data.
                orientations = {'td', 'lr', 'bt', 'rl', 'tb'}
                if words[1] in orientations:
                    if len(words) > 2:
                        # "flowchart TD A[Start]" -> "flowchart TD\nA[Start]"
                        # Reconstruct the line accurately
                        potential_type = first_line[:first_line.lower().find(words[1]) + len(words[1])]
                        actual_data = first_line[len(potential_type):].strip()
                        if actual_data:
                            return potential_type + "\n" + actual_data + "\n" + "\n".join(c.splitlines()[1:])
                else:
                    # "graph A-->B" -> "graph\nA-->B"
                    return words[0] + "\n" + first_line[len(words[0]):].strip() + "\n" + "\n".join(c.splitlines()[1:])
            break
            
    return c

def _strip_fence_layers(content: str) -> str:
    """
    Repeatedly strip ALL surrounding markdown code fence layers (backticks or
    tildes, any length >= 3, optional language tag, optional indentation).
    Handles LLMs that double-wrap charts (e.g. ```text containing ```mermaid).
    """
    c = content.strip()
    fence_re = re.compile(r'^[ \t]*(`{3,}|~{3,})[\w+-]*[ \t]*\r?\n', re.IGNORECASE)
    fence_end_re = re.compile(r'\r?\n[ \t]*(`{3,}|~{3,})[ \t]*$', re.IGNORECASE)

    for _ in range(4):
        m_start = fence_re.match(c)
        m_end = fence_end_re.search(c)
        if m_start and m_end:
            c = c[m_start.end():m_end.start()].strip()
        elif m_start:
            c = c[m_start.end():].strip()
        elif m_end:
            c = c[:m_end.start()].strip()
        else:
            break
    return c


# Chat-UI copy artifacts & decorative junk that LLM responses sometimes carry
# (e.g. Gemini's "Code snippet" / "Plaintext" block headers pasted back in).
CHART_NOISE_LINE_RE = re.compile(
    r'^(?:code[\s_-]*snippet[s]?|plaintext|plain[\s_-]*text|code|snippet|diagram|chart|'
    r'output|result|ascii|mermaid|svg|drawing|graphic[s]?|visual)[\s:.\-]*$',
    re.IGNORECASE,
)
DECORATIVE_LINE_RE = re.compile(r'^[-=_*~]{3,}$')


def _strip_noise_lines(content: str) -> str:
    """Remove leading chat-UI noise / decorative separator lines before chart content."""
    lines = content.splitlines()
    while lines:
        stripped = lines[0].strip()
        if not stripped or CHART_NOISE_LINE_RE.match(stripped) or DECORATIVE_LINE_RE.match(stripped):
            lines.pop(0)
        else:
            break
    # Also drop trailing noise/decoration
    while lines:
        stripped = lines[-1].strip()
        if not stripped or CHART_NOISE_LINE_RE.match(stripped) or DECORATIVE_LINE_RE.match(stripped):
            lines.pop()
        else:
            break
    return "\n".join(lines).strip()


def strip_chart_noise(content: str) -> str:
    """Strip all fence layers and chat-UI noise lines to expose the raw chart source."""
    if not content:
        return ""
    return _strip_noise_lines(_strip_fence_layers(content))


def detect_chart_type(content):
    """Auto-detect if a text block is SVG, Mermaid.js, or text/ASCII art.

    Robust against fence layers, chat-UI copy artifacts ("Code snippet",
    "Plaintext" header chips), decorative separators, and leading indentation.
    """
    if not content:
        return 'ascii'

    # Repeatedly unwrap fences and drop noise lines
    c = strip_chart_noise(content)

    if not c:
        return 'ascii'

    first_line = c.splitlines()[0].strip()
    low_first = first_line.lower()
    if low_first.startswith('<svg') or low_first.startswith('<?xml'):
        return 'svg'

    # Expanded keyword list for modern Mermaid
    mermaid_kws = {
        'graph', 'flowchart', 'sequencediagram', 'pie', 'classdiagram',
        'statediagram', 'statediagram-v2', 'gantt', 'erdiagram', 'journey',
        'gitgraph', 'mindmap', 'timeline', 'quadrantchart', 'sankey', 'xychart',
        'mermaid'  # fence-language fallback
    }

    # Inspect the first few meaningful lines (not just the first) so that any
    # noise line that survived still cannot hide a chart below it.
    scanned = 0
    for line in c.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith('%%'):
            continue
        scanned += 1
        low = stripped.lower()
        if low.startswith('<svg'):
            return 'svg'
        first_word = low.split()[0].replace(':', '')
        # Mermaid v10+ diagram types may carry suffixes: flowchart-v2, xychart-beta, sankey-beta
        base_word = first_word.split('-')[0]
        if first_word in mermaid_kws or base_word in mermaid_kws:
            return 'mermaid'
        if scanned >= 4:
            break

    return 'ascii'


def clean_chart_block(raw_block: str, pad_ascii: bool = True):
    """
    Detect chart type (`mermaid`, `svg`, or `ascii`) and return `(cleaned_content, chart_type)`.
    Strips all fence layers and chat-UI noise lines, normalizes Mermaid headers,
    sanitizes inline SVG, and normalizes ASCII diagrams safely. A chart block can
    never be misclassified just because the LLM response carried wrappers.
    """
    if not raw_block or not raw_block.strip():
        return "", "ascii"

    stripped = raw_block.strip()
    chart_type = detect_chart_type(stripped)

    if chart_type in ("mermaid", "svg"):
        cleaned = strip_chart_noise(stripped)
        if chart_type == "svg":
            return sanitize_svg_markup(cleaned), "svg"
        return normalize_mermaid(cleaned), "mermaid"

    return normalize_ascii(raw_block, pad=pad_ascii), "ascii"


def parse_hybrid_to_visual_data(raw_text):
    """
    Parses TextPrism Hybrid format (JSON + ASCII/Charts + Tags) into a structured dictionary
    suitable for both HTML and Markdown rendering.
    """
    # 1. Extract JSON block using brace balancing
    json_str = extract_json_balanced(raw_text)
    
    if not json_str:
        # Fallback to markdown code block
        json_match = re.search(r'```json\s*(.*?)\s*```', raw_text, re.DOTALL | re.IGNORECASE)
        if json_match:
            json_str = json_match.group(1)

    if not json_str:
        # NOT a hybrid format, treat as plain text sections
        sections_raw = parse_text_into_sections(raw_text)
        # Convert simple sections to visual sections
        visual_sections = []
        for s in sections_raw:
            # Strip tags for the visual section result
            s_title, s_title_kws = extract_inline_tags(s.get('title', ''))
            s['title'] = s_title # Update to clean title
            v = generate_visual_section(s)
            
            # If no icons were found by heuristic, use the tags!
            if not v['title_icons'] and s_title_kws:
                v['title_icons'] = engine.lookup_many(s_title_kws, embed=True)
            visual_sections.append(v)
            
        first_title_raw = sections_raw[0].get('title', 'Analysis') if sections_raw else "Analysis"
        title, title_kws = extract_inline_tags(first_title_raw)
        
        raw_ext = visual_sections[0]['content'] if visual_sections else raw_text[:300]
        explanation_text, exp_kws = extract_inline_tags(raw_ext)
        if not exp_kws:
            exp_kws = extract_keywords(explanation_text, 3)

        return {
            "title": title,
            "title_icons": engine.lookup_many(title_kws, embed=True) if title_kws else [],
            "explanation_text": explanation_text,
            "explanation_icons": engine.lookup_many(exp_kws, embed=True),
            "sections": visual_sections
        }

    # --- HYBRID JSON CASE ---
    try:
        ai_data = json.loads(clean_json_garbage(json_str))
    except json.JSONDecodeError as first_err:
        print(f"⚠️ Initial JSON Decode Error in parse_hybrid_to_visual_data: {first_err}. Attempting cleanup...")
        try:
            cleaned_str = clean_json_garbage(json_str)
            ai_data = json.loads(cleaned_str)
        except json.JSONDecodeError as second_err:
            print(f"❌ Final JSON Decode Error in parse_hybrid_to_visual_data: {second_err}")
            snippet = json_str[:150] + "..." if len(json_str) > 150 else json_str
            raise ValueError(f"Invalid JSON format. Check for unescaped characters or trailing commas. Snippet: {snippet}")
    
    # Extract ASCII/Chart Blocks (supports IDEA SECTION X, CHART SECTION X, ASCII SECTION X, etc.)
    ascii_blocks = {}
    pattern = re.compile(r'(?:=+|-+|#+|\*\*)\s*(?:IDEA\s+)?(?:ASCII|CHART)?\s*(?:IDEA\s+)?(?:SECTION|FOR SENTENCE|FOR CONCEPT)\s+([\d\.]+)\s*(?:=+|-+|#+|\*\*)', flags=re.IGNORECASE)
    parts = pattern.split(raw_text)
    for i in range(1, len(parts) - 1, 2):
        try:
            key = parts[i].strip()
            block = parts[i+1].strip('\r\n')
            # Strip fence layers robustly (backticks/tildes, any language tag,
            # optional indentation, possibly multiple layers)
            block = _strip_fence_layers(block)
            ascii_blocks[key] = block
            # Normalize numeric keys ("01", "1.0", "2.") so LLM numbering
            # variants still match the canonical "1", "1.2" lookups
            try:
                num = float(key)
                normalized = str(int(num)) if num == int(num) else str(num)
                if normalized != key:
                    ascii_blocks[normalized] = block
            except (ValueError, OverflowError):
                pass
        except Exception: pass
    
    # Process sections
    visual_sections = []
    for idx, section in enumerate(ai_data.get('sections', [])):
        sec_title_raw = section.get('title', '')
        sec_title, sec_title_kws, sec_title_shapes = extract_rich_tags(sec_title_raw)
        
        raw_content = section.get('content', '')
        sec_bullets_raw = section.get('bullets', [])
        
        processed_sentences = []
        all_sec_keywords = []
        
        # New robust sentence splitting that respects tags
        # We split by sentence endings followed by spaces, but don't split tokens like [keyword]
        sentence_splits = re.split(r'(?<=[.!?])\s+', raw_content)
        for s_idx, s_raw in enumerate(sentence_splits):
            s_clean, s_kws, s_shapes = extract_rich_tags(s_raw)
            if not s_clean and not s_kws and not s_shapes: continue
            
            all_sec_keywords.extend(s_kws)
            sent_icon = engine.lookup(s_kws[0], embed=True) if s_kws else None
            sent_shape = s_shapes[0] if s_shapes else "none"
            
            sent_ascii = ""
            sent_chart_type = "ascii"
            ai_key = f"{idx+1}.{s_idx+1}"
            ai_drawn_ascii = ascii_blocks.get(ai_key)
            
            if ai_drawn_ascii:
                sent_ascii, sent_chart_type = clean_chart_block(ai_drawn_ascii, pad_ascii=False)
            elif sent_shape != 'none':
                # Draw even if s_clean is relatively short
                draw_text = s_clean if s_clean else (s_kws[0] if s_kws else "Concept")
                try:
                    if sent_shape == 'box': sent_ascii = normalize_ascii(draw_box(draw_text, padding=1))
                    elif sent_shape == 'callout': sent_ascii = normalize_ascii(draw_callout(draw_text))
                    elif sent_shape == 'banner': sent_ascii = normalize_ascii(draw_banner(draw_text[:30]))
                    elif sent_shape == 'separator': sent_ascii = normalize_ascii(draw_separator(draw_text))
                except: pass
            
            processed_sentences.append({
                'text': s_clean,
                'icon': sent_icon,
                'shape': sent_shape,
                'ascii': sent_ascii,
                'chart_type': sent_chart_type,
            })

        reconstructed_content = " ".join([s.get('text', '') for s in processed_sentences]) or raw_content
        sec_key = str(idx + 1)
        raw_ai_ascii = ascii_blocks.get(sec_key, section.get('raw_ascii', ''))
        ascii_box, chart_type = clean_chart_block(raw_ai_ascii, pad_ascii=True)

        if not sec_title_kws and sec_title:
            sec_title_kws = extract_keywords(sec_title, 2)
        
        clean_bullets = []
        bullet_icons_list = []
        for b_raw in sec_bullets_raw:
            b_clean, b_kws, _ = extract_rich_tags(b_raw)
            if not b_kws and b_clean: b_kws = extract_keywords(b_clean, 2)
            clean_bullets.append(b_clean)
            bullet_icons_list.append(engine.lookup_many(b_kws, embed=True))

        sec_dict = {
            'title': sec_title, 'content': reconstructed_content, 'sentences': processed_sentences,
            'bullets': clean_bullets, 'type': 'h2', 'ascii_separator': '', 'ascii_box': ascii_box,
            'chart_type': chart_type,
            'ascii_flow': '', 'ascii_callout': '',
            'title_icons': engine.lookup_many(sec_title_kws, embed=True) if sec_title_kws else engine.lookup_many(all_sec_keywords[:2], embed=True),
            'bullet_icons': bullet_icons_list
        }
        sec_dict['layout_variant'] = assign_layout_variant(idx, sec_dict)
        visual_sections.append(sec_dict)

    # Global mapping
    raw_title = ai_data.get('title', 'AI Analysis')
    title, title_kws, title_shapes = extract_rich_tags(raw_title)
    title_icons = engine.lookup_many(title_kws, embed=True) if title_kws else []
    
    # Title Banner if shape specified
    title_ascii = ""
    if title_shapes and title_shapes[0] == 'banner':
        title_ascii = normalize_ascii(draw_banner(title[:30]))

    raw_explanation = ai_data.get('explanation') or ai_data.get('summary', '')
    explanation_text, exp_kws, exp_shapes = extract_rich_tags(raw_explanation)
    if not exp_kws:
        exp_kws = ai_data.get('explanation_keywords') or ai_data.get('summary_keywords', [])
    if not exp_kws:
        exp_kws = extract_keywords(explanation_text, 5)
    
    explanation_ascii = ""
    if exp_shapes:
        shape = exp_shapes[0]
        try:
            if shape != 'none' and explanation_text:
                # Shapes like box/banner are always ASCII
                if shape == 'banner': explanation_ascii = normalize_ascii(draw_banner(explanation_text[:30]), pad=True)
                elif shape == 'box': explanation_ascii = normalize_ascii(draw_box(explanation_text[:100]), pad=True)
                elif shape == 'callout': explanation_ascii = normalize_ascii(draw_callout(explanation_text[:80]), pad=True)
        except: pass
        
    return {
        "title": title,
        "title_icons": title_icons,
        "title_ascii": title_ascii,
        "explanation_text": explanation_text,
        "explanation_icons": engine.lookup_many(exp_kws, embed=True),
        "explanation_ascii": explanation_ascii,
        "sections": visual_sections,
        "theme": select_topic_theme(exp_kws + title_kws),
    }

@app.post("/render-magic", response_class=HTMLResponse)
async def render_magic(request: Request, data: str = Form(""), language: str = Form("english")):
    """Render a visual explanation from AI-generated Hybrid format.

    Always-PNG chart mode: every generated chart (Mermaid, SVG, ASCII — sections,
    sentences, banners, dividers, callouts, flows) is rendered server-side to a
    content-sized 2x PNG embedded as a data URI. Strict mode: a clear error is
    returned when Chromium/Playwright is unavailable.
    """
    try:
        raw_text = data.strip()
        visual_data = parse_hybrid_to_visual_data(raw_text)
        await attach_chart_pngs(visual_data)

        return templates.TemplateResponse("explanation.html", {
            "request": request,
            "title": visual_data["title"],
            "title_icons": visual_data["title_icons"],
            "explanation_text": visual_data["explanation_text"],
            "explanation_icons": visual_data["explanation_icons"],
            "explanation_png": visual_data.get("explanation_png"),
            "title_banner_png": visual_data.get("title_banner_png"),
            "sections": visual_data["sections"],
            "original_text": "Manual AI Input",
            "language": language,
            "theme": visual_data.get("theme", DEFAULT_THEME),
        })
    except ChartRenderUnavailable as e:
        print(f"❌ Chart renderer unavailable: {e}")
        return JSONResponse({"error": str(e)}, status_code=503)
    except Exception as e:
        print(f"❌ Render Magic Error: {e}")
        import traceback
        traceback.print_exc()
        return HTMLResponse(content=f"Error rendering visual explanation: {str(e)}", status_code=400)


async def attach_chart_pngs(visual_data: dict) -> None:
    """
    Always-PNG mode: batch-render every chart in `visual_data` (section charts,
    sentence charts, separators, callouts, flows, title banner, summary visual)
    to content-sized 2x PNG data URIs and attach them for the template.
    Raises ChartRenderUnavailable when Chromium is not available (strict mode).
    """
    sections = visual_data.get("sections") or []
    render_queue = []

    title_banner_content = ""
    if visual_data.get('title_ascii'):
        title_banner_content = visual_data['title_ascii']
    elif visual_data.get('title'):
        title_banner_content = draw_banner(visual_data['title'][:30])
    if title_banner_content:
        render_queue.append({"id": "title_banner", "chart_type": "ascii",
                             "content": title_banner_content, "variant": "banner"})

    if visual_data.get('explanation_ascii'):
        render_queue.append({"id": "summary_visual", "chart_type": "ascii",
                             "content": visual_data['explanation_ascii'], "variant": "default"})

    for sec_idx, visual in enumerate(sections, start=1):
        if visual.get('ascii_separator'):
            render_queue.append({"id": f"sec_{sec_idx}_separator", "chart_type": "ascii",
                                 "content": visual['ascii_separator'], "variant": "separator"})
        if visual.get('ascii_box'):
            render_queue.append({"id": f"sec_{sec_idx}_chart", "chart_type": visual.get('chart_type', 'ascii'),
                                 "content": visual['ascii_box'], "variant": "default"})
        for sent_idx, sent in enumerate(visual.get('sentences') or [], start=1):
            if sent.get('ascii'):
                render_queue.append({"id": f"sec_{sec_idx}_sent_{sent_idx}_chart",
                                     "chart_type": sent.get('chart_type', 'ascii'),
                                     "content": sent['ascii'], "variant": "sentence"})
        if visual.get('ascii_callout'):
            render_queue.append({"id": f"sec_{sec_idx}_callout", "chart_type": "ascii",
                                 "content": visual['ascii_callout'], "variant": "default"})
        if visual.get('ascii_flow'):
            render_queue.append({"id": f"sec_{sec_idx}_flow", "chart_type": "ascii",
                                 "content": visual['ascii_flow'], "variant": "default"})

    uris = await render_charts_to_data_uris(render_queue, scale=2.0)

    if title_banner_content:
        visual_data['title_banner_png'] = uris.get("title_banner")
    if visual_data.get('explanation_ascii'):
        visual_data['explanation_png'] = uris.get("summary_visual")

    for sec_idx, visual in enumerate(sections, start=1):
        if visual.get('ascii_separator'):
            visual['separator_png'] = uris.get(f"sec_{sec_idx}_separator")
        if visual.get('ascii_box'):
            visual['chart_png'] = uris.get(f"sec_{sec_idx}_chart")
        for sent_idx, sent in enumerate(visual.get('sentences') or [], start=1):
            if sent.get('ascii'):
                sent['chart_png'] = uris.get(f"sec_{sec_idx}_sent_{sent_idx}_chart")
        if visual.get('ascii_callout'):
            visual['callout_png'] = uris.get(f"sec_{sec_idx}_callout")
        if visual.get('ascii_flow'):
            visual['flow_png'] = uris.get(f"sec_{sec_idx}_flow")

@app.post("/export-md")
async def export_markdown(background_tasks: BackgroundTasks, text: str = Form("")):
    """
    Generate a self-contained Markdown folder bundled in a ZIP:
      <BaseName>/
        <BaseName>.md
        assets/
          <icon files...>
          <static 2x PNG images for all charts, title banner, dividers, callouts & flows>
    """
    temp_dir = tempfile.mkdtemp()
    try:
        # Strict Always-PNG mode: markdown export requires the Chromium renderer
        ensure_chromium_available()
        visual_data = parse_hybrid_to_visual_data(text.strip())
        md = []

        raw_title = visual_data['title'] or "Visual_Explanation"
        words = [w for w in re.split(r'\W+', raw_title) if w]
        base_name = "_".join(words[:3]) if words else "TextPrism_Export"
        md_filename = f"{base_name}.md"

        bundle_root = Path(temp_dir) / base_name
        assets_dir = bundle_root / "assets"
        assets_dir.mkdir(parents=True, exist_ok=True)

        # Helper to handle icons: copy to assets and return relative path
        def process_icon(icon):
            if not icon or icon['type'] == 'none' or not icon.get('path'):
                return None

            src_path = os.path.join(DATA_DIR, icon['path'])
            if not os.path.exists(src_path):
                return None

            ext = os.path.splitext(src_path)[1]
            safe_kw = re.sub(r'[^\w\s-]', '', icon['keyword']).strip().replace(' ', '_')
            target_filename = f"{safe_kw}_{hash(icon['path']) % 10000}{ext}"
            target_path = assets_dir / target_filename

            shutil.copy2(src_path, target_path)
            return f"assets/{target_filename}"

        # Collect ALL charts, title banner, summary visual, dividers, callouts & flows
        # for a single batched headless Chromium render to static PNGs.
        render_queue = []

        title_banner_content = ""
        if visual_data.get('title_ascii'):
            title_banner_content = visual_data['title_ascii']
        elif visual_data.get('title'):
            title_banner_content = draw_banner(visual_data['title'][:30])
        if title_banner_content:
            render_queue.append({
                "id": "title_banner",
                "chart_type": "ascii",
                "content": title_banner_content,
                "variant": "banner",
            })

        if visual_data.get('explanation_ascii'):
            render_queue.append({
                "id": "summary_visual",
                "chart_type": "ascii",
                "content": visual_data['explanation_ascii'],
                "variant": "default",
            })

        for sec_idx, visual in enumerate(visual_data["sections"], start=1):
            if visual.get('ascii_separator'):
                render_queue.append({
                    "id": f"sec_{sec_idx}_separator",
                    "chart_type": "ascii",
                    "content": visual['ascii_separator'],
                    "variant": "separator",
                })
            if visual.get('ascii_box'):
                render_queue.append({
                    "id": f"sec_{sec_idx}_chart",
                    "chart_type": visual.get('chart_type', 'ascii'),
                    "content": visual['ascii_box'],
                    "variant": "default",
                })
            for sent_idx, sent in enumerate(visual.get('sentences') or [], start=1):
                if sent.get('ascii'):
                    render_queue.append({
                        "id": f"sec_{sec_idx}_sent_{sent_idx}_chart",
                        "chart_type": sent.get('chart_type', 'ascii'),
                        "content": sent['ascii'],
                        "variant": "sentence",
                    })
            if visual.get('ascii_callout'):
                render_queue.append({
                    "id": f"sec_{sec_idx}_callout",
                    "chart_type": "ascii",
                    "content": visual['ascii_callout'],
                    "variant": "default",
                })
            if visual.get('ascii_flow'):
                render_queue.append({
                    "id": f"sec_{sec_idx}_flow",
                    "chart_type": "ascii",
                    "content": visual['ascii_flow'],
                    "variant": "default",
                })

        # Guaranteed rendering: invalid charts fall back to code-card PNGs,
        # so every queued visual becomes a static image in the bundle.
        rendered_pngs = await render_charts_to_png_files(render_queue, assets_dir, scale=2.0)

        def emit_visual(item_id: str, alt_text: str, raw_content: str, chart_type: str = "ascii"):
            png_name = rendered_pngs.get(item_id)
            if png_name:
                safe_alt = re.sub(r'[\[\]\r\n]+', ' ', alt_text).strip() or "Diagram"
                md.append("")
                md.append(f"![{safe_alt}](assets/{png_name})")
                md.append("")
                return
            # Graceful fallback if Playwright/Chromium couldn't rasterize this block
            md.append("")
            if chart_type == 'mermaid':
                md.append("```mermaid")
                md.append(raw_content.strip())
                md.append("```")
            elif chart_type == 'svg':
                md.append("```xml")
                md.append(raw_content.strip())
                md.append("```")
            else:
                md.append("```")
                md.append(raw_content)
                md.append("```")
            md.append("")

        # 1. Title Section
        icons_prefix = ""
        for icon in visual_data["title_icons"]:
            rel_src = process_icon(icon)
            if rel_src:
                icons_prefix += f'<img src="{rel_src}" alt="{icon["keyword"]}" width="48"> '
                icons_prefix += f'<!-- ![{icon["keyword"]}]({rel_src}) -->'
            elif icon['type'] != 'none':
                icons_prefix += f"[{icon['keyword']}] "

        md.append(f"# {icons_prefix}{visual_data['title'] or 'Visual Explanation'}")
        if title_banner_content:
            emit_visual("title_banner", f"{visual_data['title'] or 'Document'} Banner", title_banner_content, "ascii")

        # 2. Summary Section
        md.append("## 📋 Summary")
        if visual_data.get('explanation_ascii'):
            emit_visual("summary_visual", "Summary Diagram", visual_data['explanation_ascii'], "ascii")

        icons_line = ""
        for icon in visual_data["explanation_icons"]:
            rel_src = process_icon(icon)
            if rel_src:
                icons_line += f'<img src="{rel_src}" alt="{icon["keyword"]}" width="32"> '

        md.append(visual_data["explanation_text"][:2000])
        if icons_line:
            md.append("\n" + icons_line)
        md.append("\n---\n")

        # 3. Sections — order matches explanation.html template:
        #    ascii_separator → header → ascii_box → sentences → ascii_callout → ascii_flow → bullets
        for sec_idx, visual in enumerate(visual_data["sections"], start=1):
            if visual.get('ascii_separator'):
                emit_visual(
                    f"sec_{sec_idx}_separator",
                    f"Section {sec_idx} Divider",
                    visual['ascii_separator'],
                    "ascii",
                )

            if visual['title']:
                icons_str = ""
                for icon in visual['title_icons']:
                    rel_src = process_icon(icon)
                    if rel_src:
                        icons_str += f'<img src="{rel_src}" alt="{icon["keyword"]}" width="32"> '
                    elif icon['type'] != 'none':
                        icons_str += f"[{icon['keyword']}] "
                md.append(f"### {icons_str}{visual['title']}")

            if visual.get('ascii_box'):
                sec_label = visual['title'] or f"Section {sec_idx}"
                emit_visual(
                    f"sec_{sec_idx}_chart",
                    f"{sec_label} Diagram",
                    visual['ascii_box'],
                    visual.get('chart_type', 'ascii'),
                )

            if visual.get('sentences'):
                for sent_idx, sent in enumerate(visual['sentences'], start=1):
                    sent_text = sent.get('text', '').strip()

                    icon = sent.get('icon')
                    rel_src = process_icon(icon)

                    if rel_src:
                        md.append(f'<img src="{rel_src}" alt="{icon["keyword"]}" width="24"> {sent_text} <!-- ![{icon["keyword"]}]({rel_src}) -->')
                    elif icon and icon.get('type') == 'unicode' and icon.get('char'):
                        md.append(f"{icon['char']} {sent_text}")
                    elif icon and icon['type'] != 'none':
                        md.append(f"[{icon['keyword']}] {sent_text}")
                    elif sent_text:
                        md.append(sent_text)

                    if sent.get('ascii'):
                        emit_visual(
                            f"sec_{sec_idx}_sent_{sent_idx}_chart",
                            f"Section {sec_idx} Sentence {sent_idx} Visual",
                            sent['ascii'],
                            sent.get('chart_type', 'ascii'),
                        )

                    md.append("")
            elif visual['content']:
                md.append(visual['content'])

            if visual.get('ascii_callout'):
                emit_visual(
                    f"sec_{sec_idx}_callout",
                    f"Section {sec_idx} Callout",
                    visual['ascii_callout'],
                    "ascii",
                )

            if visual.get('ascii_flow'):
                emit_visual(
                    f"sec_{sec_idx}_flow",
                    f"Section {sec_idx} Flow",
                    visual['ascii_flow'],
                    "ascii",
                )

            if visual['bullets']:
                for i, bullet in enumerate(visual['bullets']):
                    icon_pref = ""
                    if visual['bullet_icons'] and i < len(visual['bullet_icons']):
                        for icon in visual['bullet_icons'][i]:
                            rel_src = process_icon(icon)
                            if rel_src:
                                icon_pref += f'<img src="{rel_src}" alt="{icon["keyword"]}" width="24"> '
                            elif icon['type'] != 'none':
                                icon_pref += f"[{icon['keyword']}] "
                    md.append(f"- {icon_pref}{bullet}")

            md.append("")

        md.append("\n---\n*Generated by TextPrism — Visual Lexicon for Semantic Text Annotation*")

        # Write markdown file inside <BaseName>/<BaseName>.md
        md_file_path = bundle_root / md_filename
        with open(md_file_path, "w", encoding="utf-8") as f:
            f.write("\n".join(md))

        # Create ZIP preserving the top-level <BaseName>/ folder
        zip_buffer = tempfile.NamedTemporaryFile(delete=False, suffix=".zip")
        zip_path = zip_buffer.name
        zip_buffer.close()

        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            zf.write(md_file_path, f"{base_name}/{md_filename}")
            for root, _dirs, files in os.walk(assets_dir):
                for file in sorted(files):
                    file_path = os.path.join(root, file)
                    zf.write(file_path, f"{base_name}/assets/{file}")

        def cleanup_zip(path):
            if os.path.exists(path):
                os.remove(path)
            if os.path.exists(temp_dir):
                shutil.rmtree(temp_dir)

        background_tasks.add_task(cleanup_zip, zip_path)

        return FileResponse(
            zip_path,
            media_type="application/zip",
            filename=f"{base_name}.zip",
            background=None
        )

    except Exception as e:
        print(f"❌ Markdown Export Error: {e}")
        traceback.print_exc()
        return JSONResponse({"error": str(e)}, status_code=400)
    finally:
        # Note: shutil.rmtree(temp_dir) should ideally happen after response
        # But for now we'll rely on system temp cleanup or a more complex approach if needed
        pass
def parse_text_into_sections(text):
    """
    Parse input text into logical sections.
    Looks for headers, paragraphs, and bullet points.
    """
    lines = text.strip().split('\n')
    sections = []
    current_section = {'title': '', 'content': '', 'bullets': [], 'type': 'text'}

    for line in lines:
        stripped = line.strip()

        if not stripped:
            # Empty line = section break
            if current_section['title'] or current_section['content'] or current_section['bullets']:
                sections.append(current_section)
                current_section = {'title': '', 'content': '', 'bullets': [], 'type': 'text'}
            continue

        # Legacy TextPrism hybrid keywords (TITLE: / SECTION: / EXPLANATION:)
        upper = stripped.upper()
        if upper.startswith("TITLE:"):
            if current_section['title'] or current_section['content'] or current_section['bullets']:
                sections.append(current_section)
            current_section = {
                'title': stripped[6:].strip(),
                'content': '',
                'bullets': [],
                'type': 'h1',
            }
            continue
        if upper.startswith("SECTION:"):
            if current_section['title'] or current_section['content'] or current_section['bullets']:
                sections.append(current_section)
            current_section = {
                'title': stripped[8:].strip(),
                'content': '',
                'bullets': [],
                'type': 'h2',
            }
            continue
        if upper.startswith("EXPLANATION:"):
            # Document-overview line: keep as content of the current (title) section
            current_section['content'] = stripped[12:].strip()
            continue

        # Check if it's a header (starts with #, is ALL CAPS, or is short + followed by content)
        if stripped.startswith('#'):
            if current_section['title'] or current_section['content']:
                sections.append(current_section)
            level = len(stripped) - len(stripped.lstrip('#'))
            current_section = {
                'title': stripped.lstrip('#').strip(),
                'content': '',
                'bullets': [],
                'type': f'h{min(level, 6)}',
            }
        elif stripped.startswith(('-', '•', '*', '–')) and len(stripped) > 2:
            # Bullet point
            bullet_text = stripped.lstrip('-•*– ').strip()
            current_section['bullets'].append(bullet_text)
        elif stripped.isupper() and len(stripped) < 80:
            # ALL CAPS = likely a header
            if current_section['title'] or current_section['content']:
                sections.append(current_section)
            current_section = {
                'title': stripped.title(),
                'content': '',
                'bullets': [],
                'type': 'h2',
            }
        elif stripped.endswith(':') and len(stripped) < 60:
            # Ends with colon = likely a sub-header
            if current_section['title'] or current_section['content']:
                sections.append(current_section)
            current_section = {
                'title': stripped.rstrip(':'),
                'content': '',
                'bullets': [],
                'type': 'h3',
            }
        else:
            # Regular content
            if current_section['content']:
                current_section['content'] += '\n' + stripped
            else:
                current_section['content'] = stripped

    # Don't forget the last section
    if current_section['title'] or current_section['content'] or current_section['bullets']:
        sections.append(current_section)

    # If no sections were created, make one from the whole text
    if not sections:
        sections = [{'title': 'Document', 'content': text.strip(), 'bullets': [], 'type': 'text'}]

    return sections


def get_semantic_keywords_ai(text, count=5, tier="heuristic"):
    """
    Use selected Strategy to choose the best iconographic keywords.
    """
    if tier == "manual":
        return extract_keywords(text, count)
    
    if tier == "ollama":
        return get_semantic_keywords_ollama(text, count)

    return extract_keywords(text, count)


def get_semantic_keywords_ollama(text, count=5):
    """
    Use local Ollama to choose concepts.
    """
    prompt = f"""
    Analyze the following text and select the {count} most important concept keywords
    that would best describe it visually using simple icons or emojis.

    RULES:
    - Return ONLY a JSON list of strings.
    - Choose keywords that are common objects, actions, or simple concepts.
    - Example: ["study", "computer", "code", "brain"].

    TEXT:
    {text}
    """
    
    try:
        payload = {
            "model": OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False,
            "format": "json"
        }
        response = requests.post(f"{OLLAMA_HOST}/api/generate", json=payload, timeout=30)
        data = response.json()
        content = data.get("response", "").strip()
        keywords = json.loads(content)
        # handle different JSON formats LLMs might return
        if isinstance(keywords, dict):
            # look for a list in any key
            for val in keywords.values():
                if isinstance(val, list):
                    return val[:count]
        return keywords[:count] if isinstance(keywords, list) else extract_keywords(text, count)
    except Exception as e:
        print(f"⚠️ Ollama mapping error: {e}")
        return extract_keywords(text, count)


def extract_keywords(text, max_keywords=10):
    """
    Extract meaningful keywords from text for icon matching.
    Simple approach: filter out common stop words and short words.
    """
    stop_words = {
        'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
        'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
        'should', 'may', 'might', 'shall', 'can', 'need', 'must',
        'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'from', 'as',
        'into', 'through', 'during', 'before', 'after', 'above', 'below',
        'and', 'but', 'or', 'nor', 'not', 'so', 'yet', 'both', 'either',
        'neither', 'each', 'every', 'all', 'any', 'few', 'more', 'most',
        'other', 'some', 'such', 'than', 'too', 'very', 'just', 'also',
        'this', 'that', 'these', 'those', 'it', 'its', 'they', 'them',
        'their', 'we', 'us', 'our', 'you', 'your', 'he', 'she', 'him',
        'her', 'his', 'i', 'my', 'me', 'what', 'which', 'who', 'whom',
        'when', 'where', 'why', 'how', 'if', 'then', 'else', 'about',
        'up', 'out', 'off', 'over', 'under', 'again', 'further',
        'however', 'therefore', 'moreover', 'furthermore', 'meanwhile',
        'introduction', 'overview', 'following', 'various', 'several',
        'many', 'different', 'simply', 'actually', 'basically', 'usually',
        'often', 'always', 'never', 'using', 'used', 'make', 'makes',
        'provide', 'provides', 'explain', 'explains', 'consist', 'consists',
        'define', 'defined', 'desired', 'works', 'include', 'includes',
    }

    import re
    words = re.findall(r'[a-zA-Z]+', text.lower())
    keywords = []
    seen = set()

    for word in words:
        if word not in stop_words and len(word) >= 3 and word not in seen:
            keywords.append(word)
            seen.add(word)
            if len(keywords) >= max_keywords:
                break

    return keywords


def _resolve_best_icons(keywords, limit=1, embed=True):
    """Look up candidate keywords and keep up to `limit` icons that actually resolve."""
    resolved = []
    for kw in keywords:
        icon = engine.lookup(kw, embed=embed)
        if icon and icon.get('type') != 'none':
            resolved.append(icon)
            if len(resolved) >= limit:
                break
    return resolved


def generate_visual_section(section, ai_tier="heuristic"):
    """
    Generate visual elements for a section.
    Returns a dict with ASCII art and icon data.
    """
    visual = {
        'title': section.get('title', ''),
        'content': section.get('content', ''),
        'bullets': section.get('bullets', []),
        'type': section.get('type', 'text'),
        'ascii_separator': '',
        'ascii_box': '',
        'ascii_flow': '',
        'ascii_callout': '',
        'title_icons': [],
        'content_icons': [],
        'bullet_icons': [],
        'sentences': section.get('sentences', []), # Use existing if present (hybrid case)
    }
    
    # Heuristic sentence splitting for granular mapping in simple text
    if not visual['sentences'] and visual['content']:
        sents = re.split(r'(?<=[.!?])\s+', visual['content'])
        processed_sents = []
        for s in sents:
            if not s.strip(): continue
            # Try up to 5 keywords in the sentence so we don't miss an icon on a filler word
            kws = extract_keywords(s, 5)
            matched = _resolve_best_icons(kws, limit=1, embed=True)
            icon = matched[0] if matched else None
            processed_sents.append({
                'text': s,
                'icon': icon,
                'shape': 'none',
                'ascii': ''
            })
        visual['sentences'] = processed_sents

    # Generate separator for headers
    if visual['title']:
        visual['ascii_separator'] = draw_separator(visual['title'], width=55)

        # Look up icons for the title (oversample candidates so we find real matches)
        title_keywords = get_semantic_keywords_ai(visual['title'], count=6, tier=ai_tier)
        visual['title_icons'] = _resolve_best_icons(title_keywords, limit=3, embed=True)

    # Generate a titled box showing the section content
    if visual['content']:
        visual['ascii_box'] = draw_titled_box(visual['title'] or 'Section', visual['content'][:120], style='double', padding=1)
        
        # If content is very short, add a callout
        if len(visual['content']) < 80:
            visual['ascii_callout'] = draw_callout(visual['content'])

        content_keywords = get_semantic_keywords_ai(visual['content'], count=12, tier=ai_tier)
        visual['content_icons'] = _resolve_best_icons(content_keywords, limit=5, embed=True)
        if not visual['title_icons'] and visual['content_icons']:
            visual['title_icons'] = visual['content_icons'][:2]

    # Generate a flowchart from bullets if there are 2+
    if len(visual['bullets']) >= 2:
        visual['ascii_flow'] = draw_flowchart(visual['bullets'][:5], style='single')

    # Generate icons for bullets
    for bullet in visual['bullets']:
        bullet_keywords = get_semantic_keywords_ai(bullet, count=5, tier=ai_tier)
        icons = _resolve_best_icons(bullet_keywords, limit=2, embed=True)
        visual['bullet_icons'].append(icons)

    return visual


# ─────────────────────────────────────────────────────────────
# Entry Point
# ─────────────────────────────────────────────────────────────

def kill_process_on_port(port):
    """Attempt to clear the port using fuser -k."""
    try:
        # fuser -k <port>/tcp sends SIGKILL to processes using the port
        cmd = f"fuser -k {port}/tcp"
        subprocess.run(cmd, shell=True, check=False, capture_output=True)
        print(f"🔄 Port {port} cleared (if occupied).")
    except Exception as e:
        print(f"⚠️  Could not clear port {port}: {e}")

@app.post("/export-pdf")
async def export_pdf(request: Request):
    """
    Server-side PDF generation using Playwright's Chrome print engine.
    This properly respects CSS page-break-inside: avoid rules, unlike
    html2pdf.js which rasterizes via html2canvas and blindly slices.
    """
    try:
        data = await request.json()
        html_content = data.get("html", "")
        if not html_content:
            return JSONResponse({"error": "No HTML content provided"}, status_code=400)

        # Import playwright (async version for FastAPI)
        from playwright.async_api import async_playwright

        async with async_playwright() as pw:
            browser = await launch_chromium(pw)
            page = await browser.new_page()

            # DEBUG LISTENERS
            page.on("console", lambda msg: print(f"🖥️ Playwright Console: {msg.text}"))
            page.on("requestfailed", lambda req: print(f"❌ Playwright Failed Req: {req.url} -> {req.failure}"))
            page.on("pageerror", lambda err: print(f"💥 Playwright Page Error: {err}"))

            # Set the content and wait for all assets to load
            await page.set_content(html_content, wait_until="networkidle")

            # Small delay for fonts/images to fully render
            await page.wait_for_timeout(1000)

            # Generate PDF using Chrome's native print engine
            # This properly respects CSS page-break-inside: avoid
            pdf_bytes = await page.pdf(
                format="A4",
                print_background=True,
                margin={
                    "top": "15mm",
                    "right": "12mm",
                    "bottom": "15mm",
                    "left": "12mm"
                }
            )

            await browser.close()

        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": "attachment; filename=export.pdf"}
        )

    except Exception as e:
        traceback.print_exc()
        return JSONResponse({"error": str(e)}, status_code=500)


if __name__ == '__main__':
    import uvicorn
    # 1. Clear the port before starting to prevent bind errors
    kill_process_on_port(8000)
    
    print("=" * 60)
    print("🚀 Text Explain Project — Starting Server")
    print("=" * 60)
    print(f"📊 Visual Lexicon: {engine.stats()}")
    print(f"🌐 Open: http://localhost:8000")
    print("=" * 60)
    uvicorn.run(app, host="0.0.0.0", port=8000)
