import pytest

from garmin_hr_to_subsurface.discovery import (
    DiscoveryError,
    find_fit_files,
    find_subsurface_file,
)


def test_find_subsurface_file(tmp_path):
    (tmp_path / "dives.ssrf").write_text("x")
    assert find_subsurface_file(tmp_path).name == "dives.ssrf"


def test_find_subsurface_file_ignores_hr_output(tmp_path):
    (tmp_path / "dives.ssrf").write_text("x")
    (tmp_path / "dives_hr.ssrf").write_text("x")
    assert find_subsurface_file(tmp_path).name == "dives.ssrf"


def test_find_subsurface_file_none(tmp_path):
    with pytest.raises(DiscoveryError, match="No Subsurface"):
        find_subsurface_file(tmp_path)


def test_find_subsurface_file_multiple(tmp_path):
    (tmp_path / "a.ssrf").write_text("x")
    (tmp_path / "b.ssrf").write_text("x")
    with pytest.raises(DiscoveryError, match="exactly one"):
        find_subsurface_file(tmp_path)


def test_find_fit_files_case_insensitive(tmp_path):
    (tmp_path / "a.fit").write_text("x")
    (tmp_path / "b.FIT").write_text("x")
    (tmp_path / "notes.txt").write_text("x")
    names = [p.name for p in find_fit_files(tmp_path)]
    assert names == ["a.fit", "b.FIT"]


def test_find_fit_files_empty(tmp_path):
    assert find_fit_files(tmp_path) == []
