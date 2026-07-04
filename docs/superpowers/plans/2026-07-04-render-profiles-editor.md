# Render Profiles — edytor profili, usuwanie, nowy profil z ustawień, wersja w UI — Plan implementacji

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Zamiana zahardkodowanych profili renderu na edytowalną kolekcję per plik .blend, z UI do edycji/usuwania/dodawania profili oraz numerem wersji dodatku w panelu (start: 0.1) i dokumentacją wersjonowania dla modeli AI.

**Architecture:** Profile przenosimy z dicta `PROFILES` w `profiles.py` do `CollectionProperty` na `Scene` (PropertyGroup `RenderProfileItem`) — zapisują się w pliku .blend, każdy projekt ma własne profile. Puste kolekcje są zasiewane domyślnymi profilami (Draft/Work/Production) przez handler `load_post`. UI: `template_list` (UIList) z przyciskami +/− oraz rozwijany pod-panel „Edytuj profil" edytujący pola aktywnego profilu na żywo. Wszystkie profile są równe — domyślne też można edytować i usuwać.

**Tech Stack:** Blender Python API (bpy) — addon legacy `bl_info`, target Blender 4.2+, testy headless na Blenderze 5.2.0 beta. Bez zewnętrznych zależności.

---

## Środowisko testowe

Testy uruchamiamy headless. Zdefiniuj w shellu (każda sesja):

```bash
BLENDER="/Applications/blender/daily/blender-5.2.0-beta+daily.525c2db5aa19/Blender.app/Contents/MacOS/Blender"
```

Jeśli ścieżka nie istnieje (nowy daily build zmienia hash w nazwie folderu), znajdź aktualną:

```bash
ls -d /Applications/blender/daily/blender-5.2*/Blender.app/Contents/MacOS/Blender
```

Komenda testów (uruchamiana z katalogu repo `/Users/micz/__DEV__/__blender`):

```bash
"$BLENDER" --background --factory-startup --python-exit-code 1 --python tests/run_tests.py
```

**Pułapka platformowa:** profil Draft używa denoisera `OPTIX`, który NIE istnieje na macOS — przypisanie `scene.cycles.denoiser = 'OPTIX'` rzuca `TypeError`. `apply_profile` musi to łapać (Task 5). Bez tego testy na tym Macu nie przejdą.

---

## Struktura plików

| Plik | Akcja | Odpowiedzialność |
|------|-------|------------------|
| `render_profiles/__init__.py` | Modify | `bl_info` wersja → `(0, 1, 0)`, dodanie modułu `handlers` do `_modules` |
| `render_profiles/version.py` | Create | `ADDON_VERSION = "0.1"` — string wersji wyświetlany w UI |
| `render_profiles/profiles.py` | Modify | `DEFAULT_PROFILES` (dane zasiewu), `seed_profiles()`, `active_profile()`, `apply_profile(scene, item)` |
| `render_profiles/properties.py` | Modify | `RenderProfileItem` (PropertyGroup), `Scene.render_profiles` (CollectionProperty), `Scene.render_profile_index`, usunięcie starego EnumProperty |
| `render_profiles/operators.py` | Modify | apply (dostosowany), nowy: add-z-aktualnych-ustawień, nowy: remove |
| `render_profiles/handlers.py` | Create | `load_post` — zasiew pustych kolekcji przy otwarciu pliku |
| `render_profiles/panels.py` | Modify | UIList + template_list z +/−, pod-panel „Edytuj profil", etykieta wersji |
| `tests/run_tests.py` | Create | Harness testowy headless + wszystkie testy |
| `CLAUDE.md` | Create | Zasady wersjonowania dla modeli AI |

---

### Task 1: Inicjalizacja repozytorium git

Workspace NIE jest repozytorium git — bez tego nie ma commitów.

**Files:**
- Create: `/Users/micz/__DEV__/__blender/.gitignore`

- [ ] **Step 1: Zainicjuj repo**

```bash
cd /Users/micz/__DEV__/__blender && git init
```

Oczekiwane: `Initialized empty Git repository in /Users/micz/__DEV__/__blender/.git/`

- [ ] **Step 2: Utwórz .gitignore**

Zawartość `/Users/micz/__DEV__/__blender/.gitignore`:

```gitignore
__pycache__/
*.pyc
*.blend1
*.zip
.DS_Store
```

- [ ] **Step 3: Commit stanu wyjściowego**

```bash
cd /Users/micz/__DEV__/__blender && git add -A && git commit -m "chore: stan wyjsciowy dodatku render_profiles v2"
```

Oczekiwane: commit z plikami `render_profiles/*.py`, `render_profiles_v2_pakiet.md`, `.gitignore`, plan.

---

### Task 2: Harness testowy headless

**Files:**
- Create: `tests/run_tests.py`

- [ ] **Step 1: Utwórz harness z pierwszym testem (rejestracja dodatku)**

Zawartość `tests/run_tests.py`:

```python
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
```

- [ ] **Step 2: Uruchom testy — oczekiwany PASS**

```bash
cd /Users/micz/__DEV__/__blender && "$BLENDER" --background --factory-startup --python-exit-code 1 --python tests/run_tests.py
```

Oczekiwane: `PASS test_register_addon` oraz `1 testow, 0 bledow`, kod wyjścia 0 (`echo $?` → `0`).

- [ ] **Step 3: Commit**

```bash
cd /Users/micz/__DEV__/__blender && git add tests/run_tests.py && git commit -m "test: harness testow headless dla dodatku"
```

---

### Task 3: PropertyGroup profilu + kolekcja na scenie

Nowe właściwości powstają OBOK starego EnumProperty (`render_profile`) — stary znika w Task 5, żeby każdy commit był działający.

**Files:**
- Modify: `render_profiles/properties.py`
- Test: `tests/run_tests.py`

- [ ] **Step 1: Dopisz failing test**

Dopisz do `tests/run_tests.py` (przed `def main():`):

```python
@test
def test_profile_collection_properties():
    scene = fresh_scene("test_props")
    assert len(scene.render_profiles) == 0
    item = scene.render_profiles.add()
    item.name = "Testowy"
    item.description = "opis"
    item.suffix = "test"
    item.samples = 64
    item.adaptive_threshold = 0.05
    item.denoiser = 'OPENIMAGEDENOISE'
    item.resolution_x = 800
    item.resolution_y = 600
    item.resolution_percentage = 50
    item.max_bounces = 6
    assert scene.render_profiles[0].samples == 64
    assert scene.render_profiles[0].name == "Testowy"
    scene.render_profile_index = 0
    assert scene.render_profile_index == 0
```

- [ ] **Step 2: Uruchom testy — oczekiwany FAIL**

```bash
cd /Users/micz/__DEV__/__blender && "$BLENDER" --background --factory-startup --python-exit-code 1 --python tests/run_tests.py
```

Oczekiwane: `FAIL test_profile_collection_properties` z `AttributeError: 'Scene' object has no attribute 'render_profiles'`.

- [ ] **Step 3: Zaimplementuj PropertyGroup i właściwości**

Pełna nowa zawartość `render_profiles/properties.py`:

```python
"""Wlasciwosci sceny oraz odroczone (przez timer) stosowanie profilu."""

import bpy
from . import profiles


class RenderProfileItem(bpy.types.PropertyGroup):
    # Wbudowane pole 'name' PropertyGroup sluzy jako etykieta profilu (uzywa go UIList).
    description: bpy.props.StringProperty(name="Opis", default="")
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
        profiles.apply_profile(scene, scene.render_profile)
    return None  # None = nie powtarzaj


def _update(self, context):
    # Zapis ustawien renderu (resolution_x/y, filepath) wprost z callbacku
    # update bywa pomijany przez Blendera. Odraczamy zapis przez timer,
    # ktory wykonuje sie w bezpiecznym kontekscie juz po callbacku.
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
    # STARY enum — do usuniecia w Task 5, gdy apply_profile przejdzie na kolekcje.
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
    del bpy.types.Scene.render_profile_index
    del bpy.types.Scene.render_profiles
    bpy.utils.unregister_class(RenderProfileItem)
```

Uwaga: `_apply_active_profile` na tym etapie nadal używa starego `scene.render_profile` — przechodzi na kolekcję w Task 5.

- [ ] **Step 4: Uruchom testy — oczekiwany PASS**

```bash
cd /Users/micz/__DEV__/__blender && "$BLENDER" --background --factory-startup --python-exit-code 1 --python tests/run_tests.py
```

Oczekiwane: `2 testow, 0 bledow`, kod wyjścia 0.

- [ ] **Step 5: Commit**

```bash
cd /Users/micz/__DEV__/__blender && git add render_profiles/properties.py tests/run_tests.py && git commit -m "feat: RenderProfileItem + kolekcja profili na scenie"
```

---

### Task 4: Dane domyślne i zasiew kolekcji (`profiles.py`)

**Files:**
- Modify: `render_profiles/profiles.py`
- Test: `tests/run_tests.py`

- [ ] **Step 1: Dopisz failing testy**

Dopisz do `tests/run_tests.py` (przed `def main():`):

```python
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
```

- [ ] **Step 2: Uruchom testy — oczekiwany FAIL**

```bash
cd /Users/micz/__DEV__/__blender && "$BLENDER" --background --factory-startup --python-exit-code 1 --python tests/run_tests.py
```

Oczekiwane: `FAIL test_seed_profiles` z `AttributeError: module ... has no attribute 'seed_profiles'`.

- [ ] **Step 3: Dodaj DEFAULT_PROFILES, seed_profiles, active_profile**

W `render_profiles/profiles.py` dopisz PO istniejącym dict `PROFILES` (stary dict i `profile_enum_items` zostają do Task 5):

```python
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
```

- [ ] **Step 4: Uruchom testy — oczekiwany PASS**

```bash
cd /Users/micz/__DEV__/__blender && "$BLENDER" --background --factory-startup --python-exit-code 1 --python tests/run_tests.py
```

Oczekiwane: `4 testow, 0 bledow`.

- [ ] **Step 5: Commit**

```bash
cd /Users/micz/__DEV__/__blender && git add render_profiles/profiles.py tests/run_tests.py && git commit -m "feat: domyslne profile + zasiew kolekcji i aktywny profil"
```

---

### Task 5: `apply_profile` na bazie kolekcji + usunięcie starego enuma

Największy krok przełączenia: `apply_profile(scene, item)` czyta PropertyGroup zamiast dicta; operator, timer i panel przechodzą na kolekcję; stary dict `PROFILES`, `profile_enum_items` i EnumProperty znikają.

**Files:**
- Modify: `render_profiles/profiles.py`
- Modify: `render_profiles/properties.py`
- Modify: `render_profiles/operators.py`
- Modify: `render_profiles/panels.py`
- Test: `tests/run_tests.py`

- [ ] **Step 1: Dopisz failing testy**

Dopisz do `tests/run_tests.py` (przed `def main():`):

```python
@test
def test_apply_profile_from_item():
    scene = fresh_scene("test_apply")
    profiles.seed_profiles(scene)
    item = scene.render_profiles[2]  # Production
    profiles.apply_profile(scene, item)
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
```

- [ ] **Step 2: Uruchom testy — oczekiwany FAIL**

```bash
cd /Users/micz/__DEV__/__blender && "$BLENDER" --background --factory-startup --python-exit-code 1 --python tests/run_tests.py
```

Oczekiwane: `FAIL test_apply_profile_from_item` — stara sygnatura `apply_profile(scene, key)` dostaje PropertyGroup zamiast klucza i `PROFILES.get(item)` zwraca None (asercja `samples == 1024` pada).

- [ ] **Step 3: Przepisz `profiles.py`**

Pełna nowa zawartość `render_profiles/profiles.py` (znika dict `PROFILES`, `DEFAULT_PROFILE` i `profile_enum_items`):

```python
"""Dane domyslnych profili renderu oraz logika ich zastosowania.

Profile sa przechowywane w kolekcji sceny (Scene.render_profiles, per plik
.blend) — patrz properties.py. Tutaj: dane zasiewu, dostep do aktywnego
profilu i zapis ustawien do sceny. Zadnej logiki UI ani rejestracji klas.
"""

import bpy
import os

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


def apply_profile(scene, item):
    """Nadpisuje ustawienia renderu sceny wartosciami profilu (RenderProfileItem)."""
    if item is None:
        return
    c = scene.cycles
    r = scene.render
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
    filename = "{}_{}".format(_project_name(), item.suffix)
    r.filepath = os.path.join(_output_dir(scene), filename)
```

- [ ] **Step 4: Przełącz timer i usuń stary enum w `properties.py`**

W `render_profiles/properties.py` zamień `_apply_active_profile` na:

```python
def _apply_active_profile():
    """Cel timera: stosuje aktywny profil i konczy sie jednorazowo."""
    scene = bpy.context.scene
    if scene is not None:
        profiles.apply_profile(scene, profiles.active_profile(scene))
    return None  # None = nie powtarzaj
```

W `register()` USUŃ cały blok starego enuma (wraz z komentarzem „STARY enum..."):

```python
    bpy.types.Scene.render_profile = bpy.props.EnumProperty(
        name="Profil renderu",
        items=profiles.profile_enum_items(),
        default=profiles.DEFAULT_PROFILE,
        update=_update,
    )
```

W `unregister()` USUŃ linię:

```python
    del bpy.types.Scene.render_profile
```

- [ ] **Step 5: Dostosuj operator w `operators.py`**

Zamień klasę `RENDER_OT_apply_profile` na:

```python
class RENDER_OT_apply_profile(bpy.types.Operator):
    bl_idname = "render.apply_profile"
    bl_label = "Zastosuj profil"
    bl_description = "Wymusza ponowne zastosowanie aktywnego profilu"

    def execute(self, context):
        item = profiles.active_profile(context.scene)
        if item is None:
            self.report({'WARNING'}, "Brak aktywnego profilu")
            return {'CANCELLED'}
        profiles.apply_profile(context.scene, item)
        return {'FINISHED'}
```

- [ ] **Step 6: Usuń odwołanie do starego enuma w `panels.py`**

W `RENDER_PT_profiles.draw` USUŃ linię (pełne nowe UI powstaje w Task 8):

```python
        layout.prop(scene, "render_profile", text="Profil")
```

- [ ] **Step 7: Uruchom testy — oczekiwany PASS**

```bash
cd /Users/micz/__DEV__/__blender && "$BLENDER" --background --factory-startup --python-exit-code 1 --python tests/run_tests.py
```

Oczekiwane: `7 testow, 0 bledow`.

- [ ] **Step 8: Commit**

```bash
cd /Users/micz/__DEV__/__blender && git add render_profiles/ tests/run_tests.py && git commit -m "feat: apply_profile z kolekcji sceny, usuniecie starego enuma profili"
```

---

### Task 6: Operatory — nowy profil z aktualnych ustawień + usuwanie profilu

**Files:**
- Modify: `render_profiles/operators.py`
- Test: `tests/run_tests.py`

- [ ] **Step 1: Dopisz failing testy**

Dopisz do `tests/run_tests.py` (przed `def main():`):

```python
@test
def test_add_profile_from_current_settings():
    scene = fresh_scene("test_add")
    profiles.seed_profiles(scene)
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
```

- [ ] **Step 2: Uruchom testy — oczekiwany FAIL**

```bash
cd /Users/micz/__DEV__/__blender && "$BLENDER" --background --factory-startup --python-exit-code 1 --python tests/run_tests.py
```

Oczekiwane: `FAIL test_add_profile_from_current_settings` z `AttributeError: ... has no attribute "add_profile"` (operator nie istnieje).

- [ ] **Step 3: Zaimplementuj operatory**

Pełna nowa zawartość `render_profiles/operators.py`:

```python
"""Operatory dodatku."""

import bpy
from . import profiles


class RENDER_OT_apply_profile(bpy.types.Operator):
    bl_idname = "render.apply_profile"
    bl_label = "Zastosuj profil"
    bl_description = "Wymusza ponowne zastosowanie aktywnego profilu"

    def execute(self, context):
        item = profiles.active_profile(context.scene)
        if item is None:
            self.report({'WARNING'}, "Brak aktywnego profilu")
            return {'CANCELLED'}
        profiles.apply_profile(context.scene, item)
        return {'FINISHED'}


class RENDER_OT_add_profile(bpy.types.Operator):
    bl_idname = "render.add_profile"
    bl_label = "Nowy profil"
    bl_description = "Tworzy nowy profil na bazie aktualnych ustawien renderu sceny"

    def execute(self, context):
        scene = context.scene
        c = scene.cycles
        r = scene.render
        item = scene.render_profiles.add()
        item.name = "Profil {}".format(len(scene.render_profiles))
        item.description = "Profil z aktualnych ustawien"
        item.suffix = "custom"
        item.samples = c.samples
        item.adaptive_threshold = c.adaptive_threshold
        item.denoiser = c.denoiser
        item.resolution_x = r.resolution_x
        item.resolution_y = r.resolution_y
        item.resolution_percentage = r.resolution_percentage
        item.max_bounces = c.max_bounces
        scene.render_profile_index = len(scene.render_profiles) - 1
        return {'FINISHED'}


class RENDER_OT_remove_profile(bpy.types.Operator):
    bl_idname = "render.remove_profile"
    bl_label = "Usun profil"
    bl_description = "Usuwa aktywny profil z listy"

    @classmethod
    def poll(cls, context):
        return len(context.scene.render_profiles) > 0

    def execute(self, context):
        scene = context.scene
        index = scene.render_profile_index
        if not (0 <= index < len(scene.render_profiles)):
            return {'CANCELLED'}
        scene.render_profiles.remove(index)
        scene.render_profile_index = max(
            0, min(index, len(scene.render_profiles) - 1)
        )
        return {'FINISHED'}


classes = (
    RENDER_OT_apply_profile,
    RENDER_OT_add_profile,
    RENDER_OT_remove_profile,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
```

Uwaga: `item.denoiser = c.denoiser` — wartość z Cycles zawsze istnieje w naszym enumie na danej platformie (na macOS Cycles nie zwróci `OPTIX`).

- [ ] **Step 4: Uruchom testy — oczekiwany PASS**

```bash
cd /Users/micz/__DEV__/__blender && "$BLENDER" --background --factory-startup --python-exit-code 1 --python tests/run_tests.py
```

Oczekiwane: `10 testow, 0 bledow`.

- [ ] **Step 5: Commit**

```bash
cd /Users/micz/__DEV__/__blender && git add render_profiles/operators.py tests/run_tests.py && git commit -m "feat: operatory dodawania profilu z ustawien i usuwania profilu"
```

---

### Task 7: Zasiew przy otwarciu pliku (`handlers.py`)

**Files:**
- Create: `render_profiles/handlers.py`
- Modify: `render_profiles/__init__.py`
- Test: `tests/run_tests.py`

- [ ] **Step 1: Dopisz failing test**

Dopisz do `tests/run_tests.py` (przed `def main():`). Dopisz też import na górze pliku, obok `from render_profiles import profiles`:

```python
from render_profiles import handlers  # noqa: E402
```

```python
@test
def test_load_handler_seeds_empty_scenes():
    scene = fresh_scene("test_handler")
    assert len(scene.render_profiles) == 0
    handlers._seed_on_load(None)
    assert len(scene.render_profiles) == 3
    # Handler jest zarejestrowany w load_post po register().
    assert handlers._seed_on_load in bpy.app.handlers.load_post
```

- [ ] **Step 2: Uruchom testy — oczekiwany FAIL**

```bash
cd /Users/micz/__DEV__/__blender && "$BLENDER" --background --factory-startup --python-exit-code 1 --python tests/run_tests.py
```

Oczekiwane: `ModuleNotFoundError`/`ImportError` — modułu `handlers` nie ma (harness pada przy imporcie; to jest oczekiwany „czerwony" stan).

- [ ] **Step 3: Utwórz `render_profiles/handlers.py`**

```python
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
```

- [ ] **Step 4: Dopnij moduł w `render_profiles/__init__.py`**

Zamień linie importu i `_modules` na:

```python
from . import profiles, properties, operators, handlers, panels

_modules = (properties, operators, handlers, panels)
```

- [ ] **Step 5: Uruchom testy — oczekiwany PASS**

```bash
cd /Users/micz/__DEV__/__blender && "$BLENDER" --background --factory-startup --python-exit-code 1 --python tests/run_tests.py
```

Oczekiwane: `11 testow, 0 bledow`.

- [ ] **Step 6: Commit**

```bash
cd /Users/micz/__DEV__/__blender && git add render_profiles/handlers.py render_profiles/__init__.py tests/run_tests.py && git commit -m "feat: automatyczny zasiew profili przy otwarciu pliku"
```

---

### Task 8: Nowe UI — lista profili, edytor, wersja

Wersja w UI wymaga `version.py` i podbicia `bl_info` — wchodzi w tym tasku razem z panelem, który ją wyświetla.

**Files:**
- Create: `render_profiles/version.py`
- Modify: `render_profiles/__init__.py`
- Modify: `render_profiles/panels.py`
- Test: `tests/run_tests.py`

- [ ] **Step 1: Dopisz failing test**

Dopisz do `tests/run_tests.py` (przed `def main():`):

```python
@test
def test_version_and_ui_classes():
    from render_profiles import version
    assert version.ADDON_VERSION == "0.1"
    import render_profiles as pkg
    assert pkg.bl_info["version"] == (0, 1, 0)
    # Klasy UI zarejestrowane (getattr rzuci, gdy brak):
    assert getattr(bpy.types, "RENDER_UL_profiles")
    assert getattr(bpy.types, "RENDER_PT_profiles")
    assert getattr(bpy.types, "RENDER_PT_profile_edit")
```

- [ ] **Step 2: Uruchom testy — oczekiwany FAIL**

```bash
cd /Users/micz/__DEV__/__blender && "$BLENDER" --background --factory-startup --python-exit-code 1 --python tests/run_tests.py
```

Oczekiwane: `FAIL test_version_and_ui_classes` z `ModuleNotFoundError: No module named 'render_profiles.version'`.

- [ ] **Step 3: Utwórz `render_profiles/version.py`**

```python
"""Pojedyncze zrodlo wersji wyswietlanej w UI.

UWAGA (takze dla modeli AI): zasady podbijania wersji sa w CLAUDE.md
w katalogu glownym repozytorium. Ten string MUSI byc zgodny z krotka
bl_info["version"] w __init__.py (bl_info musi byc literalem, wiec nie
moze importowac tego modulu).
"""

ADDON_VERSION = "0.1"
```

- [ ] **Step 4: Podbij `bl_info` w `render_profiles/__init__.py`**

Zamień w dict `bl_info` linię `"version": (2, 0),` na:

```python
    "version": (0, 1, 0),  # sync z version.ADDON_VERSION; zasady: CLAUDE.md
```

- [ ] **Step 5: Przepisz `render_profiles/panels.py`**

Pełna nowa zawartość:

```python
"""Panele UI w zakladce Render Properties."""

import bpy

from . import profiles, version


class RENDER_UL_profiles(bpy.types.UIList):
    """Wiersz listy profili: edytowalna nazwa."""

    def draw_item(self, context, layout, data, item, icon,
                  active_data, active_propname):
        layout.prop(item, "name", text="", emboss=False, icon='RENDER_STILL')


class RENDER_PT_profiles(bpy.types.Panel):
    bl_label = "Render Profiles"
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = "render"

    def draw(self, context):
        layout = self.layout
        scene = context.scene

        row = layout.row()
        row.template_list(
            "RENDER_UL_profiles", "",
            scene, "render_profiles",
            scene, "render_profile_index",
            rows=3,
        )
        col = row.column(align=True)
        col.operator("render.add_profile", icon='ADD', text="")
        col.operator("render.remove_profile", icon='REMOVE', text="")

        layout.prop(scene, "render_output_dir", text="Folder wyjsciowy")
        layout.operator("render.apply_profile", icon='FILE_REFRESH')

        layout.label(
            text="Render Profiles v{}".format(version.ADDON_VERSION),
            icon='INFO',
        )


class RENDER_PT_profile_edit(bpy.types.Panel):
    """Rozwijana sekcja edycji aktywnego profilu (zmiany zapisuja sie od razu)."""

    bl_label = "Edytuj profil"
    bl_parent_id = "RENDER_PT_profiles"
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = "render"
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, context):
        return profiles.active_profile(context.scene) is not None

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        item = profiles.active_profile(context.scene)
        if item is None:
            return
        layout.prop(item, "name", text="Nazwa")
        layout.prop(item, "description", text="Opis")
        layout.prop(item, "suffix", text="Sufiks pliku")
        layout.separator()
        layout.prop(item, "samples")
        layout.prop(item, "adaptive_threshold")
        layout.prop(item, "denoiser")
        layout.prop(item, "max_bounces")
        layout.separator()
        row = layout.row(align=True)
        row.prop(item, "resolution_x", text="Rozdzielczosc X")
        row.prop(item, "resolution_y", text="Y")
        layout.prop(item, "resolution_percentage")


classes = (
    RENDER_UL_profiles,
    RENDER_PT_profiles,
    RENDER_PT_profile_edit,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
```

- [ ] **Step 6: Uruchom testy — oczekiwany PASS**

```bash
cd /Users/micz/__DEV__/__blender && "$BLENDER" --background --factory-startup --python-exit-code 1 --python tests/run_tests.py
```

Oczekiwane: `12 testow, 0 bledow`.

- [ ] **Step 7: Commit**

```bash
cd /Users/micz/__DEV__/__blender && git add render_profiles/version.py render_profiles/__init__.py render_profiles/panels.py tests/run_tests.py && git commit -m "feat: lista profili z edytorem w UI oraz wersja dodatku 0.1"
```

---

### Task 9: Dokumentacja wersjonowania dla modeli AI (`CLAUDE.md`)

**Files:**
- Create: `/Users/micz/__DEV__/__blender/CLAUDE.md`

- [ ] **Step 1: Utwórz CLAUDE.md**

Pełna zawartość:

```markdown
# render_profiles — zasady dla modeli AI

## Wersjonowanie (OBOWIAZKOWE przy KAZDEJ zmianie kodu dodatku)

Wersja dodatku żyje w DWÓCH miejscach, które muszą być zawsze zgodne:

1. `render_profiles/version.py` — `ADDON_VERSION = "0.1"` (string wyświetlany w UI)
2. `render_profiles/__init__.py` — `bl_info["version"] = (0, 1, 0)` (krotka;
   `bl_info` musi być literałem parsowanym statycznie przez Blendera, więc NIE
   może importować `version.py` — synchronizujesz ręcznie)

### Zasady podbijania (zwykła arytmetyka dziesiętna)

- **+0.01 — drobna poprawka**: bugfix, literówka, zmiana etykiety/opisu,
  refaktor bez zmiany zachowania. Np. `0.1 → 0.11 → 0.12`.
- **+0.1 — większa zmiana**: nowa funkcja, zmiana UI, zmiana zachowania,
  nowy operator/panel. Np. `0.12 → 0.22`, `0.1 → 0.2`.

Po `0.19` kolejna drobna poprawka daje `0.2`. Wersji nigdy nie zmniejszamy.

### Mapowanie stringa na krotkę bl_info

Cyfry po kropce: pierwsza = drugi element krotki, druga = trzeci element.

| `ADDON_VERSION` | `bl_info["version"]` |
|-----------------|----------------------|
| `"0.1"`         | `(0, 1, 0)`          |
| `"0.11"`        | `(0, 1, 1)`          |
| `"0.2"`         | `(0, 2, 0)`          |
| `"0.22"`        | `(0, 2, 2)`          |

## Testy

Każdą zmianę kodu weryfikuj testami headless (z katalogu repo):

```bash
BLENDER="/Applications/blender/daily/blender-5.2.0-beta+daily.525c2db5aa19/Blender.app/Contents/MacOS/Blender"
"$BLENDER" --background --factory-startup --python-exit-code 1 --python tests/run_tests.py
```

Gdy ścieżka nie istnieje (nowy daily build): `ls -d /Applications/blender/daily/blender-5.2*/Blender.app/Contents/MacOS/Blender`.

## Architektura (skrót)

Profile renderu = `CollectionProperty` na `Scene` (per plik .blend), PropertyGroup
`RenderProfileItem` w `properties.py`. Dane domyślne i logika apply: `profiles.py`.
Zasiew pustych kolekcji: `handlers.py` (`load_post`). UI: `panels.py`
(UIList + pod-panel edycji). Operatory: `operators.py`. Szczegóły rozszerzania:
`render_profiles_v2_pakiet.md`.
```

- [ ] **Step 2: Commit**

```bash
cd /Users/micz/__DEV__/__blender && git add CLAUDE.md && git commit -m "docs: zasady wersjonowania i testowania dla modeli AI"
```

---

### Task 10: Weryfikacja końcowa i paczka instalacyjna

**Files:**
- żadnych nowych — weryfikacja + zip

- [ ] **Step 1: Pełny bieg testów**

```bash
cd /Users/micz/__DEV__/__blender && "$BLENDER" --background --factory-startup --python-exit-code 1 --python tests/run_tests.py; echo "exit=$?"
```

Oczekiwane: `12 testow, 0 bledow`, `exit=0`.

- [ ] **Step 2: Zbuduj paczkę instalacyjną**

```bash
cd /Users/micz/__DEV__/__blender && rm -f render_profiles.zip && zip -r render_profiles.zip render_profiles -x "*__pycache__*" "*.pyc"
```

Oczekiwane: `render_profiles.zip` zawiera `render_profiles/*.py` (7 plików, bez `__pycache__`).

- [ ] **Step 3: Weryfikacja manualna w Blenderze (użytkownik)**

Checklist do przeklikania w Blenderze 5.2 (*Edit → Preferences → Add-ons → Install from Disk* → `render_profiles.zip`, lub odśwież istniejącą instalację):

1. Panel *Render Properties → Render Profiles*: lista Draft/Work/Production, Work aktywny.
2. Kliknięcie profilu na liście → ustawienia renderu i ścieżka pliku się zmieniają.
3. Sekcja „Edytuj profil": zmiana `samples` + „Zastosuj profil" → `scene.cycles.samples` się zmienia.
4. Przycisk `+` → nowy „Profil 4" z aktualnymi ustawieniami sceny, od razu aktywny.
5. Przycisk `−` → aktywny profil znika, zaznaczenie przeskakuje sensownie.
6. Usunięcie wszystkich profili → panel nie wybucha, „Zastosuj profil" zgłasza ostrzeżenie, `−` wyszarzony.
7. Zapis pliku .blend, ponowne otwarcie → wyedytowane profile przetrwały (są w pliku).
8. Nowy plik (File → New) → domyślne Draft/Work/Production wracają.
9. Na dole panelu widoczne „Render Profiles v0.1".

- [ ] **Step 4: Commit końcowy (jeśli coś się zmieniło) i tag**

```bash
cd /Users/micz/__DEV__/__blender && git add -A && git diff --cached --quiet || git commit -m "chore: paczka instalacyjna 0.1"
git tag v0.1
```

---

## Uwagi projektowe (dla wykonawcy)

- **Per-.blend storage (decyzja użytkownika):** profile żyją w pliku .blend. Nowy plik = świeże domyślne profile. Edycje w jednym projekcie NIE przenoszą się do innych.
- **Wszystkie profile równe (decyzja użytkownika):** Draft/Work/Production można edytować i usuwać jak każdy inny profil; wracają tylko w nowym/pustym pliku.
- **Edycja na żywo:** pola w pod-panelu piszą wprost do PropertyGroup — nie ma przycisku „Zapisz". Zmiany trafiają do sceny dopiero po „Zastosuj profil" lub ponownym kliknięciu profilu na liście.
- **Timery w testach:** `bpy.app.timers` nie odpalają się w trybie `--background`, dlatego testy wołają `apply_profile`/`seed_profiles` bezpośrednio, a nie przez callback `update`.
- **`render_profiles_v2_pakiet.md`** opisuje starą architekturę (dict `PROFILES`) — nie aktualizujemy go w tym planie; CLAUDE.md zawiera skrót nowej architektury.
