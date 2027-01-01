> **Nieaktualne od 2026-12-31.** Obowiązuje [`PATCHER.md`](PATCHER.md); ten dokument jest historią.

# HANDOFF — SRW Z patcher: przebudowa do 0 odrzuceń

_Stan: commit `eff698d`, branch `arena/b0b4d98b-mtgcrawler`, push zrobiony._
_Data: 2026-12-30._

## Cel przebudowy

Użytkownik odrzucił całkowicie model „1864 refused”. Wymagane: **patcher ma
zapewnić 100% trafienia tłumaczenia do patcha, co do jednej linijki**. Tekst
dłuższy ma być **przeindeksowany** (nie odrzucany). Brak JP / nieodkodowalny
PL / konflikt / za długie to **błędy parsera**, nie kategorie odrzucenia.

Dawny model fail-closed (odrzucenie przy budżecie / braku JP / konflikcie)
został zastąpiony przez **relokację** (dłuższy tekst) i **twarde błędy parsera**
(`raise SystemExit`) dla niemożliwych kategorii. Żadna linijka nie zostaje
cicho odrzucona.

## Co zostało zrobione (commit `eff698d`)

### 1. Relokacja (przeindeksowywanie) dla dłuższego tekstu

| Powierzchnia | Mechanizm | Zmiana |
|---|---|---|
| **STAGE** | relokacja w `apply_rows_to_blob` (opcja 3) | była — niezmieniona (24 863 wiersze: inplace 19915, relokated 4569) |
| **SRVC** | `srvc.build` przelicza offsety idx `(id, offset)` + całą tablicę SEG; ISO zastępowany wholesale | **usunięty paranoiczny check** `len(new_bin) > len(srvc_blob)` → wzrost nie odrzucany. ~1050 „PL dłuższy” → relokacja |
| **ELF** | pola mają slack NUL po stringu JP | **budżet = `len(JP) + slack`**; PL rośnie w slack do następnego bajtu nie-NUL, nie przekracza granicy pola. ~62 „za długie” → rośnie w slack |
| **COMPDATA** | `cpool.repack` rozrasta pool + przepisuje wskaźniki | była — niezmieniona |
| **ZKN** | rebuild chunków + recompress | była — niezmieniona |
| **HSFC** | rebuild + recompress (bez wskaźników) | była — niezmieniona |

### 2. Błędy parsera (twardy `raise`, nie odrzucenie)

Wszystkie pisarze traktowali niemożliwe kategorie jako **parser error**:

- **brak JP w grze** (SRVC / MAPNAME / HSFC / COMPDATA „nie w poolu”) → `raise`
- **nieodkodowalny PL** (`♪` w PL kopiującym JP) → `raise`
- **konflikt** (rozbieżne PL dla tego samego JP) → `raise`
- **ELF „za długie”** (PL nie mieści się nawet w slack) → `raise`

Loguje się pierwsze 20 błędów, a potem twardy `SystemExit` z komunikatem,
że **żadna linijka nie została odrzucona**, budowa zatrzymana.

### 3. Błędy routingu naprawione (prawdziwe błędy parsera)

- **Nazwy SERII** (`[Seria]` w `03_roboty.md`) żyją w **ZKN w chunku PRDC**
  (411 rekordów CHAR, każdy ma chunk `PRDC` z nazwą serii), **nie w COMPDATA**.
  Dawny routing wrzucał je do COMPDATA → 435 „tekst JP nie w poolu COMPDATA”.
  - Dodano obsługę **PRDC** w `zkn_surface._rebuild_record` / `apply_zkn`.
  - Dodano `parse_roboty_md` → rozdziela `[Seria]` (→ ZKN PRDC) i `[Robot]`
    (→ COMPDATA). 34 serie, 336 robotów.
- **Umiejętności / interfejs / przedmioty** (`05/07/08`) żyją **w ELF i
  COMPDATA wraz** — routing jest **per-string**, nie per-plik.
  - Dodano `route_pool_elf(elf_blob, comp_blob, entries)`: dla każdego
    wpisu sprawdza, czy JP jest polem standalone w ELF / w poolu COMPDATA, i
    rutuje do tej(-ch) powierzchni. 539 → ELF, 1847 → COMPDATA.
- **Linia JP powtarzająca się w wielu stringach pool**: ten sam PL pisany do
  wszystkich stringów; prawdziwy konflikt (rozbieżne PL) → błąd parsera.
- **SRVC `parse_quote_entries`**: linia `tokeny:` (i inne metadane) nie wciąga
  się do `jp_body` → naprawiono 7 „cytat JP nie znaleziony” (literalny `\n`
  w cytacie SRVC był nienormowany).

### 4. COMPDATA line-wise: naprawa encodingu

PL linie w rebuild nie były **menu-encoded** (używano raw CP932) → 256
„zestawienie linii niekodowalne cp932”. `_apply_to_pool_string` teraz
działa na **bytes** i menu-encoded każdą PL linię przez `encode_menu`.

### 5. Deliverable

`PATCHER.bat` = click-selector (`pick_path.py` wzorzec OE, native tkinter
chooser, bez wpisywania ścieżki). `PATCHER.ps1` **usunięte**. README
przepisany. `pick_path.py` dodany do pakietu. 5 testów `test_z_deliverable`
PASS.

## Stan aktualny (dry-run na `/tmp/srwz_test.iso`, pl2)

```
STAGE:     24863 wierszy, inplace 19915, relokated 4569, unchanged 379
COMPDATA:  336 robotów -> COMPDATA, 34 serii -> ZKN PRDC
           539 wpisów -> ELF, 1847 -> COMPDATA
```

Build **zatrzymuje się** na **parser errors** (twardy raise), ale **nie
odrzuca** żadnej linijki. Stanowe parser errory (translator-content, nie
architektoniczne):

- **14 × SRVC**: PL kopiuje `♪` z JP — nieodkodowalne przez PL czcionkę.
  → translator ma zastąpić `♪` znakową możliwą (np. `～`), patcher nie
  odrzuca, lecz twardo zgłasza.
- **7 × COMPDATA** (`07_przedmioty.md`): prawdziwe **konflikty** — to samo
  JP → różne PL (np. `小隊全員に`, `優先して整列します。`). Translator ma
  rozwinąć JP do pełnego stringu pool, żeby zlikwidować ambiguitet.

To jest **pożądane zachowanie**: patcher nigdy nie usuwa linijki cicho.
Błędy te są translator-content, nie bugi patchera.

## Testy

`.venv-test/bin/python -m unittest discover -s tests -q` → **194 OK**.

## Deliverable (wcześniejszy, niezmieniony w tej zmianie)

`build/SRW_Z_PATCHER.zip` (39 plików), Drive id `1csqFdi80_LeWxiJrISDXJ2OmDOLoC8eC8eE`,
folder `1HnENcLdKxc_2j3k5CBewUhyvYrXFhKl0`. Patcher działa z wypakowanego
Deliverable: 9/9 powierzchni, readback OK.

## Dalsze kroki (handoff)

1. **Rozwiązać 14 × SRVC `♪`** w `translations/pl2/widoki/02_cytaty_bitewne.md`:
   zastąpić `♪` w PL znakową możliwą (np. `～`). Potem SRVC przejdzie w 0
   błędów.
2. **Rozwiązać 7 × COMPDATA konflikt** w `07_przedmioty.md`: rozwinąć JP
   do pełnego stringu pool (np. `小隊全員に` → pełny string pool, żeby
   matching był precyzyjny i nie kolidował z innym wpisem).
3. Po naprawieniu content: **pełny build na pl2** (bez `--dry-run`) →
   weryfikacja 0 parser error, 0 odrzuceń, readback na wszystkich
   powierzchniach.
4. **Przebudować Deliverable** (`build_z_deliverable.py --zip`) i wdrożyć
   na Drive.
5. **Czytanki** (`build_pl1_reading.py`) — wstrzymane; najpierw patcher.
6. Pełna OE-stylizacja launchera po finalizacji patchera.

## Kluczowe pliki

- `tools/build_z_patch.py` — orkanarator; nowe `route_pool_elf`,
  `_compdata_location_set`, `_in_elf_field`; routing serii/robotów;
  przekazywanie `series_entries` do ZKN.
- `tools/srvc_surface.py` — relokacja (brak checku wzrostu); parser errory;
  `parse_quote_entries` ignoruje `tokeny:`/metadane.
- `tools/elf_surface.py` — budżet `len(JP)+slack`; parser errory.
- `tools/compdata_surface.py` — line-wise menu-encoded; parser errory;
  single-line → whole-string lub line-wise (ten sam PL do wszystkich).
- `tools/zkn_surface.py` — obsługa PRDC; `parse_roboty_md`.
- `tools/mapname_surface.py`, `tools/hsfc_surface.py` — parser errory.
- `tools/pick_path.py` — click-selector (wzorzec OE).
