# md-check-progress

[English documentation](README.md)

GitHub Flavored Markdown(GFM) 체크리스트의 진행률을 확인하는 가벼운 CLI입니다.

## 요구 사항 및 설치

Python 3.10 이상이 필요합니다. 패키지가 PyPI에 공개되면 다음 명령으로 설치할
수 있습니다.

```console
python -m pip install md-check-progress
```

소스 저장소에서는 `python -m pip install .`로 설치합니다. 설치된 버전이나
체크아웃의 버전은 다음 명령으로 확인할 수 있습니다.

```console
md-check-progress --version
```

## 사용법

Markdown 파일을 하나 이상 지정하거나 표준 입력을 사용할 수 있습니다.

```console
md-check-progress README.md docs/plan.md
cat README.md | md-check-progress -
```

기본 텍스트 출력은 파일별 완료/전체 작업 수와 여러 파일을 검사할 때 합계를
보여 줍니다. `--progress-bar`를 지정하면 터미널 기능에 의존하지 않는 고정
너비 진행 막대를 표시합니다.

```console
md-check-progress --progress-bar README.md docs/plan.md
```

진행 막대는 Windows 기본 콘솔 인코딩에서도 동작하도록 ASCII 문자(`#`, `-`)를
사용합니다.

`--recursive`로 디렉터리의 `.md`, `.markdown` 파일을 재귀적으로 검사하고,
반복 가능한 `--exclude` 글롭으로 특정 경로를 제외할 수 있습니다.

```console
md-check-progress --recursive docs --exclude 'docs/archive/**' --exclude 'docs/vendor/**'
md-check-progress 'docs/**/*.md'
```

스크립트용 JSON 출력의 최상위 필드 `files`와 `total`은 유지됩니다.
`schema_version`은 현재 `1`이며, `file_count`는 포함된 파일 수,
`empty_file_count`는 작업 항목이 없는 파일 수입니다. 각 파일 및 합계에는
`path`, `completed`, `total`, 반올림된 `percentage`가 포함됩니다. 작업이 없는
파일의 진행률은 `0/0`, `0%`입니다.

```console
md-check-progress --format json README.md
md-check-progress --fail-under 80 README.md
```

`--fail-under`는 0~100의 정수 백분율을 받으며 전체 진행률이 기준보다 낮으면
종료 코드 `1`을 반환합니다. 입력/읽기 오류도 `1`, 잘못된 CLI 인수는 `2`를
반환합니다. 기준을 충족하지 못해도 JSON 출력 구조는 동일합니다.

파서는 완료/미완료 순서형 및 비순서형 작업 목록, 중첩 목록, 인용문 내부의
작업 목록을 인식합니다. 코드 펜스와 HTML 블록 안의 예시 체크박스는 무시합니다.

## GitHub Actions

Composite Action의 `files`에는 줄마다 파일, 글롭 또는 디렉터리를 지정합니다.
`recursive: true`로 디렉터리를 재귀 검색하고, `excludes`에 제외 패턴을 줄마다
지정할 수 있습니다. 기존 `completed`, `total`, `percentage`, JSON `report`
출력은 유지됩니다. `summary: true`는 파일별/전체 표를 작업 요약에 추가합니다.
임계값 미달이어도 출력과 요청된 요약을 기록한 후 실패 상태를 반환합니다.

프로덕션에서는 `@main` 대신 버전 태그를 사용하고 의도적으로 업그레이드하세요.
완성된 예시는 [README.md](README.md#github-actions)와
[examples/check-progress.yml](examples/check-progress.yml)을 참고하세요.

## 개발 이야기

이 프로젝트는 대한민국 육군 복무 중 Android 스마트폰의 Termux 환경에서 전부
개발하고 있습니다.

## 기여 및 라이선스

버그 제보, 문서 수정, 범위가 명확한 기능 제안을 환영합니다. 이슈나 PR을 열기
전에 [기여 안내](CONTRIBUTING.md)를 읽어 주세요. [로드맵](ROADMAP.md),
[커뮤니티 기준](CODE_OF_CONDUCT.md), [보안 정책](SECURITY.md)도 확인할 수 있습니다.

[MIT License](LICENSE)에 따라 배포됩니다.
