"""
TextPrism — Visual Lexicon & Non-Destructive Graphics Overlay SDK
==================================================================
Add rich graphics (icons, ASCII diagrams, Mermaid charts, SVGs) to any
document or text WITHOUT modifying the original text.

Quickstart:
    >>> import textprism
    >>> result = textprism.overlay("Machine learning transforms raw data into insight.")
    >>> assert result.original_text == "Machine learning transforms raw data into insight."
    >>> html = result.to_html()
    >>> md = result.to_markdown()
"""

from typing import Any, Dict, List, Optional

from .core import TextPrism
from .overlay import OverlayResult, ParagraphAnnotation, ParagraphSlice
from .tools import call_tool, get_tool_schemas

__version__ = "0.5.0"

_default_instance: Optional[TextPrism] = None


def _get_default() -> TextPrism:
    global _default_instance
    if _default_instance is None:
        _default_instance = TextPrism()
    return _default_instance


def overlay(
    text: str,
    annotations: Optional[List[Dict[str, Any]]] = None,
    include_ascii: bool = True,
    embed_icons: bool = True,
    max_icons_per_paragraph: int = 3,
    prefer_unicode: bool = False,
) -> OverlayResult:
    """
    Convenience function for creating a non-destructive graphics overlay.
    Original `text` is guaranteed to remain byte-identical.
    """
    tp = TextPrism(prefer_unicode=True) if prefer_unicode else _get_default()
    return tp.overlay(
        text=text,
        annotations=annotations,
        include_ascii=include_ascii,
        embed_icons=embed_icons,
        max_icons_per_paragraph=max_icons_per_paragraph,
    )


def lookup(word: str, embed: bool = True, prefer_unicode: bool = False) -> Dict[str, Any]:
    """Convenience function to look up an icon or Unicode emoji for a concept."""
    tp = TextPrism(prefer_unicode=True) if prefer_unicode else _get_default()
    return tp.lookup(word, embed=embed)


def shape(content: str, kind: str = "box", **kwargs) -> str:
    """Convenience function to generate SHAPE_IT ASCII art."""
    return _get_default().shape(content, kind=kind, **kwargs)


__all__ = [
    "TextPrism",
    "OverlayResult",
    "ParagraphAnnotation",
    "ParagraphSlice",
    "overlay",
    "lookup",
    "shape",
    "get_tool_schemas",
    "call_tool",
    "__version__",
]
