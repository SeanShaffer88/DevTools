"""Cross-platform contract tests tying the repo's machine-readable indexes to the files on disk.

These guard against documentation/manifest drift:
- toolkit.json helper paths vs the root *.ps1 files actually present
- VERSION vs toolkit.json version
- ai_tools/manifest.json and toolkit.json aiUtilities vs the dispatcher
  registry in ai_tools/__main__.py
- schemas/*.example.json parse, and carry a sibling schema's required fields
- docs/EXIT-CODES.md documents the Python exit-code convention

Standard library only; runs on any platform with Python 3.10+.
"""
import json
from pathlib import Path
import unittest

from ai_tools.__main__ import COMMANDS

ROOT = Path(__file__).resolve().parents[1]


def load_json(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


class ToolkitJsonContractTests(unittest.TestCase):
    def test_helper_paths_match_root_powershell_files(self):
        toolkit = load_json("toolkit.json")
        listed_root = set()
        listed_elsewhere = []
        for entry in toolkit["helpers"]:
            path = entry["path"]
            if "/" in path:
                listed_elsewhere.append(path)
            else:
                listed_root.add(path)
        # Non-root entries in helpers[] (none today) and in resourceUtilities[]
        # (e.g. resources/... and tools/lua-5.1.5/...) are explicit paths:
        # each must exist, but they are not part of the root-helper set.
        for entry in toolkit.get("resourceUtilities", []):
            listed_elsewhere.append(entry["path"])
        for relative in listed_elsewhere:
            self.assertTrue((ROOT / relative).is_file(), f"listed path missing on disk: {relative}")

        present_root = {path.name for path in ROOT.glob("*.ps1")}
        self.assertEqual(
            listed_root, present_root,
            "toolkit.json helpers[] drift vs root *.ps1: "
            f"listed-but-absent={sorted(listed_root - present_root)}, "
            f"present-but-unlisted={sorted(present_root - listed_root)}",
        )
        for name in listed_root:
            self.assertTrue((ROOT / name).is_file(), f"helper missing on disk: {name}")

    def test_version_file_matches_toolkit_version(self):
        toolkit = load_json("toolkit.json")
        version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        self.assertEqual(version, toolkit["version"])


class AiToolsManifestContractTests(unittest.TestCase):
    def test_manifest_matches_dispatcher_registry(self):
        manifest = load_json("ai_tools/manifest.json")
        tools = manifest["tools"]
        self.assertEqual([tool["command"] for tool in tools], list(COMMANDS))
        for tool in tools:
            command, module = tool["command"], COMMANDS[tool["command"]]
            self.assertEqual(tool["module"], f"ai_tools/{module}.py")
            self.assertTrue((ROOT / tool["module"]).is_file(), f"module missing: {tool['module']}")
            self.assertEqual(tool["guide"], f"ai_tools/tools/{command}/README.md")
            self.assertTrue((ROOT / tool["guide"]).is_file(), f"guide missing: {tool['guide']}")
        self.assertEqual(
            manifest["sharedContract"]["envelopeSchema"],
            "schemas/agent-tool-result-v1.schema.json",
        )
        self.assertTrue((ROOT / manifest["sharedContract"]["envelopeSchema"]).is_file())

    def test_toolkit_ai_utilities_match_dispatcher_registry(self):
        toolkit = load_json("toolkit.json")
        commands = toolkit["aiUtilities"]["commands"]
        self.assertEqual([entry["command"] for entry in commands], list(COMMANDS))
        manifest = load_json("ai_tools/manifest.json")
        manifest_by_command = {tool["command"]: tool for tool in manifest["tools"]}
        for entry in commands:
            command = entry["command"]
            self.assertEqual(entry["implementation"], manifest_by_command[command]["module"])
            self.assertTrue((ROOT / entry["implementation"]).is_file(),
                            f"implementation missing: {entry['implementation']}")
            self.assertEqual(entry["guide"], manifest_by_command[command]["guide"])
            self.assertTrue((ROOT / entry["guide"]).is_file(),
                            f"guide missing: {entry['guide']}")
        self.assertEqual(toolkit["aiUtilities"]["fixtureCoverage"], len(COMMANDS))


class SchemaExampleContractTests(unittest.TestCase):
    def test_examples_parse_and_carry_sibling_schema_required_fields(self):
        examples = sorted((ROOT / "schemas").glob("*.example.json"))
        self.assertTrue(examples, "no schema examples found")
        for example_path in examples:
            example = json.loads(example_path.read_text(encoding="utf-8"))
            self.assertIsInstance(example, dict, f"{example_path.name} is not a JSON object")
            schema_path = example_path.with_name(
                example_path.name.replace(".example.json", ".schema.json"))
            if schema_path.is_file():
                schema = json.loads(schema_path.read_text(encoding="utf-8"))
                for field in schema.get("required", []):
                    self.assertIn(field, example,
                                  f"{example_path.name} lacks field required by {schema_path.name}: {field}")


class ExitCodeDocContractTests(unittest.TestCase):
    def test_exit_codes_doc_covers_python_convention(self):
        text = (ROOT / "docs" / "EXIT-CODES.md").read_text(encoding="utf-8")
        self.assertIn("Python tools", text)
        self.assertIn("invalid input runtime or io error", text.lower().replace(",", ""))
        self.assertIn("124", text)
        self.assertIn("125", text)


if __name__ == "__main__":
    unittest.main()
