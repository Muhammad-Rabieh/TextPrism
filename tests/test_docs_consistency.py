"""
Documentation Consistency & Integrity Tests
===========================================
Verifies that README.md, LLM_GUIDE.md, and docs/*.md:
1. Exist and are non-empty.
2. Have no broken local relative links.
3. Reference real files/modules in the repository.
4. Stay in sync with the current SDK & web backend capabilities.
"""

import os
import re
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DOC_FILES = [
    PROJECT_ROOT / "README.md",
    PROJECT_ROOT / "LLM_GUIDE.md",
    PROJECT_ROOT / "docs" / "CODE_MAP.md",
    PROJECT_ROOT / "docs" / "PROGRESS.md",
    PROJECT_ROOT / "docs" / "SDK_OVERLAY_PLAN.md",
    PROJECT_ROOT / "docs" / "VISUAL_RICHNESS_PLAN.md",
]


@pytest.mark.parametrize("doc_path", DOC_FILES, ids=lambda p: str(p.relative_to(PROJECT_ROOT)))
def test_doc_exists_and_non_empty(doc_path: Path):
    assert doc_path.is_file(), f"Missing doc: {doc_path}"
    content = doc_path.read_text(encoding="utf-8").strip()
    assert len(content) > 100, f"Doc unexpectedly short: {doc_path}"


@pytest.mark.parametrize("doc_path", DOC_FILES, ids=lambda p: str(p.relative_to(PROJECT_ROOT)))
def test_no_broken_relative_markdown_links(doc_path: Path):
    content = doc_path.read_text(encoding="utf-8")
    # Match [label](target) excluding http/https/mailto/anchors
    links = re.findall(r"\[[^\]]+\]\(([^)]+)\)", content)
    for target in links:
        target = target.strip()
        if target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        # Strip optional #anchor
        rel_path = target.split("#")[0]
        if not rel_path:
            continue
        resolved = (doc_path.parent / rel_path).resolve()
        assert resolved.exists(), f"Broken link '{target}' in {doc_path.relative_to(PROJECT_ROOT)}"


def test_readme_documents_sdk_and_tests():
    readme = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
    assert "textprism.overlay" in readme
    assert "LLM_GUIDE.md" in readme
    assert "test_comprehensive_suite.py" in readme
    assert "textprism/" in readme


def test_code_map_lists_core_modules():
    code_map = (PROJECT_ROOT / "docs" / "CODE_MAP.md").read_text(encoding="utf-8")
    for expected in (
        "textprism/__init__.py",
        "textprism/core.py",
        "textprism/overlay.py",
        "textprism/renderers/",
        "app.py",
        "emoji_engine.py",
        "shape_it.py",
        "utils.py",
        "LLM_GUIDE.md",
    ):
        assert expected in code_map, f"Missing '{expected}' in docs/CODE_MAP.md"


def test_llm_guide_examples_match_sdk_api():
    guide = (PROJECT_ROOT / "LLM_GUIDE.md").read_text(encoding="utf-8")
    import textprism
    for fn_name in ("overlay", "lookup", "shape", "TextPrism"):
        assert hasattr(textprism, fn_name)
        assert fn_name in guide
    for theme_name in ("magazine", "dark", "dashboard", "minimal"):
        assert theme_name in guide


def test_plans_and_progress_reflect_implemented_status():
    progress = (PROJECT_ROOT / "docs" / "PROGRESS.md").read_text(encoding="utf-8")
    assert "Phase 7:" in progress
    assert "Phase 8:" in progress

    sdk_plan = (PROJECT_ROOT / "docs" / "SDK_OVERLAY_PLAN.md").read_text(encoding="utf-8")
    assert "Implemented" in sdk_plan

    rich_plan = (PROJECT_ROOT / "docs" / "VISUAL_RICHNESS_PLAN.md").read_text(encoding="utf-8")
    assert "Implemented" in rich_plan


def test_readme_images_exist_and_non_empty():
    """Ensure every local image referenced in README.md exists and is non-empty."""
    import re
    readme = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
    imgs = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", readme)
    assert len(imgs) >= 4, "README should showcase local visual assets"
    for target in imgs:
        if target.startswith(("http://", "https://")):
            continue
        p = PROJECT_ROOT / target
        assert p.exists(), f"Missing README image: {target}"
        assert p.stat().st_size > 0, f"Empty README image: {target}"
