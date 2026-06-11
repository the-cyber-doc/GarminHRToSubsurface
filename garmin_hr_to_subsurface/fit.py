"""Read heart-rate data from local Garmin ``.fit`` activity files.

We no longer talk to Garmin Connect online (its login sits behind a Cloudflare
bot challenge that cannot be automated).  Instead the user exports the relevant
activities as ``.fit`` files into the working folder and we read them directly.

A FIT ``record`` message carries a UTC ``timestamp`` and a ``heart_rate``; the
``activity`` message carries both ``timestamp`` (UTC) and ``local_timestamp``,
whose difference is the activity's UTC offset — exactly what we need to line a
naive-local Subsurface dive up against a UTC activity.
"""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path
from typing import Iterable, Optional

import fitparse

from .matching import Activity


def _activity_offset(fit: "fitparse.FitFile") -> Optional[timedelta]:
    """Derive ``local - utc`` from the FIT ``activity`` message, if present."""
    for message in fit.get_messages("activity"):
        utc = message.get_value("timestamp")
        local = message.get_value("local_timestamp")
        if utc is not None and local is not None:
            return local - utc
    return None


def load_fit_file(
    path: str | Path, default_offset: timedelta = timedelta(0)
) -> Optional[Activity]:
    """Parse one ``.fit`` file into an :class:`Activity`.

    ``default_offset`` is used only when the file carries no
    ``local_timestamp`` to derive its own UTC offset.  Returns ``None`` for
    files that cannot be parsed.
    """
    path = Path(path)
    try:
        fit = fitparse.FitFile(str(path))
        fit.parse()
    except Exception:
        return None

    timestamps = []
    readings: list[tuple] = []
    for record in fit.get_messages("record"):
        ts = record.get_value("timestamp")
        if ts is None:
            continue
        timestamps.append(ts)
        hr = record.get_value("heart_rate")
        if hr is not None:
            readings.append((ts, int(hr)))

    if not timestamps:
        return None

    offset = _activity_offset(fit)
    if offset is None:
        offset = default_offset

    return Activity(
        name=path.name,
        start_utc=min(timestamps),
        end_utc=max(timestamps),
        offset=offset,
        readings=readings,
    )


def load_fit_activities(
    paths: Iterable[str | Path], default_offset: timedelta = timedelta(0)
) -> list[Activity]:
    """Load every readable ``.fit`` file, skipping unparseable ones."""
    activities = []
    for path in paths:
        activity = load_fit_file(path, default_offset=default_offset)
        if activity is not None:
            activities.append(activity)
    return activities


__all__ = ["load_fit_file", "load_fit_activities"]
