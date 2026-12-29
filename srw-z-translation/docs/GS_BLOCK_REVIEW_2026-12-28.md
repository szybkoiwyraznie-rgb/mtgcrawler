# SRW Z — diagnostyka GS block-stream W02–W07 (2026-12-28)

## Status

- To jest **osobny eksperyment diagnostyczny**, nie nowy pipeline i nie dowód runtime.
- Wgrano 5 plików do Drive `SRWZ`: arkusz kontaktowy, manifest, README, ZIP i receipt. Osobne PNG-i są członkami ZIP-a; nie utworzono dla nich osobnych Drive ID.
- Wstępna obserwacja agenta: ta ścieżka pogarsza kontrole V02/V03/V05 i nie naprawia V04/V06/V07. **Właściciel ma potwierdzić werdykt wizualny**; nie traktujemy tej obserwacji jako zatwierdzenia właściciela.

## Metoda

Dla każdego wybranego rekordu surowy payload indeksowany TIM2 został skopiowany sekwencyjnie do wyzerowanej pamięci GS, a następnie odczytany przez `GsLayout.pa` z jawnymi `TBP0/TBW`. Dla BanLZ użyty został rozpakowany `view.data`. Nie modelowano transferów, regionów, nakładania się, mipmap ani runtime CLUT. To nie jest ponowne przeliczanie samego skalarnego `pa`; to nowy test wizualny interpretacji payloadu jako sekwencyjnego bloku GS.

## Wejścia

| Plik | Drive file ID | Bajty | SHA-256 |
|---|---|---:|---|
| `MtV_Item.BIN` | `1J5TUvq2pIpALx5Ti_5rlPYH8jECFvbBT` | 930304 | `b4e7d610227abf8172fc2136d283494f01dd0e373b774b424d9840841881e3b0` |
| `MtV_ProP.BIN` | `1QsJfoimgokg1bWLX8pvY6dmNPM-raL5H` | 2232448 | `3bb30842097353b75da9d4a89bddef1392336d5cf325644aa2059d3fd6ce9ed3` |
| `NisVData.bin` | `1fDB5UVbfEoSDY83FY1P3bzJICltswNOh` | 555056 | `63afc46aeb19b41cf7332c7c298ab8bb1c7089f306d4eb4e77bce72e8dbece9c` |
| `KvMData.bin` | `19-AaPGhtAM6enhruDdufqC42aelg9TIW` | 3335408 | `cd469075dd56c5fe1ba0c03ad4b5878b1684e7b0d22a7129c1b71cb14087f9a8` |
| `jtim.bin` | `1WYGY8BpKCOhmp-dKmDePA_9jlmlTcrfg` | 7539728 | `c02f0b01a20024243c6fce96ffaa423feba7239dacf19309583ee97ac2c24b56` |
| `op0.bin` | `1PiKXjPqPBmIHmn4W7ZsD7tS9WfV_H1fJ` | 266224 | `27f5a051ef406385f826764455b9bbedcdd999b87233c2ee21843898b29fc970` |

## Kandydatki diagnostyczne (członkowie ZIP-a)

| Review | Artifact / ZIP member | Source / view / TIM2 | Dimensions / PSM / TBP0 / TBW | CLUT | SHA-256 PNG |
|---|---|---|---|---|---|
| W02 | `SRW_Z_W02_MtV_Item_320x320_PSM19_T3_GSB_tested.png` | `MtV_Item.BIN` / `raw` / `0x0` | 320×320 / PSM 19 / 0 / 6 | T3/256 / `tested-256` | `90bf6966805e2c46a8ad933000c39989d43e52396e2bc0d9b808522c981507ce` |
| W02 | `SRW_Z_W02_MtV_Item_320x320_PSM19_T3_GSB_raw.png` | `MtV_Item.BIN` / `raw` / `0x0` | 320×320 / PSM 19 / 0 / 6 | T3/256 / `none` | `6146f989b4e71a1a1de94aea738dffa46fc7ad534eb7077ff30dd4d0171180ee` |
| W03 | `SRW_Z_W03_MtV_ProP_640x352_PSM19_T3_GSB_tested.png` | `MtV_ProP.BIN` / `banlz[2]` / `0x20` | 640×352 / PSM 19 / 0 / 10 | T3/256 / `tested-256` | `e8ee6cf71dea9516bf85f5da02cdea893d7a9cd787a848b15f597b7838b5f521` |
| W03 | `SRW_Z_W03_MtV_ProP_640x352_PSM19_T3_GSB_raw.png` | `MtV_ProP.BIN` / `banlz[2]` / `0x20` | 640×352 / PSM 19 / 0 / 10 | T3/256 / `none` | `c6289406311f09fbb1f34ea2286434f16ae14d81687c8e78361f2a5285d2c919` |
| W04 | `SRW_Z_W04_NisVData_512x256_PSM19_T3_GSB_tested.png` | `NisVData.bin` / `banlz[1]` / `0x40` | 512×256 / PSM 19 / 0 / 8 | T3/256 / `tested-256` | `7e38db297b18221a94227a8fc7414bfe500dc2e6e2c8cca6f6d8ef5d50eac5c4` |
| W04 | `SRW_Z_W04_NisVData_512x256_PSM19_T3_GSB_raw.png` | `NisVData.bin` / `banlz[1]` / `0x40` | 512×256 / PSM 19 / 0 / 8 | T3/256 / `none` | `3f77e8643397906ee601330e0aef080f1e83734b72356fb31d9bfa3a507e79bc` |
| W05 | `SRW_Z_W05_KvMData_256x256_PSM20_T1_GSB_raw.png` | `KvMData.bin` / `raw` / `0x41200` | 256×256 / PSM 20 / 0 / 4 | T1/16 / `none` | `0bc4e95cf70c8e611ff755f75199389d44a579449678d10a18fceb7864fa9000` |
| W06 | `SRW_Z_W06_jtim_512x256_PSM20_T3_GSB_raw.png` | `jtim.bin` / `raw` / `0x3840d0` | 512×256 / PSM 20 / 0 / 8 | T3/16 / `none` | `1bd31b3eaf3d0c6bde0f415d2e846e1357128814375b848995ed897606597eb9` |
| W06 | `SRW_Z_W06_jtim_512x256_PSM20_T3_GSB_pcsx2.png` | `jtim.bin` / `raw` / `0x3840d0` | 512×256 / PSM 20 / 0 / 8 | T3/16 / `pcsx2-t32i4` | `b42b4f1c8abc1152e4661fbd87ef5cd18ea4f4136ef65f0507dbe294486bf726` |
| W07 | `SRW_Z_W07_op0_512x512_PSM19_T3_GSB_tested.png` | `op0.bin` / `raw` / `0x10` | 512×512 / PSM 19 / 0 / 8 | T3/256 / `tested-256` | `f67c28b14053aa16dab95ee470a1f16421835b22c5bc66593a370340e899c4df` |
| W07 | `SRW_Z_W07_op0_512x512_PSM19_T3_GSB_raw.png` | `op0.bin` / `raw` / `0x10` | 512×512 / PSM 19 / 0 / 8 | T3/256 / `none` | `d878b0ef8c2a78f364f4aae54ec9e5ae36fb9306c8cbad0ddf9f163a9bbd4f68` |

Pełne offsety `image`/`CLUT`, hashe widoków i payloadów, liczba unikalnych adresów GS oraz hashe RGBA są w manifeście Drive o ID `1zaTjBjhYbseifpAhpEGOGjHsMmUdd6Cb`.

## Pakiet i identyfikatory Drive

ZIP: `SRW_Z_GS_BLOCK_REVIEW_2026-12-28.zip`, 1743776 B, SHA-256 `e107fed91534cf0a90493d31453f62763f1ad2815c47654b7087d85b82b0a3c1`, `testzip()=None`, 14 członków (11 PNG + kontakt + manifest + README).

| Artefakt | Drive file ID | Bajty | MD5 |
|---|---|---:|---|
| `SRW_Z_GS_BLOCK_REVIEW_2026-12-28_contact.png` | `1YlioGtQV1JCIKOGu7_ipiW_i_sKY8Ssb` | 418635 | `6457b33c694615e0c1bf1dff67e4e0fb` |
| `SRW_Z_GS_BLOCK_REVIEW_2026-12-28_manifest.json` | `1zaTjBjhYbseifpAhpEGOGjHsMmUdd6Cb` | 18118 | `9ab7454dedd9a86582dd2ec5fcb42915` |
| `SRW_Z_GS_BLOCK_REVIEW_2026-12-28_README.txt` | `1Ewo9hsvKeA_CkfqtjiSHWkug3lX2wY3B` | 498 | `27afc2abb08b88759c84a7265f2d16d4` |
| `SRW_Z_GS_BLOCK_REVIEW_2026-12-28.zip` | `1_bhsS0H5KwAA4TehnV9hXuYICWgrzfzm` | 1743776 | `b110add2a3024361725dfe7ce260fc74` |
| `SRW_Z_GS_BLOCK_REVIEW_2026-12-28_package_receipt.json` | `1l6eARoqG5UpdzRQkI3W-l_QEU0xJTMJp` | 969 | `e47e7bb12875e76c5b17d74a8aa6e282` |

Lista Drive zwróciła 5 plików bez następnej strony; wszystkie MD5 i rozmiary są zgodne z lokalnymi plikami.

## Wniosek i następny krok

- **Nie przyjmujemy GS-block jako ogólnej ścieżki dekodowania.** Wstępnie pogarsza on pozytywne kontrole V02/V03/V05; V04/V06/V07 pozostają nieczytelne lub zbyt rzadkie. To wymaga potwierdzenia właściciela, ale nie ma podstaw do wprowadzania tej ścieżki do pipeline’u.
- Liniowy TIM2 + jawny CLUT pozostaje obecnym kandydatem dla V02/V03/V05 wyłącznie na podstawie wcześniejszej oceny wizualnej; nie jest to walidacja runtime.
- Następny krok to ocena tego diagnostycznego arkusza przez właściciela oraz rozstrzygnięcie koloru V06 (`raw` versus `pcsx2-t32i4`). Dopiero potem sensowny jest ukierunkowany test skojarzenia CLUT dla V04/V07 na podstawie nowego dowodu strukturalnego lub niezależnego zrzutu PCSX2, nie kolejny szeroki skan.
