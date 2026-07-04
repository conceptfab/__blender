"""Dane domyslnych profili renderu oraz logika ich zastosowania.

Profile sa przechowywane w kolekcji sceny (Scene.render_profiles, per plik
.blend) — patrz properties.py. Tutaj: dane zasiewu, dostep do aktywnego
profilu i zapis ustawien do sceny. Zadnej logiki UI ani rejestracji klas.
"""

import bpy
import os
import re

# Dane zasiewu: kopiowane do kolekcji sceny, gdy jest pusta (nowy plik .blend).
# Klucze odpowiadaja 1:1 polom RenderProfileItem w properties.py.
DEFAULT_PROFILES = [
    {
        "name": "Draft",
        "description": "Szybki podglad - 1500x1500",
        "engine": 'CYCLES',
        "suffix": "draft",
        "samples": 16,
        "adaptive_threshold": 0.1,
        "denoiser": 'OPTIX',
        "resolution_x": 1500,
        "resolution_y": 1500,
        "resolution_percentage": 100,
        "max_bounces": 4,
    },
    {
        "name": "Work",
        "description": "Jakosc robocza - 2000x2000",
        "engine": 'CYCLES',
        "suffix": "work",
        "samples": 256,
        "adaptive_threshold": 0.02,
        "denoiser": 'OPENIMAGEDENOISE',
        "resolution_x": 2000,
        "resolution_y": 2000,
        "resolution_percentage": 100,
        "max_bounces": 8,
    },
    {
        "name": "Production",
        "description": "Render finalny - 4000x4000",
        "engine": 'CYCLES',
        "suffix": "final",
        "samples": 1024,
        "adaptive_threshold": 0.005,
        "denoiser": 'OPENIMAGEDENOISE',
        "resolution_x": 4000,
        "resolution_y": 4000,
        "resolution_percentage": 100,
        "max_bounces": 12,
    },
]

PROFILE_FIELDS = (
    "name",
    "description",
    "engine",
    "device",
    "suffix",
    "use_preview_adaptive_sampling",
    "preview_adaptive_threshold",
    "preview_samples",
    "preview_adaptive_min_samples",
    "use_preview_denoising",
    "preview_denoiser",
    "preview_denoising_input_passes",
    "preview_denoising_prefilter",
    "preview_denoising_quality",
    "preview_denoising_start_sample",
    "preview_denoising_use_gpu",
    "use_adaptive_sampling",
    "samples",
    "adaptive_threshold",
    "adaptive_min_samples",
    "time_limit",
    "use_denoising",
    "denoiser",
    "denoising_input_passes",
    "denoising_prefilter",
    "denoising_quality",
    "denoising_use_gpu",
    "use_light_tree",
    "light_sampling_threshold",
    "sampling_pattern",
    "seed",
    "min_light_bounces",
    "min_transparent_bounces",
    "use_sample_subset",
    "sample_offset",
    "sample_subset_length",
    "resolution_x",
    "resolution_y",
    "resolution_percentage",
    "max_bounces",
)
PROFILE_JSON_SCHEMA = "render_profiles.profile"
PROFILE_JSON_VERSION = 2
DEFAULT_PROFILE_FIELD_VALUES = {
    "name": "Profil",
    "description": "",
    "engine": 'CYCLES',
    "device": 'GPU',
    "suffix": "render",
    "use_preview_adaptive_sampling": True,
    "preview_adaptive_threshold": 0.1,
    "preview_samples": 1024,
    "preview_adaptive_min_samples": 0,
    "use_preview_denoising": True,
    "preview_denoiser": 'AUTO',
    "preview_denoising_input_passes": 'RGB_ALBEDO',
    "preview_denoising_prefilter": 'FAST',
    "preview_denoising_quality": 'BALANCED',
    "preview_denoising_start_sample": 1,
    "preview_denoising_use_gpu": True,
    "use_adaptive_sampling": True,
    "samples": 256,
    "adaptive_threshold": 0.02,
    "adaptive_min_samples": 0,
    "time_limit": 0.0,
    "use_denoising": True,
    "denoiser": 'OPENIMAGEDENOISE',
    "denoising_input_passes": 'RGB_ALBEDO_NORMAL',
    "denoising_prefilter": 'ACCURATE',
    "denoising_quality": 'HIGH',
    "denoising_use_gpu": True,
    "use_light_tree": True,
    "light_sampling_threshold": 0.01,
    "sampling_pattern": 'AUTOMATIC',
    "seed": 0,
    "min_light_bounces": 0,
    "min_transparent_bounces": 0,
    "use_sample_subset": False,
    "sample_offset": 0,
    "sample_subset_length": 2048,
    "resolution_x": 2000,
    "resolution_y": 2000,
    "resolution_percentage": 100,
    "max_bounces": 8,
}

# Indeks profilu aktywnego po zasiewie (1 = Work).
DEFAULT_PROFILE_INDEX = 1

# Ustawiane na czas zasiewu: properties._update pomija wtedy planowanie
# apply, zeby otwarcie starego pliku nie nadpisalo jego ustawien renderu.
_seeding = False

# Domyslny szablon nazwy pliku - odtwarza historyczne zachowanie <projekt>_<sufiks>.
DEFAULT_FILENAME_TEMPLATE = "{blend_name}_{suffix}"

# Zmienna w szablonie: {nazwa} (litery/cyfry/podkreslenia, nie zaczyna sie cyfra).
_VAR_RE = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")


def seed_profiles(scene):
    """Wypelnia PUSTA kolekcje profili sceny domyslnymi profilami.

    Nic nie robi, gdy scena ma juz jakiekolwiek profile (idempotentne).
    Zasiew NIE stosuje profilu do sceny (patrz _seeding).
    """
    global _seeding
    if len(scene.render_profiles) > 0:
        return
    _seeding = True
    try:
        for data in DEFAULT_PROFILES:
            item = scene.render_profiles.add()
            for key, value in data.items():
                setattr(item, key, value)
        scene.render_profile_index = DEFAULT_PROFILE_INDEX
    finally:
        _seeding = False


def active_profile(scene):
    """Zwraca aktywny RenderProfileItem albo None, gdy indeks poza zakresem."""
    index = scene.render_profile_index
    if 0 <= index < len(scene.render_profiles):
        return scene.render_profiles[index]
    return None


def profile_to_dict(item):
    """Zwraca zwykly dict z polami RenderProfileItem."""
    return {field: getattr(item, field) for field in PROFILE_FIELDS}


def profile_from_dict(item, data):
    """Wypelnia RenderProfileItem danymi profilu."""
    for field in PROFILE_FIELDS:
        setattr(item, field, data[field])


def copy_scene_settings_to_profile(item, scene):
    """Kopiuje aktualne ustawienia renderu sceny do RenderProfileItem."""
    c = scene.cycles
    r = scene.render
    item.engine = r.engine
    item.device = c.device
    item.use_preview_adaptive_sampling = c.use_preview_adaptive_sampling
    item.preview_adaptive_threshold = c.preview_adaptive_threshold
    item.preview_samples = c.preview_samples
    item.preview_adaptive_min_samples = c.preview_adaptive_min_samples
    item.use_preview_denoising = c.use_preview_denoising
    item.preview_denoiser = c.preview_denoiser
    item.preview_denoising_input_passes = c.preview_denoising_input_passes
    item.preview_denoising_prefilter = c.preview_denoising_prefilter
    item.preview_denoising_quality = c.preview_denoising_quality
    item.preview_denoising_start_sample = c.preview_denoising_start_sample
    item.preview_denoising_use_gpu = c.preview_denoising_use_gpu
    item.use_adaptive_sampling = c.use_adaptive_sampling
    item.samples = c.samples
    item.adaptive_threshold = c.adaptive_threshold
    item.adaptive_min_samples = c.adaptive_min_samples
    item.time_limit = c.time_limit
    item.use_denoising = c.use_denoising
    item.denoiser = c.denoiser
    item.denoising_input_passes = c.denoising_input_passes
    item.denoising_prefilter = c.denoising_prefilter
    item.denoising_quality = c.denoising_quality
    item.denoising_use_gpu = c.denoising_use_gpu
    item.use_light_tree = c.use_light_tree
    item.light_sampling_threshold = c.light_sampling_threshold
    item.sampling_pattern = c.sampling_pattern
    item.seed = c.seed
    item.min_light_bounces = c.min_light_bounces
    item.min_transparent_bounces = c.min_transparent_bounces
    item.use_sample_subset = c.use_sample_subset
    item.sample_offset = c.sample_offset
    item.sample_subset_length = c.sample_subset_length
    item.max_bounces = c.max_bounces
    item.resolution_x = r.resolution_x
    item.resolution_y = r.resolution_y
    item.resolution_percentage = r.resolution_percentage


def profile_to_json_data(item):
    """Opakowanie JSON dla eksportowanego profilu."""
    return {
        "schema": PROFILE_JSON_SCHEMA,
        "version": PROFILE_JSON_VERSION,
        "profile": profile_to_dict(item),
    }


def profile_from_json_data(data):
    """Waliduje opakowanie JSON i zwraca dict profilu."""
    if not isinstance(data, dict):
        raise ValueError("JSON profilu musi byc obiektem")
    if data.get("schema") != PROFILE_JSON_SCHEMA:
        raise ValueError("Nieprawidlowy schemat profilu")
    version = data.get("version")
    if version not in (1, PROFILE_JSON_VERSION):
        raise ValueError("Nieobslugiwana wersja profilu")
    profile_data = data.get("profile")
    if not isinstance(profile_data, dict):
        raise ValueError("Brak danych profilu")
    if version == 1:
        migrated = DEFAULT_PROFILE_FIELD_VALUES.copy()
        migrated.update(profile_data)
        return {field: migrated[field] for field in PROFILE_FIELDS}
    missing = [field for field in PROFILE_FIELDS if field not in profile_data]
    if missing:
        raise ValueError("Brak pol profilu: {}".format(", ".join(missing)))
    return {field: profile_data[field] for field in PROFILE_FIELDS}


def _project_name():
    """Nazwa projektu = nazwa pliku .blend bez rozszerzenia (lub 'untitled')."""
    path = bpy.data.filepath
    if path:
        return os.path.splitext(os.path.basename(path))[0]
    return "untitled"


def _output_dir(scene):
    """Katalog docelowy: pole w UI, a gdy puste - katalog pliku .blend."""
    folder = scene.render_output_dir.strip()
    if folder:
        return folder
    if bpy.data.filepath:
        return os.path.dirname(bpy.data.filepath)
    return "//"


def _filename_vars(item):
    """Slownik zmiennych dostepnych w szablonie nazwy pliku."""
    return {
        "blend_name": _project_name(),
        "resX": str(item.resolution_x),
        "resY": str(item.resolution_y),
        "preset": item.name,
        "suffix": item.suffix,
    }


def format_filename(scene, item):
    """Sklada nazwe pliku z szablonu sceny (render_filename_template).

    Nieznane zmienne zostaja w nazwie literalnie (widac literowke w UI).
    Pusty szablon dziala jak DEFAULT_FILENAME_TEMPLATE.
    """
    template = scene.render_filename_template.strip() or DEFAULT_FILENAME_TEMPLATE
    variables = _filename_vars(item)
    return _VAR_RE.sub(lambda m: variables.get(m.group(1), m.group(0)), template)


def apply_profile(scene, item):
    """Nadpisuje ustawienia renderu sceny wartosciami profilu (RenderProfileItem)."""
    if item is None:
        return
    c = scene.cycles
    r = scene.render
    r.engine = item.engine
    c.device = item.device
    c.use_preview_adaptive_sampling = item.use_preview_adaptive_sampling
    c.preview_adaptive_threshold = item.preview_adaptive_threshold
    c.preview_samples = item.preview_samples
    c.preview_adaptive_min_samples = item.preview_adaptive_min_samples
    c.use_preview_denoising = item.use_preview_denoising
    try:
        c.preview_denoiser = item.preview_denoiser
    except TypeError:
        pass
    c.preview_denoising_input_passes = item.preview_denoising_input_passes
    c.preview_denoising_prefilter = item.preview_denoising_prefilter
    c.preview_denoising_quality = item.preview_denoising_quality
    c.preview_denoising_start_sample = item.preview_denoising_start_sample
    c.preview_denoising_use_gpu = item.preview_denoising_use_gpu
    c.use_adaptive_sampling = item.use_adaptive_sampling
    c.samples = item.samples
    c.adaptive_threshold = item.adaptive_threshold
    c.adaptive_min_samples = item.adaptive_min_samples
    c.time_limit = item.time_limit
    c.use_denoising = item.use_denoising
    try:
        c.denoiser = item.denoiser
    except TypeError:
        # Np. OPTIX niedostepny na tej platformie (macOS) — zostaje biezacy.
        pass
    c.denoising_input_passes = item.denoising_input_passes
    c.denoising_prefilter = item.denoising_prefilter
    c.denoising_quality = item.denoising_quality
    c.denoising_use_gpu = item.denoising_use_gpu
    c.use_light_tree = item.use_light_tree
    c.light_sampling_threshold = item.light_sampling_threshold
    c.sampling_pattern = item.sampling_pattern
    c.seed = item.seed
    c.min_light_bounces = item.min_light_bounces
    c.min_transparent_bounces = item.min_transparent_bounces
    c.use_sample_subset = item.use_sample_subset
    c.sample_offset = item.sample_offset
    c.sample_subset_length = item.sample_subset_length
    c.max_bounces = item.max_bounces
    r.resolution_x = item.resolution_x
    r.resolution_y = item.resolution_y
    r.resolution_percentage = item.resolution_percentage
    filename = format_filename(scene, item)
    r.filepath = os.path.join(_output_dir(scene), filename)
