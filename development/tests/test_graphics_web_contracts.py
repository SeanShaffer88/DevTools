"""Original preflight tests; never launch Godot or Chrome."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
REPO = Path(__file__).resolve().parents[2]
PWSH = shutil.which('pwsh')
@unittest.skipUnless(os.name == 'nt' and PWSH, 'Windows PowerShell 7 contracts')
class GraphicalWebContracts(unittest.TestCase):
    def run_guard(self, name, root, extra, allow=True):
        command=[PWSH,'-NoProfile','-File',str(REPO/'development/samples'/name),'-WorkRoot',str(root),*extra]
        if allow: command.append('-AllowHostActions')
        return subprocess.run(command,capture_output=True,text=True,timeout=20)
    def test_existing_root_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary); sentinel=root/'result.json';sentinel.write_bytes(b'original bytes\n')
            for name, extra in [('Test-GraphicalGodot.ps1',['-GodotArchive',sys.executable]),('Test-LocalWeb.ps1',['-ChromePath',sys.executable,'-ResourceRoot',str(REPO)])]:
                result=self.run_guard(name,root,extra)
                self.assertNotEqual(0,result.returncode,result.stdout+result.stderr)
                self.assertEqual(b'original bytes\n',sentinel.read_bytes())
                self.assertEqual(['result.json'],[p.name for p in root.iterdir()])
    def test_acknowledgement_required_before_root_creation(self):
        with tempfile.TemporaryDirectory() as temporary:
            for index,(name,extra) in enumerate([('Test-GraphicalGodot.ps1',['-GodotArchive',sys.executable]),('Test-LocalWeb.ps1',['-ChromePath',sys.executable,'-ResourceRoot',str(REPO)])]):
                root=Path(temporary)/str(index)
                result=self.run_guard(name,root,extra,False)
                self.assertNotEqual(0,result.returncode,result.stdout+result.stderr)
                self.assertFalse(root.exists())
    def test_bad_engine_hash_and_wrong_browser_are_rejected_before_creation(self):
        with tempfile.TemporaryDirectory() as temporary:
            for index,(name,extra) in enumerate([('Test-GraphicalGodot.ps1',['-GodotArchive',sys.executable]),('Test-LocalWeb.ps1',['-ChromePath',sys.executable,'-ResourceRoot',str(REPO)])]):
                root=Path(temporary)/str(index)
                result=self.run_guard(name,root,extra)
                self.assertNotEqual(0,result.returncode,result.stdout+result.stderr)
                self.assertFalse(root.exists())
if __name__=='__main__': unittest.main()
