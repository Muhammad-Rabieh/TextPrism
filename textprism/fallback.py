"""
Unicode Emoji Fallback Table (fallback.py)
==========================================
Provides zero-dependency Unicode emoji mappings when the 1.3 GB visual
lexicon (data/) is not installed locally. Ensures TextPrism works anywhere.
"""

EMOJI_FALLBACK = {
    # Technology & Computing
    "code": "💻", "computer": "💻", "laptop": "💻", "software": "💿",
    "program": "💻", "programming": "💻", "developer": "👨‍💻", "server": "🖥️",
    "database": "🗄️", "data": "📊", "network": "🌐", "internet": "🌐",
    "web": "🕸️", "cloud": "☁️", "api": "🔌", "plugin": "🔌",
    "bug": "🐛", "debug": "🪲", "error": "❌", "warning": "⚠️",
    "fix": "🔧", "tool": "🛠️", "gear": "⚙️", "settings": "⚙️",
    "engine": "⚙️", "robot": "🤖", "ai": "🤖", "bot": "🤖",
    "machine": "🤖", "learning": "🧠", "brain": "🧠", "neural": "🧠",
    "intelligence": "🧠", "algorithm": "🧮", "compute": "🧮",
    "terminal": "⌨️", "keyboard": "⌨️", "chip": "💾", "memory": "💾",
    "disk": "💿", "file": "📄", "folder": "📁", "document": "📄",
    "mobile": "📱", "phone": "📱", "app": "📲", "link": "🔗",
    "search": "🔍", "filter": "🔎", "zoom": "🔎",

    # Security & Safety
    "security": "🔒", "lock": "🔒", "unlock": "🔓", "key": "🔑",
    "password": "🔑", "shield": "🛡️", "safety": "🛡️", "protect": "🛡️",
    "guard": "🛡️", "firewall": "🧱", "privacy": "🕵️", "secret": "🤫",
    "verify": "✅", "check": "✅", "success": "✅", "pass": "✅",
    "fail": "❌", "danger": "☠️", "alert": "🚨", "alarm": "🚨",

    # Science, Math & Analytics
    "science": "🔬", "microscope": "🔬", "experiment": "🧪", "lab": "🧪",
    "test": "🧪", "dna": "🧬", "atom": "⚛️", "physics": "⚛️",
    "chemistry": "⚗️", "math": "📐", "chart": "📈", "graph": "📊",
    "analytics": "📊", "metric": "📏", "metrics": "📏", "measure": "📏",
    "growth": "📈", "scalability": "📈", "decline": "📉", "trend": "📈",
    "target": "🎯", "goal": "🎯", "focus": "🎯", "accuracy": "🎯",
    "prism": "🔮", "crystal": "💎", "gem": "💎", "diamond": "💎",
    "abstraction": "💎", "vision": "👁️", "eye": "👁️", "insight": "💡",
    "idea": "💡", "light": "💡", "spark": "✨", "sparkles": "✨",
    "magic": "🪄", "vibrant": "🌈", "rainbow": "🌈",

    # Actions, Speed & Movement
    "rocket": "🚀", "launch": "🚀", "fast": "⚡", "speed": "⚡",
    "efficiency": "⚡", "power": "⚡", "energy": "⚡", "lightning": "⚡",
    "bolt": "⚡", "fire": "🔥", "hot": "🔥", "flame": "🔥",
    "build": "🏗️", "construction": "🏗️", "architecture": "🏛️",
    "infrastructure": "🏛️", "blueprint": "🗺️", "plan": "📋",
    "roadmap": "🗺️", "map": "🗺️", "compass": "🧭", "navigate": "🧭",
    "direction": "🧭", "arrow": "➡️", "flow": "🌊", "pipeline": "🚰",
    "stream": "🌊", "sync": "🔄", "loop": "🔁", "reuse": "♻️",
    "recycle": "♻️", "refresh": "🔄", "update": "🔄", "upgrade": "⬆️",
    "upload": "📤", "download": "📥", "import": "📥", "export": "📤",
    "send": "📨", "receive": "📩", "deliver": "🚚", "ship": "🚢",
    "run": "🏃", "start": "▶️", "play": "▶️", "stop": "⏹️",
    "pause": "⏸️", "merge": "🔀", "consolidation": "🗜️", "split": "✂️",
    "cut": "✂️", "copy": "📋", "duplication": "📋", "paste": "📋",
    "save": "💾", "delete": "🗑️", "trash": "🗑️", "clean": "🧹",

    # Communication & Docs
    "book": "📖", "read": "📖", "write": "✍️", "edit": "✏️",
    "pen": "🖊️", "note": "📝", "notes": "📝", "list": "📋",
    "summary": "📋", "report": "📑", "manual": "📘", "guide": "📘",
    "tutorial": "🎓", "learn": "🎓", "education": "🎓", "study": "📚",
    "school": "🏫", "graduate": "🎓", "knowledge": "📚", "library": "🏛️",
    "speech": "💬", "talk": "💬", "chat": "💬", "message": "💬",
    "comment": "💭", "question": "❓", "answer": "❗", "info": "ℹ️",
    "mail": "✉️", "email": "📧", "bell": "🔔", "notify": "🔔",
    "megaphone": "📣", "announce": "📢",

    # Business, People & Organization
    "user": "👤", "users": "👥", "team": "👥", "people": "👥",
    "community": "🤝", "handshake": "🤝", "partner": "🤝", "meeting": "📅",
    "calendar": "📅", "schedule": "📅", "time": "⏰", "clock": "🕒",
    "timer": "⏱️", "hourglass": "⏳", "money": "💰", "finance": "💵",
    "dollar": "💵", "bank": "🏦", "business": "💼", "briefcase": "💼",
    "office": "🏢", "company": "🏢", "factory": "🏭", "store": "🏪",
    "cart": "🛒", "award": "🏆", "trophy": "🏆", "medal": "🏅",
    "star": "⭐", "crown": "👑", "king": "👑",

    # Objects, Structure & Nature
    "box": "📦", "package": "📦", "cube": "🧊", "layer": "🥞",
    "layers": "📚", "stack": "🥞", "core": "❤️", "heart": "❤️",
    "foundation": "🧱", "brick": "🧱", "pillar": "🏛️", "bridge": "🌉",
    "door": "🚪", "window": "🪟", "house": "🏠", "home": "🏠",
    "car": "🚗", "train": "🚆", "airplane": "✈️", "travel": "✈️",
    "world": "🌍", "earth": "🌍", "globe": "🌐", "sun": "☀️",
    "moon": "🌙", "cloud_weather": "☁️", "rain": "🌧️", "snow": "❄️",
    "tree": "🌳", "plant": "🌱", "seed": "🌱", "grow": "🌱",
    "flower": "🌸", "leaf": "🍃", "water": "💧", "ocean": "🌊",
    "mountain": "⛰️", "island": "🏝️",

    # Food & Misc
    "coffee": "☕", "tea": "🍵", "apple": "🍎", "pizza": "🍕",
    "cake": "🎂", "food": "🍽️", "music": "🎵", "art": "🎨",
    "paint": "🎨", "brush": "🖌️", "camera": "📷", "video": "🎬",
    "film": "🎞️", "game": "🎮", "puzzle": "🧩", "pattern": "🧩",
    "specialization": "🔧", "wrench": "🔧", "hammer": "🔨",
    "health": "🏥", "medical": "⚕️", "medicine": "💊", "hospital": "🏥",
    "happy": "😊", "sad": "😢", "angry": "😠", "love": "❤️",
    "fear": "😨", "surprise": "😮", "joy": "😄",

    # Extended CS, DevOps, Space, Science, Legal & Abstract Concepts
    "kubernetes": "☸️", "container": "📦", "cluster": "🖥️", "pod": "🫛",
    "deploy": "🚀", "deployment": "🚀", "node": "🟢", "service": "⚙️",
    "state": "🔄", "desired": "🎯", "scale": "📈", "scaling": "📈",
    "solar": "☀️", "planet": "🪐", "mercury": "☿️", "venus": "♀️",
    "mars": "♂️", "jupiter": "🪐", "saturn": "🪐", "orbit": "🛸",
    "galaxy": "🌌", "universe": "🌌", "space": "🚀", "gravity": "🍎",
    "quantum": "⚛️", "neural": "🧠", "photosynthesis": "🌿", "biology": "🧬",
    "gene": "🧬", "protein": "🧬", "evolution": "🧬", "climate": "🌍",
    "policy": "📜", "legal": "⚖️", "law": "⚖️", "rule": "📏",
    "regulation": "⚖️", "compliance": "✅", "consent": "🤝", "rights": "⚖️",
    "collect": "📥", "collection": "📥", "information": "ℹ️", "personal": "👤",
    "third": "🔗", "party": "🤝", "share": "🔗", "access": "🔑",
    "process": "⚙️", "method": "🧭", "technique": "🛠️", "system": "🖥️",
    "model": "🧩", "theory": "💡", "concept": "💡", "principle": "📐",
    "structure": "🏗️", "function": "⚡", "variable": "🔢", "array": "📊",
    "matrix": "🔢", "vector": "➡️", "probability": "🎲", "statistics": "📊",
    "economy": "💹", "market": "📈", "revenue": "💰", "profit": "💰",
    "strategy": "♟️", "workflow": "🔄", "result": "🎯", "effect": "💥",
    "cause": "🔍", "problem": "❓", "solution": "💡", "example": "📌",
    "change": "🔄", "value": "💎", "input": "📥", "output": "📤",
    "signal": "📡", "wave": "🌊", "frequency": "📻", "circuit": "🔌",
    "voltage": "⚡", "temperature": "🌡️", "pressure": "🗜️", "force": "💪",
    "velocity": "💨", "energy": "⚡", "power": "⚡", "light": "💡",
    "sound": "🔊", "history": "🏛️", "culture": "🎭", "language": "🗣️",
}


def _stem_candidates(w: str) -> list:
    """Generate simple morphological stem candidates for a lowercase word."""
    candidates = [w]
    if len(w) > 4 and w.endswith("ies"):
        candidates.append(w[:-3] + "y")
    if len(w) > 4 and w.endswith("es"):
        candidates.append(w[:-2])
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        candidates.append(w[:-1])
    if len(w) > 5 and w.endswith("ing"):
        candidates.append(w[:-3])
        candidates.append(w[:-3] + "e")
    if len(w) > 4 and w.endswith("ed"):
        candidates.append(w[:-2])
        candidates.append(w[:-1])
    if len(w) > 5 and w.endswith("tion"):
        candidates.append(w[:-4])
        candidates.append(w[:-4] + "te")
    return candidates


def fallback_lookup(word: str) -> dict:
    """
    Look up a word in the built-in Unicode emoji fallback table.
    Returns a standardized icon dict compatible with EmojiEngine.lookup().
    """
    w = word.lower().strip()
    for cand in _stem_candidates(w):
        if cand in EMOJI_FALLBACK:
            return {
                "type": "unicode",
                "char": EMOJI_FALLBACK[cand],
                "keyword": cand,
                "match": "exact" if cand == w else "partial",
                "filename": None,
                "path": None,
                "src": None,
            }

    # Simple substring / stem match (e.g. "rockets" -> "rocket", "databases" -> "database")
    for key, char in EMOJI_FALLBACK.items():
        if len(w) >= 4 and len(key) >= 4 and (w.startswith(key) or key.startswith(w)):
            return {
                "type": "unicode",
                "char": char,
                "keyword": key,
                "match": "partial",
                "filename": None,
                "path": None,
                "src": None,
            }

    return {
        "type": "none",
        "char": None,
        "keyword": w,
        "match": "none",
        "filename": None,
        "path": None,
        "src": None,
    }
