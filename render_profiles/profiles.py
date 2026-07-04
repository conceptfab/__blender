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
    "suffix",
    "samples",
    "adaptive_threshold",
    "denoiser",
    "resolution_x",
    "resolution_y",
    "resolution_percentage",
    "max_bounces",
)
PROFILE_JSON_SCHEMA = "render_profiles.profile"
PROFILE_JSON_VERSION = 1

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
    if data.get("version") != PROFILE_JSON_VERSION:
        raise ValueError("Nieobslugiwana wersja profilu")
    profile_data = data.get("profile")
    if not isinstance(profile_data, dict):
        raise ValueError("Brak danych profilu")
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
    c.use_adaptive_sampling = True
    c.samples = item.samples
    c.adaptive_threshold = item.adaptive_threshold
    c.use_denoising = True
    try:
        c.denoiser = item.denoiser
    except TypeError:
        # Np. OPTIX niedostepny na tej platformie (macOS) — zostaje biezacy.
        pass
    c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    c.max_bounces = item.max_bounces
    r.resolution_x = item.resolution_x
    r.resolution_y = item.resolution_y
    r.resolution_percentage = item.resolution_percentage
    filename = format_filename(scene, item)
    r.filepath = os.path.join(_output_dir(scene), filename)
