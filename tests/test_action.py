import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from md_check_progress.action import _summary_markdown, run_action


class CompositeActionTests(unittest.TestCase):
    def test_action_preserves_paths_and_writes_outputs_when_threshold_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            markdown_path = root / "my tasks.md"
            markdown_path.write_text("- [x] Done\n- [ ] Todo\n", encoding="utf-8")
            output_path = root / "github-output"
            environment = {
                "INPUT_FILES": str(markdown_path),
                "INPUT_RECURSIVE": "false",
                "INPUT_EXCLUDES": "",
                "INPUT_FORMAT": "json",
                "INPUT_FAIL_UNDER": "75",
                "GITHUB_OUTPUT": str(output_path),
            }
            stdout = StringIO()
            stderr = StringIO()
            with (
                patch.dict(os.environ, environment),
                redirect_stdout(stdout),
                redirect_stderr(stderr),
            ):
                exit_code = run_action()

            outputs = output_path.read_text(encoding="utf-8")

        report = json.loads(stdout.getvalue())
        self.assertEqual(exit_code, 1)
        self.assertEqual(report["total"]["percentage"], 50)
        self.assertIn("below the required 75%", stderr.getvalue())
        self.assertIn("percentage=50", outputs)
        # The path is JSON-encoded inside the report, so compare the encoded form:
        # backslashes on Windows must not break the assertion (issue #3).
        self.assertIn('"path":' + json.dumps(str(markdown_path)), outputs)

    def test_action_rejects_stdin(self):
        stderr = StringIO()
        environment = {
            "INPUT_FILES": "-",
            "INPUT_RECURSIVE": "false",
            "INPUT_EXCLUDES": "",
            "INPUT_FORMAT": "text",
            "INPUT_FAIL_UNDER": "",
        }
        with patch.dict(os.environ, environment), redirect_stderr(stderr):
            exit_code = run_action()

        self.assertEqual(exit_code, 2)
        self.assertIn("standard input is not supported", stderr.getvalue())

    def test_action_text_output_uses_cli_results(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            markdown_path = root / "tasks.md"
            markdown_path.write_text("- [x] Done\n", encoding="utf-8")
            output_path = root / "github-output"
            environment = {
                "INPUT_FILES": str(markdown_path),
                "INPUT_RECURSIVE": "false",
                "INPUT_EXCLUDES": "",
                "INPUT_FORMAT": "text",
                "INPUT_FAIL_UNDER": "",
                "GITHUB_OUTPUT": str(output_path),
            }
            stdout = StringIO()
            with patch.dict(os.environ, environment), redirect_stdout(stdout):
                exit_code = run_action()
            outputs = output_path.read_text(encoding="utf-8")

        self.assertEqual(exit_code, 0)
        self.assertIn(": 1/1 tasks complete (100%)", stdout.getvalue())
        self.assertIn("percentage=100", outputs)

    def test_action_appends_opt_in_markdown_summary(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first_path = root / "tasks-one.md"
            first_path.write_text("- [x] Done\n- [ ] Todo\n", encoding="utf-8")
            second_path = root / "tasks-two.md"
            second_path.write_text("- [x] Done\n", encoding="utf-8")
            output_path = root / "github-output"
            summary_path = root / "step-summary"
            summary_path.write_text("Summary from an earlier step\n\n", encoding="utf-8")
            environment = {
                "INPUT_FILES": f"{first_path}\n{second_path}",
                "INPUT_RECURSIVE": "false",
                "INPUT_EXCLUDES": "",
                "INPUT_FORMAT": "text",
                "INPUT_FAIL_UNDER": "",
                "INPUT_SUMMARY": "true",
                "GITHUB_OUTPUT": str(output_path),
                "GITHUB_STEP_SUMMARY": str(summary_path),
            }
            with patch.dict(os.environ, environment), redirect_stdout(StringIO()):
                exit_code = run_action()

            summary = summary_path.read_text(encoding="utf-8")

        self.assertEqual(exit_code, 0)
        self.assertTrue(summary.startswith("Summary from an earlier step\n\n"))
        self.assertIn(str(first_path).replace("|", r"\|") + " | 1/2 | 50% |", summary)
        self.assertIn(str(second_path) + " | 1/1 | 100% |", summary)
        self.assertIn("| **Total** | 2/3 | 67% |", summary)

    def test_summary_markdown_escapes_pipes_in_paths(self):
        report = {
            "files": [
                {"path": "docs/tasks|one.md", "completed": 1, "total": 2, "percentage": 50}
            ],
            "total": {"completed": 1, "total": 2, "percentage": 50},
        }

        summary = _summary_markdown(report)

        self.assertIn(r"| docs/tasks\|one.md | 1/2 | 50% |", summary)
        self.assertIn("| **Total** | 1/2 | 50% |", summary)

    def test_action_writes_summary_and_outputs_when_threshold_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            docs = root / "docs"
            docs.mkdir()
            (docs / "tasks.md").write_text("- [ ] Todo\n", encoding="utf-8")
            (docs / "excluded.md").write_text("- [x] Done\n", encoding="utf-8")
            output_path = root / "github-output"
            summary_path = root / "step-summary"
            environment = {
                "INPUT_FILES": str(docs),
                "INPUT_RECURSIVE": "true",
                "INPUT_EXCLUDES": "excluded.md",
                "INPUT_FORMAT": "text",
                "INPUT_FAIL_UNDER": "50",
                "INPUT_SUMMARY": "true",
                "GITHUB_OUTPUT": str(output_path),
                "GITHUB_STEP_SUMMARY": str(summary_path),
            }
            stderr = StringIO()
            stdout = StringIO()
            with (
                patch.dict(os.environ, environment),
                redirect_stdout(stdout),
                redirect_stderr(stderr),
            ):
                exit_code = run_action()

            outputs = output_path.read_text(encoding="utf-8")
            summary = summary_path.read_text(encoding="utf-8")

        self.assertEqual(exit_code, 1)
        self.assertIn("below the required 50%", stderr.getvalue())
        self.assertIn("completed=0", outputs)
        self.assertIn("total=1", outputs)
        self.assertIn("percentage=0", outputs)
        self.assertIn("tasks.md | 0/1 | 0% |", summary)
        self.assertNotIn("excluded.md", summary)

    def test_action_rejects_invalid_summary_input(self):
        stderr = StringIO()
        environment = {
            "INPUT_FILES": "README.md",
            "INPUT_RECURSIVE": "false",
            "INPUT_EXCLUDES": "",
            "INPUT_FORMAT": "text",
            "INPUT_FAIL_UNDER": "",
            "INPUT_SUMMARY": "yes",
        }
        with patch.dict(os.environ, environment), redirect_stderr(stderr):
            exit_code = run_action()

        self.assertEqual(exit_code, 2)
        self.assertIn("'summary' must be true or false", stderr.getvalue())

    def test_action_rejects_empty_files_and_invalid_format(self):
        cases = (
            ({"INPUT_FILES": ""}, "files' must not be empty"),
            ({"INPUT_FILES": "README.md", "INPUT_FORMAT": "xml"}, "'format' must be text or json"),
        )
        for overrides, message in cases:
            with self.subTest(overrides=overrides):
                environment = {
                    "INPUT_FILES": "README.md",
                    "INPUT_RECURSIVE": "false",
                    "INPUT_EXCLUDES": "",
                    "INPUT_FORMAT": "text",
                    "INPUT_FAIL_UNDER": "",
                    **overrides,
                }
                stderr = StringIO()
                with patch.dict(os.environ, environment, clear=True), redirect_stderr(stderr):
                    exit_code = run_action()

                self.assertEqual(exit_code, 2)
                self.assertIn(message, stderr.getvalue())

    def test_action_requires_summary_environment_path_when_enabled(self):
        stderr = StringIO()
        environment = {
            "INPUT_FILES": "README.md",
            "INPUT_RECURSIVE": "false",
            "INPUT_EXCLUDES": "",
            "INPUT_FORMAT": "text",
            "INPUT_FAIL_UNDER": "",
            "INPUT_SUMMARY": "true",
        }
        with patch.dict(os.environ, environment, clear=True), redirect_stderr(stderr):
            exit_code = run_action()

        self.assertEqual(exit_code, 1)
        self.assertIn("GITHUB_STEP_SUMMARY is not set", stderr.getvalue())

    def test_action_reports_summary_write_errors_without_traceback(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            markdown_path = root / "tasks.md"
            markdown_path.write_text("- [x] Done\n", encoding="utf-8")
            output_path = root / "github-output"
            environment = {
                "INPUT_FILES": str(markdown_path),
                "INPUT_RECURSIVE": "false",
                "INPUT_EXCLUDES": "",
                "INPUT_FORMAT": "text",
                "INPUT_FAIL_UNDER": "",
                "INPUT_SUMMARY": "true",
                "GITHUB_OUTPUT": str(output_path),
                "GITHUB_STEP_SUMMARY": str(root),
            }
            stderr = StringIO()
            with (
                patch.dict(os.environ, environment),
                redirect_stdout(StringIO()),
                redirect_stderr(stderr),
            ):
                exit_code = run_action()

        self.assertEqual(exit_code, 1)
        self.assertIn("could not write workflow summary", stderr.getvalue())
        self.assertNotIn("Traceback", stderr.getvalue())

    def test_action_reports_output_write_errors_without_traceback(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            markdown_path = root / "tasks.md"
            markdown_path.write_text("- [x] Done\n", encoding="utf-8")
            environment = {
                "INPUT_FILES": str(markdown_path),
                "INPUT_RECURSIVE": "false",
                "INPUT_EXCLUDES": "",
                "INPUT_FORMAT": "text",
                "INPUT_FAIL_UNDER": "",
                "GITHUB_OUTPUT": str(root),
            }
            stderr = StringIO()
            with (
                patch.dict(os.environ, environment),
                redirect_stdout(StringIO()),
                redirect_stderr(stderr),
            ):
                exit_code = run_action()

        self.assertEqual(exit_code, 1)
        self.assertIn("could not write GitHub outputs", stderr.getvalue())
        self.assertNotIn("Traceback", stderr.getvalue())

    def test_action_leaves_summary_untouched_by_default(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            markdown_path = root / "tasks.md"
            markdown_path.write_text("- [x] Done\n", encoding="utf-8")
            output_path = root / "github-output"
            summary_path = root / "step-summary"
            summary_path.write_text("Summary from another step\n", encoding="utf-8")
            environment = {
                "INPUT_FILES": str(markdown_path),
                "INPUT_RECURSIVE": "false",
                "INPUT_EXCLUDES": "",
                "INPUT_FORMAT": "text",
                "INPUT_FAIL_UNDER": "",
                "GITHUB_OUTPUT": str(output_path),
                "GITHUB_STEP_SUMMARY": str(summary_path),
            }
            with patch.dict(os.environ, environment, clear=True), redirect_stdout(StringIO()):
                exit_code = run_action()

            summary = summary_path.read_text(encoding="utf-8")

        self.assertEqual(exit_code, 0)
        self.assertEqual(summary, "Summary from another step\n")


if __name__ == "__main__":
    unittest.main()
