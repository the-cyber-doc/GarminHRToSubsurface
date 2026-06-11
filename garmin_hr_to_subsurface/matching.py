"""Match Subsurface dives against Garmin activities by UTC time overlap.

Subsurface dives are naive wall-clock; each FIT activity exposes its own UTC
offset (from the file's ``local_timestamp``), so we convert *the dive* into UTC
using that offset (the diver wore the watch at the dive site, so they share a
timezone).  All comparisons then happen in UTC, as required.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Optional

from .subsurface import Dive


@dataclass
class Activity:
    """A heart-rate-bearing activity loaded from a Garmin ``.fit`` file."""

    name: str
    start_utc: datetime
    end_utc: datetime
    offset: timedelta  # local - utc
    readings: list[tuple[datetime, int]] = field(default_factory=list)

    @property
    def has_heart_rate(self) -> bool:
        return bool(self.readings)


def intervals_overlap(
    a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime
) -> bool:
    """Return True if ``[a_start, a_end]`` and ``[b_start, b_end]`` overlap."""
    return a_start <= b_end and b_start <= a_end


def dive_utc_interval(dive: Dive, offset: timedelta) -> tuple[datetime, datetime]:
    """Convert a dive's naive local interval into UTC using *offset*."""
    return dive.start - offset, dive.end - offset


def find_matching_activity(
    dive: Dive, activities: list[Activity]
) -> Optional[Activity]:
    """Return the activity overlapping *dive* with heart-rate data, if any.

    Each activity is evaluated with its own UTC offset.  When several overlap,
    the one with the greatest temporal overlap is chosen.
    """
    best: Optional[Activity] = None
    best_overlap = timedelta(0)
    for activity in activities:
        if not activity.has_heart_rate:
            continue
        dive_start, dive_end = dive_utc_interval(dive, activity.offset)
        if not intervals_overlap(
            dive_start, dive_end, activity.start_utc, activity.end_utc
        ):
            continue
        overlap = min(dive_end, activity.end_utc) - max(dive_start, activity.start_utc)
        if best is None or overlap > best_overlap:
            best, best_overlap = activity, overlap
    return best


__all__ = [
    "Activity",
    "dive_utc_interval",
    "find_matching_activity",
    "intervals_overlap",
]
