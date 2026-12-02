"""
Comprehensive Test Suite for TextPrism
======================================
Covers all major project components:
1. TextPrism SDK Core & Graceful Unicode Fallback (textprism/core.py, fallback.py)
2. SHAPE_IT ASCII Art Engine & Utils (textprism/ascii_art.py, src/shape_it.py, src/utils.py)
3. Non-Destructive Overlay & Renderers (textprism/overlay.py, html.py, markdown.py, json_map.py)
4. TextPrism CLI (textprism/cli.py)
5. Visual Lexicon Engine (src/emoji_engine.py)
6. FastAPI Web Backend & Hybrid Parser (src/app.py via TestClient)
"""

import io
import base64
import json
import os
import re
import sys
import tempfile
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(PROJECT_ROOT, "src")
for p in (PROJECT_ROOT, SRC_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import textprism
from textprism import TextPrism
from textprism.cli import main as cli_main
from textprism.fallback import fallback_lookup
from textprism.utils import normalize_ascii

import shape_it
from emoji_engine import EmojiEngine, _score_clipart_path
import app as web_app


# ─────────────────────────────────────────────────────────────
# 1. SDK Core & Unicode Fallback
# ─────────────────────────────────────────────────────────────

class TestSDKCoreAndFallback:
    def test_fallback_exact_partial_and_missing(self):
        exact = fallback_lookup("rocket")
        assert exact["type"] == "unicode"
        assert exact["char"] == "🚀"
        assert exact["match"] == "exact"

        partial = fallback_lookup("rockets")
        assert partial["type"] == "unicode"
        assert partial["char"] == "🚀"
        assert partial["match"] == "partial"

        missing = fallback_lookup("xyzzyplugh")
        assert missing["type"] == "none"
        assert missing["char"] is None

    def test_sdk_without_lexicon_gracefully_degrades(self):
        tp = TextPrism(data_dir="/nonexistent/dir")
        stats = tp.stats()
        assert stats["has_lexicon"] is False
        assert stats["fallback_mode"] is True
        assert stats["total_vocabulary"] == 0

        res = tp.lookup("security")
        assert res["type"] == "unicode"
        assert res["char"] == "🔒"

        empty = tp.lookup("   ")
        assert empty["type"] == "none"

    def test_sdk_extract_keywords_and_lookup_many(self):
        tp = TextPrism(prefer_unicode=True)
        kws = tp.extract_keywords("The rocket and the computer will launch data to the cloud.", max_keywords=4)
        assert "the" not in kws
        assert "and" not in kws
        assert kws == ["rocket", "computer", "launch", "data"]

        icons = tp.lookup_many(["rocket", "shield", "unknownword"])
        assert len(icons) == 3
        assert icons[0]["char"] == "🚀"
        assert icons[1]["char"] == "🛡️"
        assert icons[2]["type"] == "none"

    def test_sdk_with_local_lexicon_if_present(self):
        tp = TextPrism()
        if tp.has_lexicon:
            stats = tp.stats()
            assert stats["total_vocabulary"] > 1000
            assert stats["fallback_mode"] is False
            icon = tp.lookup("rocket", embed=True)
            assert icon["type"] in ("clipart", "openmoji", "heroicon")
            assert icon["src"].startswith("data:image/")


# ─────────────────────────────────────────────────────────────
# 2. SHAPE_IT ASCII Art Engine & Utils
# ─────────────────────────────────────────────────────────────

class TestShapeItAndUtils:
    @pytest.mark.parametrize("style", ["single", "double", "rounded", "heavy", "ascii"])
    def test_draw_box_styles(self, style):
        out = shape_it.draw_box("Line 1\nLine 2", style=style)
        lines = out.splitlines()
        assert len(lines) == 4
        assert "Line 1" in lines[1]
        assert "Line 2" in lines[2]
        # Uniform line widths
        assert len({len(line) for line in lines}) == 1

    def test_sdk_shape_variants(self):
        tp = TextPrism(prefer_unicode=True)
        assert "Title" in tp.shape("Body", kind="titled_box", title="Title")
        assert "Banner" in tp.shape("Banner", kind="banner", font="standard") or len(tp.shape("Hi", kind="banner")) > 0
        assert "Alert" in tp.shape("Alert", kind="callout")
        assert "Section" in tp.shape("Section", kind="separator")
        assert "►" in tp.shape("A -> B -> C", kind="flowchart")
        assert "►" in tp.shape("A → B → C", kind="flowchart")
        assert "▼" in tp.shape("Step 1, Step 2", kind="vertical_flow")
        assert "Root" in tp.shape("Root, Child 1, Child 2", kind="hierarchy")
        assert "Go" in tp.shape("Go", kind="arrow")

    def test_shape_it_table_pyramid_diamond(self):
        table = shape_it.draw_table(["Col1", "Col2"], [["a", "b"], ["c", "d"]])
        assert "Col1" in table and "Col2" in table

        pyr = shape_it.draw_pyramid(4)
        assert len(pyr.splitlines()) == 4

        dia = shape_it.draw_diamond(5)
        assert len(dia.splitlines()) >= 5

    def test_normalize_ascii(self):
        raw = "  \n    ┌──┐\n    │hi│\n    └──┘\n  "
        norm = normalize_ascii(raw, pad=True)
        lines = norm.splitlines()
        assert lines == ["┌──┐", "│hi│", "└──┘"]

        escaped = "line1\\nline2   "
        assert normalize_ascii(escaped, pad=False) == "line1\nline2"
        assert normalize_ascii("") == ""


# ─────────────────────────────────────────────────────────────
# 3. Non-Destructive Overlay & Renderers
# ─────────────────────────────────────────────────────────────

class TestNonDestructiveOverlay:
    @pytest.mark.parametrize("sample", [
        "Single line without trailing newline.",
        "Para one.\n\nPara two.\n\n\nPara three.",
        "  Indented   spacing\tpreserved.\nSecond line of para.",
        "Special HTML chars: <script>alert('xss')</script> & \"quotes\"",
        "العربية: الذكاء الاصطناعي يحلل البيانات.",
        "",
        "   \n\n  ",
    ])
    def test_original_text_preserved_verbatim(self, sample):
        tp = TextPrism(prefer_unicode=True)
        res = tp.overlay(sample)
        assert res.original_text == sample

        # Verify slice offsets map back to exact substrings
        for sl in res.slices:
            assert sample[sl.start:sl.end] == sl.text

        # Markdown preserves every original slice verbatim
        md = res.to_markdown()
        for sl in res.slices:
            assert sl.text in md

        # JSON preserves original_text verbatim
        parsed = json.loads(res.to_json())
        assert parsed["original_text"] == sample

    def test_html_renderer_escaping_and_modes(self):
        tp = TextPrism(prefer_unicode=True)
        doc = "Check <script>alert(1)</script> security.\n\nDatabase flow."
        res = tp.overlay(
            doc,
            annotations=[
                {"paragraph": 0, "keywords": ["shield"], "note": "Safe <b>note</b>"},
                {"paragraph": 1, "keywords": ["database"], "mermaid": "flowchart LR\n  A --> B"},
            ],
        )

        full_html = res.to_html(title="My <Title>", standalone=True)
        assert "<!DOCTYPE html>" in full_html
        assert "<script>alert(1)</script>" not in full_html
        assert "&lt;script&gt;alert(1)&lt;/script&gt;" in full_html
        assert "&lt;b&gt;note&lt;/b&gt;" in full_html
        assert "mermaid.min.js" in full_html

        fragment = res.to_html(standalone=False)
        assert "<!DOCTYPE html>" not in fragment
        assert "tp-overlay-container" in fragment

    def test_html_omits_mermaid_script_when_unused(self):
        tp = TextPrism(prefer_unicode=True)
        res = tp.overlay("Simple text without mermaid.")
        html_out = res.to_html(standalone=True)
        assert "mermaid.min.js" not in html_out

    def test_markdown_renderer_with_svg_and_ascii(self):
        tp = TextPrism(prefer_unicode=True)
        doc = "First paragraph.\n\nSecond paragraph."
        res = tp.overlay(
            doc,
            annotations=[
                {"paragraph": 0, "keywords": ["rocket"], "svg": "<svg><circle r='5'/></svg>"},
                {"paragraph": 1, "keywords": ["gear"], "ascii_box": "+--+\n|OK|\n+--+"},
            ],
        )
        md = res.to_markdown()
        assert "First paragraph." in md
        assert "Second paragraph." in md
        assert "<svg><circle r='5'/></svg>" in md
        assert "+--+\n|OK|\n+--+" in md
        assert "<!-- textprism:annotation:start -->" in md


# ─────────────────────────────────────────────────────────────
# 4. TextPrism CLI
# ─────────────────────────────────────────────────────────────

class TestCLI:
    def test_cli_overlay_file_and_stdin(self, tmp_path, capsys, monkeypatch):
        in_file = tmp_path / "doc.txt"
        out_file = tmp_path / "out.md"
        in_file.write_text("Rockets launch fast.\n\nDatabases store data.", encoding="utf-8")

        rc = cli_main(["overlay", str(in_file), "-f", "markdown", "-o", str(out_file), "--unicode"])
        assert rc == 0
        md_content = out_file.read_text(encoding="utf-8")
        assert "Rockets launch fast." in md_content
        assert "🚀" in md_content

        # Stdin -> JSON
        monkeypatch.setattr(sys, "stdin", io.StringIO("Cloud servers scale."))
        rc2 = cli_main(["overlay", "-", "-f", "json", "--unicode", "--no-ascii"])
        assert rc2 == 0
        captured = capsys.readouterr().out
        data = json.loads(captured)
        assert data["original_text"] == "Cloud servers scale."

    def test_cli_lookup_shape_stats(self, capsys):
        assert cli_main(["lookup", "rocket", "--unicode"]) == 0
        out = capsys.readouterr().out
        assert "🚀" in out

        assert cli_main(["shape", "A -> B", "--kind", "flowchart"]) == 0
        out2 = capsys.readouterr().out
        assert "►" in out2

        assert cli_main(["stats"]) == 0
        out3 = capsys.readouterr().out
        assert "total_vocabulary" in json.loads(out3)


# ─────────────────────────────────────────────────────────────
# 5. Visual Lexicon Engine (src/emoji_engine.py)
# ─────────────────────────────────────────────────────────────

class TestEmojiEngine:
    def test_vibrancy_scoring(self):
        color_score = _score_clipart_path("module_1/openclipart/rocket_color.svg")
        bw_score = _score_clipart_path("module_15/solid/black/rocket_outline.svg")
        assert color_score > bw_score

    def test_engine_lookup_and_stats(self):
        eng = EmojiEngine()
        stats = eng.stats()
        assert "total_vocabulary" in stats
        if stats["total_vocabulary"] > 0:
            res = eng.lookup("rocket", embed=True)
            assert res["type"] != "none"
            assert res.get("src", "").startswith("data:image/")
            many = eng.lookup_many(["computer", "shield"])
            assert len(many) == 2

        miss = eng.lookup("zzznonexistentkeywordzzz")
        assert miss["type"] == "none"


# ─────────────────────────────────────────────────────────────
# 6. FastAPI Web Backend & Hybrid Parser (src/app.py)
# ─────────────────────────────────────────────────────────────

class TestWebAppAndParsers:
    @pytest.fixture
    def client(self):
        return TestClient(web_app.app)

    def test_parsing_helpers(self):
        # Balanced JSON extraction with surrounding chatter
        raw = "Here is output:\n```json\n{\"a\": {\"b\": 1},}\n```\n=== CHART SECTION 1 ==="
        extracted = web_app.extract_json_balanced(raw)
        assert extracted == "{\"a\": {\"b\": 1},}"
        cleaned = web_app.clean_json_garbage(extracted)
        assert json.loads(cleaned) == {"a": {"b": 1}}

        # Rich tag extraction
        clean, kws, shapes = web_app.extract_rich_tags("[rocket] [shape: box] Launch fast.")
        assert clean == "Launch fast."
        assert kws == ["rocket"]
        assert shapes == ["box"]

        # Mermaid normalization & detection
        m_norm = web_app.normalize_mermaid("```mermaid\nflowchart TD A-->B\n```")
        assert m_norm.startswith("flowchart TD\nA-->B")
        assert web_app.detect_chart_type(m_norm) == "mermaid"
        assert web_app.detect_chart_type("<svg viewBox='0 0 10 10'></svg>") == "svg"
        assert web_app.detect_chart_type("+---+\n| A |\n+---+") == "ascii"

    def test_parse_hybrid_to_visual_data(self):
        hybrid = """```json
{
  "title": "[rocket] System Overview",
  "explanation": "[brain] How the pipeline works.",
  "sections": [
    {
      "title": "[gear] Ingestion",
      "content": "[database] Data enters the system. [shield] Validation runs.",
      "bullets": ["Fast", "Reliable"]
    }
  ]
}
```

=== CHART SECTION 1 ===
```mermaid
flowchart LR
  A[Input] --> B[Validate]
```
"""
        vd = web_app.parse_hybrid_to_visual_data(hybrid)
        assert vd["title"] == "System Overview"
        assert len(vd["sections"]) == 1
        sec = vd["sections"][0]
        assert sec["title"] == "Ingestion"
        assert sec["chart_type"] == "mermaid"
        assert "A[Input] --> B[Validate]" in sec["ascii_box"]
        assert len(sec["sentences"]) == 2

    def test_routes_home_lexicon_lookup_shape_it(self, client):
        r_home = client.get("/")
        assert r_home.status_code == 200
        assert "TextPrism" in r_home.text or "<html" in r_home.text.lower()

        r_lex = client.get("/lexicon")
        assert r_lex.status_code == 200
        assert "total_vocabulary" in r_lex.json()

        r_lookup = client.get("/lookup/rocket")
        assert r_lookup.status_code == 200
        assert "type" in r_lookup.json()

        r_many = client.post("/lookup-many", data={"words": "rocket, shield"})
        assert r_many.status_code == 200
        assert len(r_many.json()["results"]) == 2

        for shape in ("box", "titled_box", "flowchart", "table", "pyramid", "diamond", "hierarchy", "arrow"):
            payload = "A,B|1,2" if shape == "table" else ("5" if shape in ("pyramid", "diamond") else "A|B")
            r_shape = client.post("/shape-it", data={"content": payload, "shape": shape})
            assert r_shape.status_code == 200
            assert len(r_shape.json()["ascii"]) > 0

    def test_routes_explain_magic_prompt_render_and_export(self, client):
        r_explain = client.post("/explain", data={"text": "# Title\n\nRocket launches into space.\n- Fast\n- Safe", "ai_tier": "heuristic"})
        assert r_explain.status_code == 200
        assert "Rocket launches into space." in r_explain.text

        r_prompt = client.post(
            "/magic-prompt/unified",
            json={"text": "Sample text", "chart_format": "mermaid", "style": "narrative", "language": "arabic"},
        )
        assert r_prompt.status_code == 200
        prompt_text = r_prompt.json()["prompt"]
        assert "Mermaid.js" in prompt_text
        assert "ARABIC" in prompt_text

        hybrid_payload = json.dumps({
            "title": "[rocket] Demo",
            "explanation": "[vision] Overview.",
            "sections": [{"title": "[gear] Step 1", "content": "[code] Runs cleanly.", "bullets": ["Clean"]}],
        })
        r_render = client.post("/render-magic", data={"data": hybrid_payload, "language": "english"})
        assert r_render.status_code == 200
        assert "Runs cleanly." in r_render.text

        # Balanced braces with invalid JSON syntax should return 400
        r_bad = client.post("/render-magic", data={"data": "{bad json: [}", "language": "english"})
        assert r_bad.status_code == 400

        # Markdown ZIP export
        r_zip = client.post("/export-md", data={"text": hybrid_payload})
        assert r_zip.status_code == 200
        assert r_zip.headers["content-type"] == "application/zip"
        with zipfile.ZipFile(io.BytesIO(r_zip.content)) as zf:
            names = zf.namelist()
            md_files = [n for n in names if n.endswith(".md")]
            assert len(md_files) == 1
            md_body = zf.read(md_files[0]).decode("utf-8")
            assert "Runs cleanly." in md_body

    def test_parse_text_into_sections_and_magic_map(self, client):
        raw_doc = "# Intro\nFirst paragraph.\n- Bullet A\n- Bullet B\n\nCONCLUSION:\nFinal thought."
        sections = web_app.parse_text_into_sections(raw_doc)
        assert len(sections) == 2
        assert sections[0]["title"] == "Intro"
        assert sections[0]["bullets"] == ["Bullet A", "Bullet B"]
        assert sections[1]["title"] == "Conclusion:"

        r_map = client.post(
            "/magic-prompt/map",
            json={"text": "Distilled text", "chart_format": "svg", "style": "qa", "language": "english"},
        )
        assert r_map.status_code == 200
        assert "SVG" in r_map.json()["prompt"]
        assert "Question" in r_map.json()["prompt"]


class TestVisualRichnessEnhancements:
    def test_lexicon_sampling_and_vibrancy_upgrade(self):
        eng = EmojiEngine()
        if eng.stats()["clipart_keywords"] > 0:
            top = eng.get_top_vibrant_keywords(50)
            assert len(top) > 10
            assert all(isinstance(k, str) and len(k) >= 3 for k in top)

            # Low-score dummy result should upgrade via synonym map
            weak = {"type": "heroicon", "visual_score": 15, "keyword": "speed", "path": "icons/heroicons/bolt.svg"}
            upgraded = eng.upgrade_vibrancy("speed", weak)
            assert upgraded.get("visual_score", 0) > 15

    def test_prompt_includes_preferred_keywords_when_lexicon_present(self):
        client = TestClient(web_app.app)
        if web_app.engine.stats()["clipart_keywords"] > 0:
            r = client.post("/magic-prompt/unified", json={"text": "Security and speed."})
            assert r.status_code == 200
            assert "PREFERRED VISUAL KEYWORDS" in r.json()["prompt"]

    def test_topic_adaptive_themes_and_layouts(self):
        sec_theme = web_app.select_topic_theme(["security", "lock", "shield"])
        nat_theme = web_app.select_topic_theme(["nature", "tree", "forest"])
        assert sec_theme["name"] == "crimson"
        assert nat_theme["name"] == "forest"
        assert sec_theme["accent"] != nat_theme["accent"]

        client = TestClient(web_app.app)
        hybrid_payload = json.dumps({
            "title": "[shield] Security Guide",
            "explanation": "[lock] Protecting encryption keys.",
            "sections": [
                {"title": "[shield] Auth", "content": "[key] Verify identity.", "bullets": ["Safe"]},
                {"title": "[gear] Audit", "content": "[chart] Log events.", "bullets": ["Traceable"]},
                {"title": "[rocket] Scale", "content": "[cloud] Deploy globally.", "bullets": ["Fast"]},
            ],
        })
        r = client.post("/render-magic", data={"data": hybrid_payload, "language": "english"})
        assert r.status_code == 200
        assert "#dc2626" in r.text  # crimson accent
        assert "icon-hero-wrap" in r.text
        assert "tp-lightbox" in r.text
        assert "section-toggle" in r.text
        assert "collapsed" in r.text  # 3rd section collapsed by default

    def test_sdk_overlay_themes_and_dark_mode(self):
        tp = TextPrism(prefer_unicode=True)
        res = tp.overlay("Security encryption protects servers.")
        for theme in ("magazine", "dark", "dashboard", "minimal"):
            html_out = res.to_html(theme=theme)
            assert f"tp-theme-{theme}" in html_out
            assert "Security encryption protects servers." in html_out
            assert "tp-icon-hero" in html_out
        dark_html = res.to_html(theme="dark")
        assert "#0b1120" in dark_html
        frag = res.to_html(standalone=False, theme="dashboard")
        assert "<!DOCTYPE html>" not in frag
        assert "tp-theme-dashboard" in frag

    def test_inline_svg_sanitization_and_layout_variants(self, tmp_path):
        # Verify layout assignment logic
        assert web_app.assign_layout_variant(0, {"ascii_box": "graph TD\nA-->B", "chart_type": "mermaid"}) == "layout-diagram-top"
        assert web_app.assign_layout_variant(0, {}) == "layout-hero-left"
        assert web_app.assign_layout_variant(1, {}) == "layout-callout-split"

        # Verify inline SVG strips <script> and on* handlers
        svg_file = tmp_path / "evil.svg"
        svg_file.write_text('<svg onload="alert(1)"><script>evil()</script><circle r="5"/></svg>', encoding="utf-8")
        tp = TextPrism(data_dir=str(tmp_path))
        sanitized = tp._get_inline_svg("evil.svg")
        assert sanitized is not None
        assert "<script>" not in sanitized
        assert "onload=" not in sanitized
        assert '<circle r="5"/>' in sanitized



def test_no_broken_images_across_app_routes():
    """Verify every local <img> src rendered by /, /explain, and /render-magic returns HTTP 200."""
    import re
    from fastapi.testclient import TestClient
    from src.app import app

    client = TestClient(app)
    responses = [
        ("GET /", client.get("/")),
        ("POST /explain", client.post("/explain", data={"text": "The human heart pumps blood. Photosynthesis uses sunlight.", "language": "english"})),
        ("POST /render-magic", client.post("/render-magic", data={"data": "TITLE: Heart [heart, blood]\nEXPLANATION: Pumps blood.\nSECTION: Chambers [heart]\nFour chambers work together. [blood]", "language": "english"})),
    ]
    for name, resp in responses:
        assert resp.status_code == 200, f"{name} failed with {resp.status_code}"
        srcs = re.findall(r'<img[^>]+src=["\']([^"\']+)["\']', resp.text)
        for src in srcs:
            if src.startswith(("data:", "http://", "https://")):
                continue
            asset = client.get(src)
            assert asset.status_code == 200 and len(asset.content) > 0, f"Broken image in {name}: {src} ({asset.status_code})"


def test_gui_overlay_only_mode_and_endpoint():
    """Verify GUI exposes Add Graphics Only (Keep Text), /magic-prompt/graphics-only, and /overlay-html."""
    from fastapi.testclient import TestClient
    from src.app import app

    client = TestClient(app)
    home = client.get("/")
    assert home.status_code == 200
    assert 'id="overlay-only-btn"' in home.text
    assert "Add Graphics Only (Keep Text)" in home.text

    sample = "Photosynthesis converts sunlight into glucose in plant chloroplasts."
    gp = client.post("/magic-prompt/graphics-only", json={"text": sample, "chart_format": "mermaid", "language": "english"})
    assert gp.status_code == 200
    prompt = gp.json()["prompt"]
    assert "ZERO TEXT MODIFICATION" in prompt
    assert sample in prompt

    resp = client.post("/overlay-html", data={"text": sample, "theme": "magazine"})
    assert resp.status_code == 200
    assert sample in resp.text
    assert "tp-overlay-container" in resp.text


def test_chart_detection_never_fails_on_wrappers_and_noise():
    """Regression: charts must be detected & rendered even when LLM responses carry
    chat-UI copy artifacts ("Code snippet"/"Plaintext" header chips), fence layers,
    tildes, HTML entities, or indentation — mirroring the user-reported failure."""
    from src.app import detect_chart_type, clean_chart_block, parse_hybrid_to_visual_data

    mindmap_block = """Code snippet
```mermaid
mindmap
  root((Major Branches of Psychology))
    Clinical
      Assesses disorders
    Cognitive
      Memory &amp; Attention
```"""
    assert detect_chart_type(mindmap_block) == "mermaid"
    cleaned, ctype = clean_chart_block(mindmap_block)
    assert ctype == "mermaid"
    assert "Code snippet" not in cleaned
    assert "```" not in cleaned
    assert "&amp;" not in cleaned and "Memory & Attention" in cleaned
    assert cleaned.splitlines()[0].startswith("mindmap")

    # Tilde fences
    tilde_block = "~~~mermaid\nflowchart LR\n  A --> B\n~~~"
    assert detect_chart_type(tilde_block) == "mermaid"
    c2, t2 = clean_chart_block(tilde_block)
    assert t2 == "mermaid" and c2.startswith("flowchart LR") and "~" not in c2

    # Double-wrapped fences
    double = "```text\n```mermaid\nflowchart TD\n  X --> Y\n```\n```"
    assert detect_chart_type(double) == "mermaid"
    c3, t3 = clean_chart_block(double)
    assert t3 == "mermaid" and c3.startswith("flowchart TD") and "```" not in c3

    # Indented fences
    indented = "    ```mermaid\n    pie title Data\n    " + '"a": 50\n    "b": 50\n    ```'
    assert detect_chart_type(indented) == "mermaid"

    # SVG hidden behind a noise line + fence
    svg_block = 'Code snippet\n```svg\n<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 40" width="100" height="40"><rect width="100" height="40"/></svg>\n```'
    assert detect_chart_type(svg_block) == "svg"
    c4, t4 = clean_chart_block(svg_block)
    assert t4 == "svg" and c4.startswith("<svg") and "Code snippet" not in c4

    # ASCII table with chat-UI noise stays ASCII (not misdetected as a chart)
    table_block = 'Plaintext\n```\n+--------+-------+\n| A      | B     |\n+--------+-------+\n```'
    assert detect_chart_type(table_block) == "ascii"

    # End-to-end: hybrid payload with noisy wrappers renders mermaid blocks, not code
    noisy_hybrid = """```json
{
  "title": "[brain] Psychology Overview",
  "explanation": "[brain] Study of mind and behavior.",
  "explanation_keywords": ["brain"],
  "sections": [
    {
      "title": "[branch] Major Branches",
      "content": "[clinical] Clinical assesses disorders. [cognitive] Cognitive studies memory.",
      "bullets": []
    }
  ]
}
```
=== CHART SECTION 1 ===
Code snippet
```mermaid
mindmap
  root((Branches))
    Clinical
```
=== CHART SECTION 1.1 ===
Code snippet
```mermaid
flowchart LR
  Core --> Disc
```
"""
    parsed = parse_hybrid_to_visual_data(noisy_hybrid)
    sec = parsed["sections"][0]
    assert sec["chart_type"] == "mermaid", f"Section chart misdetected as {sec['chart_type']}"
    assert "Code snippet" not in sec["ascii_box"]
    assert sec["sentences"][0]["chart_type"] == "mermaid", (
        f"Sentence chart misdetected as {sec['sentences'][0]['chart_type']}"
    )


def test_chart_pipeline_edge_cases_comprehensive():
    """Comprehensive bug-hunt across the whole chart pipeline: detection, fence/noise
    wrappers, Mermaid normalization, SVG sanitization, ASCII preservation, prompt
    hygiene, and zoom UI markup in rendered HTML."""
    from src.app import (
        detect_chart_type, clean_chart_block, normalize_mermaid, sanitize_svg_markup,
        parse_hybrid_to_visual_data,
    )

    # ── 1. Fence & language-tag variants ──────────────────────────────
    assert detect_chart_type("```mermaid\nflowchart LR\n A-->B\n```") == "mermaid"
    assert detect_chart_type("```mermaid.md\nflowchart LR\n A-->B\n```") == "mermaid"
    assert detect_chart_type("```\nflowchart LR\n A-->B\n```") == "mermaid"       # unlabeled fence
    assert detect_chart_type("~~~mermaid\npie title T\n```x\n~~~") == "mermaid"   # tilde fence
    assert detect_chart_type("````mermaid\nflowchart LR\n A-->B\n````") == "mermaid"  # 4-backtick
    assert detect_chart_type("  ```mermaid\n  flowchart LR\n   A-->B\n  ```") == "mermaid"  # indented
    assert detect_chart_type("```text\n```mermaid\nflowchart LR\n A-->B\n```\n```") == "mermaid"  # double wrap

    # ── 2. Noise-line & comment variants (chat-UI copy artifacts) ─────
    for noise in ("Code snippet", "Plaintext", "Code", "Snippet", "Diagram", "Chart",
                  "Output", "Result", "Drawing", "Graphics", "Visual", "ASCII", "Mermaid", "SVG"):
        block = f"{noise}\nflowchart LR\n A-->B"
        assert detect_chart_type(block) == "mermaid", f"noise line '{noise}' broke detection"
    assert detect_chart_type("%% mermaid comment\nflowchart LR\n A-->B") == "mermaid"
    assert detect_chart_type("\n\n  \nflowchart LR\n A-->B") == "mermaid"
    assert detect_chart_type("===\n---\nflowchart TD\n A-->B") == "mermaid"  # decorative separators

    # ── 3. Mermaid keyword coverage (incl. within first 4 lines) ──────
    assert detect_chart_type("Overview\nflowchart LR\n A-->B") == "mermaid"       # kw on line 2
    assert detect_chart_type("T1\nT2\nT3\nmindmap\n root((x))") == "mermaid"      # kw on line 4
    assert detect_chart_type("T1\nT2\nT3\nT4\nT5\nflowchart LR\n A-->B") == "ascii"  # kw beyond scan window
    assert detect_chart_type("sequenceDiagram\n A->>B: hi") == "mermaid"
    assert detect_chart_type("stateDiagram-v2\n [*] --> S") == "mermaid"
    assert detect_chart_type("quadrantChart\n a: [1,2]") == "mermaid"

    # ── 4. SVG detection incl. case-insensitivity & noise ─────────────
    assert detect_chart_type("<svg viewBox='0 0 10 10'></svg>") == "svg"
    assert detect_chart_type("<SVG viewBox='0 0 10 10'></SVG>") == "svg"          # uppercase
    assert detect_chart_type("<?xml version='1.0'?><svg></svg>") == "svg"
    assert detect_chart_type("Code snippet\n```svg\n<svg viewBox='0 0 10 10'></svg>\n```") == "svg"

    # ── 5. ASCII preservation (never misrouted to mermaid/svg) ────────
    ascii_blocks = [
        "Plaintext\n+--+\n| a |\n+--+",
        "```\n+----+\n| bt |\n+----+",
        "Box diagram:\n+------+\n| data |\n+------+",
        "   flow of data shown in ascii",
        "The pie chart in text: 50/50 split of ascii rows",
    ]
    for block in ascii_blocks:
        assert detect_chart_type(block) == "ascii", f"ASCII misrouted: {block!r}"

    # ── 6. Degenerate inputs ───────────────────────────────────────────
    assert clean_chart_block("") == ("", "ascii")
    assert detect_chart_type("   \n  ") == "ascii"
    assert detect_chart_type("```mermaid\n```") == "ascii"  # fence with no content
    c_empty, t_empty = clean_chart_block("```")
    assert t_empty == "ascii"

    # ── 7. Mermaid normalization: fence residue, entities, layout ─────
    c1, t1 = clean_chart_block("Code snippet\n```\ngraph TD A-->B\n```")
    assert t1 == "mermaid" and c1.startswith("graph TD\n") and "A-->B" in c1
    c2 = normalize_mermaid("flowchart LR\n A[Rock &amp; Roll] --> B")
    assert "&amp;" not in c2 and "Rock & Roll" in c2
    c3 = normalize_mermaid("flowchart LR\n A --> B\n   \n  C --> D  ")
    assert "   \n" not in c3 and not c3.splitlines()[-1].endswith(" ")

    # ── 8. SVG sanitization hardening ──────────────────────────────────
    dirty = (
        "<svg viewBox='0 0 10 10' onload='hack()'>"
        "<script>alert(1)</script>"
        "<a xlink:href='javascript:evil()'>x</a>"
        "<foreignObject><body>hi</body></foreignObject>"
        "<iframe src='https://evil.example'></iframe>"
        "</svg>"
    )
    s = sanitize_svg_markup(dirty)
    low = s.lower()
    assert "onload" not in low and "<script" not in low
    assert "javascript:" not in low and "<foreignobject" not in low
    assert "<iframe" not in low and "evil.example" not in low
    assert s.startswith("<svg")

    # ── 9. Legacy IDEA SECTION markers still parse as charts ──────────
    legacy = """```json
{
  "title": "[x] Legacy",
  "explanation": "[x] legacy idea markers.",
  "explanation_keywords": ["x"],
  "sections": [{"title": "[x] A", "content": "[x] One idea only.", "bullets": []}]
}
```
=== IDEA SECTION 1 ===
```text
+----------+
| LEGACY   |
+----------+
```"""
    parsed = parse_hybrid_to_visual_data(legacy)
    assert parsed["sections"][0]["chart_type"] == "ascii"
    assert "LEGACY" in parsed["sections"][0]["ascii_box"]

    # ── 10. Rendered HTML contains zoom UI (label + controls) ─────────
    from fastapi.testclient import TestClient
    from src.app import app
    client = TestClient(app)
    zoom_payload = """```json
{
  "title": "[x] Zoom UI",
  "explanation": "[x] zoom ui check.",
  "explanation_keywords": ["x"],
  "sections": [{"title": "[x] C", "content": "[x] Chart content here.", "bullets": []}]
}
```
=== CHART SECTION 1 ===
Code snippet
```mermaid
flowchart LR
 A --> B
```"""
    r_html = client.post("/render-magic", data={"data": zoom_payload, "language": "english"})
    assert r_html.status_code == 200
    assert 'class="mermaid-zoom-label"' in r_html.text and "100%" in r_html.text
    assert 'data-zoom="in"' in r_html.text and 'data-zoom="reset"' in r_html.text
    # Noise line must not leak into the rendered mermaid div
    assert "Code snippet" not in r_html.text

    # ── 11. Prompt hygiene rule actively forbids chat-UI artifacts ────
    for endpoint in ("/magic-prompt/unified", "/magic-prompt/graphics-only", "/magic-prompt/map"):
        pr = client.post(endpoint, json={"text": "sample"})
        assert pr.status_code == 200
        p = pr.json()["prompt"]
        assert "CLEAN BLOCK OUTPUT" in p, f"{endpoint} missing clean-block hygiene rule"
        assert "Code snippet" in p, f"{endpoint} hygiene rule should name the artifact"


def test_always_png_strict_mode_and_code_card_fallback(monkeypatch):
    """Always-PNG mode: missing Chromium yields a clear actionable error (strict),
    and an individually invalid chart still renders as a code-card PNG."""
    import importlib

    from src.app import app

    cr = importlib.import_module("chart_renderer")
    client = TestClient(app)

    minimal_hybrid = """```json
{
  "title": "[x] Strict PNG",
  "explanation": "[x] strict png check.",
  "explanation_keywords": ["x"],
  "sections": [{"title": "[x] A", "content": "[x] Chart content.", "bullets": []}]
}
```
=== CHART SECTION 1 ===
```mermaid
flowchart LR
 A --> B
```"""

    cr.clear_png_cache()
    # Strict: no Chromium available → clear 503 with install instructions
    monkeypatch.setattr(cr, "find_chromium_executable", lambda: None)
    r = client.post("/render-magic", data={"data": minimal_hybrid, "language": "english"})
    assert r.status_code == 503
    assert "Chromium" in r.json()["error"]
    assert "playwright install" in r.json()["error"]

    r_md = client.post("/export-md", data={"text": minimal_hybrid})
    assert r_md.status_code == 400
    assert "Chromium" in r_md.json()["error"]

    # Restore Chromium availability before the rendering checks
    monkeypatch.undo()

    # Invalid Mermaid syntax still becomes a PNG (code-card fallback), never a failure
    bad_mermaid_hybrid = minimal_hybrid.replace("flowchart LR\n A --> B", "flowchart LR\n A --> [[[[broken")
    r_ok = client.post("/render-magic", data={"data": bad_mermaid_hybrid, "language": "english"})
    assert r_ok.status_code == 200
    assert 'class="mermaid chart-img"' in r_ok.text
    uris = re.findall(r"data:image/png;base64,([A-Za-z0-9+/=]+)", r_ok.text)
    assert len(uris) >= 1
    assert base64.b64decode(uris[0]).startswith(b"\x89PNG")

    # Proportional sizing: a dense diagram with many elements renders noticeably bigger than a tiny 2-node one
    import asyncio
    cr.clear_png_cache()
    small_chart = "flowchart LR\n  A --> B"
    large_chart = (
        "flowchart LR\n"
        "  N1[Client] --> N2[CDN] --> N3[Gateway] --> N4[Auth] --> N5[Router]\n"
        "  N5 --> N6[Billing] --> N7[Ledger]\n"
        "  N5 --> N8[Orders] --> N9[Inventory] --> N10[Shipping]\n"
        "  N7 --> N11[Analytics] --> N12[Warehouse]\n"
    )
    sized = asyncio.run(
        cr.render_charts_to_data_uris(
            [
                {"id": "small", "chart_type": "mermaid", "content": small_chart},
                {"id": "large", "chart_type": "mermaid", "content": large_chart},
            ],
            scale=2.0,
        )
    )
    def png_dims(data_uri: str):
        raw = base64.b64decode(data_uri.split(",", 1)[1])
        return int.from_bytes(raw[16:20], "big"), int.from_bytes(raw[20:24], "big")

    sw, sh = png_dims(sized["small"])
    lw, lh = png_dims(sized["large"])
    assert lw * lh > sw * sh * 2, f"Dense chart ({lw}x{lh}) should be proportionally much larger than small ({sw}x{sh})"


def test_auto_default_chart_mode_across_prompt_endpoints():
    """Verify Auto (AI-decides) is default across unified, graphics-only, and map prompts, and UI."""
    from fastapi.testclient import TestClient
    from src.app import app

    client = TestClient(app)

    # Homepage has Auto pills active by default (chart format AND style)
    home = client.get("/")
    assert home.status_code == 200
    assert 'class="format-option active" data-value="auto"' in home.text

    # Default chart_format="auto" on all three magic-prompt endpoints
    for endpoint in ("/magic-prompt/unified", "/magic-prompt/graphics-only", "/magic-prompt/map"):
        resp = client.post(endpoint, json={"text": "Distributed databases replicate logs across nodes."})
        assert resp.status_code == 200, f"{endpoint} failed: {resp.status_code}"
        prompt = resp.json()["prompt"]
        assert "MANDATORY SECTION VISUAL" in prompt
        assert "Mermaid" in prompt and "SVG" in prompt and "ASCII" in prompt
        assert "SENTENCE-LEVEL MIXED VISUALS" in prompt
        assert ".Y ===" in prompt

    # Default style="auto" on unified & map: full 13-style catalog with per-section hints
    for endpoint in ("/magic-prompt/unified", "/magic-prompt/map"):
        resp = client.post(endpoint, json={"text": "Distributed databases replicate logs across nodes."})
        prompt = resp.json()["prompt"]
        assert "AUTO (SMART PER-SECTION NARRATIVE STYLE SELECTION)" in prompt
        assert "STYLE TRANSPARENCY" in prompt and "AUTO STYLE MIX" in prompt
        for expected_style in ("VISUAL", "TYPOGRAPHY", "LAYOUT", "FRAME", "SCENE", "SYMBOLIC",
                               "EMOTIVE", "SEMANTIC", "NARRATIVE", "Q&A", "DYNAMIC", "HYBRID", "MULTIMODAL"):
            assert expected_style in prompt, f"{endpoint} missing style {expected_style} in auto catalog"

    # Explicit style overrides still work on unified
    r_narr = client.post("/magic-prompt/unified", json={"text": "Test", "style": "narrative"})
    assert "STYLE: NARRATIVE" in r_narr.json()["prompt"]
    assert "AUTO STYLE MIX" not in r_narr.json()["prompt"]
    r_mm = client.post("/magic-prompt/unified", json={"text": "Test", "style": "multimodal"})
    assert "MULTIMODAL PEDAGOGICAL MAPPING" in r_mm.json()["prompt"]

    # Manual chart_format overrides still work
    r_ascii = client.post("/magic-prompt/unified", json={"text": "Test", "chart_format": "ascii"})
    assert "RULES FOR THE ASCII ART" in r_ascii.json()["prompt"]
    r_svg = client.post("/magic-prompt/graphics-only", json={"text": "Test", "chart_format": "svg"})
    assert "SVG" in r_svg.json()["prompt"]


def test_mixed_section_and_sentence_charts_render_and_sanitize():
    """Verify mixed Mermaid, SVG, and ASCII work at both section (X) and sentence (X.Y) levels."""
    from fastapi.testclient import TestClient
    from src.app import app, parse_hybrid_to_visual_data

    hybrid_mixed = """```json
{
  "title": "[rocket] Mixed Visuals Demo",
  "explanation": "[vision] Demonstrating per-section and per-sentence mixed charts.",
  "explanation_keywords": ["rocket", "server", "shield"],
  "sections": [
    {
      "title": "[server] Pipeline Flow",
      "content": "[rocket] Requests enter the gateway first. [shield] Tokens are validated immediately. [database] State is persisted safely.",
      "bullets": ["Fast path"]
    },
    {
      "title": "[chart] Latency Comparison",
      "content": "[bolt] Cached lookups take 2ms. [clock] Cold queries take 45ms.",
      "bullets": []
    }
  ]
}
```

=== CHART SECTION 1 ===
```mermaid
flowchart LR
  Client --> Gateway --> Auth --> DB
```

=== CHART SECTION 1.1 ===
```mermaid
flowchart LR
  Req[Request] --> GW[Gateway]
```

=== CHART SECTION 1.2 ===
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 220 60" width="220" height="60" onclick="alert(1)">
  <script>alert('xss')</script>
  <rect x="4" y="4" width="212" height="52" rx="8" fill="#eff6ff" stroke="#2563eb"/>
  <text x="110" y="36" text-anchor="middle" font-size="14" fill="#1e3a8a">JWT Verified</text>
</svg>
```

=== CHART SECTION 1.3 ===
```text
+--------+     +----------+
| Memory | --> | Disk WAL |
+--------+     +----------+
```

=== CHART SECTION 2 ===
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 90" width="320" height="90">
  <rect x="10" y="15" width="40" height="22" rx="4" fill="#10b981"/>
  <text x="60" y="31" font-size="13" fill="#0f172a">Cache: 2ms</text>
  <rect x="10" y="50" width="200" height="22" rx="4" fill="#f59e0b"/>
  <text x="218" y="66" font-size="13" fill="#0f172a">Cold: 45ms</text>
</svg>
```
"""

    parsed = parse_hybrid_to_visual_data(hybrid_mixed)
    assert len(parsed["sections"]) == 2
    s1 = parsed["sections"][0]
    s2 = parsed["sections"][1]

    assert s1["chart_type"] == "mermaid"
    assert s2["chart_type"] == "svg"

    # Sentence-level mixed types in section 1
    assert s1["sentences"][0]["chart_type"] == "mermaid"
    assert "flowchart LR" in s1["sentences"][0]["ascii"]
    assert s1["sentences"][1]["chart_type"] == "svg"
    assert "<svg" in s1["sentences"][1]["ascii"]
    assert "<script" not in s1["sentences"][1]["ascii"].lower()
    assert "onclick=" not in s1["sentences"][1]["ascii"].lower()
    assert s1["sentences"][2]["chart_type"] == "ascii"
    assert "Disk WAL" in s1["sentences"][2]["ascii"]

    # Render HTML via /render-magic — Always-PNG: every chart is an embedded PNG
    client = TestClient(app)
    r_html = client.post("/render-magic", data={"data": hybrid_mixed, "language": "english"})
    assert r_html.status_code == 200
    assert 'class="mermaid chart-img"' in r_html.text          # section-level chart card
    assert 'class="chart-img sentence-chart"' in r_html.text   # sentence-level charts (mixed types)
    assert "mermaid-zoom-label" in r_html.text                 # zoom UI on chart cards
    assert "<script>alert('xss')</script>" not in r_html.text  # sanitized before rasterizing
    # All sentence charts + section chart are base64 PNGs with valid headers
    uris = re.findall(r"data:image/png;base64,([A-Za-z0-9+/=]+)", r_html.text)
    assert len(uris) >= 4, f"Expected >=4 embedded PNGs (1 section + 3 sentence), got {len(uris)}"
    for uri in uris:
        raw_png = base64.b64decode(uri)
        assert raw_png.startswith(b"\x89PNG\r\n\x1a\n") and len(raw_png) > 200
    # Content-sized proportional scaling: decode IHDR dimensions of the section chart
    first_png = base64.b64decode(uris[0])
    png_w = int.from_bytes(first_png[16:20], "big")
    png_h = int.from_bytes(first_png[20:24], "big")
    assert png_w >= 100 and png_h >= 60, f"Chart PNG suspiciously small: {png_w}x{png_h}"
    # 2x DPR: rendered width is at least twice the viewBox width of the mermaid flowchart
    assert png_w >= 2 * 100, f"Expected 2x-DPI rendering, width={png_w}"

    # Export Markdown folder ZIP with static PNG images for banner + all mixed charts
    r_zip = client.post("/export-md", data={"text": hybrid_mixed})
    assert r_zip.status_code == 200
    assert r_zip.headers["content-type"] == "application/zip"

    with zipfile.ZipFile(io.BytesIO(r_zip.content)) as zf:
        names = zf.namelist()
        # Every entry lives inside a single named top-level folder
        top_dirs = {n.split("/", 1)[0] for n in names if "/" in n}
        assert len(top_dirs) == 1, f"Expected single root folder in ZIP, got {names}"
        root_folder = next(iter(top_dirs))

        md_files = [n for n in names if n.endswith(".md")]
        assert md_files == [f"{root_folder}/{root_folder}.md"]
        md_body = zf.read(md_files[0]).decode("utf-8")

        # Verify static PNG images were rendered for banner, section charts, and sentence charts
        expected_pngs = [
            f"{root_folder}/assets/title_banner.png",
            f"{root_folder}/assets/sec_1_chart.png",
            f"{root_folder}/assets/sec_1_sent_1_chart.png",
            f"{root_folder}/assets/sec_1_sent_2_chart.png",
            f"{root_folder}/assets/sec_1_sent_3_chart.png",
            f"{root_folder}/assets/sec_2_chart.png",
        ]
        for png_entry in expected_pngs:
            assert png_entry in names, f"Missing rendered PNG in ZIP: {png_entry} (got {names})"
            raw_png = zf.read(png_entry)
            assert raw_png.startswith(b"\x89PNG\r\n\x1a\n"), f"Invalid PNG header for {png_entry}"
            assert len(raw_png) > 200, f"Suspiciously small PNG: {png_entry}"

            rel_ref = png_entry[len(root_folder) + 1 :]
            assert f"]({rel_ref})" in md_body, f"Markdown missing link to {rel_ref}"

        # No raw broken SVG code block or raw mermaid fence leaked when all rendered cleanly
        assert "```mermaid" not in md_body
        assert "```xml" not in md_body

