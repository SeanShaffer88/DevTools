# Runs INSIDE Blender:  blender -b model.blend --python bake_sprites.py -- \
#     --out DIR --width 128 --height 128 --directions 1 --engine BLENDER_EEVEE_NEXT
#
# Renders every frame of every action (or the scene frame range) from N
# camera angles around the subject into DIR as f<frame>_d<dir>.png files.
# The packer then tiles those PNGs into the sprite sheet — Blender's Python
# has no Pillow, so sheet tiling deliberately happens outside Blender.
import math
import os
import sys

import bpy
from mathutils import Vector


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    args = {"out": "frames", "width": 128, "height": 128, "directions": 1,
            "engine": "BLENDER_EEVEE_NEXT"}
    it = iter(range(len(argv)))
    for i in it:
        if argv[i].startswith("--") and i + 1 < len(argv):
            args[argv[i][2:]] = argv[i + 1]
            next(it, None)
    args["width"] = int(args["width"]); args["height"] = int(args["height"])
    args["directions"] = int(args["directions"])
    return args


def frame_subject(camera_rig, subject):
    """Point the camera rig at the subject's bounding-box center."""
    if subject is None:
        return
    corners = [subject.matrix_world @ Vector(c) for c in subject.bound_box]
    center = sum(corners, Vector()) / len(corners)
    camera_rig.location = center


def main():
    args = parse_args()
    os.makedirs(args["out"], exist_ok=True)
    scene = bpy.context.scene
    try:
        scene.render.engine = args["engine"]
    except Exception:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = args["width"]
    scene.render.resolution_y = args["height"]
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    meshes = [o for o in scene.objects if o.type == "MESH"]
    subject = meshes[0] if meshes else None

    # camera on a turntable rig so `directions` angles can be rendered
    if not any(o.type == "CAMERA" for o in scene.objects):
        bpy.ops.object.camera_add()
    cam = next(o for o in scene.objects if o.type == "CAMERA")
    scene.camera = cam
    if not any(o.type == "LIGHT" for o in scene.objects):
        bpy.ops.object.light_add(type="SUN")

    start, end = scene.frame_start, scene.frame_end
    for direction in range(args["directions"]):
        ang = 2 * math.pi * direction / max(1, args["directions"])
        radius = 6.0
        cam.location = (radius * math.sin(ang), -radius * math.cos(ang), 2.5)
        cam.rotation_euler = (math.radians(65), 0, ang)
        frame_subject(cam, subject)
        for frame in range(start, end + 1):
            scene.frame_set(frame)
            scene.render.filepath = os.path.join(
                args["out"], "f%04d_d%d.png" % (frame, direction))
            bpy.ops.render.render(write_still=True)
    print("BAKE_DONE", args["out"])


if __name__ == "__main__":
    main()
