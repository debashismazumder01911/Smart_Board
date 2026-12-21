"""Pure-Python Undo/Redo command stack for Smart Board Pro ICT."""

from __future__ import annotations

import copy
from typing import Dict, List, Optional, Tuple

from src.canvas.objects import BoardObject


class BoardCommand:
    """Base undoable command operating on an object list."""

    description: str = "Edit"

    def execute(self, objects: List[BoardObject]) -> None:
        raise NotImplementedError

    def undo(self, objects: List[BoardObject]) -> None:
        raise NotImplementedError


class AddObjectCommand(BoardCommand):
    def __init__(self, obj: BoardObject, description: str = "Draw") -> None:
        self.obj = obj
        self.description = description

    def execute(self, objects: List[BoardObject]) -> None:
        objects.append(self.obj)

    def undo(self, objects: List[BoardObject]) -> None:
        objects[:] = [o for o in objects if o.obj_id != self.obj.obj_id]


class RemoveObjectsCommand(BoardCommand):
    def __init__(self, removed: List[BoardObject], description: str = "Erase") -> None:
        self.removed_ids = {o.obj_id for o in removed}
        self.snapshot: List[Tuple[int, BoardObject]] = []
        self.description = description

    def execute(self, objects: List[BoardObject]) -> None:
        if not self.snapshot:
            self.snapshot = [
                (idx, copy.deepcopy(obj))
                for idx, obj in enumerate(objects)
                if obj.obj_id in self.removed_ids
            ]
        objects[:] = [o for o in objects if o.obj_id not in self.removed_ids]

    def undo(self, objects: List[BoardObject]) -> None:
        for idx, obj in sorted(self.snapshot, key=lambda pair: pair[0]):
            insert_at = min(idx, len(objects))
            objects.insert(insert_at, copy.deepcopy(obj))


class ReplaceObjectsCommand(BoardCommand):
    """Used by partial/point eraser to replace one stroke with split fragments."""

    def __init__(
        self,
        old_obj: BoardObject,
        replacements: List[BoardObject],
        description: str = "Partial Erase",
    ) -> None:
        self.old_id = old_obj.obj_id
        self.old_copy = copy.deepcopy(old_obj)
        self.replacements = replacements
        self.old_index: int = -1
        self.description = description

    def execute(self, objects: List[BoardObject]) -> None:
        for i, obj in enumerate(objects):
            if obj.obj_id == self.old_id:
                self.old_index = i
                objects[i : i + 1] = self.replacements
                return

    def undo(self, objects: List[BoardObject]) -> None:
        rep_ids = {r.obj_id for r in self.replacements}
        filtered = [o for o in objects if o.obj_id not in rep_ids]
        insert_at = min(max(0, self.old_index), len(filtered))
        filtered.insert(insert_at, copy.deepcopy(self.old_copy))
        objects[:] = filtered


class MoveObjectsCommand(BoardCommand):
    def __init__(self, obj_ids: List[str], dx: float, dy: float) -> None:
        self.obj_ids = set(obj_ids)
        self.dx = dx
        self.dy = dy
        self.description = "Move"

    def execute(self, objects: List[BoardObject]) -> None:
        for obj in objects:
            if obj.obj_id in self.obj_ids:
                obj.translate(self.dx, self.dy)

    def undo(self, objects: List[BoardObject]) -> None:
        for obj in objects:
            if obj.obj_id in self.obj_ids:
                obj.translate(-self.dx, -self.dy)


class UpdateObjectCommand(BoardCommand):
    def __init__(self, obj_id: str, before_dict: Dict, after_dict: Dict, description: str = "Modify") -> None:
        self.obj_id = obj_id
        self.before_dict = before_dict
        self.after_dict = after_dict
        self.description = description

    def execute(self, objects: List[BoardObject]) -> None:
        for i, obj in enumerate(objects):
            if obj.obj_id == self.obj_id:
                objects[i] = BoardObject.from_dict(self.after_dict)
                return

    def undo(self, objects: List[BoardObject]) -> None:
        for i, obj in enumerate(objects):
            if obj.obj_id == self.obj_id:
                objects[i] = BoardObject.from_dict(self.before_dict)
                return


class ClearObjectsCommand(BoardCommand):
    def __init__(self) -> None:
        self.previous: List[BoardObject] = []
        self.description = "Clear Page"

    def execute(self, objects: List[BoardObject]) -> None:
        self.previous = [copy.deepcopy(o) for o in objects]
        objects.clear()

    def undo(self, objects: List[BoardObject]) -> None:
        objects[:] = [copy.deepcopy(o) for o in self.previous]


class CompositeCommand(BoardCommand):
    """Groups multiple edits (such as a full duster swipe or selection erase) into one Undo step."""

    def __init__(
        self, commands: Optional[List[BoardCommand]] = None, description: str = "Erase"
    ) -> None:
        self.commands: List[BoardCommand] = list(commands or [])
        self.description = description

    def append_and_execute(self, cmd: BoardCommand, objects: List[BoardObject]) -> None:
        cmd.execute(objects)
        self.commands.append(cmd)

    def execute(self, objects: List[BoardObject]) -> None:
        for cmd in self.commands:
            cmd.execute(objects)

    def undo(self, objects: List[BoardObject]) -> None:
        for cmd in reversed(self.commands):
            cmd.undo(objects)


class CommandStack:
    """Undo/Redo stack per page."""

    def __init__(self, max_history: int = 120) -> None:
        self._undo_stack: List[BoardCommand] = []
        self._redo_stack: List[BoardCommand] = []
        self._max_history = max_history

    def push_and_execute(self, cmd: BoardCommand, objects: List[BoardObject]) -> None:
        cmd.execute(objects)
        self.push_executed(cmd)

    def push_executed(self, cmd: BoardCommand) -> None:
        """Record an already-executed command (e.g. an incremental CompositeCommand)."""
        self._undo_stack.append(cmd)
        if len(self._undo_stack) > self._max_history:
            self._undo_stack.pop(0)
        self._redo_stack.clear()

    def can_undo(self) -> bool:
        return bool(self._undo_stack)

    def can_redo(self) -> bool:
        return bool(self._redo_stack)

    def undo(self, objects: List[BoardObject]) -> bool:
        if not self._undo_stack:
            return False
        cmd = self._undo_stack.pop()
        cmd.undo(objects)
        self._redo_stack.append(cmd)
        return True

    def redo(self, objects: List[BoardObject]) -> bool:
        if not self._redo_stack:
            return False
        cmd = self._redo_stack.pop()
        cmd.execute(objects)
        self._undo_stack.append(cmd)
        return True

    def clear(self) -> None:
        self._undo_stack.clear()
        self._redo_stack.clear()
