"""Locate the Subsurface file and Garmin FIT files inside a working folder."""

from __future__ import annotations

from pathlib import Path


class DiscoveryError(RuntimeError):
    """Raised when the working folder does not contain the expected files."""


def find_subsurface_file(folder: str | Path) -> Path:
    """Return the single Subsurface file in *folder*.

    Generated ``*_hr.ssrf`` outputs are ignored so re-runs stay unambiguous.
    Raises :class:`DiscoveryError` unless exactly one candidate is found.
    """
    folder = Path(folder)
    candidates = sorted(
        p
        for p in folder.glob("*.ssrf")
        if not p.stem.endswith("_hr")
    )
    if not candidates:
        raise DiscoveryError(f"No Subsurface (.ssrf) file found in {folder}")
    if len(candidates) > 1:
        names = ", ".join(p.name for p in candidates)
        raise DiscoveryError(
            f"Expected exactly one Subsurface file in {folder}, found: {names}"
        )
    return candidates[0]


def find_fit_files(folder: str | Path) -> list[Path]:
    """Return all ``.fit`` files in *folder* (case-insensitive), sorted."""
    folder = Path(folder)
    seen = {}
    for p in folder.iterdir():
        if p.is_file() and p.suffix.lower() == ".fit":
            seen[p.resolve()] = p
    return sorted(seen.values())


__all__ = ["DiscoveryError", "find_subsurface_file", "find_fit_files"]
