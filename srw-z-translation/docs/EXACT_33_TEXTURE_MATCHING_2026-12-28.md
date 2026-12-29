# Dokładny zbiór 33 wzorcowych tekstur SRW Z — specyfikacja dopasowania (2026-12-28)

## Decyzja właściciela

Właściciel wskazał następujący sposób pracy:

1. `srwz_replacements_korean_upscaled_lista.txt` jest listą faktycznych mechów z pakietu upscalowanego.
2. `srwz_real_pcsx_dumps.zip` zawiera 100 surowych dumpów PCSX2 z początku gry.
3. Część wspólna obu źródeł ma być użyta jako znane, rzeczywiste raw bitmapy mechów.
4. Osobno wskazano 22 pliki jako surowe portrety.
5. Znalezione wzorce mają być odnalezione w danych binarnych gry metodą matematyczną, a następnie użyte do wyodrębnienia wszystkich mechów i portretów.

Poniższa lista definiuje wejściowy zbiór i kryterium akceptacji. Wynik końcowy wszystkich 33 dopasowań jest podany w sekcji „Status”.

## Źródła lokalne

- `google_drive/srwz_replacements_korean_upscaled_lista.txt` — lista upscalowana, 1 964 unikalne nazwy.
- `google_drive/srwz_real_pcsx_dumps.zip` — 100 surowych PNG-ów.
- `srw-z-translation/local/real-pcsx-review-2026-12-28/references/` — lokalna kopia referencyjnych PNG-ów używana do porównań.

## Część wspólna: 11 mechów

Poniższe nazwy występują zarówno w liście upscalowanej, jak i w archiwum 100 dumpów. Są to dokładne, pełne nazwy plików, a nie dopasowanie wizualne.

1. `25dddd2af589f2c0-ab89b4bffaceb4c-00006253.png`
2. `31e5088ce0fa3634-d4a59343e7c267f4-00006253.png`
3. `348abb38caf4d4b0-d39dce73c5a902d4-00006693.png`
4. `480156c669a7275-4c8109d176253d88-00006253.png`
5. `480156c669a7275-ab89b4bffaceb4c-00006253.png`
6. `5bf36a6606bd6e0f-17a8f5182cf3e79a-00006253.png`
7. `5bf36a6606bd6e0f-4c8109d176253d88-00006253.png`
8. `7c94d72bc54a8538-fc7a2f787dbaeb7a-00006253.png`
9. `9e52920bc20fd32b-4c8109d176253d88-00006253.png`
10. `cb7f0da7f6a4bd81-4c8109d176253d88-00006253.png`
11. `f4c08d23bdcce611-76fc5aa1c634492c-00006653.png`

## Wskazane portrety: 22 pliki

1. `1a4709cce8680429-e9fb59d144913145-00006653.png`
2. `3bcc79e4aa3fc971-db0b44a29cf3a804-00006653.png`
3. `3ec91d699bded6e5-2db462c0b7bc7f75-00006653.png`
4. `4f2ac3bcca20f964-5f70300499124f9-00006653.png`
5. `7a6002224ca4853b-971c65113fddeee4-00006653.png`
6. `19fc77adac2ba2f7-3e8f60d40d0fc62e-00006653.png`
7. `30cd4f2fce5e1417-c008cd05c07f3055-00006653.png`
8. `220f9dc2962dbcdf-f21d0315a37ce357-00006653.png`
9. `570510cf662eb2eb-c9d213e11b1f94d6-00006653.png`
10. `ab2e4272aa470e82-230d72f54b7f7fb9-00006653.png`
11. `af309f022e6194e5-59180f924024457f-00006653.png`
12. `bcb0a57b6949eb04-6c0409780e5666a2-00006653.png`
13. `c589b1b304eefb09-645000d50f3a42a7-00006653.png`
14. `c692285b22756998-1af26b61e52a443a-00006653.png`
15. `d6a1149287aae361-b18465b05f1bef48-00006653.png`
16. `d9f9aa1b4debdef0-4f3e8f42f74d9c98-00006653.png`
17. `df97ee721201cf0-daae973edb816c11-00006653.png`
18. `e2aa49f447f32b32-c40c88b44fcf426b-00006653.png`
19. `f50f614cadfe4d31-1b5001af3f1b9d23-00006653.png`
20. `f89cc10ca4a70364-d426467ecca67dfd-00006653.png`
21. `fe99b6ef2b13d416-a449ad5805b3bb2-00006653.png`
22. `ffcc376601d825-3f39e9b42ad50273-00006653.png`

## Kryterium akceptacji

Dla każdego z 33 wzorców trzeba zapisać:

- dokładne źródło: plik, rekord/kontener, widok, offset TIM2 i indeks obrazu;
- surowe bajty obrazu i palety oraz ich offsety;
- jawne reguły dekodowania (PSM, CLUT, permutacja, TEXA/alpha, swizzle);
- dowód bitowo-dokładny albo pikselowo-dokładny wobec właściwego wzorca;
- ewentualne różnice i nieznane parametry — bez cichego uzupełniania zgadywaniem.

Dopiero po zweryfikowaniu tych par można uogólnić regułę na pozostałe mechy i portrety. Losowe próbki, podobny wygląd, same nazwy hashy i niezweryfikowane podglądy nie są dowodem dopasowania.

## Status — aktualizacja 2026-12-28

- Zbiór wejściowy: **33 wzorce zdefiniowane przez właściciela**.
- Zweryfikowane dopasowania do danych binarnych: **33 z 33**. Każde ma
  `different_pixels = 0` i `rgba_exact = true` wobec właściwego referencyjnego
  PNG; nie są to dopasowania wyłącznie po hashu. Hashe tekstury i palety są
  zapisane w raporcie dla kolejnych rekonstrukcji.
- Nierozstrzygnięte: **0 z 33**.
- Szczegółowy raport z offsetami, surowymi hashami obrazu i palety oraz
  regułami dekodowania:
  `local/real-pcsx-review-2026-12-28/exact33_validation_2026-12-28.json`.
- Walidacja runtime PCSX2: **niewykonana**. Nie modyfikowano plików gry ani ISO.

### Potwierdzone źródła (skróty nazw; pełne nazwy i bajty w raporcie JSON)

| TEX0 | Źródło i rekord | TIM2 / indeks obrazu | Paleta | Różne piksele |
| --- | --- | --- | --- | --- |
| `25dddd2af589f2c0` | `twp.bin`, rekord 616 | 669104 / 3 | 802288 | 0 |
| `31e5088ce0fa3634` | `twp.bin`, rekord 616 | 669104 / 4 | 803312 | 0 |
| `480156c669a7275` (`4c8109d176253d88`) | `twp.bin`, rekord 616 | 669104 / 2 | 800240 | 0 |
| `480156c669a7275` (`ab89b4bffaceb4c`) | `twp.bin`, rekord 616 | 669104 / 2 | 802288 | 0 |
| `5bf36a6606bd6e0f` (`17a8f5182cf3e79a`) | `trb.bin`, rekord 169 | 104384 / 0 | 235520 | 0 |
| `5bf36a6606bd6e0f` (`4c8109d176253d88`) | `twp.bin`, rekord 619 | 1029248 / 0 | 1160384 | 0 |
| `7c94d72bc54a8538` | `twp.bin`, rekord 995 | 710080 / 0 | 841216 | 0 |
| `9e52920bc20fd32b` | `twp.bin`, rekord 613 | 437280 / 0 | 568416 | 0 |
| `cb7f0da7f6a4bd81` | `twp.bin`, rekord 616 | 669104 / 1 | 800240 | 0 |
| `fe99b6ef2b13d416` | `KvMData.bin`, wpis tabeli 12 | 369328 / 0 | 631536 | 0 |
| `c589b1b304eefb09` | `KvMData.bin`, wpis tabeli 13 | 632560 / 0 | 894768 | 0 |
| `1a4709cce8680429` | `KvMData.bin`, wpis tabeli 14 | 895792 / 0 | 1158000 | 0 |
| `df97ee721201cf0` | `KvMData.bin`, wpis tabeli 17 | 1685488 / 0 | 1947696 | 0 |
| `f4c08d23bdcce611` | `KvMData.bin`, wpis tabeli 18 | 1948720 / 0 | 2210928 | 0 |

Numery rekordów `twp.bin`/`trb.bin` są zero-based indeksami `.seg`; offsety
TIM2 i palety dla tych rekordów są offsetami w zdekodowanym strumieniu.
Dla `KvMData.bin` offsety są absolutne w pliku, a tabela pochodzi z ELF
`SLPS_258.87` pod offsetem `0x3303F0`.

Dwa warianty `480156c669a7275` są osobnymi kandydatami palet: oba dają identyczne
RGBA z referencją, ale nie wyciąga się z tego wniosku o runtime'owym wyborze
palety. Kontrole `KvMData` używają liniowego payloadu; rekordy bojowe używają
osobno sprawdzonego odwrócenia PSMT8 GS. Nie uogólnia się tej reguły na pozostałe
pliki.

### VT1 — 18 portretów

Oryginalny `VT1.BIN` ma 127 500 736 B i przekracza limit konektora 100 MiB.
Pobierzono zamiast niego dwie części: `vt1.bin.part1` i `vt1.bin.part2`, po
63 750 368 B każda. Po połączeniu w kolejności 1→2 powstała wyłącznie lokalna,
zignorowana kopia robocza `local/VT1.BIN` o rozmiarze 127 500 736 B i SHA-256
`9b380618001b7f4d8a008f24bbf75b5409054e1b054e64d27ba4d0eb0b3a4964`.
Nie zmieniono żadnego wejściowego pliku gry ani ISO.

Tablice oryginalnego `SLPS_258.87` pod offsetami `0x2FA100` (grupy VT1) i
`0x310430` (grupa 11, 2516 rekordów) wskazują następujące źródła. Zakres jest
półotwarty `[początek, koniec)` w złożonym `VT1.BIN`.

| TEX0 | Rekord VT1 | Zakres rekordu | Różne piksele |
| --- | ---: | --- | ---: |
| `3bcc79e4aa3fc971` | 2309 | [119657613, 119691760) | 0 |
| `3ec91d699bded6e5` | 2312 | [119769452, 119806042) | 0 |
| `4f2ac3bcca20f964` | 2450 | [124455713, 124477234) | 0 |
| `7a6002224ca4853b` | 2323 | [120186709, 120219443) | 0 |
| `19fc77adac2ba2f7` | 2449 | [124434234, 124455713) | 0 |
| `30cd4f2fce5e1417` | 2315 | [119874516, 119912366) | 0 |
| `220f9dc2962dbcdf` | 2319 | [120030685, 120070085) | 0 |
| `570510cf662eb2eb` | 641 (`+1` w etykiecie źródła) | [75335992, 75361059) | 0 |
| `ab2e4272aa470e82` | 947 | [82706873, 82731940) | 0 |
| `af309f022e6194e5` | 2447 | [124392362, 124413413) | 0 |
| `bcb0a57b6949eb04` | 2448 | [124413413, 124434234) | 0 |
| `c692285b22756998` | 949 | [82757444, 82782925) | 0 |
| `d6a1149287aae361` | 2451 | [124477234, 124495284) | 0 |
| `d9f9aa1b4debdef0` | 2452 | [124495284, 124513473) | 0 |
| `e2aa49f447f32b32` | 2317 | [119951084, 119996580) | 0 |
| `f50f614cadfe4d31` | 2326 | [120289575, 120323026) | 0 |
| `f89cc10ca4a70364` | 640 (`+1` w etykiecie źródła) | [75311167, 75335992) | 0 |
| `ffcc376601d825` | 2324 | [120219443, 120253913) | 0 |

Każdy z tych 18 zdekodowanych rekordów ma 262 672 B: 512 B CLUT, 262 144 B
obrazu PSMT8 512×512 i 16 B trailers. Obraz zaczyna się pod offsetem 512,
CLUT pod offsetem 0. Stosuje się odwrócony, stało-szerokościowy PSMT8 GS
(z niezależnym cross-checkiem dwóch implementacji), permutację CSM1 dla u16
CLUT i rozszerzenie kanałów 5-bitowych; alpha wynosi `0x80`, gdy jednostka
CLUT jest niezerowa, inaczej `0`. Etykieta `+1` jest zachowana jako metadane
źródła, nie jako uogólniona reguła wyboru palety. Pełne offsety, hashe i
porównania RGBA są w raporcie JSON.

### Pełnoekranowe `348abb…` — rekonstrukcja pamięci GS

To nie jest jedna zapisana tekstura TIM2. Źródłem jest chunk 6 VT1:
zakres zapisany `[10965424, 11433744)`, po dekompresji 2 349 392 B; cztery
rekordy TIM2 zaczynają się pod offsetami 783872, 980896, 1773776 i 2061584
(w zdekodowanym chunk). Rekonstrukcja wykonuje trzy zapisy PSMT8, a dopiero
potem odczytuje pełną teksturę 1024×512:

| Kolejność | Źródło i obraz | Offset obrazu / rozmiar | Zapis rekonstrukcji |
| --- | --- | --- | --- |
| 1 | TIM2 record 1 / picture 0 | 980960 / 131072 B | `TBP0=792`, `TBW=8`, odwrócony PSMT8 |
| 2 | TIM2 record 1 / picture 1 | 1118224 / 131072 B | `TBP0=1304`, `TBW=8`, odwrócony PSMT8 |
| 3 | TIM2 record 2 / picture 0 | 1773840 / 286720 B | `TBP0=0`, `TBW=10`, liniowy payload |

Dwa zapisy menu są względem siebie wymienne w tej rekonstrukcji; zapis tła musi
być ostatni. Paleta końcowa pochodzi z TIM2 record 2 / picture 0, offset 2060560,
1024 B, T32 z permutacją CSM1; jej hash to `d39dce73c5a902d4`. Odczyt końcowy
używa `TBP0=0`, `TBW=10`. Obliczony hash tekstury to `348abb38caf4d4b0`, a
pełne RGBA ma **0 różnych pikseli** i identyczny SHA-256 z referencją.

Wartości `TBP0=792` i `TBP0=1304` zostały odtworzone przez dokładne dopasowanie
adresów i pikseli, a następnie zweryfikowane pełnym porównaniem RGBA. Nie są to
odczyty z śladu runtime. Kontrolne `f8a74f…` służyło tylko do diagnozy wspólnych
wierszy; nie jest zaliczane do zbioru 33 i nie jest tu zgłaszane jako dopasowane.
