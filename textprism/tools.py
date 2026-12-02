"""
TextPrism — Universal LLM Tool Schemas & Dispatcher (textprism/tools.py)
========================================================================
Model-agnostic tool definitions and execution dispatcher compatible with:
- Model Context Protocol (MCP)
- OpenAI function calling (`tools=...`)
- Anthropic tool use (`tools=...`)
- Generic JSON Schema / Gemini / LangChain / Vercel AI SDK agents

Zero runtime dependencies beyond `textprism` and the Python standard library.
"""

from __future__ import annotations

import copy
from typing import Any, Dict, List, Optional

from .core import TextPrism

VALID_SHAPE_KINDS = (
    "box", "titled_box", "banner", "callout", "separator",
    "flowchart", "vertical_flow", "hierarchy", "arrow",
)

TOOL_DEFINITIONS: List[Dict[str, Any]] = [
    {
        "name": "textprism_overlay",
        "description": (
            "Attach non-destructive visual graphics (icons, ASCII diagrams, Mermaid "
            "charts, SVGs, notes) to plain text or Markdown while preserving the "
            "original text 100% byte-for-byte. Returns HTML, Markdown, or a JSON "
            "annotation map."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {
                    "type": "string",
                    "description": "Original input text. Preserved byte-for-byte in the overlay result.",
                },
                "annotations": {
                    "type": "array",
                    "description": (
                        "Optional per-paragraph visual annotations chosen by the LLM "
                        "(Mermaid, SVG, ASCII, keywords, note)."
                    ),
                    "items": {
                        "type": "object",
                        "properties": {
                            "paragraph": {
                                "type": "integer",
                                "minimum": 0,
                                "description": "0-based paragraph index.",
                            },
                            "keywords": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Visual concept keywords for icon lookup.",
                            },
                            "mermaid": {
                                "type": "string",
                                "description": "Mermaid.js diagram code (e.g. flowchart, sequenceDiagram, timeline).",
                            },
                            "svg": {
                                "type": "string",
                                "description": "Inline <svg viewBox='...'> infographic markup.",
                            },
                            "ascii_box": {
                                "type": "string",
                                "description": "Custom ASCII art diagram or callout block.",
                            },
                            "note": {
                                "type": "string",
                                "description": "Optional visual caption or callout note.",
                            },
                        },
                        "required": ["paragraph"],
                    },
                },
                "format": {
                    "type": "string",
                    "enum": ["json", "html", "markdown"],
                    "default": "json",
                    "description": "Output format (default: json).",
                },
                "theme": {
                    "type": "string",
                    "enum": ["magazine", "dark", "dashboard", "minimal"],
                    "default": "magazine",
                    "description": "Visual theme used when format is 'html'.",
                },
                "include_ascii": {
                    "type": "boolean",
                    "default": True,
                    "description": "Generate automatic ASCII callouts/flows when no custom diagram is supplied.",
                },
                "embed_icons": {
                    "type": "boolean",
                    "default": False,
                    "description": "Embed icons as base64 data URIs (default false for compact agent payloads).",
                },
                "prefer_unicode": {
                    "type": "boolean",
                    "default": False,
                    "description": "Force lightweight Unicode emoji fallback even when the local lexicon is present.",
                },
            },
            "required": ["text"],
        },
    },
    {
        "name": "textprism_lookup",
        "description": (
            "Look up a visual icon asset (clipart SVG, OpenMoji, Heroicon, or Unicode "
            "fallback) from the TextPrism Visual Lexicon for a single concept word."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "word": {
                    "type": "string",
                    "description": "Concept keyword to look up (e.g., 'heart', 'rocket', 'database').",
                },
                "embed": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include base64 data URI in the response.",
                },
                "prefer_unicode": {
                    "type": "boolean",
                    "default": False,
                    "description": "Force built-in Unicode fallback instead of local lexicon files.",
                },
            },
            "required": ["word"],
        },
    },
    {
        "name": "textprism_shape",
        "description": (
            "Generate structured SHAPE_IT ASCII art (box, titled_box, banner, callout, "
            "separator, flowchart, vertical_flow, hierarchy, or arrow) from plain text."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "content": {
                    "type": "string",
                    "description": "Text content, or steps separated by '->' / ',' for flowcharts and hierarchies.",
                },
                "kind": {
                    "type": "string",
                    "enum": [
                        "box",
                        "titled_box",
                        "banner",
                        "callout",
                        "separator",
                        "flowchart",
                        "vertical_flow",
                        "hierarchy",
                        "arrow",
                    ],
                    "default": "box",
                    "description": "ASCII shape kind to generate.",
                },
                "style": {
                    "type": "string",
                    "enum": ["single", "double", "rounded", "heavy", "ascii"],
                    "default": "double",
                    "description": "Border style for box shapes.",
                },
                "title": {
                    "type": "string",
                    "description": "Optional header title (used with kind='titled_box').",
                },
            },
            "required": ["content"],
        },
    },
    {
        "name": "textprism_stats",
        "description": (
            "Inspect TextPrism Visual Lexicon availability, vocabulary counts, and "
            "whether Unicode fallback mode is active."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {},
        },
    },
]


def get_tool_schemas(format: str = "jsonschema") -> List[Dict[str, Any]]:
    """
    Return TextPrism tool schemas formatted for any major LLM agent standard.

    Supported `format` values:
    - `"jsonschema"` / `"mcp"`: `{name, description, inputSchema}`
    - `"openai"`: `{"type": "function", "function": {name, description, parameters}}`
    - `"anthropic"`: `{name, description, input_schema}`
    """
    fmt = (format or "jsonschema").strip().lower()
    defs = copy.deepcopy(TOOL_DEFINITIONS)

    if fmt in ("jsonschema", "mcp"):
        return defs
    if fmt == "openai":
        return [
            {
                "type": "function",
                "function": {
                    "name": tool["name"],
                    "description": tool["description"],
                    "parameters": tool["inputSchema"],
                },
            }
            for tool in defs
        ]
    if fmt == "anthropic":
        return [
            {
                "name": tool["name"],
                "description": tool["description"],
                "input_schema": tool["inputSchema"],
            }
            for tool in defs
        ]
    raise ValueError(
        f"Unsupported tool schema format '{format}'. Expected one of: jsonschema, mcp, openai, anthropic."
    )


def call_tool(
    name: str,
    arguments: Optional[Dict[str, Any]] = None,
    *,
    data_dir: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Execute a TextPrism agent tool by name and return a JSON-serializable result dict.
    """
    args = arguments or {}
    if not isinstance(args, dict):
        raise ValueError("Tool arguments must be a JSON object/dict.")

    if name == "textprism_overlay":
        text = args.get("text")
        if not isinstance(text, str):
            raise ValueError("Missing required string parameter 'text'.")
        fmt = str(args.get("format", "json")).lower()
        theme = str(args.get("theme", "magazine")).lower()
        include_ascii = bool(args.get("include_ascii", True))
        embed_icons = bool(args.get("embed_icons", False))
        prefer_unicode = bool(args.get("prefer_unicode", False))
        annotations = args.get("annotations")

        tp = TextPrism(data_dir=data_dir, prefer_unicode=prefer_unicode)
        result = tp.overlay(
            text=text,
            annotations=annotations,
            include_ascii=include_ascii,
            embed_icons=embed_icons,
        )
        if fmt == "html":
            return {
                "format": "html",
                "theme": theme,
                "original_text": result.original_text,
                "content": result.to_html(theme=theme),
            }
        if fmt in ("markdown", "md"):
            return {
                "format": "markdown",
                "original_text": result.original_text,
                "content": result.to_markdown(),
            }
        return result.to_dict()

    if name == "textprism_lookup":
        word = args.get("word")
        if not isinstance(word, str) or not word.strip():
            raise ValueError("Missing required non-empty string parameter 'word'.")
        embed = bool(args.get("embed", False))
        prefer_unicode = bool(args.get("prefer_unicode", False))
        tp = TextPrism(data_dir=data_dir, prefer_unicode=prefer_unicode)
        return tp.lookup(word, embed=embed)

    if name == "textprism_shape":
        content = args.get("content")
        if not isinstance(content, str):
            raise ValueError("Missing required string parameter 'content'.")
        kind = str(args.get("kind", "box"))
        if kind not in VALID_SHAPE_KINDS:
            raise ValueError(
                f"Unknown shape kind '{kind}'. Valid kinds: {', '.join(VALID_SHAPE_KINDS)}."
            )
        kwargs: Dict[str, Any] = {}
        if "style" in args and args["style"] is not None:
            kwargs["style"] = str(args["style"])
        if "title" in args and args["title"] is not None:
            kwargs["title"] = str(args["title"])
        tp = TextPrism(data_dir=data_dir)
        art = tp.shape(content, kind=kind, **kwargs)
        return {"kind": kind, "art": art}

    if name == "textprism_stats":
        tp = TextPrism(data_dir=data_dir)
        return tp.stats()

    raise ValueError(f"Unknown TextPrism tool: '{name}'.")
