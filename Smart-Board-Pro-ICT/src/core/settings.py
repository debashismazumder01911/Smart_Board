"""Application settings, localization dictionary, and portable/installed path resolution."""

from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List


def get_base_resource_dir() -> Path:
    """Resolve the application resource root for source runs and PyInstaller frozen bundles."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parents[2]


def is_portable_mode() -> bool:
    """Return True if launched in portable mode via CLI flag or portable.flag file."""
    if "--portable" in sys.argv:
        return True
    exe_dir = Path(sys.executable).parent if getattr(sys, "frozen", False) else get_base_resource_dir()
    return (exe_dir / "portable.flag").exists()


def get_app_data_dir() -> Path:
    """Return writable user data directory (portable local ./data or OS AppData)."""
    if is_portable_mode():
        root = Path(sys.executable).parent if getattr(sys, "frozen", False) else get_base_resource_dir()
        data_dir = root / "data"
    elif os.name == "nt":
        local_app_data = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        data_dir = Path(local_app_data) / "SmartBoardProICT"
    else:
        xdg = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
        data_dir = Path(xdg) / "SmartBoardProICT"

    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


@dataclass
class AppSettings:
    """Persistent application preferences for Smart Board Pro ICT."""

    language: str = "en"  # "en" or "bn"
    theme: str = "dark_slate_board"
    default_background: str = "slate_blue"  # "slate_blue" | "white" | "charcoal_gray" | "warm_cream" | "sage_green"
    pen_color: str = "#FFFFFF"
    pen_width: float = 3.5
    highlighter_color: str = "#FACC15"
    highlighter_width: float = 22.0
    eraser_radius: float = 24.0
    eraser_mode: str = "duster"  # "duster" | "point" | "stroke" | "area"
    font_family: str = "Nirmala UI"
    font_size: int = 24
    autosave_enabled: bool = True
    autosave_interval_sec: int = 30
    palm_rejection: bool = True
    palm_duster_enabled: bool = True
    pressure_sensitivity: bool = True
    snap_to_grid: bool = False
    grid_size: int = 32
    online_translation_enabled: bool = False
    translation_endpoint: str = "https://api.mymemory.translated.net/get"
    recent_files: List[str] = field(default_factory=list)
    window_maximized: bool = True

    @classmethod
    def config_path(cls) -> Path:
        return get_app_data_dir() / "settings.json"

    @classmethod
    def load(cls) -> "AppSettings":
        path = cls.config_path()
        if not path.exists():
            instance = cls()
            instance.save()
            return instance
        try:
            with path.open("r", encoding="utf-8") as fh:
                raw: Dict[str, Any] = json.load(fh)
            valid_fields = {f_name for f_name in cls.__dataclass_fields__}
            filtered = {k: v for k, v in raw.items() if k in valid_fields}
            active_bg_keys = {"slate_blue", "white", "charcoal_gray", "warm_cream", "sage_green"}
            if filtered.get("default_background") not in active_bg_keys:
                filtered["default_background"] = "slate_blue"
                if str(filtered.get("pen_color", "")).upper() in {"", "#1E293B", "#0F172A"}:
                    filtered["pen_color"] = "#FFFFFF"
            return cls(**filtered)
        except Exception:
            return cls()

    def save(self) -> None:
        path = self.config_path()
        tmp_path = path.with_suffix(".tmp")
        with tmp_path.open("w", encoding="utf-8") as fh:
            json.dump(asdict(self), fh, indent=2, ensure_ascii=False)
        tmp_path.replace(path)

    def add_recent_file(self, file_path: str) -> None:
        normalized = str(Path(file_path).resolve())
        updated = [normalized] + [p for p in self.recent_files if p != normalized]
        self.recent_files = updated[:10]
        self.save()


UI_STRINGS: Dict[str, Dict[str, str]] = {
    "en": {
        "app_title": "Smart Board Pro ICT",
        "file_new": "New Lesson",
        "file_open": "Open",
        "file_save": "Save",
        "file_save_as": "Save As",
        "file_export": "Export",
        "undo": "Undo",
        "redo": "Redo",
        "select": "Select",
        "pan": "Pan",
        "pen": "Pen",
        "calligraphy": "Calligraphy",
        "highlighter": "Highlighter",
        "laser": "Laser",
        "eraser": "Duster Eraser (Palm / 3-4 Fingers)",
        "area_eraser": "Selection Eraser (Select Area)",
        "shapes": "Shapes",
        "text": "Text (EN/বাংলা)",
        "ruler": "Ruler & Protractor",
        "image": "Insert Image",
        "clear_page": "Clear Page",
        "pages": "Pages",
        "add_page": "Add Page",
        "duplicate_page": "Duplicate",
        "delete_page": "Delete",
        "ict_tools": "ICT Lab",
        "logic_gates": "Logic Gates",
        "flowchart": "Flowchart Studio",
        "number_system": "Number System",
        "database_lab": "SQL Database",
        "code_editor": "Code Lab",
        "translator": "EN ↔ বাংলা",
        "calculator": "Scientific Calculator",
        "spotlight": "Spotlight",
        "curtain": "Curtain",
        "timer": "Class Timer",
        "fullscreen": "Present (F11)",
        "properties": "Properties",
        "autosaved": "Autosaved",
        "ready": "Ready for teaching",
    },
    "bn": {
        "app_title": "স্মার্ট বোর্ড প্রো আইসিটি",
        "file_new": "নতুন পাঠ",
        "file_open": "খুলুন",
        "file_save": "সংরক্ষণ",
        "file_save_as": "নতুন নামে সংরক্ষণ",
        "file_export": "এক্সপোর্ট",
        "undo": "পূর্বাবস্থা",
        "redo": "পুনরায়",
        "select": "নির্বাচন",
        "pan": "ক্যানভাস সরান",
        "pen": "কলম",
        "calligraphy": "ক্যালিগ্রাফি",
        "highlighter": "হাইলাইটার",
        "laser": "লেজার",
        "eraser": "ডাস্টার ইরেজার (তালু / ৩-৪ আঙুল)",
        "area_eraser": "সিলেকশন ইরেজার (অংশ মুছুন)",
        "shapes": "আকৃতি",
        "text": "টেক্সট (বাংলা/EN)",
        "ruler": "স্কেল ও চাঁদা",
        "image": "ছবি যোগ",
        "clear_page": "পৃষ্ঠা মুছুন",
        "pages": "পৃষ্ঠাসমূহ",
        "add_page": "নতুন পৃষ্ঠা",
        "duplicate_page": "অনুলিপি",
        "delete_page": "মুছুন",
        "ict_tools": "আইসিটি ল্যাব",
        "logic_gates": "লজিক গেট",
        "flowchart": "ফ্লোচার্ট স্টুডিও",
        "number_system": "সংখ্যা পদ্ধতি",
        "database_lab": "ডাটাবেজ (SQL)",
        "code_editor": "কোড ল্যাব",
        "translator": "অনুবাদ (EN ↔ বাংলা)",
        "calculator": "সাইন্টিফিক ক্যালকুলেটর",
        "spotlight": "স্পটলাইট",
        "curtain": "পর্দা",
        "timer": "ক্লাস টাইমার",
        "fullscreen": "উপস্থাপনা (F11)",
        "properties": "বৈশিষ্ট্য",
        "autosaved": "স্বয়ংক্রিয় সংরক্ষিত",
        "ready": "পাঠদানের জন্য প্রস্তুত",
    },
}


def tr(lang: str, key: str) -> str:
    """Translate UI key into English or Bangla."""
    bucket = UI_STRINGS.get(lang, UI_STRINGS["en"])
    return bucket.get(key, UI_STRINGS["en"].get(key, key))
