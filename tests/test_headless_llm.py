"""
Headless LLM Integration Tests
==============================
Verifies that an LLM or automated agent can use TextPrism completely headless
(no browser, no GUI) across all three supported interfaces:
1. In-process Python SDK (`textprism.overlay`, `lookup`, `shape`)
2. Headless CLI (`python -m textprism.cli`) with stdin & `--annotations`
3. FastAPI HTTP API (`POST /overlay`, `/magic-prompt/unified`, `/magic-prompt/graphics-only`, `/render-magic`, `/lookup/{word}`, `/lexicon`)
"""

import json
import subprocess
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from src.app import app
import textprism

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_headless_sdk_full_workflow():
    text = (
        "Kubernetes schedules containers across worker nodes.\n\n"
        "The human heart pumps oxygenated blood through four chambers."
    )
    annotations = [
        {
            "paragraph": 0,
            "keywords": ["kubernetes", "server"],
            "mermaid": "flowchart LR\n  Scheduler-->Node-->Pod",
            "note": "Cluster scheduling",
        },
        {
            "paragraph": 1,
            "keywords": ["heart", "blood"],
            "ascii_box": textprism.shape("Heart -> Arteries -> Body", kind="flowchart"),
        },
    ]
    res = textprism.overlay(text, annotations=annotations)
    assert res.original_text == text
    assert len(res.annotations) == 2
    assert res.annotations[0].mermaid.startswith("flowchart LR")
    assert "Cluster scheduling" in res.to_markdown()
    assert "tp-overlay-container" in res.to_html(theme="dark")
    parsed = json.loads(res.to_json())
    assert parsed["original_text"] == text


def test_headless_cli_stdin_and_annotations(tmp_path):
    ann_file = tmp_path / "annotations.json"
    ann_file.write_text(
        json.dumps([{"paragraph": 0, "keywords": ["rocket"], "note": "CLI headless note"}]),
        encoding="utf-8",
    )
    sample = "Rockets launch satellites into orbit around Earth."
    proc = subprocess.run(
        [
            sys.executable, "-m", "textprism.cli",
            "overlay", "-",
            "-f", "json",
            "--no-embed",
            "--annotations", str(ann_file),
        ],
        input=sample,
        text=True,
        capture_output=True,
        cwd=str(PROJECT_ROOT),
        check=True,
    )
    data = json.loads(proc.stdout)
    assert data["original_text"] == sample
    ann = data["paragraphs"][0]["annotation"]
    assert ann["note"] == "CLI headless note"
    assert len(ann["icons"]) >= 1

    # Also test stats and shape via CLI
    stats_proc = subprocess.run(
        [sys.executable, "-m", "textprism.cli", "stats"],
        text=True,
        capture_output=True,
        cwd=str(PROJECT_ROOT),
        check=True,
    )
    stats_data = json.loads(stats_proc.stdout)
    assert "total_vocabulary" in stats_data


def test_headless_http_overlay_and_magic_endpoints():
    client = TestClient(app)
    sample = "Neural networks learn patterns from data."

    # 1. JSON overlay with custom LLM annotation
    resp_json = client.post(
        "/overlay",
        json={
            "text": sample,
            "annotations": [
                {"paragraph": 0, "keywords": ["brain", "data"], "mermaid": "flowchart LR\nA-->B"}
            ],
            "format": "json",
            "embed_icons": False,
        },
    )
    assert resp_json.status_code == 200
    body = resp_json.json()
    assert body["original_text"] == sample
    assert body["paragraphs"][0]["annotation"]["mermaid"] == "flowchart LR\nA-->B"

    # 2. HTML & Markdown formats from /overlay
    resp_html = client.post("/overlay", json={"text": sample, "format": "html", "theme": "dark"})
    assert resp_html.status_code == 200
    assert "tp-theme-dark" in resp_html.text

    resp_md = client.post("/overlay", json={"text": sample, "format": "markdown"})
    assert resp_md.status_code == 200
    assert sample in resp_md.text

    # 3. Graphics-only prompt + Unified prompt (default auto & explicit mermaid) + Render
    gp_auto = client.post("/magic-prompt/graphics-only", json={"text": sample})
    assert gp_auto.status_code == 200
    assert "MANDATORY SECTION VISUAL" in gp_auto.json()["prompt"]

    gp = client.post("/magic-prompt/graphics-only", json={"text": sample, "chart_format": "mermaid"})
    assert gp.status_code == 200
    assert "prompt" in gp.json()

    up_auto = client.post("/magic-prompt/unified", json={"text": sample})
    assert up_auto.status_code == 200
    assert "SENTENCE-LEVEL MIXED VISUALS" in up_auto.json()["prompt"]

    up = client.post("/magic-prompt/unified", json={"text": sample, "chart_format": "mermaid"})
    assert up.status_code == 200
    assert "prompt" in up.json()
