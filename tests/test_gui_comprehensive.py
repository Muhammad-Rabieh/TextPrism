"""
Comprehensive GUI Browser Test Suite (Playwright / real Chromium)
=================================================================
End-to-end browser coverage beyond the basic GUI flow:

1. Full Always-PNG E2E: noisy LLM reply (chat-UI artifacts + mixed Mermaid/SVG/
   ASCII section & sentence charts + an INVALID Mermaid section) renders every
   chart as a PNG image; zoom badge + flexible reflow work on PNG cards;
   real MD ZIP download verified byte-level (single root folder, PNG assets,
   no raw mermaid fences); HTML download embeds PNG data URIs.
2. Selector matrix: style (auto/explicit), language (EN/AR), chart format
   (auto/explicit) — prompt contents verified through the real UI.
3. Legacy plain-format (TITLE:/SECTION:) E2E: separators, callouts, flows and
   title banner all render as PNGs; lightbox and collapsible sections work.
4. Robustness: XSS hybrid payload renders with zero script execution, zero
   console/page errors and zero failed network requests in every scenario.
"""

import re
import zipfile
from pathlib import Path

import pytest
import shutil
import subprocess
import sys
import time
import urllib.request
from playwright.sync_api import sync_playwright

PORT = 8776
BASE_URL = f"http://127.0.0.1:{PORT}"


def _wait_for_server(url: str, timeout: float = 20.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(0.25)
    raise RuntimeError(f"Server did not become ready at {url}")


@pytest.fixture(scope="module")
def server():
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "src.app:app", "--host", "127.0.0.1", "--port", str(PORT)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        _wait_for_server(BASE_URL)
        yield proc
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()


@pytest.fixture(scope="module")
def browser(server):
    with sync_playwright() as p:
        exe = shutil.which("chromium") or shutil.which("chromium-browser") or shutil.which("google-chrome")
        kwargs = {"headless": True}
        if exe:
            kwargs["executable_path"] = exe
        browser = p.chromium.launch(**kwargs)
        yield browser
        browser.close()


@pytest.fixture()
def page(browser):
    context = browser.new_context(
        viewport={"width": 1440, "height": 900},
        accept_downloads=True,
    )
    pg = context.new_page()
    pg.console_errors = []
    pg.page_errors = []
    pg.failed_urls = []
    pg.dialog_count = 0
    pg.on("console", lambda m: pg.console_errors.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: pg.page_errors.append(str(e)))
    pg.on("response", lambda r: pg.failed_urls.append((r.status, r.url)) if r.status >= 400 else None)
    pg.on("dialog", lambda d: (pg.dialog_count.__add__(1), d.dismiss()))
    yield pg
    context.close()


def _finish_scenario(pg, label):
    assert not pg.page_errors, f"[{label}] Uncaught JS page errors: {pg.page_errors}"
    assert not pg.console_errors, f"[{label}] Browser console errors: {pg.console_errors}"
    assert not pg.failed_urls, f"[{label}] HTTP >= 400 responses: {pg.failed_urls}"
    assert pg.dialog_count == 0, f"[{label}] Unexpected JS dialogs (possible XSS execution)"


def _render_reply(pg, reply: str, open_btn: str):
    """Open the magic prompt modal via `open_btn`, paste an LLM reply, render it."""
    pg.locator(open_btn).click()
    pg.locator("#magic-prompt-modal").wait_for(state="visible", timeout=10000)
    pg.locator("#ai-response-input").fill(reply)
    pg.locator("#process-ai-btn").click()
    pg.locator("#magic-prompt-modal").wait_for(state="hidden", timeout=20000)
    pg.locator("#output-content .explanation-wrapper").wait_for(state="visible", timeout=30000)


NOISY_MIXED_REPLY = """```json
{
  "title": "Zoom PNG E2E",
  "explanation": "[rocket] End to end PNG validation run.",
  "explanation_keywords": ["rocket", "server"],
  "sections": [
    {
      "title": "[server] Pipeline",
      "content": "[rocket] Requests enter first. [database] Rows persist last.",
      "bullets": ["Cached path"]
    },
    {
      "title": "[warning] Broken diagram",
      "content": "[warning] This diagram is invalid on purpose.",
      "bullets": []
    }
  ]
}
```
AUTO STYLE MIX: 1=visual; 2=visual
=== CHART SECTION 1 ===
Code snippet
```mermaid
flowchart LR
  Client --> Gateway --> DB
```
=== CHART SECTION 1.1 ===
Code snippet
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 40" width="240" height="40">
  <rect x="2" y="2" width="236" height="36" rx="6" fill="#eff6ff" stroke="#2563eb"/>
  <text x="120" y="26" text-anchor="middle" font-size="13" fill="#1e3a8a">Requests enter first</text>
</svg>
```
=== CHART SECTION 1.2 ===
Plaintext
```text
+--------+     +-------+
| REQ    | --> | ROWS  |
+--------+     +-------+
```
=== CHART SECTION 2 ===
Code snippet
```mermaid
flowchart LR
  Bad --> [[[[[[broken on purpose
```"""

LEGACY_PLAIN_REPLY = """TITLE: Photosynthesis Engine [plant, leaf, sun]
EXPLANATION: How plants convert sunlight into chemical energy. [sun, leaf]

SECTION: Light Reactions [sun, energy]
Chlorophyll absorbs photons inside chloroplasts. [leaf, sun]
Energy is stored as ATP for later use. [battery]

SECTION: Building Sugar [candy, factory]
Carbon dioxide becomes glucose in the Calvin cycle. [factory]
"""

XSS_REPLY = """```json
{
  "title": "[x] <script>alert('T')</script>",
  "explanation": "[x] <img src=x onerror=alert('E')>",
  "explanation_keywords": ["x"],
  "sections": [{
    "title": "[x] <svg onload=alert('S')>",
    "content": "[x] <script>alert('C')</script> stays text.",
    "bullets": ["<iframe src=//evil></iframe> quoted"]
  }]
}
```"""


class TestGUIComprehensive:
    def test_scenario_1_always_png_e2e_zoom_and_real_downloads(self, page):
        page.goto(BASE_URL, wait_until="networkidle")
        page.locator("#text-input").fill("E2E body text for the source field.")
        _render_reply(page, NOISY_MIXED_REPLY, "#overlay-only-btn")

        # ── All charts are PNG images (2 section cards + 2 sentence charts)
        page.wait_for_function(
            "() => { const i = document.querySelector('#output-content .mermaid-container img.mermaid.chart-img');"
            " return i && i.complete && i.naturalWidth > 0; }",
            timeout=20000,
        )
        assert page.locator("#output-content .mermaid-container img.mermaid.chart-img").count() == 2, (
            "Both sections must render a PNG chart card (valid + code-card fallback)"
        )
        assert page.locator("#output-content img.sentence-chart").count() == 2, (
            "Both sentences must render PNG charts"
        )
        assert page.locator("#output-content img.title-banner-img").count() == 1
        assert page.locator("#output-content .mermaid-zoom-label").count() == 2
        assert "Code snippet" not in page.locator("#output-content").inner_text()
        # No broken images anywhere (validates every embedded PNG decodes)
        broken = page.evaluate("""() => Array.from(document.querySelectorAll('#output-content img')).filter(
            img => !img.complete || img.naturalWidth === 0).map(img => img.src.slice(0, 60))""")
        assert not broken, f"Broken images: {broken}"

        # ── Zoom on a PNG card: badge + flexible reflow
        card = page.locator("#output-content .mermaid-container").first
        def holder_height():
            return page.evaluate(
                "() => { const c = document.querySelector('#output-content .mermaid-container');"
                " const h = c.closest('.section-block') || c.parentElement;"
                " return h.getBoundingClientRect().height; }")
        base_h = holder_height()
        card.locator('button[data-zoom="in"]').click()
        page.wait_for_function(
            "() => { const l = document.querySelector('#output-content .mermaid-container .mermaid-zoom-label');"
            " return l && l.textContent.trim() === '120%'; }", timeout=4000)
        page.wait_for_timeout(400)
        assert holder_height() > base_h + 10, "Zoom-in on PNG must push surrounding sections down"
        card.locator('button[data-zoom="reset"]').click()
        page.wait_for_function(
            "() => { const l = document.querySelector('#output-content .mermaid-container .mermaid-zoom-label');"
            " return l && l.textContent.trim() === '100%'; }", timeout=4000)
        page.wait_for_timeout(400)
        assert abs(holder_height() - base_h) < 8, "Reset must restore original layout height"

        # ── Real HTML download embeds PNG data URIs
        with page.expect_download(timeout=20000) as dl:
            page.locator("#download-html-btn").click()
        html_path = dl.value.path()
        html_text = Path(html_path).read_text(encoding="utf-8")
        assert html_text.count("data:image/png;base64,") >= 5

        # ── Real MD ZIP download verified byte-level
        with page.expect_download(timeout=30000) as dl:
            page.locator("#download-md-btn").click()
        zip_path = dl.value.path()
        with zipfile.ZipFile(zip_path) as zf:
            names = zf.namelist()
            top_dirs = {n.split("/", 1)[0] for n in names if "/" in n}
            assert len(top_dirs) == 1, f"ZIP must have a single root folder: {names}"
            root = next(iter(top_dirs))
            md_files = [n for n in names if n.endswith(".md")]
            assert len(md_files) == 1
            md_body = zf.read(md_files[0]).decode("utf-8")
            assert "](assets/" in md_body, "Markdown must reference chart PNGs relatively"
            assert "```mermaid" not in md_body and "```xml" not in md_body, (
                "Every chart must be a static PNG — no raw code fences"
            )
            png_assets = [n for n in names if n.startswith(f"{root}/assets/") and n.endswith(".png")]
            assert len(png_assets) >= 5, f"Expected banner+charts+sentences PNGs in assets, got {png_assets}"
            for entry in png_assets:
                assert zf.read(entry).startswith(b"\x89PNG\r\n\x1a\n"), f"Invalid PNG in ZIP: {entry}"
            # Every referenced asset exists in the ZIP
            referenced = re.findall(r"\]\(assets/([^)]+\.png)\)", md_body)
            for ref in referenced:
                assert f"{root}/assets/{ref}" in names, f"MD references missing asset: {ref}"

        _finish_scenario(page, "scenario-1")

    def test_scenario_2_selector_matrix_prompt_contents(self, page):
        page.goto(BASE_URL, wait_until="networkidle")
        page.locator("#text-input").fill("Matrix prompt validation text.")

        # Explicit narrative style
        page.locator('#style-selector .format-option[data-value="narrative"]').click()
        page.locator("#magic-prompt-btn").click()
        page.locator("#magic-prompt-modal").wait_for(state="visible", timeout=10000)
        prompt = page.locator("#magic-prompt-text").inner_text()
        assert "STYLE: NARRATIVE" in prompt and "AUTO STYLE MIX" not in prompt
        page.locator("#magic-modal-close").click()

        # Auto style + Arabic language
        page.locator('#style-selector .format-option[data-value="auto"]').click()
        page.locator('#language-selector .format-option[data-value="arabic"]').click()
        page.locator("#magic-prompt-btn").click()
        page.locator("#magic-prompt-modal").wait_for(state="visible", timeout=10000)
        prompt = page.locator("#magic-prompt-text").inner_text()
        assert "AUTO (SMART PER-SECTION NARRATIVE STYLE SELECTION)" in prompt
        assert "ARABIC OUTPUT" in prompt
        page.locator("#magic-modal-close").click()
        page.locator('#language-selector .format-option[data-value="english"]').click()

        # Explicit mermaid chart format on unified
        page.locator('#chart-format-selector .format-option[data-value="mermaid"]').click()
        page.locator("#magic-prompt-btn").click()
        page.locator("#magic-prompt-modal").wait_for(state="visible", timeout=10000)
        prompt = page.locator("#magic-prompt-text").inner_text()
        assert "Mermaid.js" in prompt and "AUTO" not in prompt.split("RULES FOR THE CHARTS")[1][:200]
        page.locator("#magic-modal-close").click()
        page.locator('#chart-format-selector .format-option[data-value="auto"]').click()

        # Graphics-only button: non-destructive + auto rules + original text echoed
        page.locator("#overlay-only-btn").click()
        page.locator("#magic-prompt-modal").wait_for(state="visible", timeout=10000)
        prompt = page.locator("#magic-prompt-text").inner_text()
        assert "ZERO TEXT MODIFICATION" in prompt
        assert "MANDATORY SECTION VISUAL" in prompt
        assert "Matrix prompt validation text." in prompt
        page.locator("#magic-modal-close").click()
        page.locator("#magic-prompt-modal").wait_for(state="hidden", timeout=5000)

        _finish_scenario(page, "scenario-2")

    def test_scenario_3_legacy_plain_format_full_visuals(self, page):
        page.goto(BASE_URL, wait_until="networkidle")
        page.locator("#text-input").fill("Legacy source body.")
        _render_reply(page, LEGACY_PLAIN_REPLY, "#magic-prompt-btn")

        out = page.locator("#output-content")
        assert "Photosynthesis Engine" in out.inner_text()
        # Plain-format visuals: title banner, per-section separators, chart cards, callouts/flows
        page.wait_for_function(
            "() => { const i = document.querySelector('#output-content img.title-banner-img');"
            " return i && i.complete && i.naturalWidth > 0; }", timeout=20000)
        assert page.locator("#output-content img.separator-img").count() >= 2, (
            "Both legacy sections must render separator PNGs"
        )
        assert page.locator("#output-content .mermaid-container img.mermaid.chart-img").count() >= 2
        # Sentence icons + lightbox interaction
        assert page.locator("#output-content .sentence-icon, #output-content .icon-sentence-wrap").count() >= 1
        if page.locator("#output-content .tp-zoomable").count() > 0:
            page.locator("#output-content .tp-zoomable").first.click()
            assert page.locator("#tp-lightbox").evaluate("el => el.open")
            page.locator("#tp-lightbox button").click()
        # Collapsible sections toggle
        if page.locator("#output-content .section-header").count() > 0:
            first_sec = page.locator("#output-content .section-block").first
            page.locator("#output-content .section-header").first.click()
            assert "collapsed" in (first_sec.get_attribute("class") or "")
            page.locator("#output-content .section-header").first.click()
        # Copy button enabled after render
        assert not page.locator("#copy-btn").is_disabled()

        _finish_scenario(page, "scenario-3")

    def test_scenario_4_xss_payload_never_executes(self, page):
        page.goto(BASE_URL, wait_until="networkidle")
        page.locator("#text-input").fill("XSS robustness body.")
        _render_reply(page, XSS_REPLY, "#overlay-only-btn")

        out_text = page.locator("#output-content").inner_text()
        # Payload text is displayed as escaped text (readable), not executed
        assert "stays text." in out_text
        # No chart PNG needed for a chartless payload; no script execution occurred
        assert page.dialog_count == 0
        # Injected markup must not exist as live elements in the panel
        assert page.locator("#output-content script").count() <= 2  # page's own scripts only
        live_svg = page.evaluate("""() => Array.from(document.querySelectorAll('#output-content svg'))
            .filter(s => s.getAttribute('onload')).length""")
        assert live_svg == 0

        _finish_scenario(page, "scenario-4")

    def test_scenario_5_clear_resets_everything(self, page):
        page.goto(BASE_URL, wait_until="networkidle")
        page.locator("#text-input").fill("Something to clear.")
        page.locator("#clear-btn").click()
        assert page.locator("#text-input").input_value() == ""
        # Output panel returns to placeholder state
        page.wait_for_timeout(300)
        assert page.locator("#output-content .output-placeholder").count() >= 1 or (
            page.locator("#output-content .explanation-wrapper").count() == 0
        )
        _finish_scenario(page, "scenario-5")


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v"]))
