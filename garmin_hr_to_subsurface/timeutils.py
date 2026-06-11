"""Time parsing/formatting helpers shared across the application.

Subsurface stores dive times as *naive local* wall-clock values and sample
times as elapsed offsets like ``'12:34 min'`` (and ``'1:02:03 min'`` for dives
longer than an hour).  These helpers keep that parsing in one tested place.
"""

from __future__ import annotations

from datetime import datetime, timedelta


def parse_subsurface_datetime(date: str, time: str) -> datetime:
    """Combine a Subsurface ``date`` and ``time`` attribute into a datetime.

    Both are naive wall-clock values (no timezone is stored in the file).
    """
    return datetime.strptime(f"{date.strip()} {time.strip()}", "%Y-%m-%d %H:%M:%S")


def parse_elapsed(value: str) -> timedelta:
    """Parse an elapsed duration such as ``'30:00 min'`` or ``'1:02:03 min'``.

    Accepts an optional trailing ``min`` unit and ``H:MM:SS`` / ``MM:SS``
    colon-separated components.
    """
    text = value.strip()
    if text.endswith("min"):
        text = text[: -len("min")].strip()
    parts = text.split(":")
    if not parts or any(p == "" for p in parts):
        raise ValueError(f"cannot parse elapsed time: {value!r}")
    try:
        numbers = [int(p) for p in parts]
    except ValueError as exc:
        raise ValueError(f"cannot parse elapsed time: {value!r}") from exc
    if len(numbers) == 2:
        minutes, seconds = numbers
        hours = 0
    elif len(numbers) == 3:
        hours, minutes, seconds = numbers
    else:
        raise ValueError(f"cannot parse elapsed time: {value!r}")
    return timedelta(hours=hours, minutes=minutes, seconds=seconds)


def format_elapsed(delta: timedelta) -> str:
    """Format a :class:`timedelta` the way Subsurface writes sample times."""
    total = int(round(delta.total_seconds()))
    sign = "-" if total < 0 else ""
    total = abs(total)
    hours, remainder = divmod(total, 3600)
    minutes, seconds = divmod(remainder, 60)
    if hours:
        return f"{sign}{hours}:{minutes:02d}:{seconds:02d} min"
    return f"{sign}{minutes}:{seconds:02d} min"
