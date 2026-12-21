"""Automated unit tests for core board objects, geometry, stroke splitting, and settings."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.canvas.objects import (
    BoardObject,
    ICTCardObject,
    ImageObject,
    ShapeObject,
    StrokeObject,
    StrokePoint,
    TextObject,
)
from src.core.settings import AppSettings, tr


class TestCoreObjectsAndSettings(unittest.TestCase):
    def test_stroke_roundtrip_and_hit_test(self) -> None:
        stroke = StrokeObject(
            color="#0284C7",
            width=4.0,
            points=[StrokePoint(10, 10, 0.8), StrokePoint(110, 10, 0.9)],
        )
        self.assertTrue(stroke.contains_point(60, 14, tolerance=8.0))
        self.assertFalse(stroke.contains_point(60, 90, tolerance=8.0))

        stroke.translate(15, 25)
        self.assertAlmostEqual(stroke.points[0].x, 25.0)
        self.assertAlmostEqual(stroke.points[0].y, 35.0)

        restored = BoardObject.from_dict(stroke.to_dict())
        self.assertIsInstance(restored, StrokeObject)
        self.assertEqual(restored.color, "#0284C7")
        self.assertEqual(len(restored.points), 2)

    def test_partial_eraser_splits_stroke(self) -> None:
        stroke = StrokeObject(
            points=[StrokePoint(x * 10.0, 50.0) for x in range(11)]
        )
        fragments = stroke.split_by_eraser(50.0, 50.0, radius=12.0)
        self.assertIsNotNone(fragments)
        assert fragments is not None
        self.assertEqual(len(fragments), 2)
        self.assertTrue(all(len(f.points) >= 2 for f in fragments))

        # Untouched region returns None
        self.assertIsNone(stroke.split_by_eraser(500.0, 500.0, radius=10.0))

    def test_bangla_text_and_ict_card_serialization(self) -> None:
        txt = TextObject(
            x=40,
            y=60,
            text="স্বাগতম — সংখ্যা পদ্ধতি ও লজিক গেট",
            font_family="Noto Sans Bengali",
            bold=True,
        )
        raw = json.dumps(txt.to_dict(), ensure_ascii=False)
        parsed = BoardObject.from_dict(json.loads(raw))
        self.assertIsInstance(parsed, TextObject)
        self.assertEqual(parsed.text, "স্বাগতম — সংখ্যা পদ্ধতি ও লজিক গেট")
        self.assertTrue(parsed.bold)

        card = ICTCardObject(
            title="Truth Table",
            headers=["A", "B", "Y"],
            rows=[["0", "0", "0"], ["1", "1", "1"]],
        )
        card_restored = BoardObject.from_dict(card.to_dict())
        self.assertIsInstance(card_restored, ICTCardObject)
        self.assertEqual(card_restored.rows[1], ["1", "1", "1"])

    def test_shape_and_image_serialization(self) -> None:
        shape = ShapeObject(shape_kind="arrow", x1=0, y1=0, x2=100, y2=0)
        self.assertTrue(shape.contains_point(50, 3))
        self.assertFalse(shape.contains_point(50, 40))

        img = ImageObject(x=10, y=20, width=200, height=150, image_base64="AAAA", caption="diagram.png")
        restored_img = BoardObject.from_dict(img.to_dict())
        self.assertIsInstance(restored_img, ImageObject)
        self.assertEqual(restored_img.caption, "diagram.png")

    def test_localization_strings(self) -> None:
        self.assertEqual(tr("en", "pen"), "Pen")
        self.assertEqual(tr("bn", "pen"), "কলম")
        self.assertEqual(tr("bn", "logic_gates"), "লজিক গেট")

    def test_tools_and_command_stack_undo_redo(self) -> None:
        from src.canvas.commands import AddObjectCommand, CommandStack, RemoveObjectsCommand
        from src.tools.eraser import EraserTool
        from src.tools.pen import PenTool
        from src.tools.shapes import ShapeTool
        from src.tools.text import TextTool

        objects = []
        stack = CommandStack()

        pen = PenTool(color="#0284C7", width=4.0)
        pen.begin(10, 10, 0.8)
        pen.move(60, 10, 0.8)
        stroke = pen.end()
        self.assertIsNotNone(stroke)
        assert stroke is not None
        stack.push_and_execute(AddObjectCommand(stroke), objects)
        self.assertEqual(len(objects), 1)

        sh = ShapeTool(shape_kind="rectangle")
        sh.begin(100, 100)
        sh.move(200, 200, constrain=True)
        shape = sh.end()
        self.assertIsNotNone(shape)
        assert shape is not None
        stack.push_and_execute(AddObjectCommand(shape), objects)
        self.assertEqual(len(objects), 2)

        txt_tool = TextTool()
        txt_obj = txt_tool.create_text_object(30, 200, "আইসিটি পাঠ")
        stack.push_and_execute(AddObjectCommand(txt_obj), objects)
        self.assertEqual(len(objects), 3)

        eraser = EraserTool(radius=15.0, mode="stroke")
        to_rem, _ = eraser.erase_at(35, 10, objects)
        self.assertEqual(len(to_rem), 1)
        stack.push_and_execute(RemoveObjectsCommand(to_rem), objects)
        self.assertEqual(len(objects), 2)

        self.assertTrue(stack.undo(objects))
        self.assertEqual(len(objects), 3)
        self.assertTrue(stack.redo(objects))
        self.assertEqual(len(objects), 2)

    def test_pen_smoothing_and_dirty_bounds(self) -> None:
        from src.tools.pen import PenTool, smooth_points_chaikin

        pen = PenTool(color="#1E293B", width=4.0)
        pen.begin(0.0, 0.0, 0.8)
        # Micro jitter under threshold is filtered out
        self.assertFalse(pen.move(0.4, 0.4, 0.8))
        # Real movement updates smoothed stroke
        self.assertTrue(pen.move(20.0, 2.0, 0.8))
        self.assertTrue(pen.move(40.0, 18.0, 0.8))
        self.assertTrue(pen.move(70.0, 22.0, 0.8))

        bounds = pen.recent_dirty_bounds()
        self.assertIsNotNone(bounds)
        assert bounds is not None
        self.assertLess(bounds[0], bounds[2])
        self.assertLess(bounds[1], bounds[3])

        stroke = pen.end()
        self.assertIsNotNone(stroke)
        assert stroke is not None
        # Endpoints preserved after Chaikin refinement (including exact pen-up anchor)
        self.assertAlmostEqual(stroke.points[0].x, 0.0)
        self.assertAlmostEqual(stroke.points[0].y, 0.0)
        self.assertAlmostEqual(stroke.points[-1].x, 70.0)
        self.assertAlmostEqual(stroke.points[-1].y, 22.0)
        self.assertGreater(len(stroke.points), 4)

        # Velocity-based modulation for default mouse/touch pressure
        vel_pen = PenTool(color="#1E293B", width=4.0, pen_style="pen")
        vel_pen.begin(0.0, 0.0)
        vel_pen.move(2.5, 0.5)   # slow step -> heavier ink
        vel_pen.move(35.0, 1.0)  # fast sweep -> lighter/faster ink
        vel_stroke = vel_pen.end()
        self.assertIsNotNone(vel_stroke)
        assert vel_stroke is not None
        self.assertAlmostEqual(vel_stroke.points[-1].x, 35.0)
        self.assertLess(vel_stroke.points[-1].pressure, vel_stroke.points[0].pressure)

        raw = [StrokePoint(0, 0), StrokePoint(20, 0), StrokePoint(20, 20), StrokePoint(40, 20)]
        refined = smooth_points_chaikin(raw, passes=1)
        self.assertEqual((refined[0].x, refined[0].y), (0, 0))
        self.assertEqual((refined[-1].x, refined[-1].y), (40, 20))
        self.assertEqual(len(refined), 8)

    def test_duster_continuous_batch_and_selection_area_eraser(self) -> None:
        from src.canvas.commands import CommandStack, CompositeCommand, RemoveObjectsCommand, ReplaceObjectsCommand
        from src.tools.eraser import EraserTool

        # 1. Selection Area Eraser slices strokes at rectangle borders & deletes enclosed shapes
        long_stroke = StrokeObject(
            points=[StrokePoint(0.0, 50.0), StrokePoint(100.0, 50.0), StrokePoint(200.0, 50.0)],
            width=4.0,
        )
        enclosed_shape = ShapeObject(shape_kind="rectangle", x1=90.0, y1=20.0, x2=130.0, y2=80.0)
        outside_text = TextObject(x=300.0, y=300.0, text="বাইরের লেখা")
        objects = [long_stroke, enclosed_shape, outside_text]

        eraser = EraserTool(radius=24.0, mode="duster")
        to_rem, to_split = eraser.erase_in_rect(80.0, 10.0, 140.0, 90.0, objects)

        self.assertIn(enclosed_shape, to_rem)
        self.assertNotIn(outside_text, to_rem)
        self.assertEqual(len(to_split), 1)
        _orig, frags = to_split[0]
        self.assertEqual(len(frags), 2)
        self.assertAlmostEqual(frags[0].points[0].x, 0.0)
        self.assertAlmostEqual(frags[0].points[-1].x, 80.0)
        self.assertAlmostEqual(frags[1].points[0].x, 140.0)
        self.assertAlmostEqual(frags[1].points[-1].x, 200.0)

        stack = CommandStack()
        sel_batch = CompositeCommand(description="Selection Erase")
        if to_rem:
            sel_batch.append_and_execute(RemoveObjectsCommand(to_rem, "Selection Erase"), objects)
        for old_s, rep in to_split:
            sel_batch.append_and_execute(ReplaceObjectsCommand(old_s, rep, "Selection Erase"), objects)
        stack.push_executed(sel_batch)
        self.assertEqual(len(objects), 3)  # outside_text + 2 remaining stroke fragments
        self.assertTrue(stack.undo(objects))
        self.assertEqual(len(objects), 3)
        self.assertIn(enclosed_shape, objects)

        # 2. Continuous Duster swipe interpolates across fast sweep as 1 single Undo step
        vertical_line = StrokeObject(points=[StrokePoint(100.0, y * 10.0) for y in range(11)])
        dust_objects = [vertical_line]
        duster_batch = CompositeCommand(description="Duster Erase")
        changed = eraser.erase_along_into_batch(
            20.0, 50.0, 180.0, 50.0, dust_objects, duster_batch, radius_override=20.0, force_mode="duster"
        )
        self.assertTrue(changed)
        stack.push_executed(duster_batch)
        self.assertGreaterEqual(len(dust_objects), 2)
        self.assertTrue(stack.undo(dust_objects))
        self.assertEqual(len(dust_objects), 1)
        self.assertEqual(len(dust_objects[0].points), 11)


if __name__ == "__main__":
    unittest.main()
