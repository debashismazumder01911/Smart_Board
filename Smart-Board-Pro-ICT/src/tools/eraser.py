"""Duster (palm / multi-finger / partial), whole-object, and selection-area eraser tool."""

from __future__ import annotations

import math
from typing import List, Optional, Tuple

from src.canvas.commands import CompositeCommand, RemoveObjectsCommand, ReplaceObjectsCommand
from src.canvas.objects import BoardObject, StrokeObject


class EraserTool:
    """Supports Duster wiping, partial point splitting, whole-object erasing, and area selection erasing."""

    def __init__(self, radius: float = 24.0, mode: str = "duster") -> None:
        self.radius = max(6.0, radius)
        self.mode = mode  # "duster" | "point" | "stroke" | "area"

    def effective_radius(self, radius_override: Optional[float] = None, mode_override: Optional[str] = None) -> float:
        active_mode = mode_override or self.mode
        if radius_override is not None:
            return max(8.0, radius_override)
        if active_mode == "duster":
            return max(self.radius, 42.0)
        return self.radius

    def erase_at(
        self,
        x: float,
        y: float,
        objects: List[BoardObject],
        radius_override: Optional[float] = None,
        force_mode: Optional[str] = None,
    ) -> Tuple[List[BoardObject], List[Tuple[StrokeObject, List[StrokeObject]]]]:
        """
        Evaluate erasure at (x, y).
        Returns:
          (whole_objects_to_remove, [(original_stroke, replacement_fragments), ...])
        """
        active_mode = force_mode or self.mode
        eff_r = self.effective_radius(radius_override=radius_override, mode_override=active_mode)
        to_remove: List[BoardObject] = []
        to_split: List[Tuple[StrokeObject, List[StrokeObject]]] = []

        for obj in objects:
            if obj.locked:
                continue
            if active_mode in {"point", "duster"} and isinstance(obj, StrokeObject):
                split_res = obj.split_by_eraser(x, y, eff_r)
                if split_res is not None:
                    if len(split_res) == 0:
                        to_remove.append(obj)
                    else:
                        to_split.append((obj, split_res))
            else:
                if obj.contains_point(x, y, tolerance=eff_r):
                    to_remove.append(obj)

        return to_remove, to_split

    def erase_along_into_batch(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        objects: List[BoardObject],
        batch: CompositeCommand,
        radius_override: Optional[float] = None,
        force_mode: Optional[str] = None,
    ) -> bool:
        """Interpolate continuous erase steps along (x1, y1) -> (x2, y2) into an undoable batch."""
        active_mode = force_mode or self.mode
        eff_r = self.effective_radius(radius_override=radius_override, mode_override=active_mode)
        dist = math.hypot(x2 - x1, y2 - y1)
        step_size = max(4.0, eff_r * 0.45)
        steps = max(1, int(math.ceil(dist / step_size)))

        changed = False
        for s in range(1, steps + 1):
            t = s / float(steps)
            cx = x1 + (x2 - x1) * t
            cy = y1 + (y2 - y1) * t
            to_rem, to_split = self.erase_at(
                cx,
                cy,
                objects,
                radius_override=eff_r,
                force_mode=active_mode,
            )
            if to_rem:
                batch.append_and_execute(RemoveObjectsCommand(to_rem, "Erase"), objects)
                changed = True
            for old_stroke, frags in to_split:
                batch.append_and_execute(
                    ReplaceObjectsCommand(old_stroke, frags, "Partial Erase"), objects
                )
                changed = True
        return changed

    def erase_in_rect(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        objects: List[BoardObject],
    ) -> Tuple[List[BoardObject], List[Tuple[StrokeObject, List[StrokeObject]]]]:
        """
        Erase everything inside the selected marquee rectangle [min_x, max_x] x [min_y, max_y].
        Strokes are cleanly clipped at the rectangle boundary; shapes/text/cards inside or
        substantially covered (>= 30% area or center inside) are removed.
        """
        rx1, rx2 = min(x1, x2), max(x1, x2)
        ry1, ry2 = min(y1, y2), max(y1, y2)
        if (rx2 - rx1) < 6.0 and (ry2 - ry1) < 6.0:
            return self.erase_at((rx1 + rx2) * 0.5, (ry1 + ry2) * 0.5, objects, force_mode="point")

        to_remove: List[BoardObject] = []
        to_split: List[Tuple[StrokeObject, List[StrokeObject]]] = []

        for obj in objects:
            if obj.locked:
                continue
            if isinstance(obj, StrokeObject):
                split_res = obj.split_by_rect(rx1, ry1, rx2, ry2)
                if split_res is not None:
                    if len(split_res) == 0:
                        to_remove.append(obj)
                    else:
                        to_split.append((obj, split_res))
            else:
                bx, by, bw, bh = obj.bounding_rect()
                cx, cy = bx + bw * 0.5, by + bh * 0.5
                center_inside = (rx1 <= cx <= rx2) and (ry1 <= cy <= ry2)
                ix1 = max(rx1, bx)
                iy1 = max(ry1, by)
                ix2 = min(rx2, bx + bw)
                iy2 = min(ry2, by + bh)
                inter_area = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
                obj_area = max(1.0, bw * bh)
                if center_inside or (inter_area / obj_area) >= 0.30:
                    to_remove.append(obj)

        return to_remove, to_split
