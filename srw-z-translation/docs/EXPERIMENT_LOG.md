# SRW Z (PL) — dziennik eksperymentów

Każdy test zapisujemy z dokładnymi liczbami/hashami i etykietą:
**potwierdzone** / **hipoteza** / **nieznane**. Twierdzeń o działaniu w
emulatorze nie stawiamy bez dowodów od właściciela (PCSX2).

## 2026-10-24 — rozpoznanie, decyzje właściciela, import vendora (faza 0)

**Potwierdzone (metadane Drive, bez pobierania zawartości plików gry):**

- Drzewo właściciela: Drive `SRW/SRWZ/rozpakowane ISO` (folder
  `1ujHDKXOlj_OtgY-A9i53JhS7Fuw14D1g` w `SRWZ`
  `1HnENcLdKxc_2j3k5CBewUhyvYrXFhKl0`), 16 wpisów top-level. Edycja
  **SLPS-25887**: `SLPS_258.87` 3 471 624 B (`1p4ek8vUsC5ukrHWeZSopO6ehhWEo1q4y`),
  `SYSTEM.CNF` 57 B, `vmap.dat` 3072 B, `IOPRP310.IMG` 278 353 B + 12
  katalogów danych.
- `DATA/` (13 plików): `stage.bin` **3 910 128 B**
  (`1dG_w3QBS3AEE_HJaolVV0HjskpaJYRDd`) — dokładnie rozmiar extentu z
  narzędzi upstream (LBA 1651029 × 2048, SIZE 3 910 128); `HSFC.BIN`
  250 112 B; `compdata.bn` 144 990 B; pozostałe (m.in. `vt1.bin`
  127 500 736 B) poza zakresem fazy 1.
- Wyszukiwanie Drive po `.iso/.chd/SLPS_258`: brak obrazu płyty (tylko
  folder `rozpakowane ISO` i `SLPS_258.87`) — zgodnie z decyzją modelową
  poniżej obraz **nie jest potrzebny**.

**Potwierdzone (audyt upstream, klon `--depth 1`, commit
`fed4c8b910028e964c5c6de87b2d58b3b92628b9`, licencja MIT):**

- Domknięcie zależności rdzenia pipeline'u skryptu = 7 plików /
  66 772 B (`extract_script`, `apply_script`, `verify_pointers`,
  `scan_visible_defects`, `build_compare` → `banlz`, `rewrap_dialogue`;
  poza tym tylko stdlib). Wszystkie 7 przechodzi `ast.parse`.
- Adresowanie: `rewrap_dialogue.py` — `LBA, SIZE, SECTOR = 1651029,
  3910128, 2048`; `apply_script.py` nadpisuje extent **w miejscu, ten sam
  rozmiar**. `docs/TECHNICAL.md` nazywa extent `DATA_STAGE.BIN`
  (banlz) — zgodne z `stage.bin` właściciela co do rozmiaru.
- Skan ścieżek osobistych (`C:\Users\…` itd.) po `tools/`+`docs/`:
  trafienia tylko w 3 narzędziach spoza rdzenia (`build_texture_pack.py`,
  `gen_intro_cards.py`, `zkn_deepseek.py`) — wyłączone z importu. Zbiór
  zaimportowany: **brak trafień**.
- Zaimportowano do `vendor/retro-trans/`: 19 plików / 180 088 B
  (7 narzędzi + 9 dokumentów + `LICENSE` + `TRANSLATING.md` +
  `UPSTREAM_README.md`), bez modyfikacji. Nie importowano `analysis/`
  (~26 MB) ani pozostałych ~269 narzędzi i 6 skryptów `.ps1`.

**Decyzje właściciela (2026-10-24, zapisane też w `../README.md`):**

1. Model pracy jak w SRW OE: ISO (~3,7 GB) zostaje lokalnie u
   właściciela; sandbox pracuje na rozpakowanych plikach z Drive;
   dostarczany `PATCH.bat` patchuje ISO u właściciela. Zastępuje
   wcześniejszy tego dnia pomysł wgrywania ISO na Drive.
2. Pliki tłumacza: oryginał JP + kolumna referencyjna EN (retro-trans)
   + nasz glosariusz terminologii z SRW OE; tekst PL świeży z japońskiego.
3. Najpierw dowód techniczny (round-trip ekstrakcji + prototyp polskiej
   czcionki), potem pliki tłumacza.
4. Ambicja czcionki (remap pełnoszeroki vs half-width/VWF): decyzja po
   prototypie.

**Hipoteza (plan fazy 1, jeszcze niewykonane):** rzadki (sparse) obraz
wirtualny z `stage.bin` pod offsetem 1651029 × 2048 pozwoli uruchomić
niemodyfikowane narzędzia vendora w sandboxie i udowodnić round-trip
bez ISO; zgodność bajtów rozpakowanego `stage.bin` z extentem w ISO
udowodni dopiero test no-op bata u właściciela.

**Nieznane:** hashe plików gry (żaden nie został jeszcze pobrany),
limity tekstu poza skryptem głównym, źródło glifów PL, ustawienia PCSX2
właściciela. Brak jakichkolwiek wyników runtime.

## 2026-10-24 — inwentarz powierzchni tekstowych (dokumentacja vendora) + PCSX2 właściciela

Pytanie właściciela: czy wszystkie teksty są w `stage.bin`? Odpowiedź:
**nie** — jak w SRW OE tekst jest rozproszony po kilku plikach.
Szczegóły: `docs/TEXT_SURFACES.md`.

**Potwierdzone (dokumentacja upstream w vendorze — `FINDINGS.md`,
`TECHNICAL.md` — zgodne z rozmiarami plików `DATA/` właściciela tam,
gdzie je znamy):**

- `DATA/stage.bin` = tylko scenariusz główny: 205 rekordów banlz
  (jeden scenariusz = jeden rekord, ~400–1450 wierszy; wiersz =
  zablokowana linia mówcy + treść, ramka maks. 3 linie × 34 kolumny;
  offsety stringów inline w bytecode scenariusza).
- `DATA/HSFC.BIN` (właściciel: 250 112 B) = streszczenia etapów,
  4 rekordy banlz.
- `btl/SRVC.BIN` (+ `.SEG`) = dialogi/kwestie bitewne (~1,08 mln
  znaków; wg README upstream 19 213 linii bitewnych), **bez kompresji**,
  indeksowane `.SEG`; regiony upstream 3 313 040 B + 1 416 B — rozmiary
  u właściciela jeszcze niezmierzone.
- `DATA/compdata.bn` (właściciel: 144 990 B skompresowane) = jeden
  rekord banlz → 524 032 B pod RAM `0x006D6800`: nazwy/tytuły/biogramy
  (jednostki, piloci), teksty broni/przedmiotów/zdolności, 55 opisów
  zdolności/skilli, tytuły odcinków/scenariuszy, etykiety wyboru trasy,
  UI statystyk/wyszukiwarki/bonusów; pula stringów ~3 433 wpisów na
  absolutnych wskaźnikach RAM (nie da się wydłużać w miejscu, da się
  przepakować pulę); kodowanie „menu" (ASCII `0x2E–0x3D` = kody
  sterujące). Narzędzia puli/COMPDATA **nie** są jeszcze w vendorze.
- `SLPS_258.87` (ELF, 3 471 624 B) = część UI: skille, tytuły serii,
  komunikaty systemowe (SJIS w ELF) + miejsce patcha renderera/czcionki.
  Dokładny podział UI ELF vs COMPDATA — do ustalenia.
- `MAP/MAPNAME.BIN` = 195 nazw map, SJIS, stały krok 256 B (= 49 920 B);
  rozmiar u właściciela niezmierzony. `DATA/MtVZkn*.bin`
  (29 936 / 293 696 / 185 600 B) = archiwa encyklopedii (grupa TEXT
  upstream); `DATA/MtV_ProS.BIN` 9 056 B — zawartość TBD. Teksty
  malowane w teksturach = osobna powierzchnia (poza zakresem do fazy 2+).

**Fakt od właściciela:** emulator testowy to **PCSX2 v2.9.144**
(Windows x64 Qt, `pcsx2-v2.9.144-windows-x64-Qt.7z` z GitHub Releases) —
pobrany 2026-10-24. Ustawień jeszcze nie znamy.

Żaden plik gry nie został w tym kroku pobrany ani przetworzony; brak
wyników runtime. Weryfikacja każdej powierzchni na kopii właściciela =
faza 1 (STAGE) i faza 2 (reszta).

## 2026-10-24 — czcionka najpierw (decyzja), wejścia lokalne, dowód STAGE w sandboxie, landmarki renderera

**Decyzja właściciela:** zaczynamy od czcionek, ambitnie — polskie znaki
tej samej (półszerokiej) szerokości co angielskie, budowane na korpusach
liter łacińskich z ogonkami; bez półśrodków (pełnoszeroki remap nie jest
docelową drogą). Projekt: `docs/FONT_RESEARCH.md`.

**Potwierdzone (pobranie plików właściciela z Drive do ignorowanego
`local/inputs/`; checkout sandboxa najpierw zresynchronizowano do
`origin/arena/7bb0f98d-mtgcrawler` = `e50e502`):**

- `SLPS_258.87` (Drive `1p4ek8vUsC5ukrHWeZSopO6ehhWEo1q4y`): 3 471 624 B,
  SHA-256 `6c4c81c4e5aa3db1f52d70b8183ce11c01fc6b265ae4d53fa4d6a657c5019b50`.
- `stage.bin` (Drive `1dG_w3QBS3AEE_HJaolVV0HjskpaJYRDd`): 3 910 128 B,
  SHA-256 `9c56d42f96df7b409ccf468b24412322ed627b9cbbd656864818a404d89240dc`.
  Oba pliki pokryte `.gitignore` (`git check-ignore` OK), poza repo.

**Potwierdzone (sandbox, rzadki obraz wirtualny: `stage.bin` pod
offsetem 1651029×2048 = 3 381 307 392; narzędzia vendora uruchamiane z
kopii w `local/work/tools_run/`, niemodyfikowane):**

- `extract_script.py`: **119 837 wierszy** (95 627 z japońskim, 24 210
  tylko łacińskich), JSON 15 778 893 B w `local/`; ~3,7 s.
- `apply_script.py --write` niezmienionego JSON na kopii obrazu:
  119 837 unchanged / 0 to write / 0 REJECTED; extent po apply
  **bajt-identyczny** (ta sama SHA-256). Uwaga: to dowód no-op;
  test zapisu *zmienionego* wiersza należy do prototypu P2.
- `verify_pointers.py` (obraz dziewiczy): 205 rekordów, 131 976
  wskaźników, 121 382 (91,97%) trafia na początek stringa; najsłabsze
  rec61 82,1%, rec20 82,2%, rec88 82,8% — linia bazowa pod porównania.

**Potwierdzone (ELF właściciela vs `RENDERER.md`):** mapowanie PT_LOAD
`vaddr 0x100000 ↔ plik 0x1A80` (readelf); 5/5 słów kontrolnych zgodnych:
`0x22137C=0x28410080`, `0x13A390=0x92820000`, `0x13A608=0x00441025`,
`0x13A6C0=0x3401827A`, `0x13A6F8=0x340182F2`; tablica banków `0x433E30`
= `13A7D8 13A7F8 13A818 13A838 13A898 13A898 13A858 13A878`.

**Potwierdzone (inwentaryzacja znaków w wyekstrahowanym skrypcie JP,
2 448 170 znaków):** `$` = prefiks placeholderów (6 396×: `$n` 4 398,
`$c` 912, `$Y` 738, `$v` 115, `$F` 72…) — **nie do ruszenia**; pełno-
szerokie `％` 35× i `＆` 10× to prawdziwy tekst. Banki SJIS `0x84`,
`0x85`, `0x86`: **0 wystąpień** (histogram: 0x81: 422 471, 0x82:
925 119, 0x83: 407 596, 0x87: 79, 0x88: 13 121) — prywatne kody
upstream `0x8540..0x85C9` niczego nie nadpisują, a za nimi jest 54
wolnych kodów do `0x85FF` i całe banki dalej. Wniosek: **nie trzeba
przerabiać drukowalnych „specjali"** — polskie znaki dostaną własne
prywatne kody i stemple komórek jak angielskie.

**Audyt narzędzi fontowych upstream (ten sam pinned commit):**
`patch_hwfont.py` 21 887 B (stdlib), `patch_renderer.py` 19 463 B
(stdlib), `patch.py` 3 908 B (→ `patch_hwfont`); `ast.parse` OK ×3,
ścieżki osobiste: brak. Zaimportowane jako batch 2 do vendora (razem
22 pliki / 225 346 B). Mechanizm v2: stemplowanie 12-px liter w komórki
czcionki głównej w RAM (komórka 24×24 4bpp, 288 B; `HW_MAP` ASCII →
`0x8540..`, 69 artów regular + bold = 138 kodów). Sprzeczność w docs
(`CUSTOM_FONT.md`: dostawa pełnoszeroka vs CHANGELOG 0.9.57+: poprawki
half-width w buildach) rozstrzygnie test P3 u właściciela.

Brak wyników runtime; żaden plik w `local/` nie jest dystrybuowany.

## 2026-10-24 — P1/P2: atlas PL, ELF baseline i PL, próbka dialogu; P3: kit testowy

**Potwierdzone (sandbox; szczegóły `docs/FONT_RESEARCH.md`):**

- `tools/gen_pl_atlas.py` (DejaVu Sans, em 20, linia bazowa w rzędzie
  20 komórki 12×24, supersampling 4×, 4 poziomy alfa): atlas 87 glifów
  × 72 B = 6 264 B, SHA-256 `38ec24bd…44202` (wycinek 69: `17d68def…a4add`).
  Tusz PL: wielkie z kreską rzędy 1..20; ogonkowe (Ą Ę ą ę) do rzędu 23 —
  bez przycięć. Waga kroju raczej ciężka; descensory blisko dołu komórki
  (strojenie po screenach P3).
- Problem miejsca rozwiązany bez ruszania vendora: cave 6 320 B przy
  `0x78A070` to plikowe bajty `0x34D770..` (tablica sekcji ELF,
  `e_shoff=0x34D770`, 215×40 B do EOF — loader jej nie używa); sterta
  przesunięta na `0x78CD00` (luka 12 288 B). Nasz `tools/patch_hwfont_pl.py`
  (fork-przez-import vendora) rozszerza PT_LOAD do 8 192 B (koniec pliku
  `0x34F770` ≤ EOF `0x34F908`; koniec vaddr `0x78C070` < `0x78CD00`),
  NART 69→87, NGLYPH 138→174, wpisy tabeli setText dla 18 zarezerwowanych
  bajtów ASCII (`@ # & * + < = > [ \ ] ^ _ \` { | } ~`; `$` nigdy) →
  kody PL `0x8585..0x8596` (bold +87).
- P1 (niemodyfikowany vendor na ELF właściciela): rozmiar bez zmian,
  e_phnum 209→210, **3 847 B** różnic tylko w: nagłówki PT/argumenty
  sterty (`0x1001D9`, `0x3F3FB5`), miejsca hooków (`0x13A7A0`,
  `0x13AB68..`, `0x13B304`, setText `0x20C9B0`), region cave od
  `0x34D770`. `elf_r` SHA-256 `8878af89…ca97`, `elf_p1` `fd54e556…9194`.
- ELF PL vs P1: tylko **879 B** dalej (pola PT_LOAD, stałe w hookach,
  wpisy tabeli, ogon atlasu PL `0x34F018..0x34F524`); vs oryginał
  4 680 B; SHA-256 `7bfc9a20…b7ba`. Rozmiar pliku niezmieniony.
- P2 próbka: wiersz idx 632 (rec 0, off 129008, slot 112 B), mówca
  ヘンケン zachowany; treść = zakodowane bajtami zapasowymi
  „Zażółć gęślą jaźń! / ĄĆĘŁŃÓŚŹŻ ąćęłńóśźż” (105→51 B). Apply:
  1 zapisany / 0 odrzuconych; ponowna ekstrakcja = tekst zamierzony
  co do znaku; `verify_pointers` 121 383/131 977 (91,97%). Diff extentu
  54 538 B w jednym zakresie `0xD..0xD85F` (rekompresja rekordu);
  stage po próbce SHA-256 `c1ca930e…cc63`.
- P3 kit (`tools/build_test_kit.py`, `kit/`): zip 14 plików, 43 748 B,
  SHA-256 `7040ca98…38a4`; test end-to-end w sandboxie na łączonym
  obrazie wirtualnym (ELF@455 + STAGE@1651029, tryb `--no-copy`):
  hashe extentów po patchu = referencje co do bajta (`7bfc9a20…`,
  `c1ca930e…`), ~93 s. Wgrany na Drive `SRWZ`:
  `srwz-pl-font-test-p3.zip` (`1PMiZXRKJWvL9z0ETRGq-3lpENPvhJRAN`,
  43 748 B). Patcher przerywa przy niezgodnych hashach źródła i pisze
  wyłącznie kopię `*_PLTEST`.

**Oczekuje na właściciela:** przebieg bata na prawdziwym ISO + screeny
PCSX2 (okno dialogu z pangramem, menu) + `srwz_patch_log.txt`. Nadal
**brak twierdzeń runtime** — ghost/zawijanie/czytelność ogonków oceni
dopiero dowód z emulatora (P4: strojenie i zamrożenie kodów).

## 2026-10-24 — projekt ZAWIESZONY (decyzja właściciela)

Właściciel zawiesza projekt SRW Z do odwołania („może kiedyś go
wznowimy”); zespół wraca do SRW OE. Stan zaparkowania: wszystko
scommitowane i wypchnięte (przez `e6ac62b`), kit testowy na Drive,
test właściciela niewykonany, brak nierozliczonych zmian lokalnych —
artefakty sandboxa (`local/`: wejścia z hashami, obrazy wirtualne, dist)
są jednorazowe i odtwarzalne z Drive + repo wg `docs/STATUS.md`
(sekcja wznowienia) i `docs/FONT_RESEARCH.md`. Nie kontynuować prac nad
SRW Z bez nowej decyzji właściciela.

## 2026-12-24 — wznowienie na potrzeby HD tekstur (receipt, bez twierdzeń runtime)

Decyzja właściciela: wznowić SRW Z wyłącznie w zakresie tekstur (mod 4K
dla PCSX2 2.9.144). Zasady: ISO nie pobierane, pliki tylko z Dysku do
`local/inputs/data/`.

Pobrane z Drive (folder SRWZ/rozpakowane ISO, SHA-256 policzony lokalnie):

| plik | id Drive | bajty | SHA-256 | kontener |
|---|---|---|---|---|
| jtim.bin | 1WYGY8BpKCOhmp-dKmDePA_9jlmlTcrfg | 7 539 728 | c02f0b01a20024243c6fce96ffaa423feba7239dacf19309583ee97ac2c24b56 | TIM2 (24 bloki) |
| KvMData.bin | 19-AaPGhtAM6enhruDdufqC42aelg9TIW | 3 335 408 | cd469075dd56c5fe1ba0c03ad4b5878b1684e7b0d22a7129c1b71cb14087f9a8 | TIM2 (20) |
| NisVData.bin | 1fDB5UVbfEoSDY83FY1P3bzJICltswNOh | 555 056 | 63afc46aeb19b41cf7332c7c298ab8bb1c7089f306d4eb4e77bce72e8dbece9c | TIM2 (3) |
| MtV_ProP.BIN | 1QsJfoimgokg1bWLX8pvY6dmNPM-raL5H | 2 232 448 | 3bb30842097353b75da9d4a89bddef1392336d5cf325644aa2059d3fd6ce9ed3 | TIM2 (23 trafienia, nieparsowane) |
| op0.bin | 1PiKXjPqPBmIHmn4W7ZsD7tS9WfV_H1fJ | 266 224 | 27f5a051ef406385f826764455b9bbedcdd999b87233c2ee21843898b29fc970 | TIM2 (1) |

Ustalenia:
- Nagłówek TIM2 (wersja 4) potwierdzony w 5 z 5 plików; nagłówki
  picture (48 B) i CLUT parsują się poprawnie dla jtim.bin, KvMData.bin,
  op0.bin.
- Tekstury 24-bit i 32-bit dekodują się poprawnie (podgląd: logo tytułowe,
  tła ulic). Tekstury indeksowane 4/8-bit dają zniekształcony obraz:
  brak jeszcze obsługi swizzle palety PS2 / kolejności nibbli. Do zrobienia.
- Nazewnictwo podmian w PCSX2 (`GSTextureReplacements.cpp`): plik
  `<TEX0Hash>[-<CLUTHash>]-<bits>.png` w `textures/<serial>/replacements/`.
  Hash = XXH3-64 liczony po blokach danych w pamięci GS (`GSTextureCache.cpp`,
  `HashTextureLevel`), nie po pliku TIM2. Zrzut z PCSX2 nie jest potrzebny do
  dekodowania, ale podmiana wymaga poprawnej nazwy z hashem GS. Wymaga to
  osobnego etapu (odtworzenie adresowania GS + XXH3 w Pythonie).
- Pliki PNG podglądu są w `local/work/` (poza repo), nie commitowane.

Następny krok: dekodowanie indeksowane (PSMT8/PSMT4 + swizzle palety) i
decyzja, czy podmiana ma iść przez hash GS, czy przez dump z emulatora.
Brak twierdzeń runtime; wymagany dowód od właściciela (zrzut z gry).

## 2026-12-27 — wznowienie: dekodowanie TIM2, hashe GS i dopasowanie treści (wyniki i unieważnienia)

Pliki pobrane z Dysku (folder SRWZ); SHA-256 policzone lokalnie; nie są w repo (`local/`):
- `twp.bin` złożony z `twp.bin.part1`–`part5` (4 × 84 910 986 B + 84 910 984 B = 424 554 928 B), SHA-256 `3a602fdc…`.
- `dumps.zip` (1 846 326 B, SHA-256 `9b3a6a8d…`): 37 PNG RGBA (256², 512×256, 512², 1024×512), nazwy zgodne z `lista_dump.txt` (1759 B, SHA-256 `5070efa4…`).
- `1ac866a6f07aa832-f19592c3c61ef60f-00006253.zip` (2 405 612 B, SHA-256 `c4e05f4c…`): jeden PNG 2048×1024 RGBA (SHA-256 `2f8eca4f…`), 349 132 kolorów, alfa do 157. To przerobiona wersja koreańska (prawdopodobnie 4× 512×256), nie surowy zrzut z palety.

Ustalenia:
1. Z 37 nazw zrzutu tylko jedna (`348abb38caf4d4b0-d39dce73c5a902d4-00006693`) jest w `lista.txt`/`keys.json`. Zrzut nie pokrywa się z listą koreańską.
2. Dekompresja `banlz` (vendor, bez edycji) działa sekwencyjnie dla tbg, trb, tci, tici, twp, mapmodel, stage, tba, MtVZknPt.
3. Typy tekstur w archiwach: 8-bit (typ 5): 512×256 — 4450, 512×512 — 340, 256×256 — 217; 4-bit (typ 4): 512×256 — 3808, 512×512 — 153. Brak tekstur 16/32-bit o rozmiarach z zrzutu.
4. Błędy dekodera wykryte w tej sesji:
   - offset: w TIM2 dane obrazu są przed paletą (nagłówek 48 B, potem obraz, potem CLUT 1024 B). Wcześniejsze skrypty liczyły CLUT przed obrazem.
   - odczyt palety jako `u4` z `reshape(-1,4)` mieszał kolory (poprawione w `pixscore*.py`, `fourbit.py`, `diag.py`).
   - strona PSMT8 to 128×64 (8192 B), nie 64×32.
   - po poprawkach obraz nadal jest zniekształcony (wariant liniowy i `gsdec.unswizzle8`). Przyczyna nieustalona: kolejność wpisów palety (swizzle CLUT) albo inny układ danych.
5. UNIEWAŻNIONE wcześniejsze wyniki: „0 trafień” dla hashy XXH3 po blokach GS (`hash_match.py`, `hash_test.py`, `full_match.py`, `dump_match.py`) oraz dla dopasowania treści (`content_match.py`, `pixscore*.py`, `fourbit.py`, `findref.py`). Wszystkie opierają się na błędnym offsecie i/lub odczycie palety. Nie dowodzą braku tekstur w plikach ani błędu metody hashowania.
6. Dopasowanie do wzorca `1ac866a6…` (4× w dół do 512×256, średnia różnica kolorów 0–255): najlepszy kandydat ok. 40 (`trb.bin` rekord 78, offset 0x103b0). Brak dopasowania przy obecnym dekoderze.
7. Brak pozytywnej kontroli: dekoder nie jest jeszcze zweryfikowany.

Następny krok: poprawny dekoder (kolejność palety, swizzle, nibble) zweryfikowany na jednej teksturze, wzorcem zrzut PNG albo `1ac866a6…` po przeskalowaniu. Dopiero potem hashe GS i eksport. Dane i zrzuty nie trafiają do repo.

Skrypty eksperymentalne: `srw-z-translation/tools/experiments/` (bez danych gry; ścieżki do `local/` są zapisane w kodzie).

## 2026-12-27: Extract ALL TIM2 textures from game files + 4K upscaling (LOCAL scripts)

### Strategia zmiany (korekta użytkownika)
Zamiast przesyłać gotowy pakiet tekstur 4K na Drive (rzeczywisty pakiet ~15 GB, niemożliwy do przesłania), dostarczamy **skrypt, który wyodrębnia i upscale'uje tekstury lokalnie na komputerze użytkownika**. Podstawowy błąd poprzedniego pipeline'u: dopasowywano tekstury po kryterium `(w, h, clut_cnt)`, co dobierało puste/błędne bloki TIM2.

### Skrypt: `tools/extract_upscale_all.py`
- Przeszuka **wszystkich 15 plików gry** w `local/inputs/data/` podczas `b'TIM2'` (magic ASCII).
- Rozpakowuje rekordy `banlz` w `twp.bin`, szukając TIM2 w każdym rozpakowanym rekordu.
- Dekoduje formaty paletowe: t4 (4-bit, PSMT4), t5 (8-bit, PSMT8) oraz bezpośrednie RGBA: t1 (16-bit ABGR1555), t2 (24-bit RGB), t3 (32-bit ARGB).
- Zapisuje oryginały do `textures/srw-z/all_textures/`.
- Upscale'uje NEAREST do `--target-width` (domyślnie 3840 = 4K) do `textures/srw-z/all_textures_4k/`.
- Zapisuje `manifest.json` z metadanymi (source, offset, rozmiar, typ).
- Zakłada venv z `numpy`, `Pillow`, `xxhash`.

### Wyniki
**53 tekstury wyodrębnione** z rzeczywistą treścią:
- `KvMData.bin` ×20 (256×256 t4, 512×512 t5)
- `jtim.bin` ×24 (320×168 t3, 320×320 t5, 512×256 t4/t5, 512×512 t5)
- `op0.bin` ×1
- `twp.bin` ×5 (z rozpakowanych rekordów banlz)
- `MtV_Item.BIN` ×8 (320×320 t5)

**5 skipped**: błędy dekodingu w `twp.bin` (offset poza buffer po rozpakowaniu — rozpatrywane w dalszej sesji).

### Weryfikacja jakości
- Oryginały: 16-234 unique kolorów, alfa 11-57%, RGB mean 19-80 → **rzeczywista treść, nie puste**.
- 4K: 12 MB łącznie, rozmiary od 150 KB do 520 KB na PNG.
- Poprzedni pakiet `replacements_4k/` (1 913 PNG, 5 unique kolorów, alfa ~2.9) był **PUSTY** — zweryfikowano i wyeliminowano.

### Użycie (na komputerze użytkownika)
```bash
# 1. Skonfiguruj ścieżki w tools/extract_upscale_all.py:
#    D = '/ścieżka/do/local/inputs/data/'
#    OUT_DIR, OUT_DIR_4K
# 2. Uruchom:
python tools/extract_upscale_all.py --target-width 3840
#    Opcjonalne:
#    --no-4k          (tylko oryginały)
#    --limit N        (limit liczby tekstur)
#    --target-width 1920
```

### Pozostałe zadania
- `MtV_BGc.bin`: 196 `b'TIM2'` w pliku, ale `scan()` zwraca błędy — różny wariant nagłówka TIM2. Prawdopodobnie zawiera portrety/tła. Wymaga osobnego parsera.
- `stage.bin`, `MtV_ProP.BIN`, `NisVData.bin`, `HSFC.BIN`, `compdata.bn`, `MtVZkn*.bin`, `MtV_ProS.BIN`: 0 znalezionych TIM2.

### Pliki do przesłania na Drive
- `tools/extract_upscale_all.py` (główny skrypt)
- `tools/experiments/gsdec.py` (dekoder swizzle, zaktualizowany)
- `tools/experiments/tim2_scan.py` (parser TIM2)
- `tools/experiments/extract_catalog.py` (funkcja `records_from`)
- `tools/experiments/scan_all_files.py` (skaner pełnego pliku)
- `manifest.json` (metadane 53 tekstur)
- `docs/EXPERIMENT_LOG.md` (pełny log)

## 2026-12-28 — lokalny pipeline TIM2/GS + prawdziwy xBRZ (sandbox, bez runtime)

Dodano repository-owned `tools/srwz_texture.py`, `tools/srwz_pipeline.py`,
`tools/xbrz.py` i mały wrapper C++17. Tabele GS pochodzą z PCSX2 v2.9.144
(`265d123dc`); xBRZ z `atheros/xbrzscale` `a2d8dce723e8fab548bf8460b46eeebfc64abca6`.
Nie używano SDL ani NEAREST jako fallbacku. Dane gry, PNG i buildy pozostają
w ignorowanym `local/`.

Wyniki:

- `local/.venv/bin/python -m unittest discover -s srw-z-translation/tests -v`:
  **12/12 OK**. Testy są syntetyczne i nie czytają plików gry.
- `local/.venv/bin/python srw-z-translation/local/probes/validate_standalone.py`:
  **80/80 exact RGBA porównań**, 11 kontrolnych PNG, **91** sprawdzeń hashy,
  **0** niezgodności. To kandydackie skojarzenia, nie unikalne/runtime mapowanie;
  pozostałe 26 kontrolnych PNG nie jest zatwierdzone w tym przebiegu.
- `local/.venv/bin/python srw-z-translation/tools/srwz_texture.py catalog
  --input-dir srw-z-translation/local/inputs/data --output .../catalog_standalone.json`:
  **9 246 rekordów, 0 błędów**; rekordy są identyczne z zachowanym baseline
  `catalog_rebuilt.json` (czas ok. 134 s). Katalog jest strukturalny,
  nie waliduje obrazów ani palet.
- Golden xBRZ: bezpośrednie wywołanie `xbrz::scale` w C++ i wrapper RGBA dały
  identyczne bajty; SHA-256 surowych RGBA
  `18eee77e4859351efb13a55165fb8b68f39f0786ab2223c93d466539dd648b56`.

Receipt pobranej paczki `SRW_Z_TEXTURE_EXTRACT_4K.zip`: Drive ID
`1JgqrP007CfIkAK0rnm8rNZaIzAsJVnGX`, **22 683 B**, SHA-256
`f24b5363c131d15a4b1a0a1384a1eb86bc9d3b6b6dd25797eb190995579fc747`.
ZIP ma 8 członków (stare skrypty/manifest/logi), zero PNG i poprawne CRC;
lokalna kopia jest w `local/inputs/`. Obecność paczki nie jest walidacją.
Stare twierdzenia o „53 teksturach” i NEAREST pozostają oznaczone jako
historyczne, niezatwierdzone.

Ograniczenia tamtiego checkpointu: decoder/hash obsługiwał tylko pełne,
block-aligned PSMT4/PSMT8; PSMT4HL/PSMT4HH, PSM36, kolory bezpośrednie,
częściowe bloki i regiony były odrzucane. Runtime TEXA/CLUT/CSM, unikalne skojarzenia, prawdziwy
pakiet 4K i działanie replacements w PCSX2 2.9.144 pozostają niepotwierdzone.
Nie uruchomiono emulatora i nie wygenerowano pakietu 4K. Dodatkowo lokalny
`run` dla `KvMData.bin @0x10480`, palety unit 1 i założonego TEXA 128/128/0
wygenerował oryginał zgodny piksel po pikselu z kontrolą oraz xBRZ x2 (512×512)
i manifest hashy. Nie jest to dowód prawidłowych założeń TEXA.

## 2026-12-28 — rozdzielenie surowych kandydatur i rekordów BanLZ

Wykonano lokalne, ignorowane skany bez zmiany kodu pipeline'u:

- `all_raw_tim2_scan.json`: skan wyłącznie surowych bajtów, bez BanLZ;
  **61** strukturalnych kandydatur. `raw_texture_hash_candidates.json`:
  **35** obliczonych TEX0 (6 trafień kandydatur do znanych TEX0, 29 bez
  trafienia), **26** odrzuconych z powodu niezgodnych wymiarów TEX0/TW/TH.
  Sześć trafień odpowiada 11 nazwom kontrolnym przez duplicate palet; nie
  dodano nowego autorytatywnego skojarzenia.
- `additional_record_scan.json`: tylko sekwencyjne rozpakowane rekordy dla
  `AIDData.bin`, `KvPData.bin`, `mapmodel.bin`, `veff2dx.bin`, `tricmn.bin`
  i `tba.bin`; **858** kandydatur (`veff2dx` 842, `tba` 11, `mapmodel` 4,
  `AIDData` 1). `additional_texture_hash_candidates.json`: **858** obliczonych
  TEX0 i **0** dopasowań do TEX0 z 37 kontrolkami. Błędy BanLZ zapisano dla
  `KvPData.bin` (rekord 1, `distance 7 exceeds output at 7`) i `tricmn.bin`
  (rekord 0, `distance 8589948159 exceeds output at 1080`).
- `all_sequential_scan.json` pozostaje mieszanym widokiem surowym/rekordowym;
  nie używano go do liczenia nowych tekstur ani dopasowań.

Nie wykonano porównania pikseli, nie dobierano palet automatycznie i nie
uznano żadnego nowego wyniku za skojarzenie runtime. Pliki probe'ów i dane
gry pozostają w ignorowanym `local/`.

## 2026-12-28 — rozszerzenie GS o 16/32-bit, high-format, direct-color i częściowe bloki

Dodano tabele `BLOCK_TABLE_16/32` i `COLUMN_TABLE_16/32` z PCSX2 v2.9.144
(`265d123dc`), rekonstrukcję prywatnej pamięci GS dla 16/32-bitowych pikseli
oraz expanded hash dla PSMT8H, PSMT4HL/PSMT4HH, PSMCT16/24 i małych bloków.
Direct-color podglądy PSMCT32/24/16 nie wymagają palety. Walidacja payloadu
sprawdza `img_type`, dokładną długość i odrzuca nieudokumentowane przypadki
zamiast zgadywać.

Weryfikacja syntetyczna:

```bash
srw-z-translation/local/.venv/bin/python -m unittest discover -s srw-z-translation/tests -v
```

Wynik: **18/18 OK, 0 failures**. Testy nie czytają plików gry. Obejmują
niezależne skalarne odniesienia dla adresowania i surowych bloków 32-bitowych,
małych bloków PSMT4/PSMT8, high-format indeksów, direct-color RGBA/TEXA,
niezgodnych wymiarów i niepoprawnych payloadów. Dodatkowy test porównuje
expanded hash z niezależnie złożonym strumieniem indeksów/RGBA. Przykładowe
golden hashe:
surowe PSMCT32 `ed0cc31e77acea9a`; PSMT8H `3c38817f6d79c0da`;
PSMT4HL/HH `c9119cd5fe91a179`; direct PSMCT32 `7d7d9afe137086f8`,
PSMCT24 `9aac7c67e9bd8c5e`, PSMCT16 `afd4dd9605e42b01`.
Dodatkowo `py_compile` i `git diff --check` zakończyły się bez błędów.

Nie ponowiono wcześniejszego probe'u `validate_standalone.py` ani katalogu:
ignorowane `local/` z danymi gry i kontrolnymi PNG nie jest dostępne w
obecnym środowisku. Wyniki 80/80, 91 hash i 9 246 rekordów pozostają
oznaczone jako wcześniejszy checkpoint, nie jako nowa walidacja tej rewizji.
Nie uruchomiono emulatora, nie wygenerowano pakietu 4K i nie potwierdzono
runtime TEXA/CLUT/CSM ani skojarzeń z grą.

## 2026-12-28 — kontrakt mip/payload i nazwy podmian

Doprecyzowano, że dekodowanie i `gs_hash` obsługują tylko bazowy obraz TIM2
z `mip == 1` oraz ściśle spakowany, liniowy payload. `mip == 0` (rekord
tylko z CLUT) i `mip > 1` (łańcuch mipmap) są odrzucane zamiast błędnie
traktować optional mipmap header jako piksele. Nieparzyste szerokości 4-bit
oraz payloady o niezgodnej długości nadal są odrzucane. Parser strukturalny
nie interpretuje mipmap i nie jest dowodem poprawnego dekodowania takich
rekordów.

Poprawiono również nazwy PCSX2: TEXA jest zapisywana tylko dla PSMCT16/24,
zgodnie z `HashCacheKey::Create`; PSMCT32 i formaty indeksowane nie otrzymują
polów TEXA. Hash CLUT jest pomijany dla kolorów bezpośrednich. Wariant starszy
z bitem 14 (`unused0`/dawne TCC) pozostaje dostępny tylko jako jawny wariant
nazwy, nie jako dowód alpha.

Dodatkowy efemeryczny harness porównał rekonstrukcję pamięci GS, kolejność
bloków, expanded reads i hashe dla 21 syntetycznych przypadków z niezależną
skalarną transkrypcją PCSX2: wszystkie przeszły. To nadal walidacja syntetyczna,
nie test emulatora ani nowe porównanie z danymi gry.

## 2026-12-28 — samodzielny kit HD, offline zależności i smoke test ZIP-a

Dodano owner-side `kit/INSTALUJ_HD.bat`, `kit/README_HD.txt`, Windows x64
`kit/bin/libsrwz_xbrz.dll` z provenance oraz `tools/build_hd_kit.py` i
`tools/hash_file.py`. Kit zawiera kod źródłowy, licencje i 15 niezmodyfikowanych
wheel NumPy/Pillow/xxhash dla CPython 3.10–3.14 Windows x64. BAT używa pip
`--no-index`; `kit/WHEELS.md` i `kit/wheels/SHA256SUMS` opisują wersje i hashes.
Wszystkie 15 hashes wheel porównano niezależnie z digestami metadanych PyPI
(JSON API, 2026-12-28): zero niezgodności. DLL ma SHA-256
`2d8cbcb6f16c0dc39b04872445ad3275b7d5923b8bab8dba02265d287733f4af`
i eksport `srwz_xbrz_scale_rgba`; nie uruchomiono go na Windows w sandboxie.

Naprawiono loader xBRZ (wybór bundled DLL, cache według rzeczywistej ścieżki,
cache-aware rebuild), eksport C ABI, probe BanLZ dla zwykłych plików ISO oraz
strukturalne offsety mipmap/alignment. Batch raportuje teraz osobno
`replacement_pending`, więc zdekodowany podgląd bez bezpiecznej nazwy nie jest
przedstawiany jako gotowy replacement. Parser nie zgaduje mipmap, regionów ani
runtime TEXA/CLUT.

Weryfikacja tego checkpointu:

- pełny syntetyczny zestaw: **37/37 OK w 6,952 s**; `py_compile` i
  `git diff --check` bez błędów; test wymusza rzeczywistą kompilację xBRZ;
- builder ZIP: **50 członów**, CRC i bajtowy read-back wszystkich członków;
  zabronione rozszerzenia danych gry: zero;
- smoke test rozpakowanego ZIP-a na syntetycznym ISO: ISO nie zmienione,
  dry-run bez obrazów, xBRZ x2 dał **8×8 RGBA**, replacement
  `7d7d9afe137086f8-00000880.png` był bajtowo identyczny z `hd/`;
- pięć pojedynczych plików z Drive (metadata i hashes w
  `docs/HD_INPUT_RECEIPT.md`, kopie wyłącznie w ignorowanym `local/`):
  strukturalny run znalazł 76 kandydatur i 273 kandydackie dekodowania; nie
  jest to pełny katalog ISO ani walidacja runtime.

Nie wykonano wykonania BAT na Windows, pełnego przebiegu na prawdziwym ISO,
walidacji PCSX2 2.9.144 ani pakietu 4K. Finalny hash ZIP-a jest zapisywany w
ignorowanym `local/dist/` receipt po ostatniej przebudowie, nie w samym ZIP-ie.

## 2026-12-28 — audyt kolizji nazw i bezpieczny zapis replacementów

Audyt pięciu lokalnych plików wykazał 14 nazw kandydackich współdzielonych
przez 51 kandydatów. Porównanie bajtów wykazało, że wszystkie te grupy mają
identyczne obrazy PNG; nie ma konfliktu różnej zawartości. Zmieniono jednak
raport i zapis, aby takie duplikaty nie były niewidoczne: dodano
`replacement_file`, per-rekordowe `replacement_pending`,
`replacement_collision` i `replacement_conflict`, a także podsumowania
`replacement_candidate_names`, `replacement_collision_names` i
`replacement_conflict_names`. Przy konflikcie różnych bajtów kanoniczny plik
jest usuwany z `replacements/`, wszystkie dostępne wersje trafiają do
`conflicts/`, a każdy rekord grupy pozostaje pending. Naprawiono również
brakujące tworzenie katalogu kolizji.

Nowy pełny test: **39/39 OK w 7,281 s**. Nowy audyt
`local/drive-samples-current-v2/report.json` (ignorowany lokalnie): 5 plików,
76 obrazów, 273 dekodowane kandydaty, 168 nazw kandydackich, 168 bezpiecznych
plików replacement, 68 pending, 14 nazw z identycznymi duplikatami,
**0 konfliktów różnej treści**, 0 błędów; 57 warnings = 43 ograniczenia hash
plus 14 jawnych duplikatów. `runtime_validated=false`,
`all_bitmaps_verified=false`; `unresolved_records=0` nie jest dowodem
runtime ani pełnego katalogu ISO.

Smoke test rozpakowanego ZIP-a po zmianie batch przeszedł: ISO
`c30fec1abcc04e7c88991a6e668d44dcca2dce8b41b5ddda876751028bd4287f` pozostał
bez zmian, dry-run nie zapisał obrazów, xBRZ x2 dał **8×8 RGBA**, a
`7d7d9afe137086f8-00000880.png` był bajtowo identyczny z `hd/`. Test użył
lokalnie zbudowanej biblioteki Linux xBRZ; nie był to test Windows DLL.
Finalny ZIP jest przebudowywany po tym commicie; jego rozmiar, SHA-256 i
`source_revision` znajdują się w ignorowanym `local/dist/install-receipt.json`.
Hash nie jest wpisywany do tracked logu, ponieważ zmieniłby się przy kolejnej
przebudowie archiwum. Wszystkie wcześniejsze ZIP-y są zastąpione.

## 2026-12-28 — okienko wyboru ISO w INSTALUJ_HD.bat

Dodano `kit/choose_iso.ps1` z Windows Forms `OpenFileDialog` oraz podpięto je
pod BAT. Jeśli ISO nie jest podane jako pierwszy argument, BAT otwiera dialog
zamiast wykonywać `set /p` i żądać ręcznego wpisywania ścieżki. Obsługiwane są
`powershell` i `pwsh`; anulowanie wyboru daje komunikat i kod błędu. Tryb
wiersza polecenia z ISO i opcjonalnym katalogiem wyjściowym pozostaje
zachowany. Builder wymaga teraz `choose_iso.ps1` w archiwum, a README opisuje
nowy sposób uruchomienia.

Pełny syntetyczny suite: **40/40 OK w 7,317 s**; `py_compile` i
`git diff --check` bez błędów. BAT zachowuje CRLF, a skrypt PowerShell ma BOM
i CRLF. W sandboxie nie ma `cmd.exe`, Wine ani PowerShell, więc samo okno
Windows Forms nie zostało wykonane; wymaga potwierdzenia na Windows.

## 2026-12-28 — naprawa rozwijania zmiennej PowerShell w BAT

Zgłoszony błąd `-NoProfile is not recognized` wynikał z rozwijania `%PS%`
w ciele bloku `if` przed wykonaniem `set "PS=..."`. Zmieniono odwołanie na
`!PS!`, zgodne z włączonym delayed expansion. Test kit teraz wymaga
`` `!PS! -NoProfile `` i odrzuca starą postać `` `%PS% -NoProfile ``.
To naprawa samego uruchamiania dialogu; nie zmienia pipeline’u tekstur ani
nie stanowi potwierdzenia działania okna na Windows.

## 2026-12-28 — opcjonalny podgląd PCSX2 Shade Boost

Dodano jawnie włączany podgląd jasności, kontrasu, nasycenia i gammy według
shadera PCSX2 v2.9.144. Wartości 50 są neutralne; zakres to 1–100. Transformacja
dotyczy wyłącznie osobnego podglądu po skalowaniu, a surowe RGBA i alpha nie
są modyfikowane. `originals/`, `hd/` i `replacements/` nie otrzymują efektu
Shade Boost, ponieważ emulator stosuje go po złożeniu sceny, a nie podczas
wczytywania replacement PNG. Nie jest to automatyczna korekta koloru ani
dowód runtime.

Właściciel zaakceptował dwa obrazy: Rand (`0x5a2b0`) i Setsuko (`0x9a6f0`).
Ich „szary” wygląd pozostaje obserwacją, nie podstawą do wypalania korekty.
Kontrola neutralnego profilu na obu zapisanych PNG-ach wykazała identyczne
piksele i alpha, a hash-e źródeł pozostały zgodne z `review.json`. Raport
kontroli znajduje się w ignorowanym
`local/meaningful-review/shade-boost-validation.json`.

Pełny syntetyczny suite: **47/47 OK w 7,080 s**. Testy pipeline’u i batcha
potwierdzają oddzielenie podglądu od surowego xBRZ/replacementu oraz zachowanie
alpha. Kontrola kit zbudowała ZIP z 52 plikami, w tym `tools/srwz_color.py`.
Nie uruchamiano pełnego pipeline’u ISO ani testu PCSX2; nie jest to walidacja
runtime.

## 2026-12-28 — pakiet wizualnej weryfikacji i trwały indeks eksperymentów

Właściciel doprecyzował sposób pracy: kandydackie tekstury i arkusze z
różnymi algorytmami mają być wgrywane na Drive do oceny wizualnej, a wszystkie
wnioski (także negatywne) trzeba dokumentować, aby ograniczyć powtarzanie
eksperymentów między sesjami.

Utworzono i wgrano do folderu Drive `SRWZ`
(`1HnENcLdKxc_2j3k5CBewUhyvYrXFhKl0`) pięć plików: trzy arkusze podglądu
(`trb78`, `atlas finalists`, `KvM controls`), ZIP diagnostyczny z 56
członkami oraz notes. Upload i wyszukiwanie zwróciły wszystkie pliki; notes
został odczytany ponownie. ZIP ma `testzip()=None`; MD5 lokalne i Drive są
zgodne. Pełne ID, linki, rozmiary, MD5 i SHA-256 są w
[`TEXTURE_EXPERIMENTS.md`](TEXTURE_EXPERIMENTS.md).

Wstępna obserwacja wizualna: warianty `trb78` są paskowane/siatkowe i nie
wyglądają jak atlas; finaliści atlasu są przede wszystkim szarymi/paskowanymi
kandydatkami `veff2dx`, nie fioletowo-czerwonym atlasem części. To nadal
ocena do potwierdzenia przez właściciela, nie dowód runtime. Probe
współdzielonej CLUT został przerwany po błędzie kształtu i nie ma końcowego
JSON-a; jego częściowy stdout nie jest wynikiem skanowania.

Nowy indeks zawiera też listę wykonanych skanów „nie powtarzać”, wyniki
katalogu/hashy/adresowania i ograniczenia dowodowe. Każdy kolejny zestaw
kandydatów ma otrzymać nowy arkusz, manifest i wpis w dokumentacji przed
kolejnymi wnioskami.

## 2026-12-28 — nowy zestaw V02–V07 do oceny właściciela

Pobraliśmy z Drive sześć różnych binarnych plików gry (`MtV_Item.BIN`,
`MtV_ProP.BIN`, `NisVData.bin`, `KvMData.bin`, `jtim.bin`, `op0.bin`) i
wygenerowaliśmy **11 kandydackich PNG-ów** z PSMT8/PSMT4, T32/T16, raw/BanLZ
oraz wymiarów 256×256, 320×320, 512×256, 512×512 i 640×352. Większość ma
parę jawnych wariantów permutacji CLUT. Nie użyto ISO, `dumps.zip`,
referencyjnych PNG-ów ani odrzuconego kontrolnego portretu Rand.

W trakcie kontroli poprawiono błąd pomocniczego skryptu: dla BanLZ użyto
bajtów rozpakowanego widoku (`view.data`), a nie skompresowanego pliku.
Stare lokalne obrazy V03/V04 zostały odrzucone i nie wgrane. Nowy zestaw ma
arkusz kontaktowy, manifest z dokładnymi offsetami/hashami oraz receipt.
Wgrano 16 plików do Drive `SRWZ`
(`1HnENcLdKxc_2j3k5CBewUhyvYrXFhKl0`); lista zwróciła 16 plików bez
następnej strony, a wszystkie MD5 i rozmiary są zgodne z lokalnymi. ZIP ma
1 383 955 B, SHA-256
`d95d47279b0bdf28c7885079b914852a14184a708f07298f0358a740a0a09e16`,
`testzip()=None` i 14 członków.

Zapisano także wynik negatywny: dla `KvMData.bin` TIM2 `0x41200` wariant
`pcsx2-t16i4` zwrócił `IndexError('index 16 is out of bounds for axis 0 with
size 16')`; nie utworzono ani nie wgrano tego obrazu. Po przebazowaniu
syntetyczny suite wyniósł **47/47 OK**. Pełne dane są w
[`VISUAL_REVIEW_2026-12-28.md`](VISUAL_REVIEW_2026-12-28.md).

## 2026-12-28 — werdykt wizualny właściciela dla V02–V07

Właściciel ocenił poszczególne kandydatki na podstawie arkusza kontaktowego
i osobnych PNG-ów:

- **V02:** obie wersje to ładne tekstury przedmiotów i wyglądają na takie same.
- **V03:** obie wersje to tekstura mapy; minimalne różnice, obie wyglądają na
  poprawne.
- **V04:** ikony, ale całkowicie nieczytelne i zaszumione; obie wersje.
- **V05:** tylko jedna wersja — czarno-biały układ scalony, wygląda na
  poprawną teksturę. Drugi wariant nie powstał z powodu opisanego błędu
  `pcsx2-t16i4`.
- **V06:** obie wersje wyglądają na elementy UI i są wyraźne, ale różnią się
  kolorem.
- **V07:** obie wersje są kompletnie nieczytelne — mazie/szum.

To jest werdykt wizualny dla konkretnych offsetów i założeń CLUT, nie dowód
runtime. V04/V07 nie wykluczają istnienia innych tekstur w tych plikach.
Dla V06 nie wybieramy koloru bez dodatkowego wskazania właściciela lub
niezależnego odniesienia. Pełny zapis znajduje się w
[`VISUAL_REVIEW_2026-12-28.md`](VISUAL_REVIEW_2026-12-28.md).

## 2026-12-28 — diagnostyka GS block-stream W02–W07

Wykonano nowy, kontrolowany test: surowy payload indeksowany TIM2 skopiowano
sekwencyjnie do wyzerowanej pamięci GS i odczytano przez `GsLayout.pa` z
jawnymi `TBP0/TBW`. Dla BanLZ użyto rozpakowanego `view.data`. Nie modelowano
runtime transferów, regionów, nakładania się, mipmap ani CLUT. Wstępna obserwacja
agenta: ścieżka pogarsza pozytywne kontrole V02/V03/V05 i nie naprawia
V04/V06/V07; nie przyjmujemy jej jako ogólnego dekodera. Właściciel ma
potwierdzić werdykt wizualny.

Wgrano 5 plików diagnostycznych do Drive `SRWZ`: arkusz
`1YlioGtQV1JCIKOGu7_ipiW_i_sKY8Ssb`, manifest
`1zaTjBjhYbseifpAhpEGOGjHsMmUdd6Cb`, README
`1Ewo9hsvKeA_CkfqtjiSHWkug3lX2wY3B`, ZIP
`1_bhsS0H5KwAA4TehnV9hXuYICWgrzfzm` i receipt
`1l6eARoqG5UpdzRQkI3W-l_QEU0xJTMJp`. ZIP ma 1 743 776 B, SHA-256
`e107fed91534cf0a90493d31453f62763f1ad2815c47654b7087d85b82b0a3c1`,
`testzip()=None` i 14 członków. Osobne PNG-i są członkami ZIP-a, nie mają
osobnych Drive ID. Lista zwróciła 5 plików bez następnej strony; MD5 i rozmiary
są zgodne z lokalnymi. Pełne offsety, hashe i parametry są w
[`GS_BLOCK_REVIEW_2026-12-28.md`](GS_BLOCK_REVIEW_2026-12-28.md).

## 2026-12-28 — audyt joinów koreańskich i kontrola referencji

Dodano metadane listy koreańskiej z Drive `1U85KT6pLHg1PHADSmeCNq9t8WX5OmxPS`
(118029 B, MD5 `59e640ba4aacffdada949d8f5dcb4985`, SHA-256
`080d33e64b82e2e346438f5b04a423f7db1700194baede9abfb4218885e7dbb3`).
Kontrolowany join `KvMData/raw` i `mapmodel/banlz[0]` dał 9 pixel-exact
joinów picture-level dla 8 unikalnych referencyjnych PNG-ów. Niezależny
dekoder nibble/CLUT potwierdził wszystkie 9 porównań RGBA z zerową liczbą
różnych pikseli. Dla `dd26b6ab5d2b6931-ffb1f330fa2176b3-00006653.png`
stwierdzono tylko zgodność TEX0+CLUT+bits, bez referencyjnego PNG.
Ośem asocjacji referencyjnych pozostaje nierozstrzygniętych w tym zakresie.
Pełne offsety, palety i proweniencja:
[`KOREAN_REFERENCE_AUDIT_2026-12-28.md`](KOREAN_REFERENCE_AUDIT_2026-12-28.md).

Przerwany szeroki skan CLUT nie jest wynikiem; jego częściowych liczb nie
użyto. Nie wykonano nowego upscalingu ani podmiany i nie uzyskano dowodu
runtime GS/PCSX2. Test syntetyczny `python -m unittest discover -s
srw-z-translation/tests -v`: **47/47 OK** (17,912 s).

## 2026-12-28 — uzupełnienie audytu TEXA `AEM=1`

Dla dwóch obrazów `KvMData/raw`, których osiem referencji pozostało
nierozstrzygniętych w pierwszym passie, sprawdzono jawny wariant
`AlphaMode(TA0=128, TA1=128, AEM=1)`. Osiem kolejnych unikalnych referencyjnych
PNG-ów ma zgodny CLUT hash i dokładne RGBA; dwa warianty `88313c…` wymagały
jawnej palety z innego picture’a. Niezależny dekoder nibble/CLUT potwierdził
wszystkie osiem nowych joinów. Łącznie z poprzednim passem: **17 wybranych
joinów picture-level dla 16 unikatowych referencji**, wszystkie 16 nazw
z pierwotnego zakresu ma pixel-exact join.

To jest reprodukcja referencyjnych plików przy założonym TEXA, nie dowód
runtime TEXA/GS i nie podstawa do zmiany globalnego `AEM` ani upscalingu.
Szczegóły: [`KOREAN_ALPHA_REFERENCE_AUDIT_2026-12-28.md`](KOREAN_ALPHA_REFERENCE_AUDIT_2026-12-28.md).
Ponowny test syntetyczny `python -m unittest discover -s
srw-z-translation/tests -v`: **47/47 OK** (6,270 s).

## 2026-12-28 — jawne kategorie/CLUT, pokrycie i siedem kandydatów do przeglądu

Dodano `tools/srwz_extras.py` oraz rozszerzono `srwz_batch.py`: operator może
wskazać kategorię i jawne powiązanie obraz→CLUT (w tym wildcardy i picture w
rekordzie wielopictry). Brak wskazanego CLUT pozostaje `unresolved`; nie ma
fallbacku zgadywanego z pikseli lub nazw. `coverage.json` liczy picture osobno
od wariantów palet i zachowuje odrzucenia wariantów oraz `complete=false` /
`runtime_validated=false`. Samodzielny kit zawiera nowy moduł, a BAT dziedziczy
opcjonalne manifesty i ustawienia canvasu jako fallbacki środowiskowe.

Syntetyczny suite: **56/56 OK w 6,916 s** (`PYTHONPATH=srw-z-translation/tools /tmp/srwz-visual-venv/bin/python -m unittest discover -s srw-z-translation/tests -v`). Testy obejmują zewnętrzną paletę, picture 1 jako
CLUT dla picture 0, wildcardy, brak palety, arkusz kontaktowy, canvas i kit.
Nie wykonano Windows BAT ani testu PCSX2.

Ponowny skan strukturalny finalnego `discover_views` objął 27 wcześniej
pobranych plików: **60 raw picture, 1 085 BanLZ picture i 6 błędów BanLZ**;
ie jest to pełny ISO ani unikalny katalog runtime. Szczegóły:
[`TEXTURE_COVERAGE_2026-12-28.md`](TEXTURE_COVERAGE_2026-12-28.md).

Osobny pakiet siedmiu kandydatów `KvMData.bin` (dwa mech, pięć portrait jako
etykiety wizualne) znajduje się w ignorowanym
`local/texture-review-mechs-portraits-2026-12-28/` i folderze Drive
`1yW95qgqROFWB2egr42KigAy2MQ_WYRUr`. Werdykt wizualny właściciela dla tego
osobnego zestawu zapisano w osobnym wpisie poniżej; nie przenosimy werdyktów
z V02–V07. Lokalny ZIP ma 6 047 583 B, SHA-256
`1be9f1662b00e0febaf75f7b2cfd9bcaae8d803fcfbe21925072d1473f3dcf73`, 17 członków
i `testzip()=None`; upload nie został zweryfikowany download-back. Szczegóły:
[`VISUAL_REVIEW_MECHS_PORTRAITS_2026-12-28.md`](VISUAL_REVIEW_MECHS_PORTRAITS_2026-12-28.md).
ISO nie było używane ani modyfikowane.

## 2026-12-28 — werdykt wizualny siedmiu kandydatów `KvMData.bin`

Właściciel potwierdził, że **wszystkie siedem kandydatów to ładne, prawidłowe
bitmapy mechów i postaci**. Zatwierdzamy wizualnie offsety `0x1dbc30`,
`0x21c070`, `0x5a2b0`, `0x9a6f0`, `0xdab30`, `0x19b7f0` i `0x15b3b0` przy
jawnym CLUT unit 0/`tested-256`. To osobny werdykt dla tego zestawu; nie
przenosimy go na V02–V07 ani na inne obrazy.

Nie jest to walidacja runtime ani zatwierdzenie replacements. Następnym krokiem
jest ukierunkowany test konkretnego texture targetu w PCSX2 i jawne powiązanie
obrazu→CLUT, dopiero potem ocena wyniku w grze. ISO nie było używane ani
modyfikowane. Szczegóły:
[`VISUAL_REVIEW_MECHS_PORTRAITS_2026-12-28.md`](VISUAL_REVIEW_MECHS_PORTRAITS_2026-12-28.md).

## 2026-12-28 — kandydacki pakiet testowy dla siedmiu zatwierdzonych bitmap

Przygotowano osobny, ignorowany pakiet `local/approved-kvm-candidates-2026-12-28/`
i ZIP `local/SRWZ_kvm_candidates_TEST_ONLY_NOT_RUNTIME_2026-12-28.zip`.
ZIP ma **8 101 589 B, 39 członków**, SHA-256
`9b96b12daec7ff8e7e0cbd3ced23c2e9b8be8bcd70bb9b5018244dfe54b85238`;
`testzip()=None`, read-back członków i kontrola po rozpakowaniu 38 wpisów
SHA256SUMS przeszły. Sprawdzono 14 kandydackich plików PCSX2 (7 current + 7 legacy):
wszystkie są 512×512 RGBA i mają piksele identyczne z originals. ZIP nie zawiera
ISO, BIN-ów ani IMG.

Audyt wykazał pixel-exact RGBA dla pięciu referencyjnych PNG-ów:
`0x1dbc30`, `0x5a2b0`, `0x9a6f0`, `0xdab30`, `0x19b7f0`. Dla `0x21c070` i
`0x15b3b0` nie ma referencyjnego PNG; zachowano tylko kandydackie nazwy/hash-e
i wpisy list, bez twierdzenia o pixel-exact. Pakiet zawiera osobno warianty
`pcsx2-current` (`unused0=0`) i `pcsx2-legacy` (`unused0=1`), których nie wolno
mieszać. Pierwszy test ma użyć jednego oryginalnego PNG 512×512 z current;
x4 jest tylko podglądem. `runtime_validated=false`,
`replacement_validated=false`, `complete=false`.

Wgrano na Drive folder `1yW95qgqROFWB2egr42KigAy2MQ_WYRUr`: ZIP ID
`1T22IRnSnM3g2s0r0XDa1JrHdIBSQ-Npo`, instrukcję `ZACZNIJ_TUTAJ_PL.txt` ID
`1SHffbqfNYy1II6U-tPhsWU5s73cgFdmy`, receipt ID
`1FULUZRNQxeDR8u1F0rCG_GtCLe9geSvv`. Lista Drive potwierdziła rozmiary;
instrukcja i receipt przeszły odczyt tekstowy. Nie wykonano bajtowej weryfikacji
ZIP-a przez download-back z Drive. Syntetyczny suite: **56/56 OK w 6,460 s**.
ISO nie było używane ani modyfikowane. Pełny receipt:
[`APPROVED_KVM_CANDIDATE_PACK_2026-12-28.md`](APPROVED_KVM_CANDIDATE_PACK_2026-12-28.md).

## 2026-12-28 — build i smoke test rozpakowanego offline kitu HD

Zbudowano kit z rewizji `03e0ae0463df1f556a7004448faf893fc48d5290`:
`local/dist/SRW_Z_HD_INSTALLER.zip`, **98 841 065 B, 53 pliki**, SHA-256
`bffffe483a620db21a271a732b3ec0fda72d434fb08d2a883b9cf958ee2ddd7e`.
`testzip()=None`, read-back członków przeszedł, a `tools/srwz_extras.py` jest
obecny i bajtowo identyczny ze źródłem. Z rozpakowanego ZIP-a zbudowano xBRZ
(SHA-256 biblioteki smoke `849069ade545ecb37e14f726abfc4291f73a53497756374d0444cb3f1ab897b1`)
i wykonano syntetyczny batch z jawną zewnętrzną paletą: 2 picture, kategorię
`mech`, x2 64×32, arkusz kontaktowy i coverage; hashe wejść nie zmieniły się.
Dry-run rozpakowanego kitu: 2 picture inventory-only, zero obrazów.

Nie uruchomiono Windows BAT/okna wyboru ISO ani instalacji Windows wheels. Nie
używano ISO właściciela i nie wykonano PCSX2/runtime. Pełny receipt:
[`HD_KIT_SMOKE_2026-12-28.md`](HD_KIT_SMOKE_2026-12-28.md).

## 2026-12-28 — jednoplikowe pakiety Rand i Setsuko

Właściciel wyjaśnił ścieżkę gry: po **Start/Load** jest wybór **Rand albo
Setsuko**, zatwierdzenie bohatera i prolog danej postaci. Rand odpowiada offsetowi
`0x5a2b0`, Setsuko — `0x9a6f0`. Przygotowano dwa osobne pakiety
`TEST_ONLY_NOT_RUNTIME`, każdy z jednym kandydackim PNG 512×512 z wariantu
`pcsx2-current`, README, manifestem i SHA256SUMS. Nie zawierają x4, legacy, ISO
ani BIN-ów; oba przeszły CRC/read-back i test po rozpakowaniu.

- Rand: ZIP ID `1uJ02loDnPYDLXGk-L1zJ_pPhJpNctsz2`, 85 269 B, SHA-256
  `71cdda9eceddb91269291725c212f3b0f3146b2146b73ce3083649c8edbc1461`.
- Setsuko: ZIP ID `15kC5-YepI766E1_wkx3kEZ5BsSwP4Ov4`, 89 278 B, SHA-256
  `10b008ea5641e25235db6e9c807ab9e017fc82c91de1af3b77c1af5a50d3c18a`.

Lista Drive potwierdziła oba pliki i rozmiary; nie wykonano bajtowej weryfikacji
ZIP-ów przez download-back. `runtime_validated=false`,
`replacement_validated=false`. Nie kopiować obu pakietów do tego samego katalogu
replacements. Szczegóły:
[`APPROVED_KVM_CANDIDATE_PACK_2026-12-28.md`](APPROVED_KVM_CANDIDATE_PACK_2026-12-28.md).

## 2026-12-28 — Rand x4 do testu wczytania w PCSX2

Właściciel zaproponował upscaling Randa i sprawdzenie, czy obraz zostanie
wczytany. Odtworzono prawdziwe xBRZ x4 z originala `0x5a2b0`; wynik 2048×2048
RGBA jest pixel-exact i bajtowo identyczny z wcześniejszym review x4, SHA-256
`c780380b4a28dfdd8263f52e686466d135340863ba03b15bfd0e55c2ec54fdca`.
Przygotowano osobny ZIP z tą samą kandydacką nazwą co wersja 512:
`SRWZ_rand_x4_TEST_ONLY_NOT_RUNTIME_2026-12-28.zip`, 581 671 B, 4 pliki,
SHA-256 `c24a6b00f9ea10ac9d1c880558a76e53bbe21594f56e0e69ff6c96dfba029fe1`.
Drive ID `1YEiFW19v51PykzHg1M2ZU-G9UGX8_ULV`; lista potwierdziła rozmiar.
CRC/read-back i test po rozpakowaniu przeszły.

Przed testem nadpisać wcześniejszy plik 512 albo użyć czystego katalogu
replacements. Nie wykonano testu wczytania: `runtime_validated=false`,
`replacement_validated=false`, `load_tested=false`. Identyczny wynik bez
podmiany nie jest dowodem ani braku wczytania. ISO nie było używane ani
modyfikowane. Szczegóły:
[`APPROVED_KVM_CANDIDATE_PACK_2026-12-28.md`](APPROVED_KVM_CANDIDATE_PACK_2026-12-28.md).

## 2026-12-28 — finalizacja wybranego pipeline’u D i offline kit

Dopracowano `srwz_realesrgan.py`, finalny wrapper i batch D: model Anime 6B
ONNX x4 z weryfikacją SHA-256, jednowątkowe CPU bez arena pamięci ORT,
kafelkowanie z kontekstem, oryginały w rozdzielczości źródłowej, niezależna
alfa Lanczos i domyślna szerokość 3840 px z zachowaniem proporcji. Usunięto
filtr znanych nazw PCSX2; obraz bez takiej nazwy nie jest pomijany. Finalny
wrapper nie pozwala na przełączenie xBRZ ani canvas 3840×2160 i nie generuje
arkusza kontaktowego.

Syntetyczny suite: **65/65 OK**. Rzeczywisty model: referencja 512×512→2048×2048
ma **0 różnych wartości pikseli** wobec zatwierdzonego odniesienia; syntetyczny
513×513→3840×3840 przeszedł przez cztery kafelki, alfa Lanczos z oryginału,
maks. RSS 2 298 232 KiB. Rozpakowany kit przeszedł smoke na syntetycznym 4×4
(HD 3840×3840, replacement bez listy nazw) oraz na syntetycznym ISO: dry-run
zero obrazów, pełny wynik poprawny, hash ISO niezmieniony.

Nowy ignorowany ZIP: `local/dist-d/SRW_Z_HD_INSTALLER_D.zip`, **194 942 985 B**,
**69 członków**, SHA-256
`790a2a6c996cf233614559a5b98997535a74694e7ea662fd30ce291727f96dc2`;
CRC/read-back i hashe manifestu przeszły. Offline targety win_amd64 CPython
3.10–3.14 przeszły `pip download --no-index` z lokalnymi wheel-ami; dodano
brakujące zależności CPython 3.10. Nie wykonano Windows BAT ani instalacji
Windows wheels. Nie wykonano pełnego katalogu wszystkich tekstur ani
niezależnej walidacji PCSX2; `complete=false`, `runtime_validated=false`.
Szczegóły: [`HD_D_KIT_SMOKE_2026-12-28.md`](HD_D_KIT_SMOKE_2026-12-28.md).

Dostarczenie tego samego zestawu D w Drive wykonano w dwóch częściach, ponieważ
pełny ZIP 194 942 985 B przekracza limit connectora 100 MB. Część 1:
96 041 898 B, SHA-256 `2a50ed2c445bdf408de6fca9f5ab9f077c83b59b4a5debe37ea2a1dba3ebfca3`,
Drive `1sY6CXfK3jQhntYIGNU7JJ0KC9vupT6Wd`; część 2: 98 901 109 B,
SHA-256 `f35805da38e661ddc35808993cce03acb37e3a583aa7e306b181c2c4af6091c5`,
Drive `1pZLfS7yMCDHyM-imMqVPk7Qb3UPcBp8M`. Obie przeszły CRC; łączne rozpakowanie
do jednego katalogu dało bajtowo identyczne 69 pliki z pełnym ZIP-em. Metadane
Drive potwierdziły rozmiary; dużych plików nie pobierano z powrotem. Instrukcja:
Drive `1G_rQ4P0OpBcfHZ3IQ_mM_Tq3JVaRjPa0`.

## 2026-12-28 — korekta zakresu docelowego przez właściciela

Właściciel doprecyzował, że `srwz_replacements_korean_upscaled_lista.txt` na
Drive i w repozytorium jest **faktyczną listą nazw bitmap mechów**, a nie
tylko pomocniczą metadaną diagnostyczną. Instalator ma wyodrębniać mechy według
dokładnych nazw z tej listy i raportować ewentualne braki/nadmiar, zamiast
wymuszać idealnie równą liczbę. Portrety nie znajdują się w tej liście; mają
być osobnym zakresem o podobnym rzędzie wielkości (około 2 tysiące). Wcześniej
pokazani kandydaci Rand i Setsuko potwierdzają możliwość wyodrębniania postaci,
nie potwierdzają kompletności całego zbioru portretów.

Finalny produkt nie ma przetwarzać i upscalować wszystkich 10 112 wykrytych
picture. Docelowo ma to być około 4–5 tysięcy bitmap: mechy z listy oraz
osobno zweryfikowane portrety. Nie dostarczamy wersji pośrednich ani częściowych
jako finalnego produktu. Jeśli potrzebna jest jawna mapa kategorii lub
weryfikacja wizualna portretów, właściciel zostanie o to poproszony.

Rozpoczęty diagnostyczny skan wszystkich plików został zatrzymany po tej
korekcie; nie uznano go za wynik pełnego dekodowania ani upscalingu. Wcześniejszy
raport `inventory-d` pozostaje `--dry-run` z 10 112 picture i 0 przetworzonych.
Szczegóły zakresu zapisano w [`HD_ROADMAP.md`](HD_ROADMAP.md).

## 2026-12-29 — pakiet v24, potwierdzenie czcionki i synchronizacja dokumentacji

**Potwierdzone (dowód właściciela):** kit polskiej czcionki v5 został
przetestowany przez właściciela w PCSX2 28.12.2026. Pangram na trasie Rand
wyświetlił wszystkie 18 polskich liter, a przycinanie Ó/Ą zostało naprawione.
Potwierdzona jest ścieżka dialogowa; ścieżka menu/bold nie ma osobnego zrzutu.
Szczegóły i hashe: [`FONT_RESEARCH.md`](FONT_RESEARCH.md).

**Potwierdzone (dane gry i testy narzędziowe):** aktualny pakiet tłumacza to
**v24**, JP→PL, 204 sceny / 99 199 linii i **97 785 pól `PL:`**
(68 220 + 29 565). Pomiar cytatów i dostawa v24: `LIMITY_Z.md` §29; testy
narzędziowe z tego raportu: 91/91 OK, 1 pominięty. Oryginalne wgranie na Drive
to `plik_dla_tlumacza_v24.zip`, id `1B_JW5F8F8_MuuUW9JwecMGTQcimGPCCh`.

**Potwierdzone (dokumentacja):** zsynchronizowano `README.md` i `AGENTS.md`
projektu oraz instrukcję pakietu z aktualnym stanem. Builder paczki został
zaktualizowany, więc kolejna kompilacja nie przywróci starych zdań o oczekiwaniu
na test czcionki ani o całkowitym braku importerów widoków. Po synchronizacji
README lokalna paczka v24 ma 3 553 549 B, SHA-256
`0f7177c1fb59090174935eb484d567fc44e212eacc77c4eabfa49b33d076dd0b`,
md5 `6bf09f2ffac900971faae08de1505bdc`; `sceny.zip` i `widoki.zip` są bez zmian.
Nie wykonano ponownego wgrania na Drive. Szczegóły: `LIMITY_Z.md` §30.

**Granice walidacji:** nie jest to test pełnego przetłumaczonego ISO ani
niezależny test PCSX2 w sandboxie. Dla pipeline’u HD nadal obowiązuje wybrany
wariant D, brak nowych kandydatów oraz `complete=false` i
`runtime_validated=false`; raport właściciela o teście gry pozostaje osobnym
dowodem. Aktualny stan: [`STATUS.md`](STATUS.md) i
[`HD_ROADMAP.md`](HD_ROADMAP.md).

**Kontrola po synchronizacji (2026-12-29):** `py_compile` buildera i narzędzia
przepakowującego przeszedł; CRC wszystkich trzech archiwów ZIP przeszły, a
README w `plik_dla_tlumacza.zip` jest identyczny z plikiem w `build/`.
Zestaw bez modułów graficznych: **103 testy OK, 6 pominiętych**. Pełny
`unittest discover` wykonał 108 testów, ale 5 modułów tekstur nie zaimportowało
się z powodu braku `numpy` w środowisku; nie jest to wynik testu PCSX2 ani
walidacja pipeline’u HD.

## 2026-12-29 — naprawa brakującej narracji prologu, pakiet v25

**Potwierdzone (źródło i ekstrakcja):** właściciel zgłosił, że narracji nie ma
w plikach dla tłumacza. Pobrany plik `MtV_ProS.BIN` z Drive, id
`1GPwalTnBR8bJ-TpTFeQMT1UwEMG4k1UF`, 9 056 B, SHA-256
`47999cb2994d9775a68ecca49ebe3e5f73c0118b92168a6ba577f836886e1b5a`, zawiera 14
rekordów BanLZ i **28 pól `rawt`** w rekordach 1–12. Format pola: `rawt` + 4 B
little-endian + CP932. Rekordy 13–14 nie zawierają `rawt`. Po połączeniu
kontynuacji zdań powstało **19 elementów**, każdy z polami `JP:` i `PL:`.

**Potwierdzone (dostarczony pakiet):** nowy członek `widoki.zip` to
`00_narracje_prologu.md` (13 411 B, 19 JP/PL). Finalny `plik_dla_tlumacza.zip`
v25 ma **3 558 730 B**, SHA-256
`3be4b3a36de7ead4b6783a0cbcbe3d55a3f0abfb8ca8310bb3d911ec116d7e20`, md5
`0bde22f26cc0c7d05f17648e2acbb740`. Liczba pól `PL:` wynosi **97 804**
(68 220 sceny + 29 584 widoki). `sceny.zip` oraz wszystkie 12 dotychczasowych
członków `widoki.zip` zachowują bajty z v24; dodano tylko nowy plik narracji.
Diagnostyczna pełna przebudowa, która zmieniała inne widoki, nie została użyta
jako finalny artefakt.

**Potwierdzone (Drive):** wgrano `plik_dla_tlumacza_v25.zip`, id
`1hWS9OnGB3-IjFhNw324dKwYbTG-n7jzZ`, do folderu `SRWZ`. Pobrany artefakt jest
bajtowo identyczny z lokalnym; CRC ZIP przeszedł. Szczegóły pomiaru: `LIMITY_Z.md`
§31.

**Testy:** test rzeczywistego źródła porównuje renderer z 28 pól z dostarczonym
plikiem; pełny `unittest discover`: **161 testów OK, 1 pominięty**.

**Granice walidacji:** nie ma jeszcze importera zapisu dla `MtV_ProS.BIN`, nie
wykonano testu PCSX2 dla nowej narracji i nie deklarujemy kompletności dekodowania
całego ISO. Pliki źródłowe i pobrany ZIP pozostają w ignorowanym `google_drive/`;
kod, test i pakiet tekstowy są przeznaczone do repozytorium.

## 2026-12-29 — reprodukcja historycznego łańcucha v20–v24

**Potwierdzone (diagnostyka bajtowa):** z archiwalnego `widoki.zip` v20 oraz
historycznych wersji `add_spirits_to_package.py` i repacka odtworzono kolejno
v21, v22, v23 i v24. Każde odtworzone archiwum ZIP jest bajtowo identyczne z
archiwalnym; dla v24 SHA-256 wynosi
`955ddff9ef74dd0a60d1241bfa76c8a3fb3697b7dd45aafec04f6d49a07c1a4e`.
Jest to replay inkrementalnej ścieżki wydań, nie dowód reprodukcji surowego
buildera z ISO.

**Potwierdzone (rozdzielenie przyczyn):** po historycznym repacku v23 z tabelą
`spirit_table.json` pliki `04`, `07` i `11` są bajtowo zgodne z v24.
W `02` wszystkie 24 035 elementów i slotów `PL:` są zgodne; różni się nagłówek.
Jego cztery dodatkowe linie odtworzono sekwencją przejść korekty `M → M → S`
dla wariantu notatki z rzeczywistymi znakami nowej linii, a następnie kanonicznej
notatki. `05` i `06` pozostają różne po repacku, ponieważ wydania używały
inkrementalnych kroków aktualizacji spiritów, a nie samego surowego buildera.

Szczegóły, hashe wszystkich kroków i granice replayu:
[`V24_REPRODUCTION.md`](V24_REPRODUCTION.md). Nie zmieniono pakietów v24/v25,
nie wykonano uploadu Drive, importera ProS ani testu PCSX2.

---

## Import zewnętrznego pakietu HD v1.4 (2026-12-30)

Poniższe wpisy pochodzą z dostarczonej przez właściciela paczki `srwz-hd-v1.4.bundle`. Są zachowane jako historia pracy zewnętrznego modelu. Raporty uruchomień w grze i na komputerze właściciela nie są niezależnym testem PCSX2 ani Windows w tym sandboxie; przed zmianą zatwierdzonego pipeline’u trzeba je ponownie ocenić.

## 2026-12-29 — kodowanie bitmap rozwiązane, narzędzie HD v1.0

Źródło: ISO właściciela otwarte tylko do odczytu na jego komputerze. Archiwa mają te same
SHA-256 co we wcześniejszych wpisach (`SLPS_258.87` `6c4c81c4…9b50`, `VT1.BIN` `9b380618…a4964`,
`TWP.BIN` `3a602fdc…9d4c3`, `KVMDATA.BIN` `cd469075…f9a8`).

- Przyczyna wcześniejszych 0 dopasowań w `TWP.BIN`: suma liczona z liniowego payloadu, bez
  odwrócenia transferu PSMCT32.
- Lista koreańska: 1897/1964 obrazów znalezionych, 1883/1964 także z paletą. Braki: 67 bez obrazu, 14 bez palety.
- Zrzuty PCSX2: 38/38 sprawdzanych tekstur 8-bitowych identycznych w RGBA.
- Katalog: 4622 pozycje, wszystkie odczytane z ISO ze zgodną sumą obrazu i palety. Ponowna budowa
  przez `zbuduj_katalog.py`: 0 różnic, 112 s.
- Próby bez wyniku: sklejki dwóch obrazów 512x256 w 512x512; mieszanie pasów dwóch obrazów z jednego rekordu.
- Upscaling D: 32/32 tekstur paczki startowej, ok. 19 s na obraz na CPU i5-1345U (maszyna wirtualna, 4 wątki).
  RGB wobec `srwz_realesrgan.py` dla `f4c08d23bdcce611…`: 41 pikseli różnych o 1 poziom; alfa celowo ograniczona do 128.
- Nie wykonano: testu w PCSX2, uruchomienia BAT na Windowsie, pełnego upscalingu.

Opis: [`KODOWANIE_TEKSTUR.md`](KODOWANIE_TEKSTUR.md).

## 2026-12-29 — narzędzie HD v1.1: gładkie kontury

Uwaga właściciela: ząbki na granicy obrazu i przezroczystości. Przyczyna: alfa 0/128 skalowana Lanczosem.
Od v1.1 alfę powiększa model D. Paczka startowa 32/32 policzona ponownie. Porównanie koloru z D: arkusz mecha
`5bf36a66…` 0 różnic; portrety liczone w jednym przebiegu: 0,03–0,05% widocznych pikseli różni się o ponad 16 poziomów.
Nie sprawdzono w grze.

## 2026-12-29 — narzędzie HD v1.2: cut-iny, UI, tła walk, efekty

Właściciel potwierdził w PCSX2 paczkę startową v1.1 i poszerzył zakres o wszystko poza czcionką i tłami dialogów.
Rozszyfrowano wybór obrazu i palety w `TCI`/`TWP`/`TRB` oraz `TBG`, a także palety UI w `KVMDATA`.
Katalog: 6397 pozycji (nowe: 696 cut-inów, 306 UI, 773 tła), wszystkie z poprawną sumą kontrolną z ISO.
Nowy tryb `--zrzuty` dla efektów i ekranu tytułowego: 95/100 zrzutów właściciela przyjętych, 5 jednorazowych odrzuconych.
Paczka startowa v1.2: 16 tekstur policzonych i obejrzanych. Czeka na test w grze.

## 2026-12-30 — narzędzie HD v1.3: karta graficzna i kontrola na pełnej sesji

Właściciel zgłosił, że paczka v1.2 nie podmienia tekstur. Zrzut 637 plików z tej konfiguracji zawiera 15 z 16 nazw z paczki oraz 30 z 32
nazw z działającej wcześniej paczki v1.1. Pierwszy wniosek („PCSX2 nie wczytał żadnej podmiany”) był błędny: oparto go na kodzie
2.9.144, a właściciel używa 1.7.28 i potwierdza, że część podmian się wczytała. Test z 228 zabarwionymi teksturami (1x zielone, 4x różowe),
jedynymi w `replacements`: na wszystkich opisanych ekranach wczytały się oba rozmiary. Nazwy i format są więc poprawne. Drugi
test (74 pliki 4x z paczki v1.3, zabarwione na niebiesko): właściciel potwierdza, że się wczytały i widać 4K. Przyczyny braku podmian
z v1.2 nie ustalono; właściciel podejrzewa sam emulator i zamknął temat. Wyjątek: `f8a74f30…` (tło menu) ma w tle resztki pamięci i zastąpiła je stała
wersja `348abb38…`.
Dodano 60 par UI, Vulkan przez ncnn i test poprawności karty. Katalog: 6457 pozycji, wszystkie z poprawną sumą z ISO.
Wynik na komputerze właściciela (Windows 10, GTX 1080): wszystkie cztery tryby Vulkan nie działają (Python się zawiesza, komunikat
„Failed to create DXGI factory”), DirectML nie startuje z braku `dxcore.dll`. Program poprawnie przeszedł na procesor, 12,5 s na przebieg.
Opcja `--cpu` pomija próby karty.

## 2026-12-30 — import zewnętrznego instalatora HD v1.4

> Wpis historyczny: opisuje stan importu przed późniejszą decyzją właściciela
> z tego samego dnia. Aktualna decyzja — jedyna zaakceptowana ścieżka `hd/` —
> jest zapisana w następnym wpisie poniżej.

**Potwierdzone (źródło):** pobrano `SRWZ/srwz-hd-v1.4.bundle` z Drive, id
`1CKFR8vHCSodekszwb8sm0GrDmHSo3gcb`, 16 872 829 B. SHA-256
`1bda6ac75517b31be0afc2b80410299c2ce1d73472eb1ed73b8ba561d6256393`, MD5
`bf5cbb40e9f774c3ab4e71ae0ef1be5c`; sumy zgadzają się z metadanymi Drive.
`git bundle verify` przeszedł po pobraniu wymaganego commita bazowego
`9ff344e30919a25558b078483e6964209d39da09` z `origin`. Plik bundle pozostaje
w ignorowanym `google_drive/`.

**Potwierdzone (import):** do `hd/` dodano 16 plików zewnętrznej implementacji
v1.3, a także `docs/KODOWANIE_TEKSTUR.md` i `tests/test_srwz_hd.py`. Katalog
ma 6 457 unikalnych pozycji (2 522 portrety, 1 883 mechy, 217 portretów
bitewnych, 696 cut-inów, 366 UI, 773 tła). Model ONNX jest bajtowo identyczny
z `model/RealESRGAN_ANIME_6B_512x512.onnx`; SHA-256
`497d31b68ab348dc64e2319791f87d06f1d7548c61d7058b51aaafa4950818a7`.

**Potwierdzone (testy sandboxowe):** `py_compile` importowanych skryptów OK;
testy `test_srwz_hd`: **14/14 OK**; pełny `unittest discover`: **181 testów OK,
8 pominiętych**. Rzeczywista inferencja ONNX na syntetycznym czarnym obrazie
512×512 dała wynik **2048×2048, uint8, wartości skończone** (min 0, max 3); to
smoke test modelu, nie walidacja jakości ani tekstur z gry. Nie wykonano
rzeczywistego ISO, Windows BAT ani niezależnego
testu PCSX2. Wpisy zewnętrznego modelu powyżej zachowują raporty właściciela,
nie są niezależnym dowodem sandboxowym. Nie zmieniono automatycznie decyzji
D/Lanczos; `complete=false` i `runtime_validated=false` pozostają do czasu
odpowiednich dowodów. Szczegóły: `HD_EXTERNAL_IMPORT_2026-12-30.md`.

## 2026-12-30 — właściciel zatwierdził importowaną ścieżkę HD jako jedyną poprawną

**Sprostowanie decyzji:** właściciel wskazał, że importowana implementacja nie
jest „dodatkową ścieżką HD”, tylko **jedyną poprawną i zaakceptowaną ścieżką**.
Wcześniejsze próby Areny zakończyły się niepowodzeniem, bo żaden model Areny
nie zdołał napisać poprawnej ekstrakcji raw tekstur. Stare ścieżki i wariant
D/Lanczos są historią, nie aktywnymi alternatywami. Importowana wersja v1.3
(paczka v1.4) zawiera **poprawiony upscaling D**, dodatkowo upscalujący krawędzie
rysunku na łączeniach obrazów z przezroczystym tłem oraz skalowanie alfa modelem.

**Potwierdzone (dowód właściciela, 2026-12-30):** cała ścieżka została
przetestowana na **Windows i PCSX2 z grą**, działa poprawnie, a całość została
wizualnie zaakceptowana jako pięknie upscalowana. Zapisujemy `runtime_tested=true`
i `owner_reported_game_test=true` dla tej ścieżki;
`independent_runtime_validation=false`, ponieważ
niezależny test PCSX2 nie był wykonany w sandboxie. `complete=false` dotyczy
jedynie niezależnego audytu kompletności katalogu 6 457 pozycji, nie raportowanego
testu runtime. Nie generujemy kolejnych kandydatów. Dokumentacja projektu została
zsynchronizowana z tą decyzją; szczegóły w `HD_EXTERNAL_IMPORT_2026-12-30.md`.

## 2026-12-30 — PL1 source-bound checkpoint i fail-closed mówców

**Potwierdzone (kod i testy):** dodano `tools/build_pl1_plan.py`,
`tools/build_pl1_reading.py`, `tools/pl1_resolver.py` oraz
`tests/test_pl1_resolver.py`; poprawiono parser wieloliniowych pól JP/PL w
`tools/apply_pl_translation.py`. Surowe wskaźniki są diagnostyką, a resolver
wymaga jawnie zatwierdzonych `validated_links`; bez nich zwraca
`unvalidated_speaker_links` i nie przypisuje nazwy.

**Potwierdzone (dane źródłowe):** zwrotka `Z_PL1.zip` ma SHA-256
`615adfabcefcdb7d521a6a671b964d1dcac4663f5d1b3f819439fe88b1e9df0a`; `stage.bin`
ma SHA-256
`9c56d42f96df7b409ccf468b24412322ed627b9cbbd656864818a404d89240dc`.
Test in-memory na jawnie wskazanych wejściach: **14 212 wpisów powiązanych,
0 błędów wiązania źródła**; plan zawiera **13 700 wierszy** i jedną znaną
kwarantannę (scena 31, element 363, `rec=28`, `off=69840`, różna liczba `$n`).
Kontrola `(file, scene, element, rec, off, PL)` nie wykazała braków ani zmian;
dodatkowy wypełniony wpis odpowiada tej kwarantannie. Słownik ma 288 wpisów
aliasów z metadanymi `postać:` i unikalnymi kluczami `(JP alias, owner)` — to
nie jest dowód własności COMPDATA/ZKN.

**Potwierdzone (testy sandboxowe):** pełne
`.venv-test/bin/python -m unittest discover -s srw-z-translation/tests -v`:
**189 testów uruchomionych, OK, 2 pominięte**. Pięć nowych testów sprawdza
fail-closed, zakres zatwierdzonych linków, wyjątek narracji i dokładnych
właścicieli aliasów. To testy narzędziowe, nie test PCSX2.

**Granice:** `reading/`, `srwz_czytanki_PL1.zip`, `patch-plan.json` i
`quarantine.json` są dołączone jako prowizoryczne, niezatwierdzone artefakty
handoffu, nie jako akceptowany patch lub czytanka. Nie wykonano patcha obrazu ani
runtime PL1; własność wskaźników i zachowanie w grze nadal wymagają walidacji.
Binaria ISO pozostają poza Git. Kopije surowych diagnostyk PL1 są w
`diagnostics/pl1/` z README oznaczającym je jako prowizoryczne. Historyczny zrzut
`reading/pl1-after/` również jest dołączony jako niezatwierdzony handoff; nie jest
obecnym outputem fail-closed resolvera. Szczegóły: `PL1_SOURCE_BOUNDING.md`.

## 2026-12-31 — działający patcher ISO i Czytanki PL2

- Zbudowano `tools/srwz_build.py` i uruchomiono wynik w emulatorze Play!: od startu do początku drugiej misji Randa,
  początek trasy Setsuko, opcje i zapis mapy na kartę pamięci. PCSX2 nie był uruchamiany.
- Przyczyna braku efektu wcześniejszych prób: gra czyta pliki przez `VMAP.DAT`, a nie katalog ISO.
- Znaleziona i naprawiona awaria: polski typ krwi dłuższy niż 7-bajtowe pole zawieszał ekran nazwiska.
- Paczka rozpakowana w osobnym folderze daje to samo ISO co repo (SHA-256 w `PATCHER.md`).
- Tablica uzbrojenia maszyn odczytana z kodu gry; dopasowanie po kolei było błędne dla 395 z 806 maszyn.

## 2026-12-31 — import `srwz-patcher-v1.2.bundle` do repozytorium

**Potwierdzone (paczka):** Drive ID `1s8EERKF7hp-mZ2vKFGsFy3Rmy0WAdZ51`, 1 608 547 B,
MD5 `65f460efd1472cc96be5da17ea19a1f2`, SHA-256
`4237e8311d4e20026e728d716970afe3d4b7f28ffc0176953cb3bbbcb2e39512`.
`git bundle verify` OK; baza `ecfbadee…`, head `88e517f2…`. Cztery commity
wciągnięte fast-forwardem na gałąź sesji (PR #54).

**Potwierdzone (sandbox):** `py_compile` nowych skryptów OK;
`tests/test_srwz_patcher.py` **19/19 OK**; pełny
`.venv-test/bin/python -m unittest discover -s srw-z-translation/tests`:
**213 testów OK, 9 pominiętych**. ISO/Play!/PCSX2 w sandboxie nie uruchamiano.

**Granice runtime:** test Play! z paczki to raport zewnętrznego agenta, nie
właściciela i nie niezależna walidacja sandboxowa. PCSX2 nadal niepotwierdzone.
Szczegóły: `PATCHER_EXTERNAL_IMPORT_2026-12-31.md`.

## 2027-01-01 — scroll narracji (MtV_ProS) nadal szarpie w PCSX2 właściciela (patcher v1.6)

**Raport właściciela (owner-reported, PCSX2):** po zainstalowaniu paczki 1.6
scrollowany tekst narracji nadal jedzie małymi skokami („jak po ząbkach”), a
nowe zdania pojawiają się w połowie ekranu zamiast od dołu. Obie wcześniejsze
poprawki (v1.5: długości bloków `text`/`scrl`; v1.6: przełamanie dokładnie jak
JP + przeliczenie podróży scrolla) nie dały efektu. Brak niezależnego testu
sandboxowego (brak emulatora PCSX2/Play! w sandboxie); wnioski poniżej są
z pomiarów na plikach gry i kodu patchera.

**Potwierdzone (pomiar na prawdziwym `MtV_ProS.BIN` z Drive, id
`1GPwalTnBR8bJ-TpTFeQMT1UwEMG4k1UF`, 9 056 B, SHA-256 zgodny z §31 LIMITY):**

- Scrollowane rekordy to 1, 2, 4, 5, 6, 8 (po jednym polu `rawt` i jednym
  chunksi `scrl`); rekordy 3, 7, 9–12 nie mają `scrl` (paginowane ekrany).
- Blok `scrl` zawiera `modi` prop. 4 (param. 128), `modi` prop. 10 (podróż,
  i32 @+10), `clip` (i16 x=−252, y=−h/2, w, h) oraz — w rec. 1, 2, 8 — parę
  `actv`+`modi` 8/9. Wzór podróży z v1.6 `-(linie*12 + clip_h)` zgadza się
  z oryginałem JP we wszystkich 6 rekordach (np. rec1: 46 linii, clip_h=168,
  modi10=−720).
- **Poprawka scrolla z v1.6 jest konstrukcyjnie no-op:** `_pros_reflow`
  zachowuje dokładnie liczbę linii JP, więc `_pros_scroll` przepisuje tę samą
  wartość, którą przed chwilą sprawdził. To tłumaczy brak efektu tej części.
- Wewnątrz rozpakowanego rekordu nie ma pól z bezwzględnymi offsetami do
  chunków po `rawt` (przeszukanie wartości u16/u32 = offsety `text`/`rawt`/
  `scrl`/`clip`/koniec rekordu: trafia tylko samo pole długości `rawt`).
  Patcher zmienia w rekordzie poza payloadem `rawt` tylko: długość bloku
  `text`, pola +12/+16 (=długość−32) i pole vpro +56 (+= delta). Ogon od
  `scrl` do końca rekordu jest bajtowo identyczny z JP.
- PL w v1.6 jest kodowane wyłącznie 2-bajtowymi kodami MENU atlasu
  (`encode_pros`), więc pola rekordów rosną (rec1: 1489→2692 B, rekord
  1824→3027 B po rozpakowaniu; cały plik 9056→10640 B skompresowany).
  Liczba linii i szerokości wg `cols()` mieszczą się w budżetach JP
  (rec1 max 39/42), więc wg modelu zespołu v1.6 soft-wrap nie powinno być.

**Hipotezy (niepotwierdzone pomiarem w emulatorze):**

1. Model szerokości z v1.6 nie odpowiada temu, jak viewer `vpro` mierzy
   tekst: upstream retro-trans (ich `patch_mtvpros.py`, przetestowane)
   koduje narrację EN jako ASCII 1-bajtowe (litery), pełnoszerokie
   `.`/`0–9:;<=>` (0x2E–0x3D) i liczy kolumny: ASCII=1, >0x7F=2. Nasz
   patcher nie instaluje hooka pen-1 advance (ADV2 z `patch_hwfont.py`),
   więc nie wiadomo, czy measure viewera liczy nasze kody MENU po 12 px
   czy po pełnej szerokości — soft-wrap co drugiej linii dałby dokładnie
   objawy właściciela (skoki przy przewijaniu, zdania w połowie ekranu).
2. Rozmiar rekordu i przesunięcie chunksi `scrl` (upstream świadomie trzyma
   bajtowy rozmiar pól i offsety rekordu, dopełniając spacjami; ich
   wcześniejsze wersje z przesunięciami zawieszały grę).

**Plan (v1.7, do sprawdzenia przez właściciela w PCSX2):** przejść na
kodowanie upstream dla narracji (ASCII 1 B, polskie litery kodami MENU,
0x2E–0x3D pełnoszerokie), dopełniać każde pole spacjami do oryginalnego
rozmiaru bajtowego (nie mieści się → pole zostaje po japońsku), budżet linii
liczyć modelem upstream. Rekordy zachowują wtedy rozmiary JP.

**Wdrożone w patcherze v1.7 (2027-01-01):** `encode_pros` koduje narrację
jak upstream — ASCII 1 bajtem, polskie litery bajtem `DIALOG_PL` (Ó/Ś kodem
MENU, bo ich bajty `<`/`=` są kodami sterującymi viewera), znaki 0x2E–0x3D
pełnoszerokie; `pros_width` liczy szerokości modelem upstream; `build_pros`
dopełnia każde pole spacjami do oryginalnego rozmiaru bajtowego i nigdy nie
powiększa pól ani rekordów (`_pros_scroll` zostaje, ale przy równej liczbie
linii przepisuje tę samą wartość JP). Wynik na prawdziwym pliku: po
rozpakowaniu wszystkie 14 rekordów ma rozmiar JP i jest bajtowo identyczne
z oryginałem poza payloadami `rawt`; 26/28 pól po polsku, 2 pola (rec7,
rec11 f1–f2) zostają po japońsku, bo polski tekst nie mieści się w rozmiarze
JP (raport `pros_nie_miesci`) — ich skrócenie wymaga nowej zwrotki tłumacza.
Testy: 163 OK (2 skipped). **Status: czeka na sprawdzenie właściciela
w PCSX2** — sandbox nie ma emulatora, runtime nie jest potwierdzony.

**Uzupełnienie 2027-01-01 (na polecenie właściciela — żadnych pól po
japońsku):** dwa ostatnie pola skrócone po polsku z zachowaniem sensu
i zapisane w `translations/pl3/widoki/00_narracje_prologu.md` (oraz lustro
pl2): rec7 „Pierwszy rok multiświata (MC 00). Pół roku po Break the
World…” (usunięte „ery” i jedna kropka eliptyczna; JP 多元世紀元年 =
pierwszy rok multiświata) oraz rec11 f1–f2 „Second Break zmienił też
Strefę Kolizji, która dzieli Ziemię od kosmosu.” (zmienić zamiast
odmienić). Pomiar na prawdziwym builderze: rec7 koduje się w dokładnie
139/139 B budżetu JP, rec11 f1 42/42 B i f2 32/40 B; `pros_nie_miesci`
puste, wszystkie 28 pól po polsku (plik wyjściowy 9136 B skompresowany,
rekordy po rozpakowaniu bez zmian rozmiaru). Wciąż bez testu w emulatorze
po stronie sandboxu — scroll nadal do potwierdzenia przez właściciela
w PCSX2.

## 2027-01-01 — v1.7 DUŻO gorsze (raport właściciela, PCSX2) → v1.8 cofa kodowanie

**Raport właściciela (owner-reported, PCSX2, patcher v1.7):** prolog Randa,
pierwszy akapit („Era, w której z Ziemi…”) pokazuje się poprawnie do
fragmentu „coś od nowa.”. Kolejny akapit zamiast pojawiać się ~20 px nad
dolną krawędzią ekranu (litery stopniowo, częściowo) zaczyna się od samego
dolnego marginesu; pokazuje się do fragmentu „którą sami stwor” i koniec —
potem nic, cały tekst dojeżdża do połowy ekranu i dopiero wtedy dopisuje
się „zyli. Reszta (…)” do końca wersu; każdy nowy wers dopisuje się do
poprzedniego, pojawiając się nagle w połowie ekranu po czasie. Góra tekstu
nie znika płynnie na górze, tylko nagle po jednym wersie w 1/3 ekranu od
góry. Wskazówka: problem dotyczy rekordu 2 (vpro 2), pierwszego akapitu
pola — dokładnie tam, gdzie v1.7 zmieniło kodowanie (ASCII 1 B,
DIALOG_PL, padding spacjami) i model szerokości reflow.

**Działanie:** v1.8 cofa `encode_pros`/`build_pros`/`_pros_reflow` do
zachowania v1.6 (kody MENU, pola rosną, szerokości `cols`), zostawia
skrócone teksty rec7/rec11 (wszystkie 28 pól po polsku). Pomiar: plik
10640 B, `pros_nie_miesci` puste. To jest powrót do stanu „mniej złego”,
nie poprawka: v1.6 nadal szarpał. Dalsza diagnoza: analiza maszynowa
viewera vpro w ELF (funkcja przy 0x209400, measure 0x2212B0,
draw-segment 0x220DB0) — jak viewer paginuje/mierzy tekst i dlaczego
kodowanie/padding rozjeżdżają go inaczej.

**Start analizy maszynowej (2027-01-01):** viewer prologu woła measure
`0x2212B0` z `0x209760` (a0=tekst, a1=kontekst graficzny, a2/a3/t0=bufory
wyjściowe); wynik drugiej funkcji `0x220F70` dokłada się do pola +0x26
struktury vpro (prawdopodobnie wysokość budowanego obrazu tekstu).
W measure widać klasyfikację szerokości po pierwszym bajcie:
`< 0x80 → 0x40`, inaczej `0x80` (0x221378–0x22139C) — tj. viewer mierzy
nasze bajty ASCII/DIALOG_PL jako połówkowe, znaki dwubajtowe jako pełne,
niezależnie od advance rysowania (nasze hooki pena). To wzmacnia hipotezę
measure-vs-draw powodującą rozjazd układu (pozycja wjazdu akapitów,
„frontier” rysowania w połowie słowa). Następne kroki: pełna analiza
pętli layoutu viewera (0x209420–0x2097A8) i możliwy hook wyrównujący
measure z rysowaniem dla kodowania MENU; do tego czasu obowiązuje
kodowanie v1.6/v1.8.

**Przyczyna znaleziona i naprawiona w v1.9 (2027-01-01): pen-1 blita =
alokator slotów cache glifów.** Upstream `patch_hwfont.py` (build_adv2)
dokumentuje wprost: stockowe advance 0x18/glyph przy liniach dłuższych
niż rząd slotów (504 jednostki ≈ 21 glifów) przepala 2–3 rzędy na linię
i alokator wyczerpuje cache po ~25 liniach. Nasz `patch_elf` instalował
wszystkie hooki fonta (BHOOK/SADV/F2/ITALIC/MHOOK), ale **nie ADV2 na
pen-1 (0x13AAE8)** — dialogi i menu (krótkie linie) tego nie widzą,
narracja prologu (bloki po 46 linii × 42 glify) tak: stąd zatrzymanie
rysowania w połowie słowa („stwor”), dopisywanie reszty po scrollu do
połowy ekranu, wersy pojawiające się nagle w połowie ekranu i góra
znikająca skokami po jednym wersie (ponowne użycie slotów kasuje starsze
glify). v1.9 dodaje `_adv2` w `srwz_font.py` (advance 12 dla kodów
CODE/MENU atlasu i SPACE, reszta bez zmian; slot w cave CAVE+0x440 za
bhookiem — cave nie może rosnąć, plik ELF kończy się 24 B po cave).
Zweryfikowane na prawdziwym SLPS_258.87: patch_elf składa się, 0x13AAE8
= jal do cave, 0x13AAEC nop, kod ADV2 zgodny z upstream. **Status: czeka
na test właściciela w PCSX2** (prolog Randa, akapit 2 rekordu 2).
Kodowanie narracji zostaje w v1.9 jak w v1.8 (MENU); jeśli scroll nadal
będzie niedoskonały, kolejnym krokiem jest powrót do kodowania v1.7
(ASCII) przy już poprawionym pen-1.

**v1.9 odrzucone po teście właściciela (2027-01-01, screenshot):** hook ADV2
na pen-1 zmasakrował czcionki w scenach (glify próbkowane z połówek cudzych
komórek, łacina przemieszana ze znakami CJK), a w scrollu po dwóch akapitach
wszystkie czcionki powiększyły się 2x i dalej linie wskakują w połowie
ekranu. Halving advance alokatora slotów jest w naszym pipeline
stamp/FHOOK nieprawidłowy mimo działania u upstream (ich glify to pełnoszerokie
kody łacińskie ze stampowaniem destW=12 w BHOOK). **v1.10 wycofuje instalację
ADV2** (funkcja `_adv2` zostaje w kodzie, niehookowana); przed ponowną próbą
wymagana analiza pętli flush blita (0x13AA00–0x13AB90): jak pen-1, kopiowanie
komórki do cache i FHOOK dzielą geometrię glifu w naszym układzie.

**v1.11 (2027-01-01): hipoteza flipu strony cache.** Pełna lektura pętli
blita 0x13A290 (fetch 0x13A5E8, alokator 0x13AA20, emit 0x13AB20): pack jest
normą — direct mode tylko dla kodów 0x824F–0x8258 i spacji 0x8140; cała
reszta (w tym nasze kody MENU i JP kana) alokuje slot w cache 504x480
(stride 24, 21/rząd), przy SLOT_Y>=0xF0 flipuje na drugą stronę (vertex+0x11
0x24->0x2C, srcY-0xF0), a przy SLOT_Y>=0x1E0 glif znika (brak vertexu).
Pen-1 (0x13AAE8) to wyłącznie kursor pakowania dest — halving go w v1.9 bez
zwężenia kopii (flush copy jest 24 px niezależnie od FHOOK/IHOOK, które
tną tylko quad rysowania) dał kompozyty ze screenshotu. JP w prologu prawie
nie flipuje (packuje tylko 0x81xx), PL flipuje po ~210 glifach (~10 linii,
~2 akapity) — dokładnie granica z raportu właściciela. v1.11: `_fliphook`
(0x13AAB4) wymusza stronę A (srcY=SLOT_Y, bajt 0x24), `_wraphook` (0x13AA2C)
zastępuje znikanie glifu zawinięciem piór do 0. ADV2 nadal wyłączony. Testy
165 OK. **Czeka na test właściciela w PCSX2: jeśli czcionki menu/scrollu
będą identyczne jak v1.10, a skok po dwóch akapitach zniknie — hipoteza
potwierdzona; jeśli późne linie będą śmiecić — cache jest dwustronicowy
i flip trzeba cofnąć.**

**Raport właściciela v1.11 (2027-01-01, PCSX2 + screenshot):** czcionki
spowrotem OK (jak v1.10), ale scroll nadal zły: kolejne wiersze wskakują
coraz wyżej / z coraz większym opóźnieniem zamiast pojawiać się pod ekranem
i jechać w górę; screenshot łapie 5. linię uciętą w połowie słowa. Hipoteza
flipu strony cache NIE jest przyczyną (czcionki zdrowe, objaw bez zmian).

**Analiza maszynowa architektury viewera (2027-01-01, pełny ELF):**
viewer vpro NIE paginuje i nie ma żadnego timingu linii. `measure`
(0x2212B0) rysuje CAŁE pole naraz drawsegiem (0x220DB0) token po tokenie
(token = tekst do bajtu 0x0A, splitter 0x221030, SPLITBYTE=0x0A stała
w .data pod gp-0x7E9C; brak fałszywych LF w parach MENU PL — drugi bajt
kodów 0x85xx jest zawsze >=0xA0). Dispatch 0x225290 seeduje pióra per
segment (0x139E20 pozycja, 0x139E90 tekst, klasa 0x40/0x80 do CTX+0x54)
i woła blit 0x13A290; PEN1 (kursor slotów) resetuje tylko wrapper
0x13A000 (na końcu zapisuje PEN1/PEN2 do odłożonych CTX+0xC/0xE, 0x13A260
je przywraca). Scroll to animacja gotowego sprite'a tekstu kluczami
`modi` (interpolacja 0x1D5130). Render pola = build raz przy utworzeniu
obiektu (0x1D87xx: slot 8 reset + slot 0 render). Wniosek: objaw „linii
z coraz większym opóźnieniem" nie może pochodzić z paginacji ani
geometrii — zostaje koszt budowy/przerysowania proporcjonalny do liczby
glifów.

**Koszt budowy PL vs JP:** _bhook stemplował kształt KAŻDEGO glifu przy
każdym renderze (pętla 24 wierszy x 6 par); JP idzie ścieżką „obcy" bez
stempla. Pole narracji PL to ~1800 glifów (rec1 2692 B) wobec ~800 JP.

**v1.12 (2027-01-01): cache stempli w _bhook.** Maska bitowa 192 glifów
w cave (CAVE+0x508, 24 B + magic "PLM1", lazy-init) + sentynek 0xA7
w bajcie 287 komórki czcionki (pętla stempla pisze tylko bajty 0-6
wiersza; reload czcionki przez grę kasuje sentynek -> ponowne
stemplowanie). Glif z ustawionym bitem i sentynkiem pomija pętlę.
Koszt rendera pola spada z ~1800 stempli do <=192 + ~1800 testów maski.
Flip/wrap z v1.11 zostają (czcionki OK, nieszkodliwe). ADV2 nadal
wyłączony: kopia master->cache (SIMD w passach 0x13AD70/0x13B230) kopiuje
pełną komórkę 24 px, więc stride 12 bez zwężenia kopii nadal dałby
kompozyty jak v1.9. Testy 166 OK (skipped=2). **Czeka na test właściciela
w PCSX2 (prolog Randa, rekord 2): jeśli linie pojawiają się płynnie spod
dołu ekranu — hipoteza kosztu stempla potwierdzona; jeśli bez zmian,
kolejny trop to koszt kopii SIMD / przerysowań sprite'a, nie geometria.**

## 2027-01-02 — sandboxowa kontrola v1.12: regresja `$at` w `_bhook`, v1.13 ją naprawia

**Kontekst:** sesja 2026-12-31/2027-01-01 (PR #56, gałąź zamknięta bez
merge'a) doprowadziła patcher do v1.12 i zostawiła go z otwartym pytaniem do
właściciela (test w PCSX2). W tej sesji praca została odzyskana fast-forwardem
na gałąź sesji (PR #58); `main` nadal stoi na v1.6.

**Potwierdzone (sandbox, emulacja MIPS — unicorn 2.1.4 w `/tmp/venv`, poza
repo):** `_bhook` w v1.12 używa `$at` jako rejestru pomocniczego (maska
stempli: `lui at,0x504C` / `ori at,0x4D31`, `lbu at,0(t9)`, `addiu at,0x7`,
`subu at,at,t5`, `srlv at,t5,at`) i **nie przywraca go na wyjściu**. Kod gry
po powrocie z hooka czyta pióro spod `$at`:

- `0x13AB44: lui at, 0x7000` (baza scratchpada przed hookiem),
- `0x13AB68/6C: B_S1/B_S2` → `jalx BHOOK` (hook),
- `0x13AB70: lh a0, 0x30(at)` — pierwsza instrukcja po powrocie, czyta
  źródłowe pióro Y.

Emulacja v1.12: po powrocie `$at = 0x2` (ścieżka listowa, w tym cache-hit),
`0x70000000` tylko na ścieżce SPACE i „obcy”. Gra czytałaby więc pióro
z adresu `0x32` zamiast `0x70000030`. Emulacja v1.11 (przed v1.12) daje
`$at = 0x70000000` na wszystkich ścieżkach — regresję wprowadził dopiero
commit v1.12 (`731f342`). Testy statyczne z v1.12 tego nie łapały, bo
sprawdzały tylko obecność sentynka i maski, nie kontrakt rejestru `$at`.

**Poprawka (v1.13):** `_bhook` kończy się `jr ra ; lui at, 0x7000` (slot
opóźnienia). Emulacja po poprawce: `$at = 0x70000000` na ścieżce listowej,
SPACE, „obcy” i cache-hit. Kod rośnie o 1 instrukcję: `BHOOK` 524→528 B,
bloki flip/wrap przesuwają się o 4 B (koniec wrap 0x78A4C8, wciąż przed
`mhook` 0x78A500), maska `CAVE+0x508` bez zmian.

**Testy:** nowe `test_bhook_przywraca_at` (statyczny: koniec `_bhook` to
`jr ra ; lui at,0x7000`; `$at` jest w hooku używany) i `test_bhook_at_emulacja`
(unicorn, pomijany gdy modułu nie ma). Pełny zestaw: **168 testów OK**
(bez unicorna 3 pominięte, w `/tmp/venv` 2 pominięte).

**Granice:** to weryfikacja w sandboxie (emulacja pojedynczego hooka, nie
całego blita ani gry); v1.13 nadal **czeka na test właściciela w PCSX2**.
Poprawka `$at` usuwa regresję v1.12; nie jest jeszcze potwierdzone, czy
sama hipoteza kosztu stempla (cache stempli) naprawia scroll narracji —
to rozstrzyga dopiero test w grze.

**Deliverable v1.13 na Drive:** `SRW/SRWZ/srw-z-translation-pl-v1.13.zip`,
Drive id `1hdFg9djaP4RmiQmuWI0rHBhuFFK6Cf8Z`, 4 228 668 B, SHA-256
`5815b9e2d237543c821dca26b574e6b20b69ad398e681504db006533c6d6e638`; odczyt
zwrotny z Drive bajt w bajt zgodny z buildem sandboxowym. Zbudowana lokalnie
(`python tools/build_patcher_zip.py`); plik jest w ignorowanym `build/release/`.

## 2027-01-02 (cd.) — test właściciela v1.13: regresja `$at` usunięta, scroll narracji nadal zły

**Raport właściciela (owner-reported, PCSX2, patcher v1.13):** czcionki i tekst
poprawne (brak śladów regresji `$at`), ale scroll narracji prologu (rekord 2)
bez zmian: wersy dopisują się coraz wyżej na ekranie, a u góry znikają
wersami zamiast wjeżdżać/wypadać przez mgłę. Dwa screeny (zał. w rozmowie):
1. od linii 1 („Era, w której…”) do ucięcia w środku wyrazu — 5 linii, ostatnia
   urwana na „lecz zawsze tworzyli coś od **n**”;
2. od linii 11 („Resztą ziem…”) do ucięcia na „…jego wróg, **Rewolu**” — też
   5 linii.

**Wniosek z pomiaru (sandbox, dane gry + piksele screenów):**
- Hipoteza „koszt stempla glifu w `_bhook`” (v1.12/v1.13) **obalona** — cache
  stempli nie zmienił zachowania scrolla.
- Rysowanie pola urywa się **na granicy znaku, nie piksela**: ostatni znak
  („n”, „u”) jest w pełni narysowany, po nim nic — to licznik znaków, nie
  obcięcie prostokątem `clip`.
- Liczba znaków od pierwszej widocznej linii do końca narysowanego tekstu jest
  **identyczna na obu screenach**: po **168 slotów glifów** (2-bajtowe kody
  MENU, spacje 0x20, bez wcięcia U+3000 i bez LF) = 139 slotów czterech
  pełnych linii + 29 slotów piątej (w 1. screenie 4×[36,38,32,33] + 29,
  w 2. 4×[34,33,35,37] + 29). W tokenach (z wcięciem i spacjami) po 170.
  Czyli frontier = stała liczba znaków **od górnej linii widocznego okna**,
  niezależnie od tego, którą linię pola okno pokazuje (1–5 albo 11–15).
- Gęstość tekstu w polu rekord 2, `rawt` 1 (`MtV_ProS.BIN`, 24 linie JP):
  JP 393 znaki (≈16,4/linia), PL 756 znaków (≈31,5/linia; 661 glifów bez
  spacji; 747 slotów, 779 tokenów). Okno `clip` ma `h=168 px` = 7 linii × 24 px.
- **168 znaków w JP to ≈10,2 linii** — więcej niż 7 linii okna, więc w
  oryginale frontier jest zawsze poniżej dolnej krawędzi okna i nikt go nie
  widzi. **W PL 168 znaków to ≈5,3 linii** — frontier wpada w środek okna,
  dlatego widać cięcie w 5. linii, a w miarę przewijania „dopisuje się” ono
  coraz wyżej (licznik liczy się od górnej linii okna, a okno przesuwa się po
  tekście razem ze scroll-em).
- To tłumaczy, dlaczego v1.7 (kodowanie ASCII) było „dużo gorsze” (jeszcze
  krótsze glify → jeszcze więcej znaków na linię), a v1.11/v1.12/v1.13 nie
  mogły pomóc: żadna z tych zmian nie dotyczyła gęstości znaków w polu.

**Konsekwencja (do decyzji, jeszcze nierozstrzygnięta):** żeby frontier zszedł
poniżej dolnej krawędzi okna przy 24 liniach, linie muszą mieć ≤24 znaki
(168/7), czyli ~576 znaków na pole — obecny przekład ma 661 glifów/756 znaków.
Alternatywy: (a) znaleźć i podnieść stałą limitu w kodzie widza (kod w ELF jest
głównie MMI/VU — capstone dekoduje go wiarygodnie tylko fragmentami; szukany
licznik 168/174 nie znalazł się w prostym przeszukaniu stałych w okolicach
`0x13A000–0x13C000`, `0x220000–0x226000`, `0x205000–0x20B000`);
(b) skrócić przekład pól narracji do budżetu ~24 znaków/linia przy 24 liniach
(decyzja/tłumaczenie po stronie właściciela); (c) sprawdzić, czy widz dopuszcza
inną liczbę linii niż JP (niezalecane bez testu — notatki upstream mówią
o zawieszeniu gry przy złej liczbie linii).

**Granice:** wszystkie wnioski pochodzą z pomiaru danych gry i dwóch screenów
właściciela; nie ma ich potwierdzenia w emulatorze po stronie sandboxu.
Nie zbudowano nowej paczki — v1.13 nadal jest wersją bieżącą.

**Trop liczbowy (niewyjaśniony):** `clip` rekordu 2 ma `h=168 px` — dokładnie
tyle, ile wynosi zmierzony frontier w slotach (168). Rekordy 4/5/6 mają
`clip h=48/48/60` px (2 linie okna). Jeśli limit to `clip_h` użyte jako liczba
slotów, to w rekordzie 4 tekst PL powinien się urwać po ~48 slotach (≈1,2
linii) — to da się sprawdzić jednym testem w PCSX2 bez nowej paczki (ten sam
v1.13): wejść w prolog do rekordu 4 i zobaczyć, po ilu znakach urywa się tekst.

**Dodatkowa obserwacja z raportu właściciela (v1.13):** „tekst nie wsuwa się
w mgłę na górze, tylko znika wersami na krawędzi górnej”. Czcionki w v1.13 są
dobre (brak regresji), więc to nie jest zepsuty sampling — to skutek tego
samego limitu: górna krawędź okna `clip` ucina wers w jednej linii (brak
strefy wygaszania w danych rekordu), a wersy wchodzą od razu w całości, bo
frontier i tak jest w środku okna.
