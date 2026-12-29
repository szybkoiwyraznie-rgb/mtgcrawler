# SRW Z — lokalny pipeline tekstur i dekodowanie

> **Aktualny kierunek:** [`HD_ROADMAP.md`](HD_ROADMAP.md) — wybrany wariant
> **D = Real-ESRGAN Anime 6B ONNX x4** dla mechów i portretów, bez nowych
> kandydatów. Poniższy dokument opisuje wspólny dekoder i historyczny wariant
> xBRZ; nie jest aktualną roadmapą D. Właściciel zgłosił test wybranego D w
> grze, ale nie wykonano niezależnego testu PCSX2 w sandboxie.

## Zakres i granice walidacji

Ten dokument opisuje narzędzia dla wznowionego, wyłącznie teksturowego zakresu
SRW Z dla PCSX2 2.9.144. Nie jest to produkcja tłumaczenia ani praca nad SRW Y.

**Potwierdzone syntetycznie:** strukturalny parser TIM2/BanLZ, adresowanie GS
4/8/16/32-bitowe, indeksowane i bezpośrednie podglądy dla PSMT4/PSMT8,
PSMT8H, PSMT4HL/HH oraz PSMCT16/24/32, hashe GS i prawdziwe skalowanie xBRZ.
**Wcześniejszy checkpoint kontroli właścicielskiej:** wybrane kandydackie
dekodowania PSMT4/PSMT8 i hashe dla konkretnych kontroli. **Niepotwierdzone:**
universalny dekoder wszystkich formatów i regionów, autorytatywne skojarzenia
TEX0/CLUT/TEXA, działanie podmian w emulatorze i kompletny pakiet 4K. Nie ma
niezależnego dowodu runtime z sandboxa. Osobny raport właściciela o teście
wybranego D w grze jest zapisany w `HD_ROADMAP.md`; nie jest to dowód dla
historycznego wariantu xBRZ ani dla kompletnego pakietu.

Stare skrypty w `tools/experiments/`, `tools/extract_upscale_all.py` i
`tools/upscale_4k.py` są historią eksperymentów. Nie należy ich używać jako
zatwierdzonego pipeline'u ani zastępować prawdziwego xBRZ przez NEAREST.

## Narzędzia

- `tools/srwz_texture.py` — parser TIM2, sekwencyjny BanLZ, adresowanie GS
  PSMT4/PSMT8 oraz 16/32-bitowe, indeksowane i direct-color podglądy,
  jawnie wybrana paleta, hashe XXH3 i nazwy podmian.
- `tools/srwz_pipeline.py` — lokalne ekstrakcja jednego kandydata, manifest,
  opcjonalne xBRZ i opcjonalne przezroczyste dopełnienie canvasu.
- `tools/srwz_realesrgan.py`, `tools/srwz_final.py` i
  `tools/build_hd_kit.py` — aktualny wariant D: model ONNX z kontrolą hasha,
  kafelkowanie, niezależna alfa Lanczos i samodzielny instalator; nie są to
  historyczne kandydaty xBRZ.
- `tools/srwz_batch.py` — batch ISO/katalogu, strukturalne widoki raw/BanLZ,
  kandydackie replacements, `report.json` i `coverage.json`.
- `tools/srwz_extras.py` — jawne mapy kategorii, jawne powiązania obraz→CLUT,
  arkusze kontaktowe i dziennik pokrycia/odrzuceń. Nie wnioskuje etykiet ani
  runtime CLUT z pikseli, nazw plików czy duplikatów.
- `tools/srwz_color.py` — opcjonalny, osobny podgląd PCSX2 Shade Boost
  (jasność, kontrast, nasycenie i gamma); nie zmienia surowych RGBA ani alpha.
- `tools/xbrz.py` + `tools/xbrz_wrapper.cpp` — budowa i wywołanie xBRZ przez C ABI,
  bez SDL i bez fallbacku NEAREST.
- `tools/gs_tables.py` — tabele GS z PCSX2 v2.9.144; źródło i licencja są opisane
  w `tools/THIRD_PARTY_NOTICES.md`.
- `tools/vendor/xbrz/` — niezmienione źródło xBRZ z `atheros/xbrzscale`
  `a2d8dce723e8fab548bf8460b46eeebfc64abca6`.

Wymagania źródłowego checkoutu: Python 3.10+, NumPy, Pillow, xxhash i `g++`
z C++17 do budowy xBRZ. Biblioteka xBRZ jest artefaktem builda w ignorowanym
`local/build/xbrz/`; loader cache'uje ją według rzeczywistej ścieżki. Samodzielny
kit Windows zawiera DLL xBRZ oraz offline wheels dla CPython 3.10–3.14 x64,
więc instalacja zależności nie wymaga sieci ani kompilatora (patrz
`../kit/WHEELS.md`).

### Zakres formatów i ograniczenia

Implementacja syntetyczna obejmuje:

- indeksowane PSMT4/PSMT8 oraz high-format PSMT8H, PSMT4HL i PSMT4HH;
- kolory bezpośrednie PSMCT32, PSMCT24 i PSMCT16 (bez dobierania palety);
- surowe bloki dla pełnych, block-aligned obrazów oraz expanded hash dla
  małych/niepełnych bloków i formatów z maską `fmsk`.

Dekodowanie i `gs_hash` przyjmują tylko bazowy obraz TIM2 z `mip == 1` oraz
ściśle spakowany, liniowy payload. `mip == 0` (rekord tylko z CLUT) i
`mip > 1` (łańcuch mipmap) są odrzucane; optional mipmap header nie jest
traktowany jako piksele. Parser strukturalny nie interpretuje mipmap.

`gs_hash` akceptuje tylko sytuację, w której wymiary TIM2 są równe
`1 << TW` i `1 << TH`. Nie zgaduje regionów, transferów ani niezgodnych
wymiarów TEX0; podgląd direct-color może je wyświetlić, ale hash takiego
obrazu jest odrzucany. Odrzucane są także nakładające się zapisy GS,
nieparzyste szerokości 4-bitowego payloadu bez osobnego kontraktu wierszy,
payloady o niezgodnej długości oraz formaty spoza listy. Dla PSMCT16/PSMCT24
hash wymaga jawnego `AlphaMode`; wartości domyślne przekazywane przez CLI są
wyłącznie założeniem podglądu, nie dowodem runtime TEXA. Parser uwzględnia
48-bajtowy nagłówek strukturalny dla `mip > 1` i odrzuca nieobsługiwany format
alignment, ale sam łańcuch mipmap nadal nie jest dekodowany. W raporcie batch
`replacement_name` pozostaje widoczna jako kandydacka nazwa PCSX2, a
`replacement_file` oznacza tylko faktycznie zapisany bezpieczny plik.
`replacement_pending` oddziela zdekodowany podgląd bez takiego pliku od rekordu,
którego nie udało się zdekodować. Pola `replacement_collision` i
`replacement_conflict` oraz `warnings` pokazują duplikaty nazw; przy różnej
zawartości wszystkie kandydaty tej nazwy są pending i zachowywane w `conflicts/`.

## Użycie

Z katalogu repozytorium (ścieżki wejściowe są przykładowe; pliki gry
pozostają w ignorowanym `srw-z-translation/local/`):

```bash
python3 srw-z-translation/tools/srwz_pipeline.py run \
  --image srw-z-translation/local/inputs/data/KvMData.bin --image-offset 0x10480 \
  --palette srw-z-translation/local/inputs/data/KvMData.bin --palette-offset 0x10480 \
  --palette-unit 1 --alpha-ta0 128 --alpha-ta1 128 --alpha-aem 0 \
  --factor 4 --output-dir srw-z-translation/local/out/control
```

Wynik zawiera `original.png`, opcjonalnie `xbrz_x4.png` i `manifest.json`.
Paleta jest kandydatem wskazanym jawnie; narzędzie nie dobiera jej automatycznie
po podobieństwie nazw, duplicate palet czy zbieżności pikseli. Wartości TEXA są
oznaczone jako założenie podglądu.

Faktor 1 zapisuje tylko oryginał. Faktory 2–6 wywołują xBRZ. Opcjonalne
`--canvas-width` / `--canvas-height` dodają przezroczyste prawo/dół bez
przeskalowania; nie udają niecałkowitego skalowania xBRZ. Na przykład
`--factor 4 --canvas-width 3840 --canvas-height 2160` tworzy canvas 4K z
przezroczystym dopełnieniem, a nie wypełniony obraz 4K. Decyzje o prawdziwym
pakiecie 4K pozostają otwarte.

### Batch: jawne kategorie, CLUT i pokrycie

Batch akceptuje dwa niezależne, opcjonalne manifesty JSON. Kategoria jest
metadataną operatora, a nie automatyczną klasyfikacją obrazu:

```bash
python3 srw-z-translation/tools/srwz_batch.py \
  --input-dir srw-z-translation/local/inputs/data \
  --output-dir srw-z-translation/local/out/batch \
  --factor 4 --category-map category-map.json \
  --palette-associations palette-associations.json
```

Przykładowy `category-map.json`:

```json
{"categories": [{"source": "KvMData.bin", "view": "raw",
  "tim2_offset": "0x1dbc30", "picture": 0, "category": "mech"}]}
```

`view` dla BanLZ ma postać `banlz[N]`. `view="*"` i `picture=-1` są jawne
wildcardami; pominięcie `picture` w kategorii również oznacza wildcard. Najpierw
wygrywa dokładny wpis, potem wildcard widoku/picture. Nieznane obrazy dostają
`category="unclassified"`.

Przykładowy `palette-associations.json` wskazuje oba końce jawnie:

```json
{"associations": [{"image": {"source": "a.bin", "view": "raw",
  "tim2_offset": "0x20", "picture": 1},
  "palette": {"source": "b.bin", "view": "raw",
  "tim2_offset": "0x40", "picture": 0},
  "unit": 0, "entries": 16, "permutation": "none"}]}
```

Dla `image` pominięcie `view`/`picture` oznacza wildcard rekordu TIM2; dla
`palette` trzeba wskazać jeden widok i jeden picture. `entries` jest opcjonalne
i jest wtedy wyprowadzane z PSM obrazu jako kandydacki wybór, nie jako dowód
runtime. Jeśli jawne powiązanie nie istnieje albo wskazany CLUT jest niedostępny,
obraz pozostaje `unresolved`; nie jest zastępowany automatyczną paletą z tego
samego rekordu. Warianty, które nie udało się zdekodować, są zapisane w
`reject_reasons`, nawet gdy inny wariant tego samego picture'a się powiódł.

`coverage.json` rozdziela **picture** od **kandydata/wariantu**: kilka palet dla
jednego TIM2 nie zwiększa `decoded_pictures`. `processing_complete=true` oznacza
tylko, że wszystkie odkryte picture były próbowane; `complete=false` i
`runtime_validated=false` pozostają przez cały strukturalny skan. `scan_complete`
nie jest dowodem kompletności gry, a zero w jednym widoku nie wyklucza tekstur w
innym kontenerze. `contact_sheet.png` i `contact_sheet.json` są opcjonalnym
arkuszem do przeglądu, nie pakietem replacementów.

W samodzielnym kitcie Windows te same opcje są dostępne przez zmienne
`SRWZ_HD_CATEGORY_MAP`, `SRWZ_HD_PALETTE_ASSOCIATIONS`,
`SRWZ_HD_CONTACT_SHEET_CATEGORY`, `SRWZ_HD_TARGET_4K`,
`SRWZ_HD_TARGET_WIDTH` i `SRWZ_HD_TARGET_HEIGHT`. Zmienne są fallbackami
po jawnych argumentach CLI (nie nadpisują ich) i są dziedziczone przez BAT;
szczegóły w `kit/README_HD.txt`.

### Kolor i PCSX2 Shade Boost

Właściciel potwierdził, że dwa testowe obrazy (`0x5a2b0` — Rand i `0x9a6f0` —
Setsuko) są poprawnymi bitmapami postaci. Ich „szary” wygląd nie jest
wykrywanym błędem strukturalnego dekodowania: PCSX2 może dodatkowo
podkręcać kolor podczas renderowania. PCSX2 v2.9.144 wykonuje **Shade Boost
po złożeniu sceny**, a loader replacement PNG kopiuje surowe RGBA. Dlatego
nie wypalamy automatycznie tego efektu w `originals/`, `hd/` ani
`replacements/` — wypalenie mogłoby podwoić efekt w emulatorze.

Do kontroli wizualnej można jawnie włączyć osobny podgląd:

```bash
python3 srw-z-translation/tools/srwz_pipeline.py run \
  --image srw-z-translation/local/inputs/data/KvMData.bin --image-offset 0x5a2b0 \
  --palette srw-z-translation/local/inputs/data/KvMData.bin --palette-offset 0x5a2b0 \
  --palette-unit 0 --palette-permutation tested-256 \
  --factor 4 --shade-boost-preview \
  --shade-boost-brightness 50 --shade-boost-contrast 50 \
  --shade-boost-saturation 50 --shade-boost-gamma 50 \
  --output-dir srw-z-translation/local/out/color-preview
```

Cztery wartości używają skali PCSX2 **1–100**, z neutralnym domyślnym `50`;
ale trzeba podać rzeczywiste ustawienia Shade Boost, jeśli mają odwzorowywać
konkretny obraz emulatora. Podgląd zapisuje `shadeboost_preview.png` i opis w
`manifest.json` (`color_preview`). W batchu `srwz_batch.py` pliki trafiają do
`previews/`; `originals/`, `hd/` i `replacements/` pozostają surowe. To jest
przybliżenie CPU shader'a z clampowaniem i zaokrągleniem 8-bit, nie dowód
pikselowej zgodności z GPU ani potwierdzenie runtime.

Osobno można zbudować bibliotekę i skalować PNG:

```bash
python3 srw-z-translation/tools/xbrz.py build
python3 srw-z-translation/tools/xbrz.py scale \
  --input srw-z-translation/local/out/control/original.png \
  --output srw-z-translation/local/out/control/xbrz_x4.png --factor 4
```

## Hasze i nazwy PCSX2

Hash obrazu i hash palety są obliczane osobno. Batch `srwz_batch.py` generuje
tylko kandydackie nazwy, gdy wymagane hashe są obliczalne; nie jest to
potwierdzenie stanu runtime ani skojarzenia palety. Jednoplikowy
`srwz_pipeline.py` pozostawia decyzję nazwy jawnej dla operatora.

PCSX2 v2.9.144 używa `%PRIx64` (bez wiodących zer) dla hashów i ośmiu cyfr
hex dla pola bits. Bit 14 jest w tym źródle `unused0` i jest czyszczony; starsze
zrzuty miały w tym miejscu TCC. API zwraca oba warianty nazwy, a bit 14 nie jest
traktowany jako dowód alpha. Zgodnie z `HashCacheKey::Create`, pola TEXA są
zapisywane tylko dla PSMCT16/PSMCT24; PSMCT32 i formaty indeksowane nie
otrzymują ich, a direct-color nie otrzymuje hash CLUT.

## Wyniki kontroli (wcześniejszy checkpoint; kandydaty, nie autorytatywne skojarzenia)

W poprzednim checkpointie ignorowany probe `local/probes/validate_standalone.py`
odtworzył (nie ponowiono go w tej rewizji, gdy ignorowane `local/` było niedostępne):

- **80/80** exact porównań RGBA dla **11** kontrolnych PNG-ów;
- **91** sprawdzeń hashy TEX0/CLUT, **0** niezgodności;
- pełny katalog strukturalny: **9 246** rekordów, **0** błędów; rekordy są
  zgodne z zachowanym baseline.

To nie są 80 niezależnych tekstur: duplicate palet, warianty alpha i wiele
kandydatów dają identyczne wyniki. Pozostałe 26 kontrolnych PNG-ów nie zostały
zatwierdzone w tym przebiegu.

### Audyt źródeł skanów (2026-12-28)

Dodatkowy, ignorowany probe rozdzielił widoki, zamiast mieszać je w jednym
liczniku:

- czysty skan surowych bajtów (`all_raw_tim2_scan.json`) znalazł **61**
  strukturalnych kandydatur `TIM2`; po ograniczeniu do pełnych wymiarów
  PSMT4/PSMT8 obliczono **35** hashy TEX0. Sześć kandydatur ma znany TEX0
  z kontrolkami (oznacza to 11 nazw plików, ponieważ część kontrolek ma
  duplicate palet), a **zero** nowych skojarzeń poza znanymi przypadkami
  `KvMData.bin`. Pozostałe 26 kandydatur ma niezgodne wymiary TEX0/TW/TH
  i nie jest hashowane jako pełna tekstura.
- osobny skan wyłącznie rozpakowanych rekordów BanLZ dla dodatkowych
  archiwów (`additional_record_scan.json`) znalazł **858** kandydatur:
  `veff2dx.bin` 842, `tba.bin` 11, `mapmodel.bin` 4 i `AIDData.bin` 1.
  Dla wszystkich 858 obliczono TEX0 dla obsługiwanych formatów i wymiarów;
  **zero** pasowało do TEX0 z 37 kontrolkami. Nie jest to dowód, że
  tekstur nie ma: palety, regiony, alpha i formaty nieobsługiwane nadal
  wymagają osobnej walidacji.
- `all_sequential_scan.json` miesza widok surowy z rekordowym i zawiera
  przesunięte/powtarzające się pozycje. Jego liczników nie należy używać
  jako katalogu ani dowodu nowych tekstur.

Te pliki są lokalne i ignorowane; nie są one dodatkowym katalogiem obrazów
ani zatwierdzonymi skojarzeniami właściciela.

Przykładowe reprodukcje TEX0 w `KvMData.bin`:

| offset | TEX0 hash |
|---|---|
| `0x0` | `8ebfe15219895eda` |
| `0x8240` | `88313c84eb18177d` |
| `0x10480` | `6afb41d7cc8e9a20` |
| `0x186c0` | `b46ebb5e78226af3` |
| `0x5a2b0` | `fe99b6ef2b13d416` |
| `0x15b3b0` | `e450858a9082e102` |
| `0x1dbc30` | `f4c08d23bdcce611` |
| `0x21c070` | `dd26b6ab5d2b6931` |

Przykłady exact RGBA obejmują m.in. `0x10480` + CLUT unit 1,
`0x186c0` + unit 0/1, `0x0` + paleta z rekordu `0x10480` unit 9,
`0x5a2b0` + unit 0 i `0x15b3b0` + unit 0. Pełna lista kandydatów i wyniki są w
ignorowanym `local/probes/validate_standalone.json`; nie są one dowodem
unikalnego runtime mapping.

## Testy

Z katalogu repozytorium, po zainstalowaniu zależności:

```bash
python3 -m unittest discover -s srw-z-translation/tests -v
```

W tym workspace:

```bash
srw-z-translation/local/.venv/bin/python -m unittest discover -s srw-z-translation/tests -v
srw-z-translation/local/.venv/bin/python srw-z-translation/local/probes/validate_standalone.py
```

Testy syntetyczne w tym checkpointcie: **56/56 OK w 6,916 s**. Golden test xBRZ porównuje wynik z bezpośrednim
wywołaniem `xbrz::scale` w C++; SHA-256 surowych RGBA wynosi
`18eee77e4859351efb13a55165fb8b68f39f0786ab2223c93d466539dd648b56`.
Dodatkowy efemeryczny harness niezależnej skalarnej rekonstrukcji GS przeszedł
**21/21** przypadków (pamięć, bloki, expanded reads i hashe); nie jest to test
emulatora ani ponowne porównanie z danymi gry.

## Receipt paczki z Drive

`SRW_Z_TEXTURE_EXTRACT_4K.zip`:

- Drive ID: `1JgqrP007CfIkAK0rnm8rNZaIzAsJVnGX`;
- rozmiar: **22 683 B**;
- SHA-256: `f24b5363c131d15a4b1a0a1384a1eb86bc9d3b6b6dd25797eb190995579fc747`;
- lokalna kopia: `local/inputs/SRW_Z_TEXTURE_EXTRACT_4K.zip` (ignorowana).

ZIP ma 8 członków i przechodzi `testzip`, ale zawiera stare skrypty, manifest i
logi, nie obrazy 4K. Jego obecność nie jest walidacją. Twierdzenia zawarte w
starych instrukcjach o „53 teksturach” i NEAREST są historyczne i nie są
zaakceptowanym wynikiem.

## Otwarte formaty i następne kroki

1. Syntetyczne testy obejmują PSMT4HL/PSMT4HH (PSM 36/44), PSMT8H, kolory
   bezpośrednie i częściowe bloki. Nie oznacza to walidacji rzeczywistych
   plików ani runtime; regiony, 1024×512, mipmapy i nieobsługiwane warianty
   wymagają osobnego zweryfikowanego implementation zamiast zgadywania.
2. Trzeba ustalić runtime TEXA i rzeczywiste CLUT/CSM dla każdego kandydata;
   nie wolno wnioskować ich z duplikatów palet ani zbieżnych pikseli.
3. Dopiero po osobnej walidacji hashy, nazw i skojarzeń można przygotować
   replacements dla PCSX2. Wymagany jest dowód właściciela z PCSX2 2.9.144.
4. Nie wygenerowano tu pakietu 4K ani nie uruchomiono emulatora.
