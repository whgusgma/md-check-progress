# Contributing

Thanks for helping improve md-check-progress! Contributions of all sizes are
welcome, including bug reports, documentation fixes, tests, and focused code
changes.

## Before you start

- Search existing issues and pull requests to avoid duplicate work.
- For a large change, open an issue first to agree on the approach.
- Keep runtime dependencies minimal. Discuss new dependencies in an issue before
  introducing them.
- Include a Markdown example when reporting parser behavior.

## Development setup

Python 3.10 or later is required. Clone the repository, install the project
and development tools, then run the checks from its root. Mistune is a runtime
dependency; the `dev` extra installs the build and lint tools:

```console
python -m pip install -e ".[dev]"
python -m unittest discover -s tests -v
ruff check .
python -m build --wheel
```

The CLI can also be run directly from the checkout:

```console
python -m md_check_progress path/to/file.md
```

Add or update tests for behavior changes. Unit tests use the Python standard library.

## Project structure

- `md_check_progress/parser.py` parses GFM task lists.
- `md_check_progress/files.py` expands input paths and exclusions.
- `md_check_progress/cli.py` implements the command-line interface.
- `md_check_progress/action.py` adapts the CLI for the Composite GitHub Action.
- `tests/` contains parser, CLI, input-expansion, and Action tests.

## Pull requests

- Explain the user problem and the behavior your change introduces.
- Keep each pull request focused; update the README when CLI behavior changes.
- Confirm the test suite passes and include the command in your pull request.
- Be respectful and constructive in discussion and review.

## 한국어 안내

작은 버그 제보, 문서 수정, 테스트 추가도 환영합니다. 큰 변경은 먼저 이슈를
열어 방향을 맞춰 주세요. 파서 문제를 제보할 때는 최소한의 Markdown 예제를
포함하고, 동작 변경에는 회귀 테스트를 추가해 주세요.

Python 3.10 이상이 필요합니다. 저장소 루트에서 아래 명령으로 개발 환경을
준비하고 테스트/검사를 실행할 수 있습니다.

```console
python -m pip install -e ".[dev]"
python -m unittest discover -s tests -v
ruff check .
python -m build --wheel
```

PR에는 해결하려는 문제, 변경 사항, 실행한 검사 명령을 적어 주세요. 기존
기여 지침은 위 영어 섹션을 참고해 주세요.
