"""Offline smoke tests for AI developer utilities; Python standard library only."""
import json
import contextlib
import io
import sys
from pathlib import Path
import tempfile
import shutil
import unittest
from unittest.mock import patch
import subprocess

from ai_tools.scene_diff import parse
from ai_tools.scene_diff import main as scene_diff_main
from ai_tools.asset_health_guard import main as asset_health_main
from ai_tools.signal_flow_spy import main as signal_flow_main
from ai_tools.saved_variables_inspector import Parser
from ai_tools.__main__ import COMMANDS
from ai_tools.toc_manifest_linter import main as toc_main
from ai_tools.saved_variables_inspector import main as saved_main
from ai_tools.godot_test_harness import main as harness_main
from ai_tools.state_time_machine_validator import main as state_main
from ai_tools.release_manifest_gen import main as release_main
from ai_tools.signal_flow_spy import main as signal_main
from ai_tools.input_map_auditor import main as input_main
from ai_tools.asset_health_guard import main as asset_main
from ai_tools.input_map_auditor import main as input_map_main
from ai_tools.addon_memory_taint_auditor import main as taint_main
from ai_tools.addon_api_compat_checker import main as api_compat_main
from ai_tools.cargo_semantic_lint import run as cargo_run
from ai_tools.module_dep_graph import main as module_graph_main
from ai_tools.export_matrix import main as export_matrix_main
from ai_tools.portable_env_auditor import main as portable_env_main
from ai_tools.palette_value_auditor import main as palette_main
from ai_tools.atlas_bleed_checker import main as atlas_main
from ai_tools.render_stylizer import main as stylizer_main
from ai_tools.audio_stem_polisher import main as audio_main
from ai_tools.blender_export_preflight import main as blender_preflight_main
from ai_tools.scene_prefab_sweeper import main as sweeper_main
from ai_tools.spriteframes_generator import build_tres
from ai_tools.blender_bridge import run_blender_script
from ai_tools.pixel_image import Image, load_image, save_png


def run_json(main, argv):
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        code = main(argv)
    return code, json.loads(output.getvalue())


def write_tree(root, files):
    for rel, text in files.items():
        path = Path(root) / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

FIXTURES = Path(__file__).parent / "fixtures" / "ai_tools"

def run_json(main_fn, args):
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        code = main_fn([str(x) for x in args])
    return code, json.loads(output.getvalue())

class AiToolsTests(unittest.TestCase):
    def test_dispatcher_has_twenty_two_tools(self):
        self.assertEqual(len(COMMANDS), 22)

    def test_scene_diff_parser_records_nodes_properties(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "sample.tscn"
            f.write_text('[gd_scene format=3]\n[node name="Root" type="Node2D"]\nposition = Vector2(1, 2)\n', encoding="utf-8")
            result = parse(f)
            self.assertIn("Root", result["nodes"])
            self.assertEqual(result["nodes"]["Root"]["properties"]["position"], "Vector2(1, 2)")

    def test_saved_variables_literal_parser(self):
        data = Parser('{["name"]="A", count=3, enabled=true, child={1,2}}').value()
        self.assertEqual(data["name"], "A")
        self.assertEqual(data["count"], 3)
        self.assertEqual(data["enabled"], True)
        self.assertEqual(data["child"][2], 2)

    def test_saved_variables_keeps_comment_marker_inside_string(self):
        data = Parser('{["text"]="left--right", -- real comment\n count=1}').value()
        self.assertEqual(data["text"], "left--right")

    def test_saved_variables_rejects_expressions(self):
        with self.assertRaises(ValueError):
            Parser('{ value = os.execute("bad") }').value()

    def test_saved_variables_rejects_unrecognized_characters(self):
        with self.assertRaises(ValueError):
            Parser('{ value = 1; @ }').value()

    def test_toc_linter_accepts_contained_minimal_addon(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "Addon.toc").write_text("## Interface: 110200\n## Title: Fixture\nmain.lua\n", encoding="utf-8")
            (root / "main.lua").write_text("-- fixture\n", encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = toc_main([d, "--interface", "110200"])
            self.assertEqual(code, 0)
            self.assertTrue(json.loads(output.getvalue())["valid"])

    def test_toc_linter_finds_missing_xml_include(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "Addon.toc").write_text("## Interface: 110200\n## Title: Fixture\nmain.xml\n", encoding="utf-8")
            (root / "main.xml").write_text('<Ui><Include file="missing.xml"/></Ui>', encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = toc_main([d])
            self.assertEqual(code, 2)
            self.assertIn("MissingXmlDependency", [x["code"] for x in json.loads(output.getvalue())["findings"]])

    def test_saved_variables_writes_new_normalized_json(self):
        with tempfile.TemporaryDirectory() as d:
            source, dest = Path(d) / "Saved.lua", Path(d) / "Saved.json"
            source.write_text('Saved = { count = 3 }', encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = saved_main([str(source), "--sanitize-json", str(dest)])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(dest.read_text(encoding="utf-8"))["Saved"]["count"], 3)

    def test_state_validator_reports_dangling_transition(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "state.json"
            path.write_text(json.dumps({"schemaVersion": 1, "states": [{"id": "idle"}],
                                        "transitions": [{"from": "idle", "to": "missing"}]}), encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = state_main([str(path)])
            self.assertEqual(code, 2)
            self.assertIn("DanglingTransition", [x["code"] for x in json.loads(output.getvalue())["findings"]])

    def test_state_validator_handles_unhashable_ids_as_findings(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "state.json"
            path.write_text(json.dumps({"states": [{"id": ["bad"]}], "transitions": []}), encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = state_main([str(path)])
            self.assertEqual(code, 2)
            self.assertIn("InvalidState", [x["code"] for x in json.loads(output.getvalue())["findings"]])

    def test_harness_refuses_execution_without_acknowledgement(self):
        output = io.StringIO()
        with contextlib.redirect_stderr(output):
            code = harness_main([".", "--godot", "Godot.exe", "--test-script", "tests/run.gd"])
        self.assertEqual(code, 125)
        self.assertIn("allow-project-code", output.getvalue())

    def test_release_manifest_includes_nested_checksum_named_payload(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "nested").mkdir()
            (root / "nested" / "SHA256SUMS.txt").write_text("payload", encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = release_main([d])
            payload = json.loads(output.getvalue())
            self.assertEqual(code, 0)
            self.assertIn("nested/SHA256SUMS.txt", payload["manifest"])

    def test_signal_flow_spy_resolves_autoload_and_own_script_signal_objects(self):
        with tempfile.TemporaryDirectory() as d:
            write_tree(d, {
                "project.godot": '[application]\nconfig/name="Fixture"\n\n[autoload]\n\nEvents="*res://autoload/events.gd"\n\n[display]\nEvents2="*res://nope.gd"\n',
                "autoload/events.gd": "extends Node\nsignal player_dashed(direction)\nsignal never_used\n",
                "scripts/hero.gd": "extends Node\nsignal died\nfunc dash():\n\tEvents.player_dashed.emit(Vector2.ZERO)\nfunc kill():\n\tdied.emit()\n",
                "scripts/audio.gd": "extends Node\nfunc _ready():\n\tEvents.player_dashed.connect(_on_dash)\n\tEvents.tree_exiting.connect(_on_exit)\n",
                "scripts/other.gd": "extends Node\nsignal orphan\nfunc _ready():\n\tnode.orphan.connect(_x)\n",
            })
            code, payload = run_json(signal_main, [d])
            unreferenced = {f["message"].split()[1] for f in payload["findings"] if f["code"] == "UnreferencedSignal"}
            self.assertEqual(code, 0)
            self.assertEqual(payload["autoloads"], {"Events": "res://autoload/events.gd"})
            self.assertNotIn("player_dashed", unreferenced)
            self.assertNotIn("died", unreferenced)
            # Unchanged behaviour: truly unused signals and instance-variable receivers stay unresolved.
            self.assertIn("never_used", unreferenced)
            self.assertIn("orphan", unreferenced)
            # Built-in Node signals on an autoload are not reported as undeclared.
            self.assertNotIn("UnknownConnection", [f["code"] for f in payload["findings"]])

    def test_input_map_auditor_ignores_non_input_sections(self):
        with tempfile.TemporaryDirectory() as d:
            write_tree(d, {
                "project.godot": '[input]\n\njump={\n"deadzone": 0.5,\n"events": []\n}\nunused_action={\n"deadzone": 0.5,\n"events": []\n}\n\n[shader_globals]\n\nsg_height_tex={\n"type": "sampler2D",\n"value": ""\n}\n',
                "player.gd": 'extends Node\nfunc _process(_d):\n\tif Input.is_action_just_pressed("jump"):\n\t\tpass\n',
            })
            code, payload = run_json(input_main, [d])
            unused = [f["message"] for f in payload["findings"] if f["code"] == "UnusedInputAction"]
            self.assertEqual(code, 0)
            self.assertEqual(payload["actions"], ["jump", "unused_action"])
            self.assertEqual(unused, ["Action 'unused_action' has no detected script use"])

    def test_input_map_auditor_recognizes_pressed_and_released_calls(self):
        with tempfile.TemporaryDirectory() as d:
            write_tree(d, {
                "project.godot": '[input]\njump={\n"deadzone": 0.5,\n"events": []\n}\n',
                "player.gd": 'extends Node\nfunc _process(_d):\n\tInput.is_action_pressed("jump")\n\tInput.is_action_just_released("jump")\n',
            })
            code, payload = run_json(input_map_main, [d])
            self.assertEqual(code, 0)
            self.assertEqual(payload["usedActions"], ["jump"])
            self.assertNotIn("MissingInputAction", [x["code"] for x in payload["findings"]])

    def test_asset_health_guard_treats_format_paths_as_dynamic(self):
        with tempfile.TemporaryDirectory() as d:
            write_tree(d, {
                "project.godot": "[application]\n",
                "resources/heroes/sol.tres": "[gd_resource format=3]\n",
                "scripts/hero.gd": 'extends Node\nconst A = "res://resources/heroes/%s.tres"\nconst B = "res://assets/audio/%s"\nconst C = "res://lvl/level_%02d.tscn"\nconst D = "res://items/{0}.tres"\nconst E = "res://items/{name}.tres"\nconst OK = "res://resources/heroes/sol.tres"\nconst GONE = "res://resources/heroes/missing.tres"\n',
            })
            code, payload = run_json(asset_main, [d])
            missing = [f["message"] for f in payload["findings"] if f["code"] == "MissingResource"]
            dynamic = [f for f in payload["findings"] if f["code"] == "DynamicResourcePath"]
            self.assertEqual(code, 2)
            self.assertEqual(missing, ["Missing res://resources/heroes/missing.tres"])
            self.assertEqual(len(dynamic), 5)
            self.assertTrue(all(f["severity"] == "info" for f in dynamic))

    def test_fixture_directory_exists_for_every_command(self):
        self.assertEqual({p.name for p in FIXTURES.iterdir() if p.is_dir()}, set(COMMANDS))

    def test_scene_diff_fixture(self):
        code, payload = run_json(scene_diff_main, [
            FIXTURES / "scene-diff" / "before.tscn",
            FIXTURES / "scene-diff" / "after.tscn",
        ])
        self.assertEqual(code, 0)
        self.assertEqual(payload["addedNodes"], ["Camera"])
        self.assertTrue(any(x["property"] == "position" for x in payload["changedProperties"]))

    def test_asset_guard_fixture_reports_missing_res_path(self):
        code, payload = run_json(asset_health_main, [FIXTURES / "asset-health-guard"])
        self.assertEqual(code, 2)
        self.assertIn("MissingResource", [x["code"] for x in payload["findings"]])

    def test_signal_spy_fixture_flags_unbound_signal(self):
        code, payload = run_json(signal_flow_main, [FIXTURES / "signal-flow-spy"])
        self.assertEqual(code, 0)
        self.assertIn("UnknownConnection", [x["code"] for x in payload["findings"]])

    def test_harness_fixture_captures_child_failure(self):
        fixture = FIXTURES / "godot-test-harness"
        code, payload = run_json(harness_main, [
            fixture, "--godot", sys.executable, "--test-script", "test.gd",
            "--timeout", "5", "--allow-project-code",
        ])
        self.assertEqual(code, 2)
        self.assertFalse(payload["passed"])
        self.assertFalse(payload.get("timedOut", False))

    def test_input_map_fixture_flags_missing_action(self):
        code, payload = run_json(input_map_main, [FIXTURES / "input-map-auditor"])
        self.assertEqual(code, 2)
        self.assertIn("MissingInputAction", [x["code"] for x in payload["findings"]])

    def test_state_machine_fixture_flags_dangling_edge(self):
        code, payload = run_json(state_main, [
            FIXTURES / "state-time-machine-validator" / "state.json", "--expected-version", "2",
        ])
        self.assertEqual(code, 2)
        self.assertIn("DanglingTransition", [x["code"] for x in payload["findings"]])

    def test_toc_fixture_resolves_nested_xml_loads(self):
        code, payload = run_json(toc_main, [
            FIXTURES / "toc-manifest-linter", "--interface", "110200",
        ])
        self.assertEqual(code, 0)
        paths = [x["path"] for x in payload["loadOrder"]]
        self.assertIn("Nested.xml", paths)
        self.assertIn("Main.lua", paths)

    def test_taint_fixture_flags_review_patterns(self):
        code, payload = run_json(taint_main, [FIXTURES / "addon-memory-taint-auditor"])
        self.assertEqual(code, 0)
        codes = {x["code"] for x in payload["findings"]}
        self.assertIn("ProtectedGlobalWrite", codes)
        self.assertIn("CombatFrameMutation", codes)

    def test_saved_variables_fixture_parses_nested_table(self):
        code, payload = run_json(saved_main, [
            FIXTURES / "saved-variables-inspector" / "Saved.lua", "--json-data",
        ])
        self.assertEqual(code, 0)
        self.assertTrue(payload["valid"])
        self.assertTrue(payload["data"]["FixtureDB"]["profile"]["enabled"])

    def test_api_compat_fixture_flags_catalog_symbol(self):
        code, payload = run_json(api_compat_main, [
            FIXTURES / "addon-api-compat-checker", "--interface", "110200",
        ])
        self.assertEqual(code, 0)
        self.assertIn("GetSpellInfo", payload["matchedSymbols"])

    def test_cargo_fixture_parses_rustc_diagnostic_offline(self):
        fixture = FIXTURES / "cargo-semantic-lint" / "diagnostic.jsonl"
        line = fixture.read_text(encoding="utf-8")
        fake = subprocess.CompletedProcess(args=["cargo"], returncode=101, stdout=line, stderr="")
        with patch("ai_tools.cargo_semantic_lint.subprocess.run", return_value=fake) as mocked:
            result = cargo_run(["cargo", "check"], FIXTURES / "cargo-semantic-lint", 5)
        self.assertEqual(result["diagnostics"][0]["line"], 4)
        self.assertEqual(mocked.call_args.kwargs["env"]["CARGO_NET_OFFLINE"], "true")
        self.assertFalse(mocked.call_args.kwargs["shell"])

    def test_module_graph_fixture_finds_cycle(self):
        code, payload = run_json(module_graph_main, [FIXTURES / "module-dep-graph"])
        self.assertEqual(code, 2)
        self.assertTrue(payload["cycles"])

    def test_export_matrix_fixture_validates_all_targets(self):
        fixture = FIXTURES / "export-matrix"
        code, payload = run_json(export_matrix_main, [
            fixture, "--profiles", fixture / "profiles.json",
        ])
        self.assertEqual(code, 0)
        self.assertEqual(payload["profilesChecked"], 3)
        self.assertFalse(payload["buildsRun"])

    def test_portable_env_fixture_reports_network_and_write_markers(self):
        code, payload = run_json(portable_env_main, [FIXTURES / "portable-env-auditor"])
        self.assertEqual(code, 0)
        codes = {x["code"] for x in payload["findings"]}
        self.assertIn("NetworkOrTelemetryMarker", codes)
        self.assertIn("PotentialBroadWrite", codes)

    def test_release_fixture_hashes_payloads_and_suggests_names(self):
        code, payload = run_json(release_main, [FIXTURES / "release-manifest-gen"])
        self.assertEqual(code, 0)
        self.assertEqual(payload["fileCount"], 2)
        self.assertEqual(len(payload["renameSuggestions"]), 2)

    def test_palette_auditor_reports_snap_and_triptych(self):
        fixture = FIXTURES / "palette-value-auditor"
        with tempfile.TemporaryDirectory() as d:
            output = Path(d) / "audit"
            code, payload = run_json(palette_main, [fixture, "--palette", fixture / "winter.json",
                "--snap", "--diff", "--output-dir", output])
            self.assertEqual(code, 2)
            self.assertIn("OffPalettePixels", [item["code"] for item in payload["findings"]])
            snapped = load_image(output / "snapped" / "sprite.png.snapped.png")
            self.assertEqual((snapped.width, snapped.height), (3, 2))
            diff = load_image(output / "diffs" / "sprite.png.diff.png")
            self.assertEqual((diff.width, diff.height), (9, 2))
            self.assertTrue((output / "scan-report.json").is_file())

    def test_palette_auditor_warns_for_near_duplicate_palette_colors(self):
        fixture = FIXTURES / "palette-value-auditor"
        with tempfile.TemporaryDirectory() as d:
            palette = Path(d) / "near-duplicates.json"
            palette.write_text(json.dumps({
                "schemaVersion": 1,
                "name": "near-duplicate-test",
                "colors": ["#000000", "#040000", "#FFFFFF"],
            }), encoding="utf-8")

            code, payload = run_json(palette_main, [fixture, "--palette", palette])
            self.assertEqual(code, 2)
            finding = next(item for item in payload["findings"]
                           if item["code"] == "NearDuplicatePaletteColors")
            self.assertEqual(finding["severity"], "warning")
            self.assertEqual(finding["pairs"], [{
                "first": "#000000", "second": "#040000", "rgbDistance": 4.0,
            }])
            self.assertEqual(payload["thresholds"]["nearDuplicateDistance"], 8)

            code, disabled = run_json(palette_main, [
                fixture, "--palette", palette, "--near-duplicate-distance", "0",
            ])
            self.assertEqual(code, 2)
            self.assertNotIn("NearDuplicatePaletteColors",
                             [item["code"] for item in disabled["findings"]])

    def test_atlas_checker_extrudes_tile_edges_and_flags_missing_gutter(self):
        fixture = FIXTURES / "atlas-bleed-checker" / "tiles.png"
        with tempfile.TemporaryDirectory() as d:
            output = Path(d) / "atlas-output"
            code, payload = run_json(atlas_main, [fixture, "--tile-width", "2", "--tile-height", "2",
                "--columns", "2", "--required-gutter", "1", "--extrude", "1", "--output-dir", output])
            self.assertEqual(code, 2)
            self.assertIn("InsufficientGutter", [item["code"] for item in payload["findings"]])
            extruded = load_image(output / "extruded-atlas.png")
            self.assertEqual((extruded.width, extruded.height), (8, 4))
            self.assertEqual(json.loads((output / "atlas-metadata.json").read_text())["extrudedAtlas"]["tiles"][0]["extrusion"], 1)

    def test_render_stylizer_is_deterministic_and_downscales(self):
        fixture = FIXTURES / "render-stylizer"
        with tempfile.TemporaryDirectory() as d:
            output = Path(d) / "stylized"
            code, payload = run_json(stylizer_main, [fixture, "--output-dir", output,
                "--pixel-size", "2", "--levels", "2", "--edge-threshold", "30"])
            self.assertEqual(code, 0)
            image = load_image(output / "images" / "render.png.stylized.png")
            self.assertEqual((image.width, image.height), (2, 2))
            self.assertEqual(payload["imageCount"], 1)
            self.assertTrue((output / "stylizer-manifest.json").is_file())

    def test_audio_polisher_trims_normalizes_fades_and_loops_wav(self):
        fixture = FIXTURES / "audio-stem-polisher"
        with tempfile.TemporaryDirectory() as d:
            output = Path(d) / "audio-out"
            code, payload = run_json(audio_main, [fixture, "--output-dir", output,
                "--target-rms-dbfs", "-12", "--fade-ms", "0", "--loop", "--loop-crossfade-ms", "20"])
            self.assertEqual(code, 0, payload)
            record = payload["settings"]
            self.assertTrue((output / "audio-manifest.json").is_file())
            manifest = json.loads((output / "audio-manifest.json").read_text())
            stem = manifest["stems"][0]
            self.assertEqual(stem["trimmedLeadingFrames"], 101)  # first sine sample is exactly zero
            self.assertEqual(stem["trimmedTrailingFrames"], 100)
            self.assertGreater(stem["loopCrossfadeFrames"], 0)
            out_wav = output / stem["outputs"][0]["path"]
            with __import__("wave").open(str(out_wav), "rb") as result:
                self.assertEqual(result.getnframes(), stem["outputFrames"])
            self.assertEqual(record["format"], "wav")

    def test_blender_preflight_uses_explicit_binary_and_checked_report(self):
        fixture = FIXTURES / "blender-export-preflight" / "scene.blend"
        with tempfile.TemporaryDirectory() as d:
            fake_blender = Path(d) / "blender"
            fake_blender.write_bytes(b"not executed by mocked bridge")
            with patch("ai_tools.blender_export_preflight.run_blender_script", return_value={
                    "schemaVersion": 1, "meshCount": 1, "findings": [
                        {"code": "UnappliedScale", "severity": "warning", "object": "Cube", "scale": [1, 2, 1]}]}):
                code, payload = run_json(blender_preflight_main, [fixture, "--blender", fake_blender])
            self.assertEqual(code, 0)
            self.assertIn("UnappliedScale", [item["code"] for item in payload["findings"]])
            self.assertEqual(payload["target"], "godot")

    def test_scene_sweeper_reports_godot_orphan_and_broken_link(self):
        fixture = FIXTURES / "scene-prefab-sweeper"
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "project"
            shutil.copytree(fixture, root)
            main_scene = root / "Main.tscn"
            main_scene.write_text(main_scene.read_text() + '\n[ext_resource type="Texture2D" path="res://missing.png" id="2"]\n', encoding="utf-8")
            code, payload = run_json(sweeper_main, [root, "--engine", "godot"])
        codes = {item["code"] for item in payload["findings"]}
        self.assertEqual(code, 2)
        self.assertIn("BrokenResourceLink", codes)
        self.assertIn("PotentialOrphan", codes)
        self.assertEqual(payload["engine"], "godot")

    def test_sweeper_quarantine_is_plan_only_until_apply(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "project"
            (root / "art").mkdir(parents=True)
            (root / "project.godot").write_text("config_version=5\n", encoding="utf-8")
            source = root / "art" / "unused.png"
            save_png(source, Image(1, 1, bytearray((1, 2, 3, 255))))
            quarantine = Path(d) / "review"
            code, planned = run_json(sweeper_main, [root, "--engine", "godot", "--quarantine", quarantine])
            self.assertEqual(code, 0)
            self.assertTrue(source.exists())
            self.assertFalse(quarantine.exists())
            self.assertEqual(len(planned["quarantinePlan"]), 1)
            code, applied = run_json(sweeper_main, [root, "--engine", "godot", "--quarantine", quarantine,
                "--apply", "--select", "art/unused.png"])
            self.assertEqual(code, 0)
            self.assertFalse(source.exists())
            self.assertTrue((quarantine / "art" / "unused.png").is_file())
            self.assertTrue((quarantine / "quarantine-manifest.json").is_file())
            self.assertEqual(len(applied["movedFiles"]), 1)

    def test_spriteframes_resource_serializes_atlas_animations(self):
        tres = build_tres([{"name": "walk_00_angle_000", "fps": 12.0,
                            "rects": [{"x": 0, "y": 0, "width": 16, "height": 16}]}],
                          "res://art/spritesheet.png", True)
        self.assertIn('[gd_resource type="SpriteFrames"', tres)
        self.assertIn('type="AtlasTexture"', tres)
        self.assertIn('name": &"walk_00_angle_000"', tres)
        self.assertIn('loop": true', tres)
        self.assertIn('Rect2(0, 0, 16, 16)', tres)

    def test_unity_sweeper_resolves_meta_guid_and_reports_broken_guid(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "Unity"
            assets = root / "Assets"
            assets.mkdir(parents=True)
            texture = assets / "ice.png"
            texture.write_bytes(b"fixture texture identity")
            (assets / "ice.png.meta").write_text("fileFormatVersion: 2\nguid: aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\n", encoding="utf-8")
            (assets / "Level.unity").write_text(
                "guid: aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\nguid: bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb\n", encoding="utf-8")
            code, payload = run_json(sweeper_main, [root, "--engine", "unity"])
            codes = {item["code"] for item in payload["findings"]}
            self.assertEqual(code, 2)
            self.assertIn("BrokenUnityGuid", codes)
            self.assertNotIn("PotentialOrphan", codes)

    def test_blender_bridge_runs_only_checked_in_script_without_shell(self):
        with tempfile.TemporaryDirectory() as d:
            source = Path(d) / "model.blend"
            source.write_bytes(b"small mocked blend")
            fake_blender = str(Path(d) / "blender")
            def fake_run(command, **kwargs):
                config_path = Path(command[-1])
                config = json.loads(config_path.read_text(encoding="utf-8"))
                Path(config["resultPath"]).write_text(json.dumps({"schemaVersion": 1, "findings": []}), encoding="utf-8")
                return subprocess.CompletedProcess(command, 0, stdout="ok", stderr="")
            with patch("ai_tools.blender_bridge.subprocess.run", side_effect=fake_run) as mocked:
                report = run_blender_script(fake_blender, source, "preflight.py", {"mode": "preflight"}, 10)
            command = mocked.call_args.args[0]
            self.assertIn("--disable-autoexec", command)
            self.assertIn("--python", command)
            self.assertFalse(mocked.call_args.kwargs["shell"])
            self.assertEqual(report["schemaVersion"], 1)

if __name__ == "__main__":
    unittest.main()
