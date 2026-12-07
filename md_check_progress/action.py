"""Composite GitHub Action entry point."""

import io
import json
import os
import sys
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any, Optional, Sequence

from md_check_progress.cli import main


def _action_arguments(
    files: Sequence[str],
    recursive: str,
    excludes: Sequence[str],
    fail_under: str,
) -> Optional[list[str]]:
    if not files:
        print(
            "md-check-progress: the action input 'files' must not be empty",
            file=sys.stderr,
        )
        return None
    if "-" in files:
        print(
            "md-check-progress: standard input is not supported by the GitHub Action",
            file=sys.stderr,
        )
        return None
    if recursive.lower() not in ("true", "false"):
        print("md-check-progress: 'recursive' must be true or false", file=sys.stderr)
        return None

    arguments: list[str] = []
    if recursive.lower() == "true":
        arguments.append("--recursive")
    for pattern in excludes:
        arguments.extend(("--exclude", pattern))
    if fail_under:
        arguments.extend(("--fail-under", fail_under))
    arguments.extend(("--format", "json"))
    arguments.append("--")
    arguments.extend(files)
    return arguments


def _summary_markdown(report: dict[str, Any]) -> str:
    lines = [
        "## Markdown task-list progress",
        "",
        "| File | Completed / total | Progress |",
        "| --- | ---: | ---: |",
    ]
    for result in report["files"]:
        path = str(result["path"]).replace("|", r"\|").replace("\r", " ").replace("\n", " ")
        lines.append(
            f"| {path} | {result['completed']}/{result['total']} | {result['percentage']}% |"
        )

    total = report["total"]
    lines.append(
        f"| **Total** | {total['completed']}/{total['total']} | {total['percentage']}% |"
    )
    return "\n".join(lines) + "\n"


def run_action() -> int:
    files = [line for line in os.environ.get("INPUT_FILES", "").splitlines() if line.strip()]
    excludes = [line for line in os.environ.get("INPUT_EXCLUDES", "").splitlines() if line.strip()]
    arguments = _action_arguments(
        files,
        os.environ.get("INPUT_RECURSIVE", "false"),
        excludes,
        os.environ.get("INPUT_FAIL_UNDER", "").strip(),
    )
    if arguments is None:
        return 2

    summary_input = os.environ.get("INPUT_SUMMARY", "false").strip().lower()
    if summary_input not in ("true", "false"):
        print("md-check-progress: 'summary' must be true or false", file=sys.stderr)
        return 2
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_input == "true" and not summary_path:
        print("md-check-progress: GITHUB_STEP_SUMMARY is not set", file=sys.stderr)
        return 1

    output_format = os.environ.get("INPUT_FORMAT", "text").strip() or "text"
    if output_format not in ("text", "json"):
        print("md-check-progress: 'format' must be text or json", file=sys.stderr)
        return 2

    captured_stdout = io.StringIO()
    captured_stderr = io.StringIO()
    try:
        with redirect_stdout(captured_stdout), redirect_stderr(captured_stderr):
            exit_code = main(arguments)
    except SystemExit as error:
        exit_code = error.code if isinstance(error.code, int) else 1

    error_output = captured_stderr.getvalue()
    if error_output:
        sys.stderr.write(error_output)

    output = captured_stdout.getvalue()
    if not output:
        return exit_code

    try:
        report = json.loads(output)
    except json.JSONDecodeError as error:
        print(f"md-check-progress: could not read CLI report: {error}", file=sys.stderr)
        return 1

    if summary_input == "true":
        try:
            with Path(summary_path).open("a", encoding="utf-8") as summary_file:
                summary_file.write(_summary_markdown(report))
        except OSError as error:
            print(
                f"md-check-progress: could not write workflow summary "
                f"{summary_path}: {error}",
                file=sys.stderr,
            )
            return 1

    if output_format == "json":
        print(json.dumps(report, ensure_ascii=False))
    else:
        for result in report["files"]:
            print(
                f"{result['path']}: {result['completed']}/{result['total']} "
                f"tasks complete ({result['percentage']}%)"
            )
        if len(report["files"]) > 1:
            total = report["total"]
            print(
                f"Total: {total['completed']}/{total['total']} tasks complete "
                f"({total['percentage']}%)"
            )

    output_path = os.environ.get("GITHUB_OUTPUT")
    if not output_path:
        print("md-check-progress: GITHUB_OUTPUT is not set", file=sys.stderr)
        return 1
    total = report["total"]
    try:
        with Path(output_path).open("a", encoding="utf-8") as output_file:
            output_file.write(f"completed={total['completed']}\n")
            output_file.write(f"total={total['total']}\n")
            output_file.write(f"percentage={total['percentage']}\n")
            output_file.write(f"report={json.dumps(report, separators=(',', ':'))}\n")
    except OSError as error:
        print(
            f"md-check-progress: could not write GitHub outputs {output_path}: {error}",
            file=sys.stderr,
        )
        return 1
    return exit_code


if __name__ == "__main__":
    raise SystemExit(run_action())
