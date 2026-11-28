import importlib.util
import unittest
from pathlib import Path

PATH = Path(__file__).parents[1] / 'samples/godot-physics/prepare.py'


class PhysicsPreparationTests(unittest.TestCase):
    def test_exact_selected_templates(self):
        spec = importlib.util.spec_from_file_location('physics_prepare', PATH)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertTrue(module.selected_template('templates/windows_release_x86_64.exe'))
        self.assertTrue(module.selected_template('templates/windows_debug_x86_64.exe'))
        self.assertFalse(module.selected_template('templates/android_debug.apk'))
        self.assertFalse(module.selected_template('templates/windows_release_arm64.exe'))


if __name__ == '__main__':
    unittest.main()
