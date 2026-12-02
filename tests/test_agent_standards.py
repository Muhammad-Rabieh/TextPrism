"""
Model-Agnostic LLM Agent Standards Tests
========================================
Verifies that TextPrism adheres to modern, vendor-neutral LLM & agent standards:
1. Universal tool schemas (`get_tool_schemas`) for OpenAI, Anthropic, MCP, and JSON Schema.
2. Unified tool execution dispatcher (`call_tool`) & CLI `tools` subcommand.
3. Zero-dependency MCP JSON-RPC 2.0 stdio server (`python -m textprism.mcp_server`).
4. HTTP discovery & agent tool routes (`/llms.txt`, `/llms-full.txt`, `/agent/tools`, `/agent/call`).
5. Standard cross-agent discovery files (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`,
   `.github/copilot-instructions.md`, `.agents/skills/textprism/SKILL.md`, `llms.txt`, `llms-full.txt`).
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_universal_tool_schemas_all_formats():
    import textprism

    expected_names = {"textprism_overlay", "textprism_lookup", "textprism_shape", "textprism_stats"}

    mcp_tools = textprism.get_tool_schemas("mcp")
    assert {t["name"] for t in mcp_tools} == expected_names
    for tool in mcp_tools:
        assert "description" in tool and "inputSchema" in tool

    js_tools = textprism.get_tool_schemas("jsonschema")
    assert js_tools == mcp_tools

    openai_tools = textprism.get_tool_schemas("openai")
    assert len(openai_tools) == 4
    for tool in openai_tools:
        assert tool["type"] == "function"
        assert tool["function"]["name"] in expected_names
        assert "parameters" in tool["function"]

    anthropic_tools = textprism.get_tool_schemas("anthropic")
    assert {t["name"] for t in anthropic_tools} == expected_names
    for tool in anthropic_tools:
        assert "input_schema" in tool

    with pytest.raises(ValueError):
        textprism.get_tool_schemas("unknown_vendor")


def test_universal_call_tool_dispatcher_and_cli_tools():
    import textprism

    sample = "Quantum entanglement links particle states.\n\nMeasurement collapses the joint state."
    overlay_res = textprism.call_tool(
        "textprism_overlay",
        {
            "text": sample,
            "annotations": [{"paragraph": 0, "keywords": ["atom"], "mermaid": "flowchart LR\n  A-->B"}],
            "format": "json",
            "prefer_unicode": True,
        },
    )
    assert overlay_res["original_text"] == sample
    assert overlay_res["paragraphs"][0]["annotation"]["mermaid"] == "flowchart LR\n  A-->B"

    html_res = textprism.call_tool(
        "textprism_overlay",
        {"text": sample, "format": "html", "theme": "dark", "prefer_unicode": True},
    )
    assert html_res["original_text"] == sample
    assert "tp-theme-dark" in html_res["content"]

    icon_res = textprism.call_tool("textprism_lookup", {"word": "rocket", "prefer_unicode": True})
    assert icon_res["type"] == "unicode" and icon_res["char"]

    shape_res = textprism.call_tool("textprism_shape", {"content": "A -> B -> C", "kind": "flowchart"})
    assert "A" in shape_res["art"] and "C" in shape_res["art"]

    stats_res = textprism.call_tool("textprism_stats", {})
    assert "total_vocabulary" in stats_res

    # CLI `tools` command
    proc = subprocess.run(
        [sys.executable, "-m", "textprism.cli", "tools", "--format", "openai"],
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
        check=True,
    )
    cli_tools = json.loads(proc.stdout)
    assert len(cli_tools) == 4 and cli_tools[0]["type"] == "function"


def test_mcp_stdio_server_end_to_end():
    """Spawn `python -m textprism.mcp_server` over real stdio pipes and run full MCP handshake + calls."""
    messages = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "pytest", "version": "1.0"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "ping"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/list"},
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {
                "name": "textprism_overlay",
                "arguments": {
                    "text": "Solar panels convert sunlight into electricity.",
                    "format": "json",
                    "prefer_unicode": True,
                },
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {"name": "textprism_shape", "arguments": {"content": "Sun -> Panel -> Grid", "kind": "flowchart"}},
        },
        {"jsonrpc": "2.0", "id": 6, "method": "resources/list"},
        {"jsonrpc": "2.0", "id": 7, "method": "resources/read", "params": {"uri": "textprism://llms.txt"}},
    ]
    stdin_payload = "\n".join(json.dumps(m) for m in messages) + "\n"

    proc = subprocess.run(
        [sys.executable, "-m", "textprism.mcp_server"],
        cwd=str(PROJECT_ROOT),
        input=stdin_payload,
        capture_output=True,
        text=True,
        timeout=20,
        check=True,
    )

    responses = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
    # 7 requests have an `id` (notifications/initialized produces no response)
    assert len(responses) == 7
    by_id = {r["id"]: r for r in responses}

    assert by_id[1]["result"]["protocolVersion"] == "2025-03-26"
    assert by_id[1]["result"]["serverInfo"]["name"] == "textprism"
    assert by_id[2]["result"] == {}

    listed_tools = {t["name"] for t in by_id[3]["result"]["tools"]}
    assert listed_tools == {"textprism_overlay", "textprism_lookup", "textprism_shape", "textprism_stats"}

    assert by_id[4]["result"]["isError"] is False
    overlay_payload = json.loads(by_id[4]["result"]["content"][0]["text"])
    assert overlay_payload["original_text"] == "Solar panels convert sunlight into electricity."

    assert by_id[5]["result"]["isError"] is False
    shape_payload = json.loads(by_id[5]["result"]["content"][0]["text"])
    assert "Panel" in shape_payload["art"]

    uris = {r["uri"] for r in by_id[6]["result"]["resources"]}
    assert "textprism://stats" in uris and "textprism://llms.txt" in uris

    llms_contents = by_id[7]["result"]["contents"][0]["text"]
    assert "TextPrism" in llms_contents


def test_http_agent_discovery_and_tool_call_endpoints():
    from fastapi.testclient import TestClient
    from src.app import app

    client = TestClient(app)

    r_llms = client.get("/llms.txt")
    assert r_llms.status_code == 200
    assert "TextPrism" in r_llms.text

    r_full = client.get("/llms-full.txt")
    assert r_full.status_code == 200
    assert "Model Context Protocol" in r_full.text

    r_tools = client.get("/agent/tools?format=openai")
    assert r_tools.status_code == 200
    body = r_tools.json()
    assert body["format"] == "openai" and len(body["tools"]) == 4

    r_call = client.post(
        "/agent/call",
        json={"name": "textprism_lookup", "arguments": {"word": "heart", "prefer_unicode": True}},
    )
    assert r_call.status_code == 200
    assert r_call.json()["result"]["type"] == "unicode"

    r_bad = client.post("/agent/call", json={"name": "nonexistent_tool", "arguments": {}})
    assert r_bad.status_code == 400


def test_cross_agent_discovery_files_and_vendor_neutrality():
    """Ensure universal agent standard files exist, delegate to AGENTS.md, and avoid vendor lock-in."""
    agents_md = (PROJECT_ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert "textprism.mcp_server" in agents_md
    assert "get_tool_schemas" in agents_md
    assert "SKILL.md" in agents_md

    for shim in ("CLAUDE.md", "GEMINI.md", ".github/copilot-instructions.md"):
        p = PROJECT_ROOT / shim
        assert p.is_file(), f"Missing agent pointer file: {shim}"
        txt = p.read_text(encoding="utf-8")
        assert "AGENTS.md" in txt, f"{shim} must reference canonical AGENTS.md"
        assert "Repomix" not in txt, f"{shim} should not hard-require vendor/Repomix-only tooling"

    skill_path = PROJECT_ROOT / ".agents" / "skills" / "textprism" / "SKILL.md"
    assert skill_path.is_file()
    skill_txt = skill_path.read_text(encoding="utf-8")
    assert skill_txt.startswith("---\n")
    assert "name: textprism" in skill_txt
    assert "description:" in skill_txt

    assert (PROJECT_ROOT / "llms.txt").is_file()
    assert (PROJECT_ROOT / "llms-full.txt").is_file()
