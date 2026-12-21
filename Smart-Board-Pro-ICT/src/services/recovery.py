"""Crash recovery snapshot storage and discovery."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional

from src.core.settings import get_app_data_dir
from src.database.project_store import ProjectStore
from src.pages.page_manager import PageManager


@dataclass
class RecoveryInfo:
    path: Path
    modified_label: str
    page_count: int


class RecoveryManager:
    """Manages automatic recovery snapshots in local AppData or portable data dir."""

    def __init__(self, recovery_dir: Optional[Path] = None) -> None:
        self.recovery_dir = recovery_dir or (get_app_data_dir() / "recovery")
        self.recovery_dir.mkdir(parents=True, exist_ok=True)
        self.snapshot_path = self.recovery_dir / "autosave_recovery.json"

    def write_snapshot(self, page_manager: PageManager, active_project_path: str = "") -> Path:
        payload = ProjectStore.build_payload(page_manager, title="Recovery Snapshot")
        payload["original_project_path"] = active_project_path
        tmp = self.snapshot_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.snapshot_path)
        return self.snapshot_path

    def find_latest_recovery(self) -> Optional[RecoveryInfo]:
        if not self.snapshot_path.exists():
            return None
        try:
            data = json.loads(self.snapshot_path.read_text(encoding="utf-8"))
            pages = data.get("pages", [])
            has_content = any(bool(p.get("objects")) for p in pages) or len(pages) > 1
            if not has_content:
                return None
            mtime = datetime.fromtimestamp(self.snapshot_path.stat().st_mtime)
            return RecoveryInfo(
                path=self.snapshot_path,
                modified_label=mtime.strftime("%Y-%m-%d %H:%M:%S"),
                page_count=len(pages),
            )
        except Exception:
            return None

    def clear_recovery_files(self) -> None:
        if self.snapshot_path.exists():
            try:
                self.snapshot_path.unlink()
            except OSError:
                pass
