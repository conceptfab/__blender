"""Operatory dodatku."""

import bpy
from . import profiles


class RENDER_OT_apply_profile(bpy.types.Operator):
    bl_idname = "render.apply_profile"
    bl_label = "Zastosuj profil"
    bl_description = "Wymusza ponowne zastosowanie aktywnego profilu"

    def execute(self, context):
        profiles.apply_profile(context.scene, context.scene.render_profile)
        return {'FINISHED'}


classes = (
    RENDER_OT_apply_profile,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
