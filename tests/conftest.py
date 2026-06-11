"""Shared pytest fixtures."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from garmin_hr_to_subsurface.matching import Activity

# FIT timestamps count seconds since this epoch (1989-12-31 UTC).
FIT_EPOCH = 631065600

SAMPLE_SSRF = """<divelog program='subsurface' version='3'>
<settings>
<divecomputerid model='Test' deviceid='abc' />
</settings>
<dives>
<dive number='1' date='2025-10-01' time='10:00:00' duration='2:00 min'>
  <divecomputer model='Test' deviceid='abc'>
  <depth max='10.0 m' mean='5.0 m' />
  <sample time='0:00 min' depth='0.0 m' heartbeat='70' />
  <sample time='1:00 min' depth='5.0 m' heartbeat='72' />
  <sample time='2:00 min' depth='10.0 m' />
  </divecomputer>
</dive>
<dive number='2' date='2025-10-01' time='12:00:00' duration='4:00 min'>
  <divecomputer model='Test' deviceid='abc'>
  <depth max='10.0 m' mean='5.0 m' />
  <sample time='0:00 min' depth='0.0 m' />
  <sample time='1:00 min' depth='5.0 m' />
  <sample time='2:00 min' depth='10.0 m' />
  <sample time='3:00 min' depth='5.0 m' />
  <sample time='4:00 min' depth='0.0 m' />
  </divecomputer>
</dive>
<dive number='3' date='2025-10-01' time='14:00:00' duration='30:00 min'>
  <divecomputer model='Test' deviceid='abc' date='2025-09-30' time='09:00:00'>
  </divecomputer>
</dive>
</dives>
</divelog>
"""


@pytest.fixture
def ssrf_file(tmp_path):
    path = tmp_path / "log.ssrf"
    path.write_text(SAMPLE_SSRF, encoding="utf-8")
    return path


def make_activity(
    name="act",
    start_utc=datetime(2025, 10, 1, 10, 0),
    minutes=10,
    offset_hours=2,
    has_hr=True,
):
    """Build an :class:`Activity` directly (no FIT file needed)."""
    readings = (
        [(start_utc + timedelta(minutes=i), 70 + i) for i in range(minutes + 1)]
        if has_hr
        else []
    )
    return Activity(
        name=name,
        start_utc=start_utc,
        end_utc=start_utc + timedelta(minutes=minutes),
        offset=timedelta(hours=offset_hours),
        readings=readings,
    )


def build_fit_file(
    path,
    start_utc=datetime(2025, 10, 1, 10, 0, tzinfo=timezone.utc),
    offset=timedelta(hours=2),
    count=30,
    step_seconds=10,
    hr_start=70,
    include_activity_message=True,
    include_hr=True,
):
    """Write a real ``.fit`` file with HR records and an activity message."""
    from fit_tool.fit_file_builder import FitFileBuilder
    from fit_tool.profile.messages.activity_message import ActivityMessage
    from fit_tool.profile.messages.file_id_message import FileIdMessage
    from fit_tool.profile.messages.record_message import RecordMessage

    builder = FitFileBuilder(auto_define=True)
    fid = FileIdMessage()
    fid.type = 4  # activity
    builder.add(fid)

    for i in range(count):
        ts = start_utc + timedelta(seconds=i * step_seconds)
        rec = RecordMessage()
        rec.timestamp = round(ts.timestamp() * 1000)
        if include_hr:
            # Keep within the FIT uint8 heart-rate range while still varying.
            rec.heart_rate = hr_start + (i % 40)
        builder.add(rec)

    if include_activity_message:
        act = ActivityMessage()
        act.timestamp = round(start_utc.timestamp() * 1000)
        act.local_timestamp = round((start_utc + offset).timestamp()) - FIT_EPOCH
        builder.add(act)

    builder.build().to_file(str(path))
    return path
