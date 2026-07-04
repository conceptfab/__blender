"""Wlasciwosci sceny oraz odroczone (przez timer) stosowanie profilu."""

import bpy
from . import profiles


def _apply_active_profile():
    """Cel timera: stosuje aktywny profil i konczy sie jednorazowo."""
    scene = bpy.context.scene
    if scene is not None:
        profiles.apply_profile(scene, scene.render_profile)
    return None  # None = nie powtarzaj


def _update(self, context):
    # Zapis ustawien renderu (resolution_x/y, filepath) wprost z callbacku
    # update bywa pomijany przez Blendera. Odraczamy zapis przez timer,
    # ktory wykonuje sie w bezpiecznym kontekscie juz po callbacku.
    if not bpy.app.timers.is_registered(_apply_active_profile):
        bpy.app.timers.register(_apply_active_profile, first_interval=0.0)


def register():
    bpy.types.Scene.render_profile = bpy.props.EnumProperty(
        name="Profil renderu",
        items=profiles.profile_enum_items(),
        default=profiles.DEFAULT_PROFILE,
        update=_update,
    )
    bpy.types.Scene.render_output_dir = bpy.props.StringProperty(
        name="Folder wyjsciowy",
        subtype='DIR_PATH',
        default="",
        description="Katalog docelowy renderow. Pusty = katalog pliku .blend",
        update=_update,
    )


def unregister():
    if bpy.app.timers.is_registered(_apply_active_profile):
        bpy.app.timers.unregister(_apply_active_profile)
    del bpy.types.Scene.render_output_dir
    del bpy.types.Scene.render_profile
