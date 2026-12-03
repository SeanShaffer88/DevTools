"""Offline smoke tests for AI developer utilities; Python standard library only."""
import json
import contextlib
import io
import sys
from pathlib import Path
import tempfile
import shutil
import struct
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
from ai_tools.asset_batch_processor import main as batch_asset_main
from ai_tools.godot_uid_cache_auditor import main as uid_cache_main
from ai_tools.autoload_signal_graph_validator import main as graph_validator_main
from ai_tools.headless_determinism_auditor import main as determinism_main, parse_snapshot, digest as snapshot_digest
from ai_tools.shader_pipeline_budget_checker import main as shader_budget_main
from ai_tools.node_leak_snapshotter import main as node_leak_main, parse_probe
from ai_tools.export_preset_integrity_linter import main as preset_linter_main
from ai_tools.build_artifact_size_reporter import main as artifact_size_main, parse_pck
from ai_tools.spriteframes_sync_validator import main as sprite_sync_main
from ai_tools.audio_bus_contract_checker import main as audio_bus_main
from ai_tools.material_default_auditor import main as material_auditor_main
from ai_tools.translation_csv_auditor import main as translation_csv_main
from ai_tools.collision_layer_auditor import main as collision_layer_main
from ai_tools.animation_track_auditor import main as animation_track_main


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
    def test_dispatcher_has_thirty_nine_tools(self):
        self.assertEqual(len(COMMANDS), 39)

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

    def test_asset_batch_processor_normalizes_grid_and_keeps_source_untouched(self):
        fixture = FIXTURES / "asset-batch-processor" / "assets"
        source = fixture / "sheets" / "water.png"
        source_hash = __import__("hashlib").sha256(source.read_bytes()).hexdigest()
        with tempfile.TemporaryDirectory() as d:
            output = Path(d) / "normalized"
            code, payload = run_json(batch_asset_main, [fixture, "--output-dir", output,
                "--frame-width", "2", "--frame-height", "2", "--gutter", "1"])
            self.assertEqual(code, 0, payload)
            self.assertEqual(payload["assetCount"], 1)
            manifest = json.loads((output / "asset-batch-manifest.json").read_text())
            self.assertEqual(manifest["assets"][0]["grid"]["columns"], 2)
            self.assertEqual(manifest["assets"][0]["outputDimensions"], {"width": 5, "height": 5})
            image = load_image(output / manifest["assets"][0]["output"])
            self.assertEqual((image.width, image.height), (5, 5))
            self.assertEqual(tuple(image.pixels[(0 * image.width + 2) * 4:(0 * image.width + 2) * 4 + 4]),
                             (0, 0, 0, 0))
        self.assertEqual(__import__("hashlib").sha256(source.read_bytes()).hexdigest(), source_hash)

    def test_uid_cache_auditor_reports_candidates_without_mutation(self):
        fixture = FIXTURES / "godot-uid-cache-auditor"
        cache_file = fixture / ".godot" / "imported" / "unclaimed.ctex"
        before = cache_file.read_bytes()
        code, payload = run_json(uid_cache_main, [fixture])
        self.assertEqual(code, 0)
        self.assertFalse(payload["quarantineReport"]["automaticDeletion"])
        candidates = [row["path"] for row in payload["quarantineReport"]["candidates"]]
        self.assertIn(".godot/imported/unclaimed.ctex", candidates)
        self.assertIn("UnclaimedImportCache", [row["code"] for row in payload["findings"]])
        self.assertEqual(cache_file.read_bytes(), before)

    def test_uid_cache_auditor_rejects_import_source_escape(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "project"
            shutil.copytree(FIXTURES / "godot-uid-cache-auditor", root)
            sidecar = root / "art" / "icon.png.import"
            sidecar.write_text(sidecar.read_text(encoding="utf-8").replace(
                'source_file="res://art/icon.png"', 'source_file="res://../outside.png"'), encoding="utf-8")
            code, payload = run_json(uid_cache_main, [root])
        self.assertEqual(code, 2)
        self.assertIn("UnsafeImportSourcePath", [row["code"] for row in payload["findings"]])

    def test_autoload_signal_graph_checks_instanced_scene_paths(self):
        fixture = FIXTURES / "autoload-signal-graph-validator"
        code, payload = run_json(graph_validator_main, [fixture])
        self.assertEqual(code, 2)
        codes = [row["code"] for row in payload["findings"]]
        self.assertIn("UnresolvedSceneConnection", codes)
        self.assertNotIn("UnresolvedScriptNodePath", codes)  # ../Buddy is valid inside the instanced scene.
        self.assertNotIn("UnresolvedExportedNodePath", codes)
        self.assertTrue(any(row["exportedNodePathsChecked"] for row in payload["scriptBindings"]))
        contexts = {row.get("path") for row in payload["findings"] if row["code"] == "UnresolvedSceneConnection"}
        self.assertEqual(contexts, {"Main.tscn", "scenes/Child.tscn"})
        self.assertEqual(payload["autoloads"], {"Globals": "res://scripts/globals.gd"})

    def test_headless_auditor_requires_project_code_ack_and_parses_snapshot(self):
        fixture = FIXTURES / "headless-determinism-auditor"
        code, payload = run_json(determinism_main, [fixture, "--godot", "/not/a/godot",
                                                    "--scene", "Main.tscn"])
        self.assertEqual(code, 2)
        self.assertIn("allow-project-code", payload["findings"][0]["message"])
        sample = {"schemaVersion": 1, "scene": "res://Main.tscn", "seed": 7, "nodes": []}
        parsed = parse_snapshot("startup\nDEVTOOLS_DETERMINISM " + json.dumps(sample) + "\n")
        self.assertEqual(parsed, sample)
        self.assertEqual(snapshot_digest(parsed), snapshot_digest(dict(reversed(list(sample.items())))))

    def test_shader_budget_checker_warns_when_static_estimate_exceeds_limit(self):
        fixture = FIXTURES / "shader-pipeline-budget-checker"
        code, payload = run_json(shader_budget_main, [fixture, "--renderer", "mobile", "--warn-over", "1"])
        self.assertEqual(code, 0)
        self.assertGreater(payload["uniqueVariantEstimate"], 1)
        self.assertIn("PipelineVariantBudgetExceeded", [row["code"] for row in payload["findings"]])
        self.assertEqual(payload["renderer"], "mobile")

    def test_node_leak_snapshotter_requires_project_code_ack(self):
        fixture = FIXTURES / "node-leak-snapshotter"
        code, payload = run_json(node_leak_main, [fixture, "--godot", "/not/a/godot", "--scene", "Main.tscn"])
        self.assertEqual(code, 2)
        self.assertIn("allow-project-code", payload["findings"][0]["message"])
        sample = {"schemaVersion": 1, "survivors": [], "survivorCount": 0}
        self.assertEqual(parse_probe("DEVTOOLS_NODE_LEAK " + json.dumps(sample)), sample)

    def test_export_preset_linter_flags_filters_exclusion_and_platform_setting(self):
        fixture = FIXTURES / "export-preset-integrity-linter"
        code, payload = run_json(preset_linter_main, [fixture])
        self.assertEqual(code, 2)
        codes = {row["code"] for row in payload["findings"]}
        self.assertIn("UnmatchedIncludeFilter", codes)
        self.assertIn("CriticalResourceExcluded", codes)
        self.assertIn("InvalidAndroidPackageName", codes)
        self.assertFalse(payload["buildsRun"])

    def test_artifact_size_reporter_attributes_directory_and_platform_pck_budgets(self):
        fixture = FIXTURES / "build-artifact-size-reporter" / "export"
        code, payload = run_json(artifact_size_main, [fixture])
        self.assertEqual(code, 0)
        self.assertIn("textures", payload["byType"])
        self.assertEqual(len(payload["scenes"]), 1)
        with tempfile.TemporaryDirectory() as d:
            pck = Path(d) / "fixture.pck"
            entries = [("scenes/Main.tscn", b"scene-bytes"), ("textures/icon.png", b"texture")]
            directory_offset = 40
            directory = bytearray(struct.pack("<I", len(entries)))
            for name, contents in entries:
                encoded = name.encode("utf-8")
                directory.extend(struct.pack("<I", len(encoded)))
                directory.extend(encoded)
                directory.extend(struct.pack("<QQ", 0, len(contents)))
                directory.extend(bytes(16))
                directory.extend(struct.pack("<I", 0))
            pck.write_bytes(struct.pack("<I", 0x43504447) +
                struct.pack("<IIIIIQQ", 3, 4, 3, 0, 0, 0, directory_offset) +
                directory + b"".join(contents for _, contents in entries))
            self.assertEqual(len(parse_pck(pck, 20)), 2)
            budget = Path(d) / "budgets.json"
            budget.write_text(json.dumps({"schemaVersion": 1, "platforms": {
                "windows-x64": {"maxTotalBytes": 1}, "linux-x64": {"maxTotalBytes": 100000}
            }}), encoding="utf-8")
            code, packed = run_json(artifact_size_main, [pck, "--budget", budget, "--platform", "windows-x64"])
            self.assertEqual(code, 2)
            self.assertTrue(packed["scenes"])
            self.assertIn("TotalSizeBudgetExceeded", [row["code"] for row in packed["findings"]])
            self.assertEqual(packed["platform"], "windows-x64")

    def test_spriteframes_sync_validator_checks_contract_and_consumers(self):
        fixture = FIXTURES / "spriteframes-sync-validator"
        code, payload = run_json(sprite_sync_main, [fixture, "--contract", fixture / "contract.json"])
        self.assertEqual(code, 2)
        codes = {row["code"] for row in payload["findings"]}
        self.assertIn("MissingDefaultAnimation", codes)
        self.assertIn("AnimationPlayerNameMismatch", codes)
        self.assertIn("ScriptAnimationNameMismatch", codes)
        self.assertIn("FrameCountMismatch", codes)
        self.assertIn("AnimationFpsMismatch", codes)

    def test_audio_bus_contract_checker_checks_manifest_and_local_loudness(self):
        fixture = FIXTURES / "audio-bus-contract-checker"
        manifest = fixture / "manifest.json"
        code, payload = run_json(audio_bus_main, [fixture, "--manifest", manifest])
        self.assertEqual(code, 2)
        codes = {row["code"] for row in payload["findings"]}
        self.assertIn("UnknownAudioBusSend", codes)
        self.assertIn("UnknownAudioBusAssignment", codes)
        self.assertIn("AudioBusContractMismatch", codes)
        self.assertIn("FfmpegRequired", codes)
        with tempfile.TemporaryDirectory() as d:
            fake_ffmpeg = Path(d) / "ffmpeg"
            fake_ffmpeg.write_bytes(b"not executed; measurement is mocked")
            with patch("ai_tools.audio_bus_contract_checker._measure", return_value={
                    "integratedLufs": -10.0, "truePeakDbtp": -0.2,
                    "loudnessRangeLu": 2.0, "gatingThresholdLufs": -20.0}):
                code, measured = run_json(audio_bus_main, [fixture, "--manifest", manifest,
                                                           "--ffmpeg", fake_ffmpeg])
            self.assertEqual(code, 2)
            measured_codes = {row["code"] for row in measured["findings"]}
            self.assertIn("IntegratedLoudnessOutOfContract", measured_codes)
            self.assertIn("TruePeakHeadroomExceeded", measured_codes)
            self.assertTrue(measured["loudnessMeasurements"])

    def test_material_default_auditor_reports_and_writes_standalone_overrides(self):
        fixture = FIXTURES / "material-default-auditor"
        with tempfile.TemporaryDirectory() as d:
            output = Path(d) / "overrides"
            code, payload = run_json(material_auditor_main, [fixture, "--map", fixture / "material-map.json",
                                                             "--write-overrides", output])
            self.assertEqual(code, 2)
            self.assertEqual(payload["deviationCount"], 2)
            self.assertEqual(len(payload["overrides"]), 1)
            generated = output / payload["overrides"][0]["path"]
            text = generated.read_text(encoding="utf-8")
            self.assertIn("albedo_color = Color(1, 0, 0, 1)", text)
            self.assertIn("metallic = 0.25", text)
            self.assertTrue((output / "material-overrides-manifest.json").is_file())

    def test_translation_csv_auditor_fixture_flags_structure_and_placeholders(self):
        fixture = FIXTURES / "translation-csv-auditor"
        code, payload = run_json(translation_csv_main, [fixture])
        self.assertEqual(code, 2)
        codes = {f["code"] for f in payload["findings"]}
        self.assertIn("CsvPlaceholderMismatch", codes)
        self.assertIn("CsvDuplicateKey", codes)
        self.assertIn("CsvEmptyTranslation", codes)
        self.assertIn("CsvUnregistered", codes)
        # Matching {name} braces must not be flagged.
        greet = [f for f in payload["findings"] if f.get("key") == "GREET"]
        self.assertEqual(greet, [])
        self.assertEqual(payload["files"][0]["sourceLocale"], "en")

    def test_translation_csv_auditor_usage_and_require_complete(self):
        fixture = FIXTURES / "translation-csv-auditor"
        code, payload = run_json(translation_csv_main, [fixture, "--check-usage"])
        codes = {f["code"] for f in payload["findings"]}
        self.assertIn("CsvMissingKey", codes)   # tr("ABSENT_KEY")
        self.assertIn("CsvUnusedKey", codes)    # SCORE/EMPTY/DUP not referenced
        # --require-complete escalates the empty fr cell to an error.
        code2, payload2 = run_json(translation_csv_main, [fixture / "strings.csv", "--require-complete"])
        empty = [f for f in payload2["findings"] if f["code"] == "CsvEmptyTranslation"]
        self.assertTrue(empty and all(f["severity"] == "error" for f in empty))

    def test_translation_csv_auditor_clean_file_passes_and_bom_is_error(self):
        with tempfile.TemporaryDirectory() as d:
            clean = Path(d) / "clean.csv"
            clean.write_text("keys,en,de\nA,Hello %s,Hallo %s\n", encoding="utf-8")
            code, payload = run_json(translation_csv_main, [clean])
            self.assertEqual(code, 0)
            self.assertEqual(payload["findings"], [])
            bom = Path(d) / "bom.csv"
            bom.write_bytes(b"\xef\xbb\xbfkeys,en\nA,Hi\n")
            code2, payload2 = run_json(translation_csv_main, [bom])
            self.assertEqual(code2, 2)
            self.assertIn("CsvBom", {f["code"] for f in payload2["findings"]})

    def test_collision_layer_auditor_fixture_matrix_and_dead_wiring(self):
        fixture = FIXTURES / "collision-layer-auditor"
        code, payload = run_json(collision_layer_main, [fixture])
        self.assertEqual(code, 0)  # warnings/info only, no errors
        codes = {f["code"] for f in payload["findings"]}
        self.assertIn("MaskTargetsEmptyLayer", codes)   # Ghost masks layer 5, nothing there
        self.assertIn("CastMissesAreas", codes)         # Detector masks only the Pickup area
        self.assertIn("AreaMonitoringOff", codes)       # Pickup monitoring=false + body_entered
        layers = {l["bit"]: l for l in payload["dimensions"]["2d"]["layers"]}
        self.assertEqual(layers[1]["name"], "Player")
        self.assertTrue(layers[1]["occupants"] and layers[1]["scanners"])
        self.assertFalse(layers[5]["occupants"])

    def test_collision_layer_auditor_scenes_only_and_named_layers(self):
        fixture = FIXTURES / "collision-layer-auditor"
        code, payload = run_json(collision_layer_main, [fixture, "--require-named-layers"])
        unnamed = [f for f in payload["findings"] if f["code"] == "UnnamedLayerInUse"]
        self.assertTrue(unnamed and all(f["severity"] == "warning" for f in unnamed))
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "project.godot").write_text("config_version=5\n", encoding="utf-8")
            (root / "m.tscn").write_text(
                '[gd_scene format=3]\n[node name="R" type="Node2D"]\n'
                '[node name="B" type="CharacterBody2D" parent="."]\ncollision_layer = 1\ncollision_mask = 1\n',
                encoding="utf-8")
            (root / "b.gd").write_text("extends Area2D\nfunc _r():\n\tcollision_mask = 4\n", encoding="utf-8")
            code2, payload2 = run_json(collision_layer_main, [root, "--scenes-only"])
            self.assertNotIn("MaskTargetsEmptyLayer", {f["code"] for f in payload2["findings"]})
            code3, payload3 = run_json(collision_layer_main, [root])
            self.assertIn("MaskTargetsEmptyLayer", {f["code"] for f in payload3["findings"]})

    def test_animation_track_auditor_fixture_flags_broken_tracks(self):
        fixture = FIXTURES / "animation-track-auditor"
        code, payload = run_json(animation_track_main, [fixture])
        self.assertEqual(code, 2)
        codes = {f["code"] for f in payload["findings"]}
        self.assertIn("TrackNodeMissing", codes)        # MissingNode
        self.assertIn("TrackPropertyLegacy", codes)     # rect_position
        self.assertIn("MethodTrackMissing", codes)      # no_such_method
        self.assertIn("AutoplayMissing", codes)         # ghost_anim
        self.assertIn("ScriptAnimationMissing", codes)  # play("ghost")
        # The valid Sprite2D:position track and the defined hit() method are not flagged.
        legacy = [f for f in payload["findings"] if f["code"] == "TrackPropertyLegacy"]
        self.assertEqual(legacy[0]["replacement"], "position")
        players = payload["scenes"][0]["players"]
        self.assertEqual(players[0]["animations"], ["walk"])

    def test_animation_track_auditor_ignores_non_animationplayer_play_calls(self):
        # AnimatedSprite2D.play() is a SpriteFrames animation, not an AnimationPlayer
        # animation; it must not be reported as ScriptAnimationMissing.
        fixture = FIXTURES / "spriteframes-sync-validator"
        code, payload = run_json(animation_track_main, [fixture])
        self.assertEqual(code, 0)
        self.assertNotIn("ScriptAnimationMissing", {f["code"] for f in payload["findings"]})

    def test_animation_track_auditor_resolves_instances_unique_names_and_external_libraries(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "project.godot").write_text("config_version=5\n", encoding="utf-8")
            (root / "anim").mkdir()
            (root / "anim" / "lib.tres").write_text(
                '[gd_resource type="AnimationLibrary" format=3]\n'
                '[ext_resource type="Animation" path="res://anim/a.tres" id="1"]\n'
                '_data = {"fade": ExtResource("1")}\n', encoding="utf-8")
            (root / "anim" / "a.tres").write_text(
                '[gd_resource type="Animation" format=3]\nresource_name = "fade"\n'
                'tracks/0/type = "value"\ntracks/0/path = NodePath("Child/Sprite2D:modulate")\n'
                'tracks/0/keys = {"times": PackedFloat32Array(0), "values": [Color(1,1,1,1)]}\n'
                'tracks/1/type = "value"\ntracks/1/path = NodePath("%Sprite2D:modulate")\n'
                'tracks/1/keys = {"times": PackedFloat32Array(0), "values": [Color(1,1,1,1)]}\n'
                'tracks/2/type = "value"\ntracks/2/path = NodePath("Child/Gone:modulate")\n'
                'tracks/2/keys = {"times": PackedFloat32Array(0), "values": [Color(1,1,1,1)]}\n',
                encoding="utf-8")
            (root / "child.tscn").write_text(
                '[gd_scene format=3]\n[node name="Child" type="Node2D"]\n'
                '[node name="Sprite2D" type="Sprite2D" parent="."]\nunique_name_in_owner = true\n',
                encoding="utf-8")
            (root / "main.tscn").write_text(
                '[gd_scene load_steps=3 format=3]\n'
                '[ext_resource type="AnimationLibrary" path="res://anim/lib.tres" id="1_lib"]\n'
                '[ext_resource type="PackedScene" path="res://child.tscn" id="2_child"]\n'
                '[node name="Main" type="Node2D"]\n'
                '[node name="Child" parent="." instance=ExtResource("2_child")]\n'
                '[node name="AnimationPlayer" type="AnimationPlayer" parent="."]\n'
                'root_node = NodePath("..")\nlibraries = {"": ExtResource("1_lib")}\n', encoding="utf-8")
            code, payload = run_json(animation_track_main, [root, "--scene", "res://main.tscn"])
            missing = [f for f in payload["findings"] if f["code"] == "TrackNodeMissing"]
            # Only Child/Gone is unresolved; the instance path and %Unique both resolve.
            self.assertEqual([f["target"] for f in missing], ["Child/Gone:modulate"])

    def test_godot_runner_scripts_are_checked_in_and_user_args_are_static(self):
        scripts = Path("ai_tools/godot_scripts")
        determinism = (scripts / "determinism_runner.gd").read_text(encoding="utf-8")
        leak = (scripts / "node_leak_probe.gd").read_text(encoding="utf-8")
        self.assertIn("DEVTOOLS_DETERMINISM ", determinism)
        self.assertIn("DEVTOOLS_NODE_LEAK ", leak)
        self.assertIn("weakref(node)", leak)

if __name__ == "__main__":
    unittest.main()
