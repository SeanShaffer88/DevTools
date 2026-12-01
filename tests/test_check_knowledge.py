"""Regression tests for repository manifest and Markdown-link auditing."""
import json
from pathlib import Path
import tempfile
import unittest

from tests.check_knowledge import check_links, check_manifest


class KnowledgeCheckTests(unittest.TestCase):
    def test_domain_manifest_checks_references_and_rejects_escape(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            domain = root / "sample"
            domain.mkdir()
            (domain / "present.md").write_text("# Present\n", encoding="utf-8")
            (root / "outside.md").write_text("# Outside\n", encoding="utf-8")
            manifest = domain / "manifest.json"
            manifest.write_text(json.dumps({
                "files": [
                    {"path": "present.md"},
                    {"path": "missing.md"},
                    {"path": "../outside.md"},
                ],
                "startHere": ["present.md"],
            }), encoding="utf-8")

            problems = []
            check_manifest(root, manifest, problems)

            self.assertEqual(len(problems), 2)
            self.assertTrue(any("lists missing file: missing.md" in problem for problem in problems))
            self.assertTrue(any("unsafe path: ../outside.md" in problem for problem in problems))

    def test_root_manifest_checks_domain_entry_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            domain = root / "sample"
            domain.mkdir()
            (domain / "manifest.json").write_text("{}", encoding="utf-8")
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps({
                "files": [
                    {"path": "development/acquisitions/payloads/snapshot.zip"},
                    {"path": "development/acquisitions/payloads/../README.md"},
                ],
                "startHere": ["sample/manifest.json"],
                "domains": [{
                    "folder": "sample/",
                    "manifest": "sample/manifest.json",
                    "bundle": "sample/missing-bundle.md",
                }],
            }), encoding="utf-8")

            problems = []
            check_manifest(root, manifest, problems)

            self.assertEqual(len(problems), 2)
            self.assertTrue(any(
                "lists missing bundle: sample/missing-bundle.md" in problem for problem in problems
            ))
            self.assertTrue(any(
                "unsafe path: development/acquisitions/payloads/../README.md" in problem
                for problem in problems
            ))

    def test_markdown_checker_ignores_code_and_external_links(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            doc = root / "README.md"
            (root / "present.md").write_text("# Present\n", encoding="utf-8")
            doc.write_text(
                "[present](present.md) [external](https://example.com) "
                "[missing](missing.md)\n\n````\n[ignored](code-only.md)\n````\n",
                encoding="utf-8",
            )

            problems = []
            check_links(root, doc, problems)

            self.assertEqual(problems, ["README.md: broken link -> missing.md"])


if __name__ == "__main__":
    unittest.main()
