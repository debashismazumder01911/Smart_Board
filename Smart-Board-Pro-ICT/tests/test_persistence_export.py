"""Automated tests for PageManager, .sbict ProjectStore, Crash Recovery, and SVG/HTML Export."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.canvas.objects import ShapeObject, StrokeObject, StrokePoint, TextObject
from src.database.project_store import ProjectStore
from src.export.exporter import LessonExporter
from src.pages.page_manager import PageManager
from src.services.recovery import RecoveryManager


class TestPersistenceAndExport(unittest.TestCase):
    def test_page_manager_crud(self) -> None:
        pm = PageManager(default_background="grid")
        self.assertEqual(len(pm.pages), 1)
        pm.current_page.objects.append(TextObject(x=20, y=30, text="বাংলা শিরোনাম"))

        idx2 = pm.add_page("Slide 2", "chalkboard")
        self.assertEqual(idx2, 1)
        self.assertEqual(pm.current_page.background_style, "chalkboard")

        dup_idx = pm.duplicate_page(0)
        self.assertEqual(dup_idx, 1)
        self.assertEqual(len(pm.pages), 3)
        self.assertEqual(pm.pages[1].objects[0].text, "বাংলা শিরোনাম")  # type: ignore[attr-defined]

        self.assertTrue(pm.delete_page(2))
        self.assertEqual(len(pm.pages), 2)

    def test_sbict_save_load_and_recovery(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            pm = PageManager()
            pm.current_page.objects.append(
                StrokeObject(points=[StrokePoint(10, 10), StrokePoint(80, 90)], color="#DC2626")
            )
            pm.current_page.objects.append(
                ShapeObject(shape_kind="diamond", x1=100, y1=100, x2=220, y2=180)
            )
            pm.current_page.objects.append(
                TextObject(x=150, y=220, text="অধ্যায় ৩: সংখ্যা পদ্ধতি")
            )

            project_file = tmp_dir / "ict_lesson.sbict"
            saved_path = ProjectStore.save_project(str(project_file), pm, title="HSC ICT Ch3")
            self.assertTrue(saved_path.exists())

            pm_loaded = PageManager()
            payload = ProjectStore.load_project(str(saved_path), pm_loaded)
            self.assertEqual(payload["title"], "HSC ICT Ch3")
            self.assertEqual(len(pm_loaded.pages), 1)
            self.assertEqual(len(pm_loaded.current_page.objects), 3)
            self.assertEqual(pm_loaded.current_page.objects[2].text, "অধ্যায় ৩: সংখ্যা পদ্ধতি")  # type: ignore[attr-defined]

            # Crash recovery snapshot test
            rec_mgr = RecoveryManager(recovery_dir=tmp_dir / "recovery")
            rec_mgr.write_snapshot(pm, active_project_path=str(saved_path))
            info = rec_mgr.find_latest_recovery()
            self.assertIsNotNone(info)
            assert info is not None
            self.assertEqual(info.page_count, 1)

            rec_mgr.clear_recovery_files()
            self.assertIsNone(rec_mgr.find_latest_recovery())

    def test_svg_and_html_export_with_bangla_unicode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            pm = PageManager()
            pm.current_page.objects.append(
                StrokeObject(points=[StrokePoint(5, 5), StrokePoint(120, 80)])
            )
            pm.current_page.objects.append(
                TextObject(x=50, y=100, text="ডিজিটাল ডিভাইস — Logic Gates")
            )

            svg_out = LessonExporter.export_svg(pm.current_page, str(tmp_dir / "slide1.svg"))
            svg_text = svg_out.read_text(encoding="utf-8")
            self.assertIn("<svg", svg_text)
            self.assertIn("ডিজিটাল ডিভাইস", svg_text)

            html_out = LessonExporter.export_html_handout(pm, str(tmp_dir / "handout.html"), "ICT Class")
            html_text = html_out.read_text(encoding="utf-8")
            self.assertIn("ICT Class", html_text)
            self.assertIn("ডিজিটাল ডিভাইস", html_text)

    def test_colored_whiteboard_backgrounds_and_svg_export(self) -> None:
        from src.core.settings import AppSettings
        from src.export.exporter import render_page_to_svg_string
        from src.pages.page_manager import PAGE_BACKGROUNDS, get_background_spec

        expected_hexes = ["#495B7B", "#FFFFFF", "#535252", "#F9E3C9", "#717E6C"]
        self.assertEqual([bg[2].upper() for bg in PAGE_BACKGROUNDS], expected_hexes)

        # Default background must be #495B7B (73, 91, 123)
        default_pm = PageManager()
        self.assertEqual(default_pm.current_page.background_style, "slate_blue")
        self.assertEqual(get_background_spec(default_pm.current_page.background_style)[2].upper(), "#495B7B")
        self.assertEqual(AppSettings().default_background, "slate_blue")

        for key, _label, fill_hex, _line_hex, _is_dark, _pattern in PAGE_BACKGROUNDS:
            spec = get_background_spec(key)
            self.assertEqual(spec[0], key)
            default_pm.current_page.background_style = key
            svg = render_page_to_svg_string(default_pm.current_page)
            self.assertIn(f'fill="{fill_hex}"', svg)


if __name__ == "__main__":
    unittest.main()
