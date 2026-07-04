# Render Profiles — pakiet rozwijalny (v2.0)

Przejście z pojedynczego `.py` na **wielomodułowy pakiet**. Logika rozdzielona
na warstwy — dane, właściwości, operatory, UI — dzięki czemu dodawanie funkcji
nie wymaga grzebania w jednym pliku.

## Struktura

```
render_profiles/
├── __init__.py      # bl_info + orkiestracja register/unregister
├── profiles.py      # DANE profili + logika apply (jedyne miejsce do edycji profili)
├── properties.py    # wlasciwosci sceny + odroczone stosowanie (timer)
├── operators.py     # operatory (przycisk „Zastosuj profil")
└── panels.py        # UI w Render Properties
```

**Zasada zależności:** `properties`, `operators`, `panels` importują `profiles`.
Kolejność rejestracji: `properties → operators → panels` (panel korzysta z obu).
Wyrejestrowanie w kolejności odwrotnej.

---

## Plik: `__init__.py`

**Rola:** metadane dodatku i spięcie modułów. Rejestruje moduły w pętli —
dodanie nowego modułu = dopisanie go do krotki `_modules`.

```python
from . import profiles, properties, operators, panels

_modules = (properties, operators, panels)


def register():
    for module in _modules:
        module.register()


def unregister():
    for module in reversed(_modules):
        module.unregister()
```

---

## Plik: `profiles.py`

**Rola:** czysta warstwa danych + logika zapisu ustawień. Zero UI, zero rejestracji.
To jedyny plik, który edytujesz, gdy zmieniasz profile.

**Kluczowy mechanizm rozszerzalności** — enum w UI buduje się automatycznie z `PROFILES`:

```python
def profile_enum_items():
    """Buduje liste (key, label, description) dla EnumProperty z PROFILES."""
    return [
        (key, p.get("label", key.title()), p.get("description", ""))
        for key, p in PROFILES.items()
    ]
```

**Zastosowanie profilu** — czyta blok `settings` i składa ścieżkę pliku:

```python
def apply_profile(scene, key):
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
```

---

## Plik: `properties.py`

**Rola:** właściwości sceny (`render_profile`, `render_output_dir`) oraz odroczone
stosowanie profilu przez timer (naprawa problemu z zapisem `resolution_x/y`).

```python
def _apply_active_profile():
    scene = bpy.context.scene
    if scene is not None:
        profiles.apply_profile(scene, scene.render_profile)
    return None


def _update(self, context):
    if not bpy.app.timers.is_registered(_apply_active_profile):
        bpy.app.timers.register(_apply_active_profile, first_interval=0.0)
```

---

## Plik: `operators.py`

**Rola:** operatory. Wzorzec z krotką `classes` — dodanie operatora = dopisanie klasy do krotki.

```python
class RENDER_OT_apply_profile(bpy.types.Operator):
    bl_idname = "render.apply_profile"
    bl_label = "Zastosuj profil"
    bl_description = "Wymusza ponowne zastosowanie aktywnego profilu"

    def execute(self, context):
        profiles.apply_profile(context.scene, context.scene.render_profile)
        return {'FINISHED'}


classes = (
    RENDER_OT_apply_profile,
)
```

---

## Plik: `panels.py`

**Rola:** UI. Ten sam wzorzec `classes`.

```python
class RENDER_PT_profiles(bpy.types.Panel):
    bl_label = "Render Profiles"
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = "render"

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        layout.prop(scene, "render_profile", text="Profil")
        layout.prop(scene, "render_output_dir", text="Folder wyjsciowy")
        layout.operator("render.apply_profile", icon='FILE_REFRESH')
```

---

## Instalacja

*Edit → Preferences → Add-ons → Install from Disk* → wskaż **`render_profiles.zip`**
(nie rozpakowuj). Włącz „Render Profiles". Panel pojawi się w *Render Properties*.

---

## Punkty rozszerzeń (jak rozwijać)

| Chcę... | Gdzie | Jak |
|--------|-------|-----|
| dodać nowy profil | `profiles.py` | dopisz klucz w `PROFILES` — enum zbuduje się sam |
| dodać parametr (np. `time_limit`, clamp) | `profiles.py` | dodaj klucz w `settings` + linię w `apply_profile` |
| osobny format pliku per profil (PNG/EXR) | `profiles.py` | dodaj `file_format` do profilu i ustaw `r.image_settings.file_format` |
| podfolder per profil | `profiles.py` | w `_output_dir` doklej `profile["suffix"]` do ścieżki |
| nowy przycisk/akcja | `operators.py` | nowa klasa `RENDER_OT_*` + wpis w `classes` |
| element UI | `panels.py` | dodaj `layout.*` w `draw` |
| auto-apply przy renderze (F12) | nowy `handlers.py` | handler `render_pre` + dopisz moduł do `_modules` w `__init__.py` |
| ustawienia globalne dodatku | nowy `prefs.py` | `AddonPreferences` + wpis w `_modules` |

---

## Możliwy kolejny krok (opcjonalnie)

Blender 4.2+ ma format **Extensions** (`blender_manifest.toml` zamiast `bl_info`),
z instalacją jako rozszerzenie i wersjonowaniem. Pakiet jest gotowy do przejścia —
wystarczy dodać manifest. Mogę to przygotować, jeśli chcesz publikować/rozprowadzać dodatek.
