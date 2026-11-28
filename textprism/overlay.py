"""
Non-Destructive Graphics Overlay (overlay.py)
=============================================
Attaches rich visual annotations (icons, ASCII frames, Mermaid diagrams, SVGs)
to any text or document WITHOUT modifying a single character of the original text.

The original document is stored verbatim in `OverlayResult.original_text`,
while paragraph offsets and graphics live in `OverlayResult.annotations`.
"""

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from .core import TextPrism


@dataclass(frozen=True)
class ParagraphSlice:
    """Represents an immutable slice of the original document."""
    index: int
    start: int
    end: int
    text: str


@dataclass
class ParagraphAnnotation:
    """Visual graphics attached to a specific paragraph without altering it."""
    paragraph: int
    original_text: str
    keywords: List[str] = field(default_factory=list)
    icons: List[Dict[str, Any]] = field(default_factory=list)
    ascii_box: str = ""
    mermaid: str = ""
    svg: str = ""
    note: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "paragraph": self.paragraph,
            "original_text": self.original_text,
            "keywords": self.keywords,
            "icons": self.icons,
            "ascii_box": self.ascii_box,
            "mermaid": self.mermaid,
            "svg": self.svg,
            "note": self.note,
        }


@dataclass
class OverlayResult:
    """
    Non-destructive overlay result.

    Guarantee:
        `result.original_text` is ALWAYS byte-identical to the input text,
        and `"".join(...)` reconstruction of `slices` + separators equals `original_text`.
    """
    original_text: str
    slices: List[ParagraphSlice]
    annotations: List[ParagraphAnnotation]

    def to_json(self, indent: Optional[int] = 2) -> str:
        from .renderers.json_map import render_json_map
        return render_json_map(self, indent=indent)

    def to_dict(self) -> Dict[str, Any]:
        from .renderers.json_map import to_dict_map
        return to_dict_map(self)

    def to_html(
        self,
        title: str = "TextPrism Visual Overlay",
        standalone: bool = True,
        theme: str = "magazine",
    ) -> str:
        from .renderers.html import render_html_overlay
        return render_html_overlay(self, title=title, standalone=standalone, theme=theme)

    def to_markdown(self) -> str:
        from .renderers.markdown import render_markdown_overlay
        return render_markdown_overlay(self)


def split_paragraphs_preserving_offsets(text: str) -> List[ParagraphSlice]:
    """
    Split text into non-empty paragraph blocks while recording exact character offsets.
    Never modifies or strips the underlying document.
    """
    if not text:
        return []

    slices: List[ParagraphSlice] = []
    # Match contiguous non-blank lines (preserving leading indentation) separated by blank lines
    pattern = re.compile(r"[^\S\n]*\S[^\n]*(?:\n(?!\s*\n)[^\n]*)*")
    for idx, match in enumerate(pattern.finditer(text)):
        slices.append(
            ParagraphSlice(
                index=idx,
                start=match.start(),
                end=match.end(),
                text=match.group(0),
            )
        )
    return slices


def build_overlay(
    prism: "TextPrism",
    text: str,
    custom_annotations: Optional[List[Dict[str, Any]]] = None,
    include_ascii: bool = True,
    embed_icons: bool = True,
    max_icons_per_paragraph: int = 3,
) -> OverlayResult:
    """Build a non-destructive OverlayResult for `text`."""
    slices = split_paragraphs_preserving_offsets(text)

    custom_by_para: Dict[int, Dict[str, Any]] = {}
    if custom_annotations:
        for item in custom_annotations:
            p_idx = int(item.get("paragraph", 0))
            custom_by_para[p_idx] = item

    annotations: List[ParagraphAnnotation] = []
    for sl in slices:
        custom = custom_by_para.get(sl.index, {})

        # Keywords: use custom if provided, else auto-extract and keep those with icons
        custom_kws = custom.get("keywords")
        if custom_kws is not None:
            keywords = list(custom_kws)
            icons = []
            for kw in keywords:
                icon = prism.lookup(kw, embed=embed_icons)
                if icon.get("type") != "none":
                    icons.append(icon)
        else:
            candidates = prism.extract_keywords(sl.text, max_keywords=max(12, max_icons_per_paragraph * 4))
            keywords = []
            icons = []
            for kw in candidates:
                icon = prism.lookup(kw, embed=embed_icons)
                if icon.get("type") != "none":
                    keywords.append(kw)
                    icons.append(icon)
                    if len(icons) >= max_icons_per_paragraph:
                        break
            if not keywords:
                keywords = candidates[:max_icons_per_paragraph]

        ascii_box = custom.get("ascii_box", "")
        if not ascii_box and include_ascii and not custom.get("mermaid") and not custom.get("svg"):
            # Auto-select flowcharts for step sequences, or callout boxes for prose
            if "->" in sl.text or "→" in sl.text:
                ascii_box = prism.shape(sl.text.strip(), kind="flowchart")
            else:
                preview = " ".join(sl.text.split())
                if len(preview) > 64:
                    preview = preview[:61] + "..."
                if preview:
                    ascii_box = prism.shape(preview, kind="callout")

        annotations.append(
            ParagraphAnnotation(
                paragraph=sl.index,
                original_text=sl.text,
                keywords=list(keywords),
                icons=icons,
                ascii_box=ascii_box,
                mermaid=custom.get("mermaid", ""),
                svg=custom.get("svg", ""),
                note=custom.get("note", ""),
            )
        )

    return OverlayResult(
        original_text=text,
        slices=slices,
        annotations=annotations,
    )
