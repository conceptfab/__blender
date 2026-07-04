# Zmienne w nazwach plików renderów — Plan implementacji

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Nazwa pliku wyjściowego renderu składana z edytowalnego szablonu ze zmiennymi `{blend_name}`, `{resX}`, `{resY}`, `{preset}`, `{suffix}` zamiast sztywnego `<projekt>_<sufiks>`.

**Architecture:** Jedno pole `Scene.render_filename_template` (StringProperty, wspólne dla wszystkich profili, domyślnie `"{blend_name}_{suffix}"` = dotychczasowe zachowanie). Nowa funkcja `profiles.format_filename(scene, item)` podstawia zmienne regexem — nieznane zmienne (literówki) zostają w nazwie literalnie, pusty szablon wraca do domyślnego. `apply_profile` używa tej funkcji; panel dostaje pole edycji szablonu. Wersja dodatku rośnie o 0.1 → **0.2** (nowa funkcja, zgodnie z CLAUDE.md).

**Tech Stack:** Blender Python API (bpy), regex (`re`), testy headless na Blenderze 5.2.0 beta.

---

## Środowisko testowe

Komenda testów (z katalogu repo `/Users/micz/__DEV__/__blender`):

```bash
BLENDER="/Applications/blender/daily/blender-5.2.0-beta+daily.525c2db5aa19/Blender.app/Contents/MacOS/Blender"
"$BLENDER" --background --factory-startup --python-exit-code 1 --python tests/run_tests.py
```

Gdy ścieżka nie istnieje (nowy daily build): `ls -d /Applications/blender/daily/blender-5.2*/Blender.app/Contents/MacOS/Blender`.

Stan wyjściowy: 13 testów, 0 błędów (tag `v0.1`). Praca na gałęzi `main`.

**Kontekst kodu:** `apply_profile` w `render_profiles/profiles.py` kończy się dziś liniami:

```python
    filename = "{}_{}".format(_project_name(), item.suffix)
    r.filepath = os.path.join(_output_dir(scene), filename)
```

Właściwości sceny (w tym `render_output_dir` z `update=_update`) rejestruje `render_profiles/properties.py`; callback `_update` odracza apply przez timer i pomija go podczas zasiewu (flaga `profiles._seeding`). Panel: `render_profiles/panels.py` (`RENDER_PT_profiles.draw`).

---

## Struktura plików

| Plik | Akcja | Odpowiedzialność |
|------|-------|------------------|
| `render_profiles/profiles.py` | Modify | `DEFAULT_FILENAME_TEMPLATE`, `_VAR_RE`, `_filename_vars()`, `format_filename()`, użycie w `apply_profile` |
| `render_profiles/properties.py` | Modify | nowa właściwość `Scene.render_filename_template` |
| `render_profiles/panels.py` | Modify | pole „Szablon nazwy" w panelu |
| `render_profiles/version.py` | Modify | `ADDON_VERSION = "0.2"` |
| `render_profiles/__init__.py` | Modify | `bl_info["version"] = (0, 2, 0)` |
| `tests/run_tests.py` | Modify | 5 nowych testów + aktualizacja testu wersji |

---

### Task 1: Właściwość szablonu + `format_filename`

**Files:**
- Modify: `render_profiles/properties.py`
- Modify: `render_profiles/profiles.py`
- Test: `tests/run_tests.py`

- [ ] **Step 1: Dopisz failing testy**

Dopisz do `tests/run_tests.py` (przed `def main():`) DOKŁADNIE:

```python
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
```

- [ ] **Step 2: Uruchom testy — oczekiwany FAIL**

```bash
cd /Users/micz/__DEV__/__blender && "$BLENDER" --background --factory-startup --python-exit-code 1 --python tests/run_tests.py; echo "exit=$?"
```

Oczekiwane: `17 testow, 4 bledow` — `test_filename_template_property` pada z `AttributeError: 'Scene' object has no attribute 'render_filename_template'`, pozostałe trzy z `AttributeError: module ... has no attribute 'format_filename'`. exit=1.

- [ ] **Step 3: Dodaj szablon i podstawianie w `render_profiles/profiles.py`**

Na górze pliku dopisz do importów (po `import bpy` / `import os`):

```python
import re
```

Po linii `_seeding = False` (i jej komentarzu) dopisz:

```python
# Domyslny szablon nazwy pliku — odtwarza historyczne zachowanie <projekt>_<sufiks>.
DEFAULT_FILENAME_TEMPLATE = "{blend_name}_{suffix}"

# Zmienna w szablonie: {nazwa} (litery/cyfry/podkreslenia, nie zaczyna sie cyfra).
_VAR_RE = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")
```

Przed funkcją `apply_profile` dopisz:

```python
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
```

- [ ] **Step 4: Zarejestruj właściwość w `render_profiles/properties.py`**

W `register()`, bezpośrednio PO bloku `bpy.types.Scene.render_output_dir = ...`, dopisz:

```python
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
```

W `unregister()`, bezpośrednio PRZED linią `del bpy.types.Scene.render_output_dir`, dopisz:

```python
    del bpy.types.Scene.render_filename_template
```

- [ ] **Step 5: Uruchom testy — oczekiwany PASS**

Ta sama komenda. Oczekiwane: `17 testow, 0 bledow`, exit=0.

- [ ] **Step 6: Commit**

```bash
cd /Users/micz/__DEV__/__blender && git add render_profiles/profiles.py render_profiles/properties.py tests/run_tests.py && git commit -m "feat: szablon nazwy pliku renderu ze zmiennymi"
```

---

### Task 2: `apply_profile` używa szablonu

**Files:**
- Modify: `render_profiles/profiles.py`
- Test: `tests/run_tests.py`

- [ ] **Step 1: Dopisz failing test**

Dopisz do `tests/run_tests.py` (przed `def main():`) DOKŁADNIE:

```python
@test
def test_apply_profile_uses_template():
    scene = fresh_scene("test_tpl_apply")
    profiles.seed_profiles(scene)
    scene.render_filename_template = "{preset}_{resX}"
    item = scene.render_profiles[2]  # Production
    profiles.apply_profile(scene, item)
    assert scene.render.filepath.endswith("Production_4000"), scene.render.filepath
```

- [ ] **Step 2: Uruchom testy — oczekiwany FAIL**

Oczekiwane: `18 testow, 1 bledow` — filepath kończy się `untitled_final` (stara, sztywna nazwa). exit=1.

- [ ] **Step 3: Podepnij szablon w `apply_profile`**

W `render_profiles/profiles.py`, w funkcji `apply_profile`, zamień linię:

```python
    filename = "{}_{}".format(_project_name(), item.suffix)
```

na:

```python
    filename = format_filename(scene, item)
```

- [ ] **Step 4: Uruchom testy — oczekiwany PASS**

Oczekiwane: `18 testow, 0 bledow`, exit=0. Uwaga: istniejący `test_apply_profile_from_item` (asercja `endswith("untitled_final")`) MUSI dalej przechodzić — świeża scena ma domyślny szablon `{blend_name}_{suffix}`, który daje identyczną nazwę jak stary kod.

- [ ] **Step 5: Commit**

```bash
cd /Users/micz/__DEV__/__blender && git add render_profiles/profiles.py tests/run_tests.py && git commit -m "feat: apply_profile sklada nazwe pliku z szablonu"
```

---

### Task 3: Pole szablonu w panelu

**Files:**
- Modify: `render_profiles/panels.py`

- [ ] **Step 1: Dodaj pole w `RENDER_PT_profiles.draw`**

W `render_profiles/panels.py`, w metodzie `draw` klasy `RENDER_PT_profiles`, bezpośrednio PO linii:

```python
        layout.prop(scene, "render_output_dir", text="Folder wyjsciowy")
```

dopisz:

```python
        layout.prop(scene, "render_filename_template", text="Szablon nazwy")
```

- [ ] **Step 2: Uruchom testy — oczekiwany PASS (bez regresji)**

```bash
cd /Users/micz/__DEV__/__blender && "$BLENDER" --background --factory-startup --python-exit-code 1 --python tests/run_tests.py; echo "exit=$?"
```

Oczekiwane: `18 testow, 0 bledow`, exit=0 (UI nie ma testu headless — draw nie wykonuje się w tle; weryfikacja manualna w Task 5).

- [ ] **Step 3: Commit**

```bash
cd /Users/micz/__DEV__/__blender && git add render_profiles/panels.py && git commit -m "feat: pole szablonu nazwy pliku w panelu"
```

---

### Task 4: Podbicie wersji do 0.2

Nowa funkcja = +0.1 zgodnie z CLAUDE.md. Mapowanie: `"0.2"` → `(0, 2, 0)`.

**Files:**
- Modify: `render_profiles/version.py`
- Modify: `render_profiles/__init__.py`
- Test: `tests/run_tests.py`

- [ ] **Step 1: Zaktualizuj test wersji (failing)**

W `tests/run_tests.py`, w funkcji `test_version_and_ui_classes`, zamień linie:

```python
    assert version.ADDON_VERSION == "0.1"
    import render_profiles as pkg
    assert pkg.bl_info["version"] == (0, 1, 0)
```

na:

```python
    assert version.ADDON_VERSION == "0.2"
    import render_profiles as pkg
    assert pkg.bl_info["version"] == (0, 2, 0)
```

- [ ] **Step 2: Uruchom testy — oczekiwany FAIL**

Oczekiwane: `18 testow, 1 bledow` — `FAIL test_version_and_ui_classes` (`AssertionError`). exit=1.

- [ ] **Step 3: Podbij wersję**

W `render_profiles/version.py` zamień:

```python
ADDON_VERSION = "0.1"
```

na:

```python
ADDON_VERSION = "0.2"
```

W `render_profiles/__init__.py` zamień:

```python
    "version": (0, 1, 0),  # sync z version.ADDON_VERSION; zasady: CLAUDE.md
```

na:

```python
    "version": (0, 2, 0),  # sync z version.ADDON_VERSION; zasady: CLAUDE.md
```

- [ ] **Step 4: Uruchom testy — oczekiwany PASS**

Oczekiwane: `18 testow, 0 bledow`, exit=0.

- [ ] **Step 5: Commit**

```bash
cd /Users/micz/__DEV__/__blender && git add render_profiles/version.py render_profiles/__init__.py tests/run_tests.py && git commit -m "chore: wersja 0.2 (szablon nazwy pliku)"
```

---

### Task 5: Weryfikacja końcowa i paczka

**Files:** żadnych nowych — weryfikacja + zip + tag

- [ ] **Step 1: Pełny bieg testów**

```bash
cd /Users/micz/__DEV__/__blender && "$BLENDER" --background --factory-startup --python-exit-code 1 --python tests/run_tests.py; echo "exit=$?"
```

Oczekiwane: `18 testow, 0 bledow`, `exit=0`.

- [ ] **Step 2: Zbuduj paczkę i tag**

```bash
cd /Users/micz/__DEV__/__blender && rm -f render_profiles.zip && zip -r render_profiles.zip render_profiles -x "*__pycache__*" "*.pyc" && git tag v0.2
```

Oczekiwane: zip z 7 plikami `.py` (bez `__pycache__`), tag `v0.2` założony.

- [ ] **Step 3: Weryfikacja manualna w Blenderze (użytkownik)**

1. Odśwież dodatek (Install from Disk → `render_profiles.zip`), panel pokazuje „Render Profiles v0.2".
2. Pole „Szablon nazwy" widoczne pod „Folder wyjsciowy" z wartością `{blend_name}_{suffix}`.
3. Wpisz `{blend_name}_{resX}x{resY}_{preset}` → po „Zastosuj profil" (profil Work) ścieżka kończy się `<nazwa_pliku>_2000x2000_Work`.
4. Literówka `{rexX}` w szablonie → zostaje literalnie w ścieżce (widać w polu Output).
5. Wyczyść pole szablonu → nazwa wraca do `<nazwa_pliku>_work`.
6. Zmiana szablonu przy zaznaczonym profilu odświeża ścieżkę automatycznie (timer update).

---

## Uwagi projektowe (dla wykonawcy)

- **Decyzje użytkownika:** szablon globalny per scena (nie per profil); składnia `{var}`; zmienne: wymagane 4 + `{suffix}`; nieznane zmienne zostają literalnie.
- **Kompatybilność wsteczna:** domyślny szablon `{blend_name}_{suffix}` daje bit-w-bit te same nazwy co stary kod — istniejące testy filepath przechodzą bez zmian.
- **`{resX}`/`{resY}`** to rozdzielczość PROFILU (`item.resolution_x/y`), nie chwilowa rozdzielczość sceny — spójne z tym, że apply i tak ją nadpisuje.
- **Sanityzacja znaków** (np. `/` w nazwie profilu użytego przez `{preset}`) — świadomie poza zakresem (YAGNI); Blender sam sygnalizuje niepoprawne ścieżki.
- **Zasiew a nowa właściwość:** `render_filename_template` nie jest ruszany przez `seed_profiles` — flaga `_seeding` i test `test_seed_does_not_schedule_apply` pozostają bez zmian.
