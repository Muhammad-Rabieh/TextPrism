"""Markdown Non-Destructive Overlay Renderer."""

from typing import List, TYPE_CHECKING

if TYPE_CHECKING:
    from ..overlay import OverlayResult


def render_markdown_overlay(result: "OverlayResult") -> str:
    """
    Render a Markdown document where every original paragraph is preserved
    verbatim, and visual graphics are inserted below each paragraph inside
    distinct annotation blocks.
    """
    if not result.slices:
        return result.original_text

    out: List[str] = []
    cursor = 0

    for i, sl in enumerate(result.slices):
        # Preserve any leading/inter-paragraph whitespace verbatim
        if sl.start > cursor:
            out.append(result.original_text[cursor:sl.start])
        out.append(sl.text)
        cursor = sl.end

        ann = result.annotations[i] if i < len(result.annotations) else None
        if not ann:
            continue

        ann_lines: List[str] = []
        if ann.icons:
            badges = []
            for ic in ann.icons:
                kw = ic.get("keyword", "")
                if ic.get("type") == "unicode" and ic.get("char"):
                    badges.append(f'{ic["char"]} `{kw}`')
                elif ic.get("src"):
                    badges.append(f'<img src="{ic["src"]}" alt="{kw}" width="20"> `{kw}`')
                else:
                    badges.append(f"`[{kw}]`")
            if badges:
                ann_lines.append("> **Visuals:** " + " · ".join(badges))

        if ann.note:
            ann_lines.append(f"> *{ann.note}*")

        if ann.mermaid:
            ann_lines.append("")
            ann_lines.append("```mermaid")
            ann_lines.append(ann.mermaid.strip())
            ann_lines.append("```")

        if ann.svg:
            ann_lines.append("")
            ann_lines.append(ann.svg.strip())

        if ann.ascii_box:
            ann_lines.append("")
            ann_lines.append("```text")
            ann_lines.append(ann.ascii_box)
            ann_lines.append("```")

        if ann_lines:
            out.append("\n\n<!-- textprism:annotation:start -->\n" + "\n".join(ann_lines) + "\n<!-- textprism:annotation:end -->")

    if cursor < len(result.original_text):
        out.append(result.original_text[cursor:])

    return "".join(out)
