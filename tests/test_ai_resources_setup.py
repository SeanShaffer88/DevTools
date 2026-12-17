"""Unit tests for the expanded ai-resources catalog, validator, and setup_project CLI."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
AI_RES = REPO_ROOT / "ai-resources"
SETUP_CLI = AI_RES / "scripts" / "setup_project.py"
VALIDATE_CLI = AI_RES / "scripts" / "validate.py"
COPY_CLI = AI_RES / "scripts" / "copy_local_resources.py"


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

    def test_first_party_resources_are_catalogued_and_in_profiles(self):
        installables = json.loads((AI_RES / "installables.json").read_text(encoding="utf-8"))["items"]
        profiles = json.loads((AI_RES / "profiles.json").read_text(encoding="utf-8"))["profiles"]
        by_id = {item["id"]: item for item in installables}
        profile_refs = {
            ref
            for profile in profiles
            for bucket in ("mcps", "skills", "plugins", "extensions", "rules", "utilities")
            for ref in profile.get(bucket, [])
        }

        self.assertIn("mcp-devtools-local", by_id)
        self.assertIn("mcp-devtools-local", profile_refs)

        for skill_id in (
            "skill-local-windows-x64-desktop",
            "skill-local-godot-gamedev",
            "skill-local-kotlin-cpp-gamedev",
            "skill-local-wow-addon-lua",
            "skill-local-portableapps-packaging",
            "skill-local-windows-security-reversing",
        ):
            item = by_id[skill_id]
            self.assertIn(skill_id, profile_refs)
            self.assertTrue((REPO_ROOT / item["install"]["source_path"]).is_file())

        for rule_id in (
            "rule-local-godot-gamedev",
            "rule-local-wow-addons-lua",
            "rule-local-rust-cpp-x64",
            "rule-local-python-backend",
            "rule-local-database-devops",
            "rule-local-windows-x64",
        ):
            item = by_id[rule_id]
            self.assertIn(rule_id, profile_refs)
            self.assertTrue((REPO_ROOT / item["install"]["source_path"]).is_file())

    def test_curated_game_art_resources_are_scoped(self):
        resources = json.loads((AI_RES / "resources.json").read_text(encoding="utf-8"))
        installables = json.loads((AI_RES / "installables.json").read_text(encoding="utf-8"))["items"]
        profiles = json.loads((AI_RES / "profiles.json").read_text(encoding="utf-8"))["profiles"]
        resource_urls = {entry["url"] for entry in resources}
        by_id = {entry["id"]: entry for entry in installables}
        godot = next(profile for profile in profiles if profile["id"] == "godot-gamedev")

        self.assertIn("https://github.com/gokayfem/shader-skills", resource_urls)
        self.assertIn("https://github.com/loktar00/sprite-stack-animation", resource_urls)
        self.assertNotIn("https://github.com/mixel-games/mixel-desktop", resource_urls)
        self.assertNotIn("https://github.com/jtydhr88/ComfyUI-UnlimitedSVG", resource_urls)
        self.assertIn("skill-vex-vector-art", by_id)
        self.assertIn("skill-vex-vector-art", godot["skills"])
        self.assertIn("skill-shader-art-coding", by_id)
        self.assertNotIn("skill-shader-art-coding", godot["skills"])

        godot_plan = subprocess.run(
            [sys.executable, str(SETUP_CLI), "--stack", "godot-gamedev", "--json"],
            capture_output=True,
            text=True,
            check=True,
        )
        godot_ids = {entry["id"] for entry in json.loads(godot_plan.stdout)["recommended"]}
        self.assertIn("skill-vex-vector-art", godot_ids)
        self.assertNotIn("skill-shader-art-coding", godot_ids)

        shader_plan = subprocess.run(
            [sys.executable, str(SETUP_CLI), "--need", "procedural-shaders", "--json"],
            capture_output=True,
            text=True,
            check=True,
        )
        shader_ids = {entry["id"] for entry in json.loads(shader_plan.stdout)["recommended"]}
        self.assertIn("skill-shader-art-coding", shader_ids)

    def test_local_mcp_stdio_tools_work(self):
        server = AI_RES / "local-mcps" / "devtools_mcp_server.py"
        requests = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "list_local_resources", "arguments": {}},
            },
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {"name": "search_ai_resources", "arguments": {"query": "godot"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 5,
                "method": "tools/call",
                "params": {
                    "name": "plan_project_setup",
                    "arguments": {"stacks": ["godot-gamedev"], "client": "vscode"},
                },
            },
            {
                "jsonrpc": "2.0",
                "id": 6,
                "method": "tools/call",
                "params": {
                    "name": "read_local_resource",
                    "arguments": {"kind": "skill", "name": "godot-gamedev"},
                },
            },
        ]
        proc = subprocess.run(
            [sys.executable, str(server)],
            input="".join(json.dumps(req) + "\n" for req in requests),
            capture_output=True,
            text=True,
            check=True,
        )
        responses = [json.loads(line) for line in proc.stdout.splitlines()]
        self.assertEqual(responses[0]["result"]["serverInfo"]["name"], "devtools-local")
        tools = {tool["name"] for tool in responses[1]["result"]["tools"]}
        self.assertIn("plan_project_setup", tools)
        self.assertIn("read_local_resource", tools)
        local_resources = json.loads(responses[2]["result"]["content"][0]["text"])
        self.assertGreaterEqual(len(local_resources["skills"]), 6)
        self.assertGreaterEqual(len(local_resources["rules"]), 6)
        matches = json.loads(responses[3]["result"]["content"][0]["text"])
        self.assertGreater(len(matches["installables"]), 0)
        plan = json.loads(responses[4]["result"]["content"][0]["text"])
        self.assertIn("godot-gamedev", plan["profiles"])
        self.assertIn("servers", plan["mcpJson"])
        self.assertIn("devtools-local", plan["mcpJson"]["servers"])
        resource = json.loads(responses[5]["result"]["content"][0]["text"])
        self.assertIn("Godot 4.x Game Development", resource["content"])

    def test_local_resource_copy_dry_run_and_never_overwrites(self):
        skill_id = "skill-local-godot-gamedev"
        rule_id = "rule-local-godot-gamedev"
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "project"
            project.mkdir()
            skill_dest = project / ".agents" / "skills" / "godot-gamedev" / "SKILL.md"
            rule_dest = project / ".agents" / "rules" / "DevTools" / "AGENTS.godot-gamedev.md"
            args = [
                sys.executable,
                str(COPY_CLI),
                "--project",
                str(project),
                "--resource",
                skill_id,
                "--resource",
                rule_id,
            ]

            preview = subprocess.run(args, capture_output=True, text=True, check=True)
            self.assertIn("[DRY-RUN] Would copy", preview.stdout)
            self.assertFalse(skill_dest.exists())
            self.assertFalse(rule_dest.exists())

            applied = subprocess.run(args + ["--apply"], capture_output=True, text=True, check=True)
            self.assertIn("[COPIED]", applied.stdout)
            self.assertTrue(skill_dest.is_file())
            self.assertTrue(rule_dest.is_file())
            self.assertEqual(
                skill_dest.read_bytes(),
                (AI_RES / "local-skills" / "godot-gamedev" / "SKILL.md").read_bytes(),
            )

            skill_dest.write_text("Keep this user-owned file.", encoding="utf-8")
            rerun = subprocess.run(args + ["--apply"], capture_output=True, text=True, check=True)
            self.assertIn("[SKIP] Exists; left unchanged", rerun.stdout)
            self.assertEqual(skill_dest.read_text(encoding="utf-8"), "Keep this user-owned file.")

    def test_copy_helper_rejects_nonlocal_resources(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            proc = subprocess.run(
                [
                    sys.executable,
                    str(COPY_CLI),
                    "--project",
                    str(project),
                    "--resource",
                    "mcp-devtools-local",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("only local skills and rules can be copied", proc.stderr)

    def test_copy_helper_refuses_symlink_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "project"
            outside = root / "outside"
            project.mkdir()
            outside.mkdir()
            try:
                (project / ".agents").symlink_to(outside, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("Directory symlinks are unavailable in this environment")
            proc = subprocess.run(
                [
                    sys.executable,
                    str(COPY_CLI),
                    "--project",
                    str(project),
                    "--resource",
                    "skill-local-godot-gamedev",
                    "--apply",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("symbolic link", proc.stderr.lower())
            self.assertFalse((outside / "skills" / "godot-gamedev" / "SKILL.md").exists())

    def test_powershell_copy_switch_is_independent_and_safe(self):
        pwsh = shutil.which("pwsh")
        if not pwsh:
            self.skipTest("PowerShell 7 is not installed in this environment")
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            installer = AI_RES / "scripts" / "Install-AiProjectStack.ps1"
            runner = project / "run-installer.ps1"

            def ps_quote(value):
                return "'" + str(value).replace("'", "''") + "'"

            def invoke(copy=False):
                command = (
                    f"& {ps_quote(installer)} -ProjectPath {ps_quote(project)} "
                    "-Stack @('godot-gamedev') "
                    "-LocalResource @('skill-local-godot-gamedev','rule-local-godot-gamedev')"
                )
                if copy:
                    command += " -ApplyLocalResources"
                runner.write_text(command + "\n", encoding="utf-8")
                return subprocess.run(
                    [pwsh, "-NoProfile", "-File", str(runner)],
                    capture_output=True,
                    text=True,
                    check=False,
                )

            skill_dest = project / ".agents" / "skills" / "godot-gamedev" / "SKILL.md"
            rule_dest = project / ".agents" / "rules" / "DevTools" / "AGENTS.godot-gamedev.md"

            preview = invoke()
            self.assertEqual(preview.returncode, 0, msg=preview.stdout + preview.stderr)
            self.assertIn("[DRY-RUN] Would copy", preview.stdout)
            self.assertFalse(skill_dest.exists())
            self.assertFalse(rule_dest.exists())

            applied = invoke(copy=True)
            self.assertEqual(applied.returncode, 0, msg=applied.stdout + applied.stderr)
            self.assertIn("[COPIED]", applied.stdout)
            self.assertFalse((project / ".mcp.json").exists())
            self.assertTrue(skill_dest.is_file())
            self.assertTrue(rule_dest.is_file())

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
        self.assertIn("devtools-local", cfg["servers"])
        self.assertEqual(
            cfg["servers"]["devtools-local"]["args"],
            [str(AI_RES / "local-mcps" / "devtools_mcp_server.py")],
        )

        ps1 = (AI_RES / "scripts" / "Install-AiProjectStack.ps1").read_text(encoding="utf-8")
        self.assertIn("if ($Client -eq 'vscode') { 'servers' } else { 'mcpServers' }", ps1)
        self.assertIn("if (-not $Apply)", ps1)
        self.assertIn("[DRY-RUN] Would write MCP config", ps1)
        self.assertIn("[switch]$ApplyLocalResources", ps1)
        self.assertIn("copy_local_resources.py", ps1)
        self.assertIn("$copyArgs.Add('--apply')", ps1)
        self.assertIn("existing `AGENTS.md` files are never changed.", ps1)


if __name__ == "__main__":
    unittest.main()
