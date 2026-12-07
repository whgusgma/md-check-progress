import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from md_check_progress.parser import count_tasks

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class CountTasksTests(unittest.TestCase):
    def test_counts_list_types_nested_items_and_blockquotes(self):
        markdown = "- [x] First\n1. [ ] Ordered\n  - [X] Nested\n> - [ ] Quoted\n"
        self.assertEqual(count_tasks(markdown), (2, 4))

    def test_ignores_fenced_code_and_malformed_items(self):
        markdown = (
            "```markdown\n"
            "- [x] Example\n"
            "~~~\n"
            "- [ ] Also an example\n"
            "~~~\n"
            "````\n"
            "- [xy] Not a task\n"
            "- [x]not a task\n"
            "- [ ] Real task\n"
        )
        self.assertEqual(count_tasks(markdown), (0, 1))

    def test_ignores_html_comments_and_counts_empty_tasks(self):
        markdown = "<!--\n- [x] hidden\n-->\n- [ ]\n"
        self.assertEqual(count_tasks(markdown), (0, 1))

    def test_ignores_raw_html_blocks(self):
        markdown = "<div>\n- [x] hidden\n</div>\n\n- [X] visible\n"
        self.assertEqual(count_tasks(markdown), (1, 1))

    def test_ignores_tilde_fences(self):
        markdown = "~~~markdown\n- [x] example\n~~~\n- [ ] real task\n"
        self.assertEqual(count_tasks(markdown), (0, 1))

    def test_empty_markdown(self):
        self.assertEqual(count_tasks("No tasks here.\n"), (0, 0))


class CliTests(unittest.TestCase):
    def run_cli(self, *args, input_text=None):
        return subprocess.run(
            [sys.executable, "-m", "md_check_progress", *map(str, args)],
            cwd=PROJECT_ROOT,
            input=input_text,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_multiple_files_and_stdin_show_per_file_and_total(self):
        with tempfile.TemporaryDirectory() as directory:
            file_path = Path(directory) / "tasks.md"
            file_path.write_text("- [x] Done\n", encoding="utf-8")

            result = self.run_cli(file_path, "-", input_text="- [ ] Todo\n")

        self.assertEqual(result.returncode, 0)
        self.assertIn(f"{file_path}: 1/1 tasks complete (100%)", result.stdout)
        self.assertIn("-: 0/1 tasks complete (0%)", result.stdout)
        self.assertIn("Total: 1/2 tasks complete (50%)", result.stdout)

    def test_version_works_without_file_arguments(self):
        result = self.run_cli("--version")

        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), "md-check-progress 0.2.0")
        self.assertEqual(result.stderr, "")

    def test_json_output_and_fail_under_threshold(self):
        with tempfile.TemporaryDirectory() as directory:
            file_path = Path(directory) / "tasks.md"
            file_path.write_text("- [x] Done\n- [ ] Todo\n", encoding="utf-8")
            result = self.run_cli("--format", "json", "--fail-under", "75", file_path)

        self.assertEqual(result.returncode, 1)
        output = json.loads(result.stdout)
        self.assertEqual(output["schema_version"], 1)
        self.assertEqual(
            set(output),
            {"schema_version", "file_count", "empty_file_count", "files", "total"},
        )
        self.assertEqual(output["file_count"], 1)
        self.assertEqual(output["empty_file_count"], 0)
        self.assertEqual(
            set(output["files"][0]), {"path", "completed", "total", "percentage"}
        )
        self.assertEqual(
            set(output["total"]), {"path", "completed", "total", "percentage"}
        )
        self.assertEqual(output["files"][0]["percentage"], 50)
        self.assertEqual(output["total"]["total"], 2)
        self.assertIn("below the required 75%", result.stderr)

    def test_json_reports_files_without_tasks(self):
        with tempfile.TemporaryDirectory() as directory:
            empty_path = Path(directory) / "empty.md"
            empty_path.write_text("", encoding="utf-8")
            tasks_path = Path(directory) / "tasks.md"
            tasks_path.write_text("- [ ] Todo\n", encoding="utf-8")
            result = self.run_cli("--format", "json", empty_path, tasks_path)

        self.assertEqual(result.returncode, 0)
        output = json.loads(result.stdout)
        self.assertEqual(output["file_count"], 2)
        self.assertEqual(output["empty_file_count"], 1)
        self.assertEqual(output["files"][0]["total"], 0)
        self.assertEqual(output["total"]["total"], 1)

    def test_progress_bar_is_opt_in_and_handles_zero_task_files(self):
        with tempfile.TemporaryDirectory() as directory:
            empty_path = Path(directory) / "empty.md"
            empty_path.write_text("", encoding="utf-8")
            task_path = Path(directory) / "tasks.md"
            task_path.write_text("- [x] Done\n- [ ] Todo\n", encoding="utf-8")
            complete_path = Path(directory) / "complete.md"
            complete_path.write_text("- [x] Done\n", encoding="utf-8")
            default_result = self.run_cli(empty_path)
            progress_result = self.run_cli(
                "--progress-bar", task_path, empty_path, complete_path
            )

        self.assertEqual(default_result.stdout, f"{empty_path}: 0/0 tasks complete (0%)\n")
        self.assertEqual(default_result.stderr, "")
        task_bar = "#####-----"
        empty_bar = "----------"
        complete_bar = "##########"
        path_width = max(map(len, map(str, (task_path, empty_path, complete_path))))
        self.assertIn(
            f"{str(task_path):<{path_width}} [{task_bar}] 50% (1/2)",
            progress_result.stdout,
        )
        self.assertIn(
            f"{str(empty_path):<{path_width}} [{empty_bar}] 0% (0/0)",
            progress_result.stdout,
        )
        self.assertIn(
            f"{str(complete_path):<{path_width}} [{complete_bar}] 100% (1/1)",
            progress_result.stdout,
        )
        self.assertIn(
            f"{'Total':<{path_width}} [#######---] 67% (2/3)",
            progress_result.stdout,
        )
        self.assertEqual(progress_result.returncode, 0)
        self.assertEqual(progress_result.stderr, "")

    def test_progress_bar_uses_ascii_with_strict_ascii_stdout(self):
        with tempfile.TemporaryDirectory() as directory:
            file_path = Path(directory) / "tasks.md"
            file_path.write_text("- [x] Done\n", encoding="utf-8")
            for io_encoding, text_encoding in (("ascii:strict", "ascii"), ("utf-8", "utf-8")):
                with self.subTest(io_encoding=io_encoding):
                    result = subprocess.run(
                        [
                            sys.executable,
                            "-m",
                            "md_check_progress",
                            "--progress-bar",
                            str(file_path),
                        ],
                        cwd=PROJECT_ROOT,
                        capture_output=True,
                        text=True,
                        encoding=text_encoding,
                        errors="strict",
                        env={**os.environ, "PYTHONIOENCODING": io_encoding},
                        check=False,
                    )

                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn("[##########] 100% (1/1)", result.stdout)
                    self.assertEqual(result.stderr, "")

    def test_percentage_rounds_half_up(self):
        with tempfile.TemporaryDirectory() as directory:
            file_path = Path(directory) / "tasks.md"
            file_path.write_text("- [x] Done\n" + "- [ ] Todo\n" * 7, encoding="utf-8")
            result = self.run_cli("--format", "json", file_path)

        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)["total"]["percentage"], 13)

    def test_invalid_fail_under_values_are_rejected(self):
        for value in ("not-a-number", "-1", "101"):
            with self.subTest(value=value):
                result = self.run_cli("--fail-under", value, "README.md")

                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertIn("must be an integer from 0 to 100", result.stderr)

    def test_read_error_is_reported_without_partial_output(self):
        with tempfile.TemporaryDirectory() as directory:
            missing_path = Path(directory) / "missing.md"
            result = self.run_cli(missing_path)

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("not a readable file", result.stderr)
        self.assertIn(str(missing_path), result.stderr)

    def test_invalid_utf8_is_reported_without_partial_output(self):
        with tempfile.TemporaryDirectory() as directory:
            invalid_path = Path(directory) / "invalid.md"
            invalid_path.write_bytes(b"- [x] \xff")
            result = self.run_cli(invalid_path)

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("could not read", result.stderr)


if __name__ == "__main__":
    unittest.main()
