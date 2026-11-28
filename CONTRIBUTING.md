# Contributing to TextPrism

Thank you for your interest! TextPrism is a visual explanation engine — contributions that make outputs **richer, faster, or more useful** are especially welcome.

---

## 🚀 Quick Start for Contributors

```bash
git clone https://github.com/Muhammad-Rabieh/TextPrism.git
cd TextPrism
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
pip install pytest

# Run the full test suite to confirm your setup works
./venv/bin/python3 -m pytest tests/test_comprehensive_suite.py tests/test_sdk_overlay.py tests/test_docs_consistency.py -v
# Expected: 57 passed
```

---

## 🗺️ Where to Contribute

| Area | Files | Skill level |
|---|---|---|
| **New icon sources** | `src/emoji_engine.py` | Beginner |
| **New ASCII shapes** | `textprism/ascii_art.py` | Beginner |
| **New HTML/CSS themes** | `textprism/renderers/html.py` | Beginner / Design |
| **New topic colour themes** | `src/app.py` → `TOPIC_THEMES` | Beginner |
| **LLM prompt improvements** | `src/app.py` → `get_magic_prompt_unified` | Intermediate |
| **New export format** | `textprism/renderers/` | Intermediate |
| **New FastAPI route** | `src/app.py` | Intermediate |
| **Performance / caching** | `src/emoji_engine.py` | Advanced |

---

## 📋 Contribution Workflow

1. **Open an issue first** for anything non-trivial — discuss the approach before coding.
2. Fork the repository and create a branch: `git checkout -b feature/my-improvement`
3. Write your code. Keep functions small and add a docstring to anything new.
4. **Run the tests** — all must pass before opening a PR:
   ```bash
   ./venv/bin/python3 -m pytest tests/test_comprehensive_suite.py \
                                 tests/test_sdk_overlay.py \
                                 tests/test_docs_consistency.py -v
   ```
5. If you changed server routes or the SDK: also run the live tests:
   ```bash
   ./venv/bin/python3 tests/test_live_comprehensive.py
   ```
6. Update `docs/CODE_MAP.md` if you added new files, classes, or public functions.
7. Add a brief note to `docs/PROGRESS.md`.
8. Open a Pull Request using the template.

---

## ✅ Coding Standards

- Python 3.9+ compatible
- Type hints on all public functions
- Docstrings on all new classes and public methods
- No breaking changes to `OverlayResult.original_text` byte-identity guarantee
- No new required dependencies in the core `textprism/` package (keep it lightweight)

---

## 💡 Good First Issues

Look for issues tagged **`good first issue`** — these are well-scoped tasks ideal for first-time contributors:

- Add a new topic theme (e.g. "ocean", "fire")
- Add a new ASCII shape kind to SHAPE_IT
- Improve an existing HTML theme's CSS
- Fix a Jinja2 deprecation warning in `src/app.py`
- Add a new language to `/explain` (currently: English, Arabic, French, Spanish, German, Japanese)

---

## 🧪 Adding Tests

New features need tests. Add them to:

| File | For testing |
|---|---|
| `tests/test_comprehensive_suite.py` | SDK, shapes, routes, visual richness |
| `tests/test_sdk_overlay.py` | `OverlayResult` behaviour |
| `tests/test_docs_consistency.py` | Documentation completeness |
| `tests/test_live_comprehensive.py` | Live HTTP endpoint behaviour |

---

## 🙏 Thank You

Every contribution — bug report, feature idea, code fix, or even a star ⭐ — helps make TextPrism better for everyone.
