"""Tests for shared agent reports and newly added cross-project tools."""
import contextlib
import io
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
import zipfile
from unittest.mock import patch

from ai_tools.__main__ import main as dispatcher_main
from ai_tools.agent_reports import normalize_report
from ai_tools.art_common import emit_result as art_emit_result
from ai_tools.common import stderr_error
from ai_tools.toolchain_lock import collect_snapshot, compare_snapshots, main as toolchain_main, pe_architecture
from ai_tools.userscript_metadata_checker import main as userscript_main
from ai_tools.wow_addon_packager import main as wow_packager_main

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "ai_tools"


def run_json(function, args):
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        code = function([str(item) for item in args])
    return code, json.loads(output.getvalue())


def make_pe(machine=0x8664, marker=b"original"):
    image = bytearray(0x88 + len(marker))
    image[:2] = b"MZ"
    struct.pack_into("<I", image, 0x3C, 0x80)
    image[0x80:0x84] = b"PE\0\0"
    struct.pack_into("<H", image, 0x84, machine)
    image[0x88:] = marker
    return bytes(image)


def make_wow_addon(root: Path, toc_loads: str = "main.lua\nmain.xml\n") -> Path:
    root.mkdir(parents=True)
    (root / "Fixture.toc").write_text(
        "## Interface: 110200\n## Title: Fixture\n" + toc_loads, encoding="utf-8")
    (root / "main.lua").write_text("local value = 1\n", encoding="utf-8")
    (root / "main.xml").write_text('<Ui><Script file="xml.lua"/></Ui>\n', encoding="utf-8")
    (root / "xml.lua").write_text("local xmlValue = 2\n", encoding="utf-8")
    (root / "art").mkdir()
    (root / "art" / "icon.tga").write_bytes(b"synthetic image data")
    (root / ".pkgmeta").write_text("externals: network-only\n", encoding="utf-8")
    (root / "README.md").write_text("not shipped by default\n", encoding="utf-8")
    return root


class AgentReportTests(unittest.TestCase):
    def test_dispatcher_json_alias_adds_standard_fields(self):
        fixture = FIXTURES / "scene-diff"
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = dispatcher_main([
                "scene-diff", str(fixture / "before.tscn"), str(fixture / "before.tscn"), "--json",
            ])
        report = json.loads(output.getvalue())
        self.assertEqual(code, 0)
        self.assertEqual(report["status"], "pass")
        self.assertTrue(report["summary"])
        self.assertEqual(report["issues"], [])

    def test_dispatcher_rejects_conflicting_json_and_text_modes(self):
        for arguments in (
            ["toolchain-lock", "--json", "--text", "--capture", "lock.json"],
            ["--json", "toolchain-lock", "--text", "--capture", "lock.json"],
        ):
            output = io.StringIO()
            with contextlib.redirect_stderr(output):
                code = dispatcher_main(arguments)
            report = json.loads(output.getvalue())
            self.assertEqual(code, 1)
            self.assertEqual(report["status"], "error")
            self.assertEqual(report["issues"][0]["rule"], "ExecutionError")

    def test_report_schema_and_example_are_valid_json_with_canonical_fields(self):
        schema = json.loads((ROOT / "schemas" / "agent-tool-result-v1.schema.json").read_text(encoding="utf-8"))
        example = json.loads((ROOT / "schemas" / "agent-tool-result-v1.example.json").read_text(encoding="utf-8"))
        self.assertEqual(schema["required"], ["schemaVersion", "tool", "status", "summary", "issues"])
        self.assertEqual(example["schemaVersion"], 1)
        for issue in example["issues"]:
            self.assertTrue({"file", "line", "rule", "severity", "message", "fix_hint"} <= set(issue))

    def test_art_common_json_emitter_uses_shared_agent_envelope(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = art_emit_result("AtlasBleedChecker", [{
                "code": "NeedsReview", "path": "atlas.png", "line": 7, "severity": "warning",
                "message": "Review the tile gutter.", "fix_hint": "Add the required edge padding.",
            }], text=False, atlas="atlas.png")
        report = json.loads(output.getvalue())
        self.assertEqual(code, 0)
        self.assertEqual(report["status"], "issues")
        self.assertTrue(report["summary"])
        self.assertEqual(report["issues"][0]["file"], "atlas.png")
        self.assertEqual(report["issues"][0]["line"], 7)
        self.assertEqual(report["issues"][0]["rule"], "NeedsReview")
        self.assertEqual(report["issues"][0]["fix_hint"], "Add the required edge padding.")
        self.assertEqual(report["atlas"], "atlas.png")

    def test_legacy_stderr_error_uses_structured_error_envelope(self):
        output = io.StringIO()
        with contextlib.redirect_stderr(output):
            code = stderr_error("bounded failure")
        report = json.loads(output.getvalue())
        self.assertEqual(code, 125)
        self.assertEqual(report["status"], "error")
        self.assertEqual(report["summary"], "bounded failure")
        self.assertEqual(report["issues"][0]["severity"], "error")

    def test_failure_and_timeout_statuses_override_inconsistent_legacy_fields(self):
        failure = normalize_report({
            "schemaVersion": 1,
            "tool": "Fixture",
            "status": "pass",
            "summary": "Legacy pass summary",
            "valid": False,
            "findings": [{"code": "Advisory", "severity": "warning", "message": "Review this."}],
        })
        timeout = normalize_report({
            "schemaVersion": 1,
            "tool": "Fixture",
            "status": "pass",
            "timedOut": True,
            "findings": [{"code": "PartialOutput", "severity": "warning", "message": "Partial output."}],
        })
        self.assertEqual(failure["status"], "fail")
        self.assertTrue(any(issue["severity"] == "error" for issue in failure["issues"]))
        self.assertEqual(failure["summaryDetails"], "Legacy pass summary")
        self.assertEqual(timeout["status"], "unknown")
        self.assertIn("CommandTimeout", {issue["rule"] for issue in timeout["issues"]})


class UserscriptMetadataTests(unittest.TestCase):
    def test_valid_userscript_emits_clean_agent_report(self):
        fixture = FIXTURES / "userscript-metadata-checker" / "safe.user.js"
        code, report = run_json(userscript_main, [fixture, "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(report["status"], "pass")
        self.assertTrue(report["valid"])
        self.assertEqual(report["issues"], [])
        self.assertEqual(report["filesChecked"], 1)

    def test_privilege_and_dom_warnings_are_line_numbered(self):
        fixture = FIXTURES / "userscript-metadata-checker" / "review.user.js"
        code, report = run_json(userscript_main, [fixture])
        self.assertEqual(code, 0)
        self.assertEqual(report["status"], "issues")
        codes = {item["code"] for item in report["findings"]}
        self.assertTrue({"BroadMatchPattern", "BroadConnectGrant", "InsecureRemoteRequire", "UnsafeHtmlSink"} <= codes)
        self.assertTrue(all(item["line"] for item in report["issues"]))
        self.assertTrue(all("fix_hint" in item for item in report["issues"]))

    def test_missing_required_metadata_is_a_finding_not_a_runtime_error(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "bad.user.js"
            target.write_text("// ==UserScript==\n// @name Bad\n// ==/UserScript==\n", encoding="utf-8")
            code, report = run_json(userscript_main, [target])
        self.assertEqual(code, 2)
        self.assertEqual(report["status"], "fail")
        self.assertIn("MissingRequiredMetadata", {item["rule"] for item in report["issues"]})

    def test_non_userscript_input_is_structured_runtime_error(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "ordinary.js"
            target.write_text("// no metadata\n", encoding="utf-8")
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors):
                code = userscript_main([str(target)])
        report = json.loads(errors.getvalue())
        self.assertEqual(code, 1)
        self.assertEqual(report["status"], "error")


class WowAddonPackagerTests(unittest.TestCase):
    def test_plan_is_read_only_then_apply_builds_only_allowlisted_zip(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            addon = make_wow_addon(base / "source")
            output_dir = base / "packages"
            output_dir.mkdir()
            output = output_dir / "Fixture.zip"
            arguments = [addon, "--interface", "110200", "--toc", "Fixture.toc",
                         "--include", "art/icon.tga", "--output", output]
            code, plan = run_json(wow_packager_main, arguments)
            self.assertEqual(code, 0)
            self.assertEqual(plan["status"], "pass")
            self.assertFalse(plan["archiveWritten"])
            self.assertFalse(output.exists())
            self.assertEqual({item["path"] for item in plan["files"]}, {
                "Fixture.toc", "main.lua", "main.xml", "xml.lua", "art/icon.tga",
            })

            code, report = run_json(wow_packager_main, [*arguments, "--apply"])
            self.assertEqual(code, 0)
            self.assertTrue(report["archiveWritten"])
            self.assertEqual(len(report["archiveSha256"]), 64)
            with zipfile.ZipFile(output) as archive:
                self.assertEqual(set(archive.namelist()), {
                    "Fixture/Fixture.toc", "Fixture/main.lua", "Fixture/main.xml",
                    "Fixture/xml.lua", "Fixture/art/icon.tga",
                })
                self.assertEqual(archive.read("Fixture/art/icon.tga"), b"synthetic image data")
                self.assertNotIn("Fixture/.pkgmeta", archive.namelist())
                self.assertNotIn("Fixture/README.md", archive.namelist())

    def test_toc_errors_block_package_and_traversal_include_is_runtime_error(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            addon = make_wow_addon(base / "source", "../outside.lua\n")
            output_dir = base / "packages"
            output_dir.mkdir()
            output = output_dir / "Fixture.zip"
            code, report = run_json(wow_packager_main, [addon, "--interface", "110200", "--output", output])
            self.assertEqual(code, 2)
            self.assertEqual(report["status"], "fail")
            self.assertFalse(output.exists())
            self.assertIn("UnsafeLoadPath", {item["rule"] for item in report["issues"]})

            safe_addon = make_wow_addon(base / "safe")
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors):
                code = wow_packager_main([
                    str(safe_addon), "--interface", "110200", "--include", "../private.txt", "--output", str(output),
                ])
            self.assertEqual(code, 1)
            self.assertEqual(json.loads(errors.getvalue())["status"], "error")
            self.assertFalse(output.exists())

    def test_toc_and_xml_dependency_symlinks_are_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            addon = make_wow_addon(base / "source")
            try:
                (addon / "Alias.toc").symlink_to(addon / "Fixture.toc")
                (addon / "alias.lua").symlink_to(addon / "xml.lua")
            except OSError as exc:
                self.skipTest(f"symlinks are unavailable: {exc}")
            output_dir = base / "packages"
            output_dir.mkdir()
            output = output_dir / "Alias.zip"
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors):
                code = wow_packager_main([
                    str(addon), "--interface", "110200", "--toc", "Fixture.toc",
                    "--include", "alias.lua", "--output", str(output),
                ])
            self.assertEqual(code, 1)
            self.assertEqual(json.loads(errors.getvalue())["status"], "error")
            self.assertFalse(output.exists())

            (addon / "main.xml").write_text('<Ui><Script file="alias.lua"/></Ui>\n', encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()):
                code = wow_packager_main([
                    str(addon), "--interface", "110200", "--toc", "Fixture.toc", "--output", str(output),
                ])
            self.assertEqual(code, 1)
            self.assertFalse(output.exists())

            output = output_dir / "SelectedAlias.zip"
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors):
                code = wow_packager_main([
                    str(addon), "--interface", "110200", "--toc", "Alias.toc", "--output", str(output),
                ])
            self.assertEqual(code, 1)
            self.assertEqual(json.loads(errors.getvalue())["status"], "error")
            self.assertFalse(output.exists())

    def test_package_refuses_existing_outputs_and_writes_inside_source(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            addon = make_wow_addon(base / "source")
            output_dir = base / "packages"
            output_dir.mkdir()
            existing = output_dir / "Fixture.zip"
            existing.write_bytes(b"keep existing")
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors):
                code = wow_packager_main([
                    str(addon), "--interface", "110200", "--output", str(existing), "--apply",
                ])
            self.assertEqual(code, 1)
            self.assertEqual(existing.read_bytes(), b"keep existing")

            errors = io.StringIO()
            with contextlib.redirect_stderr(errors):
                code = wow_packager_main([
                    str(addon), "--interface", "110200", "--output", str(addon / "Fixture.zip"),
                ])
            self.assertEqual(code, 1)
            self.assertFalse((addon / "Fixture.zip").exists())


class ToolchainLockTests(unittest.TestCase):
    def test_pe_architecture_is_parsed_without_loading_binary(self):
        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / "sample.exe"
            image.write_bytes(make_pe(0x014C))
            self.assertEqual(pe_architecture(image), {"isPe": True, "architecture": "x86", "machine": "I386"})

    def test_capture_and_compare_detect_executable_hash_drift(self):
        with tempfile.TemporaryDirectory() as directory:
            bindir = Path(directory) / "bin"
            bindir.mkdir()
            executable = bindir / ("probe.exe" if os.name == "nt" else "probe")
            executable.write_bytes(make_pe())
            executable.chmod(0o755)
            tool_name = executable.name
            with patch.dict(os.environ, {"PATH": str(bindir)}):
                baseline = collect_snapshot([("probe", tool_name)])
                self.assertEqual(baseline["tools"][0]["architecture"], "x64")
                executable.write_bytes(make_pe(marker=b"changed"))
                current = collect_snapshot([("probe", tool_name)])
            findings = compare_snapshots(baseline, current)
            self.assertIn("ToolchainDrift", {item["code"] for item in findings})

    def test_capture_creates_a_new_lock_and_compare_returns_zero(self):
        with tempfile.TemporaryDirectory() as directory:
            bindir = Path(directory) / "bin"
            bindir.mkdir()
            executable = bindir / ("probe.exe" if os.name == "nt" else "probe")
            executable.write_bytes(make_pe())
            executable.chmod(0o755)
            lock = Path(directory) / "toolchain.json"
            tool = f"probe={executable.name}"
            with patch.dict(os.environ, {"PATH": str(bindir)}):
                code, report = run_json(toolchain_main, ["--capture", lock, "--tool", tool, "--json"])
                self.assertEqual(code, 0)
                self.assertTrue(lock.is_file())
                self.assertEqual(report["status"], "pass")
                code, compared = run_json(toolchain_main, ["--compare", lock, "--json"])
            self.assertEqual(code, 0)
            self.assertTrue(compared["valid"])
            self.assertEqual(compared["issues"], [])

    def test_capture_refuses_to_overwrite_lock(self):
        with tempfile.TemporaryDirectory() as directory:
            lock = Path(directory) / "existing.json"
            lock.write_text("{}", encoding="utf-8")
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors):
                code = toolchain_main(["--capture", str(lock), "--tool", "missing=not-a-real-command"])
            report = json.loads(errors.getvalue())
            self.assertEqual(lock.read_text(encoding="utf-8"), "{}")
        self.assertEqual(code, 1)
        self.assertEqual(report["status"], "error")

    def test_text_mode_is_human_readable_for_capture_and_compare(self):
        with tempfile.TemporaryDirectory() as directory:
            bindir = Path(directory) / "bin"
            bindir.mkdir()
            executable = bindir / ("probe.exe" if os.name == "nt" else "probe")
            executable.write_bytes(make_pe())
            executable.chmod(0o755)
            lock = Path(directory) / "toolchain.json"
            with patch.dict(os.environ, {"PATH": str(bindir)}):
                captured = io.StringIO()
                with contextlib.redirect_stdout(captured):
                    code = toolchain_main(["--capture", str(lock), "--tool", f"probe={executable.name}", "--text"])
                self.assertEqual(code, 0)
                self.assertIn("Toolchain lock captured.", captured.getvalue())
                self.assertFalse(captured.getvalue().lstrip().startswith("{"))
                compared = io.StringIO()
                with contextlib.redirect_stdout(compared):
                    code = toolchain_main(["--compare", str(lock), "--text"])
            self.assertEqual(code, 0)
            self.assertIn("completed with no reported issues", compared.getvalue())
            self.assertFalse(compared.getvalue().lstrip().startswith("{"))

    def test_malformed_path_entries_return_structured_error(self):
        with tempfile.TemporaryDirectory() as directory:
            lock = Path(directory) / "malformed.json"
            lock.write_text(json.dumps({
                "schemaVersion": 1,
                "kind": "DevTools.ToolchainLock",
                "pathEntries": ["not-an-entry"],
                "tools": [{"name": "probe", "command": "probe"}],
            }), encoding="utf-8")
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors):
                code = toolchain_main(["--compare", str(lock)])
        report = json.loads(errors.getvalue())
        self.assertEqual(code, 1)
        self.assertEqual(report["status"], "error")
        self.assertIn("malformed PATH entry", report["summary"])


if __name__ == "__main__":
    unittest.main()
