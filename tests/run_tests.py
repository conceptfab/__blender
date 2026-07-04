"""Testy dodatku render_profiles. Uruchamianie (z katalogu repo):

    "$BLENDER" --background --factory-startup --python-exit-code 1 --python tests/run_tests.py

Kod wyjscia 0 = wszystkie testy przeszly, 1 = co najmniej jeden blad.
"""

import os
import sys
import traceback

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

import bpy  # noqa: E402

import render_profiles  # noqa: E402
from render_profiles import profiles  # noqa: E402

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
