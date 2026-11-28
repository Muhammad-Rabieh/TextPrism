"""
TextPrism Core SDK (core.py)
============================
Stateless, LLM-friendly interface to TextPrism's Visual Lexicon,
SHAPE_IT ASCII Art Engine, and Non-Destructive Graphics Overlay.

Works with or without the 1.3 GB visual lexicon installed:
- If `data/` (or `data_dir`) is present: uses 90,000+ SVG/PNG assets.
- If not present: gracefully falls back to built-in Unicode emojis.
"""

import json
import os
import re
import base64
import mimetypes
from typing import Dict, List, Optional, Any

from .fallback import fallback_lookup
from .ascii_art import (
    draw_box,
    draw_titled_box,
    draw_pyramid,
    draw_diamond,
    draw_flowchart,
    draw_vertical_flow,
    draw_separator,
    draw_banner,
    draw_callout,
    draw_table,
    draw_arrow,
    draw_hierarchy,
    draw_triangle,
    BOX_STYLES,
)
from .utils import normalize_ascii
from .overlay import OverlayResult, build_overlay


STOP_WORDS = {
    'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
    'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
    'should', 'may', 'might', 'shall', 'can', 'need', 'must',
    'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'from', 'as',
    'into', 'through', 'during', 'before', 'after', 'above', 'below',
    'and', 'but', 'or', 'nor', 'not', 'so', 'yet', 'both', 'either',
    'neither', 'each', 'every', 'all', 'any', 'few', 'more', 'most',
    'other', 'some', 'such', 'than', 'too', 'very', 'just', 'also',
    'this', 'that', 'these', 'those', 'it', 'its', 'they', 'them',
    'their', 'we', 'us', 'our', 'you', 'your', 'he', 'she', 'him',
    'her', 'his', 'i', 'my', 'me', 'what', 'which', 'who', 'whom',
    'when', 'where', 'why', 'how', 'if', 'then', 'else', 'about',
    'up', 'out', 'off', 'over', 'under', 'again', 'further',
    # Non-visual filler words that rarely map to useful icons
    'however', 'therefore', 'moreover', 'furthermore', 'meanwhile',
    'introduction', 'overview', 'following', 'various', 'several',
    'many', 'different', 'simply', 'actually', 'basically', 'usually',
    'often', 'always', 'never', 'using', 'used', 'make', 'makes',
    'provide', 'provides', 'explain', 'explains', 'consist', 'consists',
    'define', 'defined', 'desired', 'works', 'include', 'includes',
}

MODULE_COLOR_TIER = {
    'module_0':  'A', 'module_1':  'A', 'module_3':  'A', 'module_6':  'A',
    'module_8':  'A', 'module_10': 'A', 'module_11': 'A', 'module_19': 'A',
    'module_20': 'B',
    'module_2':  'C', 'module_4':  'C', 'module_5':  'C', 'module_9':  'C',
    'module_13': 'C', 'module_14': 'C', 'module_15': 'C', 'module_16': 'C',
    'module_17': 'C', 'module_18': 'C',
}
TIER_SCORES = {'A': 100, 'B': 60, 'C': 15}


def _score_clipart_path(path: str) -> int:
    p = path.lower()
    tier = 'C'
    for mod, t in MODULE_COLOR_TIER.items():
        if f'{mod}/' in p or f'{mod}\\' in p:
            tier = t
            break
    score = TIER_SCORES.get(tier, 15)
    if '/color/' in p or '_color' in p or 'color.' in p:
        score += 30
    if '/3d/' in p or '_3d' in p or '3d.' in p:
        score += 25
    if '/flat/' in p or '_flat' in p:
        score += 20
    if 'openclipart' in p:
        score += 15
    if 'noto' in p or 'emoji' in p:
        score += 10
    if '/outline/' in p or '_outline' in p:
        score -= 20
    if '/solid/' in p and 'color' not in p:
        score -= 10
    if 'high_contrast' in p or 'high-contrast' in p:
        score -= 15
    if 'black_versions' in p or 'black/' in p:
        score -= 30
    if '/duotone/' in p:
        score -= 5
    return max(score, 1)


def _default_data_dir() -> Optional[str]:
    """Locate the visual lexicon data/ directory if available."""
    env_dir = os.getenv("TEXTPRISM_DATA_DIR")
    if env_dir and os.path.isdir(env_dir):
        return env_dir

    # Check relative to package root (when running from repo)
    pkg_dir = os.path.dirname(os.path.abspath(__file__))
    repo_data = os.path.join(os.path.dirname(pkg_dir), "data")
    if os.path.isdir(repo_data):
        return repo_data

    # Check current working directory
    cwd_data = os.path.join(os.getcwd(), "data")
    if os.path.isdir(cwd_data):
        return cwd_data

    return None


class TextPrism:
    """
    Main TextPrism SDK entry point.

    Example:
        >>> from textprism import TextPrism
        >>> tp = TextPrism()
        >>> result = tp.overlay("Machine learning powers modern search.")
        >>> assert result.original_text == "Machine learning powers modern search."
        >>> html = result.to_html()
    """

    def __init__(self, data_dir: Optional[str] = None, prefer_unicode: bool = False):
        self.data_dir = data_dir if data_dir is not None else _default_data_dir()
        self.prefer_unicode = prefer_unicode
        self.emoji_index: Dict[str, str] = {}
        self.heroicon_index: Dict[str, str] = {}
        self.clipart_index: Dict[str, str] = {}
        self.has_lexicon = False

        if not self.prefer_unicode and self.data_dir:
            self._load_indexes()

    def _load_indexes(self) -> None:
        if not self.data_dir:
            return
        for attr, filename in [
            ("emoji_index", "emoji_index.json"),
            ("heroicon_index", "heroicon_index.json"),
            ("clipart_index", "clipart_index.json"),
        ]:
            path = os.path.join(self.data_dir, filename)
            if os.path.isfile(path):
                with open(path, "r", encoding="utf-8") as f:
                    setattr(self, attr, json.load(f))
        self.has_lexicon = bool(
            self.emoji_index or self.heroicon_index or self.clipart_index
        )

    def _get_base64_src(self, rel_path: str) -> Optional[str]:
        if not rel_path or not self.data_dir:
            return None
        abs_path = os.path.join(self.data_dir, rel_path)
        if not os.path.exists(abs_path):
            return None
        try:
            mime_type, _ = mimetypes.guess_type(abs_path)
            if not mime_type:
                mime_type = "image/svg+xml" if abs_path.endswith(".svg") else "image/png"
            with open(abs_path, "rb") as image_file:
                encoded = base64.b64encode(image_file.read()).decode("utf-8")
            return f"data:{mime_type};base64,{encoded}"
        except Exception:
            return None

    def extract_keywords(self, text: str, max_keywords: int = 5) -> List[str]:
        """Extract meaningful English keywords from text."""
        words = re.findall(r"[a-zA-Z]+", text.lower())
        keywords: List[str] = []
        seen = set()
        for word in words:
            if word not in STOP_WORDS and len(word) >= 3 and word not in seen:
                keywords.append(word)
                seen.add(word)
                if len(keywords) >= max_keywords:
                    break
        return keywords

    def lookup(self, word: str, embed: bool = True) -> Dict[str, Any]:
        """
        Look up the best visual icon for a word/concept.

        Uses the 90k+ visual lexicon when available, and automatically falls back
        to built-in Unicode emojis when the lexicon is not installed.
        """
        w = word.lower().strip()
        if not w:
            return {"type": "none", "char": None, "keyword": w, "match": "none", "filename": None, "path": None, "src": None}

        if self.has_lexicon and not self.prefer_unicode:
            match = self._lookup_lexicon(w, embed=embed)
            if match.get("type") != "none":
                return match

        return fallback_lookup(w)

    def lookup_many(self, words: List[str], embed: bool = True) -> List[Dict[str, Any]]:
        """Look up multiple keywords at once."""
        return [self.lookup(w, embed=embed) for w in words]

    def _lookup_lexicon(self, word_lower: str, embed: bool = True) -> Dict[str, Any]:
        from .fallback import _stem_candidates

        remappings = {
            "safety": ["shield_color", "security", "safe_box"],
            "duplication": ["copy_color", "layers", "stack"],
            "reuse": ["recycle", "loop", "update"],
            "blueprint": ["drawing", "blueprint_color", "plan"],
            "vibrant": ["rainbow", "sparkles", "paint"],
            "foundation": ["pillar", "construction", "bricks"],
            "core": ["center", "heart", "gem"],
            "generic": ["cube", "package", "box_color"],
            "efficiency": ["rocket", "speed", "bolt"],
            "power": ["lightning", "energy", "power_color"],
            "infrastructure": ["building", "server", "network"],
            "consolidation": ["merge", "compress", "layers"],
            "abstraction": ["diamond", "prism", "crystal"],
            "specialization": ["wrench", "gear", "customize"],
            "scalability": ["chart", "growth", "expand"],
            "algorithm": ["brain", "computer", "chart"],
            "neural": ["brain", "network", "ai"],
            "photosynthesis": ["plant", "sun", "leaf"],
            "gravity": ["planet", "apple", "earth"],
            "quantum": ["atom", "physics", "science"],
            "economy": ["money", "chart", "bank"],
            "process": ["gear", "workflow", "loop"],
            "privacy": ["lock", "shield_color", "security"],
            "policy": ["document", "book", "shield"],
            "notify": ["bell", "mail", "message"],
            "collect": ["folder", "database", "box"],
            "kubernetes": ["ship", "container", "server"],
            "container": ["box", "package", "cube"],
            "solar": ["sun", "energy", "star"],
        }
        search_words: List[str] = []
        for form in _stem_candidates(word_lower):
            if form not in search_words:
                search_words.append(form)
            for alt in remappings.get(form, []):
                if alt not in search_words:
                    search_words.append(alt)

        all_matches = []

        for w in search_words:
            candidates = []
            # Emoji (exact, then partial)
            if w in self.emoji_index:
                fn = self.emoji_index[w]
                candidates.append({
                    "type": "openmoji", "filename": fn,
                    "path": f"icons/openmoji/{fn}", "match": "exact", "keyword": w,
                })
            # Clipart (exact, then word-boundary partial)
            if w in self.clipart_index:
                rp = self.clipart_index[w]
                candidates.append({
                    "type": "clipart", "filename": os.path.basename(rp),
                    "path": f"clipart/{rp}", "match": "exact", "keyword": w,
                    "vibrancy": _score_clipart_path(rp),
                })
            else:
                try:
                    pat = re.compile(rf"\b{re.escape(w)}\b", re.IGNORECASE)
                    best_partial = None
                    for k, rp in self.clipart_index.items():
                        if pat.search(k):
                            vib = _score_clipart_path(rp)
                            if best_partial is None or vib > best_partial["vibrancy"]:
                                best_partial = {
                                    "type": "clipart", "filename": os.path.basename(rp),
                                    "path": f"clipart/{rp}", "match": "partial", "keyword": k,
                                    "vibrancy": vib,
                                }
                    if best_partial:
                        candidates.append(best_partial)
                except re.error:
                    pass
            # Heroicon (exact)
            if w in self.heroicon_index:
                fn = self.heroicon_index[w]
                candidates.append({
                    "type": "heroicon", "filename": fn,
                    "path": f"icons/heroicons/{fn}", "match": "exact", "keyword": w,
                })

            for r in candidates:
                if r["type"] == "openmoji":
                    score = 90
                elif r["type"] == "clipart":
                    score = r.get("vibrancy", 15)
                else:
                    score = 10
                if r["match"] == "exact":
                    score += 200 if score >= 80 else (80 if score >= 40 else 20)
                if w != word_lower:
                    score -= 40
                r["visual_score"] = score
                all_matches.append(r)

        if all_matches:
            all_matches.sort(key=lambda x: x["visual_score"], reverse=True)
            best = dict(all_matches[0])
            if embed and best.get("path"):
                best["src"] = self._get_base64_src(best["path"])
                if best["path"].lower().endswith(".svg"):
                    best["svg_markup"] = self._get_inline_svg(best["path"])
            return best

        return {"type": "none", "filename": None, "path": None, "match": "none", "keyword": word_lower, "src": None}

    def _get_inline_svg(self, rel_path: str) -> Optional[str]:
        if not rel_path or not self.data_dir or not rel_path.lower().endswith(".svg"):
            return None
        abs_path = os.path.join(self.data_dir, rel_path)
        if not os.path.exists(abs_path):
            return None
        try:
            with open(abs_path, "r", encoding="utf-8", errors="ignore") as f:
                raw = f.read()
            start = raw.lower().find("<svg")
            end = raw.lower().rfind("</svg>")
            if start == -1 or end == -1:
                return None
            svg = raw[start:end + 6]
            svg = re.sub(r"<script\b[^>]*>.*?</script>", "", svg, flags=re.IGNORECASE | re.DOTALL)
            svg = re.sub(r"\son\w+\s*=\s*(['\"]).*?\1", "", svg, flags=re.IGNORECASE)
            return svg
        except Exception:
            return None

    def shape(self, content: str, kind: str = "box", **kwargs) -> str:
        """
        Generate SHAPE_IT ASCII art programmatically.

        Args:
            content: Text or comma/arrow-separated items.
            kind: 'box', 'titled_box', 'banner', 'callout', 'separator',
                  'flowchart', 'vertical_flow', 'hierarchy', 'table', 'arrow'.
        """
        if kind == "box":
            return draw_box(content, **kwargs)
        if kind == "titled_box":
            title = kwargs.pop("title", "Note")
            return draw_titled_box(title, content, **kwargs)
        if kind == "banner":
            return draw_banner(content, **kwargs)
        if kind == "callout":
            return draw_callout(content, **kwargs)
        if kind == "separator":
            return draw_separator(content, **kwargs)
        if kind in ("flowchart", "vertical_flow"):
            sep = "→" if "→" in content else ("->" if "->" in content else ",")
            steps = [s.strip() for s in content.split(sep) if s.strip()]
            return draw_flowchart(steps, **kwargs) if kind == "flowchart" else draw_vertical_flow(steps, **kwargs)
        if kind == "hierarchy":
            items = [s.strip() for s in content.split(",") if s.strip()]
            return draw_hierarchy(items, **kwargs)
        if kind == "arrow":
            return draw_arrow(label=content, **kwargs)
        return draw_box(content, **kwargs)

    def overlay(
        self,
        text: str,
        annotations: Optional[List[Dict[str, Any]]] = None,
        include_ascii: bool = True,
        embed_icons: bool = True,
        max_icons_per_paragraph: int = 3,
    ) -> OverlayResult:
        """
        Create a Non-Destructive Graphics Overlay for `text`.

        The original `text` is NEVER modified or rewritten. Graphics (icons,
        ASCII diagrams, Mermaid diagrams) are attached as a separate annotation
        layer keyed by paragraph index.

        Args:
            text: The original document or text (preserved byte-for-byte).
            annotations: Optional custom annotations supplied by an LLM or caller.
                Each item may specify:
                - paragraph (int): 0-based paragraph index
                - keywords (list[str]): icon keywords to look up
                - ascii_box (str): custom ASCII diagram
                - mermaid (str): custom Mermaid.js diagram
                - svg (str): custom inline SVG diagram
                - note (str): optional visual caption/callout
            include_ascii: Auto-generate an ASCII summary box for paragraphs
                when no custom diagram is provided.
            embed_icons: Base64-encode local SVG/PNG assets for self-contained output.
            max_icons_per_paragraph: Max auto-extracted icons per paragraph.
        """
        return build_overlay(
            prism=self,
            text=text,
            custom_annotations=annotations,
            include_ascii=include_ascii,
            embed_icons=embed_icons,
            max_icons_per_paragraph=max_icons_per_paragraph,
        )

    def stats(self) -> Dict[str, Any]:
        """Return lexicon & capability statistics."""
        return {
            "has_lexicon": self.has_lexicon,
            "data_dir": self.data_dir,
            "emoji_keywords": len(self.emoji_index),
            "heroicon_keywords": len(self.heroicon_index),
            "clipart_keywords": len(self.clipart_index),
            "total_vocabulary": len(self.emoji_index) + len(self.heroicon_index) + len(self.clipart_index),
            "fallback_mode": not self.has_lexicon or self.prefer_unicode,
        }
