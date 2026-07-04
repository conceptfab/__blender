"""Operatory dodatku."""

import bpy
from . import profiles


class RENDER_OT_apply_profile(bpy.types.Operator):
    bl_idname = "render.apply_profile"
    bl_label = "Zastosuj profil"
    bl_description = "Wymusza ponowne zastosowanie aktywnego profilu"

    def execute(self, context):
        item = profiles.active_profile(context.scene)
        if item is None:
            self.report({'WARNING'}, "Brak aktywnego profilu")
            return {'CANCELLED'}
        profiles.apply_profile(context.scene, item)
        return {'FINISHED'}


class RENDER_OT_add_profile(bpy.types.Operator):
    bl_idname = "render.add_profile"
    bl_label = "Nowy profil"
    bl_description = "Tworzy nowy profil na bazie aktualnych ustawien renderu sceny"

    def execute(self, context):
        scene = context.scene
        c = scene.cycles
        r = scene.render
        item = scene.render_profiles.add()
        item.name = "Profil {}".format(len(scene.render_profiles))
        item.description = "Profil z aktualnych ustawien"
        item.engine = r.engine
        item.suffix = "custom"
        item.samples = c.samples
        item.adaptive_threshold = c.adaptive_threshold
        item.denoiser = c.denoiser
        item.resolution_x = r.resolution_x
        item.resolution_y = r.resolution_y
        item.resolution_percentage = r.resolution_percentage
        item.max_bounces = c.max_bounces
        scene.render_profile_index = len(scene.render_profiles) - 1
        return {'FINISHED'}


class RENDER_OT_remove_profile(bpy.types.Operator):
    bl_idname = "render.remove_profile"
    bl_label = "Usun profil"
    bl_description = "Usuwa aktywny profil z listy"

    @classmethod
    def poll(cls, context):
        return len(context.scene.render_profiles) > 0

    def execute(self, context):
        scene = context.scene
        index = scene.render_profile_index
        if not (0 <= index < len(scene.render_profiles)):
            return {'CANCELLED'}
        scene.render_profiles.remove(index)
        scene.render_profile_index = max(
            0, min(index, len(scene.render_profiles) - 1)
        )
        return {'FINISHED'}


classes = (
    RENDER_OT_apply_profile,
    RENDER_OT_add_profile,
    RENDER_OT_remove_profile,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
