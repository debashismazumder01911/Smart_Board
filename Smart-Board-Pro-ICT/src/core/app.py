"""Qt Application bootstrapper with Bangla Unicode font loading and recovery startup."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import List, Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QFontDatabase, QIcon
from PySide6.QtWidgets import QApplication, QMessageBox, QProxyStyle, QStyle

from src import __app_name__, __organization__, __version__
from src.core.settings import AppSettings, get_base_resource_dir
from src.services.recovery import RecoveryManager
from src.ui.main_window import MainWindow


class _NoFocusRectProxyStyle(QProxyStyle):
    """Disable dotted/blue focus rectangles across canvas and toolbar controls."""

    def drawPrimitive(self, element, option, painter, widget=None):  # type: ignore[override]
        if element == QStyle.PrimitiveElement.PE_FrameFocusRect:
            return
        super().drawPrimitive(element, option, painter, widget)


def load_bundled_fonts() -> List[str]:
    """Load any .ttf/.otf Bangla & monospace fonts placed inside assets/fonts/."""
    loaded_families: List[str] = []
    fonts_dir = get_base_resource_dir() / "assets" / "fonts"
    if not fonts_dir.exists():
        return loaded_families
    for font_file in sorted(fonts_dir.iterdir()):
        if font_file.suffix.lower() in {".ttf", ".otf"}:
            font_id = QFontDatabase.addApplicationFont(str(font_file))
            if font_id >= 0:
                loaded_families.extend(QFontDatabase.applicationFontFamilies(font_id))
    return loaded_families


def configure_default_font(app: QApplication, preferred_family: str) -> None:
    """Configure crisp Bangla + English Unicode fallback font on Windows & Linux."""
    available = set(QFontDatabase.families())
    candidates = [
        preferred_family,
        "Noto Sans Bengali",
        "Kalpurush",
        "Nirmala UI",
        "Vrinda",
        "Segoe UI",
        "DejaVu Sans",
    ]
    chosen = next((name for name in candidates if name in available), "Segoe UI")
    font = QFont(chosen, 10)
    font.setStyleHint(QFont.StyleHint.SansSerif)
    font.setStyleStrategy(QFont.StyleStrategy.PreferQuality | QFont.StyleStrategy.PreferAntialias)
    app.setFont(font)


def run_application(argv: Optional[List[str]] = None) -> int:
    """Create QApplication, handle crash recovery, and launch MainWindow."""
    args = argv if argv is not None else sys.argv

    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(args)
    app.setStyle(_NoFocusRectProxyStyle(app.style()))
    app.setApplicationName(__app_name__)
    app.setOrganizationName(__organization__)
    app.setApplicationVersion(__version__)

    # Enable touch-to-mouse synthesis only as fallback; our board handles QTouchEvent natively
    app.setAttribute(Qt.ApplicationAttribute.AA_SynthesizeMouseForUnhandledTouchEvents, True)

    settings = AppSettings.load()
    load_bundled_fonts()
    configure_default_font(app, settings.font_family)

    icon_path = get_base_resource_dir() / "assets" / "icons" / "app_icon.svg"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    window = MainWindow(settings=settings)

    # Check if an unsaved recovery snapshot exists from an unexpected shutdown
    recovery_mgr = RecoveryManager()
    snapshot_info = recovery_mgr.find_latest_recovery()
    if snapshot_info is not None:
        reply = QMessageBox.question(
            window,
            "Recover Unsaved Lesson",
            (
                f"An autosaved recovery snapshot was found from {snapshot_info.modified_label}.\n"
                "Would you like to restore your previous classroom session?"
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if reply == QMessageBox.StandardButton.Yes:
            window.restore_recovery_snapshot(snapshot_info.path)
        else:
            recovery_mgr.clear_recovery_files()

    # Open project passed on command line (e.g. double-clicking a .sbict file on Windows)
    file_args = [a for a in args[1:] if not a.startswith("-") and Path(a).exists()]
    if file_args:
        window.open_project_file(file_args[0])

    if settings.window_maximized:
        window.showMaximized()
    else:
        window.resize(1366, 820)
        window.show()

    exit_code = app.exec()
    # Normal clean shutdown clears active recovery snapshots
    recovery_mgr.clear_recovery_files()
    return exit_code
