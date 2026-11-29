"""Consume the real extracted module without importing the engine adapter."""
import importlib.util
from pathlib import Path
import sys
import tomllib

path = Path(sys.argv[1]).resolve(strict=True)
manifest = tomllib.loads((path.parent / 'blender_manifest.toml').read_text())
if (manifest['id'] != 'devtools_grid' or manifest['schema_version'] != '1.0.0' or
        manifest['type'] != 'add-on' or manifest['blender_version_min'] != '5.2.0' or
        manifest['license'] != ['SPDX:MIT']):
    raise ValueError('Packed extension descriptor differs')
spec = importlib.util.spec_from_file_location('packed_asset_mesh', path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
vertices, faces = module.grid(4, 8)
summary = module.mesh_summary(vertices, faces)
if summary != {'vertices': 81, 'faces': 64, 'bounds': [[-2, 2], [-2, 2], [0, 0]]}:
    raise ValueError('Packed mesh fixture differed')
print('PACKED_MESH_PASS vertices=81 faces=64')
