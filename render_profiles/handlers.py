"""Handlery aplikacji: zasiew profili przy otwarciu/utworzeniu pliku."""

import bpy
from bpy.app.handlers import persistent

from . import profiles


@persistent
def _seed_on_load(_dummy):
    """load_post: kazda scena bez profili dostaje zestaw domyslny."""
    for scene in bpy.data.scenes:
        profiles.seed_profiles(scene)


def _seed_once():
    """Cel timera: zasiew dla pliku otwartego w chwili wlaczenia dodatku."""
    _seed_on_load(None)
    return None  # None = nie powtarzaj


def register():
    if _seed_on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_seed_on_load)
    # register() biegnie w trakcie wlaczania dodatku, gdzie zapis do sceny
    # bywa zablokowany — odraczamy pierwszy zasiew przez timer.
    if not bpy.app.timers.is_registered(_seed_once):
        bpy.app.timers.register(_seed_once, first_interval=0.0)


def unregister():
    if bpy.app.timers.is_registered(_seed_once):
        bpy.app.timers.unregister(_seed_once)
    if _seed_on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_seed_on_load)
