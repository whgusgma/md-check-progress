"""Command-line interface for reporting Markdown task-list progress."""

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Sequence, Union

from md_check_progress import __version__
from md_check_progress.files import InputError, expand_inputs
from md_check_progress.parser import count_tasks


@dataclass(frozen=True)
class Progress:
    path: str
    completed: int
    total: int

    @property
    def percentage(self) -> int:
        return int(self.completed / self.total * 100 + 0.5) if self.total else 0


def _percentage(value: str) -> int:
    try:
        percentage = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("must be an integer from 0 to 100") from error
    if not 0 <= percentage <= 100:
        raise argparse.ArgumentTypeError("must be an integer from 0 to 100")
    return percentage


def _as_dict(progress: Progress) -> dict[str, Union[int, str]]:
    return {
        "path": progress.path,
        "completed": progress.completed,
        "total": progress.total,
        "percentage": progress.percentage,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Report progress from Markdown task lists.")
    parser.add_argument(
        "--version",
        action="version",
        version=f"md-check-progress {__version__}",
    )
    parser.add_argument(
        "files",
        nargs="+",
        metavar="FILE",
        help="Markdown file(s), glob(s), or directory(s); use '-' for standard input",
    )
    parser.add_argument(
        "--recursive",
        action="store_true",
        help="scan Markdown files in input directories recursively",
    )
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        metavar="GLOB",
        help="exclude paths matching GLOB (may be repeated)",
    )
    parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="output format (default: text)",
    )
    parser.add_argument(
        "--progress-bar",
        action="store_true",
        help="show a compact progress bar for each file",
    )
    parser.add_argument(
        "--fail-under",
        metavar="PERCENT",
        type=_percentage,
        help="exit with status 1 when total progress is below PERCENT",
    )
    args = parser.parse_args(argv)

    if args.files.count("-") > 1:
        parser.error("standard input ('-') can only be used once")

    try:
        files = expand_inputs(args.files, args.recursive, args.exclude)
    except InputError as error:
        print(f"md-check-progress: {error}", file=sys.stderr)
        return 1

    results: list[Progress] = []
    errors: list[tuple[str, Exception]] = []
    for name in files:
        try:
            content = sys.stdin.read() if name == "-" else Path(name).read_text(encoding="utf-8")
        except (OSError, UnicodeError) as error:
            errors.append((name, error))
            continue
        completed, total = count_tasks(content)
        results.append(Progress(name, completed, total))

    if errors:
        for name, error in errors:
            print(f"md-check-progress: could not read {name}: {error}", file=sys.stderr)
        return 1

    overall = Progress(
        "Total",
        sum(result.completed for result in results),
        sum(result.total for result in results),
    )
    if args.format == "json":
        json.dump(
            {
                "schema_version": 1,
                "file_count": len(results),
                "empty_file_count": sum(result.total == 0 for result in results),
                "files": [_as_dict(result) for result in results],
                "total": _as_dict(overall),
            },
            sys.stdout,
            indent=2,
        )
        print()
    else:
        path_width = max(len(result.path) for result in results)
        for result in results:
            if args.progress_bar:
                filled = int(result.percentage / 10 + 0.5)
                bar = "\u2588" * filled + "\u2591" * (10 - filled)
                print(
                    f"{result.path:<{path_width}} [{bar}] {result.percentage}% "
                    f"({result.completed}/{result.total})"
                )
            else:
                print(
                    f"{result.path}: {result.completed}/{result.total} tasks complete "
                    f"({result.percentage}%)"
                )
        if len(results) > 1:
            if args.progress_bar:
                filled = int(overall.percentage / 10 + 0.5)
                bar = "\u2588" * filled + "\u2591" * (10 - filled)
                print(
                    f"{'Total':<{path_width}} [{bar}] {overall.percentage}% "
                    f"({overall.completed}/{overall.total})"
                )
            else:
                print(
                    f"Total: {overall.completed}/{overall.total} tasks complete "
                    f"({overall.percentage}%)"
                )

    if args.fail_under is not None and overall.percentage < args.fail_under:
        print(
            f"md-check-progress: total progress {overall.percentage}% is below "
            f"the required {args.fail_under}%",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
