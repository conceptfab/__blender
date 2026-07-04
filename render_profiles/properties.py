"""Wlasciwosci sceny oraz odroczone (przez timer) stosowanie profilu."""

import bpy
from . import profiles

_pending_apply_scene_names = set()


class RenderProfileItem(bpy.types.PropertyGroup):
    # Wbudowane pole 'name' PropertyGroup sluzy jako etykieta profilu (uzywa go UIList).
    description: bpy.props.StringProperty(name="Opis", default="")
    engine: bpy.props.EnumProperty(
        name="Render Engine",
        items=[
            ('CYCLES', "Cycles", "Path tracing renderer"),
            ('BLENDER_EEVEE', "EEVEE", "Real-time renderer"),
        ],
        default='CYCLES',
    )
    device: bpy.props.EnumProperty(
        name="Device",
        items=[
            ('CPU', "CPU", "Render on CPU"),
            ('GPU', "GPU Compute", "Render on GPU"),
        ],
        default='GPU',
    )
    suffix: bpy.props.StringProperty(
        name="Sufiks pliku",
        default="render",
        description=(
            "Fragment nazwy pliku uzywany przez zmienna {suffix}; "
            "najlepiej bez spacji i znakow sciezki, np. work albo final"
        ),
    )
    use_preview_adaptive_sampling: bpy.props.BoolProperty(
        name="Viewport Noise Threshold", default=True,
    )
    preview_adaptive_threshold: bpy.props.FloatProperty(
        name="Viewport Noise Threshold", default=0.1, min=0.0, max=1.0, precision=4,
    )
    preview_samples: bpy.props.IntProperty(name="Viewport Max Samples", default=1024, min=1)
    preview_adaptive_min_samples: bpy.props.IntProperty(
        name="Viewport Min Samples", default=0, min=0,
    )
    use_preview_denoising: bpy.props.BoolProperty(name="Viewport Denoise", default=True)
    preview_denoiser: bpy.props.EnumProperty(
        name="Viewport Denoiser",
        items=[
            ('AUTO', "Automatic", "Choose denoiser automatically"),
            ('OPENIMAGEDENOISE', "OpenImageDenoise", "Denoiser CPU/GPU"),
            ('OPTIX', "OptiX", "Denoiser GPU (RTX; niedostepny na macOS)"),
        ],
        default='AUTO',
    )
    preview_denoising_input_passes: bpy.props.EnumProperty(
        name="Viewport Passes",
        items=[
            ('RGB', "None", "Color only"),
            ('RGB_ALBEDO', "Albedo", "Color and albedo"),
            ('RGB_ALBEDO_NORMAL', "Albedo and Normal", "Color, albedo and normal"),
        ],
        default='RGB_ALBEDO',
    )
    preview_denoising_prefilter: bpy.props.EnumProperty(
        name="Viewport Prefilter",
        items=[
            ('NONE', "None", "No prefilter"),
            ('FAST', "Fast", "Fast prefilter"),
            ('ACCURATE', "Accurate", "Accurate prefilter"),
        ],
        default='FAST',
    )
    preview_denoising_quality: bpy.props.EnumProperty(
        name="Viewport Quality",
        items=[
            ('HIGH', "High", "High quality"),
            ('BALANCED', "Balanced", "Balanced quality"),
            ('FAST', "Fast", "Fast quality"),
        ],
        default='BALANCED',
    )
    preview_denoising_start_sample: bpy.props.IntProperty(
        name="Viewport Start Sample", default=1, min=0,
    )
    preview_denoising_use_gpu: bpy.props.BoolProperty(
        name="Viewport Denoise Use GPU", default=True,
    )
    use_adaptive_sampling: bpy.props.BoolProperty(name="Render Noise Threshold", default=True)
    samples: bpy.props.IntProperty(name="Samples", default=256, min=1)
    adaptive_threshold: bpy.props.FloatProperty(
        name="Adaptive Threshold", default=0.02, min=0.0, max=1.0, precision=4,
    )
    adaptive_min_samples: bpy.props.IntProperty(name="Render Min Samples", default=0, min=0)
    time_limit: bpy.props.FloatProperty(name="Time Limit", default=0.0, min=0.0)
    use_denoising: bpy.props.BoolProperty(name="Render Denoise", default=True)
    denoiser: bpy.props.EnumProperty(
        name="Denoiser",
        items=[
            ('OPENIMAGEDENOISE', "OpenImageDenoise", "Denoiser CPU (wszystkie platformy)"),
            ('OPTIX', "OptiX", "Denoiser GPU (karty RTX; niedostepny na macOS)"),
        ],
        default='OPENIMAGEDENOISE',
    )
    denoising_input_passes: bpy.props.EnumProperty(
        name="Render Passes",
        items=[
            ('RGB', "None", "Color only"),
            ('RGB_ALBEDO', "Albedo", "Color and albedo"),
            ('RGB_ALBEDO_NORMAL', "Albedo and Normal", "Color, albedo and normal"),
        ],
        default='RGB_ALBEDO_NORMAL',
    )
    denoising_prefilter: bpy.props.EnumProperty(
        name="Render Prefilter",
        items=[
            ('NONE', "None", "No prefilter"),
            ('FAST', "Fast", "Fast prefilter"),
            ('ACCURATE', "Accurate", "Accurate prefilter"),
        ],
        default='ACCURATE',
    )
    denoising_quality: bpy.props.EnumProperty(
        name="Render Quality",
        items=[
            ('HIGH', "High", "High quality"),
            ('BALANCED', "Balanced", "Balanced quality"),
            ('FAST', "Fast", "Fast quality"),
        ],
        default='HIGH',
    )
    denoising_use_gpu: bpy.props.BoolProperty(name="Render Denoise Use GPU", default=True)
    use_light_tree: bpy.props.BoolProperty(name="Light Tree", default=True)
    light_sampling_threshold: bpy.props.FloatProperty(
        name="Light Threshold", default=0.01, min=0.0, precision=4,
    )
    sampling_pattern: bpy.props.EnumProperty(
        name="Pattern",
        items=[
            ('AUTOMATIC', "Automatic", "Choose sampling pattern automatically"),
            ('TABULATED_SOBOL', "Tabulated Sobol", "Tabulated Sobol sampling"),
            ('BLUE_NOISE', "Blue Noise", "Blue noise sampling"),
        ],
        default='AUTOMATIC',
    )
    seed: bpy.props.IntProperty(name="Seed", default=0, min=0)
    min_light_bounces: bpy.props.IntProperty(name="Min Light Bounces", default=0, min=0)
    min_transparent_bounces: bpy.props.IntProperty(
        name="Min Transparent Bounces", default=0, min=0,
    )
    use_sample_subset: bpy.props.BoolProperty(name="Sample Subset", default=False)
    sample_offset: bpy.props.IntProperty(name="Offset", default=0, min=0)
    sample_subset_length: bpy.props.IntProperty(name="Length", default=2048, min=1)
    resolution_x: bpy.props.IntProperty(name="Resolution X", default=2000, min=4)
    resolution_y: bpy.props.IntProperty(name="Resolution Y", default=2000, min=4)
    resolution_percentage: bpy.props.IntProperty(
        name="Resolution %", default=100, min=1, soft_max=100,
    )
    max_bounces: bpy.props.IntProperty(name="Max Bounces", default=8, min=0)


def _apply_active_profile():
    """Cel timera: stosuje aktywne profile scen, ktore wywolaly update."""
    scene_names = list(_pending_apply_scene_names)
    _pending_apply_scene_names.clear()
    if not scene_names and bpy.context.scene is not None:
        scene_names = [bpy.context.scene.name]
    for name in scene_names:
        scene = bpy.data.scenes.get(name)
        if scene is None:
            continue
        profiles.apply_profile(scene, profiles.active_profile(scene))
    return None  # None = nie powtarzaj


def _update(self, context):
    # Zapis ustawien renderu (resolution_x/y, filepath) wprost z callbacku
    # update bywa pomijany przez Blendera. Odraczamy zapis przez timer,
    # ktory wykonuje sie w bezpiecznym kontekscie juz po callbacku.
    if profiles._seeding:
        return
    scene = context.scene if context is not None else bpy.context.scene
    if scene is not None:
        _pending_apply_scene_names.add(scene.name)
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
    bpy.types.Scene.render_profiles_auto_apply_on_render = bpy.props.BoolProperty(
        name="Auto zastosuj profil przed renderem",
        default=True,
        description=(
            "W GUI stosuje aktywny profil przed renderem. W trybie background "
            "handler i tak nic nie nadpisuje, zeby nie lamac -o i render farm"
        ),
    )


def unregister():
    if bpy.app.timers.is_registered(_apply_active_profile):
        bpy.app.timers.unregister(_apply_active_profile)
    _pending_apply_scene_names.clear()
    del bpy.types.Scene.render_profiles_auto_apply_on_render
    del bpy.types.Scene.render_filename_template
    del bpy.types.Scene.render_output_dir
    del bpy.types.Scene.render_profile_index
    del bpy.types.Scene.render_profiles
    bpy.utils.unregister_class(RenderProfileItem)
