# SRW Z — strukturalne pokrycie tekstur (2026-12-28)

> **To jest ograniczony inwentarz strukturalny, nie pełny katalog tekstur gry
> i nie walidacja runtime.** Skan objął 27 wcześniej pobranych z Drive plików
> z `google_drive/`; nie otwarto, nie pobrano ani nie zmodyfikowano ISO
> właściciela. Liczby raw i BanLZ są liczbami wystąpień picture w widokach,
> nie unikalnymi teksturami runtime.

## Wynik skanu

Ponowny skan użył finalnego `discover_views` z `tools/srwz_batch.py` i
ograniczenia BanLZ 512 MiB. Zakres: **27 plików, 146 301 630 bajtów,
60 wystąpień raw picture, 1 085 wystąpień BanLZ picture i 6 błędów BanLZ**.
Nie wykonano pełnego dekodowania, upscalingu ani porównania z runtime GS.

| Plik | Bajty | raw picture | BanLZ picture | Błędy |
|---|---:|---:|---:|---:|
| `KvMData.bin` | 3 335 408 | 20 | 0 | 0 |
| `KvPData.bin` | 239 664 | 0 | 0 | 1 |
| `MtV_BGc.bin` | 29 951 936 | 0 | 196 | 0 |
| `mapmodel.bin` | 55 136 688 | 0 | 4 | 0 |
| `jtim.bin` | 7 539 728 | 24 | 0 | 0 |
| `NisVData.bin` | 555 056 | 0 | 8 | 0 |
| `MtV_Item.BIN` | 930 304 | 8 | 0 | 0 |
| `MtV_ProP.BIN` | 2 232 448 | 0 | 23 | 0 |
| `op0.bin` | 266 224 | 1 | 0 | 0 |
| `OP2.bin` | 266 352 | 1 | 0 | 0 |
| `AIDData.bin` | 50 672 | 0 | 1 | 0 |
| `tba.bin` | 538 176 | 0 | 11 | 0 |
| `tricmn.bin` | 677 424 | 6 | 0 | 1 |
| `veff2dx.bin` | 36 890 512 | 0 | 842 | 0 |
| `MtVZknKW.bin` | 29 936 | 0 | 0 | 0 |
| `MtVZknPt.bin` | 293 696 | 0 | 0 | 0 |
| `MtVZknRt.bin` | 185 600 | 0 | 0 | 0 |
| `MtV_ProS.BIN` | 9 056 | 0 | 0 | 0 |
| `compdata.bn` | 144 990 | 0 | 0 | 0 |
| `SLPS_258.87` | 3 471 624 | 0 | 0 | 0 |
| `hb.bin` | 31 152 | 0 | 0 | 0 |
| `siPi.bin` | 14 928 | 0 | 0 | 1 |
| `siRb.bin` | 9 684 | 0 | 0 | 0 |
| `siWp.bin` | 135 576 | 0 | 0 | 1 |
| `sibg.bin` | 1 836 | 0 | 0 | 0 |
| `mapname.bin` | 49 920 | 0 | 0 | 1 |
| `srvc.bin` | 3 313 040 | 0 | 0 | 1 |

## Błędy w tym ograniczonym skanie

| Źródło / widok | Rekord / offset kontenera | Komunikat |
|---|---|---|
| `KvPData.bin` / BanLZ | 1 / 81942 | output 19480444546 exceeds limit 536870912 |
| `tricmn.bin` / BanLZ | 0 / 4 | output 530686160803712 exceeds limit 536870912 |
| `siPi.bin` / BanLZ | 1 / 145 | distance 127 exceeds output at 31 |
| `siWp.bin` / BanLZ | 0 / 0 | literal count 0 at 0x18 |
| `mapname.bin` / BanLZ | 0 / 0 | distance 106688 exceeds output at 2 |
| `srvc.bin` / BanLZ | 1 / 131 | distance 127 exceeds output at 31 |

Te błędy są zachowane jako wynik negatywny dla wskazanych widoków. Nie są
dowodem braku tekstur w innych plikach ani w runtime. Wcześniejsze błędy z
innych skanów nie są dodawane do tej tabeli jako nowy wynik.

## Multi-picture records i jawne powiązania CLUT

Strukturalny parser nie zakłada, że wszystkie picture w rekordzie mają wspólny
CLUT ani że offset `tim2_off` jest wystarczającym identyfikatorem picture:

- `mapmodel.bin`, BanLZ rekord 0: TIM2 `3984`, cztery 32×32 PSMT4 picture;
  każdy ma `total=624`, CLUT 64 bajty/16 wpisów. Nagłówki picture znajdują się
  pod `4000`, `4624`, `5248`, `5872` wewnątrz widoku.
- `tricmn.bin`, raw TIM2 `89840`: dwa 512×256 PSMT4 picture; pierwszy ma CLUT
  1536 bajtów/384 wpisy, drugi zero. TIM2 `222560` ma cztery picture; pierwszy
  ma CLUT 1792 bajty/448 wpisy, pozostałe zero.

Dlatego batch wymaga jawnego wskazania picture/CLUT dla takich przypadków.
Nie wolno zgadywać wspólnej palety ani przesuwać offsetu o stałą wartość zamiast
kolejno po `total` każdego picture. Szczegóły powiązań i testy syntetyczne są w
[`TEXTURE_PIPELINE.md`](TEXTURE_PIPELINE.md).

## Granice i artefakty przeglądu

- Nie ma tu twierdzenia o kompletności `complete=true`; strukturalny skan ma
  `complete=false`, a runtime pozostaje niezweryfikowany.
- Historyczny skan `twp.bin` (1 244 rekordy, 7 001 picture, zero dopasowań do
  koreańskiej listy TEX0 i zero błędów skanera) jest osobnym, ograniczonym
  wynikiem negatywnym, nie częścią powyższego inwentarza ani dowodem braku
  tekstur.
- Siedem kandydatów `KvMData.bin` do mech/portrait jest opisanych w
  [`VISUAL_REVIEW_MECHS_PORTRAITS_2026-12-28.md`](VISUAL_REVIEW_MECHS_PORTRAITS_2026-12-28.md).
  **Właściciel musi jeszcze ocenić ten zestaw**; nie przejmujemy werdyktów z
  wcześniejszych zestawów V02–V07.
- Lokalne surowe JSON-e skanu i PNG-e przeglądu pozostają w ignorowanym
  `local/`/`/tmp`; do repozytorium trafiają tylko metadane i wnioski.
