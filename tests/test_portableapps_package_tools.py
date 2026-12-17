"""Regression tests for PortableApps package validation and scaffolding."""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CHECKER = ROOT / "portableapps" / "tools" / "check-package.py"
SHELL_SCAFFOLDER = ROOT / "portableapps" / "tools" / "new-package.sh"
POWERSHELL_SCAFFOLDER = ROOT / "portableapps" / "tools" / "new-package.ps1"


def make_package(parent, *, appid="DemoPortable", start="DemoPortable.exe", with_launcher=True):
    package = parent / "DemoPortable"
    appinfo = package / "App" / "AppInfo"
    launcher_dir = appinfo / "Launcher"
    app = package / "App" / "Demo"
    data = package / "Data"
    source = package / "Other" / "Source"
    app.mkdir(parents=True)
    data.mkdir()
    source.mkdir(parents=True)
    appinfo.mkdir(parents=True, exist_ok=True)
    launcher_dir.mkdir(parents=True, exist_ok=True)
    (package / "help.html").write_text("<!doctype html><title>Demo</title>\n", encoding="utf-8")
    (package / "Other" / "Source" / "Readme.txt").write_text("Source notes\n", encoding="utf-8")
    (appinfo / "appicon.ico").write_bytes(b"fixture")
    (appinfo / "appicon_32.png").write_bytes(b"fixture")
    (package / start).parent.mkdir(parents=True, exist_ok=True)
    (package / start).write_bytes(b"fixture launcher")
    (app / "demo.exe").write_bytes(b"fixture app")
    (app / "demo64.exe").write_bytes(b"fixture app x64")
    (appinfo / "appinfo.ini").write_text(
        "[Format]\n"
        "Type=PortableApps.comFormat\n"
        "Version=3.9\n"
        "\n[Details]\n"
        "Name=Demo Portable\n"
        f"AppID={appid}\n"
        "Publisher=Example Publisher\n"
        "Homepage=https://example.org/\n"
        "Category=Utilities\n"
        "Description=Test fixture.\n"
        "Language=English\n"
        "\n[License]\n"
        "Shareable=true\n"
        "OpenSource=true\n"
        "Freeware=true\n"
        "CommercialUse=false\n"
        "\n[Version]\n"
        "PackageVersion=1.2.3.4\n"
        "DisplayVersion=1.2.3\n"
        "\n[Control]\n"
        "Icons=1\n"
        f"Start={start}\n",
        encoding="utf-8",
    )
    if with_launcher:
        (launcher_dir / f"{appid}.ini").write_text(
            "[Launch]\n"
            "ProgramExecutable=Demo\\demo.exe\n"
            'CommandLineArguments=-d "%PAL:DataDir%\\settings"\n'
            "ProgramExecutable64=Demo\\demo64.exe\n"
            "WaitForEXE1=helper.exe\n"
            "RunAsAdmin7=none\n"
            "\n[Activate]\n"
            "Registry=true\n"
            "\n[FileWrite1]\n"
            "Type=INI\n"
            "File=%PAL:DataDir%\\settings\\app.ini\n"
            "Section=General\n"
            "Key=DataDir\n"
            "Value=%PAL:DataDir%\n",
            encoding="utf-8",
        )
    return package


class PortableAppsCheckerTests(unittest.TestCase):
    def check(self, package, *extra):
        return subprocess.run(
            [sys.executable, str(CHECKER), *extra, str(package)],
            text=True,
            capture_output=True,
            check=False,
        )

    def test_pal_schema_accepts_percent_tokens_and_documented_keys(self):
        with tempfile.TemporaryDirectory() as temp:
            package = make_package(Path(temp))
            result = self.check(package)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("ProgramExecutable", result.stdout)
        self.assertIn("RESULT: PASS", result.stdout)

    def test_unknown_launcher_key_fails_instead_of_silently_passes(self):
        with tempfile.TemporaryDirectory() as temp:
            package = make_package(Path(temp))
            ini = package / "App" / "AppInfo" / "Launcher" / "DemoPortable.ini"
            ini.write_text(ini.read_text(encoding="utf-8") + "AdditionalParameters=not-a-launch-key\n", encoding="utf-8")
            result = self.check(package)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("AdditionalParameters", result.stdout)

    def test_program_executable_cannot_escape_app_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            package = make_package(Path(temp))
            ini = package / "App" / "AppInfo" / "Launcher" / "DemoPortable.ini"
            content = ini.read_text(encoding="utf-8").replace(
                "ProgramExecutable=Demo\\demo.exe",
                "ProgramExecutable=..\\..\\outside.exe",
            )
            ini.write_text(content, encoding="utf-8")
            result = self.check(package)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ProgramExecutable must be a safe relative path", result.stdout)

    def test_installer_cleanup_sections_download_hash_and_extract_pairs(self):
        with tempfile.TemporaryDirectory() as temp:
            package = make_package(Path(temp))
            installer = package / "App" / "AppInfo" / "installer.ini"
            installer.write_text(
                "[Languages]\n"
                "ENGLISH=true\n"
                "\n[DirectoriesToPreserve]\n"
                "PreserveDirectory1=App\\Demo\\plugins\n"
                "\n[FilesToPreserve]\n"
                "PreserveFile1=Data\\settings.ini\n"
                "\n[DirectoriesToRemove]\n"
                "RemoveDirectory1=App\\Demo\\obsolete\n"
                "\n[FilesToRemove]\n"
                "RemoveFile1=App\\Demo\\*.pdb\n"
                "\n[DownloadFiles]\n"
                "DownloadURL=https://example.org/demo.zip\n"
                f"DownloadSHA256={'a' * 64}\n"
                "AdvancedExtract1To=App\\Demo\n"
                "AdvancedExtract1Filter=**\n"
                "DoubleExtractFilename=inner.zip\n"
                "DoubleExtract1To=App\\Demo\n"
                "DoubleExtract1Filter=**\n",
                encoding="utf-8",
            )
            result = self.check(package)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_numbered_installer_lists_must_be_complete_and_sequential(self):
        with tempfile.TemporaryDirectory() as temp:
            package = make_package(Path(temp))
            installer = package / "App" / "AppInfo" / "installer.ini"
            installer.write_text(
                "[OptionalComponents]\n"
                "OptionalComponents=true\n"
                "OptionalDirectory1=App\\Demo\\locale\n"
                "OptionalDirectory3=App\\Demo\\plugins\n",
                encoding="utf-8",
            )
            result = self.check(package)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("OptionalDirectory entries must be consecutive", result.stdout)

    def test_missing_download_hash_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            package = make_package(Path(temp))
            installer = package / "App" / "AppInfo" / "installer.ini"
            installer.write_text(
                "[DownloadFiles]\nDownloadURL=https://example.org/demo.zip\n",
                encoding="utf-8",
            )
            result = self.check(package)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("requires a 64-character DownloadSHA256", result.stdout)

    def test_installer_destination_cannot_escape_package(self):
        with tempfile.TemporaryDirectory() as temp:
            package = make_package(Path(temp))
            installer = package / "App" / "AppInfo" / "installer.ini"
            installer.write_text(
                "[DownloadFiles]\nDownloadTo=..\\..\\outside\\payload.zip\n",
                encoding="utf-8",
            )
            result = self.check(package)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("must be a safe relative path", result.stdout)

    def test_download_requires_https_and_a_hex_sha256(self):
        with tempfile.TemporaryDirectory() as temp:
            package = make_package(Path(temp))
            installer = package / "App" / "AppInfo" / "installer.ini"
            installer.write_text(
                "[DownloadFiles]\n"
                "DownloadURL=http://example.org/demo.zip\n"
                "DownloadSHA256=not-a-hash\n",
                encoding="utf-8",
            )
            result = self.check(package)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DownloadURL must be an HTTPS URL", result.stdout)
        self.assertIn("DownloadSHA256 must be a 64-character SHA-256", result.stdout)

    def test_download_destination_rejects_windows_alternate_streams(self):
        with tempfile.TemporaryDirectory() as temp:
            package = make_package(Path(temp))
            installer = package / "App" / "AppInfo" / "installer.ini"
            installer.write_text(
                "[DownloadFiles]\n"
                "DownloadTo=App\\Demo:payload.exe\n",
                encoding="utf-8",
            )
            result = self.check(package)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DownloadTo must be a safe relative path", result.stdout)

    def test_custom_launcher_accepts_publisher_suffix_without_claiming_pal_validation(self):
        with tempfile.TemporaryDirectory() as temp:
            package = make_package(
                Path(temp),
                appid="DemoPortable-example.org",
                start="DemoPortable.exe",
                with_launcher=False,
            )
            result = self.check(package, "--launcher-mode", "custom")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("PAL INI and launcher runtime behavior are not validated", result.stdout)

    def test_custom_launcher_start_cannot_escape_package(self):
        with tempfile.TemporaryDirectory() as temp:
            package = make_package(
                Path(temp),
                appid="DemoPortable-example.org",
                with_launcher=False,
            )
            appinfo = package / "App" / "AppInfo" / "appinfo.ini"
            appinfo.write_text(
                appinfo.read_text(encoding="utf-8").replace(
                    "Start=DemoPortable.exe\n",
                    "Start=..\\outside.exe\n",
                ),
                encoding="utf-8",
            )
            result = self.check(package, "--launcher-mode", "custom")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("[Control] Start must be a safe relative path", result.stdout)

    def test_duplicate_ini_keys_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            package = make_package(Path(temp))
            ini = package / "App" / "AppInfo" / "Launcher" / "DemoPortable.ini"
            ini.write_text(
                ini.read_text(encoding="utf-8").replace(
                    "WaitForEXE1=helper.exe\n",
                    "WaitForEXE1=helper.exe\nWaitForEXE1=again.exe\n",
                ),
                encoding="utf-8",
            )
            result = self.check(package)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("does not parse", result.stdout)


class PortableAppsScaffolderTests(unittest.TestCase):
    def test_bash_scaffolder_handles_dash_destination_and_refuses_existing_tree(self):
        bash = shutil.which("bash")
        if not bash:
            self.skipTest("bash is not installed")
        with tempfile.TemporaryDirectory() as temp:
            destination = Path(temp) / "-packages"
            result = subprocess.run(
                [bash, str(SHELL_SCAFFOLDER), "Demo", "-packages"],
                cwd=temp,
                text=True,
                capture_output=True,
                check=False,
            )
            package = destination / "DemoPortable"
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue((package / "App" / "Demo").is_dir())
            self.assertTrue((package / "App" / "AppInfo" / "Launcher" / "DemoPortable.ini").is_file())
            validation = subprocess.run(
                [sys.executable, str(CHECKER), str(package)],
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(validation.returncode, 0, validation.stdout + validation.stderr)
            sentinel = package / "keep.txt"
            sentinel.write_text("keep", encoding="utf-8")
            retry = subprocess.run(
                [bash, str(SHELL_SCAFFOLDER), "Demo", "-packages"],
                cwd=temp,
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertNotEqual(retry.returncode, 0)
            self.assertEqual(sentinel.read_text(encoding="utf-8"), "keep")

    def test_powershell_scaffolder_is_literal_and_non_overwriting(self):
        pwsh = shutil.which("pwsh")
        if not pwsh:
            self.skipTest("PowerShell 7 is not installed")
        with tempfile.TemporaryDirectory() as temp:
            destination = Path(temp) / "packages[one]"
            result = subprocess.run(
                [pwsh, "-NoProfile", "-File", str(POWERSHELL_SCAFFOLDER), "Demo", str(destination)],
                text=True,
                capture_output=True,
                check=False,
            )
            package = destination / "DemoPortable"
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue((package / "App" / "Demo").is_dir())
            self.assertTrue((package / "App" / "AppInfo" / "Launcher" / "DemoPortable.ini").is_file())
            validation = subprocess.run(
                [sys.executable, str(CHECKER), str(package)],
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(validation.returncode, 0, validation.stdout + validation.stderr)
            sentinel = package / "keep.txt"
            sentinel.write_text("keep", encoding="utf-8")
            retry = subprocess.run(
                [pwsh, "-NoProfile", "-File", str(POWERSHELL_SCAFFOLDER), "Demo", str(destination)],
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertNotEqual(retry.returncode, 0)
            self.assertEqual(sentinel.read_text(encoding="utf-8"), "keep")


if __name__ == "__main__":
    unittest.main()
