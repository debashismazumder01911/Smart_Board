"""PySide6 UI smoke tests (runs in offscreen mode when PySide6 is installed)."""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    import PySide6  # noqa: F401
    HAS_PYSIDE6 = True
except ImportError:
    HAS_PYSIDE6 = False


@unittest.skipUnless(HAS_PYSIDE6, "PySide6 not installed in this environment")
class TestPySide6UISmoke(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def test_main_window_and_ict_tools_boot(self) -> None:
        from src.core.settings import AppSettings
        from src.ui.main_window import MainWindow

        win = MainWindow(settings=AppSettings())
        win.open_ict_tool("number_system")
        win.open_ict_tool("logic_gates")
        win.open_ict_tool("flowchart")
        win.open_ict_tool("database_lab")
        win.open_ict_tool("code_editor")
        win.open_ict_tool("translator")
        win.open_ict_tool("calculator")
        self.assertIn("calculator", win._ict_widgets)

        # Freehand pen ignores snap_to_grid while shapes still honor it
        win.canvas.snap_to_grid = True
        win.canvas.grid_size = 32
        self.assertEqual(win.canvas._snap_if_needed(17.5, 43.25, allow_grid=False), (17.5, 43.25))
        self.assertEqual(win.canvas._snap_if_needed(17.5, 43.25, allow_grid=True), (32.0, 32.0))

        # Simulate pen stroke + undo + redo
        win.canvas.pen_tool.begin(50, 50, 0.8)
        win.canvas.pen_tool.move(120, 90, 0.8)
        stroke = win.canvas.pen_tool.end()
        self.assertIsNotNone(stroke)
        assert stroke is not None
        win.canvas.add_object_direct(stroke)
        self.assertEqual(len(win.canvas.objects), 1)
        win.canvas.undo()
        self.assertEqual(len(win.canvas.objects), 0)
        win.canvas.redo()
        self.assertEqual(len(win.canvas.objects), 1)

        # Verify Pen writing creates no focus outline, IME box, or stale selection
        from PySide6.QtCore import QPointF, Qt

        self.assertEqual(win.canvas.focusPolicy(), Qt.FocusPolicy.NoFocus)
        self.assertFalse(win.canvas.testAttribute(Qt.WidgetAttribute.WA_InputMethodEnabled))
        win._on_tool_selected("pen")
        win.canvas._handle_pointer_begin(QPointF(200, 200), 0.7)
        self.assertIsNone(win.canvas._selected_id)
        win.canvas._handle_pointer_move(QPointF(240, 220), 0.7)
        win.canvas._handle_pointer_end()

        # Verify both Selection Eraser & Duster Eraser toolbar tools
        self.assertIn("area_eraser", win.toolbar._tool_buttons)
        self.assertIn("eraser", win.toolbar._tool_buttons)
        win._on_tool_selected("area_eraser")
        win.canvas._apply_area_erase(40, 40, 130, 100)
        self.assertEqual(len(win.canvas.objects), 1)
        win.canvas.undo()
        self.assertEqual(len(win.canvas.objects), 2)
        win.close()


if __name__ == "__main__":
    unittest.main()
