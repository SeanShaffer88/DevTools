"""Output formats: JSON manifest, Godot resources and the HTML inspector."""

from .godot_gd import write_gdscript, write_godot_addon
from .godot_tres import write_sprite_frames
from .html_report import write_html_report
from .json_manifest import build_manifest, write_manifest

__all__ = [
    "build_manifest",
    "write_manifest",
    "write_sprite_frames",
    "write_gdscript",
    "write_godot_addon",
    "write_html_report",
]
