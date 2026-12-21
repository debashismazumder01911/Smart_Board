"""Periodic background autosave service for active classroom sessions."""

from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import QObject, QTimer, Signal

from src.database.project_store import ProjectStore
from src.pages.page_manager import PageManager
from src.services.recovery import RecoveryManager


class AutosaveService(QObject):
    """Periodically writes recovery snapshots and optionally saves open project files."""

    autosave_completed = Signal(str)  # timestamp/message

    def __init__(
        self,
        page_manager: PageManager,
        get_project_path: Callable[[], str],
        recovery_manager: Optional[RecoveryManager] = None,
        interval_sec: int = 30,
        parent: Optional[QObject] = None,
    ) -> None:
        super().__init__(parent)
        self._page_manager = page_manager
        self._get_project_path = get_project_path
        self._recovery = recovery_manager or RecoveryManager()
        self._dirty = False

        self._timer = QTimer(self)
        self._timer.setInterval(max(5, interval_sec) * 1000)
        self._timer.timeout.connect(self.perform_autosave)

    def start(self) -> None:
        if not self._timer.isActive():
            self._timer.start()

    def stop(self) -> None:
        self._timer.stop()

    def set_interval(self, seconds: int) -> None:
        self._timer.setInterval(max(5, seconds) * 1000)

    def mark_dirty(self) -> None:
        self._dirty = True

    def mark_clean(self) -> None:
        self._dirty = False

    def perform_autosave(self) -> None:
        if not self._dirty:
            return
        project_path = self._get_project_path()
        self._recovery.write_snapshot(self._page_manager, active_project_path=project_path)
        if project_path:
            try:
                ProjectStore.save_project(project_path, self._page_manager)
                self._dirty = False
                self.autosave_completed.emit("Saved project & recovery snapshot")
                return
            except Exception:
                pass
        self.autosave_completed.emit("Recovery snapshot updated")
