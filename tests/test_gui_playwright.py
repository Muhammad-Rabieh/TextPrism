"""
Comprehensive End-to-End GUI Tests using Playwright (Real Chromium Browser)
===========================================================================
Starts a live uvicorn server and tests every user-facing GUI interaction:
1. Homepage load, zero console/page errors, zero broken <img> tags
2. Language selector (EN / AR), Style pills, Chart format pills
3. "Add Graphics Only (Keep Text)" button -> /explain -> renders full visual UI
   with hero icons, sentence icons, lightbox zoom, collapsible sections,
   original text preserved, and export buttons enabled
4. "Explain & Map with AI" button -> opens Magic Prompt modal with
   PREFERRED VISUAL KEYWORDS -> pastes hybrid AI response -> renders Mermaid
   and rich visual output
5. Clear button resets input
"""

import shutil
import subprocess
import sys
import time
import urllib.request
from playwright.sync_api import sync_playwright

PORT = 8771
BASE_URL = f"http://127.0.0.1:{PORT}"


def wait_for_server(url: str, timeout: float = 15.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(0.25)
    raise RuntimeError(f"Server did not become ready at {url}")


def run_gui_tests() -> None:
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "src.app:app", "--host", "127.0.0.1", "--port", str(PORT)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        wait_for_server(BASE_URL)
        with sync_playwright() as p:
            exe = shutil.which("chromium") or shutil.which("chromium-browser") or shutil.which("google-chrome")
            launch_kwargs = {"headless": True}
            if exe:
                launch_kwargs["executable_path"] = exe
            browser = p.chromium.launch(**launch_kwargs)
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            page = context.new_page()

            console_errors = []
            page_errors = []
            failed_urls = []
            page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
            page.on("pageerror", lambda err: page_errors.append(str(err)))
            page.on("response", lambda resp: failed_urls.append((resp.status, resp.url)) if resp.status >= 400 else None)

            # 1. Load Homepage
            page.goto(BASE_URL, wait_until="networkidle")
            assert "TextPrism" in page.title() or page.locator("h1").inner_text()
            assert page.locator("#overlay-only-btn").is_visible(), "Add Graphics Only button missing"
            assert page.locator("#magic-prompt-btn").is_visible(), "Explain & Map with AI button missing"

            # Verify no broken images on homepage
            broken_home = page.evaluate("""() => {
                return Array.from(document.querySelectorAll('img')).filter(
                    img => !img.complete || img.naturalWidth === 0
                ).map(img => img.src);
            }""")
            assert not broken_home, f"Broken images on homepage: {broken_home}"
            print("PASS [1/5] Homepage loaded with 0 broken images")

            # 2. Test Language, Style, and Chart Format selectors (Auto active by default)
            assert "active" in (
                page.locator('#chart-format-selector .format-option[data-value="auto"]').get_attribute("class") or ""
            ), "Auto chart format should be active by default"
            assert "active" in (
                page.locator('#style-selector .format-option[data-value="auto"]').get_attribute("class") or ""
            ), "Auto style should be active by default"

            page.locator('#language-selector .format-option[data-value="arabic"]').click()
            assert "active" in page.locator('#language-selector .format-option[data-value="arabic"]').get_attribute("class")
            page.locator('#language-selector .format-option[data-value="english"]').click()

            page.locator('#chart-format-selector .format-option[data-value="mermaid"]').click()
            assert "active" in page.locator('#chart-format-selector .format-option[data-value="mermaid"]').get_attribute("class")
            page.locator('#chart-format-selector .format-option[data-value="auto"]').click()
            assert "active" in page.locator('#chart-format-selector .format-option[data-value="auto"]').get_attribute("class")

            page.locator('#style-selector .format-option[data-value="narrative"]').click()
            assert "active" in page.locator('#style-selector .format-option[data-value="narrative"]').get_attribute("class")
            page.locator('#style-selector .format-option[data-value="auto"]').click()
            assert "active" in page.locator('#style-selector .format-option[data-value="auto"]').get_attribute("class")
            print("PASS [2/5] Language, Style, and Chart Format selectors work (Auto defaults verified)")

            # 3. Test "Add Graphics Only (Keep Text)" -> opens Magic Prompt modal with non-destructive Auto prompt -> renders via /render-magic
            sample_text = (
                "The human heart pumps oxygenated blood through four chambers. "
                "Photosynthesis converts sunlight and water into glucose in plant leaves."
            )
            page.locator("#text-input").fill(sample_text)
            page.locator("#overlay-only-btn").click()

            page.locator("#magic-prompt-modal").wait_for(state="visible", timeout=10000)
            go_prompt = page.locator("#magic-prompt-text").inner_text()
            assert "ZERO TEXT MODIFICATION" in go_prompt, "Graphics-only prompt missing non-destructive rule"
            assert "MANDATORY SECTION VISUAL" in go_prompt, "Graphics-only prompt missing Auto smart chart rules"
            assert "PREFERRED VISUAL KEYWORDS" in go_prompt, "Graphics-only prompt missing L1 lexicon keywords"
            assert sample_text in go_prompt, "Graphics-only prompt missing original text"

            # Simulate LLM returning verbatim sentences with mixed section Mermaid + sentence SVG.
            # The reply includes chat-UI copy artifacts ("Code snippet") to prove the parser
            # never misclassifies a chart because of pasted wrapper noise.
            llm_graphics_only_reply = """```json
{
  "title": "Heart and Photosynthesis",
  "explanation": "[heart] The human heart pumps oxygenated blood through four chambers.",
  "explanation_keywords": ["heart", "blood", "plant", "sun"],
  "sections": [
    {
      "title": "[heart] Circulation & Photosynthesis",
      "content": "[heart] The human heart pumps oxygenated blood through four chambers. [plant] Photosynthesis converts sunlight and water into glucose in plant leaves.",
      "bullets": []
    }
  ]
}
```
AUTO STYLE MIX: 1=visual
=== CHART SECTION 1 ===
Code snippet
```mermaid
flowchart LR
  Heart[Heart] --> Blood[Oxygenated Blood]
  Sun[Sunlight] --> Leaf[Plant Leaves] --> Glucose[Glucose]
```
=== CHART SECTION 1.2 ===
Code snippet
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 50" width="240" height="50">
  <rect x="4" y="4" width="232" height="42" rx="8" fill="#f0fdf4" stroke="#16a34a"/>
  <text x="120" y="30" text-anchor="middle" font-size="13" fill="#166534">Sunlight + H2O -> Glucose</text>
</svg>
```"""
            page.locator("#ai-response-input").fill(llm_graphics_only_reply)
            page.locator("#process-ai-btn").click()
            page.locator("#magic-prompt-modal").wait_for(state="hidden", timeout=10000)

            page.locator("#output-content .explanation-wrapper").wait_for(state="visible", timeout=15000)
            out_text = page.locator("#output-content").inner_text()
            assert "human heart pumps oxygenated blood" in out_text
            assert "Photosynthesis converts sunlight" in out_text

            # Check hero icon / sentence icons / interactive controls
            assert page.locator("#output-content .icon-hero-wrap, #output-content .sentence-icon").count() >= 1, (
                "Expected hero or sentence icons in Add Graphics Only output"
            )
            # Always-PNG: section chart is a content-sized 2x PNG data-URI image
            page.wait_for_function(
                "() => { const i = document.querySelector('#output-content .mermaid-container img.mermaid.chart-img');"
                " return i && i.complete && i.naturalWidth > 0 && i.naturalHeight > 0; }",
                timeout=20000,
            )
            # Sentence-level mixed charts are PNG images too
            assert page.locator("#output-content img.sentence-chart").count() >= 1, (
                "Expected sentence-level PNG chart in Add Graphics Only output"
            )
            assert "Code snippet" not in page.locator("#output-content").inner_text(), (
                "Chat-UI noise lines leaked into rendered output"
            )
            # ── Chart zoom: ratio label, flexible reflow, in/out/below-100%/reset ──
            first_chart = page.locator("#output-content .mermaid-container").first

            def chart_state():
                return page.evaluate("""() => {
                    const c = document.querySelector('#output-content .mermaid-container');
                    if (!c) return null;
                    const stage = c.querySelector('.mermaid-stage');
                    const label = c.querySelector('.mermaid-zoom-label');
                    const node = c.querySelector('.mermaid');
                    const holder = c.closest('.section-block') || c.parentElement;
                    return {
                        transform: node ? (node.style.transform || '') : '',
                        stageHeight: stage ? (stage.style.height || '') : '',
                        label: label ? label.textContent.trim() : '',
                        holderHeight: holder ? holder.getBoundingClientRect().height : 0,
                    };
                }""")

            def wait_label(text, timeout=4000):
                page.wait_for_function(
                    "(t) => { const l = document.querySelector('#output-content .mermaid-container .mermaid-zoom-label');"
                    " return l && l.textContent.trim() === t; }",
                    arg=text, timeout=timeout,
                )
                page.wait_for_timeout(400)  # let the 250ms height transition settle

            st0 = chart_state()
            assert st0 and st0["label"] == "100%", f"Zoom label should start at 100%: {st0}"
            assert not st0["transform"], f"No transform expected at 100%: {st0}"
            base_h = st0["holderHeight"]

            # Zoom in x1 → 120%, section grows (flexible reflow)
            first_chart.locator('.mermaid-controls button[data-zoom="in"]').click()
            wait_label("120%")
            st = chart_state()
            assert "scale(1.2)" in st["transform"], f"Expected scale(1.2): {st}"
            h120 = st["holderHeight"]
            assert h120 > base_h + 10, f"Zoom-in should push surrounding sections down: {h120} !> {base_h}"

            # Zoom in x2 → 140%, keeps growing (buttons stay clickable above scaled chart)
            first_chart.locator('.mermaid-controls button[data-zoom="in"]').click()
            wait_label("140%")
            st = chart_state()
            assert "scale(1.4)" in st["transform"], f"Expected scale(1.4): {st}"
            h140 = st["holderHeight"]
            assert h140 > h120 + 10, f"Second zoom-in should grow further: {h140} !> {h120}"

            # Zoom out → 120%, section shrinks
            first_chart.locator('.mermaid-controls button[data-zoom="out"]').click()
            wait_label("120%")
            st = chart_state()
            h120b = st["holderHeight"]
            assert h120b < h140 - 10, f"Zoom-out should reclaim space: {h120b} !< {h140}"

            # Zoom out below 100% → 80%, section shrinks below base
            first_chart.locator('.mermaid-controls button[data-zoom="out"]').click()
            wait_label("100%")
            first_chart.locator('.mermaid-controls button[data-zoom="out"]').click()
            wait_label("80%")
            page.wait_for_timeout(350)  # height transition settle
            st = chart_state()
            assert "scale(0.8)" in st["transform"], f"Expected scale(0.8): {st}"
            assert st["holderHeight"] < base_h - 5, (
                f"Zoom below 100% should shrink the section: {st['holderHeight']} !< {base_h}"
            )

            # Reset → 100%, transform cleared, layout returns to base
            first_chart.locator('.mermaid-controls button[data-zoom="reset"]').click()
            wait_label("100%")
            page.wait_for_timeout(350)
            st = chart_state()
            assert not st["transform"], f"Reset should clear transform: {st}"
            assert not st["stageHeight"], f"Reset should clear explicit stage height: {st}"
            assert abs(st["holderHeight"] - base_h) < 8, (
                f"Reset should restore original section height: {st['holderHeight']} vs {base_h}"
            )
            assert not page.locator("#download-html-btn").is_disabled(), "Download HTML should be enabled"
            assert not page.locator("#download-md-btn").is_disabled(), "Download MD should be enabled"
            assert not page.locator("#copy-btn").is_disabled(), "Copy button should be enabled"

            # Verify no broken images in rendered output
            broken_out = page.evaluate("""() => {
                return Array.from(document.querySelectorAll('#output-content img')).filter(
                    img => !img.complete || img.naturalWidth === 0
                ).map(img => img.src);
            }""")
            assert not broken_out, f"Broken images in Add Graphics Only output: {broken_out}"

            # Test collapsible section & lightbox if present
            if page.locator("#output-content .section-header").count() > 0:
                first_sec = page.locator("#output-content .section-block").first
                page.locator("#output-content .section-header").first.click()
                assert "collapsed" in (first_sec.get_attribute("class") or ""), "Section should toggle collapsed"
                page.locator("#output-content .section-header").first.click()

            if page.locator("#output-content .tp-zoomable").count() > 0:
                page.locator("#output-content .tp-zoomable").first.click()
                assert page.locator("#tp-lightbox").evaluate("el => el.open"), "Lightbox should open on click"
                assert len(page.locator("#tp-lightbox-stage").inner_html().strip()) > 0, "Lightbox stage should not be empty"
                page.locator("#tp-lightbox button").click()

            print("PASS [3/5] Add Graphics Only (Keep Text) LLM prompt + rich visual render works")

            # 4. Test "Explain & Map with AI" workflow
            page.locator("#magic-prompt-btn").click()
            page.locator("#magic-prompt-modal").wait_for(state="visible", timeout=10000)
            prompt_text = page.locator("#magic-prompt-text").inner_text()
            assert len(prompt_text) > 300, "Magic prompt too short"
            assert "PREFERRED VISUAL KEYWORDS" in prompt_text, "L1 vocab injection missing from GUI prompt"

            hybrid_reply = """TITLE: Photosynthesis Engine [plant, leaf, sun]
EXPLANATION: How plants convert sunlight into chemical energy. [sun, leaf]

SECTION: Light Reactions [sun, energy, water]
Plants absorb photons using chlorophyll. [leaf, sun]

[CHART: mermaid]
flowchart LR
  Sun((Sunlight)) --> Leaf[Chloroplast]
  Leaf --> Glucose[Glucose]
[/CHART]
"""
            page.locator("#ai-response-input").fill(hybrid_reply)
            page.locator("#process-ai-btn").click()
            page.locator("#magic-prompt-modal").wait_for(state="hidden", timeout=10000)
            assert "Photosynthesis Engine" in page.locator("#output-content").inner_text()
            print("PASS [4/5] Explain & Map with AI modal + render-magic workflow works")

            # 5. Test Clear button
            page.locator("#clear-btn").click()
            assert page.locator("#text-input").input_value() == "", "Clear button did not clear textarea"
            assert not page_errors, f"Uncaught JS page errors: {page_errors}"
            assert not failed_urls, f"HTTP >= 400 responses: {failed_urls}"
            assert not console_errors, f"Browser console errors: {console_errors}"
            print("PASS [5/5] Clear button works, 0 JS page errors, 0 console errors")

            browser.close()
    finally:
        proc.terminate()
        proc.wait(timeout=5)


if __name__ == "__main__":
    run_gui_tests()
    print("\nALL PLAYWRIGHT GUI TESTS PASSED!")
