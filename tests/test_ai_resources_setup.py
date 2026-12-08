"""Unit tests for the expanded ai-resources catalog, validator, and setup_project CLI."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
AI_RES = REPO_ROOT / "ai-resources"
SETUP_CLI = AI_RES / "scripts" / "setup_project.py"
VALIDATE_CLI = AI_RES / "scripts" / "validate.py"


class TestAiResourcesSetup(unittest.TestCase):
    def test_validate_script_passes(self):
        proc = subprocess.run(
            [sys.executable, str(VALIDATE_CLI)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)
        self.assertIn("0 error(s)", proc.stdout)

    def test_catalog_counts_and_windows_x64_target(self):
        resources = json.loads((AI_RES / "resources.json").read_text(encoding="utf-8"))
        installables = json.loads((AI_RES / "installables.json").read_text(encoding="utf-8"))
        profiles = json.loads((AI_RES / "profiles.json").read_text(encoding="utf-8"))

        self.assertGreaterEqual(len(resources), 350)
        self.assertGreaterEqual(len(installables["items"]), 100)
        self.assertGreaterEqual(len(profiles["profiles"]), 12)
        self.assertIn("Windows 11 x64", installables["platformTarget"])

        categories = {r["category_slug"] for r in resources}
        for required in (
            "mcp-servers",
            "agent-skills",
            "plugins-and-extensions",
            "rules-and-instructions",
            "ai-dev-utilities",
        ):
            self.assertIn(required, categories)

    def test_detects_windows_dotnet_and_emits_mcp_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            (proj / "MyWinApp.csproj").write_text(
                "<Project><PropertyGroup><UseWPF>true</UseWPF></PropertyGroup></Project>",
                encoding="utf-8",
            )
            proc = subprocess.run(
                [sys.executable, str(SETUP_CLI), "--project", str(proj), "--json"],
                capture_output=True,
                text=True,
                check=True,
            )
            data = json.loads(proc.stdout)
            self.assertIn("universal-core", data["profiles"])
            self.assertIn("windows-dotnet-winui", data["profiles"])
            ids = {it["id"] for it in data["recommended"]}
            self.assertIn("mcp-microsoft-learn", ids)
            self.assertIn("plugin-claude-csharp-lsp", ids)
            self.assertIn("ext-vscode-csharp-devkit", ids)
            self.assertIn("microsoft-learn", data["mcpJson"]["mcpServers"])

    def test_detects_web_typescript_and_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            (proj / "package.json").write_text(
                json.dumps({"dependencies": {"react": "^19.0.0", "prisma": "^6.0.0"}}),
                encoding="utf-8",
            )
            (proj / "tsconfig.json").write_text("{}", encoding="utf-8")
            (proj / "prisma").mkdir()
            (proj / "prisma" / "schema.prisma").write_text("datasource db {}", encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(SETUP_CLI), "--project", str(proj), "--emit-mcp-json"],
                capture_output=True,
                text=True,
                check=True,
            )
            cfg = json.loads(proc.stdout)
            self.assertIn("mcpServers", cfg)
            self.assertIn("playwright", cfg["mcpServers"])
            self.assertIn("prisma", cfg["mcpServers"])
            self.assertIn("context7", cfg["mcpServers"])

    def test_detects_godot_and_wow_addon(self):
        with tempfile.TemporaryDirectory() as tmp:
            godot_proj = Path(tmp) / "game"
            godot_proj.mkdir()
            (godot_proj / "project.godot").write_text("[application]\n", encoding="utf-8")
            p1 = subprocess.run(
                [sys.executable, str(SETUP_CLI), "--project", str(godot_proj), "--json"],
                capture_output=True,
                text=True,
                check=True,
            )
            d1 = json.loads(p1.stdout)
            self.assertIn("godot-gamedev", d1["profiles"])
            self.assertIn("godot", d1["mcpJson"]["mcpServers"])

            wow_proj = Path(tmp) / "addon"
            wow_proj.mkdir()
            (wow_proj / "MyAddon.toc").write_text("## Interface: 16001\n", encoding="utf-8")
            p2 = subprocess.run(
                [sys.executable, str(SETUP_CLI), "--project", str(wow_proj), "--json"],
                capture_output=True,
                text=True,
                check=True,
            )
            d2 = json.loads(p2.stdout)
            self.assertIn("wow-addons-lua", d2["profiles"])
            self.assertIn("ext-vscode-lua-ls", {it["id"] for it in d2["recommended"]})

    def test_explicit_stack_and_need_flags(self):
        proc = subprocess.run(
            [
                sys.executable,
                str(SETUP_CLI),
                "--stack",
                "rust-cpp-native",
                "--need",
                "security",
                "--no-core",
                "--json",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        data = json.loads(proc.stdout)
        self.assertEqual(data["profiles"], ["rust-cpp-native"])
        ids = {it["id"] for it in data["recommended"]}
        self.assertIn("plugin-claude-rust-analyzer-lsp", ids)
        self.assertIn("mcp-semgrep", ids)

    def test_vscode_mcp_json_uses_servers_key_and_ps1_guards_dry_run(self):
        proc = subprocess.run(
            [
                sys.executable,
                str(SETUP_CLI),
                "--stack",
                "windows-dotnet-winui",
                "--client",
                "vscode",
                "--emit-mcp-json",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        cfg = json.loads(proc.stdout)
        self.assertIn("servers", cfg)
        self.assertNotIn("mcpServers", cfg)
        self.assertIn("microsoft-learn", cfg["servers"])

        ps1 = (AI_RES / "scripts" / "Install-AiProjectStack.ps1").read_text(encoding="utf-8")
        self.assertIn("if ($Client -eq 'vscode') { 'servers' } else { 'mcpServers' }", ps1)
        self.assertIn("if (-not $Apply)", ps1)
        self.assertIn("[DRY-RUN] Would write MCP config", ps1)


if __name__ == "__main__":
    unittest.main()
