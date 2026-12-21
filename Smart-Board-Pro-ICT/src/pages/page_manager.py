"""Multi-page whiteboard document model with per-page undo stacks."""

from __future__ import annotations

import copy
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Tuple

from src.canvas.commands import CommandStack
from src.canvas.objects import BoardObject


DEFAULT_BACKGROUND_STYLE = "slate_blue"

# (key, display_label, fill_hex, line_hex, is_dark, pattern_kind)
PAGE_BACKGROUNDS: List[Tuple[str, str, str, str, bool, str]] = [
    ("slate_blue", "Slate Blue (#495b7b) · RGB(73,91,123)", "#495B7B", "#5E7194", True, "solid"),
    ("white", "White (#ffffff) · RGB(255,255,255)", "#FFFFFF", "#E2E8F0", False, "solid"),
    ("charcoal_gray", "Charcoal Gray (#535252) · RGB(83,82,82)", "#535252", "#6B6A6A", True, "solid"),
    ("warm_cream", "Warm Cream (#f9e3c9) · RGB(249,227,201)", "#F9E3C9", "#E5C8A8", False, "solid"),
    ("sage_green", "Sage Green (#717e6c) · RGB(113,126,108)", "#717E6C", "#889683", True, "solid"),
]

_LEGACY_BG_SPECS: List[Tuple[str, str, str, str, bool, str]] = [
    ("grid", "Grid Whiteboard (White)", "#FFFFFF", "#E2E8F0", False, "grid"),
    ("cream_board", "Cream / Ivory Whiteboard", "#FFFBEB", "#FDE68A", False, "solid"),
    ("sky_blue_board", "Sky Blue Whiteboard", "#EFF6FF", "#BFDBFE", False, "solid"),
    ("mint_green_board", "Mint Green Whiteboard", "#ECFDF5", "#A7F3D0", False, "solid"),
    ("soft_yellow_board", "Warm Yellow Whiteboard", "#FEFCE8", "#FDE047", False, "solid"),
    ("lavender_board", "Lavender Whiteboard", "#F5F3FF", "#DDD6FE", False, "solid"),
    ("rose_board", "Soft Pink Whiteboard", "#FFF1F2", "#FECDD3", False, "solid"),
    ("slate_gray_board", "Soft Gray Whiteboard", "#F1F5F9", "#CBD5E1", False, "solid"),
    ("dark_navy_board", "Dark Navy Smartboard", "#0F172A", "#1E293B", True, "solid"),
    ("blackboard", "Classic Blackboard", "#111827", "#374151", True, "solid"),
    ("chalkboard", "Green Chalkboard", "#0F2A24", "#1F4D42", True, "solid"),
    ("lined", "Lined Notebook", "#FFFFFF", "#CBD5E1", False, "lined"),
    ("dot_grid", "Dot Grid", "#FFFFFF", "#94A3B8", False, "dot_grid"),
]

_BG_SPEC_MAP: Dict[str, Tuple[str, str, str, str, bool, str]] = {
    key: (key, label, fill_hex, line_hex, is_dark, pattern)
    for (key, label, fill_hex, line_hex, is_dark, pattern) in (*_LEGACY_BG_SPECS, *PAGE_BACKGROUNDS)
}


def get_background_spec(style: str) -> Tuple[str, str, str, str, bool, str]:
    """Return (key, label, fill_hex, line_hex, is_dark, pattern_kind) for a background key."""
    return _BG_SPEC_MAP.get(style, _BG_SPEC_MAP[DEFAULT_BACKGROUND_STYLE])


@dataclass
class BoardPage:
    """Represents a single teaching slide/page in a Smart Board Pro ICT project."""

    page_id: str = field(default_factory=lambda: uuid.uuid4().hex[:10])
    title: str = "Page 1"
    background_style: str = DEFAULT_BACKGROUND_STYLE
    objects: List[BoardObject] = field(default_factory=list)
    commands: CommandStack = field(default_factory=CommandStack, repr=False)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "page_id": self.page_id,
            "title": self.title,
            "background_style": self.background_style,
            "objects": [obj.to_dict() for obj in self.objects],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BoardPage":
        raw_objs = data.get("objects", [])
        objs = [BoardObject.from_dict(item) for item in raw_objs]
        return cls(
            page_id=str(data.get("page_id", uuid.uuid4().hex[:10])),
            title=str(data.get("title", "Page")),
            background_style=str(data.get("background_style", DEFAULT_BACKGROUND_STYLE)),
            objects=objs,
        )


class PageManager:
    """Manages ordered pages and active page selection."""

    def __init__(self, default_background: str = DEFAULT_BACKGROUND_STYLE) -> None:
        self.default_background = default_background
        self.pages: List[BoardPage] = [
            BoardPage(title="Page 1", background_style=default_background)
        ]
        self.current_index: int = 0

    @property
    def current_page(self) -> BoardPage:
        self.current_index = max(0, min(self.current_index, len(self.pages) - 1))
        return self.pages[self.current_index]

    def add_page(self, title: str = "", background: str = "") -> int:
        idx = len(self.pages) + 1
        page = BoardPage(
            title=title or f"Page {idx}",
            background_style=background or self.current_page.background_style,
        )
        self.pages.append(page)
        self.current_index = len(self.pages) - 1
        return self.current_index

    def duplicate_page(self, index: int) -> int:
        if not (0 <= index < len(self.pages)):
            return self.current_index
        src = self.pages[index]
        cloned_objs = [BoardObject.from_dict(o.to_dict()) for o in src.objects]
        new_page = BoardPage(
            title=f"{src.title} (Copy)",
            background_style=src.background_style,
            objects=cloned_objs,
        )
        insert_pos = index + 1
        self.pages.insert(insert_pos, new_page)
        self.current_index = insert_pos
        return self.current_index

    def delete_page(self, index: int) -> bool:
        if len(self.pages) <= 1 or not (0 <= index < len(self.pages)):
            return False
        self.pages.pop(index)
        self.current_index = max(0, min(self.current_index, len(self.pages) - 1))
        return True

    def move_page(self, from_idx: int, to_idx: int) -> bool:
        if not (0 <= from_idx < len(self.pages)) or not (0 <= to_idx < len(self.pages)):
            return False
        if from_idx == to_idx:
            return False
        page = self.pages.pop(from_idx)
        self.pages.insert(to_idx, page)
        self.current_index = to_idx
        return True

    def select_page(self, index: int) -> BoardPage:
        self.current_index = max(0, min(index, len(self.pages) - 1))
        return self.current_page

    def reset_new_project(self, default_background: str = "") -> None:
        bg = default_background or self.default_background
        self.pages = [BoardPage(title="Page 1", background_style=bg)]
        self.current_index = 0

    def to_list(self) -> List[Dict[str, Any]]:
        return [p.to_dict() for p in self.pages]

    def load_from_list(self, items: List[Dict[str, Any]]) -> None:
        if not items:
            self.reset_new_project()
            return
        self.pages = [BoardPage.from_dict(item) for item in items]
        self.current_index = 0
