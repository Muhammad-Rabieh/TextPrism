"""JSON Annotation Map Renderer."""

import json
from typing import Any, Dict, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from ..overlay import OverlayResult


def to_dict_map(result: "OverlayResult") -> Dict[str, Any]:
    """Convert an OverlayResult to a JSON-serializable dictionary."""
    return {
        "original_text": result.original_text,
        "paragraphs": [
            {
                "index": sl.index,
                "start": sl.start,
                "end": sl.end,
                "original_text": sl.text,
                "annotation": result.annotations[i].to_dict() if i < len(result.annotations) else None,
            }
            for i, sl in enumerate(result.slices)
        ],
    }


def render_json_map(result: "OverlayResult", indent: Optional[int] = 2) -> str:
    """Serialize an OverlayResult into a JSON annotation map string."""
    return json.dumps(to_dict_map(result), indent=indent, ensure_ascii=False)
