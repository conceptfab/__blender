"""Dane profili renderu oraz logika ich zastosowania.

To jest jedyne miejsce, ktore trzeba edytowac, by dodac lub zmienic profil.
Zadnej logiki UI ani rejestracji klas tutaj nie ma - czysta warstwa danych.
"""

import bpy
import os

# Profil domyslny (musi istniec jako klucz w PROFILES).
DEFAULT_PROFILE = 'WORK'

# Kazdy profil = jeden wpis slownika. Aby dodac profil, dopisz kolejny klucz
# w tym samym formacie; enum w UI zbuduje sie automatycznie (profile_enum_items).
PROFILES = {
    'DRAFT': {
        "label": "Draft",
        "description": "Szybki podglad - 1500x1500",
        "suffix": "draft",
        "settings": {
            "samples": 16,
            "adaptive_threshold": 0.1,
            "denoiser": 'OPTIX',                # szybki, RTX 3050
            "resolution_x": 1500,
            "resolution_y": 1500,
            "resolution_percentage": 100,
            "max_bounces": 4,
        },
    },
    'WORK': {
        "label": "Work",
        "description": "Jakosc robocza - 2000x2000",
        "suffix": "work",
        "settings": {
            "samples": 256,
            "adaptive_threshold": 0.02,
            "denoiser": 'OPENIMAGEDENOISE',
            "resolution_x": 2000,
            "resolution_y": 2000,
            "resolution_percentage": 100,
            "max_bounces": 8,
        },
    },
    'PRODUCTION': {
        "label": "Production",
        "description": "Render finalny - 4000x4000",
        "suffix": "final",
        "settings": {
            "samples": 1024,
            "adaptive_threshold": 0.005,
            "denoiser": 'OPENIMAGEDENOISE',
            "resolution_x": 4000,
            "resolution_y": 4000,
            "resolution_percentage": 100,
            "max_bounces": 12,
        },
    },
}


# Dane zasiewu: kopiowane do kolekcji sceny, gdy jest pusta (nowy plik .blend).
# Klucze odpowiadaja 1:1 polom RenderProfileItem w properties.py.
DEFAULT_PROFILES = [
    {
        "name": "Draft",
        "description": "Szybki podglad - 1500x1500",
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

# Indeks profilu aktywnego po zasiewie (1 = Work).
DEFAULT_PROFILE_INDEX = 1


def profile_enum_items():
    """Buduje liste (key, label, description) dla EnumProperty z PROFILES."""
    return [
        (key, p.get("label", key.title()), p.get("description", ""))
        for key, p in PROFILES.items()
    ]


def seed_profiles(scene):
    """Wypelnia PUSTA kolekcje profili sceny domyslnymi profilami.

    Nic nie robi, gdy scena ma juz jakiekolwiek profile (idempotentne).
    """
    if len(scene.render_profiles) > 0:
        return
    for data in DEFAULT_PROFILES:
        item = scene.render_profiles.add()
        for key, value in data.items():
            setattr(item, key, value)
    scene.render_profile_index = DEFAULT_PROFILE_INDEX


def active_profile(scene):
    """Zwraca aktywny RenderProfileItem albo None, gdy indeks poza zakresem."""
    index = scene.render_profile_index
    if 0 <= index < len(scene.render_profiles):
        return scene.render_profiles[index]
    return None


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


def apply_profile(scene, key):
    """Nadpisuje ustawienia renderu sceny wartosciami wybranego profilu."""
    profile = PROFILES.get(key)
    if profile is None:
        return
    s = profile["settings"]
    c = scene.cycles
    r = scene.render
    c.use_adaptive_sampling = True
    c.samples = s["samples"]
    c.adaptive_threshold = s["adaptive_threshold"]
    c.use_denoising = True
    c.denoiser = s["denoiser"]
    c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    c.max_bounces = s["max_bounces"]
    r.resolution_x = s["resolution_x"]
    r.resolution_y = s["resolution_y"]
    r.resolution_percentage = s["resolution_percentage"]
    filename = "{}_{}".format(_project_name(), profile["suffix"])
    r.filepath = os.path.join(_output_dir(scene), filename)
