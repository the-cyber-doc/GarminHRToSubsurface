from datetime import datetime, timedelta, timezone

from garmin_hr_to_subsurface.fit import load_fit_activities, load_fit_file

from conftest import build_fit_file


def test_load_fit_file_reads_hr_and_offset(tmp_path):
    path = build_fit_file(
        tmp_path / "act.fit",
        start_utc=datetime(2025, 10, 1, 10, 0, tzinfo=timezone.utc),
        offset=timedelta(hours=2),
        count=6,
        step_seconds=60,
    )
    activity = load_fit_file(path)
    assert activity is not None
    assert activity.has_heart_rate
    assert activity.offset == timedelta(hours=2)
    assert activity.start_utc.replace(tzinfo=timezone.utc) == datetime(
        2025, 10, 1, 10, 0, tzinfo=timezone.utc
    )
    # 6 records, one minute apart -> last is +5 min.
    assert activity.end_utc.replace(tzinfo=timezone.utc) == datetime(
        2025, 10, 1, 10, 5, tzinfo=timezone.utc
    )
    assert len(activity.readings) == 6
    assert activity.readings[0][1] == 70


def test_load_fit_file_default_offset_when_no_activity_message(tmp_path):
    path = build_fit_file(
        tmp_path / "noactmsg.fit", include_activity_message=False, count=3
    )
    activity = load_fit_file(path, default_offset=timedelta(hours=5))
    assert activity is not None
    assert activity.offset == timedelta(hours=5)


def test_load_fit_file_no_heart_rate(tmp_path):
    path = build_fit_file(tmp_path / "nohr.fit", include_hr=False, count=3)
    activity = load_fit_file(path)
    assert activity is not None
    assert activity.has_heart_rate is False
    assert activity.readings == []


def test_load_fit_file_unparseable(tmp_path):
    bad = tmp_path / "bad.fit"
    bad.write_bytes(b"not a real fit file")
    assert load_fit_file(bad) is None


def test_load_fit_activities_skips_bad(tmp_path):
    good = build_fit_file(tmp_path / "good.fit", count=3)
    bad = tmp_path / "bad.fit"
    bad.write_bytes(b"garbage")
    activities = load_fit_activities([good, bad])
    assert len(activities) == 1
    assert activities[0].name == "good.fit"
