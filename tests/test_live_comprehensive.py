"""
TextPrism — Comprehensive Live Test Suite
Simulates both human user flows and LLM integration flows
against a live FastAPI server.

Run:
    python tests/test_live_comprehensive.py
"""
import json
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request

BASE = "http://127.0.0.1:8766"
PASS = []
FAIL = []


def get(path):
    with urllib.request.urlopen(BASE + path, timeout=15) as r:
        return r.status, r.read().decode("utf-8", errors="replace")


def post_json(path, data):
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, r.read().decode("utf-8", errors="replace")


def post_form(path, data):
    req = urllib.request.Request(
        BASE + path,
        data=urllib.parse.urlencode(data).encode(),
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, r.read().decode("utf-8", errors="replace")


def check(name, cond, detail=""):
    if cond:
        PASS.append(name)
        print(f"  \u2705 {name}")
    else:
        FAIL.append(name)
        print(f"  \u274c {name}" + (f": {detail}" if detail else ""))


def run_tests():
    print("\n" + "=" * 56)
    print("   TEXTPRISM \u2014 COMPREHENSIVE LIVE TEST SUITE")
    print("=" * 56)

    # ── A. HUMAN USER FLOWS ────────────────────────────────
    print("\n\U0001f4cb A. HUMAN USER FLOWS")

    print("\n  [A1] Homepage")
    st, html = get("/")
    check("A1.1 Homepage 200 OK", st == 200)
    check("A1.2 Brand in page", "TextPrism" in html)
    check("A1.3 Main form present", "<form" in html)
    check("A1.4 Textarea present", "textarea" in html.lower())

    print("\n  [A2] /explain \u2014 Heart anatomy (English)")
    heart_text = (
        "The human heart is a muscular organ that pumps oxygenated blood. "
        "It has four chambers: left ventricle, right ventricle, left atrium, "
        "and right atrium. The heart beats 72 times per minute at rest."
    )
    st, ex = post_form("/explain", {"text": heart_text, "language": "english"})
    check("A2.1 /explain 200 OK", st == 200)
    check("A2.2 Substantial content returned", len(ex) > 500)
    check("A2.3 Topic keyword in output", "heart" in ex.lower())
    check("A2.4 L3 Hero icon wrapper (.icon-hero-wrap)", "icon-hero-wrap" in ex)
    check("A2.5 L4 Lightbox (#tp-lightbox)", "tp-lightbox" in ex)
    check("A2.6 L4 Scroll animations (IntersectionObserver)", "IntersectionObserver" in ex)
    check("A2.7 L5 Theme CSS variables (--accent:)", "--accent:" in ex)
    check(
        "A2.8 L6 Magazine layout variant",
        any(c in ex for c in ["layout-hero-left", "layout-diagram-top", "layout-callout-split"]),
    )
    check("A2.9 Mermaid.js included", "mermaid" in ex.lower())
    check(
        "A2.10 Collapsible sections",
        "collapsed" in ex or "collapsible" in ex.lower() or "details" in ex.lower(),
    )

    print("\n  [A3] /explain \u2014 Arabic RTL")
    ar_text = "\u0627\u0644\u0642\u0644\u0628 \u0639\u0636\u0648 \u0639\u0636\u0644\u064a \u064a\u0636\u062e \u0627\u0644\u062f\u0645 \u0627\u0644\u0645\u0624\u0643\u0633\u062c \u0639\u0628\u0631 \u0627\u0644\u062c\u0633\u0645. \u0644\u0647 \u0623\u0631\u0628\u0639 \u062d\u062c\u0631\u0627\u062a \u0631\u0626\u064a\u0633\u064a\u0629."
    st, ar_ex = post_form("/explain", {"text": ar_text, "language": "arabic"})
    check("A3.1 Arabic 200 OK", st == 200)
    check(
        "A3.2 RTL direction in output",
        "rtl" in ar_ex.lower() or 'dir="rtl"' in ar_ex or "arabic" in ar_ex.lower(),
    )

    print("\n  [A4] /explain \u2014 Science/DNA topic")
    sci_text = (
        "DNA is a double-helix molecule encoding genetic information in four "
        "nucleotide bases: adenine, thymine, cytosine, guanine."
    )
    st, sci_ex = post_form("/explain", {"text": sci_text, "language": "english"})
    check("A4.1 Science /explain 200 OK", st == 200)
    check("A4.2 Theme injected", "--accent:" in sci_ex)
    check("A4.3 Hero icon present", "icon-hero-wrap" in sci_ex)

    print("\n  [A5] /explain \u2014 Space/cosmos topic")
    sp_text = (
        "Black holes are regions of spacetime where gravity is so strong that nothing, "
        "not even light, can escape. They form when massive stars collapse."
    )
    st, sp_ex = post_form("/explain", {"text": sp_text, "language": "english"})
    check("A5.1 Space /explain 200 OK", st == 200)
    check("A5.2 Output has visual content", len(sp_ex) > 500)

    # ── B. LLM INTEGRATION FLOWS ──────────────────────────
    print("\n\U0001f4cb B. LLM INTEGRATION FLOWS")

    print("\n  [B1] /magic-prompt/unified \u2014 Prompt quality")
    for fmt in ("mermaid", "ascii"):
        st, mp = post_json(
            "/magic-prompt/unified",
            {
                "text": "Explain backpropagation in neural networks.",
                "chart_format": fmt,
                "style": "visual",
                "language": "english",
            },
        )
        prompt = json.loads(mp).get("prompt", "")
        check(f"B1.1 Prompt generated ({fmt})", st == 200 and len(prompt) > 500)
        check(f"B1.2 L1 PREFERRED VISUAL KEYWORDS in prompt ({fmt})", "PREFERRED VISUAL KEYWORDS" in prompt)
        kws_section = prompt.split("PREFERRED VISUAL KEYWORDS")[-1][:300]
        check(
            f"B1.3 Multiple lexicon keywords listed ({fmt})",
            len(re.findall(r"\b\w{3,}\b", kws_section)) >= 10,
        )

    print("\n  [B2] /render-magic \u2014 LLM hybrid outputs (3 topics)")
    llm_docs = {
        "Biology": (
            "TITLE: Cell Division [dna, cell, nucleus]\n"
            "EXPLANATION: How cells replicate through mitosis. [cell, dna]\n"
            "SECTION: Prophase [dna, chromosome]\n"
            "Chromatin condenses into visible chromosomes. [chromosome, nucleus]\n"
            "[CHART: mermaid]\n"
            "flowchart TD\n  G1[Growth] --> S[DNA Synthesis]\n  S --> M[Mitosis]\n  M --> G1\n"
            "[/CHART]\n"
            "SECTION: Anaphase [chromosome]\n"
            "Chromatids are pulled to opposite poles. [spindle]\n"
        ),
        "Technology": (
            "TITLE: ML Pipeline [brain, robot, data]\n"
            "EXPLANATION: Steps in building a machine learning model. [brain, algorithm]\n"
            "SECTION: Data [database, data]\n"
            "Raw data is gathered from sources. [data, cloud]\n"
            "[SHAPE_IT: flowchart]\n"
            "Raw Data -> Clean -> Features -> Model -> Deploy\n"
            "[/SHAPE_IT]\n"
            "SECTION: Training [brain, neural]\n"
            "The model learns patterns by minimizing a loss function. [math]\n"
        ),
        "History": (
            "TITLE: Roman Empire [column, map, emperor]\n"
            "EXPLANATION: How Rome grew from city-state to empire. [shield]\n"
            "SECTION: Republic Era [building, senate]\n"
            "Rome was governed by elected senators for centuries. [senate, law]\n"
            "SECTION: Imperial Era [crown, emperor]\n"
            "Julius Caesar transformed Rome into an empire. [crown]\n"
        ),
    }
    for topic, llm_text in llm_docs.items():
        st, rm = post_form("/render-magic", {"data": llm_text, "language": "english"})
        title_word = llm_text.split("\n")[0].split(":")[1].strip().split("[")[0].strip()
        check(f"B2.1 render-magic 200 OK ({topic})", st == 200)
        check(f"B2.2 Title in output ({topic})", title_word in rm)
        check(f"B2.3 L3 Hero icon present ({topic})", "icon-hero-wrap" in rm)
        check(f"B2.4 L5 Theme CSS injected ({topic})", "--accent:" in rm)
        check(f"B2.5 L4 Lightbox present ({topic})", "tp-lightbox" in rm)
        check(
            f"B2.6 L6 Layout variant ({topic})",
            any(c in rm for c in ["layout-hero-left", "layout-diagram-top", "layout-callout-split"]),
        )

    print("\n  [B3] /magic-prompt/distill")
    st, dist = post_json(
        "/magic-prompt/distill",
        {
            "text": "The mitochondria is the powerhouse of the cell, generating ATP through oxidative phosphorylation.",
            "language": "english",
        },
    )
    check("B3.1 /distill 200 OK", st == 200)
    check("B3.2 Has prompt content", len(json.loads(dist).get("prompt", "")) > 100)

    print("\n  [B4] /magic-prompt/map")
    st, mp_map = post_json(
        "/magic-prompt/map",
        {"text": "Photosynthesis occurs in chloroplasts.", "language": "english"},
    )
    check("B4.1 /magic-prompt/map 200 OK", st == 200)
    check("B4.2 Has map prompt", len(json.loads(mp_map).get("prompt", "")) > 50)

    # ── C. ICON & LEXICON ─────────────────────────────────
    print("\n\U0001f4cb C. ICON & LEXICON FLOWS")
    test_words = [
        "heart", "brain", "rocket", "dna", "tree",
        "fire", "water", "sun", "moon", "code",
        "shield", "crown", "atom", "galaxy", "music",
    ]
    print(f"\n  [C1] /lookup/<word> \u2014 {len(test_words)} keywords")
    for word in test_words:
        st, lk = get(f"/lookup/{word}")
        data = json.loads(lk)
        check(
            f"C1 lookup '{word}' (type={data.get('type', '?')})",
            st == 200 and data.get("type") is not None,
        )

    print("\n  [C2] /lookup-many (batch)")
    st, lkm = post_form("/lookup-many", {"words": "galaxy,atom,forest,shield,crown"})
    results = json.loads(lkm)["results"]
    check("C2.1 lookup-many 5 results returned", len(results) == 5)
    check("C2.2 All results have type", all(r.get("type") for r in results))

    print("\n  [C3] /lexicon stats")
    st, lex = get("/lexicon")
    lex_data = json.loads(lex)
    check("C3.1 /lexicon 200 OK", st == 200)
    check("C3.2 clipart_keywords > 70k", lex_data.get("clipart_keywords", 0) > 70000)
    check("C3.3 emoji_keywords >= 300", lex_data.get("emoji_keywords", 0) >= 300)
    check("C3.4 heroicon_keywords >= 700", lex_data.get("heroicon_keywords", 0) >= 700)
    print(f"       Total vocab: {lex_data.get('total_vocabulary', '?'):,}")

    # ── D. ASCII SHAPE ENGINE ─────────────────────────────
    print("\n\U0001f4cb D. ASCII SHAPE ENGINE (/shape-it)")
    shapes = [
        ("box", "Hello World"),
        ("titled_box", "Title | Body text"),
        ("banner", "TextPrism"),
        ("callout", "Important!"),
        ("separator", "---"),
        ("flowchart", "Step1 -> Step2 -> Step3"),
        ("vertical_flow", "Top -> Middle -> Bottom"),
        ("hierarchy", "Root -> Child1, Child2"),
    ]
    for shape, content in shapes:
        st, sh = post_form("/shape-it", {"shape": shape, "content": content})
        data = json.loads(sh)
        check(f"D shape={shape}", st == 200 and len(data.get("ascii", "")) > 2)

    # ── E. EXPORT ─────────────────────────────────────────
    print("\n\U0001f4cb E. EXPORT FLOWS")
    export_text = (
        "TITLE: Export Test [document]\n"
        "EXPLANATION: Testing exports. [file]\n"
        "SECTION: Content [data]\n"
        "This is test content. [paper]\n"
    )
    st, md_resp = post_form("/export-md", {"text": export_text})
    check("E1 /export-md 200 OK", st == 200)
    check("E2 /export-md returns content (> 100 bytes)", len(md_resp) > 100)

    # ── F. EDGE CASES ─────────────────────────────────────
    print("\n\U0001f4cb F. EDGE CASES & ROBUSTNESS")

    print("\n  [F1] Empty/whitespace input")
    try:
        st, r = post_form("/explain", {"text": " ", "language": "english"})
        check("F1.1 Empty text — no 500 error", st != 500)
    except Exception as e:
        check("F1.1 Empty text — no 500 error", False, str(e)[:60])

    print("\n  [F2] XSS injection")
    xss_text = '<script>alert("xss")</script> The mitochondria is the powerhouse.'
    st, xss_r = post_form("/explain", {"text": xss_text, "language": "english"})
    check("F2.1 XSS /explain 200 OK", st == 200)
    check("F2.2 script tag escaped/removed in output", '<script>alert("xss")' not in xss_r)

    print("\n  [F3] Long text (robustness)")
    long_text = "The quick brown fox jumps over the lazy dog. " * 50
    st, long_r = post_form("/explain", {"text": long_text, "language": "english"})
    check("F3.1 Long text 200 OK", st == 200)
    check("F3.2 Long text returns content", len(long_r) > 100)

    print("\n  [F4] render-magic plain text (no tags)")
    plain = "TITLE: Simple\nEXPLANATION: Just text.\nSECTION: Words\nThis has no special tags."
    st, plain_r = post_form("/render-magic", {"data": plain, "language": "english"})
    check("F4.1 Plain render-magic 200 OK", st == 200)
    check("F4.2 Title rendered", "Simple" in plain_r)

    print("\n  [F5] Unknown word lookup (unicode fallback)")
    st, lk_rare = get("/lookup/xyzqwerty123")
    data_rare = json.loads(lk_rare)
    check("F5.1 Unknown word returns valid response", st == 200 and data_rare.get("type") is not None)
    check(
        "F5.2 Fallback type is known or none",
        data_rare.get("type") in ("unicode", "emoji", "clipart", "openmoji", "heroicon", "fallback", "default", "none"),
    )

    # ── SUMMARY ───────────────────────────────────────────
    total = len(PASS) + len(FAIL)
    pct = int(100 * len(PASS) / total) if total else 0
    print(f"\n{'=' * 56}")
    print(f"   RESULTS: {len(PASS)}/{total} PASSED ({pct}%)  |  {len(FAIL)} FAILED")
    print(f"{'=' * 56}")
    if FAIL:
        print("\n\u274c FAILURES:")
        for f in FAIL:
            print(f"   \u2022 {f}")
        return 1
    else:
        print("\n\U0001f389 ALL TESTS PASSED \u2014 TextPrism is fully operational!")
        return 0


if __name__ == "__main__":
    proc = subprocess.Popen(
        ["./venv/bin/python3", "-m", "uvicorn", "src.app:app", "--host", "127.0.0.1", "--port", "8766"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(40):
            try:
                urllib.request.urlopen(BASE + "/", timeout=2)
                break
            except Exception:
                time.sleep(0.3)
        code = run_tests()
    finally:
        proc.terminate()
        proc.wait(timeout=5)
    sys.exit(code)
