# md-check-progress

[![Tests](https://github.com/whgusgma/md-check-progress/actions/workflows/tests.yml/badge.svg)](https://github.com/whgusgma/md-check-progress/actions/workflows/tests.yml)

[한국어 문서](README.ko.md)

A lightweight CLI for tracking progress in GitHub Flavored Markdown (GFM)
task lists.

## Requirements and installation

Python 3.10 or later is required. Install from PyPI when the package is
published:

```console
python -m pip install md-check-progress
```

Or install from a source checkout with `python -m pip install .`. Check the
installed or checkout version with:

```console
md-check-progress --version
```

## Usage

Pass one or more Markdown files, or read a file from standard input:

```console
md-check-progress README.md docs/plan.md
cat README.md | md-check-progress -
```

The default text output reports completed and total tasks per file and, when
multiple files are checked, an aggregate. Add `--progress-bar` for compact,
fixed-width bars that do not depend on terminal capabilities:

```console
md-check-progress --progress-bar README.md docs/plan.md
```

For example:

```text
README.md [████░░░░░░] 40% (2/5)
docs.md   [██████████] 100% (5/5)
```

Scan a directory recursively (including `.md` and `.markdown` files) and
exclude generated or archived content with repeatable glob patterns:

```console
md-check-progress --recursive docs --exclude 'docs/archive/**' --exclude 'docs/vendor/**'
md-check-progress 'docs/**/*.md'
```

Use JSON output for scripts. Its stable top-level fields are `files` and
`total`; `schema_version` is currently `1`, `file_count` counts included
files, and `empty_file_count` counts files with no task-list items. Each file
and the aggregate include `path`, `completed`, `total`, and rounded
`percentage` values. Files with no tasks report `0/0` and `0%`.

```console
md-check-progress --format json README.md
md-check-progress --fail-under 80 README.md
```

`--fail-under` accepts an integer percentage from 0 to 100 and returns exit
status `1` when aggregate progress is below that threshold. Input/read errors
also return `1`; invalid command-line arguments return `2`. JSON output keeps
the same shape when a threshold fails.

The parser recognizes checked and unchecked ordered and unordered task lists,
including nested lists and task lists inside blockquotes. It ignores
checkbox-like examples in fenced code and raw HTML blocks.

## GitHub Actions

The Composite Action accepts one file, glob, or directory per line in `files`;
set `recursive: true` to scan directories and provide one exclusion per line.
It preserves its `completed`, `total`, `percentage`, and JSON `report` outputs.
Set `summary: true` to append a per-file and aggregate table to the workflow
run summary. A threshold failure still writes the outputs and requested
summary before returning a failing status.

For production, use a version tag rather than `@main` and update it deliberately
when upgrading:

```yaml
name: Markdown progress

on:
  pull_request:
  push:
    branches: [main]

jobs:
  progress:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Check documentation progress
        id: progress
        uses: whgusgma/md-check-progress@v0.2.0
        with:
          files: |
            docs
          recursive: true
          excludes: |
            docs/archive/**
            docs/vendor/**
          summary: true
          fail-under: 80
      - name: Show progress outputs
        if: always()
        run: |
          echo "Completed: ${{ steps.progress.outputs.completed }}"
          echo "Total: ${{ steps.progress.outputs.total }}"
          echo "Progress: ${{ steps.progress.outputs.percentage }}%"
```

The example assumes the referenced version tag exists in the repository; use
an available release tag or commit SHA until then. See
[examples/check-progress.yml](examples/check-progress.yml) for the maintained
workflow example.

## Development Story

This project is developed entirely on an Android smartphone using Termux while
serving in the Republic of Korea Army.

## Contributing and license

Bug reports, documentation fixes, and focused feature ideas are welcome. Read
[CONTRIBUTING.md](CONTRIBUTING.md) before opening an issue or pull request.
See the [roadmap](ROADMAP.md), [community standards](CODE_OF_CONDUCT.md), and
[security policy](SECURITY.md) for more information.

Released under the [MIT License](LICENSE).

## Benchmark

Run the standard-library benchmark from the repository root after installing
the project:

```console
python -m benchmarks.benchmark_recursive_scan --files 1000 --tasks-per-file 100 --runs 3
```

It generates a temporary nested documentation tree and reports file count,
median scan time, peak Python-traced memory, Python version, platform, and CPU
count. Fixture generation is excluded from scan measurements and the fixture
is removed afterward. Traced memory measures Python allocations during a scan,
not process RSS or the interpreter baseline.
