"""Original MIT tests; no bpy/Unity engine mocks or runtime claims."""
import importlib.util
from pathlib import Path
import unittest

REPO = Path(__file__).resolve().parents[2]
MESH = REPO / 'development/dcc-resources/original/blender/asset_mesh.py'
spec = importlib.util.spec_from_file_location('devtools_asset_mesh', MESH)
mesh = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mesh)


class MeshTests(unittest.TestCase):
    def test_grid_bounds_and_winding(self):
        vertices, faces = mesh.grid(2, 4)
        self.assertEqual(mesh.mesh_summary(vertices, faces),
                         {'vertices': 25, 'faces': 16, 'bounds': [[-1, 1], [-1, 1], [0, 0]]})
        for a, b, c, _ in faces:
            va, vb, vc = vertices[a], vertices[b], vertices[c]
            self.assertGreater((vb[0] - va[0]) * (vc[1] - va[1]) - (vb[1] - va[1]) * (vc[0] - va[0]), 0)

    def test_size_and_count_boundaries(self):
        self.assertEqual(len(mesh.grid(1, 1)[0]), 4)
        self.assertEqual(len(mesh.grid(1, 128)[0]), 16641)
        for value in (0, -1, 10001, 10**1000, float('nan'), float('inf'), True, '2'):
            with self.subTest(value=value), self.assertRaises(ValueError): mesh.grid(value, 4)
        for value in (0, -1, 129, True, 1.5, '4'):
            with self.subTest(value=value), self.assertRaises(ValueError): mesh.grid(2, value)

    def test_summary_rejects_bad_meshes(self):
        for vertices, faces in (([], []), ([(float('nan'), 0, 0)], []), ([(0, 0)], []),
                                ([(0, 0, 0)], [(0, 1, 2)]), ([(0, 0, 0)], [(0, 0)]),
                                ([(0, 0, 0)], [(True, 0, 0)]), ([(True, 0, 0)], []),
                                ([('1', 0, 0)], []), ([(10**1000, 0, 0)], [])):
            with self.subTest(vertices=vertices, faces=faces), self.assertRaises(ValueError):
                mesh.mesh_summary(vertices, faces)


if __name__ == '__main__': unittest.main()
