"""3D-to-2D Diff & Regressions Packer.

Watches .blend sources, compares newly baked 2D sprite sheets against the
previous build (changed frames, cropping shifts, palette drift) and only
promotes a sheet over the asset your Godot scenes point to when it passes.
"""

__version__ = "1.0.0"
__all__ = ["__version__"]
