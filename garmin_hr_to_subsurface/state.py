"""Persistent per-dive processing state, keyed by Subsurface dive number.

Two statuses are tracked, mirroring the spec:

* ``hr_present`` — heart-rate data is present (already in the file or injected
  by us) and the dive can be skipped on future runs.
* ``ignored``    — flagged as ignored because heart-rate data will never be
  available for this dive.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

STATUS_HR_PRESENT = "hr_present"
STATUS_IGNORED = "ignored"


class DiveState:
    """A JSON-backed map of dive number -> status."""

    def __init__(self, path: str | Path, data: Optional[dict] = None) -> None:
        self.path = Path(path)
        self._dives: dict[str, dict] = {}
        if data:
            self._dives = {str(k): v for k, v in data.get("dives", {}).items()}

    @classmethod
    def load(cls, path: str | Path) -> "DiveState":
        path = Path(path)
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            return cls(path, data)
        return cls(path)

    def status(self, number: int) -> Optional[str]:
        entry = self._dives.get(str(number))
        return entry.get("status") if entry else None

    def is_ignored(self, number: int) -> bool:
        return self.status(number) == STATUS_IGNORED

    def has_hr(self, number: int) -> bool:
        return self.status(number) == STATUS_HR_PRESENT

    def mark_hr_present(self, number: int) -> None:
        self._dives[str(number)] = {"status": STATUS_HR_PRESENT}

    def mark_ignored(self, number: int) -> None:
        self._dives[str(number)] = {"status": STATUS_IGNORED}

    def to_dict(self) -> dict:
        return {"dives": self._dives}

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps(self.to_dict(), indent=2, sort_keys=True), encoding="utf-8"
        )


def default_state_path(subsurface_path: str | Path) -> Path:
    """Return the default state-file path beside the Subsurface file."""
    p = Path(subsurface_path)
    return p.with_name(f"{p.stem}_hrstate.json")


__all__ = [
    "DiveState",
    "STATUS_HR_PRESENT",
    "STATUS_IGNORED",
    "default_state_path",
]
