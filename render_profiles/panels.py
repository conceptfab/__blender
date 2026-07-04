"""Panel UI w zakladce Render Properties."""

import bpy


class RENDER_PT_profiles(bpy.types.Panel):
    bl_label = "Render Profiles"
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = "render"

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        layout.prop(scene, "render_profile", text="Profil")
        layout.prop(scene, "render_output_dir", text="Folder wyjsciowy")
        layout.operator("render.apply_profile", icon='FILE_REFRESH')


classes = (
    RENDER_PT_profiles,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
