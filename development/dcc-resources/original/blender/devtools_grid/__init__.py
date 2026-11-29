"""Original MIT Blender 5.2 adapter; engine execution remains unverified.

Copy asset_mesh.py alongside this file before installing this add-on folder.
Uses explicit data API, never global bpy.ops state or file writes.
Source: Blender's pinned scripts/templates_py/addon_add_object.py and
https://docs.blender.org/api/5.2/bpy.types.Mesh.html#bpy.types.Mesh.from_pydata
"""
bl_info = {'name': 'DevTools bounded grid', 'author': 'Sean Shaffer',
           'version': (1, 0, 0), 'blender': (5, 2, 0), 'category': 'Add Mesh'}

import bpy
from .asset_mesh import grid


class DEVTOOLS_OT_grid(bpy.types.Operator):
    bl_idname = 'mesh.devtools_grid'
    bl_label = 'DevTools Grid'
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        vertices, faces = grid()
        mesh = bpy.data.meshes.new('DevToolsGridMesh')
        obj = None
        try:
            mesh.from_pydata(vertices, [], faces)
            mesh.update()
            obj = bpy.data.objects.new('DevToolsGrid', mesh)
            context.collection.objects.link(obj)
        except Exception:
            if obj is not None:
                bpy.data.objects.remove(obj, do_unlink=True)
            if mesh.users == 0:
                bpy.data.meshes.remove(mesh)
            raise
        return {'FINISHED'}


def register():
    bpy.utils.register_class(DEVTOOLS_OT_grid)


def unregister():
    bpy.utils.unregister_class(DEVTOOLS_OT_grid)
