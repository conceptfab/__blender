"""Testy dodatku render_profiles. Uruchamianie (z katalogu repo):

    "$BLENDER" --background --factory-startup --python-exit-code 1 --python tests/run_tests.py

Kod wyjscia 0 = wszystkie testy przeszly, 1 = co najmniej jeden blad.
"""

import json
import os
import sys
import tempfile
import traceback

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

import bpy  # noqa: E402

import render_profiles  # noqa: E402
from render_profiles import profiles  # noqa: E402
from render_profiles import handlers  # noqa: E402
from render_profiles import properties  # noqa: E402

_tests = []


def test(fn):
    _tests.append(fn)
    return fn


def fresh_scene(name):
    """Nowa scena testowa z silnikiem Cycles i pusta kolekcja profili."""
    scene = bpy.data.scenes.new(name)
    scene.render.engine = 'CYCLES'
    return scene


# --- testy (kolejnosc ma znaczenie: rejestracja jest pierwsza) ---

@test
def test_register_addon():
    render_profiles.register()


@test
def test_profile_collection_properties():
    scene = fresh_scene("test_props")
    assert len(scene.render_profiles) == 0
    item = scene.render_profiles.add()
    engines = [e.identifier for e in item.bl_rna.properties["engine"].enum_items]
    assert engines == ['CYCLES', 'BLENDER_EEVEE'], engines
    item.name = "Testowy"
    item.description = "opis"
    item.suffix = "test"
    item.engine = 'BLENDER_EEVEE'
    item.samples = 64
    item.adaptive_threshold = 0.05
    item.denoiser = 'OPENIMAGEDENOISE'
    item.resolution_x = 800
    item.resolution_y = 600
    item.resolution_percentage = 50
    item.max_bounces = 6
    assert scene.render_profiles[0].samples == 64
    assert scene.render_profiles[0].engine == 'BLENDER_EEVEE'
    assert scene.render_profiles[0].name == "Testowy"
    scene.render_profile_index = 0
    assert scene.render_profile_index == 0


@test
def test_seed_profiles():
    scene = fresh_scene("test_seed")
    profiles.seed_profiles(scene)
    assert len(scene.render_profiles) == 3, "oczekiwano 3 domyslnych profili"
    names = [p.name for p in scene.render_profiles]
    assert names == ["Draft", "Work", "Production"], names
    assert scene.render_profiles[0].samples == 16
    assert scene.render_profiles[0].denoiser == 'OPTIX'
    assert scene.render_profiles[1].samples == 256
    assert scene.render_profiles[2].resolution_x == 4000
    assert scene.render_profile_index == 1, "Work ma byc domyslnie aktywny"
    # Idempotencja: ponowny zasiew nie dubluje profili.
    profiles.seed_profiles(scene)
    assert len(scene.render_profiles) == 3


@test
def test_active_profile():
    scene = fresh_scene("test_active")
    assert profiles.active_profile(scene) is None
    profiles.seed_profiles(scene)
    scene.render_profile_index = 2
    assert profiles.active_profile(scene).name == "Production"
    scene.render_profile_index = 99
    assert profiles.active_profile(scene) is None


@test
def test_apply_profile_from_item():
    scene = fresh_scene("test_apply")
    profiles.seed_profiles(scene)
    item = scene.render_profiles[2]  # Production
    item.engine = 'BLENDER_EEVEE'
    profiles.apply_profile(scene, item)
    assert scene.render.engine == 'BLENDER_EEVEE'
    assert scene.cycles.samples == 1024
    assert scene.render.resolution_x == 4000
    assert scene.render.resolution_y == 4000
    assert scene.cycles.max_bounces == 12
    assert scene.render.filepath.endswith("untitled_final")


@test
def test_apply_profile_optix_fallback():
    # Na macOS przypisanie denoisera OPTIX rzuca TypeError —
    # apply_profile nie moze przez to wybuchac.
    scene = fresh_scene("test_optix")
    profiles.seed_profiles(scene)
    item = scene.render_profiles[0]  # Draft (OPTIX)
    profiles.apply_profile(scene, item)  # nie moze rzucic wyjatku
    assert scene.cycles.samples == 16


@test
def test_apply_profile_operator():
    scene = fresh_scene("test_apply_op")
    profiles.seed_profiles(scene)
    scene.render_profile_index = 2
    with bpy.context.temp_override(scene=scene):
        result = bpy.ops.render.apply_profile()
    assert result == {'FINISHED'}
    assert scene.cycles.samples == 1024


@test
def test_add_profile_from_current_settings():
    scene = fresh_scene("test_add")
    profiles.seed_profiles(scene)
    scene.render.engine = 'BLENDER_EEVEE'
    scene.cycles.samples = 77
    scene.cycles.adaptive_threshold = 0.03
    scene.cycles.max_bounces = 5
    scene.render.resolution_x = 1234
    scene.render.resolution_y = 567
    scene.render.resolution_percentage = 80
    with bpy.context.temp_override(scene=scene):
        result = bpy.ops.render.add_profile()
    assert result == {'FINISHED'}
    assert len(scene.render_profiles) == 4
    item = scene.render_profiles[3]
    assert item.samples == 77
    assert abs(item.adaptive_threshold - 0.03) < 1e-6
    assert item.max_bounces == 5
    assert item.resolution_x == 1234
    assert item.resolution_y == 567
    assert item.resolution_percentage == 80
    assert item.engine == 'BLENDER_EEVEE'
    assert item.name == "Profil 4"
    assert scene.render_profile_index == 3, "nowy profil ma byc aktywny"


@test
def test_remove_profile():
    scene = fresh_scene("test_remove")
    profiles.seed_profiles(scene)
    scene.render_profile_index = 2  # Production (ostatni)
    with bpy.context.temp_override(scene=scene):
        result = bpy.ops.render.remove_profile()
    assert result == {'FINISHED'}
    assert len(scene.render_profiles) == 2
    names = [p.name for p in scene.render_profiles]
    assert names == ["Draft", "Work"], names
    assert scene.render_profile_index == 1, "indeks przyciety do ostatniego"


@test
def test_remove_all_profiles_clamps_index():
    scene = fresh_scene("test_remove_all")
    profiles.seed_profiles(scene)
    with bpy.context.temp_override(scene=scene):
        for _ in range(3):
            bpy.ops.render.remove_profile()
    assert len(scene.render_profiles) == 0
    assert scene.render_profile_index == 0
    # Pusta kolekcja: apply przez operator ma sie grzecznie anulowac.
    with bpy.context.temp_override(scene=scene):
        result = bpy.ops.render.apply_profile()
    assert result == {'CANCELLED'}


@test
def test_export_import_active_profile_json_as_new_selected():
    scene = fresh_scene("test_json_roundtrip")
    profiles.seed_profiles(scene)
    scene.render_profile_index = 2
    item = profiles.active_profile(scene)
    item.name = "JSON Production"
    item.description = "Eksport/import"
    item.engine = 'BLENDER_EEVEE'
    item.suffix = "json"
    item.samples = 333
    item.adaptive_threshold = 0.04
    item.denoiser = 'OPENIMAGEDENOISE'
    item.resolution_x = 3210
    item.resolution_y = 1230
    item.resolution_percentage = 75
    item.max_bounces = 9

    path = os.path.join(tempfile.gettempdir(), "render_profile_roundtrip.json")
    if os.path.exists(path):
        os.remove(path)

    with bpy.context.temp_override(scene=scene):
        result = bpy.ops.render.export_profile(filepath=path)
    assert result == {'FINISHED'}

    with open(path, "r", encoding="utf-8") as handle:
        data = json.load(handle)
    assert data["schema"] == "render_profiles.profile"
    assert data["version"] == 1
    assert data["profile"]["name"] == "JSON Production"
    assert data["profile"]["engine"] == 'BLENDER_EEVEE'

    with bpy.context.temp_override(scene=scene):
        result = bpy.ops.render.import_profile(filepath=path)
    assert result == {'FINISHED'}
    assert len(scene.render_profiles) == 4
    assert scene.render_profile_index == 3
    imported = scene.render_profiles[3]
    assert imported.name == "JSON Production"
    assert imported.description == "Eksport/import"
    assert imported.engine == 'BLENDER_EEVEE'
    assert imported.suffix == "json"
    assert imported.samples == 333
    assert abs(imported.adaptive_threshold - 0.04) < 1e-6
    assert imported.denoiser == 'OPENIMAGEDENOISE'
    assert imported.resolution_x == 3210
    assert imported.resolution_y == 1230
    assert imported.resolution_percentage == 75
    assert imported.max_bounces == 9


@test
def test_load_handler_seeds_empty_scenes():
    scene = fresh_scene("test_handler")
    assert len(scene.render_profiles) == 0
    handlers._seed_on_load(None)
    assert len(scene.render_profiles) == 3
    # Handler jest zarejestrowany w load_post po register().
    assert handlers._seed_on_load in bpy.app.handlers.load_post


@test
def test_render_pre_applies_active_profile():
    scene = fresh_scene("test_render_pre")
    profiles.seed_profiles(scene)
    scene.render_profile_index = 2  # Production
    scene.cycles.samples = 1
    scene.render.resolution_x = 640
    scene.render.filepath = "//manual"

    handlers._apply_profile_on_render(scene)

    assert scene.cycles.samples == 1024
    assert scene.render.resolution_x == 4000
    assert scene.render.filepath.endswith("untitled_final")
    assert handlers._apply_profile_on_render in bpy.app.handlers.render_pre


@test
def test_version_and_ui_classes():
    from render_profiles import version
    assert version.ADDON_VERSION == "0.41"
    import render_profiles as pkg
    assert pkg.bl_info["version"] == (0, 4, 1)
    # Klasy UI zarejestrowane (getattr rzuci, gdy brak):
    assert getattr(bpy.types, "RENDER_UL_profiles")
    assert getattr(bpy.types, "RENDER_PT_profiles")
    assert getattr(bpy.types, "RENDER_PT_profile_edit")


@test
def test_seed_does_not_schedule_apply():
    # Zasiew (np. otwarcie starego pliku bez profili) nie moze odpalac
    # timera apply — nadpisalby ustawienia renderu i filepath projektu.
    if bpy.app.timers.is_registered(properties._apply_active_profile):
        bpy.app.timers.unregister(properties._apply_active_profile)
    scene = fresh_scene("test_seed_noapply")
    old_x = scene.render.resolution_x
    profiles.seed_profiles(scene)
    assert not bpy.app.timers.is_registered(properties._apply_active_profile)
    assert scene.render.resolution_x == old_x
    assert scene.render_profile_index == 1


@test
def test_filename_template_property():
    scene = fresh_scene("test_tpl_prop")
    assert scene.render_filename_template == "{blend_name}_{suffix}"


@test
def test_format_filename_variables():
    scene = fresh_scene("test_tpl_vars")
    profiles.seed_profiles(scene)
    scene.render_filename_template = "{blend_name}_{resX}x{resY}_{preset}_{suffix}"
    item = scene.render_profiles[2]  # Production
    result = profiles.format_filename(scene, item)
    assert result == "untitled_4000x4000_Production_final", result


@test
def test_format_filename_unknown_variable_left_literal():
    scene = fresh_scene("test_tpl_unknown")
    profiles.seed_profiles(scene)
    scene.render_filename_template = "{blend_name}_{rexX}"
    item = scene.render_profiles[0]
    result = profiles.format_filename(scene, item)
    assert result == "untitled_{rexX}", result


@test
def test_format_filename_empty_template_falls_back():
    scene = fresh_scene("test_tpl_empty")
    profiles.seed_profiles(scene)
    scene.render_filename_template = ""
    item = scene.render_profiles[1]  # Work
    result = profiles.format_filename(scene, item)
    assert result == "untitled_work", result


@test
def test_apply_profile_uses_template():
    scene = fresh_scene("test_tpl_apply")
    profiles.seed_profiles(scene)
    scene.render_filename_template = "{preset}_{resX}"
    item = scene.render_profiles[2]  # Production
    profiles.apply_profile(scene, item)
    assert scene.render.filepath.endswith("Production_4000"), scene.render.filepath


def main():
    failures = 0
    for fn in _tests:
        try:
            fn()
            print("PASS {}".format(fn.__name__))
        except Exception:
            failures += 1
            print("FAIL {}".format(fn.__name__))
            traceback.print_exc()
    print("{} testow, {} bledow".format(len(_tests), failures))
    if failures:
        raise SystemExit(1)


main()
