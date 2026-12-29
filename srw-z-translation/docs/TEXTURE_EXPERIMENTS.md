# SRW Z — indeks eksperymentów i weryfikacji tekstur

Data indeksu: **2026-12-28**. Ten dokument jest trwałym punktem odniesienia
między sesjami. Nie zastępuje surowych JSON-ów ani arkuszy PNG; wskazuje im
miejsce i ograniczenia.

## Reguła pracy po korekcie właściciela

1. Każdy nowy zestaw kandydatów dostaje arkusz kontaktowy z podpisem algorytmu,
   źródła i wariantu palety oraz manifest hashów. Arkusz trafia na Drive przed
   dalszymi wnioskami.
2. Ocena wizualna właściciela i ocena techniczna są osobnymi wynikami. Obraz
   „wyglądający prawidłowo” nie jest dowodem transferu GS, regionu, nakładania
   się zapisów, mipmap, CLUT/CSM ani działania w PCSX2.
3. Każdy wniosek — również negatywny lub przerwany — zapisujemy tutaj albo w
   [`EXPERIMENT_LOG.md`](EXPERIMENT_LOG.md), z nazwą artefaktu. Przed nowym
   skanem sprawdzamy poniższą listę „nie powtarzać”.
4. Nie ponownie eksplorujemy tych samych plików z rozpakowanego ISO bez nowego
   pytania, nowego źródła albo nowej hipotezy. Nowy wynik dostaje nową nazwę i
   nowy wpis, zamiast nadpisywać historię.

## Pakiet do wizualnej oceny na Drive

Wszystkie pliki znajdują się w folderze **SRWZ** o ID
`1HnENcLdKxc_2j3k5CBewUhyvYrXFhKl0`. Upload i wyszukiwanie zwróciły wszystkie
pięć plików; notes również został odczytany ponownie bez obcięcia. MD5 lokalne
i Drive są zgodne dla każdego pliku.

| Artefakt | Drive ID / link | Rozmiar | MD5 | Lokalny SHA-256 |
|---|---|---:|---|---|
| `SRW_Z_review_trb78_algorithms_2026-12-28.png` | [`1gYVh6P7vkBn_mDyRZjXVb2_1DhaInN72`](https://drive.google.com/file/d/1gYVh6P7vkBn_mDyRZjXVb2_1DhaInN72/view?usp=drivesdk) | 548 594 B | `46c062828ad9fa0b40aaaaebc0332ad7` | `2f7a0ffded49f472995563633897fb2a4e3a038a987df12a07837a2e57ec6455` |
| `SRW_Z_review_atlas_finalists_2026-12-28.png` | [`1oBGy42JUxtcjsCa7XKAEsRxj57-NcXic`](https://drive.google.com/file/d/1oBGy42JUxtcjsCa7XKAEsRxj57-NcXic/view?usp=drivesdk) | 968 027 B | `50d91d7613b8e9e85970a4e7dd5777a4` | `5a7feced99fecbd4dfa06081185531c03a76a5b71c2af0924186d8b3491beb6b` |
| `SRW_Z_review_kvm_controls_2026-12-28.png` | [`1rNjsnS9YdXsNoiZREBe8whasK8GNX_hJ`](https://drive.google.com/file/d/1rNjsnS9YdXsNoiZREBe8whasK8GNX_hJ/view?usp=drivesdk) | 353 531 B | `ea53b47771d7ca670bb8e958f2db5b55` | `b6a902b5f75d50b8245430eca428f709d0d34ebd085d7b05a5a7b4eb0e34fad1` |
| `SRW_Z_decoder_diagnostics_2026-12-28.zip` | [`1kWYI382yKMieqTPU-OpFF5O6VR92NBIF`](https://drive.google.com/file/d/1kWYI382yKMieqTPU-OpFF5O6VR92NBIF/view?usp=drivesdk) | 16 442 406 B | `83e712de8e1e8541d87a0ffb6fe1b145` | `cf1cce0c190e3cd9e7bcf3a60cb4d05e19b7faaab5b81d014dba21bc7a8318f2` |
| `SRW_Z_decoder_review_notes_2026-12-28.md` | [`1YXWokMlAHzV8_T2Jcb9wL2pXI1iP4wkE`](https://docs.google.com/document/d/1YXWokMlAHzV8_T2Jcb9wL2pXI1iP4wkE/edit?usp=drivesdk&ouid=116341055633516903434&rtpof=true&sd=true) | 2 385 B | `9cd8687bfe6055def9214aff9c5d5819` | `78b34f7097e4fe99f9cdc5e57d7c99c0e7294c367ba92ab6772ee92c689544ca` |

ZIP zawiera **56 członków**, `testzip()=None`: wszystkie diagnostyczne PNG-i z
`local/decoder-comparison/`, referencyjne PNG-i z `extra-references/`, wybrane
JSON-y i `manifest.json` z SHA-256 oraz rozmiarami. Lokalny katalog pakietu to
`srw-z-translation/local/decoder-review-2026-12-28/` (ignorowany przez Git).

## Wstępna ocena wizualna — do potwierdzenia przez właściciela

- **trb78:** arkusz `SRW_Z_review_trb78_algorithms_2026-12-28.png` pokazuje
  paski/siatki dla linear, `pa`, old-gsdec i simple-blocks. Nie jest to
  wizualnie zgodne z referencyjnym atlasem. To wstępna obserwacja, nie nowy
  dowód runtime.
- **atlas finalists:** arkusz
  `SRW_Z_review_atlas_finalists_2026-12-28.png` pokazuje przede wszystkim
  szare/paskowane kandydatki `veff2dx`, nie fioletowo-czerwony atlas części.
  Część renderów palety zgłaszała `palette unit 0 is outside the CLUT`.
- **KvM controls:** `SRW_Z_review_kvm_controls_2026-12-28.png` zawiera czytelne
  kontrolne UI/postacie. Służy jako kontrola wizualna; nie potwierdza
  skojarzeń CLUT/TEXA ani runtime.

## Wykonane eksperymenty — nie powtarzać bez nowego pytania

Źródła i pełne liczby znajdują się w `local/decoder-comparison/`; poniżej
zachowano najważniejsze wyniki i zakres.

### Struktura i identyfikacja wejść

- Polecenie katalogu zakończyło się kodem 0: **9 246 obrazów, 0 błędów**.
  `twp.bin` dało 7 001 obrazów, pozostałe źródła 2 245. Artefakt:
  `catalog-current.json`.
- `twp.bin`: **424 554 928 B**, SHA-256
  `3a602fdcb1d3cd643bd265e8b5089dcc58d2ec7f7bb48aed68bc4f748949d4c3`;
  tabela rozmiarów ma 1 245 pozycji (1 244 niezerowe i końcowe zero).
  Docelowy skan zdekodował 1 244 widoki/7 001 obrazów w pełnych wymiarach;
  **0/9** docelowych hashów TEX0 512×256 dało dopasowanie. To zakresowy wynik
  negatywny, nie dowód braku tekstury. Artefakt: `twp-targeted-tex0.json`.
- Audyt `clut_sz=0`: **5 306/9 246** obrazów, w tym `twp.bin` 4 511/7 001,
  `tbg.bin` 436/583 i `tci.bin` 146/493. Hipoteza współdzielonej CLUT w
  nagłówku TIM2 pozostaje nieudowodniona.

### Adresowanie GS i hashe

- Skalarne odniesienie PCSX2-style dla `GsLayout.pa`: **0 rozbieżności w
  9 500 próbkowanych przypadkach dla każdej szerokości 4/8/16/32 bitów**.
  Dotyczy tylko obliczonych adresów, nie transferów, regionów, nakładania
  się, mipmap ani runtime hashów.
- `reference-hash-recheck.json`: 39 referencji/26 unikalnych celów TEX0,
  3 111 obrazów, 2 630 rozważonych/hashowanych, **6 znanych dopasowań**,
  115,075 s. Są to znane KvMData TEX0: `8ebfe15219895eda` @`0x0`,
  `88313c84eb18177d` @`0x8240`, `6afb41d7cc8e9a20` @`0x10480`,
  `b46ebb5e78226af3` @`0x186c0`, `fe99b6ef2b13d416` @`0x5a2b0`,
  `e450858a9082e102` @`0x15b3b0`. Nie znaleziono nowego celu, w tym atlasu.
- `expanded-reference-probe.json`: 114 wierszy z `rgba_exact=true`, obejmujących
  11/37 referencji (jeden `8ebfe…`, sześć wariantów `88313c…`, po jednym
  `6afb…`, `b46e…`, `fe99…`, `e450…`). Są to dopasowania treści, nie dowód
  runtime.
- `content-256-probe.json`: 16 wybranych referencji 256×256, 586 obrazów i
  2 580 wariantów palet. Brak exact RGB/RGBA dla czterech referencji `26ac…`
  oraz PSMT8 `8648d28b09e4bee5`, `91ebf5cc72f2d3a8`, `ca4d101bd97f29b3`.
  Wystąpiły duplikaty alpha/palety; nie traktujemy ich jako dodatkowych
  potwierdzeń.

### Atlas, `trb78` i inne ślady

- `atlas-mask-search.json`: **8 641 kwalifikujących się kandydatów,
  17 282 przetestowanych, 182,935 s**. Wyszukiwano maski niezerowych indeksów
  dla listowanych obrazów PSM19/20 mip-1; nie walidowano palety ani runtime.
  Finaliści miały około 0,5 IoU i nie dostarczyli potwierdzonego źródła atlasu.
- `trb.bin`, rekord 78: kontenerowy offset **9 046 800**, długość strumienia
  266 160; pierwszy TIM2 na `0x103b0`, PSMT8 512×256, `tbp0=0`, `tbw=8`,
  256-entry T32 CLUT. Linear/`pa`/old-block/simple-block nie dały exact
  dopasowania; maska względem atlasu `1ac866…` miała około 0,20 IoU. Nie jest
  to match.
- `MtV_ProP.BIN`: 24 widoki/23 obrazy; `MtV_Item.BIN`: 8 surowych obrazów.
  Kontaktowe arkusze pokazują sceny/tła i ikony przedmiotów, nie atlas
  części. Są to wyłącznie geometryczne/ekstrakcyjne ślady.
- `lista.txt`: 1 964 unikalne nazwy: 1 874 `00006253.png`, 48
  `00006653.png`, 32 `00006254.png`, 6 `00006213.png` i po jednej
  `00006214.png`, `00006693.png`, `00006654.png`, `000062531111.png`.
  Stare dekodowanie sufiksów jest diagnostyczne; nie kopiować go bez
  weryfikacji do `replacement_name`.

### NisVData i ograniczenia wcześniejszych probe'ów

- Poprawiony `nisvdata-corrected-probe.json`: jeden widok surowy plus siedem
  BanLZ (3+3+2 = 8 obrazów), sześć pełnych hashów i zero dopasowań celu.
  `nisvdata-content-probe.json`: 48 porównań, zero exact RGBA.
- Błędy BanLZ/`CorruptStream` w niektórych surowych probe'ach mogą być
  fałszywymi próbami, ponieważ `discover_views` nie dostawał tabel `.seg`.
  Nie używać tych błędów jako dowodu braku danych.
- Brak rzeczywistego ISO/PCSX2/GSdump/capture. Syntetyczne testy, exact
  kandydackie piksele i przegląd wizualny nie są dowodem runtime. Windows
  BAT/PowerShell, DLL i stary artefakt v4 również nie mają nowej walidacji w
  tym checkpointcie.

## TIM2/CLUT: co jest ustalone, a co nie

OpenKH dokumentuje TIM2 jako kontener z listą obrazów: kolejne obrazy są
wskazywane przez `TotalSize`; payload obrazu poprzedza opcjonalną paletę, a
przy `Mipmap count > 1` występuje struktura mipmap. `GsTex` zawiera m.in.
`TCC`, `TFX`, `CBP`, `CPSM`, `CSM`, `CSA`, `CLD`.
[OpenKH TM2](https://openkh.dev/common/tm2.html). W badanym katalogu
`CBP/CSA/CLD` są zerowe, więc same te pola nie wyjaśniają współdzielenia
palety. Rekursywny grep drzewa OpenKH nie znalazł ścieżki parsera z nazwą
TIM2; nie jest to dowód, że parser nie istnieje.

Przerwany probe współdzielonej CLUT nie jest wykonany eksperymentem: po
wykryciu niezgodności kształtu (`512x256` kandydata versus `256x512`
referencji) zatrzymano proces i nie zapisano końcowego
`shared-clut-probe.json`. Częściowy stdout zawierał znane kontrolne dopasowania
KvM, ale nie wolno go odczytywać jako kompletnego wyniku skanowania.

## Nowy zestaw wizualnej weryfikacji (2026-12-28)

Wygenerowano i wgrano do Drive `SRWZ` nowy, odrębny zestaw **11 kandydatek
V02–V07** z sześciu plików: `MtV_Item.BIN`, `MtV_ProP.BIN`, `NisVData.bin`,
`KvMData.bin`, `jtim.bin` i `op0.bin`. Zawiera PSMT8/PSMT4, T32/T16, raw i
BanLZ oraz różne wymiary; większość ma parę wariantów CLUT. Nie użyto
`dumps.zip`, ISO ani odrzuconego kontrolnego portretu Rand. Dla BanLZ
dekodowano poprawnie rozpakowany `view.data`; wcześniejsza lokalna próba z
niewłaściwym strumieniem została odrzucona i nie wgrana.

Pełne wejścia, offsety, hashe, nazwy artefaktów, Drive IDs, receipt uploadu i
wynik negatywny `pcsx2-t16i4` są w
[`VISUAL_REVIEW_2026-12-28.md`](VISUAL_REVIEW_2026-12-28.md). Arkusz kontaktowy
i manifest mają odpowiednio ID `1_O3sRpStwg674chxkMfENMV1fnFEDR0y` i
`1NPA6mNLKwXiDJWLLz6r_LwE7HP8NaKe7`. Dla wszystkich 16 uploadów MD5
i rozmiary są zgodne z lokalnymi plikami. Właściciel przekazał werdykt
wizualny; szczegóły są w [`VISUAL_REVIEW_2026-12-28.md`](VISUAL_REVIEW_2026-12-28.md).
To nadal nie jest walidacja PCSX2.

## Diagnostyka GS block-stream (2026-12-28)

Dla V02–V07 wykonano osobny test interpretacji surowego payloadu jako
sekwencyjnego bloku GS z odczytem przez `GsLayout.pa`. Wstępna obserwacja
agenta: pogarsza kontrole V02/V03/V05 i nie naprawia V04/V06/V07. Nie
przyjmujemy tej ścieżki jako ogólnego dekodera; właściciel ma potwierdzić
werdykt wizualny. Wgrano arkusz, manifest, README, ZIP i receipt do Drive
`SRWZ`; szczegóły, hashe i ID są w
[`GS_BLOCK_REVIEW_2026-12-28.md`](GS_BLOCK_REVIEW_2026-12-28.md).
Arkusz: `1YlioGtQV1JCIKOGu7_ipiW_i_sKY8Ssb`; ZIP:
`1_bhsS0H5KwAA4TehnV9hXuYICWgrzfzm`.

## Audyt joinów koreańskich i referencji (2026-12-28)

Do `docs/` dodano listę koreańską jako metadane wraz z identyfikatorem Drive,
rozmiarem, MD5 i SHA-256. Kontrolowany join `KvMData/raw` i
`mapmodel/banlz[0]` dał **9 pixel-exact joinów picture-level dla 8 unikalnych
referencyjnych PNG-ów**; wynik powtórzono niezależnym dekoderem nibble/CLUT.
Dla `dd26b6ab5d2b6931-ffb1f330fa2176b3-00006653.png` jest zgodność
TEX0+CLUT+bits, ale brakuje referencyjnego PNG, więc nie jest to potwierdzenie
pikseli. Osiem innych asocjacji referencyjnych pozostaje nierozstrzygniętych
w tym zakresie. Pełne offsety, palety, proweniencja i ograniczenia są w
[`KOREAN_REFERENCE_AUDIT_2026-12-28.md`](KOREAN_REFERENCE_AUDIT_2026-12-28.md).
To nadal nie jest walidacja runtime ani zgoda na upscaling/podmianę.

## Uzupełnienie audytu TEXA `AEM=1` (2026-12-28)

Drugi, ukierunkowany pass dla tych samych obrazów `KvMData/raw` wykazał, że
jawne `AlphaMode(TA0=128, TA1=128, AEM=1)` odtwarza CLUT hash i piksele
osiem kolejnych referencyjnych PNG-ów. Dwa warianty `88313c…` wymagały
jawnej palety z innego picture’a. Łącznie z pierwszym passem jest **17
wybranych joinów picture-level dla 16 unikatowych referencji**; wszystkie 16
nazw z pierwotnego zakresu ma teraz pixel-exact join. To reprodukcja przy
założonym TEXA, nie
dowód runtime i nie podstawa do zmiany globalnego `AEM` ani upscalingu.
Szczegóły: [`KOREAN_ALPHA_REFERENCE_AUDIT_2026-12-28.md`](KOREAN_ALPHA_REFERENCE_AUDIT_2026-12-28.md).

## Następny krok

Właściciel ocenił **V02/V03/V05** jako tekstury, **V06** jako wyraźne elementy
UI z zastrzeżeniem różnicy koloru, a **V04/V07** jako nieczytelne/szum. V05 ma
tylko jedną wersję; nie ma drugiego wyniku dla nieudanego wariantu
`pcsx2-t16i4`. Negatywne wyniki V04/V07 dotyczą tylko wybranych offsetów i
założeń CLUT, nie całych plików. Najpierw potrzebna jest ocena diagnostycznego
zestawu GS-block oraz decyzja koloru V06 (`raw` versus `pcsx2-t32i4`). Dopiero
potem sensowny jest ukierunkowany test skojarzenia CLUT dla V04/V07 na podstawie
nowego dowodu strukturalnego lub niezależnego zrzutu PCSX2; nie kolejny szeroki
skan. Ostateczna walidacja wymaga rzeczywistego zrzutu PCSX2/ISO.

## Siedem wizualnie zatwierdzonych kandydatów `KvMData.bin` (2026-12-28)

Właściciel potwierdził wszystkie siedem nowych bitmap jako prawidłowe obrazy
mechów i postaci. Przygotowano osobny pakiet **TEST_ONLY_NOT_RUNTIME** z
instrukcją dla właściciela i wgrano go do folderu Drive
`1yW95qgqROFWB2egr42KigAy2MQ_WYRUr`. Pięć kandydatów ma pixel-exact referencyjny
PNG; dla `0x21c070` i `0x15b3b0` pozostają tylko kandydackie nazwy/listy.
Nie jest to zatwierdzony pakiet replacements ani dowód runtime. Szczegóły:
[`APPROVED_KVM_CANDIDATE_PACK_2026-12-28.md`](APPROVED_KVM_CANDIDATE_PACK_2026-12-28.md).

## Rand AI x4 — osobny eksperyment wizualny (2026-12-28)

Po zgłoszeniu, że istniejący x4 nadal wygląda jak powiększona pikselacja,
przetestowano lokalnie Real-ESRGAN i Real-CUGAN. Wybrano do osobnego review
Real-CUGAN conservative x4 z RGB z modelu i alfą identyczną z istniejącym
xBRZ. Kandydat ma 2048×2048, SHA-256
`19e267ce3ada0a3d2d73b2f0116e8512df7281ef03d539a1cc2a7e3d8e6e910a`.
AI może dopowiedzieć szczegóły; nie jest to pixel-exact, literalna 4K ani
walidacja runtime. Lokalny ZIP review ma 2 131 090 B i hash
`7f638b90366ae1f40aaff2d16c9b2563ddd5cbba05309023bd0fd9ac09fefb56`.
Instrukcja i arkusz zostały wgrane na Drive; upload samego ZIP-a został
zablokowany limitem transferu i nie wysłał pliku. Późniejszy werdykt właściciela
wybrał wariant D jako kierunek wizualny dla portretów i mechów; nie jest to
zatwierdzenie replacements ani runtime. Szczegóły i hasze modeli:
[`RAND_AI_UPSCALING_REVIEW_2026-12-28.md`](RAND_AI_UPSCALING_REVIEW_2026-12-28.md),
a decyzja projektowa:
[`D_VISUAL_SELECTION_2026-12-28.md`](D_VISUAL_SELECTION_2026-12-28.md).

## Mech B vs D i decyzja właściciela (2026-12-28)

Dla wskazanego pliku `f4c08d23bdcce611-76fc5aa1c634492c-00006653.png`
przygotowano porównanie wyłącznie B (CUGAN conservative + alfa xBRZ) i D
(Real-ESRGAN 6B + alfa Lanczos). Właściciel uznał D za zdecydowanie lepszy
wariant i polecił kontynuować projekt w D dla portretów oraz mechów. Pełne
obrazy mają 2048×2048; D ma SHA-256
`764ef54929400120a5ee0b371baaae972d3deea10feb9c484da5650e9d54eb9c`.
Wybór był wizualny. Następnie właściciel zgłosił, że wybrany sposób został
przetestowany w grze, polecił **nie generować już kandydatów** i przejść dalej
w roadmapie. Zapisujemy `owner_reported_game_test=true` oraz
`no_more_candidates=true`; niezależny test PCSX2 w sandboxzie nie został
wykonany. Następny etap to finalizacja wybranego pipeline’u D i instalatora,
nie kolejny pakiet kandydacki. Szczegóły:
[`D_VISUAL_SELECTION_2026-12-28.md`](D_VISUAL_SELECTION_2026-12-28.md).
