"""Tests for the TextPrism SDK and Non-Destructive Overlay."""

import json
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import textprism
from textprism import TextPrism


SAMPLE_DOC = (
    "Machine learning enables computers to learn patterns from data.\n\n"
    "Security protocols protect user privacy with strong encryption keys.\n\n"
    "  Indented code or special   spacing  should stay intact!"
)


def test_non_destructive_byte_identity():
    tp = TextPrism(prefer_unicode=True)
    result = tp.overlay(SAMPLE_DOC)

    # Original text must be byte-identical
    assert result.original_text == SAMPLE_DOC
    assert len(result.slices) == 3
    assert result.slices[2].text == "  Indented code or special   spacing  should stay intact!"

    # Markdown output must contain every original paragraph verbatim
    md = result.to_markdown()
    for sl in result.slices:
        assert sl.text in md

    # JSON map must preserve original_text verbatim
    data = json.loads(result.to_json())
    assert data["original_text"] == SAMPLE_DOC
    assert [p["original_text"] for p in data["paragraphs"]] == [s.text for s in result.slices]


def test_unicode_fallback_without_lexicon():
    # Point to a non-existent data directory to simulate missing 1.3 GB lexicon
    tp = TextPrism(data_dir="/nonexistent/path/to/data")
    stats = tp.stats()
    assert stats["has_lexicon"] is False
    assert stats["fallback_mode"] is True

    icon = tp.lookup("rocket")
    assert icon["type"] == "unicode"
    assert icon["char"] == "🚀"

    result = tp.overlay("Rockets launch satellites into orbit.")
    html_out = result.to_html()
    assert "🚀" in html_out
    assert "Rockets launch satellites into orbit." in html_out


def test_custom_llm_annotations_overlay():
    tp = TextPrism(prefer_unicode=True)
    result = tp.overlay(
        SAMPLE_DOC,
        annotations=[
            {
                "paragraph": 0,
                "keywords": ["brain", "data"],
                "mermaid": "flowchart LR\n  Data --> Model --> Prediction",
                "note": "Core ML pipeline",
            },
            {
                "paragraph": 1,
                "keywords": ["lock", "shield"],
                "ascii_box": tp.shape("User -> Key -> Vault", kind="flowchart"),
            },
        ],
    )

    html_out = result.to_html()
    assert "flowchart LR" in html_out
    assert "Core ML pipeline" in html_out
    assert "🔒" in html_out
    assert "🛡️" in html_out
    assert "Machine learning enables computers to learn patterns from data." in html_out

    md_out = result.to_markdown()
    assert "```mermaid" in md_out
    assert "<!-- textprism:annotation:start -->" in md_out


def test_convenience_functions():
    res = textprism.overlay("Database queries run fast.", prefer_unicode=True)
    assert res.original_text == "Database queries run fast."
    assert textprism.lookup("shield", prefer_unicode=True)["char"] == "🛡️"
    box = textprism.shape("Hello", kind="box")
    assert "Hello" in box


def test_lexicon_mode_if_available():
    tp = TextPrism()
    if tp.has_lexicon:
        icon = tp.lookup("rocket", embed=True)
        assert icon["type"] in ("clipart", "openmoji", "heroicon")
        assert icon.get("src", "").startswith("data:image/")


if __name__ == "__main__":
    test_non_destructive_byte_identity()
    test_unicode_fallback_without_lexicon()
    test_custom_llm_annotations_overlay()
    test_convenience_functions()
    test_lexicon_mode_if_available()
    print("✅ All SDK & Non-Destructive Overlay tests passed!")
