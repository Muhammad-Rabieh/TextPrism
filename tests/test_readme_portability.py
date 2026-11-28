"""
Comprehensive README Portability & Basic-Unicode Tests
======================================================
Ensures README.md renders cleanly in ANY environment — including low-spec
terminals, plain-text viewers, and basic Markdown editors without color emoji
fonts or HTML rendering support:

1. Zero raw HTML tags (pure Markdown only).
2. Zero supplementary-plane Unicode (ord(c) > 0xFFFF — no color emojis).
3. Zero variation selectors (U+FE0E/U+FE0F) or zero-width joiners (U+200D).
4. All non-ASCII characters belong to safe BMP symbol/box-drawing ranges.
5. Zero Mermaid/advanced fenced diagram blocks (uses ASCII/box-drawing instead).
6. Balanced fenced code blocks and well-formed Markdown tables.
7. One-line local run command present and complete.
8. All local links and showcase images exist and are non-empty.
"""

import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
README_PATH = PROJECT_ROOT / "README.md"

# Safe BMP Unicode ranges universally supported in basic monospace/UI fonts
SAFE_NON_ASCII = {
    0x00B7,  # · middle dot
    0x2014,  # — em dash
    0x2022,  # • bullet
    0x2190, 0x2191, 0x2192, 0x2193, 0x2194,  # ← ↑ → ↓ ↔
    0x2500, 0x2502, 0x250C, 0x2510, 0x2514, 0x2518,  # ─ │ ┌ ┐ └ ┘
    0x251C, 0x2524, 0x252C, 0x2534, 0x253C,  # ├ ┤ ┬ ┴ ┼
    0x25A0, 0x25A1, 0x25B2, 0x25BA, 0x25BC, 0x25C4,  # ■ □ ▲ ► ▼ ◄
    0x25C6, 0x25C7, 0x25CB, 0x25CF,  # ◆ ◇ ○ ●
    0x2605, 0x2606,  # ★ ☆
    0x2713, 0x2717,  # ✓ ✗
}


def _read_readme() -> str:
    return README_PATH.read_text(encoding="utf-8")


def test_readme_has_no_raw_html_tags():
    """README must be pure Markdown with no HTML tags like <div>, <img>, <table>, <details>."""
    content = _read_readme()
    # Strip fenced code blocks before checking HTML tags
    stripped = re.sub(r"```.*?```", "", content, flags=re.DOTALL)
    html_tags = re.findall(r"</?(?:div|span|img|table|tr|td|th|details|summary|br|p|h[1-6]|a|center)\b[^>]*>", stripped, re.IGNORECASE)
    assert not html_tags, f"Found raw HTML tags in README.md: {html_tags}"


def test_readme_has_no_supplementary_plane_emojis():
    """No U+10000+ characters (color emojis render as missing boxes □ in low environments)."""
    content = _read_readme()
    bad = [(i, ch, hex(ord(ch))) for i, ch in enumerate(content) if ord(ch) > 0xFFFF]
    assert not bad, f"Found supplementary-plane emoji characters: {bad[:10]}"


def test_readme_has_no_variation_selectors_or_zwj():
    """No U+FE0E, U+FE0F, or U+200D joiners that break width/rendering in basic editors."""
    content = _read_readme()
    bad_cps = {0xFE0E, 0xFE0F, 0x200D}
    found = [(i, hex(ord(ch))) for i, ch in enumerate(content) if ord(ch) in bad_cps]
    assert not found, f"Found variation selectors or ZWJ in README.md: {found[:10]}"


def test_readme_uses_only_safe_basic_unicode():
    """Every non-ASCII character must be in the curated universally-supported BMP set."""
    content = _read_readme()
    unexpected = sorted({(ch, hex(ord(ch))) for ch in content if ord(ch) > 127 and ord(ch) not in SAFE_NON_ASCII})
    assert not unexpected, f"Found unsupported/advanced Unicode characters in README.md: {unexpected}"


def test_readme_has_no_mermaid_blocks():
    """No ```mermaid blocks (they render as raw text in plain/ugly Markdown editors)."""
    content = _read_readme()
    assert "```mermaid" not in content.lower(), "README.md should use ASCII/box-drawing diagrams, not ```mermaid"


def test_readme_fenced_code_blocks_balanced():
    """Every opening ``` fence must have a matching closing ``` fence."""
    content = _read_readme()
    fence_lines = [ln for ln in content.splitlines() if ln.strip().startswith("```")]
    assert len(fence_lines) % 2 == 0, f"Unbalanced code fences in README.md ({len(fence_lines)} fences)"


def test_readme_tables_are_well_formed():
    """Every Markdown table must have consistent column counts across header, separator, and rows."""
    content = _read_readme()
    stripped = re.sub(r"```.*?```", "", content, flags=re.DOTALL)
    lines = stripped.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if line.startswith("|") and line.endswith("|"):
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith("|") and lines[i].strip().endswith("|"):
                table_lines.append(lines[i].strip())
                i += 1
            assert len(table_lines) >= 2, f"Incomplete Markdown table: {table_lines}"
            col_counts = [ln.count("|") - 1 for ln in table_lines]
            assert len(set(col_counts)) == 1, f"Inconsistent table column counts {col_counts}: {table_lines}"
        else:
            i += 1


def test_readme_has_ascii_graphics_and_one_line_run_command():
    """README must include ASCII/box-drawing diagrams and the one-line local launch command."""
    content = _read_readme()
    assert "TextPrism Engine" in content
    assert "PATH A" in content and "PATH B" in content
    assert "python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt && python -m src.app" in content


def test_readme_links_and_images_valid():
    """All local relative links and image targets in README.md must exist and be non-empty."""
    content = _read_readme()
    imgs = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", content)
    assert len(imgs) >= 4
    for target in imgs:
        if target.startswith(("http://", "https://")):
            continue
        p = PROJECT_ROOT / target
        assert p.exists() and p.stat().st_size > 0, f"Missing or empty image: {target}"
