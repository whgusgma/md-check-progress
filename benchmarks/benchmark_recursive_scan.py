"""Benchmark recursive Markdown scans using a generated documentation tree."""

import argparse
import contextlib
import json
import os
import platform
import statistics
import tempfile
import time
import tracemalloc
from pathlib import Path

from md_check_progress.cli import main


def _positive_integer(value: str) -> int:
    try:
        number = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("must be a positive integer") from error
    if number < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def _create_fixture(root: Path, file_count: int, tasks_per_file: int) -> Path:
    docs = root / "docs"
    tasks = "\n".join(
        f"- [{'x' if task_index % 3 else ' '}] Generated task {task_index + 1}"
        for task_index in range(tasks_per_file)
    )
    pages_per_topic = 25
    for file_index in range(file_count):
        group_index = file_index // pages_per_topic
        path = (
            docs
            / f"section-{group_index % 20:02d}"
            / f"topic-{group_index // 20:03d}"
            / f"page-{file_index:05d}.md"
        )
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            f"# Generated guide {file_index + 1}\n\n"
            "This generated page represents a Markdown-heavy documentation corpus.\n\n"
            f"{tasks}\n",
            encoding="utf-8",
        )
    return docs


def _scan(docs: Path) -> None:
    with open(os.devnull, "w", encoding="utf-8") as sink:
        with contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
            exit_code = main(["--recursive", str(docs)])
    if exit_code:
        raise RuntimeError(f"recursive scan failed with exit status {exit_code}")


def _peak_traced_memory(docs: Path) -> int:
    tracemalloc.start()
    try:
        _scan(docs)
        _, peak = tracemalloc.get_traced_memory()
        return peak
    finally:
        tracemalloc.stop()


def main_benchmark() -> int:
    parser = argparse.ArgumentParser(
        description="Measure recursive scan time and peak Python allocations."
    )
    parser.add_argument("--files", type=_positive_integer, default=1000)
    parser.add_argument("--tasks-per-file", type=_positive_integer, default=100)
    parser.add_argument("--runs", type=_positive_integer, default=3)
    args = parser.parse_args()

    with tempfile.TemporaryDirectory(prefix="md-check-progress-benchmark-") as directory:
        docs = _create_fixture(Path(directory), args.files, args.tasks_per_file)
        durations = []
        for _ in range(args.runs):
            started = time.perf_counter()
            _scan(docs)
            durations.append(time.perf_counter() - started)
        peak_memory = _peak_traced_memory(docs)

    print(
        json.dumps(
            {
                "file_count": args.files,
                "tasks_per_file": args.tasks_per_file,
                "task_count": args.files * args.tasks_per_file,
                "runs": args.runs,
                "median_runtime_seconds": round(statistics.median(durations), 4),
                "peak_traced_memory_bytes": peak_memory,
                "environment": {
                    "python": platform.python_version(),
                    "platform": platform.platform(),
                    "cpu_count": os.cpu_count(),
                },
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main_benchmark())
