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
import json
import os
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
