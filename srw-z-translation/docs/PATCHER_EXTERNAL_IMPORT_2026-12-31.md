# Import zewnętrznego patchera SRW Z v1.2 — 2026-12-31

## Źródło i integralność

Właściciel wskazał na Drive plik `srwz-patcher-v1.2.bundle` (praca zewnętrznego
agenta). Paczka została pobrana, zweryfikowana i wciągnięta na gałąź sesji
**fast-forwardem** — cztery oryginalne commity zachowano bez przepisywania.

| | |
|---|---|
| Plik | `srwz-patcher-v1.2.bundle` |
| Drive file ID | `1s8EERKF7hp-mZ2vKFGsFy3Rmy0WAdZ51` |
| Rodzic na Drive | `1HnENcLdKxc_2j3k5CBewUhyvYrXFhKl0` (`SRWZ`) |
| Rozmiar | **1 608 547 B** |
| MD5 | `65f460efd1472cc96be5da17ea19a1f2` |
| SHA-256 | `4237e8311d4e20026e728d716970afe3d4b7f28ffc0176953cb3bbbcb2e39512` |
| Head paczki | `88e517f2006704d5dc975715a41bfb94cca9455a` (`refs/heads/claude/srwz-patcher-v1.2`) |
| Wymagana baza | `ecfbadee955b985b34f542ebda3a7b80438b7bdc` (`main`) |
| `git bundle verify` | OK |

Lokalna kopia leży w ignorowanym `google_drive/`; samego `.bundle` nie
commitowano.

## Commity z paczki (kolejność chronologiczna)

1. `28eafbf` — działający patcher ISO, generator paczki i Czytanki PL2
2. `56cf011` — import zwrotek, paczka tłumacza v26, strony i zdolności w Czytankach
3. `836d01e` — Czytanki z dłuższymi opisami encyklopedii, wzrost i masa maszyn
4. `88e517f` — zwrotka PL3 (`14_brakujace.md`) i dłuższe opisy w Czytankach

## Zaimportowany zakres

Obowiązująca ścieżka patchera (opis: [`PATCHER.md`](PATCHER.md), wersja **1.2**
w `tools/srwz_build.py`):

- budowa polskiego ISO: `tools/srwz_build.py`, `tools/srwz_disc.py`, `tools/srwz_font.py`, `tools/srwz_views.py`
- paczka dla użytkownika: `tools/build_patcher_zip.py`, `PATCH_PL.bat`, `README_DIST_PL.md`
- Czytanki: `tools/build_czytanki.py`, `tools/czytanki_dane.py`, `data/czytanki-dane.json`
- import zwrotki / paczka tłumacza: `tools/importuj_zwrotke.py`, `tools/pakiet_tlumacza.py`, `docs/PAKIET_README.md`, `docs/PRZEPIS.md`
- testy bez plików gry: `tests/test_srwz_patcher.py`
- teksty: PL2 (uzupełnienia `12`/`13`/`14`) oraz pełna zwrotka **PL3** pod `translations/pl3/`

Starsze `tools/build_z_patch.py`, `tools/build_z_deliverable.py`,
`tools/*_surface.py` i `tools/build_pl1_reading.py` zostają w repo jako historia
i nie są używane.

Jedyny nowy plik binarny w Git to wygenerowany atlas czcionki
`tools/srwz_atlas_pl.bin` (**6 912 B**). ISO, `STAGE.BIN` i pozostałe pliki gry
nie weszły do repozytorium.

## Walidacja w sandboxie (2026-12-31)

- Suma MD5/SHA-256 pobrania zgadza się z metadanymi Drive.
- `git bundle verify`: OK; `py_compile` dziewięciu nowych skryptów: OK.
- `tests/test_srwz_patcher.py`: **19/19 OK**.
- Pełny `unittest discover -s srw-z-translation/tests` (venv `.venv-test`,
  Python 3.11.2, numpy/pillow/xxhash): **213 testów OK, 9 pominiętych**.
  To 194 wcześniejsze testy plus 19 nowych testów patchera.
- W sandboxie **nie** uruchamiano ISO, `PATCH.bat`, Play! ani PCSX2.

## Runtime — skąd pochodzi twierdzenie

Bundel zapisuje test w emulatorze **Play!** (start → początek 2. misji Randa,
początek trasy Setsuko, opcje, zapis mapy). **PCSX2 nie był uruchamiany**
(to samo mówi [`PATCHER.md`](PATCHER.md)).

Zapisujemy to jako:

- `runtime_tested=true` — **raport zewnętrznego agenta** o teście Play!,
  przeniesiony z paczki; to **nie** jest raport właściciela ani test PCSX2;
- `owner_reported_game_test=false` — właściciel nie potwierdził jeszcze tej
  ścieżki w PCSX2 (odróżnić od HD v1.4, gdzie test PCSX2 jest raportem właściciela);
- `independent_runtime_validation=false` — sandbox nie odpalał emulatora.

## Granice

Nie dodano ISO ani plików gry. Do Git trafiły kod, testy, dokumentacja,
wyekstrahowany tekst (PL2/PL3) i wygenerowany atlas czcionki. Paczka `.bundle`
zostaje w ignorowanym `google_drive/`.
