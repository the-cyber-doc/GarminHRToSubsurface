from datetime import datetime, timedelta

from garmin_hr_to_subsurface.matching import (
    dive_utc_interval,
    find_matching_activity,
    intervals_overlap,
)
from garmin_hr_to_subsurface.subsurface import SubsurfaceLog

from conftest import make_activity


def test_intervals_overlap():
    a = datetime(2025, 1, 1, 10, 0)
    assert intervals_overlap(
        a, a + timedelta(hours=1), a + timedelta(minutes=30), a + timedelta(hours=2)
    )
    assert not intervals_overlap(
        a, a + timedelta(hours=1), a + timedelta(hours=2), a + timedelta(hours=3)
    )


def test_activity_has_heart_rate():
    assert make_activity().has_heart_rate is True
    assert make_activity(has_hr=False).has_heart_rate is False


def test_dive_utc_interval(ssrf_file):
    dive = SubsurfaceLog.load(ssrf_file).dives[1]  # local 12:00-12:04
    start, end = dive_utc_interval(dive, timedelta(hours=2))
    assert start == datetime(2025, 10, 1, 10, 0)
    assert end == datetime(2025, 10, 1, 10, 4)


def test_find_matching_activity(ssrf_file):
    dive = SubsurfaceLog.load(ssrf_file).dives[1]  # utc 10:00-10:04
    overlapping = make_activity(name="match")
    no_hr = make_activity(name="nohr", has_hr=False)
    elsewhere = make_activity(name="far", start_utc=datetime(2025, 10, 1, 20, 0))
    match = find_matching_activity(dive, [no_hr, elsewhere, overlapping])
    assert match is overlapping


def test_find_matching_activity_none(ssrf_file):
    dive = SubsurfaceLog.load(ssrf_file).dives[1]
    assert find_matching_activity(dive, [make_activity(has_hr=False)]) is None


def test_find_matching_activity_best_overlap(ssrf_file):
    dive = SubsurfaceLog.load(ssrf_file).dives[1]  # utc 10:00-10:04
    small = make_activity(name="small", start_utc=datetime(2025, 10, 1, 10, 3))
    big = make_activity(name="big", start_utc=datetime(2025, 10, 1, 10, 0))
    assert find_matching_activity(dive, [small, big]) is big
