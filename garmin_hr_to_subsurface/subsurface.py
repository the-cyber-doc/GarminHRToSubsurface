"""Read, model and write Subsurface dive-log (``.ssrf``) files.

The original file is never modified.  :func:`SubsurfaceLog.write_hr_copy`
serialises the in-memory tree to a *new* file with an ``_hr`` suffix.
"""

from __future__ import annotations

import bisect
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable, Optional
from xml.etree import ElementTree as ET

from .timeutils import (
    format_elapsed,
    parse_elapsed,
    parse_subsurface_datetime,
)


@dataclass
class Sample:
    """A single ``<sample>`` row within a dive computer track."""

    element: ET.Element
    elapsed: timedelta
    heartbeat: Optional[int] = None

    @classmethod
    def from_element(cls, element: ET.Element) -> "Sample":
        elapsed = parse_elapsed(element.get("time", "0:00 min"))
        hb = element.get("heartbeat")
        return cls(element=element, elapsed=elapsed, heartbeat=int(hb) if hb else None)


@dataclass
class Dive:
    """One ``<dive>`` and the dive-computer track we inject heart rate into."""

    element: ET.Element
    number: int
    start: datetime
    duration: timedelta
    dc_element: Optional[ET.Element]
    samples: list[Sample] = field(default_factory=list)

    @property
    def end(self) -> datetime:
        return self.start + self.duration

    @property
    def has_heartbeat(self) -> bool:
        """True if any sample already carries a ``heartbeat`` value."""
        return any(s.heartbeat is not None for s in self.samples)


def _pick_divecomputer(dive_el: ET.Element) -> Optional[ET.Element]:
    """Return the first ``<divecomputer>`` that actually contains samples."""
    computers = dive_el.findall("divecomputer")
    for dc in computers:
        if dc.find("sample") is not None:
            return dc
    return computers[0] if computers else None


def _dive_start(dive_el: ET.Element, dc_el: Optional[ET.Element]) -> datetime:
    """Resolve a dive's wall-clock start time.

    The dive computer's own ``date``/``time`` (when present) is the precise
    recording time and takes precedence over the trip-level dive attributes.
    """
    if dc_el is not None and dc_el.get("date") and dc_el.get("time"):
        return parse_subsurface_datetime(dc_el.get("date"), dc_el.get("time"))
    return parse_subsurface_datetime(dive_el.get("date"), dive_el.get("time"))


def _dive_duration(dive_el: ET.Element, samples: list[Sample]) -> timedelta:
    raw = dive_el.get("duration")
    if raw:
        try:
            return parse_elapsed(raw)
        except ValueError:
            pass
    return samples[-1].elapsed if samples else timedelta(0)


class SubsurfaceLog:
    """An in-memory Subsurface log that can be queried and re-serialised."""

    def __init__(self, tree: ET.ElementTree, source: Optional[Path] = None) -> None:
        self.tree = tree
        self.source = source
        self.dives: list[Dive] = []
        self._build_dives()

    @classmethod
    def load(cls, path: str | Path) -> "SubsurfaceLog":
        path = Path(path)
        tree = ET.parse(path)
        return cls(tree, source=path)

    def _build_dives(self) -> None:
        root = self.tree.getroot()
        for dive_el in root.iter("dive"):
            number = int(dive_el.get("number", "0"))
            dc_el = _pick_divecomputer(dive_el)
            samples = []
            if dc_el is not None:
                samples = [Sample.from_element(s) for s in dc_el.findall("sample")]
            start = _dive_start(dive_el, dc_el)
            duration = _dive_duration(dive_el, samples)
            self.dives.append(
                Dive(
                    element=dive_el,
                    number=number,
                    start=start,
                    duration=duration,
                    dc_element=dc_el,
                    samples=samples,
                )
            )

    def write_hr_copy(self, destination: Optional[str | Path] = None) -> Path:
        """Serialise the tree to a new ``*_hr.ssrf`` file and return its path."""
        if destination is None:
            destination = hr_output_path(self.source)
        destination = Path(destination)
        self.tree.write(destination, encoding="unicode", xml_declaration=False)
        return destination


def hr_output_path(source: Optional[str | Path]) -> Path:
    """Derive the ``_hr`` output path next to *source* (never overwrites it)."""
    if source is None:
        raise ValueError("a source path is required to derive the output path")
    source = Path(source)
    return source.with_name(f"{source.stem}_hr{source.suffix}")


def inject_heart_rate(
    dive: Dive,
    readings: Iterable[tuple[datetime, int]],
    offset: timedelta,
    max_gap: timedelta = timedelta(seconds=30),
) -> int:
    """Inject Garmin heart-rate *readings* into *dive*'s samples.

    ``readings`` are ``(utc_datetime, bpm)`` pairs.  ``offset`` is the dive's
    wall-clock-to-UTC offset (``local - utc``); each sample's absolute UTC time
    is ``dive.start - offset + sample.elapsed``.  For every sample we pick the
    closest reading within ``max_gap`` and write it using Subsurface's delta
    encoding (the attribute is emitted only when the value changes).

    Returns the number of samples that received a heart-rate value.
    """
    def _as_utc(dt: datetime) -> datetime:
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)

    sorted_readings = sorted(
        ((_as_utc(t), hr) for t, hr in readings), key=lambda r: r[0]
    )
    if not sorted_readings:
        return 0

    times = [r[0] for r in sorted_readings]
    dive_start_utc = (dive.start - offset).replace(tzinfo=timezone.utc)
    assigned = 0
    for sample in dive.samples:
        sample_utc = dive_start_utc + sample.elapsed
        idx = bisect.bisect_left(times, sample_utc)
        candidates = []
        if idx < len(times):
            candidates.append(idx)
        if idx > 0:
            candidates.append(idx - 1)
        best = min(candidates, key=lambda i: abs(times[i] - sample_utc))
        if abs(times[best] - sample_utc) <= max_gap:
            sample.heartbeat = sorted_readings[best][1]
            assigned += 1
        else:
            sample.heartbeat = None

    _apply_delta_encoding(dive.samples)
    return assigned


def _apply_delta_encoding(samples: list[Sample]) -> None:
    """Write ``heartbeat`` attributes using Subsurface's delta encoding.

    The attribute is emitted only when the value changes from the previously
    written sample; repeated or missing values drop the attribute entirely so
    the output mirrors Subsurface's own delta-encoded layout.
    """
    last_written: Optional[int] = None
    for sample in samples:
        if sample.heartbeat is not None and sample.heartbeat != last_written:
            sample.element.set("heartbeat", str(sample.heartbeat))
            last_written = sample.heartbeat
        else:
            sample.element.attrib.pop("heartbeat", None)


__all__ = [
    "Dive",
    "Sample",
    "SubsurfaceLog",
    "hr_output_path",
    "inject_heart_rate",
]
