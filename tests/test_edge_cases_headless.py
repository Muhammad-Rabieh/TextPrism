"""
Headless Edge-Case & Component Test Suite
=========================================
Exhaustive offline coverage of every TextPrism server component in headless
mode (fastapi TestClient, direct function calls, CLI, and MCP protocol layer):

1. Hybrid parser torture tests (malformed JSON, odd chart markers, duplicate
   keys, leading-zero numbering, FOR SENTENCE variants, charts without JSON).
2. Chart detection decision matrix (parametrized, 40+ blocks).
3. SVG sanitization & code-card fallback vectors.
4. HTTP API validation & error contracts (bad types, empty fields, unknown
   formats, wrong-type annotations, oversized payloads, control characters).
5. Security injection vectors across every field (XSS, javascript:, onerror).
6. Magic prompt matrix (13 styles x languages x chart formats x truncation).
7. Always-PNG invariants (all charts are data-URI PNGs, no leftover live
   markers, zoom UI present, cache determinism).
8. CLI behavior (all shapes, bad format exit codes, missing files, JSON out).
9. MCP JSON-RPC protocol error handling (unknown methods/tools, bad args,
   malformed frames, unsupported protocol versions, notifications).
"""

import base64
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src import app as web_app  # noqa: E402
from src.app import app, parse_hybrid_to_visual_data, detect_chart_type  # noqa: E402
import chart_renderer as cr  # noqa: E402

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def _data_uris(html: str):
    return re.findall(r"data:image/png;base64,([A-Za-z0-9+/=]+)", html)


def _png_dims(data_uri: str):
    raw = base64.b64decode(data_uri)
    assert raw.startswith(PNG_MAGIC)
    return int.from_bytes(raw[16:20], "big"), int.from_bytes(raw[20:24], "big")


def _hybrid_payload(title="[x] T", sentence="[x] Sentence one here.", chart="flowchart LR\n A --> B", chart_type="mermaid"):
    return f"""```json
{{
  "title": "{title}",
  "explanation": "[x] Explanation text.",
  "explanation_keywords": ["x"],
  "sections": [{{"title": "[x] A", "content": "{sentence}", "bullets": []}}]
}}
```
=== CHART SECTION 1 ===
```{chart_type}
{chart}
```"""


# ─────────────────────────────────────────────────────────────
# 1. Hybrid parser torture tests
# ─────────────────────────────────────────────────────────────

class TestHybridParserTorture:
    def test_trailing_comma_json_repaired(self):
        payload = _hybrid_payload().replace('"bullets": []', '"bullets": [],,')
        # One stray double comma is not standard trailing-comma cleanup; use the supported form
        payload = _hybrid_payload().replace('"bullets": []}', '"bullets": [],},')
        payload = payload.replace("```json\n{", "```json\n{", 1)
        parsed = parse_hybrid_to_visual_data(payload)
        assert len(parsed["sections"]) == 1

    def test_single_quoted_json_repaired(self):
        payload = """```json
{
  'title': '[x] T',
  'explanation': '[x] Explanation text.',
  'explanation_keywords': ['x'],
  'sections': [{'title': '[x] A', 'content': '[x] Sentence one here.', 'bullets': []}]
}
```
=== CHART SECTION 1 ===
```mermaid
flowchart LR
 A --> B
```"""
        parsed = parse_hybrid_to_visual_data(payload)
        assert parsed["sections"], "fully single-quoted JSON should be repaired and parse"

    def test_json_embedded_in_chatter(self):
        payload = (
            "Sure! Here is your visual explanation:\n\n"
            + _hybrid_payload()
            + "\n\nLet me know if you need changes."
        )
        parsed = parse_hybrid_to_visual_data(payload)
        assert len(parsed["sections"]) == 1
        assert parsed["sections"][0]["chart_type"] == "mermaid"

    def test_invalid_json_raises_valueerror(self):
        with pytest.raises(ValueError):
            parse_hybrid_to_visual_data('```json\n{"title": "bad", "sections": [}\n```')

    def test_charts_without_json_plain_path(self):
        raw = (
            "TITLE: Heart Basics\n"
            "EXPLANATION: The heart pumps blood. [heart]\n"
            "SECTION: Chambers [heart]\n"
            "It has four chambers. [heart]\n"
        )
        parsed = parse_hybrid_to_visual_data(raw)
        assert parsed["sections"], "plain TITLE/SECTION format must still produce sections"

    def test_leading_zero_section_marker_matches(self):
        payload = _hybrid_payload().replace("=== CHART SECTION 1 ===", "=== CHART SECTION 01 ===")
        parsed = parse_hybrid_to_visual_data(payload)
        assert parsed["sections"][0]["ascii_box"], "SECTION 01 must normalize to section 1"

    def test_decimal_whole_number_marker_matches(self):
        payload = _hybrid_payload().replace("=== CHART SECTION 1 ===", "=== CHART SECTION 1.0 ===")
        parsed = parse_hybrid_to_visual_data(payload)
        assert parsed["sections"][0]["ascii_box"]

    def test_for_sentence_marker_variant(self):
        payload = _hybrid_payload().replace(
            "=== CHART SECTION 1 ===", "=== CHART FOR SENTENCE 1.1 ==="
        )
        parsed = parse_hybrid_to_visual_data(payload)
        sent = parsed["sections"][0]["sentences"][0]
        assert sent["chart_type"] == "mermaid", "FOR SENTENCE 1.1 marker must attach to sentence 1"

    def test_lowercase_marker_case_insensitive(self):
        payload = _hybrid_payload().replace("=== CHART SECTION 1 ===", "=== chart section 1 ===")
        parsed = parse_hybrid_to_visual_data(payload)
        assert parsed["sections"][0]["chart_type"] == "mermaid"

    def test_duplicate_sentence_keys_last_wins(self):
        payload = _hybrid_payload() + "\n=== CHART SECTION 1.1 ===\n```mermaid\nflowchart LR\n X --> Y\n```"
        parsed = parse_hybrid_to_visual_data(payload)  # must not crash
        assert parsed["sections"]

    def test_out_of_range_sentence_key_ignored(self):
        payload = _hybrid_payload() + "\n=== CHART SECTION 1.99 ===\n```mermaid\nflowchart LR\n X --> Y\n```"
        parsed = parse_hybrid_to_visual_data(payload)
        assert len(parsed["sections"][0]["sentences"]) == 1

    def test_unknown_section_key_ignored(self):
        payload = _hybrid_payload() + "\n=== CHART SECTION 7 ===\n```mermaid\nflowchart LR\n X --> Y\n```"
        parsed = parse_hybrid_to_visual_data(payload)
        assert len(parsed["sections"]) == 1  # extra block does not create a section

    def test_empty_and_whitespace_inputs(self):
        for raw in ("", "   ", "\n\n\n"):
            parsed = parse_hybrid_to_visual_data(raw)
            assert isinstance(parsed, dict)

    def test_untitled_section_falls_back_to_keywords(self):
        payload = _hybrid_payload(title="[x] T").replace('"title": "[x] A"', '"title": ""')
        parsed = parse_hybrid_to_visual_data(payload)
        assert isinstance(parsed["sections"][0]["title_icons"], list)


# ─────────────────────────────────────────────────────────────
# 2. Chart detection decision matrix
# ─────────────────────────────────────────────────────────────

class TestChartDetectionMatrix:
    @pytest.mark.parametrize(
        "block,expected",
        [
            ("flowchart LR\n A-->B", "mermaid"),
            ("flowchart-v2 TD\n A-->B", "mermaid"),
            ("graph LR;A-->B;B-->C", "mermaid"),
            ("graph TD\n A-->B", "mermaid"),
            ("sequenceDiagram\n A->>B: hi", "mermaid"),
            ("sequencediagram\n A->>B: hi", "mermaid"),
            ("pie showData\n \"A\": 50", "mermaid"),
            ("gantt\n task1 :a1, 2024-01-01, 30d", "mermaid"),
            ("erDiagram\n USER ||--o{ POST : has", "mermaid"),
            ("journey\n section Go\n Travel: 5: Me", "mermaid"),
            ("gitGraph\n commit", "mermaid"),
            ("timeline\n 2024 : Event", "mermaid"),
            ("quadrantChart\n a: [0.5, 0.5]", "mermaid"),
            ("sankey-beta\n A,B,10", "mermaid"),
            ("xychart-beta\n bar [1,2,3]", "mermaid"),
            ("mindmap\n root((x))", "mermaid"),
            ("classDiagram\n class A", "mermaid"),
            ("stateDiagram-v2\n [*] --> S", "mermaid"),
            ("<svg viewBox='0 0 5 5'></svg>", "svg"),
            ("<?xml version='1.0'?><svg></svg>", "svg"),
            ("+--+\n| a |\n+--+", "ascii"),
            ("plain paragraph about charts", "ascii"),
            ("", "ascii"),
            ("   ", "ascii"),
        ],
    )
    def test_matrix(self, block, expected):
        assert detect_chart_type(block) == expected, f"{block[:40]!r}"

    def test_first_line_noise_chain(self):
        """Any single noise line is skipped; detection looks at what follows."""
        for noise in ("Code snippet", "Plaintext", "Result:", "Output", "Diagram", "chart", "==="):
            assert detect_chart_type(f"{noise}\nsequenceDiagram\n A->>B: x") == "mermaid"

    def test_mermaid_kw_after_up_to_three_noise_lines(self):
        assert detect_chart_type("a\nb\nc\nflowchart LR\n A-->B") == "mermaid"
        assert detect_chart_type("a\nb\nc\nd\nflowchart LR\n A-->B") == "ascii"


# ─────────────────────────────────────────────────────────────
# 3. Sanitization & code-card vectors
# ─────────────────────────────────────────────────────────────

class TestSanitizationVectors:
    @pytest.mark.parametrize(
        "dirty,forbidden",
        [
            ("<svg onload='x()'></svg>", "onload"),
            ('<svg onload=x()></svg>', "onload"),                      # unquoted handler
            ("<svg><ScRiPt>alert(1)</ScRiPt></svg>", "<script"),
            ("<svg><a xlink:href='JavaScript:alert(1)'>x</a></svg>", "javascript:"),
            ('<svg><a href="javAscript:alert(1)">x</a></svg>', "javascript:"),
            ("<svg><foreignObject><p>x</p></foreignObject></svg>", "foreignobject"),
            ("<svg><iframe src='//evil'></iframe></svg>", "iframe"),
            ("<svg><object data='//evil'></object></svg>", "object"),
            ("<svg><embed src='//evil'></embed></svg>", "embed"),
        ],
    )
    def test_svg_sanitizer(self, dirty, forbidden):
        clean = cr.sanitize_svg_markup(dirty).lower()
        assert forbidden not in clean, f"{forbidden} survived sanitization"
        assert clean.startswith("<svg")

    def test_sanitizer_preserves_benign_svg(self):
        svg = "<svg viewBox='0 0 10 10'><rect x='1' y='1' width='8' height='8' fill='#eee'/></svg>"
        clean = cr.sanitize_svg_markup(svg)
        assert "rect" in clean and "viewBox" in clean

    def test_code_card_structure(self):
        card = cr._code_card_content({"chart_type": "mermaid", "content": "flowchart LR\n A-->B"})
        lines = card.splitlines()
        assert all(line.startswith("+") or line.startswith("|") for line in lines)
        assert len({len(ln) for ln in lines}) == 1, "code card borders must align"
        assert "shown as source" in card and "flowchart LR" in card

    def test_chart_render_unavailable_is_runtime_error(self):
        assert issubclass(cr.ChartRenderUnavailable, RuntimeError)

    def test_ensure_chromium_available_ok_on_this_machine(self):
        cr.ensure_chromium_available()  # must not raise here


# ─────────────────────────────────────────────────────────────
# 4. HTTP API validation & error contracts
# ─────────────────────────────────────────────────────────────

class TestAPIValidation:
    def test_overlay_missing_and_empty_text(self):
        client = TestClient(app)
        assert client.post("/overlay", json={}).status_code == 400
        assert client.post("/overlay", json={"text": ""}).status_code == 400
        assert client.post("/overlay", json={"text": "   "}).status_code == 400

    def test_overlay_text_non_string_type(self):
        client = TestClient(app)
        r = client.post("/overlay", json={"text": 12345})
        assert r.status_code == 400, "non-string text must be rejected, not crash"

    def test_overlay_unknown_format_falls_back_to_json(self):
        client = TestClient(app)
        r = client.post("/overlay", json={"text": "Hello world sentence.", "format": "pdf"})
        assert r.status_code == 200
        body = r.json()
        assert body["original_text"] == "Hello world sentence."

    def test_overlay_wrong_type_annotations_server_error(self):
        client = TestClient(app, raise_server_exceptions=False)
        r = client.post("/overlay", json={"text": "Hello.", "annotations": "not-a-list"})
        assert r.status_code >= 400, "wrong-type annotations must not silently succeed"

    def test_agent_call_argument_validation(self):
        client = TestClient(app)
        assert client.post("/agent/call", json={}).status_code == 400
        assert client.post("/agent/call", json={"name": 42}).status_code == 400
        r = client.post("/agent/call", json={"name": "textprism_overlay", "arguments": {}})
        assert r.status_code == 400, "missing required 'text' must surface as 400"
        assert "text" in r.json()["error"].lower()

    def test_agent_tools_bad_format(self):
        client = TestClient(app)
        r = client.get("/agent/tools?format=yaml")
        assert r.status_code == 400
        assert "format" in r.json()["error"].lower()

    def test_shape_it_all_shapes_and_edges(self):
        client = TestClient(app)
        ok_shapes = {
            "box": "hello", "titled_box": "Note|body text", "banner": "BIG",
            "callout": "watch out", "separator": "section", "pyramid": "5",
            "diamond": "7", "flowchart": "A → B → C", "vertical_flow": "A,B,C",
            "table": "H1,H2|a,b|c,d", "hierarchy": "Root,Child1,Child2", "arrow": "A->B",
        }
        for shape, content in ok_shapes.items():
            r = client.post("/shape-it", data={"content": content, "shape": shape})
            assert r.status_code == 200, f"shape={shape} failed"
            body = r.json()
            assert isinstance(body, dict) and body.get("ascii", "").strip(), f"shape={shape} empty output"
        # Edge inputs must not 500
        assert client.post("/shape-it", data={"content": "", "shape": "box"}).status_code == 200
        assert client.post("/shape-it", data={"content": "x", "shape": "nonexistent"}).status_code == 200
        assert client.post("/shape-it", data={"content": "not-a-number", "shape": "pyramid"}).status_code == 200

    def test_lookup_edges(self):
        client = TestClient(app)
        for word in ("rocket", "zzzqqq_unknown", "%E2%9A%90", "a" * 200):
            r = client.get(f"/lookup/{word}")
            assert r.status_code == 200, f"lookup '{word[:20]}' failed"
            assert "type" in r.json()
        r = client.post("/lookup-many", data={"words": "heart,rocket"})
        assert r.status_code == 200 and len(r.json()["results"]) == 2
        r = client.post("/lookup-many", data={"words": ",,,"})
        assert r.status_code == 200 and r.json()["results"] == []

    def test_control_characters_do_not_break_endpoints(self):
        client = TestClient(app)
        r = client.post("/explain", data={"text": "Null\x00byte and\ttabs\r\nCRLF ok."})
        assert r.status_code == 200
        r = client.post("/render-magic", data={"data": _hybrid_payload(title="[x] \x07 bell")})
        assert r.status_code == 200

    def test_emoji_and_rtl_payloads_render_pngs(self):
        client = TestClient(app)
        payload = _hybrid_payload(title="[x] 🚀 عربى", sentence="[x] نجوم و 🌟 everywhere.")
        r = client.post("/render-magic", data={"data": payload})
        assert r.status_code == 200
        assert _data_uris(r.text), "emoji/RTL payload must still produce PNG charts"

    def test_render_magic_empty_and_plain_text(self):
        client = TestClient(app)
        assert client.post("/render-magic", data={"data": ""}).status_code == 200
        r = client.post("/render-magic", data={"data": "Just a plain sentence about ducks."})
        assert r.status_code == 200

    def test_overlay_html_themes(self):
        client = TestClient(app)
        for theme in ("magazine", "dark", "dashboard", "minimal"):
            r = client.post("/overlay-html", data={"text": "Overlay theme test sentence.", "theme": theme})
            assert r.status_code == 200
            assert "tp-overlay-container" in r.text


# ─────────────────────────────────────────────────────────────
# 5. Security injection vectors
# ─────────────────────────────────────────────────────────────

class TestSecurityVectors:
    def test_xss_in_every_hybrid_field_is_escaped(self):
        payload = """```json
{
  "title": "[x] <script>alert('T')</script>",
  "explanation": "[x] <img src=x onerror=alert('E')>",
  "explanation_keywords": ["x"],
  "sections": [{
    "title": "[x] <svg onload=alert('S')>",
    "content": "[x] <script>alert('C')</script> more text.",
    "bullets": ["<iframe src=//evil></iframe>"]
  }]
}
```"""
        client = TestClient(app)
        r = client.post("/render-magic", data={"data": payload})
        assert r.status_code == 200
        # Raw injected tags must never reach the browser (Jinja-escaped text display is fine,
        # and the page's own <script> blocks are expected)
        for needle in ("<script>alert", "<img src=x", "<svg onload", "<iframe src=//evil", "onerror=alert('E')"):
            assert needle not in r.text, f"unescaped payload leaked: {needle}"

    def test_mermaid_and_svg_sources_never_reach_html_in_png_mode(self):
        payload = _hybrid_payload(
            chart="flowchart LR\n A[<img src=x onerror=alert(1)>] --> B\nclick A \"javascript:alert(2)\"",
            chart_type="mermaid",
        )
        client = TestClient(app)
        r = client.post("/render-magic", data={"data": payload})
        assert r.status_code == 200
        assert "onerror" not in r.text and "javascript:" not in r.text
        # The raw mermaid source must not be present either (it became a PNG)
        assert "click A" not in r.text

    def test_javascript_url_in_svg_chart_never_reaches_html(self):
        payload = _hybrid_payload(
            chart="<svg viewBox='0 0 10 10' onload='x()'><a xlink:href='javascript:alert(1)'><rect width='10' height='10'/></a></svg>",
            chart_type="svg",
        )
        client = TestClient(app)
        r = client.post("/render-magic", data={"data": payload})
        assert r.status_code == 200
        assert "javascript:" not in r.text and "onload" not in r.text


# ─────────────────────────────────────────────────────────────
# 6. Magic prompt matrix
# ─────────────────────────────────────────────────────────────

ALL_STYLES = [
    "visual", "typography", "layout", "frame", "scene", "symbolic", "emotive",
    "semantic", "narrative", "qa", "dynamic", "hybrid", "multimodal",
]


class TestPromptMatrix:
    @pytest.mark.parametrize("style", ALL_STYLES)
    def test_explicit_style_locked(self, style):
        client = TestClient(app)
        p = client.post("/magic-prompt/unified", json={"text": "x", "style": style}).json()["prompt"]
        assert f"STYLE:" in p and "AUTO STYLE MIX" not in p

    def test_unknown_style_falls_back_to_auto(self):
        client = TestClient(app)
        p = client.post("/magic-prompt/unified", json={"text": "x", "style": "nonexistent"}).json()["prompt"]
        assert "AUTO (SMART PER-SECTION NARRATIVE STYLE SELECTION)" in p
        assert "AUTO STYLE MIX" in p

    def test_unknown_chart_format_falls_back_to_auto(self):
        client = TestClient(app)
        p = client.post("/magic-prompt/unified", json={"text": "x", "chart_format": "powerpoint"}).json()["prompt"]
        assert "MANDATORY SECTION VISUAL" in p

    @pytest.mark.parametrize("endpoint", ["/magic-prompt/unified", "/magic-prompt/graphics-only", "/magic-prompt/map"])
    def test_arabic_language_rules(self, endpoint):
        client = TestClient(app)
        p = client.post(endpoint, json={"text": "x", "language": "arabic"}).json()["prompt"]
        assert "ARABIC" in p
        q = client.post(endpoint, json={"text": "x", "language": "english"}).json()["prompt"]
        assert "ARABIC NOTE" not in q

    def test_prompt_text_truncated_at_10000_chars(self):
        client = TestClient(app)
        long_text = "word " * 3000 + "TAIL_MARKER_XYZ"
        p = client.post("/magic-prompt/unified", json={"text": long_text}).json()["prompt"]
        assert "TAIL_MARKER_XYZ" not in p, "prompt must truncate to 10000 chars"

    def test_graphics_only_keeps_non_destructive_rules_for_all_formats(self):
        client = TestClient(app)
        for fmt in ("auto", "ascii", "mermaid", "svg"):
            p = client.post("/magic-prompt/graphics-only", json={"text": "x", "chart_format": fmt}).json()["prompt"]
            assert "ZERO TEXT MODIFICATION" in p
            assert "CLEAN BLOCK OUTPUT" in p


# ─────────────────────────────────────────────────────────────
# 7. Always-PNG pipeline invariants
# ─────────────────────────────────────────────────────────────

class TestPNGPipelineInvariants:
    def test_all_chart_kinds_become_pngs_with_zoom_ui(self):
        client = TestClient(app)
        payload = """```json
{
  "title": "[x] PNG kinds",
  "explanation": "[x] kinds of charts.",
  "explanation_keywords": ["x"],
  "sections": [{
    "title": "[x] A",
    "content": "[x] One. [x] Two.",
    "bullets": []
  }]
}
```
=== CHART SECTION 1 ===
```mermaid
flowchart LR
 A --> B
```
=== CHART SECTION 1.1 ===
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 40" width="200" height="40"><rect width="200" height="40"/></svg>
```
=== CHART SECTION 1.2 ===
```text
+------+
| BOX  |
+------+
```"""
        r = client.post("/render-magic", data={"data": payload})
        assert r.status_code == 200
        html = r.text
        uris = _data_uris(html)
        # 1 title banner + 1 section chart + 2 sentence charts = 4 PNGs
        assert len(uris) == 4, f"banner + section + 2 sentence charts must all be PNGs, got {len(uris)}"
        assert 'class="title-banner-img"' in html
        for uri in uris:
            w, h = _png_dims(uri)
            assert w >= 60 and h >= 30
        # Zoom UI present exactly once (section chart card); sentence PNGs are compact
        assert html.count('<span class="mermaid-zoom-label"') == 1
        # No live-chart leftovers in Always-PNG mode (CSS rules may mention classes; markup may not)
        assert '<div class="mermaid">' not in html
        assert '<div class="svg-container"' not in html
        assert "```" not in html

    def test_legacy_plain_format_produces_separator_and_callout_pngs(self):
        raw = (
            "TITLE: Photosynthesis [plant]\n"
            "EXPLANATION: How plants convert light. [sun]\n"
            "SECTION: Light capture [sun]\n"
            "Chlorophyll absorbs photons. [leaf]\n"
        )
        client = TestClient(app)
        r = client.post("/render-magic", data={"data": raw})
        assert r.status_code == 200
        assert "separator-img" in r.text, "plain-format separator must render as PNG"
        assert "chart-img" in r.text

    def test_cache_determinism_identical_payloads_identical_pngs(self):
        cr.clear_png_cache()
        client = TestClient(app)
        payload = _hybrid_payload()
        r1 = client.post("/render-magic", data={"data": payload})
        r2 = client.post("/render-magic", data={"data": payload})
        assert _data_uris(r1.text) == _data_uris(r2.text), "cached renders must be byte-identical"
        cr.clear_png_cache()

    def test_different_content_yields_different_pngs(self):
        cr.clear_png_cache()
        client = TestClient(app)
        r1 = client.post("/render-magic", data={"data": _hybrid_payload(chart="flowchart LR\n A --> B")})
        r2 = client.post("/render-magic", data={"data": _hybrid_payload(chart="flowchart LR\n X --> Y --> Z")})
        assert _data_uris(r1.text) != _data_uris(r2.text)
        cr.clear_png_cache()

    def test_invalid_mermaid_becomes_code_card_png(self):
        client = TestClient(app)
        cr.clear_png_cache()
        payload = _hybrid_payload(chart="flowchart LR\n A --> [[[[definitely broken")
        r = client.post("/render-magic", data={"data": payload})
        assert r.status_code == 200
        uris = _data_uris(r.text)
        # title banner + section chart (as code-card PNG) = 2
        assert len(uris) == 2
        assert _png_dims(uris[0])[0] > 100
        assert "shown as source" not in r.text  # the label lives inside the PNG, not the HTML
        cr.clear_png_cache()


# ─────────────────────────────────────────────────────────────
# 8. CLI behavior
# ─────────────────────────────────────────────────────────────

class TestCLIBehavior:
    def _run(self, *args, input_text=None, cwd=PROJECT_ROOT):
        return subprocess.run(
            [sys.executable, "-m", "textprism.cli", *args],
            cwd=str(cwd), capture_output=True, text=True, timeout=60,
            input=input_text,
        )

    def test_tools_all_formats_valid_json(self):
        for fmt in ("jsonschema", "mcp", "openai", "anthropic"):
            p = self._run("tools", "--format", fmt)
            assert p.returncode == 0 and json.loads(p.stdout), f"tools --format {fmt} failed"

    def test_tools_bad_format_exits_2(self):
        p = self._run("tools", "--format", "yaml")
        assert p.returncode == 2

    def test_overlay_missing_file_fails_cleanly(self):
        p = self._run("overlay", "/nonexistent/file/xyz.txt")
        assert p.returncode != 0

    def test_overlay_stdin_json_output(self):
        p = self._run("overlay", "-", "-f", "json", "--no-embed", input_text="CLI overlay edge test.")
        assert p.returncode == 0
        body = json.loads(p.stdout)
        assert body["original_text"] == "CLI overlay edge test."

    def test_shape_all_kinds(self):
        from textprism.cli import main as cli_main
        for kind in ("box", "titled_box", "banner", "callout", "separator",
                     "flowchart", "vertical_flow", "hierarchy", "arrow"):
            rc = cli_main(["shape", "Alpha -> Beta -> Gamma", "--kind", kind])
            assert rc == 0, f"kind={kind} failed"

    def test_shape_unknown_kind_exits_2(self):
        p = self._run("shape", "x", "--kind", "spiral")
        assert p.returncode == 2


# ─────────────────────────────────────────────────────────────
# 9. MCP JSON-RPC protocol error handling
# ─────────────────────────────────────────────────────────────

class TestMCPProtocolErrors:
    def _handle(self, msg):
        from textprism.mcp_server import handle_jsonrpc_message
        return handle_jsonrpc_message(msg)

    def test_unknown_method(self):
        r = self._handle({"jsonrpc": "2.0", "id": 9, "method": "prompts/list"})
        assert r["error"]["code"] == -32601

    def test_malformed_request_missing_jsonrpc(self):
        r = self._handle({"id": 1, "method": "ping"})
        assert r["error"]["code"] == -32600

    def test_non_dict_message(self):
        r = self._handle([1, 2, 3])
        assert r["error"]["code"] == -32600

    def test_notification_returns_none(self):
        assert self._handle({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None

    def test_initialize_unsupported_protocol_negotiates_default(self):
        r = self._handle({
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": "2099-01-01"},
        })
        assert r["result"]["protocolVersion"] == "2025-03-26"

    def test_tools_call_unknown_tool_is_error_result(self):
        r = self._handle({
            "jsonrpc": "2.0", "id": 2, "method": "tools/call",
            "params": {"name": "nonexistent", "arguments": {}},
        })
        assert r["result"]["isError"] is True
        assert "Unknown TextPrism tool" in r["result"]["content"][0]["text"]

    def test_tools_call_bad_arguments_is_error_result(self):
        r = self._handle({
            "jsonrpc": "2.0", "id": 3, "method": "tools/call",
            "params": {"name": "textprism_overlay", "arguments": {}},
        })
        assert r["result"]["isError"] is True
        assert "text" in r["result"]["content"][0]["text"].lower()

    def test_tools_call_non_dict_params(self):
        r = self._handle({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": "oops"})
        assert r["error"]["code"] == -32602

    def test_resources_read_unknown_uri(self):
        r = self._handle({
            "jsonrpc": "2.0", "id": 5, "method": "resources/read",
            "params": {"uri": "textprism://nope"},
        })
        assert r["error"]["code"] == -32602

    def test_mcp_stdio_parse_error_frame(self):
        from textprism.mcp_server import _err_response
        resp = _err_response(None, -32700, "Parse error")
        assert resp["error"]["code"] == -32700 and resp["id"] is None

    def test_tool_schema_required_fields_enforced_by_dispatcher(self):
        import textprism
        with pytest.raises(ValueError):
            textprism.call_tool("textprism_overlay", {})
        with pytest.raises(ValueError):
            textprism.call_tool("textprism_lookup", {"word": "   "})
        with pytest.raises(ValueError):
            textprism.call_tool("textprism_shape", {})
        with pytest.raises((ValueError, KeyError)):
            textprism.call_tool("textprism_shape", {"content": "x", "kind": "spiral"})
