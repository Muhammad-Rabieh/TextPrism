# TextPrism — Launch Posts & Promotion Guide
# Generated: 2026-11-28
# Use these ready-to-post texts on each platform.

---

## 1. 🟠 Hacker News — Show HN

**Title:**
> Show HN: TextPrism – turn any text into an illustrated, interactive visual explanation

**Post body:**
```
I built TextPrism, a FastAPI server + Python SDK that takes plain text and returns a 
fully illustrated HTML page — SVG icons matched to every concept, auto-generated 
Mermaid diagrams, collapsible animated sections, and a colour theme that 
auto-adapts to the topic (blood → crimson, nature → forest, code → cyber…).

The system works in two modes:

1. Human: paste text at the web UI → get a visual explanation
2. LLM tool: POST /magic-prompt/unified → get the prompt to send to your LLM → 
   POST /render-magic with the LLM response → get illustrated HTML back

Under the hood it has a 77,944-asset Visual Lexicon (clipart SVGs + emoji + Heroicons),
a vibrancy upgrade engine, 7 visual enrichment layers, and a non-destructive SDK 
overlay that guarantees the original bytes are never modified.

The SDK requires only pyfiglet and works without the full 1.3 GB lexicon — it falls 
back to Unicode emoji gracefully.

GitHub: https://github.com/Muhammad-Rabieh/TextPrism
Feedback welcome, especially on the LLM prompt format and visual output quality.
```

---

## 2. 🔴 Reddit — r/Python

**Title:**
> I built a Python tool that turns plain text into illustrated visual explanations — icons, diagrams, animated sections, all auto-generated

**Post body:**
```
Hey r/Python,

I've been building TextPrism — a FastAPI server + pip SDK that takes any text and 
produces a rich visual HTML page. Here's the simplest usage:

    from textprism import overlay
    result = overlay("Photosynthesis converts sunlight into glucose in plant chloroplasts.")
    print(result.to_html(theme="magazine"))   # full illustrated HTML
    print(result.to_markdown())               # emoji-rich Markdown

What it does automatically:
- Matches SVG icons to every sentence from a 77,944-word Visual Lexicon
- Generates Mermaid flowcharts where relevant
- Picks a colour theme based on the topic (science → purple, nature → green, etc.)
- Adds scroll animations, hover zoom, click-to-zoom lightbox
- Preserves the original text byte-for-byte (non-destructive guarantee)

It's also designed to work as an LLM tool — POST /magic-prompt/unified gives you 
the prompt to send to Gemini/GPT/Claude, then POST /render-magic renders their output.

GitHub: https://github.com/Muhammad-Rabieh/TextPrism
License: GPL v3

What do you think? Happy to answer questions about the architecture.
```

---

## 3. 🔵 Reddit — r/MachineLearning

**Title:**
> TextPrism: a visual rendering layer for LLM output — turns hybrid text into illustrated interactive HTML

**Post body:**
```
TextPrism is a tool I built to make LLM output visually engaging without any 
manual design work.

The workflow:
1. POST /magic-prompt/unified — gets you an optimized prompt to send to your LLM,
   including 150 "preferred visual keywords" sampled from a 77k-word lexicon
2. Your LLM responds in a hybrid format (sections, icon hints, diagram markup)
3. POST /render-magic — parses the response and renders a full HTML page with:
   - SVG/emoji icons matched to each concept (77,944 asset vocabulary)
   - Auto-generated Mermaid diagrams
   - Topic-adaptive colour themes (8 palettes)
   - Animated, collapsible, magazine-layout sections
   - Non-destructive: original LLM text always preserved

Python SDK also available — works with zero server and zero lexicon (falls back 
to Unicode emoji).

GitHub: https://github.com/Muhammad-Rabieh/TextPrism
```

---

## 4. 🐦 Twitter / X — Thread

**Tweet 1 (hook):**
```
I built a Python tool that transforms any text into a fully-illustrated visual 
explanation — automatically.

No design work. No icon picking. No formatting.

🧵 Thread: what it does and how it works
```

**Tweet 2 (the magic):**
```
Feed it this:

"Photosynthesis converts sunlight into glucose using chlorophyll"

Get back:
🌿 Hero SVG illustration
📊 Mermaid flowchart: Sun→Leaf→ATP→Glucose  
🎨 Forest colour theme (auto-detected)
✨ Animated, collapsible sections
🔍 Click-to-zoom lightbox

All. Automatic.
```

**Tweet 3 (how):**
```
Under the hood:

📦 77,944-word Visual Lexicon (clipart SVG + emoji + Heroicons)
🧠 Injects 150 visual keyword hints into your LLM prompt
🎭 8 topic-adaptive colour themes (crimson for medicine, cyber for code, cosmos for space…)
📰 Magazine layout variants assigned per section
🛡️ Non-destructive: original bytes ALWAYS preserved
```

**Tweet 4 (use it):**
```
3 ways to use it:

1️⃣ Web UI: paste text → get visual page instantly
2️⃣ Python SDK: pip install + 3 lines of code
3️⃣ LLM tool: /magic-prompt → your LLM → /render-magic → 🌈

GitHub (GPL v3): https://github.com/Muhammad-Rabieh/TextPrism

Would love feedback, stars, and issues ⭐
```

---

## 5. 🚀 Product Hunt

**Tagline:**
> Turn any text into a rich, illustrated, interactive visual explanation — automatically

**Description:**
```
TextPrism is a FastAPI web server + Python SDK that takes plain text and returns a 
fully illustrated, themed, interactive HTML page — with no design work required.

What makes it different:

🖼️  77,944-asset Visual Lexicon — SVG clipart, emoji, and Heroicons auto-matched 
    to every word in your text

🎨  8 topic-adaptive colour themes — the system reads your content and picks the 
    right visual palette (crimson for medicine, forest for biology, cyber for tech…)

📊  Auto-generated diagrams — Mermaid flowcharts created from your text structure

✨  Interactive output — scroll fade-in, hover zoom, click-to-zoom lightbox, 
    collapsible sections, Mermaid zoom controls

🤖  LLM-ready — includes a /magic-prompt endpoint that gives you the optimized 
    prompt to send to Gemini / GPT / Claude, then /render-magic renders their output

🛡️  Non-destructive SDK — original bytes are always preserved byte-for-byte

Works as a web server for humans, a REST API for LLMs, or a lightweight Python SDK 
that falls back to Unicode emoji when the full lexicon isn't available.
```

**Topics to select on Product Hunt:**
> Developer Tools, Artificial Intelligence, Open Source, Python, Productivity

---

## 6. 📋 "Awesome" Lists to Submit To

Submit a PR adding TextPrism to these lists:

| List | URL | Your entry |
|---|---|---|
| awesome-python | github.com/vinta/awesome-python | Under "Text Processing" or "Data Visualization" |
| awesome-fastapi | github.com/mjhea0/awesome-fastapi | Under "Open Source Projects" |
| awesome-llm | github.com/Hannibal046/Awesome-LLM | Under "Tools" |
| awesome-generative-ai | github.com/steven2358/awesome-generative-ai | Under "Tools & Platforms" |
| awesome-chatgpt-prompts | github.com/f/awesome-chatgpt-prompts | Under "Tools" |

**Your entry text (adapt per list):**
```markdown
- [TextPrism](https://github.com/Muhammad-Rabieh/TextPrism) — 
  Turn any text into a rich, illustrated, interactive visual explanation. 
  77k-asset Visual Lexicon, 8 topic-adaptive themes, Mermaid diagrams, 
  LLM-ready REST API, and a non-destructive Python SDK. (GPL v3)
```

---

## 7. 💬 Communities to Post In

| Community | Platform | What to post |
|---|---|---|
| FastAPI Discord | discord.gg/fastapi | "Show and tell" channel — demo the web UI |
| Python Discord | discord.gg/python | #projects channel |
| Hugging Face Discord | discord.gg/huggingface | #cool-demos channel |
| r/webdev | Reddit | Focus on the interactive HTML output |
| r/artificial | Reddit | Focus on the LLM tool integration |
| Dev.to | dev.to | Write a tutorial: "Adding visual richness to LLM output" |
| Hashnode | hashnode.com | Same tutorial — different audience |

---

## 8. 🎬 Demo GIF / Video (Do This First — Highest Impact)

Record a 30-second screen capture showing:
1. Paste a paragraph about heart anatomy into the web UI
2. Submit → watch the illustrated page appear
3. Hover over icons (tooltip), click one (lightbox), collapse a section
4. Show the Mermaid diagram zoom controls

**Tools to record:** OBS Studio (free) or Loom or ScreenToGif
**Upload to:** GitHub README (as a `.gif` in `assets/readme/`) AND YouTube (for PH/HN)

Adding a GIF to the README alone is known to 3-5x the star rate for visual tools.

---

## 9. ⭐ GitHub Repo Settings Checklist

Do these on GitHub.com right now:

- [ ] Add a **Description**: "Turn any text into a rich illustrated visual explanation. 77k visual lexicon, LLM-ready API, Python SDK. GPL v3."
- [ ] Add a **Website**: your demo URL or localhost screenshot
- [ ] Add **Topics** (the tags field): `python`, `fastapi`, `llm`, `text-to-visual`, `nlp`, `visualization`, `ai`, `sdk`, `mermaid`, `gpl`, `open-source`, `generative-ai`, `diagram`, `icon`, `semantic`
- [ ] Pin the repo to your GitHub profile
- [ ] Enable **Discussions** (Settings → Features → Discussions)
- [ ] Add a **social preview image** (Settings → Social preview) — screenshot of TextPrism output

---

## 10. 📈 Growth Timeline

| Week | Action | Expected impact |
|---|---|---|
| Now | Add GIF demo to README | ★★★★★ highest single ROI |
| Now | Post Show HN | ★★★★ — if it hits front page, 100-500 stars in a day |
| Now | Post r/Python | ★★★ — 20-100 stars |
| Now | Add GitHub topics | ★★★ — improves discoverability in GitHub search |
| Week 1 | Submit to awesome-python | ★★★★ — steady drip of organic stars |
| Week 1 | Post Twitter thread with GIF | ★★★ |
| Week 1 | Dev.to / Hashnode tutorial | ★★★ — builds backlinks + SEO |
| Week 2 | Product Hunt launch | ★★★★ — plan for a Tuesday launch |
| Ongoing | Reply to every issue/star | ★★ — builds community |


---

## 11. 🤖 How to Make TextPrism Famous Among LLMs & AI Agents

LLMs and AI coding agents discover repositories through **structured machine-readable files**, **package registries**, and **LLM/MCP directories** — not traditional social feeds alone:

1. **Keep `llms.txt` and `AGENTS.md` in the repo root** *(already created)*
   - Crawlers, documentation indexers (like Context7), and AI coding assistants read `/llms.txt`, `/AGENTS.md`, and `/LLM_GUIDE.md` directly from GitHub.
2. **Submit to Context7 (`context7.com`)**
   - Add `https://github.com/Muhammad-Rabieh/TextPrism` on Context7 so every LLM using Context7 MCP gets live, up-to-date TextPrism SDK & API docs in context.
3. **Publish to PyPI (`pip install textprism`)**
   - Run `python -m build && twine upload dist/*` so any LLM generating `pip install textprism` produces working code instead of an unknown package.
4. **Deploy a Live Demo on Hugging Face Spaces**
   - Create a free Docker/FastAPI Space on `huggingface.co/spaces` — Hugging Face Spaces are heavily indexed by AI researchers, developers, and LLM crawlers.
5. **Wrap as an MCP Server & List on MCP Directories**
   - Expose `overlay`, `lookup`, and `shape` as MCP tools and list on `mcp.so`, `glama.ai/mcp`, `smithery.ai`, and `awesome-mcp-servers` — this puts TextPrism directly inside Claude, Cursor, Windsurf, and Antigravity toolboxes.
6. **Add to LLM Tool & Agent Awesome Lists**
   - Submit PRs to `awesome-llm`, `awesome-ai-agents`, and `awesome-generative-ai` with a 1-line description of the `/magic-prompt/unified` → `/render-magic` loop.
