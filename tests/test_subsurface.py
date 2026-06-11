from datetime import datetime, timedelta, timezone

from garmin_hr_to_subsurface.subsurface import (
    SubsurfaceLog,
    hr_output_path,
    inject_heart_rate,
)


def test_load_and_dive_model(ssrf_file):
    log = SubsurfaceLog.load(ssrf_file)
    assert [d.number for d in log.dives] == [1, 2, 3]
    d1, d2, d3 = log.dives
    assert d1.has_heartbeat is True
    assert d2.has_heartbeat is False
    assert d2.start == datetime(2025, 10, 1, 12, 0, 0)
    assert d2.duration == timedelta(minutes=4)
    assert d2.end == datetime(2025, 10, 1, 12, 4, 0)


def test_divecomputer_datetime_precedence(ssrf_file):
    # Dive 3's divecomputer carries its own date/time which wins.
    d3 = SubsurfaceLog.load(ssrf_file).dives[2]
    assert d3.start == datetime(2025, 9, 30, 9, 0, 0)


def test_inject_with_delta_encoding(ssrf_file):
    log = SubsurfaceLog.load(ssrf_file)
    dive = log.dives[1]  # dive #2, no HR, 5 samples
    offset = timedelta(hours=2)  # local 12:00 -> utc 10:00
    base = datetime(2025, 10, 1, 10, 0, tzinfo=timezone.utc)
    readings = [
        (base, 70),
        (base + timedelta(minutes=1), 72),
        (base + timedelta(minutes=2), 72),
        (base + timedelta(minutes=3), 80),
        (base + timedelta(minutes=4), 80),
    ]
    assigned = inject_heart_rate(dive, readings, offset)
    assert assigned == 5
    hbs = [s.element.get("heartbeat") for s in dive.samples]
    # Delta-encoded: repeats are dropped.
    assert hbs == ["70", "72", None, "80", None]


def test_inject_no_readings(ssrf_file):
    dive = SubsurfaceLog.load(ssrf_file).dives[1]
    assert inject_heart_rate(dive, [], timedelta(0)) == 0


def test_inject_outside_gap_assigns_nothing(ssrf_file):
    dive = SubsurfaceLog.load(ssrf_file).dives[1]
    offset = timedelta(hours=2)
    far = datetime(2025, 10, 2, 10, 0, tzinfo=timezone.utc)  # next day
    assigned = inject_heart_rate(dive, [(far, 90)], offset)
    assert assigned == 0
    assert all(s.element.get("heartbeat") is None for s in dive.samples)


def test_write_hr_copy_does_not_touch_original(ssrf_file):
    original = ssrf_file.read_text()
    log = SubsurfaceLog.load(ssrf_file)
    dive = log.dives[1]
    inject_heart_rate(
        dive,
        [(datetime(2025, 10, 1, 10, 0, tzinfo=timezone.utc), 70)],
        timedelta(hours=2),
    )
    out = log.write_hr_copy()
    assert out.name == "log_hr.ssrf"
    assert out.exists()
    assert ssrf_file.read_text() == original  # untouched
    assert "heartbeat='70'" in out.read_text() or 'heartbeat="70"' in out.read_text()


def test_hr_output_path_requires_source():
    import pytest

    with pytest.raises(ValueError):
        hr_output_path(None)
    assert hr_output_path("/a/b/log.ssrf").name == "log_hr.ssrf"
