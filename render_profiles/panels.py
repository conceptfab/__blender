"""Panele UI w zakladce Render Properties."""

import bpy

from . import profiles, version


def _active_item(context):
    return profiles.active_profile(context.scene)


def _profile_layout(layout):
    layout.use_property_split = True
    layout.use_property_decorate = False
    return layout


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

        layout.operator("render.apply_profile", icon='FILE_REFRESH')
        layout.label(
            text="Render Profiles v{}".format(version.ADDON_VERSION),
            icon='INFO',
        )


class RENDER_PT_profile_output(bpy.types.Panel):
    bl_label = "Output"
    bl_parent_id = "RENDER_PT_profiles"
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = "render"

    def draw(self, context):
        layout = _profile_layout(self.layout)
        scene = context.scene
        layout.prop(scene, "render_output_dir", text="Folder wyjsciowy")
        layout.prop(scene, "render_filename_template", text="Szablon nazwy")
        layout.prop(scene, "render_profiles_auto_apply_on_render")
        layout.label(
            text="Zmienne: {blend_name}, {resX}, {resY}, {preset}, {suffix}",
            icon='INFO',
        )


class RENDER_PT_profile_edit(bpy.types.Panel):
    """Kontener podsekcji edycji aktywnego profilu."""

    bl_label = "Edytuj profil"
    bl_parent_id = "RENDER_PT_profiles"
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = "render"

    @classmethod
    def poll(cls, context):
        return _active_item(context) is not None

    def draw(self, context):
        self.layout.label(text="Zmiany zapisuja sie w aktywnym profilu", icon='INFO')


class RENDER_PT_profile_basic(bpy.types.Panel):
    bl_label = "Podstawowe"
    bl_parent_id = "RENDER_PT_profile_edit"
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = "render"

    @classmethod
    def poll(cls, context):
        return _active_item(context) is not None

    def draw(self, context):
        layout = _profile_layout(self.layout)
        item = _active_item(context)
        layout.prop(item, "name", text="Nazwa")
        layout.prop(item, "description", text="Opis")
        layout.prop(item, "engine")
        layout.prop(item, "device")
        layout.prop(item, "suffix", text="Sufiks pliku")
        layout.label(
            text="Sufiks trafia do {suffix}, np. work albo final",
            icon='INFO',
        )
        if item.engine == 'BLENDER_EEVEE':
            layout.label(
                text="EEVEE: profil ustawia engine, output i rozdzielczosc",
                icon='INFO',
            )


class RENDER_PT_profile_cycles_viewport(bpy.types.Panel):
    bl_label = "Cycles Viewport"
    bl_parent_id = "RENDER_PT_profile_edit"
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = "render"
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, context):
        item = _active_item(context)
        return item is not None and item.engine == 'CYCLES'

    def draw(self, context):
        layout = _profile_layout(self.layout)
        item = _active_item(context)

        layout.label(text="Sampling")
        layout.prop(item, "use_preview_adaptive_sampling")
        layout.prop(item, "preview_adaptive_threshold")
        layout.prop(item, "preview_samples")
        layout.prop(item, "preview_adaptive_min_samples")

        layout.separator()
        layout.label(text="Denoise")
        layout.prop(item, "use_preview_denoising")
        layout.prop(item, "preview_denoiser")
        layout.prop(item, "preview_denoising_input_passes")
        layout.prop(item, "preview_denoising_prefilter")
        layout.prop(item, "preview_denoising_quality")
        layout.prop(item, "preview_denoising_start_sample")
        layout.prop(item, "preview_denoising_use_gpu")


class RENDER_PT_profile_cycles_render(bpy.types.Panel):
    bl_label = "Cycles Render"
    bl_parent_id = "RENDER_PT_profile_edit"
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = "render"

    @classmethod
    def poll(cls, context):
        item = _active_item(context)
        return item is not None and item.engine == 'CYCLES'

    def draw(self, context):
        layout = _profile_layout(self.layout)
        item = _active_item(context)

        layout.label(text="Sampling")
        layout.prop(item, "use_adaptive_sampling")
        layout.prop(item, "samples")
        layout.prop(item, "adaptive_threshold")
        layout.prop(item, "adaptive_min_samples")
        layout.prop(item, "time_limit")

        layout.separator()
        layout.label(text="Denoise")
        layout.prop(item, "use_denoising")
        layout.prop(item, "denoiser")
        layout.prop(item, "denoising_input_passes")
        layout.prop(item, "denoising_prefilter")
        layout.prop(item, "denoising_quality")
        layout.prop(item, "denoising_use_gpu")


class RENDER_PT_profile_cycles_lights(bpy.types.Panel):
    bl_label = "Cycles Lights"
    bl_parent_id = "RENDER_PT_profile_edit"
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = "render"
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, context):
        item = _active_item(context)
        return item is not None and item.engine == 'CYCLES'

    def draw(self, context):
        layout = _profile_layout(self.layout)
        item = _active_item(context)
        layout.prop(item, "use_light_tree")
        layout.prop(item, "light_sampling_threshold")


class RENDER_PT_profile_cycles_advanced(bpy.types.Panel):
    bl_label = "Cycles Advanced"
    bl_parent_id = "RENDER_PT_profile_edit"
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = "render"
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, context):
        item = _active_item(context)
        return item is not None and item.engine == 'CYCLES'

    def draw(self, context):
        layout = _profile_layout(self.layout)
        item = _active_item(context)
        layout.prop(item, "sampling_pattern")
        layout.prop(item, "seed")
        layout.prop(item, "min_light_bounces")
        layout.prop(item, "min_transparent_bounces")
        layout.prop(item, "max_bounces")
        layout.separator()
        layout.prop(item, "use_sample_subset")
        layout.prop(item, "sample_offset")
        layout.prop(item, "sample_subset_length")


class RENDER_PT_profile_resolution(bpy.types.Panel):
    bl_label = "Resolution"
    bl_parent_id = "RENDER_PT_profile_edit"
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = "render"
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, context):
        return _active_item(context) is not None

    def draw(self, context):
        layout = _profile_layout(self.layout)
        item = _active_item(context)
        row = layout.row(align=True)
        row.prop(item, "resolution_x", text="X")
        row.prop(item, "resolution_y", text="Y")
        layout.prop(item, "resolution_percentage")


classes = (
    RENDER_UL_profiles,
    RENDER_PT_profiles,
    RENDER_PT_profile_output,
    RENDER_PT_profile_edit,
    RENDER_PT_profile_basic,
    RENDER_PT_profile_cycles_viewport,
    RENDER_PT_profile_cycles_render,
    RENDER_PT_profile_cycles_lights,
    RENDER_PT_profile_cycles_advanced,
    RENDER_PT_profile_resolution,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
