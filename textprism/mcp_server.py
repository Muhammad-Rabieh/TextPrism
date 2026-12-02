"""
TextPrism — Zero-Dependency Model Context Protocol (MCP) stdio Server
=====================================================================
Implements JSON-RPC 2.0 over newline-delimited stdio following the open
Model Context Protocol specification (protocol versions 2024-11-05 & 2025-03-26).

Works with ANY MCP-compatible LLM host or coding agent (Claude Code, Claude
Desktop, Cursor, Windsurf, VS Code Copilot, Zed, OpenAI Agents SDK, Gemini CLI,
Cline, OpenCode, etc.) with ZERO external dependencies beyond `textprism`.

Run:
    python -m textprism.mcp_server
    # or:
    textprism mcp
    # or:
    textprism-mcp
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, Optional

from . import __version__
from .tools import call_tool, get_tool_schemas

SUPPORTED_PROTOCOL_VERSIONS = ("2025-03-26", "2024-11-05")
DEFAULT_PROTOCOL_VERSION = "2025-03-26"
REPO_ROOT = Path(__file__).resolve().parent.parent


def _read_repo_text(filename: str) -> Optional[str]:
    path = REPO_ROOT / filename
    if path.is_file():
        return path.read_text(encoding="utf-8")
    return None


def _ok_response(req_id: Any, result: Dict[str, Any]) -> Dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _err_response(req_id: Any, code: int, message: str) -> Dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": code, "message": message},
    }


def handle_jsonrpc_message(
    msg: Dict[str, Any],
    *,
    data_dir: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """
    Process a single decoded MCP JSON-RPC 2.0 message and return a response dict,
    or None for notifications (messages without an `id`).
    """
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
        return _err_response(msg.get("id") if isinstance(msg, dict) else None, -32600, "Invalid JSON-RPC 2.0 request")

    method = msg.get("method")
    req_id = msg.get("id")
    params = msg.get("params") or {}

    # Notifications (no id) require no response per JSON-RPC 2.0
    if req_id is None:
        return None

    if method == "initialize":
        client_version = params.get("protocolVersion") if isinstance(params, dict) else None
        negotiated = (
            client_version
            if client_version in SUPPORTED_PROTOCOL_VERSIONS
            else DEFAULT_PROTOCOL_VERSION
        )
        return _ok_response(
            req_id,
            {
                "protocolVersion": negotiated,
                "capabilities": {
                    "tools": {"listChanged": False},
                    "resources": {"subscribe": False, "listChanged": False},
                },
                "serverInfo": {
                    "name": "textprism",
                    "version": __version__,
                },
                "instructions": (
                    "TextPrism adds non-destructive visual graphics (icons, Mermaid diagrams, "
                    "SVGs, and SHAPE_IT ASCII art) to text without altering original bytes. "
                    "Use textprism_overlay to annotate text, textprism_lookup for icons, "
                    "textprism_shape for ASCII diagrams, and textprism_stats for lexicon status."
                ),
            },
        )

    if method == "ping":
        return _ok_response(req_id, {})

    if method == "tools/list":
        return _ok_response(req_id, {"tools": get_tool_schemas("mcp")})

    if method == "tools/call":
        if not isinstance(params, dict):
            return _err_response(req_id, -32602, "Invalid params for tools/call")
        tool_name = params.get("name")
        arguments = params.get("arguments") or {}
        if not isinstance(tool_name, str) or not tool_name:
            return _err_response(req_id, -32602, "Missing tool 'name'")
        try:
            result = call_tool(tool_name, arguments, data_dir=data_dir)
            return _ok_response(
                req_id,
                {
                    "content": [
                        {
                            "type": "text",
                            "text": json.dumps(result, ensure_ascii=False, indent=2),
                        }
                    ],
                    "isError": False,
                },
            )
        except Exception as exc:
            return _ok_response(
                req_id,
                {
                    "content": [{"type": "text", "text": f"Error: {exc}"}],
                    "isError": True,
                },
            )

    if method == "resources/list":
        resources = [
            {
                "uri": "textprism://stats",
                "name": "TextPrism Lexicon Stats",
                "description": "Current Visual Lexicon availability and vocabulary counts.",
                "mimeType": "application/json",
            }
        ]
        if (REPO_ROOT / "llms.txt").is_file():
            resources.append(
                {
                    "uri": "textprism://llms.txt",
                    "name": "TextPrism llms.txt",
                    "description": "Machine-readable TextPrism summary for LLMs and agents.",
                    "mimeType": "text/plain",
                }
            )
        return _ok_response(req_id, {"resources": resources})

    if method == "resources/read":
        uri = params.get("uri") if isinstance(params, dict) else None
        if uri == "textprism://stats":
            stats = call_tool("textprism_stats", {}, data_dir=data_dir)
            return _ok_response(
                req_id,
                {
                    "contents": [
                        {
                            "uri": uri,
                            "mimeType": "application/json",
                            "text": json.dumps(stats, indent=2),
                        }
                    ]
                },
            )
        if uri == "textprism://llms.txt":
            text = _read_repo_text("llms.txt")
            if text is not None:
                return _ok_response(
                    req_id,
                    {
                        "contents": [
                            {
                                "uri": uri,
                                "mimeType": "text/plain",
                                "text": text,
                            }
                        ]
                    },
                )
        return _err_response(req_id, -32602, f"Unknown resource URI: {uri}")

    return _err_response(req_id, -32601, f"Method not found: {method}")


def run_stdio_server(data_dir: Optional[str] = None) -> int:
    """Run the MCP JSON-RPC 2.0 server over stdin/stdout until EOF."""
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError as exc:
            resp = _err_response(None, -32700, f"Parse error: {exc}")
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
            continue

        resp = handle_jsonrpc_message(msg, data_dir=data_dir)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


def main() -> int:
    return run_stdio_server()


if __name__ == "__main__":
    raise SystemExit(main())
