# SRW Z PL1 — narzędzia source-bound i status checkpointu (2026-12-30)

Ten dokument opisuje kod i testy PL1, **nie** gotowy patch, czytankę ani pakiet
dystrybucyjny. Zwrotka jest częściowa, a własność mówców i zachowanie w grze
nie są jeszcze zatwierdzone.

## Zakres commita

- `tools/build_pl1_plan.py` — wiąże numer elementu z 1-bazową pozycją w posortowanej
  liście `extract_all_rows` dla danego rekordu STAGE. Przed użyciem tłumaczenia
  sprawdza oryginalnego mówcę i ciało JP; duplikaty adresów i konflikty są
  odrzucane, bez wyszukiwania zastępczego po podobnym tekście.
- `tools/pl1_resolver.py` — utrzymuje to samo wiązanie źródłowe. Surowe, wyrównane
  wskaźniki są dostępne wyłącznie jako diagnostyka (`candidate_links_for`).
  `links_for` wymaga jawnie przekazanych `validated_links`; bez nich resolver
  zwraca `unvalidated_speaker_links` i nie podaje nazwy mówcy. Wyjątek narracji
  nie omija tej kontroli.
- `tools/build_pl1_reading.py` — lokalny, częściowy renderer czytanek z kontrolą
  zgodności z planem. Nie tworzy ZIP-a. Bez zatwierdzonych powiązań mówców etykiety
  pozostają nierozstrzygnięte; wynik nie jest akceptowaną czytanką.
- `tools/apply_pl_translation.py` — poprawka parsera zachowująca wieloliniowe pola
  JP/PL i metadane zwrotki.
- `tests/test_pl1_resolver.py` — negatywne testy fail-closed i dokładnych właścicieli
  aliasów (`postać:`).

## Sprawdzone wyniki

Wejścia i wyniki poniżej pochodzą z lokalnej diagnostyki na jawnie wskazanych
plikach gry i zwróconym Markdown; nie są dowodem uruchomienia gry.

- Archiwum zwrotki `Z_PL1.zip`: SHA-256
  `615adfabcefcdb7d521a6a671b964d1dcac4663f5d1b3f819439fe88b1e9df0a`.
  Zaimportowane 17 plików Markdown jest bajtowo zachowane w commicie `4c0d01c`.
- `stage.bin`: SHA-256
  `9c56d42f96df7b409ccf468b24412322ed627b9cbbd656864818a404d89240dc`.
- Test in-memory na rzeczywistych wejściach: **14 212 wpisów powiązanych,
  0 błędów wiązania źródła**.
- Plan: **13 700 wierszy**, jedna kwarantanna. Kwarantanna to
  `04-wspolna-odc-10-15.md`, scena 31, element 363, `rec=28`, `off=69840`:
  w JP token `$n` występuje dwa razy, a w PL raz.
- Kontrola planu porównuje dokładnie `(file, scene, element, rec, off, PL)`:
  zero braków i zero zmian; jedyny dodatkowy wypełniony wpis po stronie czytanek
  odpowiada znanej kwarantannie.
- Słownik `00_postacie.md`: wszystkie **288** wpisów aliasów ma metadane `postać:`,
  JP i PL oraz unikalny klucz `(JP alias, owner)`. To sprawdzenie struktury
  słownika, nie dowód własności COMPDATA/ZKN.
- Pełny test `unittest discover`: **189 testów uruchomionych, OK, 2 pominięte**.
  Dodatkowe testy PL1: 5 nowych testów fail-closed.

## Blokady i wykluczenia

- Surowe skany wskaźników, markery i prototyp parsera strumienia nie są dowodem
  własności mówcy ani zatwierdzonym mechanizmem relokacji. Nie integrujemy ich jako
  dowodu własności bez osobnej walidacji.
- `reading/`, `srwz_czytanki_PL1.zip`, `translations/pl1/patch-plan.json` i
  `translations/pl1/quarantine.json` są niezatwierdzonymi artefaktami diagnostycznymi
  i **nie są częścią tego commita ani dystrybucji**.
- Nie wykonano patcha obrazu, nowego ZIP-a ani testu PCSX2. Nie ma twierdzenia
  `runtime_tested=true` ani `owner_reported_game_test=true` dla tej ścieżki PL1.
- Patch, obrazy, ZIP i runtime pozostają zablokowane do czasu walidacji własności
  wskaźników i zachowania w grze.

## Testy

Z katalogu repozytorium:

```sh
.venv-test/bin/python -m unittest discover -s srw-z-translation/tests -v
```

Środowisko `.venv-test` jest lokalne i nie jest artefaktem do dystrybucji.
