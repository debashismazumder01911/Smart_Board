# Smart Board Pro ICT

A native Windows desktop interactive whiteboard and ICT classroom teaching suite built with **Python** and **PySide6**, engineered for both touchscreen smart boards (with stylus pressure, multi-touch pinch/pan, and palm rejection) and conventional Windows PCs (mouse & keyboard).

## Key Features

- **High-DPI Vector Board Canvas**: Smooth freehand Pen, Calligraphy Nib, Highlighter, Laser Pointer, Object & Partial Point Eraser, 12 Geometric & ICT Shapes (including Flowcharts, Cylinders, XY Coordinate Axes), and Drag-and-Drop Images.
- **Bangla Unicode & English Typography**: Full UTF-8 / IME support for Bangla (`বাংলা`) and English inline text boxes, bundled font auto-loading (`assets/fonts/`), and EN ↔ বাংলা UI switching.
- **Virtual Ruler & Protractor**: Rotatable translucent ruler with millimeter/centimeter markings, protractor overlay, and magnetic pen edge-snapping for crisp straight lines.
- **5 Offline ICT Educational Lab Modules**:
  1. **Number System & Binary Lab**: Bidirectional Binary/Octal/Decimal/Hexadecimal conversion (including fractions), step-by-step division tables, 2's complement, binary arithmetic, and Bangla/ASCII Unicode codepoint inspector.
  2. **Digital Logic Gate Simulator**: Drag-and-drop interactive gates (`INPUT`, `OUTPUT`, `AND`, `OR`, `NOT`, `NAND`, `NOR`, `XOR`, `XNOR`), live signal wiring, Half Adder & Universal Gate presets, Boolean expression evaluator, and auto-generated Truth Tables.
  3. **Flowchart & Algorithm Studio**: Visual flowchart editor with HSC ICT presets and automatic **Pseudocode**, **C**, and **Python** code generation.
  4. **SQL & Relational Database Lab**: Embedded offline SQLite engine preloaded with `students`, `subjects`, and `results` relational tables, live schema explorer, and query runner.
  5. **ICT Code Lab**: Syntax-highlighted Python runner, live offline HTML table/page renderer, and C compiler integration (`gcc`/`clang`).
- **Bilingual EN ↔ বাংলা ICT Translator**: 80+ offline HSC/SSC ICT glossary entries plus optional online translation API.
- **Project Saving, Autosave & Crash Recovery**: Atomic `.sbict` lesson archives, periodic background autosave, and startup crash-recovery prompt.
- **Multi-Format Export**: Multi-page PDF, high-res PNG, vector SVG, and standalone HTML lesson handouts.

## Running from Source (Windows / Linux)

```bash
python -m venv .venv
.venv\Scripts\activate      # Windows
pip install -r requirements.txt
python main.py
```

Pass `--portable` (or place an empty `portable.flag` beside `main.py` / `SmartBoardProICT.exe`) to store all settings and recovery snapshots inside `./data/`.

## Building Windows Standalone, Portable & Installer

On a Windows 10/11 (x64) machine with Python 3.10+ and Inno Setup 6 installed:

```bat
build\build_windows.bat
```

Or using PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File build\build_windows.ps1
```

This produces `dist\SmartBoardProICT\`, the Portable edition, `SmartBoardProICT_Setup_1.0.0.exe`, and `output\Smart_Board_Pro_ICT.zip`.

## Running Tests

```bash
python -m unittest discover -s tests -v
# or with pytest & Qt installed:
QT_QPA_PLATFORM=offscreen pytest tests -v
```
