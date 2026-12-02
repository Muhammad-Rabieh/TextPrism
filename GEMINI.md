# GEMINI.md

Follow the canonical, vendor-neutral agent instructions in [AGENTS.md](AGENTS.md).

- Do not read or scan `data/` (1.1 GB visual lexicon), `venv/`, or `static/vendor/`.
- Start with [docs/CODE_MAP.md](docs/CODE_MAP.md) to locate relevant files.
- For programmatic or tool integration, use the zero-dependency MCP server (`python -m textprism.mcp_server`), `textprism.get_tool_schemas()` / `textprism.call_tool()`, or the `textprism` SDK/CLI documented in [AGENTS.md](AGENTS.md) and [llms.txt](llms.txt).
