# SRW Z — wizualna weryfikacja V02–V07 (2026-12-28)

> Niniejszy dokument dotyczy wyłącznie wcześniejszego zestawu V02–V07. Nowy,
> osobny zestaw siedmiu kandydatów `KvMData.bin` jest opisany w
> [`VISUAL_REVIEW_MECHS_PORTRAITS_2026-12-28.md`](VISUAL_REVIEW_MECHS_PORTRAITS_2026-12-28.md)
> i ma własny, osobny werdykt właściciela; nie jest on przenoszony na V02–V07.

## Status i zakres

- Wygenerowano **11 kandydackich PNG-ów** z **sześciu różnych binarnych plików gry**: PSMT8/PSMT4, T32/T16, widoki raw/BanLZ oraz wymiary 256×256, 320×320, 512×256, 512×512 i 640×352.
- Dla większości obrazów zapisano parę wariantów z jawną, różną permutacją CLUT. To jest test podglądu dekodera, nie dowód poprawnego runtime.
- Właściciel przekazał werdykt wizualny dla V02–V07; zapisano go poniżej. Jest to ocena wyglądu kandydatek, nie potwierdzenie poprawności dekodera ani runtime.
- Nie użyto ISO, `dumps.zip`, referencyjnych PNG-ów ani skalowania. Wszystkie kandydatki pochodzą z plików pobranych z Drive. Żaden wynik nie jest walidacją PCSX2.

## Wejścia i tożsamości źródeł

| Plik źródłowy | Drive file ID | Bajty | SHA-256 |
|---|---|---:|---|
| `MtV_Item.BIN` | `1J5TUvq2pIpALx5Ti_5rlPYH8jECFvbBT` | 930304 | `b4e7d610227abf8172fc2136d283494f01dd0e373b774b424d9840841881e3b0` |
| `MtV_ProP.BIN` | `1QsJfoimgokg1bWLX8pvY6dmNPM-raL5H` | 2232448 | `3bb30842097353b75da9d4a89bddef1392336d5cf325644aa2059d3fd6ce9ed3` |
| `NisVData.bin` | `1fDB5UVbfEoSDY83FY1P3bzJICltswNOh` | 555056 | `63afc46aeb19b41cf7332c7c298ab8bb1c7089f306d4eb4e77bce72e8dbece9c` |
| `KvMData.bin` | `19-AaPGhtAM6enhruDdufqC42aelg9TIW` | 3335408 | `cd469075dd56c5fe1ba0c03ad4b5878b1684e7b0d22a7129c1b71cb14087f9a8` |
| `jtim.bin` | `1WYGY8BpKCOhmp-dKmDePA_9jlmlTcrfg` | 7539728 | `c02f0b01a20024243c6fce96ffaa423feba7239dacf19309583ee97ac2c24b56` |
| `op0.bin` | `1PiKXjPqPBmIHmn4W7ZsD7tS9WfV_H1fJ` | 266224 | `27f5a051ef406385f826764455b9bbedcdd999b87233c2ee21843898b29fc970` |

## Metoda i ważna korekta wykonawcza

Użyto strukturalnego `discover_views`/`find_tim2`, a następnie liniowego dekodowania indeksowanego TIM2 z jawnym CLUT (`unit=0`, `TA0=TA1=128`, `AEM=0`). Dla BanLZ dekodowano **bajty rozpakowanego widoku rekordu** (`view.data`), nie oryginalny skompresowany plik.

Pierwsza lokalna pomocnicza wersja skryptu błędnie używała oryginalnego skompresowanego pliku dla V03/V04. Jej obrazy zostały odrzucone i **nie wgrano ich na Drive**. Poniższy zestaw został wygenerowany ponownie z poprawnym strumieniem; nie traktujemy starej próby jako wyniku eksperymentu.

Identyczności rozpakowanych widoków BanLZ:

| Widok | Kontener offset | Bajty widoku | SHA-256 widoku |
|---|---:|---:|---|
| `MtV_Item.BIN` / `raw` | 0 | 930304 | `b4e7d610227abf8172fc2136d283494f01dd0e373b774b424d9840841881e3b0` |
| `MtV_ProP.BIN` / `banlz[2]` | 444576 | 226400 | `4f480f530fb490e3b4970e77b3c935454a82143d067c20278b4ac872c78ea4bf` |
| `NisVData.bin` / `banlz[1]` | 169504 | 650496 | `1b4496d041aba457748f53be89fa4d5589ba8338ad9e12ebb02e0c5bae3480c3` |
| `KvMData.bin` / `raw` | 0 | 3335408 | `cd469075dd56c5fe1ba0c03ad4b5878b1684e7b0d22a7129c1b71cb14087f9a8` |
| `jtim.bin` / `raw` | 0 | 7539728 | `c02f0b01a20024243c6fce96ffaa423feba7239dacf19309583ee97ac2c24b56` |
| `op0.bin` / `raw` | 0 | 266224 | `27f5a051ef406385f826764455b9bbedcdd999b87233c2ee21843898b29fc970` |

Dla widoków raw hash widoku jest równy hashowi źródłowego pliku. Offsety `TIM2`, `image` i `CLUT` w tabeli kandydatów są offsetami **wewnątrz wskazanego widoku**.

## Kandydatki do oceny właściciela

| Review | Artefakt | Źródło / widok / offsety | Wymiary, PSM, CLUT | SHA-256 PNG | Candidate Drive ID |
|---|---|---|---|---|---|
| V02 | `SRW_Z_V02_MtV_Item_320x320_PSM19_T3_tested.png` | `MtV_Item.BIN` / `raw`; kontener 0; TIM2 `0x0`; image `0x40`; CLUT `0x19040` | 320×320; PSM 19; T3/256 entry; `tested-256`; TEX0 512×512 (MISMATCH) | `0a6f9c592a166a78083da27b6251e98be969047cf7212506f53d0e810652efd1` | `1JqmjJ4tMg04UJAXbYvT1vADLCz7jAGuH` |
| V02 | `SRW_Z_V02_MtV_Item_320x320_PSM19_T3_raw.png` | `MtV_Item.BIN` / `raw`; kontener 0; TIM2 `0x0`; image `0x40`; CLUT `0x19040` | 320×320; PSM 19; T3/256 entry; `none`; TEX0 512×512 (MISMATCH) | `4bef28576f716bbe1f1dedf9f905dfad5a6c106e6931609be7e8081a5da3b9cb` | `16-JY83CaNVHbb1jHcXcNtQGOLCvyFtBQ` |
| V03 | `SRW_Z_V03_MtV_ProP_640x352_PSM19_T3_tested.png` | `MtV_ProP.BIN` / `banlz[2]`; kontener 444576; TIM2 `0x20`; image `0x60`; CLUT `0x37060` | 640×352; PSM 19; T3/256 entry; `tested-256`; TEX0 1024×512 (MISMATCH) | `4de618afe4984cf441a4bdffdf6f50757c3052a3608df6b15d6cbbb4aeffa580` | `1-j8SxRHXRzse39QzS48pHq_VFI0PnUcA` |
| V03 | `SRW_Z_V03_MtV_ProP_640x352_PSM19_T3_raw.png` | `MtV_ProP.BIN` / `banlz[2]`; kontener 444576; TIM2 `0x20`; image `0x60`; CLUT `0x37060` | 640×352; PSM 19; T3/256 entry; `none`; TEX0 1024×512 (MISMATCH) | `d5d003113329ff63c8490a034b3209e733040dec1ae27076268ef851383b18ca` | `1xbAIVWCsF1sYYttGoBr-RadBA_w12Gp-` |
| V04 | `SRW_Z_V04_NisVData_512x256_PSM19_T3_tested.png` | `NisVData.bin` / `banlz[1]`; kontener 169504; TIM2 `0x40`; image `0x80`; CLUT `0x20080` | 512×256; PSM 19; T3/256 entry; `tested-256`; TEX0 512×256 (match) | `1886a0bc3cdefd5c09a5c2d8f6501f9f0f212a92a26de6427cb6f9b82e8882bb` | `1uB3q8GxwrWkVj2OsGKZWOb_iL7xJA7Qt` |
| V04 | `SRW_Z_V04_NisVData_512x256_PSM19_T3_raw.png` | `NisVData.bin` / `banlz[1]`; kontener 169504; TIM2 `0x40`; image `0x80`; CLUT `0x20080` | 512×256; PSM 19; T3/256 entry; `none`; TEX0 512×256 (match) | `f0bd72ebb66ae9fd5de2b9073757250fe72223fa8ffe48ba5ddfe2494078cf91` | `1K54Ri0aQSf0J1efkzDnd8UYT654bzwnl` |
| V05 | `SRW_Z_V05_KvMData_256x256_PSM20_T1_raw.png` | `KvMData.bin` / `raw`; kontener 0; TIM2 `0x41200`; image `0x41240`; CLUT `0x49240` | 256×256; PSM 20; T1/16 entry; `none`; TEX0 256×256 (match) | `d92c5804e034ad11229cccd0d7df0cf6164d1f2f903b810c500805c8f51dc935` | `1jTUhb6HvZGua_57E9g3Q9bl2B3QN4pAv` |
| V06 | `SRW_Z_V06_jtim_512x256_PSM20_T3_raw.png` | `jtim.bin` / `raw`; kontener 0; TIM2 `0x3840d0`; image `0x384110`; CLUT `0x394110` | 512×256; PSM 20; T3/16 entry; `none`; TEX0 512×256 (match) | `a8de01c7e01906d9e53069de7325115886121d562b6afe74347b94affab18316` | `1GB-kA_SePg1aTcyda0YanKZpTGbTxb36` |
| V06 | `SRW_Z_V06_jtim_512x256_PSM20_T3_pcsx2.png` | `jtim.bin` / `raw`; kontener 0; TIM2 `0x3840d0`; image `0x384110`; CLUT `0x394110` | 512×256; PSM 20; T3/16 entry; `pcsx2-t32i4`; TEX0 512×256 (match) | `0cc06366a6212c4cbbaf55d7221d21e363db845170277c9d559e832d69d9cf59` | `1w6LyqaB5Yb4_IpGL3eVE2RVWTfEn_hbL` |
| V07 | `SRW_Z_V07_op0_512x512_PSM19_T3_tested.png` | `op0.bin` / `raw`; kontener 0; TIM2 `0x10`; image `0x50`; CLUT `0x40050` | 512×512; PSM 19; T3/256 entry; `tested-256`; TEX0 512×512 (match) | `de49e30aa953294d3ac07672b4150e9ca509f348f608bf7a98774d63ed99e3d5` | `13v3X3zSFHLrdAWO1kQgb_0wHyXoL4dsW` |
| V07 | `SRW_Z_V07_op0_512x512_PSM19_T3_raw.png` | `op0.bin` / `raw`; kontener 0; TIM2 `0x10`; image `0x50`; CLUT `0x40050` | 512×512; PSM 19; T3/256 entry; `none`; TEX0 512×512 (match) | `938962015ca72b7db8982e2026dfb62b2134fac2e8acd591167b69c0d8c5d8b4` | `1BnFYh98LF_TWJotnBd_ZARLHSeU9kkji` |

Wszystkie 11 kandydatów ma różne hashe RGBA; nie traktujemy ich jako niezależnych dowodów runtime. `V02` i `V03` mają wymiary TIM2 różne od deklarowanych wymiarów TEX0; `V04`–`V07` mają zgodne wymiary, ale zgodność strukturalna również nie jest dowodem runtime.

## Werdykt wizualny właściciela (2026-12-28)

| Review | Werdykt właściciela |
|---|---|
| V02 | Obie wersje (`tested-256`, `none`) to ładne tekstury przedmiotów; wyglądają na takie same. |
| V03 | Obie wersje to tekstura mapy; minimalne różnice, obie wyglądają na poprawne. |
| V04 | Ikony, ale całkowicie nieczytelne i zaszumione; obie wersje. |
| V05 | Tylko jedna wygenerowana wersja (`none`): czarno-biały układ scalony, wygląda na poprawną teksturę. |
| V06 | Obie wersje wyglądają na elementy UI, są wyraźne, ale różnią się kolorem. |
| V07 | Obie wersje są kompletnie nieczytelne — mazie/szum. |

Werdykt dotyczy tylko tych konkretnych offsetów i założeń CLUT. V04/V07 są
wynikami negatywnymi dla tych kandydatek, nie dowodem braku tekstur w całych
plikach. V02/V03/V05/V06 nie są jeszcze dowodem runtime. Dla V06 nie wybieramy
koloru bez dodatkowego wskazania właściciela lub niezależnego odniesienia.

## Artefakty pomocnicze i upload

Folder Drive: `SRWZ` (`1HnENcLdKxc_2j3k5CBewUhyvYrXFhKl0`). Lista po nazwie zwróciła 16 plików, bez następnej strony. Dla wszystkich 16 plików zgodne są rozmiary i MD5 lokalne z metadanymi Drive.

| Artefakt | Drive file ID | Bajty | MD5 |
|---|---|---:|---|
| `SRW_Z_VISUAL_REVIEW_2026-12-28_contact.png` | `1_O3sRpStwg674chxkMfENMV1fnFEDR0y` | 332976 | `5f3712b00c2f57b4c48cc4b8b5eb183f` |
| `SRW_Z_VISUAL_REVIEW_2026-12-28_manifest.json` | `1NPA6mNLKwXiDJWLLz6r_LwE7HP8NaKe7` | 17170 | `748819f7a7a80534dbd558fecceaaeb1` |
| `SRW_Z_VISUAL_REVIEW_2026-12-28_README.txt` | `1JXEh5RLJs-wwo7lccrn2VaWa6VRdwOLb` | 725 | `d41c614bbe32fbfd88961272fb993de1` |
| `SRW_Z_VISUAL_REVIEW_2026-12-28.zip` | `1Ko5nlaUNPocRVrXtNrm4-1TsX7RWMIXH` | 1383955 | `089e6269de5a5a4b0e051b4e8936c525` |
| `SRW_Z_VISUAL_REVIEW_2026-12-28_package_receipt.json` | `10W0qPUGyMWxGt_OsrhOEC_yIZrhDK6Dt` | 186 | `096fa5dd006ac2f342c506811de33fbb` |

ZIP: 1383955 B, SHA-256 `d95d47279b0bdf28c7885079b914852a14184a708f07298f0358a740a0a09e16`, `testzip()=None`, 14 członków (11 PNG + kontakt + manifest + README). Receipt Drive nie jest członkiem ZIP; zawiera go osobny plik lokalny i wpis w tej dokumentacji.

Pełny manifest z offsetami obrazów/palety, hashami widoków, RGBA i parametrami znajduje się w Drive pod ID `1NPA6mNLKwXiDJWLLz6r_LwE7HP8NaKe7`; lokalna kopia to `srw-z-translation/local/visual-review/final/SRW_Z_VISUAL_REVIEW_2026-12-28_manifest.json`. Receipt uploadu z wszystkimi 16 ID i MD5 znajduje się lokalnie w `srw-z-translation/local/visual-review/final/SRW_Z_VISUAL_REVIEW_2026-12-28_drive_receipt.json`.

## Wyniki negatywne i granice wniosków

- Dla `KvMData.bin`, TIM2 `0x41200`, próba `pcsx2-t16i4` zakończyła się: `IndexError('index 16 is out of bounds for axis 0 with size 16')`. Nie wygenerowano ani nie wgrano tego wariantu; jest to wynik negatywny, nie kandydatka tekstury.
- Nie wykonano rzeczywistego ISO/PCSX2/GSdump/capture. Nie modelujemy runtime regionów, transferów, nakładania się, mipmap ani stanu CLUT. Obraz wyglądający na teksturę lub szum nie rozstrzyga poprawności dekodera.
- Odrzucony wcześniejszy kontrolny portret Rand (`KvMData.bin` TIM2 `0x5a2b0`) nie jest źródłem ani kandydatką tego zestawu. `V05` używa innego rekordu (`0x41200`, PSMT4).

## Następny krok

Werdykt właściciela został zapisany powyżej. V02/V03/V05 wyglądają na tekstury,
a V06 na wyraźne elementy UI; wszystkie cztery mogą służyć jako kontrolne przykłady
do dalszego, ukierunkowanego testu. V04/V07 są negatywne dla tych konkretnych
kandydatek. Nie wybieramy jeszcze
jednoznacznie poprawnej ścieżki dekodowania: V06 pozostawia niejednoznaczność koloru,
a V02/V03 nie rozstrzygają runtime. Następnym krokiem technicznym jest nowy, jawnie
opisany test CLUT/regionów dla tych niejednoznaczności, a ostatecznej walidacji
wymaga rzeczywisty zrzut PCSX2/ISO.
