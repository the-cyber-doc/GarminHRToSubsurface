from datetime import datetime, timedelta

import pytest

from garmin_hr_to_subsurface import timeutils as tu


def test_parse_elapsed_mm_ss():
    assert tu.parse_elapsed("2:30 min") == timedelta(minutes=2, seconds=30)


def test_parse_elapsed_hh_mm_ss():
    assert tu.parse_elapsed("1:02:03 min") == timedelta(hours=1, minutes=2, seconds=3)


def test_parse_elapsed_without_unit():
    assert tu.parse_elapsed("0:45") == timedelta(seconds=45)


@pytest.mark.parametrize("bad", ["", "min", "a:b min", "1:2:3:4 min"])
def test_parse_elapsed_invalid(bad):
    with pytest.raises(ValueError):
        tu.parse_elapsed(bad)


def test_format_elapsed_roundtrip():
    assert tu.format_elapsed(timedelta(minutes=2, seconds=30)) == "2:30 min"
    assert tu.format_elapsed(timedelta(hours=1, minutes=2, seconds=3)) == "1:02:03 min"


def test_format_elapsed_negative():
    assert tu.format_elapsed(timedelta(seconds=-65)) == "-1:05 min"


def test_parse_subsurface_datetime():
    assert tu.parse_subsurface_datetime("2025-10-01", "12:00:00") == datetime(
        2025, 10, 1, 12, 0, 0
    )
