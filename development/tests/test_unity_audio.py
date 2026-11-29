"""Original runner boundaries. These tests do not play or capture any audio."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[2]
RUNNER = REPO / 'development/samples/Test-UnityAudio.ps1'
PWSH = shutil.which('pwsh')


@unittest.skipUnless(os.name == 'nt' and PWSH, 'Windows PowerShell 7 contract tests')
class RealtimeRunnerContracts(unittest.TestCase):
    def invoke(self, work, inputs, allowed=True):
        command = [PWSH, '-NoProfile', '-File', str(RUNNER), '-WorkRoot', str(work),
                   '-PackedResourcesPath', str(inputs), '-UnityPath', sys.executable,
                   '-PlatformExecutable', sys.executable, '-EndpointId', 'owned-fixture']
        if allowed:
            command.append('-AllowHostActions')
        return subprocess.run(command, capture_output=True, text=True, timeout=30)

    def test_existing_directory_is_never_overwritten(self):
        with tempfile.TemporaryDirectory(prefix='unity-audio-existing-') as temporary:
            root = Path(temporary)
            sentinel = root / 'result.json'
            sentinel.write_bytes(b'unrelated bytes\n')
            result = self.invoke(root, root / 'packages')
            self.assertEqual(result.returncode, 125, result.stdout + result.stderr)
            self.assertEqual(sentinel.read_bytes(), b'unrelated bytes\n')

    def test_inputs_and_work_must_not_overlap(self):
        with tempfile.TemporaryDirectory(prefix='unity-audio-overlap-') as temporary:
            root = Path(temporary)
            work = root / 'new'
            result = self.invoke(work, root)
            self.assertEqual(result.returncode, 125, result.stdout + result.stderr)
            self.assertFalse(work.exists())

    def test_host_action_acknowledgement_is_required(self):
        with tempfile.TemporaryDirectory(prefix='unity-audio-ack-') as temporary:
            root = Path(temporary)
            work = root / 'new'
            result = self.invoke(work, root / 'packages', False)
            self.assertEqual(result.returncode, 125, result.stdout + result.stderr)
            self.assertFalse(work.exists())

    def test_fresh_report_requires_boolean_success_and_nonce(self):
        with tempfile.TemporaryDirectory(prefix='unity-audio-report-') as temporary:
            root = Path(temporary)
            for index, data in enumerate((
                {'valid': True, 'status': 'passed', 'nonce': 'owned'},
                {'valid': False, 'status': 'passed', 'nonce': 'owned'},
                {'valid': 'false', 'status': 'passed', 'nonce': 'owned'},
                {'valid': True, 'status': 'passed', 'nonce': 'stale'},
            )):
                (root / f'{index}.json').write_text(json.dumps(data))
            script = root / 'test.ps1'
            script.write_text("""param($Runner,$Root)
$ErrorActionPreference='Stop'
$ast=[Management.Automation.Language.Parser]::ParseFile($Runner,[ref]$null,[ref]$null)
$f=$ast.Find({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq 'Read-NewReport'},$true)
Invoke-Expression $f.Extent.Text
for($i=0;$i -lt 4;$i++){$accepted=$false;try{$null=Read-NewReport "$Root/$i.json" 'owned';$accepted=$true}catch{};if($accepted -ne ($i -eq 0)){throw "Wrong report case $i"}}
""", encoding='utf-8')
            result = subprocess.run([PWSH, '-NoProfile', '-File', str(script), str(RUNNER), str(root)], capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
