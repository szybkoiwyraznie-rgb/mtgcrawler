# SRW Z PL1 — narzędzia source-bound i status checkpointu (2026-12-30)

Ten dokument opisuje kod, testy i prowizoryczne handoffy PL1. **Nie jest** gotowym
patchem ani dowodem uruchomienia gry. Zwrotka jest częściowa, a własność mówców
i zachowanie w grze nie są jeszcze zatwierdzone.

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

## Granice walidacji i artefakty

- Surowe skany wskaźników, markery i prototyp parsera strumienia nie są dowodem
  własności mówcy ani zatwierdzonym mechanizmem relokacji. Nie integrujemy ich jako
  dowodu własności bez osobnej walidacji.
- `reading/`, `srwz_czytanki_PL1.zip`, `translations/pl1/patch-plan.json` i
  `translations/pl1/quarantine.json` są dołączone jako **prowizoryczne, niezatwierdzone
  artefakty handoffu**. Ich obecność w repozytorium nie oznacza akceptacji tłumaczenia,
  poprawności aliasów ani walidacji runtime. W nowych receiptach pole
  `provisional_artifacts_distributed` oznacza włączenie do tego handoffu, a
  `provisional_artifacts_accepted` pozostaje `false`.
- Decyzja właściciela z 2026-12-30: JSON, Markdown i prowizoryczne artefakty handoffu
  mogą być w repozytorium; binaria ISO są wykluczone. Istniejące reguły `.gitignore`
  nadal wykluczają proprietary game files i lokalne środowiska pracy.
- Nie wykonano patcha obrazu ani testu PCSX2. Nie ma twierdzenia
  `runtime_tested=true` ani `owner_reported_game_test=true` dla tej ścieżki PL1.
  Stary ZIP jest jedynie prowizorycznym handoffem, nie zatwierdzoną czytanką.

## Testy

Z katalogu repozytorium:

```sh
.venv-test/bin/python -m unittest discover -s srw-z-translation/tests -v
```

Środowisko `.venv-test` jest lokalne i nie jest artefaktem do dystrybucji.

## Pełny handoff — gdzie zatrzymała się praca

### Zapisane w repozytorium

Kod narzędzi, poprawka parsera, testy, dokumentacja checkpointu, oba prowizoryczne
drzewa `reading/` oraz kopie diagnostyk z `/tmp` w `diagnostics/pl1/` są w PR #52.
Binaria ISO nie są włączane. Najważniejsze granice są opisane powyżej; poniżej
znajduje się dokładniejszy stan zatrzymania.

### Diagnostyka, która nie jest zaakceptowanym wynikiem

Poniższe pozycje są zachowane w `diagnostics/pl1/` pod tymi samymi nazwami;
ścieżki `/tmp` poniżej oznaczają ich pierwotną lokalizację.

- `/tmp/pl1-plan-before.json`, `/tmp/pl1-plan-after.json`,
  `/tmp/pl1-quarantine-before.json` i `/tmp/pl1-quarantine-after.json` — kontrola
  ordinalna; po stronie planu 14 212 wpisów, 13 700 planowanych wierszy i jedna
  kwarantanna. Nie zastępuje to zatwierdzonego planu dystrybucyjnego.
- `/tmp/pl1-reading-after/` — 13 700 wyrenderowanych wierszy diagnostycznych i
  121 nierozstrzygniętych etykiet; nie jest akceptowaną czytanką.
- `/tmp/parse_streams_v5.py` i powiązane JSON-y — 7 142 markery, 328 segmentów,
  15 437 linków obejmujących 14 211/14 212 wierszy PL1; brakuje narracji z sceny
  4, element 404 (`rec=1`, `off=0xb260`). Wykryto 934 wiersze z wieloma linkami
  i 31 surowych konfliktów ID. To nie jest dowód własności.
- `/tmp/parse_streams_v6.py` — po wykluczeniu markerów wewnątrz istniejących
  segmentów: 316 nie nakładających się segmentów i identyczne krotki linków jak
  v5. Nadal nie waliduje terminacji komend ani własności mówców.
- `/tmp/test_v5_resolver.py` — eksperyment in-memory z wstrzykniętymi linkami v5:
  14 212 powiązań źródłowych i zero błędów źródła, ale 14 078 resolved,
  133 unresolved i jedna narracja. Nie jest zintegrowanym resolverem.
- `/tmp/test_strict_resolver.py` — eksperyment compatibility screen:
  13 903 resolved, 308 unresolved i jedna narracja; przyczyny obejmowały 265
  konfliktów nazw, 37 przypadków bez jednoznacznego właściciela i 6 konfliktów
  ID mówcy. Nie zaakceptowano tych reguł.
- `/tmp/compare_strict.py` — 200 zmian względnymi wariantami: 175 resolved→
  unresolved (167 ID441, 5 ID185, 3 ID300) oraz 25 zmian ID415 `マリア`.
- `/tmp/structural_link_scan.py`, `/tmp/all_rows_structural.py`,
  `/tmp/strict_identity_scan.py`, `/tmp/identity_substring_scan.py` i pozostałe
  skany strukturalne/identyfikacyjne — diagnostyka z fałszywymi pozytywami;
  nie są resolverami własności ani walidacją runtime.

### Artefakty prowizoryczne i diagnostyka lokalna

- `srw-z-translation/reading/pl1/` i `srw-z-translation/reading/srwz_czytanki_PL1.zip`:
  stare, niezatwierdzone czytanki dołączone jako prowizoryczny handoff; nie są
  akceptowanym wynikiem ani dowodem runtime.
- `srw-z-translation/reading/pl1-after/`: nowszy historyczny zrzut diagnostyczny
  (13 700 wierszy, 121 nierozstrzygniętych etykiet), wygenerowany przed końcowym
  zabezpieczeniem fail-closed resolvera. Nie jest obecnym outputem ani akceptowaną
  czytanką. Skorygowano w nim jedynie statusowe sformułowania README/nagłówków
  i metadane; treść wypowiedzi pozostała bez zmian.
- `srw-z-translation/translations/pl1/patch-plan.json` i
  `srw-z-translation/translations/pl1/quarantine.json`: stare, nieodświeżone
  artefakty diagnostyczne dołączone do handoffu, nie jako zatwierdzony plan patcha.
- `/tmp/command-stream*.json`, `/tmp/pl1-resolution.json` i pozostałe surowe
  zrzuty mają kopie w `diagnostics/pl1/`; oryginały pozostają w `/tmp`. To
  diagnostyka, nie dowód własności.

### Następny krok

Najpierw trzeba walidować granice i terminację strumienia v5 oraz dokładną
własność `postać:`/COMPDATA/ZKN. Dopiero negatywnie przetestowana reguła może
zostać zintegrowana. Następnie należy ponownie zbudować plan/czytankę i wykonać
strict runtime validation. Prowizoryczne artefakty mogą być przechowywane w repo,
ale nie wolno traktować ich ani powyższych diagnostyk jako akceptacji; binaria ISO
pozostają poza Git.
