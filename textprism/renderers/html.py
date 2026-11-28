"""HTML Non-Destructive Overlay Renderer with Themes, Hero Icons & Interactivity."""

import html
from typing import Dict, List, TYPE_CHECKING

if TYPE_CHECKING:
    from ..overlay import OverlayResult

TOPIC_ACCENTS: Dict[str, Dict[str, str]] = {
    "crimson": {"keys": "security,lock,shield,encryption,password,auth,protect", "accent": "#dc2626", "accent2": "#f97316"},
    "forest": {"keys": "nature,tree,plant,water,earth,forest,leaf,grow", "accent": "#16a34a", "accent2": "#0d9488"},
    "cyber": {"keys": "code,computer,software,ai,algorithm,network,database,server,cloud,robot", "accent": "#2563eb", "accent2": "#06b6d4"},
    "gold": {"keys": "finance,money,bank,business,market,profit,economy", "accent": "#d97706", "accent2": "#f59e0b"},
    "cosmos": {"keys": "space,rocket,planet,star,orbit,galaxy", "accent": "#7c3aed", "accent2": "#ec4899"},
}


def _detect_accent(annotations) -> Dict[str, str]:
    all_kws = {str(k).lower() for ann in annotations for k in ann.keywords}
    best_accent, best_accent2, best_hits = "#6366f1", "#10b981", 0
    for cfg in TOPIC_ACCENTS.values():
        hits = len(all_kws & set(cfg["keys"].split(",")))
        if hits > best_hits:
            best_hits = hits
            best_accent, best_accent2 = cfg["accent"], cfg["accent2"]
    return {"accent": best_accent, "accent2": best_accent2}


def _render_icon_html(icon: dict, hero: bool = False) -> str:
    kw = html.escape(str(icon.get("keyword", "")))
    cls = "tp-icon-hero tp-zoomable" if hero else "tp-icon-item tp-zoomable"
    if icon.get("type") == "unicode" and icon.get("char"):
        emoji_cls = "tp-emoji-hero" if hero else "tp-emoji"
        return f'<span class="{cls} {emoji_cls}" data-keyword="{kw}" title="{kw}">{html.escape(icon["char"])}</span>'
    if icon.get("svg_markup"):
        return f'<span class="{cls} tp-svg-icon" data-keyword="{kw}" title="{kw}">{icon["svg_markup"]}</span>'
    if icon.get("src"):
        size = "72" if hero else "32"
        return (
            f'<span class="{cls}" data-keyword="{kw}" title="{kw}">'
            f'<img class="tp-icon" src="{icon["src"]}" alt="{kw}" width="{size}" height="{size}">'
            f"</span>"
        )
    if icon.get("path"):
        return f'<span class="tp-badge" title="{kw}">[{kw}]</span>'
    return ""


def render_html_overlay(
    result: "OverlayResult",
    title: str = "TextPrism Visual Overlay",
    standalone: bool = True,
    theme: str = "magazine",
) -> str:
    """
    Render the document with its original text completely intact
    and rich visual annotations layered alongside in an <aside> panel.
    Supports themes: 'magazine', 'dark', 'dashboard', 'minimal'.
    """
    theme_name = theme if theme in ("magazine", "dark", "dashboard", "minimal") else "magazine"
    accents = _detect_accent(result.annotations)

    rows_html: List[str] = []
    for ann in result.annotations:
        orig_escaped = html.escape(ann.original_text)
        hero_html = _render_icon_html(ann.icons[0], hero=True) if ann.icons else ""
        secondary_html = " ".join(_render_icon_html(ic, hero=False) for ic in ann.icons[1:])

        graphic_blocks: List[str] = []
        if hero_html or secondary_html:
            graphic_blocks.append(
                f'<div class="tp-visual-header">{hero_html}'
                f'<div class="tp-icons">{secondary_html}</div></div>'
            )
        if ann.note:
            graphic_blocks.append(f'<div class="tp-note">{html.escape(ann.note)}</div>')
        if ann.mermaid:
            graphic_blocks.append(f'<div class="mermaid">{html.escape(ann.mermaid)}</div>')
        if ann.svg:
            graphic_blocks.append(f'<div class="tp-svg">{ann.svg}</div>')
        if ann.ascii_box:
            graphic_blocks.append(f'<pre class="tp-ascii">{html.escape(ann.ascii_box)}</pre>')

        aside_inner = "\n".join(graphic_blocks) if graphic_blocks else '<span class="tp-empty">—</span>'

        rows_html.append(
            f'<div class="tp-row" data-paragraph="{ann.paragraph}">\n'
            f'  <div class="tp-original">{orig_escaped}</div>\n'
            f'  <aside class="tp-annotations" aria-label="Visual annotations">{aside_inner}</aside>\n'
            f"</div>"
        )

    body_fragment = (
        f'<div class="tp-overlay-container tp-theme-{theme_name}">\n'
        + "\n".join(rows_html)
        + "\n</div>"
    )

    if not standalone:
        return body_fragment

    has_mermaid = any(bool(a.mermaid) for a in result.annotations)
    mermaid_script = (
        '<script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>\n'
        "<script>mermaid.initialize({ startOnLoad: true, securityLevel: 'loose' });</script>"
        if has_mermaid
        else ""
    )

    is_dark = theme_name == "dark"
    bg = "#0b1120" if is_dark else "#f8fafc"
    card = "#111827" if is_dark else "#ffffff"
    border = "#1f2937" if is_dark else "#e2e8f0"
    text_col = "#f1f5f9" if is_dark else "#0f172a"
    muted = "#94a3b8" if is_dark else "#64748b"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{html.escape(title)}</title>
{mermaid_script}
<style>
  :root {{
    --tp-bg: {bg}; --tp-card: {card}; --tp-border: {border};
    --tp-text: {text_col}; --tp-muted: {muted};
    --tp-accent: {accents["accent"]}; --tp-accent2: {accents["accent2"]};
  }}
  body {{
    font-family: system-ui, -apple-system, sans-serif;
    background: var(--tp-bg); color: var(--tp-text);
    margin: 0; padding: 2rem; line-height: 1.65;
  }}
  .tp-overlay-container {{
    max-width: 1160px; margin: 0 auto;
    display: flex; flex-direction: column; gap: 1.35rem;
  }}
  .tp-theme-dashboard {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(460px, 1fr)); gap: 1.25rem;
  }}
  .tp-row {{
    display: grid; grid-template-columns: 1.25fr 1fr; gap: 1.25rem;
    background: var(--tp-card); border: 1px solid var(--tp-border);
    border-radius: 14px; padding: 1.35rem;
    box-shadow: 0 4px 16px rgba(0,0,0,0.05);
    transition: transform 0.2s ease, box-shadow 0.2s ease;
  }}
  .tp-row:hover {{ transform: translateY(-2px); box-shadow: 0 10px 24px rgba(0,0,0,0.08); }}
  .tp-original {{ white-space: pre-wrap; font-size: 1rem; }}
  .tp-annotations {{
    border-left: 3px solid var(--tp-accent); padding-left: 1rem;
    display: flex; flex-direction: column; gap: 0.75rem;
  }}
  .tp-visual-header {{ display: flex; align-items: center; gap: 0.85rem; flex-wrap: wrap; }}
  .tp-icon-hero {{
    display: inline-flex; align-items: center; justify-content: center;
    width: 76px; height: 76px; border-radius: 14px; padding: 8px;
    background: linear-gradient(135deg, color-mix(in srgb, var(--tp-accent) 14%, transparent), color-mix(in srgb, var(--tp-accent2) 14%, transparent));
    border: 1px solid var(--tp-border); cursor: zoom-in;
    transition: transform 0.2s ease;
  }}
  .tp-icon-hero:hover {{ transform: scale(1.08); }}
  .tp-icon-hero img, .tp-icon-hero svg {{ width: 100%; height: 100%; object-fit: contain; }}
  .tp-emoji-hero {{ font-size: 2.6rem; line-height: 1; }}
  .tp-icons {{ display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: center; }}
  .tp-icon-item {{ display: inline-flex; align-items: center; cursor: zoom-in; transition: transform 0.2s ease; }}
  .tp-icon-item:hover {{ transform: scale(1.6); }}
  .tp-icon-item img, .tp-icon-item svg {{ width: 30px; height: 30px; object-fit: contain; }}
  .tp-emoji {{ font-size: 1.4rem; line-height: 1; }}
  .tp-note {{ font-size: 0.875rem; color: var(--tp-muted); font-style: italic; }}
  .tp-ascii {{
    margin: 0; padding: 0.75rem; background: #0f172a; color: #e2e8f0;
    border-radius: 8px; font-family: ui-monospace, monospace; font-size: 0.8rem;
    overflow-x: auto; line-height: 1.35;
  }}
  dialog#tp-overlay-lightbox {{
    border: none; border-radius: 16px; padding: 20px; max-width: 440px; width: 90%;
    background: var(--tp-card); color: var(--tp-text);
  }}
  dialog#tp-overlay-lightbox::backdrop {{ background: rgba(15, 23, 42, 0.7); }}
  .tp-lb-body {{ display: flex; justify-content: center; padding: 20px; }}
  .tp-lb-body img, .tp-lb-body svg {{ width: 200px; height: 200px; object-fit: contain; }}
  .tp-lb-body .tp-emoji-hero {{ font-size: 5rem; }}
  @media (max-width: 768px) {{
    .tp-row {{ grid-template-columns: 1fr; }}
    .tp-annotations {{ border-left: none; border-top: 2px solid var(--tp-accent); padding-left: 0; padding-top: 0.75rem; }}
  }}
</style>
</head>
<body>
{body_fragment}
<dialog id="tp-overlay-lightbox">
  <div style="display:flex;justify-content:space-between;align-items:center;">
    <strong id="tp-lb-title">Visual</strong>
    <button type="button" onclick="document.getElementById('tp-overlay-lightbox').close()">Close</button>
  </div>
  <div id="tp-lb-body" class="tp-lb-body"></div>
</dialog>
<script>
  document.querySelectorAll('.tp-zoomable').forEach(function (el) {{
    el.addEventListener('click', function () {{
      var dlg = document.getElementById('tp-overlay-lightbox');
      document.getElementById('tp-lb-title').textContent = el.getAttribute('data-keyword') || 'Visual';
      document.getElementById('tp-lb-body').innerHTML = el.outerHTML;
      if (dlg && dlg.showModal) dlg.showModal();
    }});
  }});
</script>
</body>
</html>"""
