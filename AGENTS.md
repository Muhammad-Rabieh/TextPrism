# AGENTS.md — TextPrism

Instructions for AI coding agents and LLM tool callers working with or integrating **TextPrism**.

## What This Project Does

TextPrism converts plain text or LLM-generated hybrid explanations into illustrated, interactive HTML, Markdown, or JSON without modifying the original text (`OverlayResult.original_text` is guaranteed byte-identical to input).

## Preferred Ways for Agents to Use TextPrism

1. **In-process Python SDK (`textprism`)** — no web server or `data/` lexicon required:
   ```python
   from textprism import TextPrism, overlay
   res = overlay(text, annotations=[{"paragraph": 0, "mermaid": "flowchart LR\n  A-->B"}])
   html = res.to_html(theme="magazine")
   ```
2. **CLI (`textprism`)**:
   - `python -m textprism.cli overlay <file-or-> -f html --theme dark`
   - `python -m textprism.cli overlay - -f json --annotations annotations.json`
   - `python -m textprism.cli lookup <word>`
   - `python -m textprism.cli shape "A -> B -> C" --kind flowchart`
   - `python -m textprism.cli stats`
3. **Headless HTTP API (`src/app.py`)**:
   - Call `POST /overlay` with JSON `{"text": "...", "annotations": [...], "format": "json|html|markdown", "theme": "magazine|dark|dashboard|minimal"}` for stateless non-destructive graphics.
   - Call `POST /magic-prompt/graphics-only` to get a prompt that suggests icons/diagrams without rewriting text.
   - Call `POST /magic-prompt/unified` to obtain visual formatting instructions + 150 lexicon keyword hints.
   - Call `POST /render-magic` with the hybrid output to render full HTML.

## Verification Commands

- Unit, headless LLM & docs tests (offline, ~10s):
  ```bash
  ./venv/bin/python3 -m pytest tests/test_comprehensive_suite.py tests/test_sdk_overlay.py tests/test_headless_llm.py tests/test_docs_consistency.py tests/test_readme_portability.py -v
  ```
- Live HTTP integration tests (starts uvicorn automatically):
  ```bash
  ./venv/bin/python3 tests/test_live_comprehensive.py
  ```

## Key Invariants

- Never break `OverlayResult.original_text == original_input`.
- Keep `textprism/` free of FastAPI/Playwright runtime dependencies.
- Update `docs/CODE_MAP.md` and `docs/PROGRESS.md` when adding modules or changing architecture.
