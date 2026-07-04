"""Wlasciwosci sceny oraz odroczone (przez timer) stosowanie profilu."""

import bpy
from . import profiles


class RenderProfileItem(bpy.types.PropertyGroup):
    # Wbudowane pole 'name' PropertyGroup sluzy jako etykieta profilu (uzywa go UIList).
    description: bpy.props.StringProperty(name="Opis", default="")
    engine: bpy.props.EnumProperty(
        name="Render Engine",
        items=[
            ('CYCLES', "Cycles", "Path tracing renderer"),
            ('BLENDER_EEVEE_NEXT', "EEVEE", "Real-time renderer"),
            ('BLENDER_WORKBENCH', "Workbench", "Viewport/workbench renderer"),
        ],
        default='CYCLES',
    )
    suffix: bpy.props.StringProperty(
        name="Sufiks pliku",
        default="render",
        description="Doklejany do nazwy pliku wyjsciowego: <projekt>_<sufiks>",
    )
    samples: bpy.props.IntProperty(name="Samples", default=256, min=1)
    adaptive_threshold: bpy.props.FloatProperty(
        name="Adaptive Threshold", default=0.02, min=0.0, max=1.0, precision=4,
    )
    denoiser: bpy.props.EnumProperty(
        name="Denoiser",
        items=[
            ('OPENIMAGEDENOISE', "OpenImageDenoise", "Denoiser CPU (wszystkie platformy)"),
            ('OPTIX', "OptiX", "Denoiser GPU (karty RTX; niedostepny na macOS)"),
        ],
        default='OPENIMAGEDENOISE',
    )
    resolution_x: bpy.props.IntProperty(name="Resolution X", default=2000, min=4)
    resolution_y: bpy.props.IntProperty(name="Resolution Y", default=2000, min=4)
    resolution_percentage: bpy.props.IntProperty(
        name="Resolution %", default=100, min=1, soft_max=100,
    )
    max_bounces: bpy.props.IntProperty(name="Max Bounces", default=8, min=0)


def _apply_active_profile():
    """Cel timera: stosuje aktywny profil i konczy sie jednorazowo."""
    scene = bpy.context.scene
    if scene is not None:
        profiles.apply_profile(scene, profiles.active_profile(scene))
    return None  # None = nie powtarzaj


def _update(self, context):
    # Zapis ustawien renderu (resolution_x/y, filepath) wprost z callbacku
    # update bywa pomijany przez Blendera. Odraczamy zapis przez timer,
    # ktory wykonuje sie w bezpiecznym kontekscie juz po callbacku.
    if profiles._seeding:
        return
    if not bpy.app.timers.is_registered(_apply_active_profile):
        bpy.app.timers.register(_apply_active_profile, first_interval=0.0)


def register():
    bpy.utils.register_class(RenderProfileItem)
    bpy.types.Scene.render_profiles = bpy.props.CollectionProperty(
        type=RenderProfileItem,
        name="Profile renderu",
    )
    bpy.types.Scene.render_profile_index = bpy.props.IntProperty(
        name="Aktywny profil",
        default=0,
        update=_update,
    )
    bpy.types.Scene.render_output_dir = bpy.props.StringProperty(
        name="Folder wyjsciowy",
        subtype='DIR_PATH',
        default="",
        description="Katalog docelowy renderow. Pusty = katalog pliku .blend",
        update=_update,
    )
    bpy.types.Scene.render_filename_template = bpy.props.StringProperty(
        name="Szablon nazwy pliku",
        default=profiles.DEFAULT_FILENAME_TEMPLATE,
        description=(
            "Szablon nazwy pliku wyjsciowego. Zmienne: {blend_name} = nazwa "
            "pliku .blend, {resX}/{resY} = rozdzielczosc profilu, {preset} = "
            "nazwa profilu, {suffix} = sufiks profilu. Nieznane zmienne "
            "zostaja w nazwie bez zmian"
        ),
        update=_update,
    )


def unregister():
    if bpy.app.timers.is_registered(_apply_active_profile):
        bpy.app.timers.unregister(_apply_active_profile)
    del bpy.types.Scene.render_filename_template
    del bpy.types.Scene.render_output_dir
    del bpy.types.Scene.render_profile_index
    del bpy.types.Scene.render_profiles
    bpy.utils.unregister_class(RenderProfileItem)
