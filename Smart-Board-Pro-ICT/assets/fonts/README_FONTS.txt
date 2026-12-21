Bangla Unicode Fonts for Smart Board Pro ICT
===========================================

On Windows 10 and Windows 11, "Nirmala UI" and "Vrinda" are pre-installed and
automatically loaded by Smart Board Pro ICT for crisp Bangla Unicode rendering.

Optional Offline Font Bundling:
Place any SIL-OFL licensed .ttf/.otf font files (such as NotoSansBengali-Regular.ttf
or Kalpurush.ttf) into this folder (assets/fonts/) before running build_windows.bat.
The application automatically registers all .ttf and .otf files in this directory
on startup via QFontDatabase.addApplicationFont().
