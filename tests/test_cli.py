from datetime import datetime, timezone

import pytest

from garmin_hr_to_subsurface import cli
from garmin_hr_to_subsurface.state import DiveState
from garmin_hr_to_subsurface.subsurface import SubsurfaceLog

from conftest import build_fit_file, make_activity


def scripted_prompter(answers):
    answers = list(answers)

    def inp(prompt):
        return answers.pop(0) if answers else ""

    return cli.Prompter(interactive=True, input_fn=inp)


# -- Prompter --------------------------------------------------------------
def test_prompter_confirm():
    assert scripted_prompter(["y"]).confirm("ok?") is True
    assert scripted_prompter(["n"]).confirm("ok?", default=True) is False
    assert scripted_prompter([""]).confirm("ok?", default=True) is True


def test_prompter_non_interactive():
    assert cli.Prompter(interactive=False).confirm("x", default=True) is True


def test_build_parser_default_folder():
    args = cli.build_parser().parse_args([])
    assert args.folder == "."


# -- process_dives ---------------------------------------------------------
def test_process_dives_injects_and_ignores(ssrf_file):
    log = SubsurfaceLog.load(ssrf_file)
    state = DiveState(ssrf_file.with_suffix(".json"))
    activities = [make_activity()]  # overlaps dive 2 only
    counts = cli.process_dives(
        log, state, activities, cli.Prompter(interactive=False), ignore_unmatched=True
    )
    assert counts["already_hr"] == 1  # dive 1
    assert counts["injected"] == 1  # dive 2
    assert counts["ignored"] == 1  # dive 3
    assert state.has_hr(1) and state.has_hr(2) and state.is_ignored(3)


def test_process_dives_skips_existing_state(ssrf_file):
    log = SubsurfaceLog.load(ssrf_file)
    state = DiveState(ssrf_file.with_suffix(".json"))
    state.mark_ignored(2)
    state.mark_hr_present(3)
    counts = cli.process_dives(
        log, state, [make_activity()], cli.Prompter(interactive=False)
    )
    assert counts["injected"] == 0
    assert counts["ignored"] == 1
    assert counts["already_hr"] == 2  # dive 1 (file) + dive 3 (state)


def test_process_dives_unmatched_interactive_decline(ssrf_file):
    log = SubsurfaceLog.load(ssrf_file)
    state = DiveState(ssrf_file.with_suffix(".json"))
    io = scripted_prompter(["n", "n"])  # decline ignoring dives 2 and 3
    counts = cli.process_dives(log, state, [], io)
    assert counts["unmatched"] == 2
    assert state.status(2) is None


# -- run / main ------------------------------------------------------------
def test_run_end_to_end(ssrf_file):
    folder = ssrf_file.parent
    build_fit_file(
        folder / "activity.fit",
        start_utc=datetime(2025, 10, 1, 10, 0, tzinfo=timezone.utc),
        count=12,
        step_seconds=30,  # covers the 4-minute dive 2
    )
    args = cli.build_parser().parse_args([str(folder), "--ignore-unmatched"])
    rc = cli.run(args, io=cli.Prompter(interactive=False))
    assert rc == 0
    out = folder / "log_hr.ssrf"
    assert out.exists()
    assert "heartbeat=" in out.read_text()
    assert (folder / "log_hrstate.json").exists()
    # Original untouched.
    assert "heartbeat='70'" in ssrf_file.read_text()  # only dive 1's pre-existing HR


def test_run_no_subsurface_file(tmp_path):
    args = cli.build_parser().parse_args([str(tmp_path)])
    assert cli.run(args, io=cli.Prompter(interactive=False)) == 1


def test_run_missing_folder(tmp_path):
    args = cli.build_parser().parse_args([str(tmp_path / "nope")])
    assert cli.run(args, io=cli.Prompter(interactive=False)) == 1


def test_run_no_fit_no_injection(ssrf_file):
    folder = ssrf_file.parent
    args = cli.build_parser().parse_args([str(folder), "--non-interactive"])
    rc = cli.run(args, io=cli.Prompter(interactive=False))
    assert rc == 0
    assert not (folder / "log_hr.ssrf").exists()


def test_main_version():
    with pytest.raises(SystemExit) as exc:
        cli.main(["--version"])
    assert exc.value.code == 0


def test_main_missing_folder(tmp_path):
    assert cli.main([str(tmp_path / "nope"), "--non-interactive"]) == 1
