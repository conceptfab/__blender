# Audyt dodatku `render_profiles` — v0.61

- **Data:** 2026-07-04
- **Zakres:** pełny kod dodatku (`render_profiles/`, `tests/run_tests.py`), zmiany `10be211..ea33713`; najściślej sprawdzone funkcje nierecenzowane wcześniej (render_pre, obsługa silników, import/eksport JSON, pełne ustawienia Cycles)
- **Środowisko:** Blender 5.2.0 LTS Beta (hash 525c2db5aa19), testy headless
- **Wynik testów:** 21 testów, 0 błędów (exit=0)

---

### Mocne strony

- **Czysta, spójna architektura modułowa**: `properties` (dane) → `profiles` (logika) → `operators` → `handlers` → `panels`, z jawną kolejnością register/unregister i jej odwróceniem. Brak logiki UI w warstwie danych — zgodnie z opisem w CLAUDE.md.
- **Poprawny cykl życia handlerów i timerów**: rejestracje są idempotentne (`if _seed_on_load not in ...`, `if not timers.is_registered(...)`), a każdy `register()` ma symetryczny `unregister()`. Timery zwracają `None` (jednorazowe). Brak wycieków.
- **Przemyślany mechanizm zasiewu**: flaga `_seeding` + `try/finally` w `seed_profiles` poprawnie tłumi callback `_update`, dzięki czemu otwarcie starego pliku nie planuje `apply` (dobrze pokryte testem `test_seed_does_not_schedule_apply`).
- **Odporność na brak OPTIX na macOS**: przypisania `c.denoiser` i `c.preview_denoiser` owinięte w `try/except TypeError` — sensowna obrona platformowa, pokryta testem.
- **Regex szablonu skompilowany raz** na poziomie modułu (`_VAR_RE`); nieznane zmienne zostają literalnie, pusty szablon wraca do domyślnego — solidna obsługa brzegowych przypadków, dobrze przetestowana.
- **Wersjonowanie zsynchronizowane i zweryfikowane testem**: `version.ADDON_VERSION == "0.61"` i `bl_info["version"] == (0, 6, 1)` zgodne z mapowaniem z CLAUDE.md.
- **Bardzo dobre pokrycie „szczęśliwej ścieżki"** pełnego zestawu ustawień Cycles (add + apply round-trip, 40+ asercji).

---

### Problemy

#### Krytyczne (musisz naprawić)

**1. Handler `render_pre` nadpisuje ścieżkę wyjściową w renderach z linii poleceń / na farmie — łamie `-o` i `-s/-e`**
`render_profiles/handlers.py:17-22` + `profiles.py:360-361`

Handler `_apply_profile_on_render` jest `@persistent` i odpala się przed **każdym** renderem, także w trybie `blender --background plik.blend -o //wyjscie -f 1`. `apply_profile` bezwarunkowo ustawia `r.filepath = os.path.join(_output_dir(scene), format_filename(...))`, więc **nadpisuje ścieżkę podaną przez `-o`** oraz rozdzielczość i sample z profilu. W pipelinie renderfarmowym render trafi w złe miejsce i w złej rozdzielczości, po cichu.

Dlaczego krytyczne: headless/batch to standardowy sposób renderowania produkcyjnego. Zmiana jest niema (żadnego ostrzeżenia) i psuje wynik.

Jak naprawić (do wyboru):
- Nie nadpisywać `r.filepath` w handlerze `render_pre`, gdy `bpy.app.background` jest `True` (albo w ogóle nie ruszać filepath w render_pre — składanie nazwy zostawić operatorowi / callbackowi UI).
- Albo dać właściwość-przełącznik na scenie „stosuj profil przed renderem" (domyślnie wł. tylko w GUI), sprawdzaną w handlerze.

**2. Zasiew starego pliku + `render_pre` = ciche przemazanie ustawień renderu przy batchu**
`render_profiles/handlers.py:10-13, 17-22`

`_seed_on_load` (load_post, działa też w tle) zasiewa każdą pustą kolekcję profilami Draft/Work/Production i ustawia aktywny na Work. Gdy renderujesz w tle **plik sprzed dodatku** (bez profili): load_post zasiewa → aktywny = Work → `render_pre` stosuje Work → rozdzielczość pliku staje się 2000×2000, sample 256, ścieżka `nazwa_work`, niezależnie od tego, co plik faktycznie definiował. Ochrona `_seeding` przy otwarciu jest niweczona przez `render_pre` w chwili renderu.

Dlaczego krytyczne: masowe renderowanie istniejących plików tym dodatkiem zniekształca ich wynik bez śladu. Profil „Work" nie ma nic wspólnego z rzeczywistymi ustawieniami tych plików.

Jak naprawić: jak w pkt 1 (gate na `bpy.app.background` lub przełącznik). Ewentualnie nie zasiewać automatycznie w trybie background.

#### Istotne (powinieneś naprawić)

**3. Import JSON: `profile_from_dict` jest POZA blokiem try/except — plik ze złymi wartościami zostawia śmieciowy profil i rzuca nieobsłużony wyjątek**
`render_profiles/operators.py:94-107`, w parze z `profiles.py:264-267`

`profile_from_json_data` sprawdza obecność pól, ale **nie waliduje wartości**. Plik z `"engine": "MALWARE"`, `"denoiser": "FOO"` albo `"samples": "abc"` przechodzi walidację, a potem:

```
item = scene.render_profiles.add()              # element już dodany
profiles.profile_from_dict(item, profile_data)  # <-- poza try; setattr rzuca TypeError/ValueError
```

Skutek: operator wywala się tracebackiem w konsoli, a w kolekcji zostaje na wpół wypełniony, pusty profil. To realna kruchość importu (dane od użytkownika/z sieci).

Jak naprawić: przenieść `profile_from_dict` do bloku `try` (łapane typy już obejmują `TypeError`/`ValueError`), a w razie błędu usunąć dodany element (`scene.render_profiles.remove(...)`) — albo walidować i wypełniać *tymczasowy* obiekt/dict przed `add()`. Dodatkowo walidować przynależność wartości enumów w `profile_from_json_data`.

**4. „Wsparcie EEVEE" jest połowiczne — profil EEVEE nie steruje samplingiem EEVEE**
`render_profiles/profiles.py:314-356`, `panels.py:126-128` (i pozostałe poll'e)

`apply_profile` zawsze pisze do `scene.cycles.*` (sample, denoise, bounces, pattern…), nawet gdy `item.engine == 'BLENDER_EEVEE'`. EEVEE ignoruje `scene.cycles` — jego ustawienia żyją w `scene.eevee`. Panele edycji sekcji samplingu są ukryte dla EEVEE (poll `engine == 'CYCLES'`), więc profil EEVEE realnie kontroluje tylko: silnik + rozdzielczość + nazwę pliku. Wszystkie zapamiętane „samples/denoise" są dla EEVEE martwe.

Dlaczego istotne: użytkownik tworzący profil EEVEE oczekuje kontroli nad jego jakością, a dostaje pustą skorupę. To nie crash, ale funkcja jest reklamowana szerzej, niż działa.

Jak naprawić: albo (a) dopisać mapowanie na `scene.eevee` dla profili EEVEE i odpowiednie pod-panele, albo (b) świadomie ograniczyć zakres i udokumentować w opisie/UI, że profile EEVEE ustawiają tylko silnik/rozdzielczość/nazwę (a `bl_info["description"]`, wciąż mówiące „Profile renderu Cycles", zaktualizować).

**5. `render_pre` walczy z ręcznymi zmianami użytkownika w GUI**
`render_profiles/handlers.py:17-22`

To samo nadpisanie co w pkt 1, ale w trybie interaktywnym: jeśli użytkownik ręcznie zmieni rozdzielczość albo ścieżkę wyjściową w standardowym panelu Output i naciśnie F12, profil po cichu to cofa. Zachowanie jest zamierzone (commit 618e9bf) i przetestowane (`test_render_pre_applies_active_profile`), ale jako produkt bywa zaskakujące. Zmiana silnika (`r.engine = ...`) w `render_pre` również jest ryzykowna (przełączenie silnika w chwili startu renderu).

Jak naprawić: rozważyć przełącznik „auto-stosuj przed renderem" (domyślnie wł.), by dać użytkownikowi wyjście, oraz nie ustawiać `r.engine` w render_pre, jeśli już jest zgodny.

#### Drobne (miło mieć)

**6. Timer `_apply_active_profile` stosuje profil do `bpy.context.scene`, nie do sceny, która wywołała update**
`render_profiles/properties.py:160-165`

Callback `_update(self, context)` zna właściwą scenę, ale timer i tak sięga po `bpy.context.scene`. Przy wielu scenach / przypiętym panelu properties możliwe jest zastosowanie profilu do niewłaściwej sceny. Rzadki przypadek. Można przekazać identyfikator sceny do celu timera (np. domknięcie na nazwie sceny).

**7. Kolizje nazw „Profil N" po usuwaniu ze środka listy**
`render_profiles/operators.py:33` — `"Profil {}".format(len(...))` po usunięciu środkowych profili potrafi wygenerować duplikat nazwy. Nazwa jest edytowalna, więc to kosmetyka.

**8. `bl_info["description"]` i domyślny opis nieaktualne** — mówią „Cycles", choć dodatek obsługuje też EEVEE i szablony nazw. Drobny nit dokumentacyjny.

---

### Nadmiarowy kod

- **Lista pól profilu istnieje w PIĘCIU miejscach**: deklaracje w `RenderProfileItem` (`properties.py:9-157`), krotka `PROFILE_FIELDS` (`profiles.py:56-97`), `DEFAULT_PROFILE_FIELD_VALUES` (`profiles.py:100-141`), ręczne przepisania w `copy_scene_settings_to_profile` (`profiles.py:196-236`) i w `apply_profile` (`profiles.py:310-359`). Dodanie jednego pola wymaga edycji w 5 miejscach — to główny dług utrzymaniowy tego kodu. `DEFAULT_PROFILE_FIELD_VALUES` w praktyce duplikuje defaulty już zapisane w `PropertyGroup` i jest używane wyłącznie w migracji v1.
- Brak martwych importów/właściwości — wszystkie importy (`json`, `re`, `os`, `bpy`, `ExportHelper/ImportHelper`) są używane.
- `render_profiles_v2_pakiet.md` opisuje starą architekturę (dict `PROFILES`) — leżący w repo artefakt, już nieaktualny (CLAUDE.md sam to odnotowuje). Warto go usunąć lub oznaczyć jako archiwalny.

---

### Rekomendacje (ulepszenia i optymalizacje)

- **Uczynić apply/copy data-driven**: większość pól mapuje się 1:1 na `scene.cycles.<pole>`; wyjątki (`engine→r.engine`, `device→c.device`, `resolution_*→r.*`, `name/description/suffix` — nieaplikowane) to mała lista specjalna. Pętla po `PROFILE_FIELDS` z tabelą wyjątków skasowałaby ~90 linii duplikacji i zredukowała „5 miejsc" do 2. Owinięcie każdego `setattr` w `try/except TypeError` przy okazji uodporniłoby apply na wszystkie enumy platformowe, nie tylko `denoiser`.
- **Optymalizacja render_pre dla animacji**: `render_pre` odpala się raz na klatkę, więc pełny `apply_profile` (~40 przypisań + składanie nazwy) wykonuje się dla każdej klatki animacji. Ścieżka i tak jest stała między klatkami. Można stosować profil raz (np. na `render_init`) zamiast `render_pre`, albo pominąć, jeśli już zastosowany.
- **Sanityzacja `{preset}`/`{suffix}` w nazwie pliku**: świadomie odłożona (YAGNI), ale `/` w nazwie profilu wejdzie do ścieżki. Wystarczyłby prosty `re.sub` na znakach ścieżki.
- **Draw hot-path** jest w porządku: `active_profile` to tani lookup, regex prekompilowany, brak alokacji per-redraw. Bez zastrzeżeń.

---

### Pokrycie testami

Mocne pokrycie ścieżek szczęśliwych; luki dokładnie w miejscach najnowszych, najbardziej ryzykownych funkcji:

- **Brak testu na błędny import JSON** (zły enum, zły typ, brak `schema`, uszkodzony JSON) — czyli dokładnie scenariusza z problemu #3. Test `test_export_import_...` sprawdza wyłącznie round-trip poprawnych danych.
- **Brak testu migracji v1** (`profile_from_json_data` z `version == 1`) — cała gałąź `DEFAULT_PROFILE_FIELD_VALUES` jest niepokryta.
- **Brak testu zachowania w tle / interakcji z `-o`** (problemy #1, #2) — trudne do zasymulowania headless, ale można przynajmniej przetestować, że handler nie ustawia filepath, gdy `bpy.app.background` (po wprowadzeniu poprawki).
- **EEVEE**: `test_apply_profile_from_item` ustawia `engine='BLENDER_EEVEE'` i sprawdza `r.engine`, ale nic nie weryfikuje o `scene.eevee` — luka w #4 jest niewidoczna dla testów.
- **render_pre**: `test_render_pre_applies_active_profile` dobrze potwierdza, że nadpisanie jest zamierzone (samples 1→1024, filepath). Brak testu na błędną obsługę operatora importu (ścieżka `{'CANCELLED'}`).

Rekomendacja: dodać 3-4 testy — malformed JSON (oczekiwany `{'CANCELLED'}` bez śmieciowego profilu w kolekcji), migracja v1, oraz (po poprawce) pominięcie filepath w trybie background.

---

### Werdykt

**Gotowe do użycia produkcyjnego? Po poprawkach.**

Rdzeń (kolekcja profili, seeding, UI, szablony nazw, import/export happy-path, cykl życia handlerów) jest solidny i dobrze przetestowany, ale handler `render_pre` po cichu nadpisuje ścieżkę wyjściową i ustawienia renderu w renderach headless/na farmie oraz przy batchu starych plików (problemy #1 i #2) — a to jest właśnie definicja „produkcji". Po zbramkowaniu render_pre względem trybu tła (lub przełącznikiem) i uszczelnieniu importu JSON (#3) dodatek będzie gotowy.
