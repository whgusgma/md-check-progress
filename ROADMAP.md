# Roadmap

This roadmap describes areas where the project can improve. It is not a
promise of a schedule; focused pull requests and new ideas are welcome.

## Current focus

- Keep GFM parsing behavior accurate with small, reproducible fixtures.
- Make directory scans and exclusions predictable across operating systems.
- Keep the Composite Action's results identical to the CLI.
- Improve examples and error messages based on real usage.

## Good first contributions

- Add a regression fixture for a GFM task-list edge case.
- Improve one CLI error message or add a concise usage example.
- Add a Windows or macOS workflow example.
- Improve Korean or English documentation.

## Future ideas

The following are evaluations, not committed features. Implement one only when
users demonstrate the problem and a small interface can address it.

### Progress history

- **User problem:** A single report does not show how checklist progress changed.
- **Expected value:** Useful in release tracking and recurring documentation
  reviews; comparing two JSON reports avoids a database and Git-specific code.
- **Implementation complexity:** Moderate. Define compatible report inputs,
  handle renamed/added/removed files, and calculate percentage-point and task
  count changes.
- **Maintenance cost:** Moderate, mostly around report schema evolution and
  matching files.
- **Compatibility:** Could be a separate command or script without changing the
  existing CLI; avoid changing the current report shape incompatibly.
- **Recommendation:** Defer until there is demand for historical comparisons.

### Incomplete-task filtering

- **User problem:** CI or scripts may want to list only files with unfinished
  tasks.
- **Expected value:** Modest, since JSON output already exposes completed and
  total counts for filtering.
- **Implementation complexity:** Low, but output behavior must be defined for
  empty files, text, and JSON.
- **Maintenance cost:** Low, with another CLI option to test and document.
- **Compatibility:** An additive option is compatible if the default output
  remains unchanged.
- **Recommendation:** Defer; current JSON output already supports this use case.

### HTML reports

- **User problem:** Some users may want a browsable report artifact.
- **Expected value:** Low for the current CLI and Action use cases; text, JSON,
  and GitHub's Markdown job summary cover the main integrations.
- **Implementation complexity:** Moderate, including safe HTML escaping and a
  separately maintained report template.
- **Maintenance cost:** Moderate, even without a frontend dependency.
- **Compatibility:** Could be additive but introduces another output format
  and its own stability expectations.
- **Recommendation:** Do not implement without a concrete consumer need.

Benchmarking, the optional GitHub Actions Markdown summary, and compatibility
testing across Linux, macOS, Windows, and Python 3.10–3.14 are implemented.
Maintain their tests and report reproducible benchmark results when useful.
