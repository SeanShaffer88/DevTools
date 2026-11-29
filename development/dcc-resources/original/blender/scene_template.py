"""Original MIT explicit Blender background scene setup, no file I/O.

Invoke build_scene() deliberately inside Blender; importing does nothing.
https://docs.blender.org/api/5.2/bpy.types.BlendDataScenes.html#bpy.types.BlendDataScenes.new
https://docs.blender.org/api/5.2/bpy.types.Scene.html
"""


def build_scene(bpy):
    """Create a NEW scene; never erase or save the user's current scene."""
    scene = bpy.data.scenes.new('DevToolsAssetPreview')
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    scene.render.resolution_x = 640
    scene.render.resolution_y = 480
    scene.render.resolution_percentage = 100
    return scene
