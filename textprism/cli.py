"""
TextPrism CLI (cli.py)
======================
Command-line interface for non-destructive document annotation, icon lookup,
and ASCII art generation.
"""

import argparse
import json
import sys
from pathlib import Path

from .core import TextPrism


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="textprism",
        description="TextPrism — Non-destructive visual graphics overlay & icon lookup",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # 1. overlay
    p_overlay = subparsers.add_parser(
        "overlay",
        help="Add rich visual annotations to a file without altering original text",
    )
    p_overlay.add_argument("input", help="Input text/markdown file path (or '-' for stdin)")
    p_overlay.add_argument(
        "-f", "--format",
        choices=["html", "markdown", "json"],
        default="html",
        help="Output format (default: html)",
    )
    p_overlay.add_argument("-o", "--output", help="Output file path (default: stdout)")
    p_overlay.add_argument("--no-ascii", action="store_true", help="Disable auto ASCII callouts")
    p_overlay.add_argument("--no-embed", action="store_true", help="Skip base64 icon embedding")
    p_overlay.add_argument("--unicode", action="store_true", help="Force Unicode emoji fallback")
    p_overlay.add_argument("--annotations", help="JSON string or path to JSON file with custom paragraph annotations")
    p_overlay.add_argument("--theme", choices=["magazine", "dark", "dashboard", "minimal"], default="magazine", help="HTML theme (default: magazine)")
    p_overlay.add_argument("--data-dir", help="Path to TextPrism visual lexicon data/ directory")

    # 2. lookup
    p_lookup = subparsers.add_parser("lookup", help="Look up an icon for a keyword")
    p_lookup.add_argument("word", help="Keyword to look up")
    p_lookup.add_argument("--unicode", action="store_true", help="Force Unicode emoji fallback")
    p_lookup.add_argument("--no-embed", action="store_true", help="Skip base64 embedding")

    # 3. shape
    p_shape = subparsers.add_parser("shape", help="Generate SHAPE_IT ASCII art")
    p_shape.add_argument("content", help="Text or comma/arrow-separated steps")
    p_shape.add_argument(
        "--kind",
        default="box",
        choices=["box", "titled_box", "banner", "callout", "separator", "flowchart", "vertical_flow", "hierarchy", "arrow"],
        help="ASCII shape kind",
    )

    # 4. stats
    subparsers.add_parser("stats", help="Show lexicon & SDK status")

    # 5. tools
    p_tools = subparsers.add_parser("tools", help="Print universal LLM tool schemas (JSON Schema, OpenAI, Anthropic, MCP)")
    p_tools.add_argument(
        "--format",
        choices=["jsonschema", "mcp", "openai", "anthropic"],
        default="jsonschema",
        help="Tool schema format (default: jsonschema)",
    )

    # 6. mcp
    p_mcp = subparsers.add_parser("mcp", help="Run the zero-dependency Model Context Protocol (MCP) stdio server")
    p_mcp.add_argument("--data-dir", help="Optional path to TextPrism visual lexicon data/ directory")

    args = parser.parse_args(argv)

    if args.command == "overlay":
        if args.input == "-":
            text = sys.stdin.read()
        else:
            text = Path(args.input).read_text(encoding="utf-8")

        annotations = None
        if args.annotations:
            raw_ann = args.annotations.strip()
            if raw_ann.startswith("["):
                annotations = json.loads(raw_ann)
            else:
                annotations = json.loads(Path(raw_ann).read_text(encoding="utf-8"))

        tp = TextPrism(data_dir=args.data_dir, prefer_unicode=args.unicode)
        result = tp.overlay(
            text,
            annotations=annotations,
            include_ascii=not args.no_ascii,
            embed_icons=not args.no_embed,
        )

        if args.format == "html":
            rendered = result.to_html(theme=args.theme)
        elif args.format == "markdown":
            rendered = result.to_markdown()
        else:
            rendered = result.to_json()

        if args.output:
            Path(args.output).write_text(rendered, encoding="utf-8")
        else:
            print(rendered)
        return 0

    if args.command == "lookup":
        tp = TextPrism(prefer_unicode=args.unicode)
        res = tp.lookup(args.word, embed=not args.no_embed)
        # Avoid dumping huge base64 strings to terminal unless needed
        printable = dict(res)
        if printable.get("src"):
            printable["src"] = printable["src"][:60] + "...(truncated)"
        print(json.dumps(printable, indent=2, ensure_ascii=False))
        return 0

    if args.command == "shape":
        tp = TextPrism()
        print(tp.shape(args.content, kind=args.kind))
        return 0

    if args.command == "stats":
        tp = TextPrism()
        print(json.dumps(tp.stats(), indent=2))
        return 0

    if args.command == "tools":
        from .tools import get_tool_schemas

        print(json.dumps(get_tool_schemas(args.format), indent=2, ensure_ascii=False))
        return 0

    if args.command == "mcp":
        from .mcp_server import run_stdio_server

        return run_stdio_server(data_dir=args.data_dir)

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
