import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from md_check_progress.action import run_action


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


if __name__ == "__main__":
    unittest.main()
