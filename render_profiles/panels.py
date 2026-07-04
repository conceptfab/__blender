"""Panele UI w zakladce Render Properties."""

import bpy

from . import profiles, version


class RENDER_UL_profiles(bpy.types.UIList):
    """Wiersz listy profili: edytowalna nazwa."""

    def draw_item(self, context, layout, data, item, icon,
                  active_data, active_propname):
        layout.prop(item, "name", text="", emboss=False, icon='RENDER_STILL')


class RENDER_PT_profiles(bpy.types.Panel):
    bl_label = "Render Profiles"
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = "render"

    def draw(self, context):
        layout = self.layout
        scene = context.scene

        row = layout.row()
        row.template_list(
            "RENDER_UL_profiles", "",
            scene, "render_profiles",
            scene, "render_profile_index",
            rows=3,
        )
        col = row.column(align=True)
        col.operator("render.add_profile", icon='ADD', text="")
        col.operator("render.remove_profile", icon='REMOVE', text="")
        col.separator()
        col.operator("render.export_profile", icon='EXPORT', text="")
        col.operator("render.import_profile", icon='IMPORT', text="")

        layout.prop(scene, "render_output_dir", text="Folder wyjsciowy")
        layout.prop(scene, "render_filename_template", text="Szablon nazwy")
        layout.operator("render.apply_profile", icon='FILE_REFRESH')

        layout.label(
            text="Render Profiles v{}".format(version.ADDON_VERSION),
            icon='INFO',
        )


class RENDER_PT_profile_edit(bpy.types.Panel):
    """Rozwijana sekcja edycji aktywnego profilu (zmiany zapisuja sie od razu)."""

    bl_label = "Edytuj profil"
    bl_parent_id = "RENDER_PT_profiles"
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = "render"
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, context):
        return profiles.active_profile(context.scene) is not None

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        item = profiles.active_profile(context.scene)
        if item is None:
            return
        layout.prop(item, "name", text="Nazwa")
        layout.prop(item, "description", text="Opis")
        layout.prop(item, "engine")
        layout.prop(item, "suffix", text="Sufiks pliku")
        layout.separator()
        layout.prop(item, "samples")
        layout.prop(item, "adaptive_threshold")
        layout.prop(item, "denoiser")
        layout.prop(item, "max_bounces")
        layout.separator()
        row = layout.row(align=True)
        row.prop(item, "resolution_x", text="Rozdzielczosc X")
        row.prop(item, "resolution_y", text="Y")
        layout.prop(item, "resolution_percentage")


classes = (
    RENDER_UL_profiles,
    RENDER_PT_profiles,
    RENDER_PT_profile_edit,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
