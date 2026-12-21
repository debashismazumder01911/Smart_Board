#!/usr/bin/env python3
"""Entry point for Smart Board Pro ICT Windows Desktop Application."""

from __future__ import annotations

import os
import sys
from pathlib import Path


def _ensure_project_root_on_path() -> None:
    root = Path(__file__).resolve().parent
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))


def main() -> int:
    _ensure_project_root_on_path()
    # Ensure UTF-8 I/O on Windows consoles for Bangla Unicode output
    os.environ.setdefault("PYTHONUTF8", "1")
    from src.core.app import run_application

    return run_application(sys.argv)


if __name__ == "__main__":
    raise SystemExit(main())
