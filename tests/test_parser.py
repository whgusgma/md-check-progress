import unittest
from pathlib import Path

from md_check_progress.parser import count_tasks

FIXTURES = Path(__file__).parent / "fixtures" / "task_lists"


class TaskListFixtureTests(unittest.TestCase):
    def test_completed_and_total_task_counts(self):
        cases = {
            "nested.md": (2, 4),  # Count both child lists, including under a plain bullet.
            "quoted.md": (2, 4),  # Count ordered tasks and descend into nested quotes.
            "fenced.md": (1, 2),  # Ignore both fenced examples; count tasks around them.
        }
        for name, expected in cases.items():
            with self.subTest(fixture=name):
                markdown = (FIXTURES / name).read_text(encoding="utf-8")
                self.assertEqual(count_tasks(markdown), expected)

    def test_nested_blockquotes_and_list_types(self):
        markdown = "> 1. [x] First\n>    - [ ] Child\n> > - [X] Nested quote\n"
        self.assertEqual(count_tasks(markdown), (2, 3))

    def test_large_markdown(self):
        markdown = "- [x] Complete\n" * 10_000
        self.assertEqual(count_tasks(markdown), (10_000, 10_000))
