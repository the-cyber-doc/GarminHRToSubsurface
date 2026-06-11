from garmin_hr_to_subsurface.state import (
    STATUS_HR_PRESENT,
    STATUS_IGNORED,
    DiveState,
    default_state_path,
)


def test_default_state_path(tmp_path):
    p = default_state_path(tmp_path / "log.ssrf")
    assert p.name == "log_hrstate.json"


def test_mark_and_query(tmp_path):
    state = DiveState(tmp_path / "s.json")
    assert state.status(1) is None
    state.mark_hr_present(1)
    state.mark_ignored(2)
    assert state.has_hr(1)
    assert state.is_ignored(2)
    assert state.status(1) == STATUS_HR_PRESENT
    assert state.status(2) == STATUS_IGNORED


def test_save_and_load_roundtrip(tmp_path):
    path = tmp_path / "sub" / "s.json"
    state = DiveState(path)
    state.mark_ignored(5)
    state.save()

    reloaded = DiveState.load(path)
    assert reloaded.is_ignored(5)
    assert reloaded.to_dict() == {"dives": {"5": {"status": STATUS_IGNORED}}}


def test_load_missing_file(tmp_path):
    state = DiveState.load(tmp_path / "missing.json")
    assert state.to_dict() == {"dives": {}}
