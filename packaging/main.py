"""Frozen-application entry point used by PyInstaller (AppImage / .exe)."""

from garmin_hr_to_subsurface.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
