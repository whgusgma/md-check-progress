# md-check-progress

[![Tests](https://github.com/whgusgma/md-check-progress/actions/workflows/tests.yml/badge.svg)](https://github.com/whgusgma/md-check-progress/actions/workflows/tests.yml)

A small CLI for checking progress in GitHub Flavored Markdown (GFM) task lists.

GitHub Flavored Markdown (GFM) 체크리스트의 진행률을 확인하는 CLI입니다.

Development Note: This project is developed entirely on a smartphone while serving in the Republic of Korea Army.

## Install

Python 3.10 or later is required.

```console
python -m pip install .
```

Or run it from a checkout without installing:

```console
python -m md_check_progress README.md
```

## Usage

Pass one or more Markdown files:

```console
md-check-progress README.md docs/plan.md
```

```text
README.md: 2/5 tasks complete (40%)
docs/plan.md: 3/3 tasks complete (100%)
Total: 5/8 tasks complete (63%)
```

Directories require `--recursive`; recursive scans include `.md` and
`.markdown` files and skip common generated directories such as `.git`,
`.venv`, `build`, `dist`, and `node_modules`.
Quote globs to let the tool expand them, and repeat `--exclude` to omit paths:

```console
md-check-progress --recursive docs --exclude 'docs/archive/**'
md-check-progress 'docs/**/*.md'
```

Read from standard input with `-`:

```console
cat README.md | md-check-progress -
```

Use JSON output for scripts, or fail a CI check when total progress is below a
threshold:

```console
md-check-progress --format json README.md
md-check-progress --fail-under 80 README.md
```

`--fail-under` accepts a percentage from 0 to 100 and returns exit status `1`
when the combined progress is lower. Read errors are reported to standard error
and also return `1`. A file with no tasks reports `0/0` and `0%`.

The parser recognizes unordered and ordered task-list items, nested lists, and
task lists inside blockquotes. The GFM parser ignores code and raw HTML blocks
instead of counting checkbox-looking examples as tasks.

## Benchmarking

After installing the project dependencies, run the standard-library benchmark
from the repository root:

```console
python -m benchmarks.benchmark_recursive_scan --files 1000 --tasks-per-file 100 --runs 3
```

The command generates a temporary, nested documentation tree and reports the
Markdown file count, median scan time, peak Python-traced memory, Python version,
platform, and CPU count as JSON. Fixture generation is excluded from the scan
measurements, and the fixture is removed afterward. Traced memory measures
Python allocations during a scan, not process RSS or the interpreter baseline.
Use `--files`, `--tasks-per-file`, and `--runs` to adjust the workload.

## 한국어 CLI 예시

디렉터리의 Markdown 파일을 재귀적으로 검사하려면 `--recursive`를 사용합니다.
`--exclude`를 반복해 검사에서 제외할 경로를 지정할 수 있습니다.

```console
md-check-progress --recursive docs --exclude 'docs/archive/**'
```

스크립트에서 사용하기 쉬운 JSON 형식으로 출력할 수 있습니다.

```console
md-check-progress --format json README.md
```

전체 진행률이 기준보다 낮으면 CI 명령을 실패시키도록 임계값을 설정할 수 있습니다.
아래 예시는 전체 진행률이 80% 미만일 때 종료 코드 `1`을 반환합니다.

```console
md-check-progress --fail-under 80 README.md
```

경로가 없거나 잘못된 경우 명령은 오류를 표준 오류로 출력하고 종료 코드 `1`을
반환합니다. 먼저 현재 작업 디렉터리와 파일 경로를 확인하세요.

```console
md-check-progress docs/missing.md
md-check-progress: not a readable file or directory: docs/missing.md
```

## GitHub Action

The Composite Action runs the same CLI and exposes `completed`, `total`,
`percentage`, and a JSON `report` as step outputs. See
[examples/check-progress.yml](examples/check-progress.yml) for a workflow.
Its `files` and `excludes` inputs accept one path or glob per line; it does not
read from standard input. The example uses `@main` until a versioned release is
published; for production workflows, pin the Action to a release tag.

Set `summary: true` in the Action's `with` block to append a Markdown table with
per-file and aggregate progress to the workflow run summary. This is disabled
by default, and the Action appends to `GITHUB_STEP_SUMMARY` so summaries from
other steps are preserved.

## Contributing

Bug reports, documentation fixes, and focused feature ideas are welcome. Please
read [CONTRIBUTING.md](CONTRIBUTING.md) before opening an issue or pull request.
See the [roadmap](ROADMAP.md), [community standards](CODE_OF_CONDUCT.md), and
[security policy](SECURITY.md) for more information.
