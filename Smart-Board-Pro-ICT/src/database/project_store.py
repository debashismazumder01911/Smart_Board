"""Atomic .sbict lesson project serialization and loading."""

from __future__ import annotations

import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Tuple

from src import __version__
from src.pages.page_manager import PageManager


PROJECT_EXTENSION = ".sbict"
FORMAT_VERSION = 1


class ProjectStore:
    """Saves and loads .sbict lesson archives safely using atomic writes."""

    @staticmethod
    def build_payload(page_manager: PageManager, title: str = "Untitled Lesson") -> Dict[str, Any]:
        return {
            "app": "Smart Board Pro ICT",
            "app_version": __version__,
            "format_version": FORMAT_VERSION,
            "title": title,
            "saved_at_utc": datetime.now(timezone.utc).isoformat(),
            "current_index": page_manager.current_index,
            "pages": page_manager.to_list(),
        }

    @classmethod
    def save_project(cls, file_path: str, page_manager: PageManager, title: str = "") -> Path:
        target = Path(file_path)
        if target.suffix.lower() != PROJECT_EXTENSION:
            target = target.with_suffix(PROJECT_EXTENSION)
        target.parent.mkdir(parents=True, exist_ok=True)

        lesson_title = title or target.stem
        payload = cls.build_payload(page_manager, title=lesson_title)
        manifest = {
            "app": payload["app"],
            "app_version": payload["app_version"],
            "format_version": FORMAT_VERSION,
            "title": lesson_title,
            "page_count": len(payload["pages"]),
            "saved_at_utc": payload["saved_at_utc"],
        }

        tmp_path = target.with_suffix(".sbict.tmp")
        with zipfile.ZipFile(tmp_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("manifest.json", json.dumps(manifest, indent=2, ensure_ascii=False))
            zf.writestr("pages.json", json.dumps(payload, ensure_ascii=False))

        tmp_path.replace(target)
        return target

    @classmethod
    def load_project(cls, file_path: str, page_manager: PageManager) -> Dict[str, Any]:
        source = Path(file_path)
        if not source.exists():
            raise FileNotFoundError(f"Project file not found: {source}")

        # Support both .sbict ZIP archive and raw recovery JSON
        if zipfile.is_zipfile(source):
            with zipfile.ZipFile(source, "r") as zf:
                raw_json = zf.read("pages.json").decode("utf-8")
                payload = json.loads(raw_json)
        else:
            payload = json.loads(source.read_text(encoding="utf-8"))

        pages_data = payload.get("pages", [])
        page_manager.load_from_list(pages_data)
        idx = int(payload.get("current_index", 0))
        page_manager.select_page(idx)
        return payload
