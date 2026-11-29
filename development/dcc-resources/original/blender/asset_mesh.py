"""Original MIT, engine-independent bounded mesh data for Blender adapters.

Coordinates are metres, right-handed Z-up. No bpy import, files or side effects.
"""
import math


def _finite_number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def grid(size=2.0, divisions=4):
    """Return (vertices, quad faces); reject unbounded or non-finite inputs."""
    if isinstance(divisions, bool) or not isinstance(divisions, int) or not 1 <= divisions <= 128:
        raise ValueError('divisions must be an integer in 1..128')
    if not _finite_number(size) or not 0 < size <= 10000:
        raise ValueError('size must be finite metres in (0, 10000]')
    vertices = [(size * (x / divisions - .5), size * (y / divisions - .5), 0.0)
                for y in range(divisions + 1) for x in range(divisions + 1)]
    faces = []
    width = divisions + 1
    for y in range(divisions):
        for x in range(divisions):
            a = y * width + x
            faces.append((a, a + 1, a + 1 + width, a + width))
    return vertices, faces


def mesh_summary(vertices, faces):
    """Validate a small indexed mesh and return JSON-safe bounds/counts."""
    if not vertices or len(vertices) > 20000 or len(faces) > 20000:
        raise ValueError('mesh budget exceeded or empty')
    if any(len(v) != 3 or any(not _finite_number(c) for c in v) for v in vertices):
        raise ValueError('invalid vertex')
    if any(len(f) < 3 or len(f) > 32 or any(type(i) is not int or i < 0 or i >= len(vertices) for i in f) for f in faces):
        raise ValueError('invalid face indices')
    return {'vertices': len(vertices), 'faces': len(faces),
            'bounds': [[min(v[a] for v in vertices), max(v[a] for v in vertices)] for a in range(3)]}
