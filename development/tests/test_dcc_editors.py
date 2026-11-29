"""Original editor-runner contract tests; no editors or native plugins executed."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[2]
RUNNER = REPO / "development/samples/Test-DccEditors.ps1"
PWSH = shutil.which("pwsh")


@unittest.skipUnless(os.name == "nt" and PWSH, "Windows PowerShell 7 contract tests")
class EditorRunnerContracts(unittest.TestCase):
    def test_report_rejects_stale_failed_missing_and_duplicate_assertions(self):
        with tempfile.TemporaryDirectory(prefix="dcc-report-") as temporary:
            root = Path(temporary)
            cases = [
                ({"valid": True, "status": "passed", "nonce": "owned", "checks": ["required"]}, True),
                ({"valid": True, "status": "passed", "nonce": "stale", "checks": ["required"]}, False),
                ({"valid": True, "status": "passed", "nonce": "owned", "checks": [{"name": "required", "passed": False}]}, False),
                ({"valid": True, "status": "passed", "nonce": "owned", "checks": ["other"]}, False),
                ({"valid": True, "status": "passed", "nonce": "owned", "checks": ["required", "required"]}, False),
            ]
            for index, (report, _) in enumerate(cases):
                (root / f"{index}.json").write_text(json.dumps(report), encoding="utf-8")
            script = root / "validate.ps1"
            script.write_text("""param($Runner,$Root)
$ErrorActionPreference='Stop'
$ast=[Management.Automation.Language.Parser]::ParseFile($Runner,[ref]$null,[ref]$null)
$function=$ast.Find({param($node) $node -is [Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -eq 'Read-GateReport'},$true)
Invoke-Expression $function.Extent.Text
$expected=@($true,$false,$false,$false,$false)
for($i=0;$i -lt 5;$i++) {
 $passed=$false
 try { $null=Read-GateReport "$Root/$i.json" 'owned' @('required');$passed=$true } catch {}
 if($passed -ne $expected[$i]) { throw "Report case $i accepted incorrectly" }
}
""", encoding="utf-8")
            result = subprocess.run([PWSH, "-NoProfile", "-File", str(script), str(RUNNER), str(root)], capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_existing_root_is_rejected_without_overwriting(self):
        with tempfile.TemporaryDirectory(prefix="dcc-owned-") as temporary:
            root = Path(temporary)
            (root / "logs").mkdir()
            sentinel = root / "result.json"
            sentinel.write_bytes(b"unrelated existing bytes\n")
            result = subprocess.run([PWSH, "-NoProfile", "-File", str(RUNNER), "-WorkRoot", str(root), "-PackedResourcesPath", str(root / "packages"), "-BlenderPath", sys.executable, "-AllowHostActions"], capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 125, result.stdout + result.stderr)
            self.assertEqual(sentinel.read_bytes(), b"unrelated existing bytes\n")

    def test_package_overlap_rejected_before_creation(self):
        with tempfile.TemporaryDirectory(prefix="dcc-overlap-") as temporary:
            package = Path(temporary)
            work = package / "owned"
            result = subprocess.run([PWSH, "-NoProfile", "-File", str(RUNNER), "-WorkRoot", str(work), "-PackedResourcesPath", str(package), "-BlenderPath", sys.executable, "-AllowHostActions"], capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 125, result.stdout + result.stderr)
            self.assertFalse(work.exists())


if __name__ == "__main__":
    unittest.main()
