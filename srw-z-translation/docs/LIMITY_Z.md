# Limity tekstu w SRW Z — co zmierzono, a czego nie

> **Aktualny odczyt (2026-12-29):** sekcje 1–8 opisują stan pakietu v4 i są
> historią pomiarów. Aktualny pakiet to **v25 (§31)**, a §30 zapisuje
> synchronizację README v24; późniejsze sekcje §12 i §23–§29 zastępują
> wcześniejsze otwarte punkty dotyczące relokacji, pól nazw, tokenów i cytatów. Czcionka: właściciel potwierdził ścieżkę dialogową
> w PCSX2 28.12.2026 (§5 jest historyczne — patrz `FONT_RESEARCH.md`, kit v5).
> Kolumna EN została usunięta od v7; importer widoków jest częściowy, a nie
> brakujący dla wszystkich powierzchni. Nie czytaj wcześniejszych „otwartych”
> list jako aktualnego stanu bez tego odczytu.

Odpowiedź na pytanie „ile można napisać w każdym elemencie” dla SRW Z.
Dokument zastępuje liczby, które pakiet dla tłumacza (v3) podawał bez
podstaw: `do 270 znaków` dla scen i cytatów bitewnych (stałe przepisane
z pakietu SRW Y) oraz `78/200/40/20/60/300/30` dla widoków (stałe
w `view_limit()` buildera, bez źródła). Tu każda liczba pochodzi z
pomiaru na plikach właściciela narzędziem `tools/measure_limits_z.py`
(2026-12-28) albo jest wprost oznaczona jako konserwatywny zastępnik
JP-długości. Nic tu nie udaje testu w grze — patrz §Font i §Otwarte.

## Wejścia pomiaru (Dysk właściciela, folder `SRWZ/rozpakowane ISO`)

Pobrane 2026-12-28 do ignorowanego `local/inputs/data/`; hashe policzone
lokalnie. `stage.bin` i `SLPS_258.87` zgodne co do bajta z zapisami
z 2026-10-24 w `EXPERIMENT_LOG.md`.

| plik | Drive id | bajty | SHA-256 |
|---|---|---|---|
| `DATA/stage.bin` | `1dG_w3QBS3AEE_HJaolVV0HjskpaJYRDd` | 3 910 128 | `9c56d42f…240dc` |
| `SLPS_258.87` | `1p4ek8vUsC5ukrHWeZSopO6ehhWEo1q4y` | 3 471 624 | `6c4c81c4…9b50` |
| `DATA/compdata.bn` | `1KCLgJ_xQwG52sDtNowZyo-kCYlI16Qk8` | 144 990 | `fd2ba668…ded34` |
| `DATA/HSFC.BIN` | `1pdF3tIAZwZQbLk9adN0HfsXqUjE0aHyg` | 250 112 | `8af30997…ab23c` |
| `btl/srvc.bin` | `1D8zYfhF---5GAXG4i7tyyleEP1-9b2GE` | 3 313 040 | `35a30d1e…297e` |
| `btl/srvc.seg` | `1YlU9Dw6MV8hFbiRv7KV1qYzP6axz9YYi` | 1 416 | `f31e5fb9…528d2f987` |
| `MAP/mapname.bin` | `1xpweb7EWbmmHja2MXC0Nj8JYDIcaU1JN` | 49 920 | `095abc61…498e` |
| `DATA/MtVZknKW.bin` | `1YOdDfG0hJJCgMeu5mRQexvqaFd2qVR5C` | 29 936 | `d5eb84d5…226` |
| `DATA/MtVZknPt.bin` | `1buKpD599Jpy-NjgEFaYiwLHzi7oIs83S` | 293 696 | `5dc3e827…d78b7` |
| `DATA/MtVZknRt.bin` | `1yajZVjFkYv4xo4bUXPcwN8vB42G-IvMw` | 185 600 | `e78306a1…dd75` |

## 1. Sceny — dialogi i narracja (`stage.bin`)

Silnik (vendored `apply_script.py` / `TRANSLATING.md` upstream):
kubełek **3 linie × 34 kolumny**; znak pełnoszeroki = 2 kolumny;
placeholdery rozwijają się w runtime (`$F`=14, `$n`/`$f`=7, `$l`=6
kolumn; `$c` = nazwa drużyny gracza, nieograniczona — zostaw zapas);
wiersz = zablokowana linia mówcy + ciało; linki `《termin》` muszą się
rozwiązywać w banku słów albo scena się wywala. Dłuższy tekst niż slot
wymaga **relokacji** (upstream „opcja 3”: dopisanie na koniec rekordu
z przepisaniem wskaźników) — vendored `apply_script.py` jej **nie robi**
i odrzuca wszystko ponad slot. Nasz pipeline trzyma się więc dyscypliny
in-place (slot), a budżet PL liczony jest w kodowaniu dialogowym
1 bajt/znak (ASCII i polskie litery przez zarezerwowane bajty, patrz
`tools/pl_font_codes.json`); mówca i nawiasy „」”/（） obciążają slot.

Pomiar (99 199 stringów JP, 70 635 wierszy dialogowych/narracyjnych):

| metryka | min | p25 | mediana | p75 | p95 | max |
|---|---|---|---|---|---|---|
| slot wiersza (B) | 16 | 48 | 80 | 96 | 112 | 144 |
| budżet PL (znaki) — patrz wzór niżej | 3 | 37 | **61** | 83 | 98 | 98 |
| budżet kolumnowy (znaki) | 75 | 98 | 98 | 98 | 98 | 98 |
| ciało JP (znaki) | 3 | 17 | 28 | 38 | 49 | 69 |

- Budżet bajtowy wiąże w 64 261 wierszach, kolumnowy w 6 374.
- Budżet PL ≥ liczba znaków ciała JP w **każdym** wierszu (JP kosztuje
  2 B/znak, PL 1 B/znak) — jest zapas względem oryginału, ale to zwykle
  ~61 znaków, nie 270. 270 przekracza kubełek 2,6 raza
  (3×34 = 102 kolumny minus nawiasy).
- 21 053 wierszy JP samo przekracza kubełek liczony metodą
  `apply_script.py` — upstream dokumentuje to zjawisko
  (`rewrap_dialogue.py`: oryginalny wrapper liczył znaki, nie kolumny).

**Wzór limitu w pakiecie, per element (od v8):**

```
N = 102 − 4 − Σ(ecols(token) − len(token))
```

(pakiet pokazuje samo `limit: do N znaków`; pełny wzór jest tutaj
i w `tools/measure_limits_z.py`). Do v7 limit był
`min(slot − (bajty_mówcy+1+4), kolumnowy)`; od v8 budżet bajtowy
nie obowiązuje tłumacza, bo `tools/apply_pl_translation.py`
relokuje dłuższe wiersze (upstream „opcja 3”: dopisanie na koniec
rekordu + przepisanie wskaźników `BASE+off`, BASE=0x7566F0; §12).
Tabela wyżej (budżet PL) jest pomiarem historycznym v6–v7.

**Dlaczego limity w pakiecie v6–v7 to zwykle nie 98 (wyjaśnienie dla
tłumacza, dopisane 2026-12-28; od v8 limity są wyłącznie kolumnowe,
patrz §12):** 102 kolumny to tylko sufit ekranu;
realny limit to minimum budżetu bajtowego (slot, wiąże w 64 261
z 70 635 wierszy) i kolumnowego. Krótka kwestia JP ma mały slot,
więc limit jest mały (np. rec13: 「な、何だ、この音は！？」 → 37,
bo slot po odjęciu mówcy i nawiasów ma ~37 bajtów; PL kosztuje
1 B/znak tam, gdzie JP kosztowało 2 B/znak, więc zapas względem
oryginału zawsze zostaje). Długie kwestie JP mają duże sloty
i dochodzą do sufitu okna: 98 = 102 − 4 (nawiasy) przy braku
tokenów. Relokacja podniosłaby każdy limit co najwyżej do tego
sufitu — więcej niż 98 znaków PL w jednej kwestii ekran i tak
nie pokaże.

## 2. Cytaty bitewne — SRVC: dokładnie tyle bajtów co oryginał

Upstream (`vendor/retro-trans/tools/srvc_apply.py`, nagłówek pliku):
sekwencje ataków są pobierane po offsetach bajtowych, więc każdy
zamiennik musi mieć **dokładnie** długość bajtów ciągu JP; dłuższy
przesuwa offsety i gra pokazuje złe/powtórzone linie (incydent 0.8.52).
Krótszy dopełnia się. To jest przeciwieństwo „270 znaków”.

Pomiar vendored parserem `srvc.py` na kopii właściciela:
`srvc.seg` = 354 wpisy → 353 bloki; sentinel EOF = 3 313 040 =
rozmiar pliku ✓; sparsowanych bloków 313, surowych (verbatim) 40;
ciągów cytatowych 61 194 wystąpień, **25 815 unikalnych tekstów**;
długość JP cytatu: mediana 34 B, p95 60 B, max 86 B. Pakiet v3 pokazywał
54 295 elementów z naiwnego skanu całego pliku (23 704 slotów PL po
deduplikacji) — ekstrakcja do poprawy (§Otwarte), ale limit per element
jest już teraz liczony z własnej długości bajtowej JP tego elementu:
`N = bajty_JP(ciąg) − 4` (nawiasy dokłada narzędzie; reszta to znaki PL
po 1 B).

## 3. Nazwy i opisy — pula COMPDATA: rozszerzanie istnieje, budżet jest wspólny

Upstream (`TECHNICAL.md` §COMPDATA, vendored `pool.py`): pula stringów
jest osiągana absolutnymi wskaźnikami RAM; wydłużenie w miejscu psuje
następny string, ale pulę można **przepakować** z przepisaniem
wskaźników. Pomiar na rekordzie JP właściciela (524 032 B):

- wpisów puli: **3 435**; wskaźników w tabelach: **9 483**;
- przepakowana ciasno pula kończy się na 515 184 → **8 848 B wolnego**
  (tyle pula może łącznie urosnąć; upstream podaje 22 332 B — nasza
  zmierzona wartość na czystym JP to 8 848 B i tej używamy);
- **60** wskaźników-gierek na kroku tablicy wskazuje w dopełnienie
  NUL albo w środek stringa (puste/podciągi celowe). `pool.repack()`
  odmawia przepakowania bez ich naprawy — to jest dokładnie bug
  upstream 0.8.81. Naprawa (`fix_pool_strays.py`) nie jest vendored;
- wpis: mediana 16 B, max 265 B (slot z dopełnieniem: mediana 24 B).

Kodowanie menu (ścieżka `0x13A290`): ASCII `0x2E–0x3D` (`.` i cyfry) to
kody sterujące — kropki/cyfry idą formami pełnoszerokimi albo prywatnymi
kodami half-width (vendored `patch.encode(..., "menu"/"menuhw")`).
**Polskie litery w kodowaniu menu nie są zweryfikowane w grze** (§Font).

Pakiet pokazuje dla elementów puli konserwatywny limit
`N = bajty_JP(tego elementu)` (1 B/znak PL): mieści się zawsze, nawet
bez przepakowania; przepakowanie dokłada wspólną rezerwę 8 848 B
na dłuższe nazwy. Szerokości pól UI (ile gra realnie rysuje) nie są
zmierzone — to jest dolna granica jak w SRW OE, nie zmierzona pojemność.

## 4. Pozostałe powierzchnie

- **`MAP/MAPNAME.BIN`** — 195 wpisów × stały krok 256 B = 49 920 B ✓.
  Nazwa JP: mediana 20 B / 10 znaków, max 30 B / 15 znaków. Limit
  w pakiecie: `N = bajty_JP(nazwy)` (konserwatywny; slot 256 B bywa
  większy, ale szerokość pola nazwy na ekranie jest niezmierzona).
- **`HSFC.BIN`** (synopsy) — 768 stringów JP; tylko 5 ma kształt
  dialogowy mówca+ciało, więc synopsy **nie** są dialogami 3×34.
  Proza JP: mediana 24 znaki, p95 107, max 123 znaki (241 B).
  Format wyświetlania (intermission) niezmierzony; pakiet trzyma
  konserwatywnie `N = bajty_JP(elementu)` przy dyscyplinie slotu banlz
  jak STAGE (upstream `patch_hsfc_recaps.py` nie jest vendored).
- **ZKN encyklopedia** (`MtVZkn*.bin`, XOR 0x5E, chunki TAG+len):
  KW 52 × KYWD, Pt 411 × CHAR, Rt 321 × ROBO — 784 rekordy.
  Pole `DSCR`: mediana 371–421 B wg pliku, max 1 238 B.
  Czytelnik vendored (`zkn.py`) zna długości chunków, ale bezpieczne
  rozszerzanie (przepisanie długości + slot skompresowanego rekordu
  w archiwum) nie jest udowodnione po naszej stronie — pakiet trzyma
  `N = bajty_JP(opisu)`.
- **ELF (`SLPS_258.87`)** — stringi SJIS w miejscu (spirity/skille/UI);
  vendored zestaw nie ma mechanizmu wydłużania stringów ELF.
  Konserwatywnie `N = bajty_JP(elementu)`. Dokładny podział UI
  ELF↔COMPDATA nadal do ustalenia (jak w `TEXT_SURFACES.md`).

## 5. Font

Źródłem wiedzy o rendererze jest retro-trans (`RENDERER.md`, `VWF.md`,
`CUSTOM_FONT.md`; uwaga: dokumenty upstream nie są zgodne co do tego,
czy shipping build jest half-width czy fullwidth-remap — rozstrzyga
test, nie lektura). Nasze polskie glify (87 artów, kodowanie dialogowe
zastrzeżonymi bajtami) to prototyp P1–P3 z 2026-10-24: land-markery
renderera zweryfikowane bajtowo na ELF właściciela, próbka zdania
wstrzyknięta w sandboxie. **Test właściciela w PCSX2 (P3) nie został
wykonany** — brak twierdzeń runtime. Zdanie „polskie znaki działają”
z README pakietu v3 było bez pokrycia; pakiet v4 mówi to wprost.
Ścieżki menu/SRVC dla polskich liter to osobny krok P4.

## 6. Co robią narzędzia po tej poprawce

- `build_translator_package.py` — limit per element wg wzorów wyżej
  (sceny: slot+kubełek; cytaty: dokładne bajty; reszta: bajty JP
  elementu). Usunięto stałe `270`/`78`/`200`… i wersję podniesiono do 4.
- `apply_pl_translation.py` — zawija PL do 3×34 (metoda kolumn
  `apply_script.py`), koduje polskie litery na bajty dialogowe,
  dokłada nawiasy „」”/（） jak oryginał, odrzuca przed zapisem
  przekroczenia kolumn/linii/slotu z raportem (zamiast przepychać
  wszystko do `apply_script.py`, który i tak by odmówił).
- `kit/PATCH_PL.bat` — kopiuje ISO (oryginał nigdy nie jest pisany
  w miejscu), przyjmuje katalog MD od użytkownika.
- `vendor/retro-trans/PROVENANCE.md` — dopisano batch 3
  (`pool.py`, `apply_pool.py`, `srvc*.py`, `zkn.py`) z hashami;
  `srvc_apply.py` udokumentowano jako niekompletne domknięcie
  (brak `srvc_fit`/`srvc_records`/`srvc_work`, ścieżka `E:\Projects\…`).

## 7. Otwarte (świadome, nie ukryte)

1. **Test P3 u właściciela** — font PL w PCSX2; bez niego żadne
   „działa” dla polskich znaków (bramka z `AGENTS.md` projektu).
2. **Kolumna EN (referencja retro-trans)** — decyzja właściciela
   2026-10-24 (JP + EN + słownik OE). Pakiet v4 nadal pokazuje
   placeholder. Uczciwe parowanie JP↔EN wymaga pointer-pairingu
   upstream (`build_compare.py` na dwóch obrazach); offsetowe parowanie
   upstream sam ostrzega jako ~30% błędne (`EXPORT_TRUST.md`).
3. **Relokacja STAGE („opcja 3”)** — podniosłaby limit bajtowy do
   kolumnowego; wymaga przepisywania wskaźników inline w bytecode
   scenariusza. Nievendored upstream `apply_fixes.py`/`fix_terms_grow.py`
   to opisany, ale niedostarczony mechanizm.
4. **Ekstrakcja SRVC w builderze** — naiwny skan całego pliku zamiast
   `srvc.parse` (obejmuje bloki surowe); apply SRVC nie istnieje
   (niekompletny vendor). Limity per element są poprawne niezależnie.
5. **Widoki zwrotne** — brak konwertera MD→pula/ELF/ZKN/MAPNAME.
   Tłumacz może je wypełniać, ale wgranie czeka na narzędzia;
   README pakietu mówi to wprost.
6. **Szerokości pól UI** (COMPDATA/ELF/MAPNAME) — niezmierzone;
   obecne limity to dolne granice z długości JP, jak klasa
   „bez zmierzonego limitu pola” w SRW OE.
7. **Stray-pointery puli (60)** — przepakowanie puli wymaga ich naprawy
   albo świadomego `allow_stray` z audytem.

## 8. Izolacja od PR #47 (tekstury)

Prace nad limitami/pakietem (ten dokument, `measure_limits_z.py`,
`build_translator_package.py`, `apply_pl_translation.py`,
`kit/PATCH_PL.bat`, `build/plik_dla_tlumacza/*`, provenance vendora)
są rozłączne z plikami PR #47 (`docs/TEXTURES.md`,
`tools/experiments/*`, `tools/extract_upscale_all.py`,
`tools/upscale_4k.py`). Celowo **nie** dotykamy współdzielonych
`docs/EXPERIMENT_LOG.md`, `docs/STATUS.md` ani README projektu —
wpisy tam dopisuje się po scaleniu obu PR-ów, żeby appendy na końcu
pliku nie konfliktowały. Oba PR-y bazują na `main` (`e47a3ec`);
kolejność scalania dowolna.

## 9. Dostawa pakietu v4 na Drive (2026-12-28)

Po akceptacji właściciela pakiet v4 wystawiono na Dysk dla Tłumacza:

| | |
|---|---|
| plik na Drive | `plik_dla_tlumacza_v4.zip` (folder `SRWZ`) |
| Drive id | `1dngQPiPDvhIb7eBwLSrDWQ5FY44a9uLG` |
| rozmiar | 4 137 451 B |
| SHA-256 | `57d2a54f46917d0ac03ccaee9a084d2b44977df9d83988e22e7f1095c3f43aff` |
| MD5 (Drive = lokalny ✓) | `49f1caad2026c357a546d3e8199745fd` |
| zawartość | `README.md` + `sceny.zip` (204 sceny, 66 356 `PL:`) + `widoki.zip` (28 972 `PL:`) |

Źródło w repo: `build/plik_dla_tlumacza.zip` (odtwarzalny:
`python3 tools/build_translator_package.py` na plikach z
`local/inputs/data/`). Zwrot Tłumacza: wypełnione MD z `sceny.zip`
i `widoki.zip` — dialogi wgrywamy `apply_pl_translation.py`,
widoki czekają na narzędzia (§7 pkt 5).

## 10. Pakiet v5 — poprawki po uwadze właściciela (2026-12-28)

Właściciel znalazł w v4 trzy braki prezentacji (treść JP/limity były
poprawne, sloty bez zmian: 66 356 + 28 972 = 95 328):

1. **Chronologia/tras brak.** `spis-scen.md` miał kolejność plików gry
   podaną drobnym drukiem, bez podziału na trasy Rand/Setsuko. Builder
   sortuje sceny nazwą pliku (`stg_001, stg_002, …`), co z trasami
   miesza się od początku (np. Scena 2 `stg_001` = Stage 1 Setsuko,
   Scena 14 `stg_010` = Stage 1 Randa). W v5 spis mówi to wprost na
   górze i daje te dwa przykłady otwarcia; **numeracja epizodów wg
   tras celowo nie jest oznaczona** — wymaga wyprowadzenia z wykresu
   scenariusza gry (osobne opracowanie), a nie zgadywania.
2. **Serie przy uczestnikach tylko częściowo i tylko w spisie**
   (pierwszych 5, czasem bez serii; nagłówki scen bez serii w ogóle).
   W v5: serie z encyklopedii ZKN (PRDC) przy każdym uczestniku
   w nagłówku sceny i w pełnym spisie (bez ucinania po 5). Klucze:
   pełna nazwa CHFN i pseudonim CHNN — formy mówców dialogowych
   (np. ガロード・ラン → ガロード). Klucz niejednoznaczny między
   seriami (np. ロベルト: Zeta vs Orguss) zostaje bez serii, zamiast
   wskazywać złą. Pokrycie: 7 606 / 8 333 linii uczestników (91,3%).
3. **Spam `EN: (brak wersji angielskiej w grze)` przy każdej kwestii.**
   W v5 linii-wypełniaczy nie ma wcale. Zamiast tego pakiet ma
   prawdziwą kolumnę EN retro-trans (upstream `english_script.json`
   z pinu `fed4c8b9…`, SHA-256
   `9b362db777eecd3ee74b44982ddbc05b15df1d2c157d76a8389ab814e5046f9d`,
   kopia w `local/inputs/`), dopasowaną po kluczach `(rec, off)`:
   58 850 linii EN w scenach; brak linii EN = brak tej kwestii
   w upstream EN. Widoki nadal bez kolumny EN (jedna uwaga w README).

Dostawa v5 (Drive `SRWZ`): `plik_dla_tlumacza_v5.zip`,
id `1oYLDZd3H995f2gazrF6j8yufU8P3cKzC`, 5 820 715 B, SHA-256
`c8cdfe320c976c5109f8e54f57d3e37e969dde8be20eb814dd3458818ea1af92`
(MD5 Drive = lokalny ✓). Tłumaczowi przekazać **v5 zamiast v4**.

## 11. Pakiet tłumacza v6 — chronologia rozgrywki i uczciwe widoki

V6 (builder `VERSION = 6`) poprawia dwie rzeczy zgłoszone po v5.

**1. Kolejność scen = kolejność rozgrywki.** W COMPDATA.BN (offset
rekordowy `0x5E150`) leży tabela scenariusza: 185 wpisów po 48 B;
wpis n ↔ rekord STAGE.BIN n+1 (kotwice: rec1 = odc. 1 trasy Setsuko,
rec13 = odc. 1 trasy Rand; zgodność z synopsami HSFC). Parser:
`compdata_index.extract_scenario_chart`. Z tabeli wynika struktura:
prologi Setsuko/Rand (odc. 1–9), wspólna fabuła od odc. 10, wybór
Pacyfik/Gallia przy odc. 15, dwie ścieżki odc. 26–40 (wybory
Gibraltar/pogranicze i Renton/statki przy odc. 32), ZEUTH/ZAFT od
odc. 48. Pliki scen są teraz sekcjami tras (`00-system` …
`14-techniczne`), nagłówki scen mają trasę, odcinek gry i tytuł JP,
a `spis-scen.md` jest chronologiczny (Scena 1 = rec0 systemowa,
Scena 4 = odc. 1 Setsuko, Scena 16 = odc. 1 Rand). Pełna tabela:
`docs/CHRONOLOGIA_Z.md`. Ten sam zestaw scen i linii co v5
(204 sceny, 99 199 linii — zweryfikowane); zmieniła się tylko
kolejność i grupowanie plików, więc dziedziczenie powtórzeń w
scenach lekko wzrosło (4 553 vs 4 279; sloty scen 66 082).

**2. Listy broni przy mechach usunięte (były zmyślone).** Widoki v5
tworzyły listy „mech → bronie” przez łączenie rekordów broni po
kryterium przerwy >36 B. Rekordy broni (36 B) są jednak upakowane
bez separatorów list (przerwa 36 B w 2 409/2 493 przypadkach), więc
listy przechodziły przez granice mechów (mediana 37, maks. 479;
Mazinger Z: 138 „broni”). Żadna reguła granic nie daje się
zweryfikować na danych: pole wskaźnika mecha (`w1`) jest
współdzielone przez niespokrewnione mechy (np. to samo `0x1838` u
Mazingera Z, G-Falcon, Dortles Neo i rekordów „zapasowych”), więc
nie jest unikalnym wskaźnikiem listy per mech. W `compdata_index`
ekstrakcja broni bierze teraz najdłuższą siatkę stride-36 od
`WEAPON_BASE`, a `link_mech_weapons` zwraca uczciwie puste listy
z udokumentowaną refutacją. Efekt w pakiecie: `03_roboty.md` bez
list broni; `04_bronie.md` = globalna tablica broni z gry
(2 965 rekordów, 645 unikalnych nazw; powtórzenia dziedziczą
tłumaczenie). Sloty widoków: 29 183 (v5: 28 972); łącznie 95 265.

Dostawa v6 (Drive `SRWZ`): `plik_dla_tlumacza_v6.zip`,
id `1V_g3cIxV63O_11XyBVYBYfkesz3V0k0B`, 5 614 759 B, SHA-256
`2f9a24b9fd141cd5f25e9087307049507da77a206bc43b76cb2c519809ab477a`
(MD5 Drive = lokalny ✓). Tłumaczowi przekazać **v6 zamiast v5**.

## 12. v7–v8 (2026-12-28): bez angielskiego, listy broni, relokacja scen

**v7:** pakiet wyłącznie JP→PL (zero odniesień angielskich, decyzja
właściciela); listy broni przy mechach przywrócone z danych gry
(tablica broni 2962×36 B; bajt slotu w rekordzie broni segmentuje
714 list; tabela mechów 806 rekordów @0x4cae4 dopasowana
wyrównaniem porządkowym z kotwicami sygnatur —
`compdata_index.link_mech_weapons`, widoki: roboty 329 wpisów
z listami krótkich nazw, bronie 3434 pozycji krótkie+długie).

**v8 — limity scen tylko wyświetleniowe; relokacja zaimplementowana.**
Właściciel: limity bajtowe po oryginale JP wykastrowałyby tłumaczenie;
w SRW Y i SRW OE fabuła ma tylko limit wyświetlania. Upstream
retro-trans SRW Z produkuje swoją angielską wersję właśnie tak
(`docs/TECHNICAL.md` „Relocation (option 3)” + `tools/apply_fixes.py`):
wiersz dłuższy od slotu dopisywany jest na koniec rozpakowanego
rekordu stage.bin, wszystkie 4-wyrównane wskaźniki `0x7566F0+off`
przepisywane na nowy adres, stary slot zerowany; „Byte budget is
effectively gone for dialogue. The 34-column box is the real
constraint.” Zaadoptowane 1:1 w `tools/apply_pl_translation.py`
(writer `apply_rows`: wiersze lokalizowane przez re-resolve
wskaźników z virgin rekordu — ponowne uruchomienie na spatchowanym
ISO znajduje już zrelokowane wiersze; in-place gdy mieści się
w slocie, relokacja gdy nie; rekordy kompresowane optymalnie
i muszą zmieścić się w pierwotnych spannach skompresowanych —
zmierzony zapas virgin rekordu przy kompresji optymalnej
+477…+1646 B (~3% spanchu); przekroczenie = głośny raport
i brak zapisu bez `--force`).

Limit scen w v8 = wyłącznie budżet kolumnowy z §1 (mediana 98,
min 75 przy tokenach; kwestia rec13 o slocie 37 B ma teraz limit 98).
Zweryfikowano syntetycznie na kopii `stage.bin` w sztucznym ISO:
relokacja 1 wiersza (37 B slot → ~70 znaków PL) + 1 in-place;
tylko rec13 zmieniony, 3 wskaźniki przepisane, stary slot zerowy,
`verify_pointers --against` virgin: 80 986 wskaźników rozwiązanych
przed i po, 0 zepsutych; ponowne uruchomienie = 2×unchanged.
Test w grze (PCSX2) na prawdziwym ISO właściciela z jedną długą
kwestią PL — do potwierdzenia przy okazji zwrotu tłumaczeń.

Dostawa v8 (Drive `SRWZ`): `plik_dla_tlumacza_v8.zip`, id
`144KsLUdEhvC5eQb4ujrrTCFzvkICniT6`, 3 799 188 B, SHA-256
`46b84d48…c2db` (MD5 Drive = lokalny ✓). Tłumaczowi przekazać **v8
zamiast v7** (v7 ma limity bajtowe scen i jest wycofany).

## 13. v9 (2026-12-28): przebudowa widoków

Właściciel po otwarciu pakietu v8: widoki do poprawy w całości —
„postacie” były okrzykami bitewnymi z puli COMPDATA, „biosy”/
„umiejętności”/„interfejs” zanieczyszczone cytatami, bronie oderwane
od mechów, etykieta „Bronia”, brak listy serii do przetłumaczenia.
Przebudowa sekcji widoków buildera:

- **00_postacie** = prawdziwe postacie: CHAR encyklopedii ZKN
  (CHFN imię, CHNN alias jako osobne elementy, PRDC seria w kontekście)
  + mówcy scen bez wpisu CHAR. **01_biosy** = opisy CHAR (DSCR)
  jako osobne elementy z własnym limitem.
- **03_roboty**: na górze lista 34 serii (unikalne PRDC) jako elementy
  `[Seria]`; roboty z pilotem (PLTN z wpisów ROBO).
- **04_bronie**: etykieta `[Broń]`; każdy rekord broni przypisany
  do mecha (`compdata_index.mech_weapon_records` — to samo
  wyrównanie DP co listy w 03); element pokazuje `mechy:` z unią
  mechów używających danej nazwy. 3434 pozycji, 716 unikalnych
  nazw z `PL:`.
- **Kategoryzacja puli COMPDATA/SLPS**: nazwy broni i mechów
  wykluczone (żyją w 03/04); każdy string z `「」` to cytat
  (z puli: etykieta „Cytat (pula gry)” i limit puli, nie SRVC);
  reszta SLPS = umiejętności; pula rozróżnia części, opisy części
  i teksty UI po kształcie. Cytaty: 24 035 unikalnych
  z 54 627 wystąpień (srvc.bin + pula, 332 tylko z puli), każdy raz.

Dostawa v9 (Drive `SRWZ`): `plik_dla_tlumacza_v9.zip`, id
`1I9q0pbjZ2_L_xpRkVs8SxoREFSRsu17q`, 3 422 869 B, SHA-256
`ac7bc901…a47462` (MD5 Drive = lokalny ✓). Tłumaczowi przekazać
**v9 zamiast v8**.

## 14. Pakiet v10 (2026-12-28) — poprawki widoków wg uwag właściciela a–l

- a) v10 ląduje na Dysku w folderze **SRW/SRWZ** (v9 omyłkowo trafił do roota).
- b) Imiona postaci, aliasy i nazwy serii: **słownik pisowni bez sztywnego
  limitu bajtowego**. ZKN przechowuje nazwy jako pola długości dokładnie
  równej nazwie JP (zero paddingu — zmierzone), więc np. limit 4–6 B dla
  imienia 兜甲児 fizycznie uciąłby polską pisownię. W plikach widnieje
  limit doradczy z faktyczną wielkością pola JP; dłuższe polskie nazwy
  zażądają przepakowania chunków ZKN przy zapisie (osobny krok narzędziowy).
- c) Biosy (01) mają w nagłówku elementu, czyj bio to jest, oraz linię
  serii pochodzenia. Dodano 287 biosów robotów jako [Bio robota].
- d) 03_roboty = wyłącznie nazwy robotów z seriami (limit = zmierzony
  rozmiar slotu nazwy mecha w puli COMPDATA, np. マジンガーＺ: 15 znaków).
  Opisy → 01, bronie z przypisaniem → 04.
- f/g/h) Umiejętności, spirity, przedmioty: **nazwa i opis to osobne
  elementy** z osobnymi limitami (spirity: para [Spirit]+[Opis spirita];
  umiejętności dzielone tylko, gdy pierwsza linia wygląda na nazwę —
  zdania urwane przykami i linie statystyk nie są dzielone; części:
  pary nazwa→efekt w kolejności puli, np. ブースター → [Opis części]
  移動力＋１ z kontekstem „część: ブースター”. Stringi efektów części
  (start statystykowy, bez 。) przekierowano z umiejętności do przedmiotów.
- j) Encyklopedia: termin / źródło / definicja jako 3 osobne elementy
  z osobnymi limitami (koniec wspólnego limitu ~700 dla nazwy).
- e/i/k/l) Bronie, interfejs, synopsy, nazwy map — bez zmian treści.

Skład v10: 204 sceny / 66 082 slotów + 29 505 slotów widoków = 95 587.
ZIP: 3 422 729 B, SHA-256 64d515cd8daf273e13d7703795d7ac47cdd5256ba6344585aa6c927dbd886322,
MD5 6e74f782cdd33481089e778413f91f47. Parser PL zweryfikowany na wszystkich
12 plikach widoków (round-trip OK).

## 15. Pakiet v11 (2026-12-28) — jednoznaczny format elementu

Uwaga właściciela: tłumacz nie wiedział, co tłumaczyć, a co jest kontekstem
(ekran scen: mówca w etykiecie, nawiasy 「」; widoki: tekst JP w nagłówku elementu
obok danych kontekstowych). Od v11 **każdy element w całym pakiecie** ma budowę:

    N. [Label]
       kontekst: ...   (wyłącznie do czytania — nigdy nie tłumacz)
       JP: <dokładnie tekst do przetłumaczenia> (+ wcięte linie kontynuacji)
       limit: ...
       PL: <tu polski>

- Sceny: etykieta to samo `[Dialog]`/`[Narracja]`; mówca przeniesiony do linii
  `kontekst: mówi X — nazwisko tylko do czytania (pisownia w 00_postacie.md)`.
  Nawiasy 「」/(…) są częścią JP i README każe zachować je w PL.
- Widoki: właściciel/seria/mechy/część/termin to linie `kontekst:`; nagłówek
  elementu nie zawiera już tekstu JP. Opisów dotycząca nazwa encji jest zawsze
  w kontekście, nigdy w JP.
- Parser `parse_md_pl` (apply_pl_translation.py) przepisany na format v11
  (zbiera JP tylko z bloku `JP:`, mówcę z `kontekst: mówi …`), z fallbackiem
  na stare pliki. Zweryfikowany: round-trip liczników na wszystkich plikach
  scen i widoków, testy z wypełnionym PL (scena + bio), stary format.
- Zmiana uboczna: dedup elementów opisowych kluczem (label, tekst JP) zamiast
  samego opisu — np. dwie umiejętności różniące się pierwszą linią nie
  dziedziczą już po sobie nawzajem (+25 slotów widoków).

Skład v11: 204 sceny / 66 082 slotów + 29 530 slotów widoków = 95 612.
Treści (które elementy i limity) bez zmian względem v10 — to wyłącznie
przebudowa zapisu elementów i instrukcji.
ZIP v11: 3 679 007 B, SHA-256 4d26254b31237a51725d075d9cbc034675601ff58b869116e8e565fe1edf097c,
MD5 1d307d79cef0fc8f85a6d3fd61a7044d.

## 16. Pakiet v12 (2026-12-28) — format bez powtarzanych instrukcji

Uwaga właściciela do v11: ta sama instrukcja przy każdym elemencie („co linijkę
powtarzasz to samo"). Od v12 objaśnienie jest **raz na górze każdego pliku**,
a element ma tylko krótkie linie kontekstu nad `limit:` — dokładnie:

    105. [Dialog]
       mówi: デンゼル
       limit: do 98 znaków
       JP: 「スクランブルから１分１５秒で出撃か。
       まあ合格点だな」
       PL:

- Sceny: `mówi: X` (zamiast długiej linii `kontekst:`), limit przed JP.
  Uwaga na górze każdego pliku scen: nazwisko mówcy tylko do czytania
  (pisownia w 00_postacie.md), nawiasy 「」 zachować po polsku.
- Widoki: linie `seria:`/`właściciel:`/`postać:`/`mechy:`/`część:`/
  `spirit:`/`termin:`/`umiejętność:` bez prefiksu `kontekst:`, limit przed JP;
  uwaga formatu raz na górze pliku.
- Parser: rozpoznaje linię `mówi:` (mówca), pliki v11 (`kontekst:`) nadal
  rozumie. JP każdego elementu po parsowaniu identyczny z v11 (zweryfikowane
  maszynowo na wszystkich plikach); mówcy narracji są teraz przechwytywani
  (w v11 parser ich nie widział).
- Uwaga środowiskowa: w trakcie pracy nad v12 workspace utracił katalog
  `local/inputs/data/` (pliki gry właściciela). Pakiet v12 powstał przez
  mechaniczną transformację plików v11 (format — treść i limity bez zmian);
  builder i parser w repo są już w wersji v12. Do kolejnych przebudów od
  danych gry trzeba przywrócić pliki wejściowe (stage.bin, compdata.bn,
  SLPS_258.87, srvc.bin, HSFC.BIN, mapname.bin, MtVZknPt.bin, MtVZknRt.bin).

ZIP v12: 3 503 683 B, SHA-256 579b5b9bc64f090acdf575e2805d2636414d9fa75f0b4b0607c465dc82301728,
MD5 3966ae29be1b57109c7751fca82a3484.

## 17. Odpowiedzi tłumaczowi (2026-12-28) — nawiasy, tokeny, $n, synopsy, cytaty, mechy

Pytania tłumacza po przekazaniu pakietu v12; odpowiedzi i wdrożone poprawki kodu:

1. **Nawiasy 「」/（）** — importer (build_row_text) zdejmuje je z PL, jeśli są,
   i dopisuje raz; podwajania nie ma. Jednolita zasada (poprawione teksty
   README/nagłówków w builderze): **po PL: pisz bez nawiasów**, limit kwestie
   liczy już z nimi w koszcie (98 = 32+34+32 kolumn tekstu).
2. **《…》** — markery linków zostają, treść w środku po polsku. Importer teraz
   odrzuca PL o innej liczbie 《/》 niż JP (nowa walidacja).
3. **$n / trasy** — warunku trasy per linia w pliku gry NIE ma: wspólne sceny to
   jeden rekord, gra podstawia samo imię ($n). Etykiet `(wariant: …)` jak w Y
   nie da się wygenerować ze Z. Zasada: w plikach wspólnych kwestie z $n po
   polsku **neutralne rodzajowo**; w plikach trasowych (prologi Setsuko/Rand,
   ścieżka A/B) rekord jest trasowy, więc formy rodzajowe zgodne z bohaterem
   trasy są bezpieczne. Dodatkowo importer odrzuca PL, w którym zmieniła się
   liczba tokenów $F/$n/$f/$l/$c względem JP (nowa walidacja).
4. **Okno 3×34** — kolejnych linii NIE wcinamy: każda linia od lewej, maks.
   34 kolumny; linia 1: budżet 32 (nawias otwierający = 2 kol.), ostatnia:
   34−2 (zamykający). Limit 98 zakłada brak tokenów.
5. **Synopsy** — potwierdzone: 621 kawałków po ~48 B, ciętych w pół słowa
   (ostatni kawałek odcinka krótszy). Zgoda na zasady tłumacza: odcinek to
   jeden ciąg, polski dzielić między słowami na te same elementy wg limitów.
   Docelowo przy przebudowie (po przywróceniu plików gry) zapis synopsów do
   zmiany (jeden element/odcinek albo jednolite limity slotów).
6. **Cytaty bitewne bez mówcy** — słusznie, najważniejsze. Atrybucji mówców
   nie da się zrobić bez srvc.bin (utracony przy restore workspace) — po
   przywróceniu plików gry dołożę przy cytatach linię postaci (kontekst) z
   tabel cytatów srvc. Do tego czasu cytaty zostają na koniec (etap 6).
7. **„…”** — tak: 2 kolumny w oknie sceny (ecols: ord>0x2000) i 2 bajty cp932;
   pojedynczy znak lepszy niż „...” (3 kolumny).
8. **04_bronie `mechy:` przy maszynach oryginalnych** — prawdopodobne
   przesunięcie: kotwice alignmentu w compdata_index kończą się na mechach
   1–327, rejon końcowy (oryginały, m.in. Virgola/Gunleon) jest ekstrapolowany
   z dryfu (349→577). Weryfikacja i poprawa po przywróceniu compdata.bn;
   od tłumacza poprosiliśmy o 2–3 konkretne przykłady (broń / mech pokazany /
   mech oczekiwany). Linie `seria:` w 03_roboty nie są tym dotknięte (z ZKN).

Stan: poprawki tekstów buildera i walidacja importera w kodzie; pakiet ZIP
bez zmian do czasu przywrócenia plików wejściowych i przebudowy.

## 18. Pakiet v13 (2026-12-28) — binarki z Drive, Q6 mówcy cytatów, Q8 ogon mechów

Pliki gry przywrócone z Google Drive (folder SRWZ → „rozpakowane ISO”:
DATA/ z compdata.bn/stage.bin/HSFC.BIN/MtVZkn*, btl/ z srvc.bin/srvc.seg,
MAP/ z mapname.bin, korzeń z SLPS_258.87) — tematyka §17 pkt 6 i 8
rozstrzygnięta, pakiet przebudowany od gry (nie transformacją).

**Q8 — alignment mech→broń w ogonie.** Kotwice DP kończyły się na mechu 327;
ekstrapolowany dryf trafiał w ogon o ~38 segmentów (prawdziwy dryf od
Nirvash the END (714) to 75–92). Naprawa: jawne nadpisania
`_ALIGN_OVERRIDES` w compdata_index.py (99 mechów), zweryfikowane sygnaturami
broni z opisów encyklopedii ZKN: Balgola 733–748 ↔ segmenty 655–670
(1号機=レイ・ストレイターレット, 2号機=バーレイ・サイズ, 3号機=ジャック・カーバー,
改=listy zintegrowane, Glory=ザ・グローリー・スター), Gunleon 749–753 ↔ 671–675
(ライアット・ジャレンチ), Nirvash the END 714–717 ↔ 639–641
(バスクード・クライシス), Chaos Leone/Anguis/Capel/Lemures/Shuroga
(パイソン・シュート, バーン・レオン・グラップル, ディスキャリバー) przy stałym
dryfie 78, Rick Dias (クレイ・バズーカ), Nike Kick (３連ショットキャノン);
główne formy Aquarion (duże listy 592–597 przed blokiem Geo w tabeli broni).
Mechy bez własnej listy broni: 光球 (785–788) i sloty zapasowe 予備.
Wszystkie 2962 rekordy broni nadal przypisane; kotwice ≤327 bez zmian.
Ograniczenie: mechy 675–713 (Kerubim兵/Vectors/Nirvash/Terminus/月光号/
モンスーノ) nie mają jednoznacznie przypisanych list (kolejność tabeli broni
≠ kolejność tabeli mechów w tym regionie) — ich bronie w 04_bronie.md są
przypisane DP do mechów Aquarion/Kerubim z nazwami (błąd na poziomie
konfiguracji, nie ma tu broni oryginalnych). Glosariusz 03_roboty:
wszystkie nazwy mechów poza slotami zapasowymi 予備N (wraca 7 nazw:
Vectors×6 i 収穫獣, dodane: 光球, ？？？, キャタレンジャー, ザンブル,
ザンベース, ビアルⅠ世/Ⅲ世).

**Q6 — mówcy cytatów bitewnych.** Blok srvc.bin = zestaw cytatów jednego
pilota; okrzyki ataku nazywają własne bronie mówcy. Builder (srvc_speaker_map)
punktuje bloki przeciw listom broni mechów (dopasowanie szkieletowe nazw
pozwalające na wydłużone okrzyki, ważenie rzadkością, bonus za nazwę mecha,
kara za wołaczowe wzmianki pilotów-adresatów — linie wsparcia). Akceptacja
tylko przy wyraźnej przewadze: poziom A (≥3.0 i ≥2× następny) podaje
`mówi: <pilot>（<mech>）`, poziom B (≥1.5×) samą maszynę. Wynik: 17 346
unikalnych tekstów w 02_cytaty_bitewne.md ma linię `mówi:` (z 23 703 tekstów
srvc); teksty mówione przez >3 przypisanych pilotów to generyczne okrzyki
i celowo bez atrybucji (18 tekstów). Cytaty z puli COMPDATA bez zmian.

Pakiet: VERSION 13, 95 619 slotów, ZIP 3 538 696 B,
SHA-256 b822005dbef0f2ab85f2f1248c554659538a114ec995bf3b4172fa196c7bed9c.
Teksty JP identyczne z v12 we wszystkich plikach poza 03_roboty.md
(+7 nazw, nic usunięte); w 02 dodane linie `mówi:`, w 04 poprawione
linie `mechy:` dla maszyn oryginalnych.

## 19. Q9 (2026-12-28) — mówcy cytatów: brak ID pilota w srvc.bin, numery bloków w v14

Pytanie Tłumacza po v13: linia `mówi:` łączy różne postacie pod jedną
maszyną (przykłady: „反撃しろ！ 各砲座は奴を狙え！” z nr 1501 pod
マリン・レイガン; pod ハマーン・カーン także 「レコアさん、見てて下さいよ！」
i 「パプテマス様はやらせない！」; pod ラクス・クライン
「シン、詰めが甘いぞ！」; ケルビム兵 1450 kwestii z pilotami Aquariona).
Czy w srvc.bin jest identyfikator pilota (jak w Y v8)?

Śledztwo (proby /tmp/probe_q9*.py):

1. **Nagłówek bloku (8 B)** to tylko marker `0x4F00`, liczba grup i
   liczby linii (n1/n2); tabela grup to trójki (pierwsza linia, liczba,
   tag `0xFF`) partycjonujące linie bloku. Żadnego pola pilota nie ma.
2. **Rekordy mechów compdata** (17 słów): dla 150 par blok↔mech poziomu A
   żadne pole (ani bajt/słowo) nie równa się numerowi bloku (max 1–2
   trafienia = przypadek).
3. **Kolejność bloków ≠ kolejność CHAR** encyklopedii: 49,4% inwersji
   (61 par z jednoznacznym pilotem) — losowo.
4. Tabela par w SLPS (72 wpisy `(i, wartość)`, wartości do 381 > 353
   bloków) to nie mapa pilot→blok (test z indeksami CHAR: 0/61 trafień);
   uporządkowane listy u16 w compdata to indeksy puli stringów.
   Przypisanie pilot→blok musi siedzieć w tabeli zestawów głosowych
   pilotów w danych gry (tabela pilotów compdata nie jest jeszcze
   zdekodowana; nazwy pilotów w rekordzie compdata występują rzadko:
   108/411 substringów CHFN) — to osobny projekt RE, poza zasięgiem
   pakietu tłumacza.

Odpowiedź Tłumaczowi: pewnego ID pilota z srvc.bin nie da się wyjąć;
zastosowano jego wariant awaryjny — **pakiet v14** dokłada przy każdym
cytecie z srvc.bin linię `blok: N` (numery bloków, gdy tekst występuje
w kilku: `bloki: …`), pewny klucz grupujący (jeden blok = jeden zestaw
głosowy w grze). Pokrycie: 23 703 unikalne teksty srvc (w tym 2 752
z kilku bloków = wspólne okrzyki). Linia `mówi:` zostaje jako
przypuszczenie wg broni, z poprawionym ostrzeżeniem w nagłówku 02
(gdy treść przeczy `mówi:`, decyduje blok). Kontrola na przykładach
Tłumacza: 「レコアさん…」 = blok 60, 「パプテマス様はやらせない！」 =
blok 104 — różni mówcy (w v13 oba błędnie pod ハマーン・カーン);
「反撃しろ！…」 (nr 1501) = blok 17; 「シン、詰めが甘いぞ！」 = blok 12.
Importer pomija linie `blok:`/`bloki:` (przetestowano). Teksty JP
identyczne z v13 we wszystkich plikach; sloty bez zmian (95 619).

Pakiet v14: 3 556 421 B, SHA-256
8117af76822d8757b72313374e9b472f39b2ddced2073121cc93d11b3b1c22d5.

## 20. Q10 (2026-12-28) — polowanie na tabelę pilot→blok: brak ID pilota w danych; v15 pewne przypisanie

Wniosek Tłumacza (portret pilota przy cytacie bitewnym w grze ⇒
połączenie pilot→blok musi istnieć w danych) sprawdzono wyczerpująco.
**Takiej tabeli nie ma.** Gra nie potrzebuje mapy pilot→blok: portret
pochodzi z obiektu atakującego **jednostki** (mech+pilot z danych
rozstawienia sceny), a tekst cytatu pobierany jest z sekwencji
związanych z **bronią** (komórki srvc pobierane po offsetach bajtowych
z tabel wykonywalnych, por. uwaga w vendored `srvc_apply.py`).
Dowody negatywne (każde miejsce przeszukane lane po lane przeciw
28 parom CHAR→blok i 150 parom tier-A z atrybucji Q6):

- **srvc.bin**: nagłówek bloku (marker+liczniki+grupowanie) i komórki
  indeksu `[clip_id][section_tag][f2][0]` nie niosą pilota;
  section_tag.bajt0 = nr bloku (samoodniesienie), f2 = offset stringa
  puli (potwierdzone 171/171 i 103/103 na blokach 4 i 17).
- **compdata** (rekord 0x7FF00): tabela 933×176 B przy 0x2160
  (lane+96 = indeks CHAR 0..410, lane+98 = 0..830, zero wskaźników
  puli; żaden lane/bitpole nie koresponduje z blokiem, 0/28);
  tabela cytatów 780×8 B przy 0x900 (linie porażki/odwrotu pilotów;
  brak klucza łączącego); rekordy mechów/broni (lane≠blok, Q9);
  chunky ZKN CHAR `VOIC`/`LOOK` (lane i bitpola 8–16 bit: 0 kandydatów);
  regiony 0x80–0x900, 0x2A360–0x31410 i obie przerwy między tabelami:
  nazw pilotów w compdata nie ma poza tekstami cytatów.
- **SLPS_258.87**: skany tablic u16 indeksowanych indeksem CHAR
  (stride 2–128) i indeksem rekordu mecha — brak mapy na blok
  (≥4 trafienia: 0); tabela par 144 przy 0x31CCF2 to nie mapa
  pilot→blok (0/61, Q9); ciągi wskaźników na komórki srvc nie tworzą
  statycznych tabel sekwencji (prawdopodobnie budowane w RAM).
- **Pozostałe pliki ISO**: MtV_ProS/ProP i NisVData to grafika
  (TIM2); twp.seg to indeks archiwum graficznego; pliki stage.bin
  zawierają skompilowany kod scenariuszy (MIPS) — rozstawienie
  jednostek nie zostało zdekodowane (osobny projekt RE; dałoby pary
  mech→pilot z rozstawień, nadal nie mapę pilot→blok).

Zamiast zgadywania pakiet **v15** podaje w linii `mówi:` tylko
**pewnych** mówców, wyliczonych ściśle z danych: dokładne nazwy broni
i mechów wymienione w cytatach całego bloku (wagi rzadkościowe
1/#mechów), mech z encyklopedii ZKN o jednoznacznym pilocie, oraz
strażnik: żaden inny mech o wadze ≥1,0 nie ma innego znanego pilota.
Zero konfliktów z dawną atrybucją tier-A na wspólnych blokach
(40/40). Pokrycie: 8 449 linii `mówi:` (4 077 z pewnym pilotem,
4 372 z pewnym mechem) przy 23 703 liniach `blok:`; pozostałe bloki
bez `mówi:` grupuje pewny numer bloku. Teksty JP identyczne z v14;
sloty bez zmian (95 619).

Pakiet v15: 3 549 063 B, SHA-256
32181ca716fe63043f129b55770b97f2d8daa37780c4ad794aa47501f337e5b3.

## 21. Q12/Q13 (2026-12-29) — osobne aliasy osób i menu wyboru

### Q12: ten sam alias JP u różnych osób

Tłumacz: サラ (el. 245/333/452) i レイ (el. 373/642) mają w MD wspólne
`PL:`, a po polsku to różne osoby (Sarah/Sala/Sara, Rey/Ray). Czy elementy
333/452/642 mogą dostać osobne `PL:`? Czy gra trzyma tylko jeden wspólny
tekst?

**Odpowiedź: tak, osobne pola są konieczne i możliwe.** To nie jest jeden
wspólny napis gry. Każdy rekord CHAR encyklopedii ZKN ma własne pole
`CHNN` (alias); wspólny jest tylko tekst japoński. Builder czytał te pola
osobno, ale `render_alias_element` deduplikował je globalnie samym aliasem
(`seen[alias]`), więc prezentacja MD błędnie sugerowała współdzielenie.
Aliasy nie są już w ogóle deduplikowane między rekordami: każdy element
aliasu dostaje własne `PL:`, bo każdy rekord CHAR ma własne pole `CHNN`. Poprawka obejmuje wszystkie **9** fałszywych
powtórzeń, nie tylko wskazane przez tłumacza:

| element | JP alias | właściciel | wcześniejsze „powtórzenie” |
|---|---|---|---|
| 189 | マリア | マリア・マリア | 27 (マリア・グレース・フリード) |
| 333 | サラ | サラ・タイレル | 245 (サラ・ザビアロフ) |
| 379 | アーサー | アーサー・トライン | 201 (アーサー・ランク) |
| 452 | サラ | サラ・コダマ | 245 (サラ・ザビアロフ) |
| 521 | アレックス | アレックス・ローズウォーター | 387 (アレックス・ディノ) |
| 543 | サンドマン | ジーク・エリクマイヤー | 541 (クライン・サンドマン) |
| 558 | アレックス | アレックス・スミス | 387 (アレックス・ディノ) |
| 578 | ジュン | ジュン・リー | 16 (炎ジュン) |
| 642 | レイ | レイ・ビームス | 373 (レイ・ザ・バレル) |

Zatem 333 = **Sala**, 452 = **Sara**, 642 = **Ray** mogą być wpisane
niezależnie od 245 = **Sarah** i 373 = **Rey**. Nie trzeba zostawiać
wspólnych „Sara”/„Rey” z powodu formatu gry.

### Q13: menu wyboru z trzema parami `「」`

Tłumacz: w 15 elementach scen `JP:` ma trzy linie: `「…選択」`,
`「１．…」`, `「２．…」` (np. sc. 5, el. 201). Czy można w jednym `PL:`
zostawić trzy pary `「」` i czy importer ich nie naruszy?

**Odpowiedź: tak, ale w v16 trzeba było poprawić importer.** Poprzedni
`build_row_text` traktował całość jak zwykłą kwestię i przepuszczał przez
`wrap_body`, które spłaszcza tekst i zawija go od nowa. Pary pozostawały
w tekście, ale **granice opcji mogły zostać przecięte** — np. druga opcja
zaczynała się w środku linii. To nie jest kosmetyka: upstream
`debracket_stage.py` opisuje te rekordy wprost jako listę, nie zdanie,
i zostawia je bez re-flow, „bo połączyłoby opcje”; angielski skrypt
referencyjny również trzyma prompt i obie opcje w osobnych liniach.

Nowy importer:

1. rozpoznaje menu, gdy ciało JP ma co najmniej 2 linie i każda jest w
   własnej parze `「」` (w pakiecie: dokładnie **15** takich elementów);
2. z jednej linii `PL:` wyciąga dokładnie tyle par `「」`, ile jest linii
   JP — np. `PL: 「Wybór Denzila」「1. Uciekamy」「2. Odzyskujemy Gundamy」`;
3. zapisuje każdą parę jako osobną linię gry, bez zwykłego re-wrapu;
4. odrzuca brak/nadmiar par lub tekst spoza nich oraz każdą linię dłuższą
   niż 34 kolumny (z nawiasami), zamiast po cichu psuć układ;
5. zachowuje dotychczasową kontrolę liczby tokenów `$n/$c/...` i `《》`.

Limit tych 15 elementów w MD zmieniono z mylącego „do 98 znaków” na:
`menu: 3 osobne linie; każda para 「」 w swojej linii, maks. 34 kolumn
na linię`. Wiersz `limit:` pozostaje kontekstem — parser nadal go pomija.

### Pakiet v16 i weryfikacja

`build/plik_dla_tlumacza.zip`, wersja 16: sceny **66 082** `PL:` +
widoki **29 546** `PL:` = **95 628** (przyrost 9 pól z Q12); 15 menu ma
nowy limit. Pakiet powstał jako mechaniczna korekta v15 (brak lokalnych
binariów wejściowych do pełnego rebuilda), a builder i importer mają te
same poprawki na przyszły rebuild. SHA-256 archiwum:
`3e3d8229a78f7886f44adab4fae1b293d8304e396181761e440a7584a69740f6`.

Testy: `python3 -m unittest discover -s srw-z-translation/tests -v` —
**10/10 OK**. Dodatkowo wszystkie **15/15** menu z pakietu przeszło przez
`parse_md_pl` + `build_row_text` z syntetycznym PL: każda opcja została
w osobnej linii, 3 linie na rekord. Sprawdzono też odrzucenie braku pary,
tekstu poza parami i opcji >34 kolumn. Nie jest to test PCSX2 — runtime
pozostaje niepotwierdzony.

## 22. Q14 (2026-12-29) — powtórzenia tylko u tego samego mówcy

Tłumacz: sc. 12, el. 203 (Kappei `勝平`, „One!” przy łączeniu Zambota)
jest oznaczony jako powtórzenie sc. 8, el. 257 (pies `千代錦`), bo oba
mają `JP: 「ワン！」`. Czy sc. 12/203 może dostać własne `PL:` i czy
powtórzenia można ograniczyć do tego samego mówcy?

**Odpowiedź: tak.** To był błąd generatora scen: `render_scene_block`
używał klucza `seen_lines[jp]`, czyli scalał wszystkie kwestie o
identycznym tekście JP niezależnie od linii `mówi:`. Nowy klucz to
`(rodzaj kwestii, mówca, pełny tekst JP)`. Zatem:

- ten sam mówca + ten sam JP nadal mogą dziedziczyć tłumaczenie;
- ten sam JP u innego mówcy zawsze dostaje własne `PL:`;
- rodzaj `Dialog`/`Narracja` jest rozróżniany (nawiasy i tak należą do
  porównywanego JP, ale klucz jest jednoznaczny);
- poprawiono też odniesienia istniejących powtórzeń, aby nie wskazywały
  wystąpienia innego mówcy.

Sama prezentacja MD nie wystarczyła: importer również indeksował wiersze
`stage.bin` tylko po treści JP, więc przy dwóch wypełnionych polach
`「ワン！」` drugie tłumaczenie znów nadpisałoby oba wystąpienia. Indeks
`build_speaker_body_index` kluczem `(mówca, znormalizowane JP)` naprawia
również zapis: wpis PL trafia wyłącznie do wierszy tego samego mówcy.

Wskazany przypadek w v17:

| scena/element | `mówi:` | JP | v17 |
|---|---|---|---|
| sc. 8 / 257 | `千代錦` (pies) | `「ワン！」` | własne `PL:` |
| sc. 12 / 203 | `勝平` (Kappei) | `「ワン！」` | własne `PL:` (nie jest już powtórzeniem) |

Przeliczenie całego pakietu (mechaniczna korekta v16, brak lokalnych
binariów wejściowych do pełnego rebuilda):

- sceny: **66 082 → 68 220 pól `PL:`** (+2138);
- **474** pozostałe powtórzenia przekierowano do właściwego wystąpienia
  tego samego mówcy;
- pozostałe powtórzenia: **2415**;
- widoki bez zmian: **29 546 pól `PL:`**; razem **97 766 pól `PL:`**.

Weryfikacja: `python3 -m unittest discover -s srw-z-translation/tests -v`
— **16/16 OK**. Niezależny audyt wszystkich **70 635** elementów scen
w v17 potwierdził oczekiwany status każdego elementu: **68 220 `PL:` +
2415 powtórzeń**, i żadne powtórzenie nie wskazuje już innego mówcy.
Testy importera na syntetycznych wierszach potwierdzają, że tłumaczenia
`千代錦 → Hau!` i `勝平 → Raz!` trafiają do osobnych rekordów mimo
identycznego JP, a powtórzenia tego samego mówcy nadal współdzielą jedno
tłumaczenie. Wszystkie **15/15** menu z Q13 nadal przechodzi zapis do
trzech osobnych linii, a aliasy z Q12 pozostają niezależne. To testy
narzędziowe, nie test PCSX2.

Dostawa v17 (Drive `SRWZ`): `plik_dla_tlumacza_v17.zip`,
id `1wcn_1b5dMchOkXNyn4VLRGESBaVF78Ez`, 3 547 145 B, SHA-256
`8c1f297b2d0c5d6072cee1850674368908d5430e80d0990c4d746a17a3004c67`.
Link: https://drive.google.com/file/d/1wcn_1b5dMchOkXNyn4VLRGESBaVF78Ez/view?usp=drivesdk
Tłumaczowi przekazać **v17 zamiast v16**.

## 23. Q15–Q17 (2026-12-29) — pola nazw, `＜…＞` to tekst, puste `PL:`

Trzy pytania tłumacza z 2026-12-29, wszystkie z tych samych plików:
`06_spirity.md`, `05_umiejetnosci.md`, `08_interfejs.md`.

> **Q15.** Nazwy spiritów i umiejętności mają w JP 2–8 bajtów (愛=2,
> 集中=4, 援護攻撃=8), więc trzeba skracać („Mł”, „Skp.”, „Wsp.atk.”).
> Czy importer widoków pozwoli na dłuższe nazwy i ile znaków mieści pole
> na ekranie? 10–14 by wystarczyło („Miłość”, „Skupienie”, „Wsparcie
> ataku”). To samo dla krótkich pól w `05_umiejetnosci.md` i nazw mechów
> („H.Shiki” kontra „Hyaku Shiki”).
>
> **Q16.** `＜小改造ゲージ明＞`, `＜小武器改造ゲージ明＞` (05: 233–234;
> 08: 136–139) — to ikona gry czy widoczny tekst?
>
> **Q17.** Puste elementy „ikonowe” (05: 305, 681–686, 688; 08: 347, 348,
> 395) — czy puste `PL:` znaczy „bez zmian”?

### 23.1. Q15 — limitem nazwy jest pole na ekranie, nie długość JP

**Odpowiedź: tak, nazwy mogą być dłuższe niż japońskie, ale nie 10–14
wszędzie. Kolumna nazw spiritów mieści 7 polskich znaków, siatka
wyszukiwania umiejętności 10 — 10–14 znaków w nazwie spirita lub
umiejętności się nie zmieści (wyjdzie na koszt SP / na sąsiednią
kolumnę).**

| pole, w którym gra rysuje nazwę | szerokość | polskie znaki | skąd liczba |
|---|---|---|---|
| kolumna komend ducha (nazwa + koszt SP) | koszt SP rysowany przy stałym x ≈ 91 px | **7** | `fix_skill_widths.py`, `CHANGELOG.md` 0.8.68: „Names must stay at 6 glyphs or fewer”, tablice przycięte do 126 px |
| siatka wyszukiwania umiejętności (4 kolumny) | 10 glifów w komórce | **10** | `fix_ability_widths.py`: „ten characters is the limit”, `fix_skill_widths.py`: „'Assist Atk' (10) sits clear of the next column and 'Support Atk' (11) runs into 'Chain Atk'” |
| kolumna umiejętności w okienku awansu | 147 px | 12 | `CHANGELOG.md` 0.8.68: „SKILL NAMES sit in a 147px column” |
| panel pomocy (`05`, `07`, `08`, `09`) | 42 kolumny × 4 linie | 42/linia | `rewrap_help.py` (mierzy linijką; JP ≈ 8 px/kratkę) |
| komórka paska spiritów | 1 komórka pełnej szerokości, skok 24 px | **2** | `patch_micro_glyphs.py`; nasz glif ma 12 px, więc 2 litery = 24 px |
| nazwa robota | realny slot NUL w `compdata.bn` — **nieaktualne, patrz §24** | slot − 1 | `compdata_en.py`, `units_en.py` (np. 百式 = 8 B) |

Liczby pochodzą z pomiarów upstreamu (`retro-trans/SRW-Z`, commit
`fed4c8b`) na **tej samej wersji gry**; szerokość polskiego znaku (12 px,
czyli pół szerokości JP 21 px) jest nasza, z `FONT_RESEARCH.md`. To nie
jest test PCSX2 — runtime pozostaje niepotwierdzony.

Dlaczego v17 podawał złe limity: brał **długość oryginału JP w bajtach**
jako zastępnik. Dla krótkich nazw to zaniżało (愛 = 2 bajty → limit 2,
choć pole ma 7), a dla długich zawyżało (援護攻撃 = 8 bajtów = 8 pełnych
kratek = 16 kolumn, a pole mieści 7 liter). Jedno i drugie jest błędne,
bo liczy się pole, nie napis.

Nowa reguła (v18; **zastąpiona w v20 — patrz §25**, bo liczba zależała od
długości nazwy JP i tłumacz nie wiedział, ile ma pisać):

- `name_limit_chars(jp) = clamp(jp_bytes, 7, 10)` — dolna granica 7 to
  pole spiritów, górna 10 to siatka umiejętności;
- `name_limit_text(jp)` pisze `do N znaków (pole nazwy na ekranie)`;
- dostają ją **nazwy**: elementy `[Spirit]` w `06_spirity.md` i nazwy
  rozdzielonych par `[Umiejętność]` + `[Opis umiejętności]` w `05`;
- **nie dostają jej etykiety efektów** (np. `敵フェイズ回避率＋２０％`),
  które są opisami, a nie nazwami — te zostają przy budżecie bajtowym.

Dla opisów budżet bajtowy jest zresztą równoważny polu: znak JP zajmuje
2 bajty cp932 i 2 kolumny ekranu, polski znak 1 bajt i 1 kolumnę, więc
`N bajtów JP` = `N polskich znaków` = ta sama szerokość na ekranie.

**Nazwy mechów.** `百式` ma w `compdata.bn` slot 8-bajtowy (7 znaków +
NUL), więc „H.Shiki” (7) się mieści, a „Hyaku Shiki” (11) wymaga
przepakowania puli nazw — to robimy po swojej stronie, dlatego
`03_roboty.md` nadal podaje realny slot w `limit:`.

### 23.2. Q16 — `＜…＞` to widoczny tekst, ikoną jest ASCII `<NN>`

**Odpowiedź: to nie ikona, to zwykłe znaki na ekranie.** Tłumaczysz tekst
w środku i zostawiasz oba nawiasy. v17 błędnie wymieniał `＜…＞` w linii
`tokeny:`, czyli kazał zostawiać japoński tekst — to był nasz błąd.

Dowody (upstream, ten sam build):

- `fix_bracket_pairs.py`: pełnoszeroki `＜` i ASCII `>` są **rysowane**,
  ich szerokości widać na ekranie; ASCII `<` (0x3C) jest natomiast
  kodem sterującym w zakresie 0x2E–0x3D i nigdy się nie pokazuje;
- `patch_micro_glyphs.py`: `<-5>` to znacznik **renderera** (przesunięcie
  w pionie), konsumowany przed ścieżką tekstu — czyli prawdziwy markup;
- `help_shorten.py`: `<NN>` rozwija się w ikonę lub nazwę terminu, więc
  te tokeny mają inną szerokość niż znaki i muszą zostać nietknięte.

Dlatego w v18:

- `TOKEN_RE` rozpoznaje wyłącznie ASCII `<-?\d+>` (np. `<28>`, `<-5>`);
- `＜小改造ゲージ明＞` → `＜Mały wskaźnik ulepszeń＞` jest poprawnym
  tłumaczeniem (przykład: `＜設定画面へ＞` → `＜Do ekranu ustawień＞`);
- importer wymaga tej samej liczby `＜` i `＞` co w JP oraz tej samej
  liczby każdego znacznika `<NN>`.

Stan paczki po korekcie: **105** par `＜…＞` (**76** różnych napisów)
przestało być tokenami, a **118** elementów dostało wykaz prawdziwych
znaczników, którego wcześniej nie miało (głównie `％` w opisach
umiejętności — 96 elementów — oraz ikony `<0>`, `<27>`, `<28>` w biosach,
cytatach bitewnych, przedmiotach i tekstach UI). Razem **1 977** elementów
nosi realny markup; audyt wszystkich **103 367** elementów pakietu nie
znalazł ani jednej niezgodności między `tokeny:` a treścią `JP:`.

### 23.3. Q17 — puste `PL:` = bez zmian

**Odpowiedź: tak, puste `PL:` znaczy „nie zmieniaj”.** Importer zbiera
wyłącznie wiersze z niepustym `pl` (`apply_pl_translation.py`, filtr
`if e['pl']`; `PL:` z samą spacją też jest puste), więc tekst japoński
zostaje w grze nietknięty.

Co to za elementy (i co z nimi zrobić):

| element | co to jest | decyzja |
|---|---|---|
| `05`: 305 | tabela kana dla ekranu wpisywania imienia (alfabet, nie proza) | zostaw puste — ekran i tak pokazuje kana |
| `05`: 681–684 | pełne ciągi paska spiritów: 16 komórek, po jednym spiricie na komórkę | zostaw puste **na razie** — osobny mechanizm |
| `05`: 685–688 | te same ciągi rozdzielone przez builder na „nazwę” i „opis” (dzielenie po nowej linii) | jak wyżej; w `limit:` jest teraz wyraźne „zostaw puste” |
| `05`: 689 | separator `ーーーーーーーー` | zostaw puste |
| `08`: 347, 348, 395 | teksty deweloperskie („戦闘準備にNULLロボット設定はやばいっしょ”, „ページ内のリスト数が設定されてませんYo.”) — hipoteza: komunikaty builda deweloperskiego, nie treść dla gracza | zostaw puste; tłumaczenie nic nie psuje, ale nic nie daje |

Pasek spiritów dostanie osobny przebieg: jedna komórka = jeden spiryt
przy skoku 24 px, więc kod musi mieć 2 znaki (2 × 12 px). Nasza czcionka
ma zarezerwowane komórki `[24, 24]` na takie kody; skalowanie przy
dłuższym napisie się zapali, ale nie jest to przetestowane w grze
(hipoteza).

### 23.4. Co zmieniło się w pakiecie (v18)

Mechaniczna korekta gotowej paczki v17 narzędziem
`tools/repack_translator_package.py` (pełny rebuild wymaga plików gry,
których tu nie ma); reguły te same, co w builderze:

- sceny: **bez zmian** — 204 sceny, 99 199 linii, **68 220** pól `PL:`,
  2 415 pozostałych powtórzeń;
- widoki: **29 546** pól `PL:` (bez zmian), 7 plików dotkniętych;
- 118 elementów z nową linią `tokeny:`, 46 bez fałszywego wpisu `＜…＞`;
- 95 linii `limit:` zmienionych: 36 nazw spiritów (`06`), 51 nazw
  umiejętności (`05`), 8 ciągów paska spiritów;
- nagłówki `05` i `06` tłumaczą nowe limity wprost;
- razem **97 766** pól `PL:` — liczba elementów i numeracja bez zmian
  (korekta nie dodaje ani nie usuwa elementów).

Weryfikacja: `python3 -m unittest discover -s srw-z-translation/tests`
— **38/38 OK** (22 nowe testy: `tests/test_q15_q17.py`), w tym audyt
dostarczonej paczki (spójność `tokeny:` dla 103 367 elementów, limity
36 nazw spiritów, idempotencja korekty, licznik pól `PL:`). Testy
narzędziowe, nie PCSX2.

Dostawa v18 (Drive `SRWZ`): `plik_dla_tlumacza_v18.zip`,
id `1QFnZp5nuGV5HLg6wZm9ZRjrKPk-Tbcph`, 3 549 218 B, SHA-256
`61eeb38589272a6a05a418caf889310dedc79dc77980118ce99e21733b92bdde`,
md5 `70c1aa96802b2c047f9b45f2c8271f60` (zgodny z plikiem lokalnym).
Link: https://drive.google.com/file/d/1QFnZp5nuGV5HLg6wZm9ZRjrKPk-Tbcph/view?usp=drivesdk
Tłumaczowi przekazać **v18 zamiast v17**; wypełnione pola `PL:` z v17
zostają ważne (format i numeracja elementów się nie zmieniły).

## 24. Q18 (2026-12-29) — pełne nazwy mechów: przepakowanie puli COMPDATA

Właściciel po v18: *„Ja na pewno chcę pełne nazwy mechów. Czy zmieniłeś
limity i przygotowałeś importer na przepakowaniu puli?”*

Uczciwie: **w v18 nie** — limity mechów nadal brały się ze slotu JP
(`百式` = 8 B → 7 znaków), a importera widoków jeszcze nie było. Ten
rozdział jest odpowiedzią: limit zmieniony (v19), przepakowanie puli
i importer nazw są w `tools/`.

### 24.1. Skąd się brał limit 7 znaków i dlaczego znika

Nazwy mechów w `03_roboty.md` to napisy COMPDATA.BN czytane przez mech
`w[0]` rekordu 68-bajtowego (§ pomiary `compdata_index.py`). Każdy napis
leży w **jednej puli stringów** `0x61680..0x7FF00`, wyrównanej do 8 B, i jest
osiągany przez **bezwzględny wskaźnik PS2** zapisany wcześniej w tym samym
rekordzie (BASE = `0x006D6800`). Pula na płycie jest upakowana ciasno,
więc nazwa mogła być tylko tak długa jak własny slot — stąd 7 znaków dla
`百式`, „Mł”, „Skp.”, „Wsh.atk.”.

Pulę można **ułożyć od nowa** na siatce 8 B i przepisać wszystkie
wskaźniki. Pomiar upstreamu na czystej płycie JP: upakowanie na nowo
odzyskuje **22 332 B** i tyle właśnie mają do dyspozycji dłuższe napisy
(`vendor/retro-trans/tools/pool.py`). Upstream tym mechanizmem wydał
angielskie nazwy do 23 znaków — ale wersja 0.8.81 zrobiła to bez
przeniesienia **62 wskaźników, które celowo pokazują w NUL-padding
(pusty napis) albo kilka bajtów W ŚRODEK napisu (napisy skrócone)**;
0.8.90 je naprawiła, a `pool.repack()` od tej pory odmawia, gdy takie
wskaźniki leżą na wspólnej osi tabeli.

### 24.2. Nasze narzędzie: `tools/compdata_pool.py`

Rozwiązuje dokładnie ten problem i nic poza nim:

- układa pulę na nowo w tej samej kolejności, na siatce 8 B;
- przepisuje wszystkie zwykłe wskaźniki;
- **przenosi też te „prawdziwe” wyjątki**, jawnie, zamiast je zostawiać:
  - wskaźnik w padding → terminator tego samego napisu po przepakowaniu
    (nadal czyta się jako pusty napis);
  - wskaźnik w środek napisu → nowy start + to samo przesunięcie, i tylko
    dopóki to przesunięcie mieści się w nowym tekście (inaczej **odmowa**);
- **weryfikuje przez odczyt**: każdy wskaźnik musi po przepakowaniu
  trafić w początek napisu, każdy wyjątek musi przeczytać dokładnie ten
  sam fragment, a żadne słowo poza wskaźnikami nie może się zmienić
  (współrzędne „przypadkowych” słów, które po przepakowaniu *wyglądają*
  jak wskaźniki, nie są liczone — to był błąd 0.8.81);
- odmawia, gdy pula się nie mieści, gdy offset nie jest początkiem napisu
  albo gdy podmiana zawiera NUL.

Testy: `tests/test_q18_robots.py` — 12 testów na syntetycznym rekordzie
o tej samej budowie (pula na końcu, wskaźniki po lewej, dwa prawdziwe
wyjątki w tabeli, jedno „przypadkowe” słowo). **Nie uruchomiono tego
jeszcze na prawdziwym `compdata.bn`** — plik gry nie leży w sandboksie,
a 145 kB binarki nie wciągamy tu zgodnie z zasadami projektu. To krok dla
sesji z wejściami albo dla właściciela: `python3 tools/apply_pl_robots.py
--check` (bez `--write` nic nie zapisuje).

### 24.3. Importer nazw: `tools/apply_pl_robots.py`

Pierwszy importer widoków — na razie tylko `03_roboty.md`:

1. czyta `compdata.bn` (banlz), mapuje **nazwę JP → offset w puli**
   z rekordu mecha (`w[0]`), więc trafia dokładnie w napis, który gra
   rysuje (ta sama nazwa u kilku mechów = jedna podmiana);
2. bierze wypełnione `PL:` z `03_roboty.md`; puste = bez zmian (Q17);
3. koduje tekst dla czytnika menu (`0x13A290`), gdzie bajty `0x2E–0x3D`
   są **kodami sterującymi**:
   - litery ASCII poza tym zakresem: 1 bajt,
   - `.`, cyfry: prywatne kody atlasu `0x8540…` (jak `menuhw` upstreamu),
   - **litery polskie: prywatne kody atlasu** (2 B) — nie bajty zarezerwowane
     dla dialogów (`@`, `#`, `<`…), bo `<` i `=` są tu kodami sterującymi;
   - `:` `;` `<` `=` bez glifu → formy pełnoszerokie,
   - kana/kanji → **odmowa** (to ma być tłumaczenie, nie kopia JP);
4. przepakowuje pulę, kompresuje banlz (najpierw szybki koder, potem
   optymalny), sprawdza się w limicie **74 sektorów** extentu COMPDATA.BN,
   **dekompresuje wynik ponownie** i porównuje rekord bajt w bajt;
5. dopiero z `--write` zapisuje plik.

Hipoteza do potwierdzenia w PCSX2: że poprawiona czcionka rysuje te
prywatne kody także ścieżką czytnika menu (dotąd sprawdzana była tylko
ścieżka dialogów). Dopóki tego nie potwierdzimy, wynik traktujemy jako
mechanicznie zweryfikowany, nie „działa w grze”.

### 24.4. Nowy limit nazwy mecha (v19)

`03_roboty.md`: wszystkie **336** nazw robotów mają teraz
`limit: do 23 znaków (pełna nazwa; zapis przepakujemy po naszej stronie)`.
Skąd 23:

- to **nie** jest już slot JP (ten mówił 7–15 znaków);
- najszersza nazwa jednostki w tej grze to 15 znaków JP = 30 kolumn
  półszerokich, a polski znak to 1 kolumna — więc 23 znaki polskie są
  węższe niż najdłuższa japońska nazwa, którą gra rysuje;
- wydanie EN upstreamu ma w tych samych polach nazwy do 23 znaków
  (`Jenice Kai Ennil Custom`, `Infinite Justice Gundam`) i jest grane.

Czyli: „Hyaku Shiki” (11), „Walker Galliar” (14), „Zambot 3” — wszystkie
w porządku, skróty niepotrzebne. 23 znaki jako granica **ekranu** to
nadal hipoteza; po teście w PCSX2 albo ją potwierdzimy, albo obniżymy.

### 24.5. Co jeszcze zostaje

- **Bieg na prawdziwym pliku**: `compdata.bn` (Drive `1KCLgJ_xQwG52sDtNowZyo-kCYlI16Qk8`,
  144 990 B) → `--check`, potem `--write` i podmiana w obrazie po stronie
  właściciela. Dopiero to powie, ile z 22 332 B zapasu realnie mamy.
- **Wspólny budżet**: 22 332 B to zapas **całej** puli — nazwy mechów
  zajmą z tego kilkaset bajtów, reszta jest na nazwy broni, umiejętności,
  przedmiotów i teksty UI, gdy dojdą do importera.
- **Pozostałe widoki**: importer czyta dziś tylko `03_roboty.md`
  (nazwy mechów). Opisy, bronie, UI i encyklopedia to kolejne kroki.

Stan paczki v19: 336 zmienionych linii `limit:` w `03_roboty.md` +
nagłówek pliku; sceny i pozostałe widoki bez zmian (68 220 + 29 546 pól
`PL:`, razem 97 766). Weryfikacja: **57/57 testów OK** (1 pominięty —
brak lokalnego `compdata.bn`). Testy narzędziowe, nie PCSX2.

Dostawa v19 (Drive `SRWZ`): `plik_dla_tlumacza_v19.zip` — **zastępuje
v18**; id `1xZY1fHO-rrLHCr_wfFMrdfWq1qyB1KmW`, 3 549 497 B, SHA-256
`71ba96950598ecf8f3f5867203f66198a0474ef451f194285c0fdb20f68801da`,
md5 `84676b24505cd0c0def83cffe04e0f84` (zgodny z plikiem lokalnym).
Link: https://drive.google.com/file/d/1xZY1fHO-rrLHCr_wfFMrdfWq1qyB1KmW/view?usp=drivesdk

## 25. v20 (2026-12-29) — jedna płaska liczba znaków na pole

Właściciel po odpowiedzi na Q15: *„ta odpowiedź jest niejednoznaczna —
przeczytałem i nie wiem, ile mają mieć te pola”*. Miał rację: v18 podawał
regułę „`clamp(jp_bytes, 7, 10)`”, czyli **liczbę zależną od długości nazwy
japońskiej** (愛 → 7, 援護攻撃 → 8, カウンター → 10). Tłumacz musiałby dla
każdego elementu liczyć bajty JP, żeby wiedzieć, ile ma pisać.

**Reguła v20: jedna liczba dla całej grupy, zawsze taka sama.**

| grupa | liczba | pole | gdzie |
|---|---|---|---|
| komendy ducha (愛, 集中, 熱血, ひらめき, 魂…) | **7** | kolumna z kosztem SP (91 px) | `06_spirity.md` |
| umiejętności pilota (底力, 援護攻撃, カウンター…) | **10** | siatka wyszukiwania umiejętności | `06_spirity.md` |
| nazwy umiejętności | **10** | siatka wyszukiwania umiejętności | `05_umiejetnosci.md` (pary nazwa+opis) |
| nazwy robotów | **23** | pełna nazwa, zapis przepakowany (§24) | `03_roboty.md` |
| etykiety efektów (`敵フェイズ回避率＋２０％`) | długość JP w bajtach | szerokość rysowanego oryginału | `05`, `07`, `08`, `09` |
| opisy | długość JP w bajtach + 42 znaki w linii | panel pomocy | `05`, `07`, `08`, `09` |

Podział „komenda ducha / umiejętność pilota” w `06` jest jednoznaczny:
z bloku stringów w ELF (`0x335e80–0x337600`) w paczce jest **36 nazw** —
**26 umiejętności pilota** i **10 komend ducha** (感応, 集中, てかげん, 直撃,
加速, 迅速, 覚醒, 愛, 勇気, 分析). Lista komend jest w kodzie raz
(`SPIRIT_COMMAND_NAMES` w `build_translator_package.py`), żeby 7 vs 10 nie
było nigdy zgadywane.

W paczce każda taka linia mówi też, **o które pole chodzi**:

```
limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
limit: do 23 znaków (pełna nazwa; zapis przepakujemy po naszej stronie)
```

Tłumacz nie liczy niczego: bierze liczbę z `limit:`. Zmiana objęła 87 linii
`limit:` (36 w `06`, 51 w `05`); numeracja elementów i liczba pól `PL:`
bez zmian (68 220 + 29 546 = 97 766). Nagłówki `05`, `06` i README paczki
(§1, zasada 8, tabela w §3) opisują nową regułę.

Komendy ducha, których w v20 nie było — bo gubi je loader, nie dane —
rozwiązuje §26 (v21).

Weryfikacja v20: **57/57 testów OK** (1 pominięty — brak lokalnego
`compdata.bn`); testy `tests/test_q15_q17.py` sprawdzają, że 7 dostają
dokładnie komendy ducha, 10 — umiejętności. Testy narzędziowe, nie PCSX2.

Dostawa v20 (Drive `SRWZ`): `plik_dla_tlumacza_v20.zip` — zastępuje v19;
id `14W0OrtL_sT4r3ig6GAFq_xvOoODi2-zD`, 3 550 151 B, SHA-256
`0f76d2f48353f29732eb19c5a0322101f858d27592f6385c9cc35caffaa54acb`,
md5 `181298ecfbc78a3d95146e201a212c32` (zgodny z plikiem lokalnym).
Link: https://drive.google.com/file/d/14W0OrtL_sT4r3ig6GAFq_xvOoODi2-zD/view?usp=drivesdk

## 26. v21 (2026-12-29) — komendy ducha: przyczyna znaleziona, nie „luka”

Właściciel odrzucił zapis z §25 („dotąd tłumacz widzi tylko 10 z ~28
komend”): *„Nie zgadzam się na żadne limity. Masz to znaleźć TERAZ i
poprawić.”* Zbadane — i okazało się, że **dane w grze są, a gubił je nasz
loader**.

### 26.1 Co było źle

`load_spirits()` czytał blok stringów (`0x335e80–0x337600`) heurystyką:
parę „nazwa + opis” przyjmował tylko wtedy, gdy **opis był wielolinijkowy**
(`'\n' in desc`) i **nazwa dłuższa niż 1 znak**. Komenda ducha jest dokładnie
odwrotnością tego wzorca: nazwa 1–4 znaki (魂, 必中, 熱血), opis jedno zdanie
w jednej linii. Pary wypadały z paczki, a ich opisy — nie — trafiały do
`05_umiejetnosci.md` jako osierocone wiersze `[Umiejętność]` (stąd w v20 ten
sam tekst bywał w `05` i w `06`).

Prawdziwym źródłem jest **tabela rekordów, którą czyta sama gra**:
`0x3FA290`, stride `0x10`, słowa `[name_va, kanji_va, desc_va, ?]` (zmierzone
wcześniej w `verify_spirits.py` / `patch_spirit_abbrev.py`). Pole `kanji` to
jedna komórka paska spiritów — **to ona rozstrzyga, co jest komendą ducha,
a co umiejętnością pilota**, więc nie trzeba już żadnej listy „na oko”.

### 26.2 Co jest zrobione

* `load_spirits()` czyta tabelę (`load_spirit_table()`); heurystyka została
  tylko jako zapas i **nie powtarza starego błędu** (przyjmuje nazwy
  jednoznakowe i opisy jednozdaniowe). Każdy wiersz ma `kind`
  (`spirit` / `ability`), a limit bierze się z `kind` — nie z listy nazw.
* `05_umiejetnosci.md` nie powtarza już stringów, które są w `06`: przy
  przebudowie z plików gry wiersze-sieroty znikają (filtr w `build_view_files`).
* Nowe narzędzia:
  * `tools/extract_spirit_table.py` — czyta tabelę `0x3FA290` z `SLPS_258.87`
    i zapisuje `build/spirit_table.json` (kilkanaście kB: same japońskie
    napisy + adresy). `--self-test` działa bez pliku gry.
  * `tools/add_spirits_to_package.py` — dokłada brakujące wiersze do
    dostarczonej paczki (numeracja bez zmian, limity z buildera) i oznacza
    w `05` te opisy, które są już w `06` („element zbędny … nie tłumacz”).
  * `tools/build_spirit_evidence.py` — odtwarza to, co daje się odtworzyć
    **z naszego własnego ekstraktu**, bez zgadywania.

### 26.3 Skąd wzięło się 9 nowych komend (bez zgadywania)

Nazwy: ekran pomocy w grze, `05_umiejetnosci.md` element 147:
`熱：熱血[10] 不：不屈[10] 鉄：鉄壁[10] 集：集中[10] 必：必中[10] 加：加速
迅：迅速[10] 覚：覚醒[10] 狙：狙撃[10] 直：直撃[10] 幸：幸運[10] 努：努力
魂：魂[18] 閃：ひらめき[13] 手：てかげん[14] 乱：かく乱[14] 分：分析`
— pisownia jest więc gry, nie nasza (`かく乱` hiraganą, `魂` = nazwa = komórka
paska). Opisy: ten sam plik, wiersze w kolejności bloku ELF — efekt w opisie
przypina go do komendy (podwojenie obrażeń → 熱血, ¼ obrażeń → 鉄壁,
zasięg +2 → 狙撃, połowa trafień wroga → かく乱…).

| dodane w v21 | opis (element `05` w v20) |
|---|---|
| 熱血 | `#374` „一度だけ敵に与えるダメージが２倍になる。” |
| 魂 | `#375` „…２．５倍…” |
| ひらめき | `#362` „一戦闘だけ敵の攻撃を完全に回避する。” |
| 不屈 | `#363` „一戦闘だけ受けるダメージを１０にする。” |
| 鉄壁 | `#364` „…ダメージを１／４にする。” |
| 狙撃 | `#369` „マップ兵器及び射程１以外の武器の射程が＋２。” |
| 幸運 | `#366` „次の戦闘で得られる資金が２倍になる。” |
| 努力 | `#367` „次の戦闘で得られる経験値が２倍になる。” |
| かく乱 | `#381` „全ての敵の命中率を半分にする。” |

Efekt w paczce: `06_spirity.md` ma **45 nazw** — 26 umiejętności pilota
i **19 komend ducha** (było 10); elementy `73–90` to nowe pary, `1–72`
zostają nietknięte, więc nic, co tłumacz już zrobił, nie przepada.
36 osieroconych wierszy w `05` dostało adnotację „element zbędny …” (numer
i kolejność bez zmian, `PL:` nie ma, bo tekst liczy się raz — w `06`).

### 26.4 Czego jeszcze nie ma i co to odblokowuje

Komendy, których **opisu nie ma w naszym ekstrakcie** (spalił je stary
loader: para została przyjęta, a potem odrzucona, więc ani paczka, ani
`05` ich nie mają): 必中, 根性, 気合, 信頼, 絆, 祝福, 応援, 補給, 希望,
激励, 再動, 偵察, 威圧 (13). Ich teksty są w grze pod adresami, które zna
upstream (`ui_batch2.py`), ale **napisów nie wolno odtwarzać z tłumaczenia
angielskiego** — trzeba je przeczytać z pliku gry.

Odblokowanie to jedno polecenie na pliku gry (3,4 MB, nie wchodzi do repo):

```
python3 tools/extract_spirit_table.py SLPS_258.87      # -> build/spirit_table.json
python3 tools/add_spirits_to_package.py --json build/spirit_table.json --write
python3 tools/repack_translator_package.py --write     # README, limity, tokeny
```

albo pełna przebudowa (`build_translator_package.py`) — po poprawce loadera
sama bierze z tabeli wszystkie wiersze, także te 13.

### 26.5 Weryfikacja i dostawa

* testy: **72/72 OK** (1 pominięty — brak lokalnego `compdata.bn`);
  nowe `tests/test_q19_spirits.py` (15 testów): syntetyczny ELF z tabelą
  `0x3FA290` (wszystkie wiersze, `kanji` → `kind`, nazwy jednoznakowe,
  zapasowy skan bez starego błędu), ekstraktor (`--self-test` + JSON),
  dopisywanie do paczki (numeracja, limity 7/10, idempotencja),
  oznaczanie osieroconych wierszy `05`.
* paczka: **3 550 758 B**, SHA-256 `166891c907f704620a25e36330a6cee1bee3e8e9a3bcbfc3835d8ef5dd2c1eb1`,
  pola `PL:` **68 220 + 29 528 = 97 748** (mniej o 18, bo 36 opisów
  przestało być liczone dwa razy, a 18 nowych doszło w `06`).
* Drive `SRWZ`: `plik_dla_tlumacza_v21.zip` — id
  `1Q7wOcJW1bBVwLDKcPuugQiGkdNr7hym5`, 3 550 758 B,
  md5 `579089d945870f89909b311364a6125a` (zgodny z plikiem lokalnym),
  https://drive.google.com/file/d/1Q7wOcJW1bBVwLDKcPuugQiGkdNr7hym5/view?usp=drivesdk
* To testy narzędziowe, nie PCSX2 — zachowania w emulatorze nie
  potwierdzamy bez dowodu od właściciela.

## 27. v22 (2026-12-29) — cała tabela duchów z prawdziwego ELF (35 komend)

Właściciel: *„PEŁNE ROZPAKOWANE ISO JEST NA DRIVE!!!! w katalogu
SRW/SRWZ/rozpakowane ISO/”* — i miał rację, że nie trzeba o to pytać:
`SLPS_258.87` leży tam od początku, a lokalizacja była zapisana w
`srw-z-translation/AGENTS.md`. Teraz jest też w **root `AGENTS.md`**
(sekcja „Game files: never ask the owner again”), w `README.md` projektu i
w inwentarzu z sumami w `AGENTS.md` projektu — z folder ID i przepisem na
pobranie connectorem.

### 27.1 Co pokazał prawdziwy plik

`SLPS_258.87` (3 471 624 B, md5 `6789e0507c6180c7253a7984b93885bc`)
pobrany connectorem do ignorowanego `google_drive/`. Tabela `0x3FA290`
(strides `0x10`) ma **35 komend ducha** i placeholder `？？？？`:

感応, 集中, 必中, 直感, ひらめき, 不屈, 鉄壁, 根性, ド根性, 幸運, 努力,
てかげん, 狙撃, 直撃, 加速, 迅速, 熱血, 魂, 覚醒, 愛, 勇気, 気合, 気迫,
激励, 偵察, 分析, 脱力, かく乱, 信頼, 友情, 絆, 祝福, 応援, 補給, 希望

Dwie rzeczy, których nie dało się odgadnąć i dlatego ich nie zgadywaliśmy:
komenda obniżająca morale wroga to **`脱力`**, nie „威圧” (takiej komendy w
grze nie ma), a `根性` ma opis „自機のＨＰが最大ＨＰの３０％回復する。”, nie
„自分のＨＰを…”. Kolumna `kanji` w tabeli to komórka paska i **nie jest
testem typu pola** (np. 感応 → `必`, 祝福 → `幸`; kilka komend dzieli jedną
komórkę) — typ bierzemy ze źródła: tabela = komenda ducha, blok umiejętności
= umiejętność pilota.

### 27.2 Pułapka adresowa (dlaczego wcześniej „nie było” stringów)

Adresy z upstreamu `0x335E50–0x337740` to **offsety w pliku, nie VA**
(`底力` ma VA `0x434470`, offset `0x335EF0`). Loader czytający ten zakres
przez mapowanie VA→offset dostawał kod MIPS i mojibake. Poprawione:
`_scan_spirit_block()` czyta offsety, tabela dalej VA (`0x3FA290`).

### 27.3 Co jest w paczce v22

* `06_spirity.md`: **71 nazw = 35 komend ducha (limit 7) + 36 umiejętności
  pilota (limit 10)**, 142 elementy; elementy `91–142` to nowe pary,
  `1–90` nietknięte.
* Doszło 26 wierszy: 16 komend (必中, 直感, 根性, ド根性, 気合, 気迫, 激励,
  偵察, 脱力, 信頼, 友情, 絆, 祝福, 応援, 補給, 希望) i 10 umiejętności
  (ブロッキング, ＳＰ回復, 闘争心, 戦意高揚, 気力限界突破, Ｅセーブ,
  精神耐性, ゲーマー, ゲームチャンプ, ２回行動).
* Filtr umiejętności: para liczy się tylko wtedy, gdy opis **kończy się
  `。`** — bez tego wpisy-aliasy (`強化人間` → „ニュータイプ（Ｘ）”) wiozłyby
  nazwę w miejscu opisu. Placeholdery `－－`/`？？？？` odrzucone.
* `05_umiejetnosci.md`: **52** wiersze z adnotacją „element zbędny …” (te
  same opisy są teraz w `06`); numeracja i 884 elementy bez zmian.
* Pola `PL:`: **68 220 + 29 565 = 97 785**.
* `SPIRIT_COMMAND_NAMES` = dokładnie te 35 nazw (test pilnuje zgodności z
  `build/spirit_table.json`); `build/spirit_table.json` (71 wierszy, japońskie
  napisy + adresy, 0 kodu gry) jest w repo, żeby kolejna sesja nie musiała
  pobierać ELF-a, by odtworzyć tabelę.

### 27.4 Weryfikacja i dostawa

* testy: **77/77 OK** (1 pominięty — brak lokalnego `compdata.bn`);
  `tests/test_q19_spirits.py` ma 20 testów, w tym 5 na **prawdziwym ELF-ie**
  (35 komend, zgodność z listą nazw, odrzucone placeholdery, aliasy nie
  stają się umiejętnościami) — pomijane, gdy `google_drive/SLPS_258.87`
  nie jest pobrany.
* `tools/extract_spirit_table.py` liczy oba źródła (tabela + blok),
  ma `--self-test` bez pliku gry; `tools/add_spirits_to_package.py` dokłada
  wiersze do dostarczonej paczki i oznacza duplikaty w `05`.
* paczka: **3 551 815 B**, SHA-256
  `fe45c2de7482a697fa7f6b8e5474d7c1cab1cd5e8a9e35c0559c356b83ecd44c`,
  md5 `fe8936329221bf70dd6e0e1edf576990`.
* Drive `SRWZ`: `plik_dla_tlumacza_v22.zip` — id
  `1kXio1yoR1mGc-POZnw392aA0EFRUaCcA`, 3 551 815 B, md5 zgodny z lokalnym:
  https://drive.google.com/file/d/1kXio1yoR1mGc-POZnw392aA0EFRUaCcA/view?usp=drivesdk
* To testy narzędziowe, nie PCSX2.

## 28. Q18–Q20 (2026-12-29): nazwy broni, części i map oraz połówki zdań w `05`

Trzy pytania tłumacza, wszystkie sprawdzone na plikach gry
(`compdata.bn` 144 990 B md5 `a91d94383ecbfed1e5ea8b5214c84474`, rekord
524 032 B; `SLPS_258.87`).

### 28.1 Q18 — nazwy broni i map: przepakowanie i realna szerokość

**Zapis.** Nazwy broni nie są osobną tabelą: siedzą w **tej samej puli
napisu COMPDATA**, co nazwy mechów (3 435 wpisów, 9 483 wskaźniki, 60
wskaźników-gierek na kroku tablicy) — czyli da się je przepakować dokładnie
tym samym narzędziem, co nazwy robotów w v19 (`tools/compdata_pool.py`,
ścieżka `apply_pl_robots.py`). Nazwy map mają **własny plik**
`MAP/MAPNAME.BIN`: 195 wpisów × 256 B, nazwa na początku rekordu — miejsca
jest tyle, że przepakowanie nie jest w ogóle potrzebne.

**Szerokość ekranu (pomiar na danych gry, nie z PCSX2).** Sama gra
wyświetla w kolumnie broni japońskie nazwy **krótkie do 16 znaków pełnej
szerokości** (`フル・ウェポン・コンビネーション`,
`シザーズ・ビームキャノン（連射）`, `インサニティ・インヴィテイション`),
czyli kolumna ma co najmniej 16 komórek pełnej szerokości = **32 kolumny
połówkowe**; panel szczegółów broni pokazuje nazwy **długie do 32 znaków JP**
(`２２５センチ２連装高エネルギー収束火線砲　ゴットフリートＭｋ７１`).
Mapy: najdłuższa nazwa JP w grze to 13 znaków (`レクイエム中継ステーション`).

**Liczby w pakiecie v23** (jedna na pole, identyczna w grupie):

| pole | limit | uzasadnienie |
|---|---|---|
| nazwa broni (`04_bronie.md`) | **20 znaków** | kolumna broni 16 znaków JP pełnej szerokości = 32 kolumny połówkowe; 20 mieści „Moonlight Butterfly” (18) i „Lód” (3) |
| nazwa części (`07_przedmioty.md`) | **12 znaków** | wąski wiersz listy części; nazwa JP tego pola sięga 20 znaków, więc dłuższe oryginały zachowują własny budżet bajtowy |
| nazwa mapy (`11_nazwy_map.md`) | **24 znaki** | rekord 256 B; pole nazwy jest szerokie |
| nazwa robota (`03_roboty.md`) | 23 znaki | bez zmian (v19) |

Nazwa japońska **szersza** niż limit pola zachowuje swój budżet bajtowy
(zawsze większy) — nic nie traci miejsca, które miało.

**Błąd, który to naprawia.** Nazwy broni 2849 `剣` i 3033 `爪` miały limit
**2 znaków**, bo limitem była długość japońskiego napisu w bajtach (2 B).
W praktyce zakazywało to jakiejkolwiek polskiej nazwy. Teraz oba mają 20.

**Czy zapas puli wystarczy.** Ciasne przepakowanie czystej puli JP daje
**8 848 B** wolnego (`pool.room()` na rekordzie 524 032 B). Najgorszy
przypadek przyrostu (unikalne nazwy, każda do swojego limitu):

| grupa | przyrost |
|---|---|
| roboty @23 | 3 201 B |
| bronie @20 | 2 635 B |
| części @12 | 2 856 B |
| **razem** | **8 692 B ≤ 8 848 B** |
| mapy @24 | 0 B (własny plik) |

Zapas to 156 B; każda dalsza zmiana limitu nazw musi się w nim zmieścić
(test `test_worst_case_growth_fits_the_pool_headroom` pilnuje sumy).

### 28.2 Q19 — części i „etykiety pilotów 195–844”

Grupa `[Przedmiot]` w `07_przedmioty.md` to **nie tylko części**: 1 189
elementów = **847 prawdziwych części**, **318 nazw pilotów** (dokładnie te
same napisy, co w `00_postacie.md`; numery 203–882) i **24 warianty
z końcówką `Ｓテキ`** (`コウジＳテキ`, `サヤカ`-sąsiedztwo, numery 199–632).
Wszystkie trzy rodzaje to nazwy **widoczne w grze** (lista części, listy
pilotów, ekran statusu), więc wszystkie dostają ten sam limit nazwy (12).
Nagłówek pliku mówi to wprost, żeby tłumacz nie zgadywał, czy `サヤカ` to
część.

### 28.3 Q20 — połówki zdań w `05_umiejetnosci.md` dostały z powrotem budżet bajtowy

Stary test kształtu (element `[Umiejętność]`, następny `[Opis umiejętności]`
i zgodna linia `umiejętność:`) uznawał za nazwę **51** elementów; żaden z
nich nie jest nazwą umiejętności z tabeli gry — to pierwsze połówki zdań
opisu (`自機のＥＮを全回復`, `パイロットの精神状態を数値化したもので、`).
Tłumacz wypisał 46; błąd dotyczył też **69, 237, 239, 241, 243** (nic
z listy tłumacza nie brakowało).

Nowa reguła: element jest nazwą tylko wtedy, gdy jego tekst **jest
prawdziwą nazwą umiejętności** z `build/spirit_table.json` (36 nazw) —
`is_split_name()` czyta ten plik, a nie kształt. Wszystkie 51 elementów ma
z powrotem budżet bajtowy: od **16 do 56 znaków** (np. `05#5` = 18,
`05#121` = 56 — dokładnie liczby z v17, o które prosił tłumacz).

### 28.4 Weryfikacja i dostawa v23

* testy: **87/87 OK** (1 pominięty: brak lokalnego `compdata.bn` w tym
  przebiegu — plik pobrany, test realnego ELF-a chodzi); nowy
  `tests/test_q20_limits.py` (10 testów: brak płaskiego limitu w `05`,
  liczby 18/56, reguła nazw z tabeli, limity 20/12/24, `剣`/`爪`, mieszana
  grupa części, suma przyrostu puli).
* paczka: **3 552 456 B**, SHA-256
  `bf201890fff2c61a6ac32477665c90d5b10a838edb54a9a34f2a1fb3d3dce098`,
  md5 `31d137890f875f11ada6899a34fc3517`; `widoki.zip` 981 752 B SHA-256
  `98e158e42b6fd2e099d82b44515368b9b3f178551072b5a17fdb40b2f437c7a7`;
  `sceny.zip` bez zmian (2 562 823 B, `03625e7a…`); pola `PL:`
  **68 220 + 29 565 = 97 785** (bez zmian — poprawka dotyczy limitów).
* Drive `SRWZ`: `plik_dla_tlumacza_v23.zip` — id
  `16lHSXtBx7Mgu4IPMY4g0UMm3Z7Uab9iE`, 3 552 456 B, md5
  `31d137890f875f11ada6899a34fc3517` (zgodny z lokalnym):
  https://drive.google.com/file/d/16lHSXtBx7Mgu4IPMY4g0UMm3Z7Uab9iE/view?usp=drivesdk
* To testy narzędziowe, nie PCSX2: szerokości pól broni/części/map są
  odczytane z najdłuższych napisów, które gra sama rysuje w tych polach,
  a nie z zrzutu ekranu.

## 29. Q21 (2026-12-29): podział cytatów bitewnych na linie — 42 kolumny

Pytanie tłumacza: czy wstawiać `\n` między słowami, gdy linia przekracza
42 kolumny, i czy 42 to właściwa granica dla polskiej czcionki. Sprawdzone
na paczce v24 (`02_cytaty_bitewne.md`, 24 035 unikalnych cytatów, z tego
**23 703** z `srvc.bin` z limitem dokładnym co do bajta).

### 29.1 Ile kolumn ma linia w grze

- **42 kolumny to liczba z danych gry, nie z sufitu.** Sama gra łamie linie
  tak, że mieszczą się w 42 kolumnach: z 23 703 cytatów `srvc.bin`
  **23 699** ma wszystkie linie ≤ 42 kolumny. Cztery japońskie oryginały
  przekraczają — i wszystkie cztery to cytaty **jednolinijkowe**
  (44, 44, 48, 51 kolumn; m.in. `「ガイゾック…！ その存在を許すわけには
  いかない！」`) — czyli przeoczenia autorów JP, a nie szersze pole.
  Distribucja: mediana 28 kolumn, p95 40, max 51.
- Liczba 42 zgadza się z notatką renderera upstreamu
  (`vendor/retro-trans/docs/CUSTOM_FONT.md`: `+0xc=+0xe=12` (COLS=42),
  12 px na kolumnę) — 42 kolumny × 12 px = 504 px szerokości pola.
- **Polski znak = 1 kolumna** (czcionka projektu 12 px, w połowie
  szerokości), więc limit 42 znaki na linię to dokładnie szerokość pola.

### 29.2 Ile linii mieści się na ekranie

Japońskie cytaty `srvc.bin` mają: **1 linię** (16 219), **2 linie** (7 481)
albo **3 linie** (3). Trzy linie są więc udowodnione przez samą grę;
czterech linii w danych nie ma i nie każemy ich robić.

### 29.3 Budżet bajtowy a szerokość — dlaczego się nie kłócą

Znak japoński to 2 B = 24 px, polski 1 B = 12 px, więc **budżet bajtowy
jest jednocześnie budżetem szerokości**: tekst polski mieszczący się w
`limit:` nigdy nie jest szerszy niż oryginał JP. Sprawdzone na wszystkich
23 703 cytatach: **23 682** ma `limit × 12 px ≤ szerokość JP`; 21 różni
się o dokładnie 12 px (jedna kolumna — zaokrąglenie przy odejmowaniu
4 bajtów na nawiasy). `\n` liczy się jako **1 znak** z limitu.

### 29.4 Co jest w paczce

- Nagłówek `02_cytaty_bitewne.md` ma akapit „Podział linii:” z regułą:
  `\n` = wymuszony koniec linii (1 znak limitu), łamanie tylko na granicy
  słów, linia ≤ **42 znaki**, **maksymalnie 3 linie**, budżet z `limit:`
  obejmuje cały cytat, nawiasy `「」` dokłada narzędzie.
- Ten sam akapit jest w `README.md` paczki (pkt 3, cytaty bitewne).
- Testy: `tests/test_q21_quotes.py` (4 testy: akapit w nagłówku, pomiar
  42 kolumn — 4 wyjątki 44/44/48/51, liczby linii 16 219/7 481/3, budżet
  ≤ szerokość JP z 21 wyjątkami). Razem **91/91 OK** (1 pominięty).
- Paczka v24: **3 553 253 B**, SHA-256
  `47718b6af8864c1cd1feb0b21cf78c133fb15b322d0cffb2cf1dc75e8d501eb0`,
  md5 `83dc6617fb25fde489f8ceb15d0f3ffc`; `widoki.zip` 982 236 B
  `955ddff9ef74dd0a60d1241bfa76c8a3fb3697b7dd45aafec04f6d49a07c1a4e`;
  `sceny.zip` bez zmian; pola `PL:` **97 785** bez zmian (poprawka jest
  wyłącznie opisowa: nagłówek + README).
- Drive `SRWZ`: `plik_dla_tlumacza_v24.zip` — id
  `1B_JW5F8F8_MuuUW9JwecMGTQcimGPCCh`, 3 553 253 B, md5
  `83dc6617fb25fde489f8ceb15d0f3ffc` (zgodny z lokalnym):
  https://drive.google.com/file/d/1B_JW5F8F8_MuuUW9JwecMGTQcimGPCCh/view?usp=drivesdk
- To pomiar na danych gry i testy narzędziowe, nie PCSX2.

## 30. Synchronizacja dokumentacji README (2026-12-29)

Po scaleniu raportów o czcionce i pipeline’u HD zsynchronizowano instrukcję
`build/plik_dla_tlumacza/README.md` z aktualnym stanem: potwierdzenie czcionki
dotyczy ścieżki dialogowej, a widoki mają częściowy importer, nie całkowity
brak narzędzia. `tools/build_translator_package.py` został zaktualizowany, więc
kolejny build nie przywróci dawnych zdań. Przepakowano wyłącznie README w
istniejącej paczce; `sceny.zip` i `widoki.zip` pozostały bajtowo identyczne, a
liczba pól `PL:` nadal wynosi **97 785**.

- Lokalna paczka dokumentacyjna v24: **3 553 549 B**, SHA-256
  `0f7177c1fb59090174935eb484d567fc44e212eacc77c4eabfa49b33d076dd0b`,
  md5 `6bf09f2ffac900971faae08de1505bdc`.
- `sceny.zip`: 2 562 823 B, SHA-256
  `03625e7aaf021ff03db56dc5cbc3e2f3ff06bbdced61723884456267d3361359`;
  `widoki.zip`: 982 236 B, SHA-256
  `955ddff9ef74dd0a60d1241bfa76c8a3fb3697b7dd45aafec04f6d49a07c1a4e`.
- Oryginalne wgranie v24 na Drive (`1B_JW5F8F8_MuuUW9JwecMGTQcimGPCCh`,
  3 553 253 B, md5 `83dc6617fb25fde489f8ceb15d0f3ffc`) pozostaje receipt z §29.
  **Nie wykonano ponownego wgrania po tej synchronizacji dokumentacji**; jeśli
  paczka ma trafić do tłumacza, należy jawnie wydać nowy artefakt i zapisać jego
  identyfikator.
- To wyłącznie synchronizacja dokumentacji i testy narzędziowe, nie test
  PCSX2 ani nowa walidacja tłumaczenia.

## 31. Kompletny zidentyfikowany prolog z `MtV_ProS.BIN` — pakiet v25 (2026-12-29)

Naprawiono pominięcie narracji prologu w pakiecie dla tłumacza. Źródłem jest
`MtV_ProS.BIN` z Drive, id `1GPwalTnBR8bJ-TpTFeQMT1UwEMG4k1UF`, 9 056 B, SHA-256
`47999cb2994d9775a68ecca49ebe3e5f73c0118b92168a6ba577f836886e1b5a`.
Plik zawiera 14 rekordów BanLZ. Ekstraktor czyta wszystkie 28 pól `rawt`:
`rawt` + 4-bajtowa długość little-endian + payload CP932. Pola znajdują się w
rekordach 1–12; rekordy 13–14 nie zawierają `rawt`. Kontynuacje zdań w tym
samym rekordzie są łączone bez zmiany kolejności i tekstu JP, co daje **19
elementów narracji**. Każdy element ma osobne pola `JP:` i `PL:`.

Nowy członek `widoki.zip/00_narracje_prologu.md` ma 13 411 B i 19 par JP/PL.
Finalny pakiet v25 został złożony z bajtowo zachowanych członków v24 oraz tego
nowego pliku; diagnostyczna pełna przebudowa, która zmieniała inne widoki, nie
została użyta jako finalny artefakt. `sceny.zip` jest bajtowo identyczny z v24.
Wszystkie 12 dotychczasowych członków `widoki.zip` również zachowuje identyczne
bajty; dodano wyłącznie `00_narracje_prologu.md`.

- Pola `PL:` w finalnym pakiecie: **68 220 (sceny) + 29 584 (widoki) = 97 804**.
- `plik_dla_tlumacza.zip`: **3 558 730 B**, SHA-256
  `3be4b3a36de7ead4b6783a0cbcbe3d55a3f0abfb8ca8310bb3d911ec116d7e20`,
  md5 `0bde22f26cc0c7d05f17648e2acbb740`.
- `widoki.zip`: **987 276 B**, SHA-256
  `9b2ed10abd52da065d84bb7d1b4af684e1a0bab70f55733243c6676f11171e8d`.
- `sceny.zip`: **2 562 823 B**, SHA-256
  `03625e7aaf021ff03db56dc5cbc3e2f3ff06bbdced61723884456267d3361359`.
- Drive `SRWZ`: `plik_dla_tlumacza_v25.zip`, id
  `1hWS9OnGB3-IjFhNw324dKwYbTG-n7jzZ`; pobrany plik jest bajtowo identyczny z
  lokalnym, a CRC wszystkich archiwów przeszedł.

Testy: rzeczywiste `MtV_ProS.BIN` → 28 pól → 19 elementów → identyczny plik w
ZIP; pełny `unittest discover`: **161 testów OK, 1 pominięty**. To pomiar i
testy narzędziowe. Nie zaimplementowano jeszcze importera zapisu dla
`MtV_ProS.BIN`, nie wykonano testu PCSX2 dla nowej narracji ani nie twierdzimy,
że zdekodowano kompletność całego ISO.
