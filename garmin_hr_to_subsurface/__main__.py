"""Entry point for ``python -m garmin_hr_to_subsurface``."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
