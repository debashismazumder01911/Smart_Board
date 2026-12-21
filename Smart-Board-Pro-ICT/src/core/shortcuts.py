"""Keyboard shortcut definitions and registration for Smart Board Pro ICT."""

from __future__ import annotations

from typing import Callable, Dict, Tuple

from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QWidget


DEFAULT_SHORTCUTS: Dict[str, Tuple[str, str]] = {
    "new_project": ("Ctrl+N", "Create a new lesson project"),
    "open_project": ("Ctrl+O", "Open an existing .sbict project"),
    "save_project": ("Ctrl+S", "Save current project"),
    "save_project_as": ("Ctrl+Shift+S", "Save project to a new path"),
    "export_project": ("Ctrl+E", "Export lesson to PDF/PNG/SVG/HTML"),
    "undo": ("Ctrl+Z", "Undo last drawing action"),
    "redo": ("Ctrl+Y", "Redo last undone action"),
    "redo_alt": ("Ctrl+Shift+Z", "Redo last undone action"),
    "tool_select": ("V", "Switch to Select tool"),
    "tool_pen": ("P", "Switch to Pen tool"),
    "tool_highlighter": ("H", "Switch to Highlighter tool"),
    "tool_eraser": ("E", "Switch to Duster Eraser tool"),
    "tool_area_eraser": ("Shift+E", "Switch to Selection Eraser tool"),
    "tool_shapes": ("S", "Switch to Shapes tool"),
    "tool_text": ("T", "Switch to Bangla/English Text tool"),
    "tool_ruler": ("R", "Toggle virtual Ruler & Protractor"),
    "zoom_in": ("Ctrl+=", "Zoom in canvas"),
    "zoom_out": ("Ctrl+-", "Zoom out canvas"),
    "zoom_reset": ("Ctrl+0", "Reset canvas zoom to 100%"),
    "prev_page": ("PgUp", "Go to previous page"),
    "next_page": ("PgDown", "Go to next page"),
    "new_page": ("Ctrl+Shift+N", "Add a new blank page"),
    "toggle_fullscreen": ("F11", "Toggle fullscreen classroom presentation mode"),
    "toggle_spotlight": ("Ctrl+B", "Toggle spotlight focus overlay"),
}


class ShortcutManager:
    """Binds keyboard shortcuts to MainWindow callbacks without duplication."""

    def __init__(self, parent: QWidget) -> None:
        self._parent = parent
        self._shortcuts: Dict[str, QShortcut] = {}

    def register(self, action_id: str, callback: Callable[[], None]) -> None:
        if action_id not in DEFAULT_SHORTCUTS:
            return
        sequence_str, _desc = DEFAULT_SHORTCUTS[action_id]
        shortcut = QShortcut(QKeySequence(sequence_str), self._parent)
        shortcut.activated.connect(callback)
        self._shortcuts[action_id] = shortcut

    def register_many(self, mapping: Dict[str, Callable[[], None]]) -> None:
        for action_id, callback in mapping.items():
            self.register(action_id, callback)
