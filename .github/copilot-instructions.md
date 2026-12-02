# Copilot Instructions — TextPrism

Follow the canonical, vendor-neutral instructions in [AGENTS.md](../AGENTS.md).

Key reminders:
- Read `docs/CODE_MAP.md` before exploring; never scan `data/`, `venv/`, or `static/vendor/`.
- Keep `OverlayResult.original_text == original_input` (byte-identical non-destructive invariant).
- Keep `textprism/` free of FastAPI, Playwright, and third-party MCP runtime dependencies.
- Keep `README.md` compliant with `tests/test_readme_portability.py`.
- Run `./venv/bin/python3 -m pytest tests/test_comprehensive_suite.py tests/test_sdk_overlay.py tests/test_headless_llm.py tests/test_agent_standards.py tests/test_docs_consistency.py tests/test_readme_portability.py -v` before finishing changes.
