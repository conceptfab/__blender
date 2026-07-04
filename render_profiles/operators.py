"""Operatory dodatku."""

import json

import bpy
from bpy_extras.io_utils import ExportHelper, ImportHelper

from . import profiles


def _next_profile_name(scene):
    """Pierwsza wolna nazwa Profil N, zaczynajac od obecnego rozmiaru + 1."""
    names = {item.name for item in scene.render_profiles}
    number = len(scene.render_profiles) + 1
    while "Profil {}".format(number) in names:
        number += 1
    return "Profil {}".format(number)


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
        name = _next_profile_name(scene)
        item = scene.render_profiles.add()
        item.name = name
        item.description = "Profil z aktualnych ustawien"
        item.suffix = "custom"
        profiles.copy_scene_settings_to_profile(item, scene)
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


class RENDER_OT_export_profile(bpy.types.Operator, ExportHelper):
    bl_idname = "render.export_profile"
    bl_label = "Eksportuj profil JSON"
    bl_description = "Eksportuje aktywny profil renderu do pliku JSON"

    filename_ext = ".json"
    filter_glob: bpy.props.StringProperty(default="*.json", options={'HIDDEN'})

    def execute(self, context):
        item = profiles.active_profile(context.scene)
        if item is None:
            self.report({'WARNING'}, "Brak aktywnego profilu")
            return {'CANCELLED'}
        data = profiles.profile_to_json_data(item)
        try:
            with open(self.filepath, "w", encoding="utf-8") as handle:
                json.dump(data, handle, ensure_ascii=False, indent=2, sort_keys=True)
                handle.write("\n")
        except OSError as exc:
            self.report({'ERROR'}, "Nie mozna zapisac JSON: {}".format(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


class RENDER_OT_import_profile(bpy.types.Operator, ImportHelper):
    bl_idname = "render.import_profile"
    bl_label = "Importuj profil JSON"
    bl_description = "Importuje profil renderu z JSON jako nowy profil"

    filename_ext = ".json"
    filter_glob: bpy.props.StringProperty(default="*.json", options={'HIDDEN'})

    def execute(self, context):
        try:
            with open(self.filepath, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            profile_data = profiles.profile_from_json_data(data)
        except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
            self.report({'WARNING'}, "Nie mozna zaimportowac JSON: {}".format(exc))
            return {'CANCELLED'}

        scene = context.scene
        index = len(scene.render_profiles)
        item = scene.render_profiles.add()
        try:
            profiles.profile_from_dict(item, profile_data)
        except (TypeError, ValueError) as exc:
            scene.render_profiles.remove(index)
            self.report({'WARNING'}, "Nie mozna zaimportowac JSON: {}".format(exc))
            return {'CANCELLED'}
        scene.render_profile_index = len(scene.render_profiles) - 1
        return {'FINISHED'}


classes = (
    RENDER_OT_apply_profile,
    RENDER_OT_add_profile,
    RENDER_OT_remove_profile,
    RENDER_OT_export_profile,
    RENDER_OT_import_profile,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
