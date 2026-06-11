"""Command-line interface and the dive-processing workflow.

The tool works entirely from a local working folder: it finds the single
Subsurface file there plus any exported Garmin ``.fit`` files, then injects the
heart-rate data from overlapping activities into dives that lack it.
"""

from __future__ import annotations

import argparse
import sys
from datetime import timedelta
from pathlib import Path
from typing import Callable, Optional

from . import __version__
from .discovery import DiscoveryError, find_fit_files, find_subsurface_file
from .fit import load_fit_activities
from .matching import Activity, find_matching_activity
from .state import DiveState, default_state_path
from .subsurface import SubsurfaceLog, hr_output_path, inject_heart_rate


class Prompter:
    """Injectable wrapper over stdin/stdout for prompts and messages."""

    def __init__(
        self,
        *,
        interactive: bool = True,
        input_fn: Callable[[str], str] = input,
        out=sys.stdout,
        err=sys.stderr,
    ) -> None:
        self.interactive = interactive
        self._input = input_fn
        self._out = out
        self._err = err

    def info(self, message: str) -> None:
        print(message, file=self._out)

    def error(self, message: str) -> None:
        print(message, file=self._err)

    def confirm(self, prompt: str, default: bool = False) -> bool:
        if not self.interactive:
            return default
        hint = "Y/n" if default else "y/N"
        answer = self._input(f"{prompt} [{hint}]: ").strip().lower()
        if not answer:
            return default
        return answer in ("y", "yes")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="garmin-hr-to-subsurface",
        description=(
            "Inject heart-rate data from local Garmin .fit files into the "
            "matching dives of a Subsurface log found in the working folder. "
            "The original file is never modified; a new '*_hr' copy is written."
        ),
    )
    parser.add_argument(
        "folder",
        nargs="?",
        default=".",
        help="Working folder containing the .ssrf file and .fit files (default: .)",
    )
    parser.add_argument("--state", help="Path to the JSON state file.")
    parser.add_argument("--output", help="Path for the generated '*_hr' file.")
    parser.add_argument(
        "--utc-offset",
        type=float,
        help=(
            "UTC offset in hours to assume for .fit files that lack their own "
            "local-timestamp (e.g. 2 for UTC+2). Default: 0."
        ),
    )
    parser.add_argument(
        "--ignore-unmatched",
        action="store_true",
        help="Automatically flag dives without a matching activity as ignored.",
    )
    parser.add_argument(
        "--non-interactive",
        action="store_true",
        help="Never prompt; skip unmatched dives instead of asking.",
    )
    parser.add_argument("--version", action="version", version=__version__)
    return parser


def process_dives(
    log: SubsurfaceLog,
    state: DiveState,
    activities: list[Activity],
    io: Prompter,
    *,
    ignore_unmatched: bool = False,
) -> dict[str, int]:
    """Run the per-dive workflow, returning a summary counter dict."""
    counts = {"already_hr": 0, "ignored": 0, "injected": 0, "unmatched": 0}

    for dive in log.dives:
        if dive.has_heartbeat:
            state.mark_hr_present(dive.number)
            counts["already_hr"] += 1
            continue
        if state.is_ignored(dive.number):
            counts["ignored"] += 1
            continue
        if state.has_hr(dive.number):
            counts["already_hr"] += 1
            continue

        activity = find_matching_activity(dive, activities)
        if activity is None:
            io.info(
                f"Dive #{dive.number} ({dive.start:%Y-%m-%d %H:%M}): "
                "no matching .fit activity with heart-rate data."
            )
            if ignore_unmatched or io.confirm(
                f"  Flag dive #{dive.number} as permanently ignored?", default=False
            ):
                state.mark_ignored(dive.number)
                counts["ignored"] += 1
            else:
                counts["unmatched"] += 1
            continue

        assigned = inject_heart_rate(dive, activity.readings, activity.offset)
        io.info(
            f"Dive #{dive.number}: injected {assigned} heart-rate samples "
            f"from '{activity.name}'."
        )
        state.mark_hr_present(dive.number)
        counts["injected"] += 1

    return counts


def run(args: argparse.Namespace, *, io: Prompter) -> int:
    folder = Path(args.folder).expanduser()
    if not folder.is_dir():
        io.error(f"Working folder not found: {folder}")
        return 1

    try:
        subsurface_path = find_subsurface_file(folder)
    except DiscoveryError as exc:
        io.error(str(exc))
        return 1

    fit_files = find_fit_files(folder)
    io.info(
        f"Found Subsurface file '{subsurface_path.name}' and "
        f"{len(fit_files)} .fit file(s) in {folder}."
    )

    default_offset = timedelta(hours=args.utc_offset) if args.utc_offset else timedelta(0)
    activities = load_fit_activities(fit_files, default_offset=default_offset)
    with_hr = sum(1 for a in activities if a.has_heart_rate)
    io.info(f"Loaded {len(activities)} activities ({with_hr} with heart-rate data).")

    log = SubsurfaceLog.load(subsurface_path)
    state_path = Path(args.state) if args.state else default_state_path(subsurface_path)
    state = DiveState.load(state_path)

    counts = process_dives(
        log,
        state,
        activities,
        io,
        ignore_unmatched=args.ignore_unmatched or args.non_interactive,
    )

    state.save()
    output = Path(args.output) if args.output else hr_output_path(subsurface_path)
    if counts["injected"]:
        log.write_hr_copy(output)
        io.info(f"Wrote {output}")
    else:
        io.info("No new heart-rate data injected; output file not written.")

    io.info(
        "Summary: "
        f"{counts['injected']} injected, "
        f"{counts['already_hr']} already had HR, "
        f"{counts['ignored']} ignored, "
        f"{counts['unmatched']} left unmatched."
    )
    return 0


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    io = Prompter(interactive=not args.non_interactive)
    try:
        return run(args, io=io)
    except SystemExit as exc:  # pragma: no cover - argparse already handles most
        io.error(str(exc))
        return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
