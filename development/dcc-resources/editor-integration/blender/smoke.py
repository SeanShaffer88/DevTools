"""Original MIT integration checks, executed by the real Blender interpreter.

Run only with DevTools' trusted, hash-verified packed extension and a new root.
API: https://docs.blender.org/api/current/bpy.ops.wm.html
     https://docs.blender.org/api/current/bpy.ops.ed.html
CLI: https://docs.blender.org/manual/en/latest/advanced/command_line/arguments.html
Runtime RNA is checked because saved reference sources target Blender 5.2.
"""
import argparse
import hashlib
import importlib
import importlib.util
import json
import math
import os
from pathlib import Path
import sys
import traceback
import zipfile

import bpy
from mathutils import Vector


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_module(name, path, package=False):
    spec = importlib.util.spec_from_file_location(
        name, path, submodule_search_locations=[str(path.parent)] if package else None)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--work-root', type=Path, required=True)
    parser.add_argument('--package', type=Path, required=True)
    parser.add_argument('--scene-template', type=Path, required=True)
    parser.add_argument('--reload', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    root = args.work_root.resolve()
    if args.reload:
        reload_scene(root)
        return
    root.mkdir(parents=False, exist_ok=False)
    report = {'schemaVersion': 1, 'engine': 'Blender',
              'version': bpy.app.version_string, 'nonce': os.environ.get('DEVTOOLS_EDITOR_NONCE', ''),
              'buildHash': bpy.app.build_hash.decode('ascii'),
              'valid': False, 'status': 'failed', 'checks': [],
              'sceneTemplate': {'sha256': digest(args.scene_template.resolve())},
              'network': {'blenderOnlineAccess': bool(bpy.app.online_access),
                          'osNetworkDenied': False},
              'limitations': ['Background checks do not certify interactive UI/accessibility.',
                              'CPU Cycles and OBJ only; GPU and other formats unverified.',
                              'Offline Blender preference is not an OS network sandbox.']}

    def check(name, condition, **details):
        report['checks'].append({'name': name, 'passed': bool(condition), **details})
        if not condition:
            raise AssertionError(name)

    try:
        check('run nonce present', bool(report['nonce']))
        check('offline mode', not bpy.app.online_access)
        check('background execution', bpy.app.background)
        check('trusted package exists', args.package.is_file())
        report['package'] = {'sha256': digest(args.package), 'bytes': args.package.stat().st_size}
        package_root = root / 'extension'
        package_root.mkdir()
        # Exact allowlist makes the consumed packed module explicit and bounded.
        required = {'__init__.py', 'asset_mesh.py', 'blender_manifest.toml'}
        with zipfile.ZipFile(args.package) as archive:
            names = archive.namelist()
            check('extension required members', required.issubset(names))
            check('extension archive bounds', len(names) <= 16 and
                  sum(x.file_size for x in archive.infolist()) <= 200000)
            for name in required:
                (package_root / name).write_bytes(archive.read(name))
        repo = bpy.context.preferences.extensions.repos.new(
            name='DevTools disposable local', module='devtools_local',
            custom_directory=str(root / 'installed-extension'), source='USER')
        repo.use_custom_directory = True
        repo.use_remote_url = False
        repo.use_sync_on_startup = False
        check('install extension from disk', bpy.ops.extensions.package_install_files(
            filepath=str(args.package.resolve()), repo=repo.module, enable_on_install=True) == {'FINISHED'})
        module_name = 'bl_ext.devtools_local.devtools_grid'
        extension = importlib.import_module(module_name)
        check('installed package bytes', all(
            digest(Path(extension.__file__).parent / name) == digest(package_root / name)
            for name in required))
        check('extension registered', extension.DEVTOOLS_OT_grid.is_registered)
        before = set(bpy.data.objects.keys())
        bpy.context.preferences.edit.use_global_undo = True
        # Background mode has no automatic editor event loop undo boundaries.
        # Explicit Blender undo pushes test the operator's actual datablock state.
        bpy.ops.ed.undo_push(message='DevTools before grid')
        check('operator completed', bpy.ops.mesh.devtools_grid() == {'FINISHED'})
        created = set(bpy.data.objects.keys()) - before
        check('one grid created', len(created) == 1)
        object_name = next(iter(created))
        obj = bpy.data.objects[object_name]
        check('operator topology', len(obj.data.vertices) == 25 and len(obj.data.polygons) == 16)
        coords = [tuple(v.co) for v in obj.data.vertices]
        check('operator bounds', all(abs(min(v[i] for v in coords) - low) < 1e-6 and
                                    abs(max(v[i] for v in coords) - high) < 1e-6
                                    for i, (low, high) in enumerate([(-1, 1), (-1, 1), (0, 0)])))
        bpy.ops.ed.undo_push(message='DevTools after grid')
        check('undo available', bpy.ops.ed.undo.poll())
        check('undo completed', bpy.ops.ed.undo() == {'FINISHED'})
        check('undo removed grid', object_name not in bpy.data.objects)
        check('redo completed', bpy.ops.ed.redo() == {'FINISHED'})
        check('redo restored grid', object_name in bpy.data.objects and
              len(bpy.data.objects[object_name].data.vertices) == 25)
        report['undoMode'] = 'Actual Blender background undo stack with explicit undo_push boundaries'
        import addon_utils
        addon_utils.disable(module_name, default_set=True)
        check('extension unregistered', not extension.DEVTOOLS_OT_grid.is_registered)
        try:
            bpy.ops.mesh.devtools_grid.get_rna_type()
            removed = False
        except (KeyError, RuntimeError):
            removed = True
        check('operator removed', removed)
    except Exception:
        report['error'] = traceback.format_exc()
        (root / 'result.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
        raise

    try:
        template = load_module('devtools_scene_template', args.scene_template.resolve())
        scenes_before = set(bpy.data.scenes.keys())
        scene = template.build_scene(bpy)
        check('original scene preserved', scenes_before.issubset(bpy.data.scenes.keys()))
        check('owned scene created', scene.name not in scenes_before)
        bpy.context.window.scene = scene
        grid = bpy.data.objects[object_name]
        # Link the operator's real mesh into the new original scene.
        scene.collection.objects.link(grid)
        material = bpy.data.materials.new('DevToolsPreviewMaterial')
        if material.node_tree is None:
            material.use_nodes = True
        bsdf = material.node_tree.nodes.get('Principled BSDF')
        bsdf.inputs['Base Color'].default_value = (0.04, 0.45, 0.12, 1)
        grid.data.materials.append(material)
        camera_data = bpy.data.cameras.new('DevToolsCamera')
        camera = bpy.data.objects.new('DevToolsCamera', camera_data)
        scene.collection.objects.link(camera)
        camera.location = (2.4, -3.0, 3.0)
        camera.rotation_euler = (Vector((0, 0, 0)) - camera.location).to_track_quat('-Z', 'Y').to_euler()
        scene.camera = camera
        light_data = bpy.data.lights.new('DevToolsLight', 'AREA')
        light_data.energy = 400
        light = bpy.data.objects.new('DevToolsLight', light_data)
        scene.collection.objects.link(light)
        light.location = (0, 0, 4)
        scene.world = bpy.data.worlds.new('DevToolsWorld')
        scene.world.color = (0.03, 0.03, 0.03)
        scene.render.engine = 'CYCLES'
        scene.cycles.device = 'CPU'
        scene.cycles.samples = 4
        scene.render.threads_mode = 'FIXED'
        scene.render.threads = 2
        scene.render.resolution_x = scene.render.resolution_y = 32
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = 'PNG'
        scene.render.filepath = str(root / 'preview.png')
        check('CPU render', bpy.ops.render.render(write_still=True) == {'FINISHED'})
        image = bpy.data.images.load(str(root / 'preview.png'), check_existing=False)
        pixels = list(image.pixels)
        check('render dimensions', tuple(image.size) == (32, 32))
        check('render finite pixels', all(math.isfinite(x) for x in pixels))
        colors = [tuple(pixels[i:i + 3]) for i in range(0, len(pixels), 4)]
        background = colors[0]
        different = sum(max(abs(c[j] - background[j]) for j in range(3)) > 0.05 for c in colors)
        check('render spatial variation', 8 <= different <= len(colors) - 8,
              foregroundPixels=different, totalPixels=len(colors))
        bpy.data.images.remove(image)
        bpy.ops.object.select_all(action='DESELECT')
        grid.select_set(True)
        bpy.context.view_layer.objects.active = grid
        export = root / 'grid.obj'
        check('OBJ exporter available', bpy.ops.wm.obj_export.get_rna_type() is not None)
        check('OBJ export', bpy.ops.wm.obj_export(filepath=str(export), export_selected_objects=True,
                                               export_materials=False, forward_axis='Y', up_axis='Z') == {'FINISHED'})
        before_import = set(bpy.data.objects.keys())
        check('OBJ import', bpy.ops.wm.obj_import(filepath=str(export), forward_axis='Y', up_axis='Z') == {'FINISHED'})
        imported_names = set(bpy.data.objects.keys()) - before_import
        check('OBJ one imported object', len(imported_names) == 1)
        imported = bpy.data.objects[next(iter(imported_names))]
        check('OBJ topology roundtrip', len(imported.data.vertices) == 25 and len(imported.data.polygons) == 16)
        original_coords = sorted(tuple(round(float(x), 5) for x in (grid.matrix_world @ v.co)) for v in grid.data.vertices)
        imported_coords = sorted(tuple(round(float(x), 5) for x in (imported.matrix_world @ v.co)) for v in imported.data.vertices)
        check('OBJ coordinates roundtrip', original_coords == imported_coords)
        bpy.data.objects.remove(imported, do_unlink=True)
        blend = root / 'sample.blend'
        check('save blend', bpy.ops.wm.save_as_mainfile(filepath=str(blend), check_existing=False) == {'FINISHED'})
        report['reloadExpected'] = {'scene': scene.name, 'grid': grid.name, 'vertices': 25, 'faces': 16}
        report['artifacts'] = {p.name: {'sha256': digest(p), 'bytes': p.stat().st_size}
                               for p in (blend, root / 'preview.png', export)}
        report['status'] = 'awaiting-reload'
        (root / 'result.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    except Exception:
        report['error'] = traceback.format_exc()
        (root / 'result.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
        raise


def reload_scene(root):
    report_path = root / 'result.json'
    report = json.loads(report_path.read_text(encoding='utf-8'))
    try:
        if not report.get('nonce') or report['nonce'] != os.environ.get('DEVTOOLS_EDITOR_NONCE'):
            raise AssertionError('run nonce mismatch')
        if report['status'] != 'awaiting-reload':
            raise AssertionError('fresh initial Blender proof required')
        expected = report['reloadExpected']
        if digest(root / 'sample.blend') != report['artifacts']['sample.blend']['sha256']:
            raise AssertionError('saved blend identity changed')
        result = bpy.ops.wm.open_mainfile(filepath=str(root / 'sample.blend'), load_ui=False,
                                          use_scripts=False)
        scene = bpy.data.scenes[expected['scene']]
        grid = scene.objects[expected['grid']]
        if result != {'FINISHED'} or len(grid.data.vertices) != expected['vertices'] or len(grid.data.polygons) != expected['faces']:
            raise AssertionError('reopened scene topology')
        if scene.camera is None or scene.render.engine != 'CYCLES':
            raise AssertionError('reopened scene configuration')
        report['checks'].append({'name': 'separate-process blend reopen', 'passed': True})
        report['valid'] = True
        report['status'] = 'passed'
    except Exception:
        report['valid'] = False
        report['status'] = 'failed'
        report['error'] = traceback.format_exc()
        raise
    finally:
        report_path.write_text(json.dumps(report, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
