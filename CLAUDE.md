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
Zasiew pustych kolekcji: `handlers.py` (`load_post`); zasiew NIE stosuje profilu
do sceny (flaga `profiles._seeding` tłumi callback update). UI: `panels.py`
(UIList + pod-panel edycji). Operatory: `operators.py`. Szczegóły rozszerzania:
`render_profiles_v2_pakiet.md`.
