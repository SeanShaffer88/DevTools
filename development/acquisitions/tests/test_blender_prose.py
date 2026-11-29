import importlib.util
from pathlib import Path
import unittest

path = Path(__file__).resolve().parents[1] / 'prepare_blender_prose.py'
spec = importlib.util.spec_from_file_location('blender_prose_adapter', path)
adapter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(adapter)


class ManualProseTests(unittest.TestCase):
    def test_python_and_image_directives_and_their_bodies_are_omitted(self):
        raw = b'Topic\n=====\n\nReviewed explanation.\n\n.. code-block:: python\n\n   import bpy\n   bpy.ops.wm.save_as_mainfile()\n\n.. figure:: /images/logo.png\n   :width: 200px\n\n   Caption.\n\nClosing explanation.\n'
        stored, stats = adapter.adapt(raw)
        self.assertIn(b'Reviewed explanation.', stored)
        self.assertIn(b'Closing explanation.', stored)
        for excluded in (b'import bpy', b'bpy.ops', b'logo.png', b'Caption', b'code-block'):
            self.assertNotIn(excluded, stored)
        self.assertEqual(stats['omittedDirectiveLines'], 2)

    def test_inline_literals_roles_and_unindented_code_are_not_preserved(self):
        raw = b'Use ``bpy.context`` or :py:class:`bpy.types.Operator`.\nimport bpy\ndef run():\n    pass\nPlain prose.\n'
        stored, _ = adapter.adapt(raw)
        self.assertNotIn(b'bpy', stored)
        self.assertNotIn(b'`', stored)
        self.assertIn(b'Plain prose.', stored)

    def test_size_and_invalid_utf8_are_rejected(self):
        with self.assertRaises(ValueError):
            adapter.adapt(b'x' * (1024 * 1024 + 1))
        with self.assertRaises(UnicodeDecodeError):
            adapter.adapt(b'\xff')
