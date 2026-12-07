import tempfile
import unittest
from pathlib import Path

from md_check_progress.files import InputError, expand_inputs


class ExpandInputsTests(unittest.TestCase):
    def test_directory_requires_recursive_and_finds_markdown_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "top.md").write_text("top", encoding="utf-8")
            nested = root / "nested"
            nested.mkdir()
            (nested / "guide.markdown").write_text("nested", encoding="utf-8")
            (nested / "notes.txt").write_text("not Markdown", encoding="utf-8")

            with self.assertRaisesRegex(InputError, "pass --recursive"):
                expand_inputs([str(root)])

            files = expand_inputs([str(root)], recursive=True)

        self.assertEqual(
            files,
            [str(root / "nested" / "guide.markdown"), str(root / "top.md")],
        )

    def test_globs_exclusions_and_duplicate_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "keep.md").write_text("- [x] Done\n", encoding="utf-8")
            (root / "draft.md").write_text("- [ ] Draft\n", encoding="utf-8")

            files = expand_inputs(
                [str(root / "*.md"), str(root / "keep.md")],
                excludes=["draft.md"],
            )

        self.assertEqual(files, [str(root / "keep.md")])

    def test_excludes_nested_directories_during_recursive_scan(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "keep.md").write_text("keep", encoding="utf-8")
            vendor = root / "vendor"
            vendor.mkdir()
            (vendor / "third-party.md").write_text("skip", encoding="utf-8")

            files = expand_inputs([str(root)], recursive=True, excludes=["vendor/**"])

        self.assertEqual(files, [str(root / "keep.md")])

    def test_unmatched_glob_is_an_error(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(InputError, "no paths matched"):
                expand_inputs([str(Path(directory) / "*.md")])

    def test_empty_directory_is_an_error(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(InputError, "no Markdown files found"):
                expand_inputs([directory], recursive=True)

    def test_unicode_filename_and_symlink_are_supported_and_deduplicated(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            markdown_path = root / "進捗.md"
            markdown_path.write_text("- [x] Done\n", encoding="utf-8")
            symlink_path = root / "alias.md"
            try:
                symlink_path.symlink_to(markdown_path)
            except (NotImplementedError, OSError):
                self.skipTest("symbolic links are not available")

            files = expand_inputs([str(markdown_path), str(symlink_path)], recursive=True)

        self.assertEqual(files, [str(markdown_path)])


if __name__ == "__main__":
    unittest.main()
