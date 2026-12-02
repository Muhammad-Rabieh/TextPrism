"""
TextPrism — Static Chart-to-PNG Batch Renderer (src/chart_renderer.py)
======================================================================
Renders Mermaid.js diagrams, inline SVG infographics, and ASCII art
(diagrams, title banners, decorative dividers, callouts, flows) into
crisp 2x-DPI static PNG images in a single headless Chromium pass.

Kept strictly inside `src/` (not `textprism/`) so the standalone SDK
remains free of Playwright runtime dependencies.
"""

from __future__ import annotations

import base64
import glob
import hashlib
import html
import json
import os
import re
import shutil
import tempfile
from pathlib import Path
from typing import Dict, List, Optional

SRC_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SRC_DIR.parent
LOCAL_MERMAID_JS = PROJECT_ROOT / "static" / "vendor" / "mermaid.min.js"
CDN_MERMAID_JS = "https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"


def sanitize_svg_markup(raw_svg: str) -> str:
    """
    Extract and sanitize an `<svg>...</svg>` block for safe inline HTML and
    static image rendering. Strips scripts, foreignObject, embedded objects,
    inline event handlers, and javascript: URIs.
    """
    if not raw_svg:
        return ""
    s = raw_svg.strip()
    start = s.lower().find("<svg")
    end = s.lower().rfind("</svg>")
    if start != -1 and end != -1:
        s = s[start : end + 6]

    # Remove dangerous elements
    s = re.sub(r"<script\b[^>]*>.*?</script>", "", s, flags=re.IGNORECASE | re.DOTALL)
    s = re.sub(r"<foreignObject\b[^>]*>.*?</foreignObject>", "", s, flags=re.IGNORECASE | re.DOTALL)
    s = re.sub(r"<(iframe|object|embed)\b[^>]*>.*?</\1>", "", s, flags=re.IGNORECASE | re.DOTALL)
    s = re.sub(r"<(iframe|object|embed)\b[^>]*/?>", "", s, flags=re.IGNORECASE)

    # Remove inline event handlers (quoted and unquoted)
    s = re.sub(r"\son\w+\s*=\s*(['\"]).*?\1", "", s, flags=re.IGNORECASE | re.DOTALL)
    s = re.sub(r"\son\w+\s*=\s*[^\s>]+", "", s, flags=re.IGNORECASE)

    # Neutralize javascript: URLs in href / xlink:href / src
    s = re.sub(
        r"""(\b(?:xlink:)?(?:href|src)\s*=\s*['"])\s*javascript:[^'"]*(['"])""",
        r"\1#\2",
        s,
        flags=re.IGNORECASE,
    )
    return s.strip()


def find_chromium_executable() -> Optional[str]:
    """
    Locate a usable Chromium/Chrome executable.
    Checks system binaries first (matching tests/test_gui_playwright.py),
    then any installed Playwright Chromium revision in ~/.cache/ms-playwright.
    """
    for candidate in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable"):
        path = shutil.which(candidate)
        if path:
            return path

    cache_root = Path.home() / ".cache" / "ms-playwright"
    if cache_root.is_dir():
        patterns = [
            str(cache_root / "chromium-*" / "chrome-linux64" / "chrome"),
            str(cache_root / "chromium-*" / "chrome-linux" / "chrome"),
        ]
        matches: List[str] = []
        for pat in patterns:
            matches.extend(glob.glob(pat))
        for m in sorted(matches, reverse=True):
            if os.path.isfile(m) and os.access(m, os.X_OK):
                return m
    return None


async def launch_chromium(playwright_instance):
    """Launch headless Chromium using Playwright's default or a detected system/cached binary."""
    launch_args = ["--no-sandbox", "--disable-dev-shm-usage"]
    try:
        return await playwright_instance.chromium.launch(headless=True, args=launch_args)
    except Exception:
        exe = find_chromium_executable()
        if not exe:
            raise
        return await playwright_instance.chromium.launch(
            headless=True,
            executable_path=exe,
            args=launch_args,
        )


def _build_batch_html(items: List[dict]) -> str:
    """Build a single self-contained HTML page containing all chart capture cards."""
    cards: List[str] = []
    mermaid_sources: Dict[str, str] = {}

    for item in items:
        item_id = str(item["id"])
        ctype = str(item.get("chart_type", "ascii")).lower()
        content = str(item.get("content", ""))
        variant = str(item.get("variant", "default")).lower()
        safe_id = html.escape(item_id, quote=True)

        if ctype == "mermaid":
            mermaid_sources[item_id] = content.strip()
            cards.append(
                f'<div class="tp-capture tp-capture-mermaid tp-variant-{html.escape(variant)}" '
                f'data-id="{safe_id}" data-type="mermaid" data-ok="pending">'
                f'<div class="tp-mermaid-target" id="mtarget-{safe_id}"></div>'
                f"</div>"
            )
        elif ctype == "svg":
            clean_svg = sanitize_svg_markup(content)
            cards.append(
                f'<div class="tp-capture tp-capture-svg tp-variant-{html.escape(variant)}" '
                f'data-id="{safe_id}" data-type="svg" data-ok="1">'
                f'<div class="tp-svg-stage">{clean_svg}</div>'
                f"</div>"
            )
        else:
            escaped_ascii = html.escape(content)
            cards.append(
                f'<div class="tp-capture tp-capture-ascii tp-variant-{html.escape(variant)}" '
                f'data-id="{safe_id}" data-type="ascii" data-ok="1">'
                f'<pre class="tp-ascii-pre">{escaped_ascii}</pre>'
                f"</div>"
            )

    sources_json = json.dumps(mermaid_sources).replace("</", "<\\/")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<style>
  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0;
    padding: 16px;
    background: #ffffff;
    color: #0f172a;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  }}
  .tp-capture {{
    display: block;
    width: fit-content;
    margin: 16px 0;
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 18px 22px;
    max-width: 2240px;
    overflow: visible;
  }}
  .tp-capture-mermaid {{
    min-width: 240px;
    border-top: 4px solid #6366f1;
    background: #ffffff;
  }}
  .tp-mermaid-target svg {{
    display: block;
    max-width: none !important;
  }}
  .tp-capture-svg {{
    border-top: 4px solid #0ea5e9;
    background: #ffffff;
  }}
  .tp-svg-stage {{
    display: flex;
    justify-content: center;
    align-items: center;
  }}
  .tp-svg-stage svg {{
    display: block;
    max-width: 2160px;
    height: auto;
  }}
  .tp-capture-ascii {{
    border-top: 4px solid #7c3aed;
    background: linear-gradient(to bottom, #ffffff, #f8fafc);
  }}
  .tp-capture-ascii.tp-variant-banner {{
    border-top: 4px solid #2563eb;
    background: linear-gradient(135deg, #eff6ff 0%, #f8fafc 100%);
    padding: 16px 24px;
  }}
  .tp-capture-ascii.tp-variant-separator {{
    border: none;
    border-radius: 6px;
    background: transparent;
    padding: 6px 12px;
  }}
  .tp-capture-ascii.tp-variant-sentence {{
    border-top: 3px solid #3b82f6;
    padding: 12px 16px;
    background: #ffffff;
  }}
  .tp-capture-mermaid.tp-variant-sentence,
  .tp-capture-svg.tp-variant-sentence {{
    border-top-width: 3px;
    padding: 12px 16px;
  }}
  .tp-ascii-pre {{
    margin: 0;
    font-family: 'JetBrains Mono', 'Fira Code', 'DejaVu Sans Mono', 'Liberation Mono', 'Courier New', monospace;
    font-size: 13.5px;
    line-height: 1.15;
    letter-spacing: 0;
    color: #0f172a;
    white-space: pre;
  }}
  .tp-variant-sentence .tp-ascii-pre {{
    font-size: 12.5px;
  }}
  .tp-variant-banner .tp-ascii-pre {{
    font-size: 13px;
    color: #1e3a8a;
    font-weight: 600;
  }}
</style>
</head>
<body>
<div id="tp-batch-root">
{"".join(cards)}
</div>
<script>
  window.__TP_MERMAID_SOURCES = {sources_json};
  window.__tpNormalizeSvgs = function() {{
    document.querySelectorAll('.tp-svg-stage svg').forEach((svg) => {{
      const vb = svg.getAttribute('viewBox');
      const rect = svg.getBoundingClientRect();
      if (vb) {{
        const parts = vb.trim().split(/[\\s,]+/).map(Number);
        if (parts.length === 4 && parts[2] > 0 && parts[3] > 0) {{
          // Honor intrinsic viewBox proportionally (scale up dense SVGs cleanly)
          const elCount = svg.querySelectorAll('rect, circle, ellipse, path, polygon, text').length;
          const densityBoost = elCount >= 30 ? 1.25 : (elCount >= 16 ? 1.12 : 1.0);
          const targetW = Math.min(2100, Math.max(rect.width || 0, Math.round(parts[2] * densityBoost)));
          const targetH = Math.round(targetW * (parts[3] / parts[2]));
          if (rect.width < 10 || rect.height < 10 || densityBoost > 1.0) {{
            svg.setAttribute('width', String(targetW));
            svg.setAttribute('height', String(targetH));
          }}
          return;
        }}
      }}
      if (rect.width < 10 || rect.height < 10) {{
        svg.setAttribute('width', '600');
        svg.setAttribute('height', '320');
      }}
    }});
  }};
  window.__tpSizeMermaidProportionally = function(svg) {{
    if (!svg) return;
    const vb = svg.getAttribute('viewBox');
    let natW = 0, natH = 0;
    if (vb) {{
      const parts = vb.trim().split(/[\\s,]+/).map(Number);
      if (parts.length === 4 && parts[2] > 0 && parts[3] > 0) {{
        natW = parts[2];
        natH = parts[3];
      }}
    }}
    if (!natW || !natH) {{
      const r = svg.getBoundingClientRect();
      natW = r.width || 400;
      natH = r.height || 200;
    }}
    // Count rendered diagram elements (nodes, branches, actors, labels) so dense
    // diagrams get proportional extra breathing room instead of shrinking down.
    const elements = svg.querySelectorAll(
      '.node, .cluster, .mindmap-node, .actor, .task, .pieCircle, .edgeLabel, .section, .entityBox'
    ).length;
    const boost = Math.min(1.45, 1.0 + Math.max(0, elements - 6) * 0.025);
    const maxW = 2160;
    const minW = 240;
    const targetW = Math.min(maxW, Math.max(minW, Math.round(natW * boost)));
    const targetH = Math.max(60, Math.round(targetW * (natH / natW)));
    svg.style.maxWidth = 'none';
    svg.style.width = targetW + 'px';
    svg.style.height = targetH + 'px';
    svg.setAttribute('width', String(targetW));
    svg.setAttribute('height', String(targetH));
  }};
  window.__tpRenderAllMermaid = async function() {{
    const sources = window.__TP_MERMAID_SOURCES || {{}};
    const ids = Object.keys(sources);
    if (!ids.length) return;
    if (typeof mermaid === 'undefined') {{
      ids.forEach((id) => {{
        const card = document.querySelector(`.tp-capture[data-id="${{CSS.escape(id)}}"]`);
        if (card) card.setAttribute('data-ok', '0');
      }});
      return;
    }}
    mermaid.initialize({{
      startOnLoad: false,
      theme: 'default',
      securityLevel: 'loose',
      fontFamily: 'Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif',
    }});
    let idx = 0;
    for (const id of ids) {{
      idx += 1;
      const card = document.querySelector(`.tp-capture[data-id="${{CSS.escape(id)}}"]`);
      const target = card ? card.querySelector('.tp-mermaid-target') : null;
      if (!card || !target) continue;
      try {{
        const code = sources[id];
        if (typeof mermaid.parse === 'function') {{
          await mermaid.parse(code);
        }}
        const res = await mermaid.render('tp_mmd_' + idx, code);
        const svgStr = typeof res === 'string' ? res : (res && res.svg ? res.svg : '');
        if (!svgStr || svgStr.includes('Syntax error in text')) {{
          card.setAttribute('data-ok', '0');
          continue;
        }}
        target.innerHTML = svgStr;
        const renderedSvg = target.querySelector('svg');
        window.__tpSizeMermaidProportionally(renderedSvg);
        card.setAttribute('data-ok', '1');
      }} catch (err) {{
        card.setAttribute('data-ok', '0');
      }}
    }}
  }};
</script>
</body>
</html>"""


async def render_charts_to_pngs(
    items: List[dict],
    out_dir: Path,
    scale: float = 2.0,
) -> Dict[str, str]:
    """
    Render a batch of chart items (Mermaid, SVG, ASCII) to static PNG files
    inside `out_dir` using a single headless Chromium session.

    Returns a mapping `{item_id: filename}` for successfully rendered PNGs.
    Any item that fails to render (e.g., malformed Mermaid syntax or missing
    Chromium) is omitted so callers can fall back to fenced code blocks.
    """
    if not items:
        return {}

    out_dir.mkdir(parents=True, exist_ok=True)
    rendered: Dict[str, str] = {}
    has_mermaid = any(str(it.get("chart_type", "")).lower() == "mermaid" for it in items)
    batch_html = _build_batch_html(items)

    try:
        from playwright.async_api import async_playwright
    except Exception as exc:
        print(f"⚠️ Playwright unavailable for Markdown static chart export: {exc}")
        return rendered

    try:
        async with async_playwright() as pw:
            browser = await launch_chromium(pw)
            try:
                context = await browser.new_context(
                    viewport={"width": 2400, "height": 1400},
                    device_scale_factor=scale,
                )
                page = await context.new_page()
                await page.set_content(batch_html, wait_until="load")

                if has_mermaid:
                    if LOCAL_MERMAID_JS.is_file():
                        await page.add_script_tag(path=str(LOCAL_MERMAID_JS))
                    else:
                        try:
                            await page.add_script_tag(url=CDN_MERMAID_JS)
                        except Exception as cdn_err:
                            print(f"⚠️ Could not load Mermaid from CDN: {cdn_err}")
                    await page.evaluate("() => window.__tpRenderAllMermaid()")

                await page.evaluate("() => window.__tpNormalizeSvgs()")
                await page.wait_for_timeout(150)

                for item in items:
                    item_id = str(item["id"])
                    safe_filename = f"{re.sub(r'[^a-zA-Z0-9_-]', '_', item_id)}.png"
                    target_path = out_dir / safe_filename
                    locator = page.locator(f'.tp-capture[data-id="{item_id}"]')
                    try:
                        if await locator.count() == 0:
                            continue
                        status = await locator.get_attribute("data-ok")
                        if status != "1":
                            continue
                        box = await locator.bounding_box()
                        if not box or box["width"] < 4 or box["height"] < 4:
                            continue
                        await locator.screenshot(path=str(target_path), type="png")
                        if target_path.is_file() and target_path.stat().st_size > 0:
                            rendered[item_id] = safe_filename
                    except Exception as item_err:
                        print(f"⚠️ Failed to screenshot chart '{item_id}': {item_err}")
                await context.close()
            finally:
                await browser.close()
    except Exception as exc:
        print(f"⚠️ Batch chart PNG rendering failed (falling back to code blocks): {exc}")

    return rendered


# ─────────────────────────────────────────────────────────────
# Strict PNG data-URI pipeline (Always-PNG chart mode)
# ─────────────────────────────────────────────────────────────

class ChartRenderUnavailable(RuntimeError):
    """Raised when Chromium/Playwright is not available for PNG chart rendering."""


def ensure_chromium_available() -> None:
    """
    Strict availability check for Always-PNG chart mode. Raises
    ChartRenderUnavailable with an actionable message when the rendering
    stack (Playwright + a Chromium binary) is not installed.
    """
    try:
        import playwright  # noqa: F401
    except Exception as exc:
        raise ChartRenderUnavailable(
            "Static PNG chart rendering requires Playwright. "
            "Install it with: pip install playwright && playwright install chromium"
        ) from exc
    if find_chromium_executable() is None:
        raise ChartRenderUnavailable(
            "No Chromium browser found for static PNG chart rendering. "
            "Run: playwright install chromium  (or install a system Chromium/Chrome)."
        )


# Content-hash cache: identical chart content renders once, then reuses its data URI.
_PNG_DATA_URI_CACHE: Dict[str, str] = {}
_PNG_CACHE_MAX = 512


def _chart_cache_key(item: dict) -> str:
    raw = f"{str(item.get('chart_type', 'ascii')).lower()}\x00{str(item.get('variant', 'default')).lower()}\x00{str(item.get('content', ''))}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()


def _code_card_content(item: dict) -> str:
    """
    Per-chart fallback inside Always-PNG mode: when a chart's own format fails to
    render (e.g. malformed LLM Mermaid syntax), render its SOURCE as a clean
    monospace code-card PNG instead, so every chart is always a PNG.
    """
    ctype = str(item.get("chart_type", "ascii")).lower()
    src = str(item.get("content", "")).strip()
    label = {"mermaid": "Mermaid diagram", "svg": "SVG diagram"}.get(ctype, "Diagram")
    header = f"[ {label} — shown as source ]"
    width = max((len(line) for line in src.splitlines()), default=len(header))
    width = max(width, len(header)) + 4
    border = "+" + "-" * width + "+"
    lines = [border, f"| {header.ljust(width - 2)} |", border]
    for line in src.splitlines() or [""]:
        lines.append(f"| {line.ljust(width - 2)} |")
    lines.append(border)
    return "\n".join(lines)


async def render_charts_to_png_files(
    items: List[dict],
    out_dir: Path,
    scale: float = 2.0,
) -> Dict[str, str]:
    """
    Guaranteed file rendering for Always-PNG mode: renders every item to a PNG
    file in `out_dir`, applying the code-card fallback for any item whose own
    format fails (e.g. malformed LLM Mermaid). Raises ChartRenderUnavailable
    when Chromium/Playwright is missing (strict mode).
    Returns `{item_id: filename}` covering every non-empty item.
    """
    ensure_chromium_available()
    non_empty = [it for it in items if str(it.get("content", "") or "").strip()]
    rendered = await render_charts_to_pngs(non_empty, out_dir, scale=scale)
    failed = [it for it in non_empty if str(it["id"]) not in rendered]
    if failed:
        fallback_items = [
            {
                "id": it["id"],
                "chart_type": "ascii",
                "content": _code_card_content(it),
                "variant": it.get("variant", "default"),
            }
            for it in failed
        ]
        rendered.update(await render_charts_to_pngs(fallback_items, out_dir, scale=scale))
    return rendered


async def render_charts_to_data_uris(items: List[dict], scale: float = 2.0) -> Dict[str, str]:
    """
    Always-PNG batch renderer: renders every item to a content-sized PNG at
    `scale`x DPR and returns `{item_id: data:image/png;base64,...}`.

    Guarantees:
    - Raises ChartRenderUnavailable when Chromium/Playwright is missing (strict mode).
    - An individually unrenderable chart (invalid Mermaid/SVG) never fails the
      request: its source is re-rendered as a clean code-card PNG instead.
    - Identical chart content is rendered once and cached by content hash.
    """
    ensure_chromium_available()

    results: Dict[str, str] = {}
    pending: List[dict] = []
    id_to_key: Dict[str, str] = {}

    for item in items:
        item_id = str(item["id"])
        content = str(item.get("content", "") or "")
        if not content.strip():
            continue
        key = _chart_cache_key(item)
        id_to_key[item_id] = key
        cached = _PNG_DATA_URI_CACHE.get(key)
        if cached:
            results[item_id] = cached
        else:
            pending.append(item)

    if pending:
        with tempfile.TemporaryDirectory(prefix="textprism_png_") as td:
            rendered = await render_charts_to_png_files(pending, Path(td), scale=scale)

            for item in pending:
                item_id = str(item["id"])
                fname = rendered.get(item_id)
                if not fname:
                    # Should be unreachable: code-card fallback always renders as ASCII
                    raise ChartRenderUnavailable(
                        f"Chromium failed to render chart '{item_id}' even as a code card."
                    )
                png_bytes = (Path(td) / fname).read_bytes()
                uri = "data:image/png;base64," + base64.b64encode(png_bytes).decode("ascii")
                results[item_id] = uri
                key = id_to_key.get(item_id)
                if key:
                    if len(_PNG_DATA_URI_CACHE) >= _PNG_CACHE_MAX:
                        _PNG_DATA_URI_CACHE.pop(next(iter(_PNG_DATA_URI_CACHE)))
                    _PNG_DATA_URI_CACHE[key] = uri

    return results


def clear_png_cache() -> None:
    """Clear the content-hash PNG data-URI cache (useful for tests)."""
    _PNG_DATA_URI_CACHE.clear()
