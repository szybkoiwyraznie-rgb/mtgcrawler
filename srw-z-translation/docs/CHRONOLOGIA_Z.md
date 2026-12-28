# Chronologia scenariusza SRW Z — kolejność rozgrywki

Tabela porządkująca wszystkie rekordy STAGE.BIN wg kolejności, w jakiej gra rozgrywa je w fabule. Przydatna też dla Czytanek.

## Źródła i metoda

- Tabela scenariusza w COMPDATA.BN: 48-bajtowe wpisy od offsetu 0x5E150 (185 wpisów). Wpis n (0-based) ↔ rekord STAGE.BIN n+1 — zweryfikowane zgodnością z synopsami HSFC oraz kotwicami: rec1 = odc. 1 trasy Setsuko, rec13 = odc. 1 trasy Rand. Parser: `compdata_index.extract_scenario_chart`.
- Pola wpisu: bajt 4 = rozdział, bajt 5 = numer odcinka (prologi Rand/Setsuko liczą od 1; przejścia rozgałęzień powtarzają numery), bajt 7 = 0x63 dla rekordów rozgałęzień/wyboru za główną tabelą, u16 @+28 = id sceny (duplikaty = warianty tego samego odcinka).
- Struktura tras (punkty wyboru) zgodna z wykresem gry: wybór bohatera na starcie (Setsuko/Rand), Pacyfik/Gallia przy odc. 15, Gibraltar/pogranicze i Renton/statki przy odc. 32, ZEUTH/ZAFT przed odc. 48.

## Uwagi o kolejności

- **Rozgałęzienia**: przy każdym wyborze gra pozwala zdecydować, którą ścieżkę gra się najpierw; obie są grane. W tabeli ścieżki wypisano w kolejności A→B (Pacyfik przed Gallią).
- **Warianty odcinków**: duplikaty id w wykresie (np. odc. 1–9 prologów i odc. 21–25) to alternatywne wersje sceny rozgrywane zależnie od trasy/wyborów.
- **Sceny rozgałęzienia** (krótkie rekordy przy swoim odcinku, wpisy 162–179 wykresu) wstawiono zaraz po odcinku, do którego należą.
- **Poza fabułą**: rec0 = teksty systemowe; rec185–186 = samouczki (gaidansu); rec181–184 i 187–204 = puste/prawie puste rekordy techniczne spoza wykresu (rec203 ma dialogi, rec204 to `stg_clear.bin`).

## Tabela

| Lp. | Scena w pakiecie | Rekord | Plik sceny | Plik pakietu | Trasa/sekcja | Odc. | Tytuł (JP) | id | Uwagi |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | rec0 | rec0 | 00-system | system gry | — | — | — |  |
| 2 | 2 | rec185 | stg_500.bin | 01-samouczek | samouczek (poza fabułą) | 0 | ガイダンスシナリオ | 600 |  |
| 3 | 3 | rec186 | stg_501.bin | 01-samouczek | samouczek (poza fabułą) | — | — | — | drugi wariant samouczka (brak wpisu w wykresie odcinków) |
| 4 | 4 | rec1 | stg_001.bin | 02-prolog-setsuko | Setsuko (prolog) | 1 | ザ・ライトスタッフ | 1 |  |
| 5 | 5 | rec2 | stg_002.bin | 02-prolog-setsuko | Setsuko (prolog) | 2 | 怒れる瞳 | 2 |  |
| 6 | 6 | rec3 | stg_003a.bin | 02-prolog-setsuko | Setsuko (prolog) | 3 | 二つの世界 | 3 | wariant odcinka — w wykresie gry scena id 3 występuje 2 razy (wersje alternatywne) |
| 7 | 7 | rec4 | stg_003b.bin | 02-prolog-setsuko | Setsuko (prolog) | 3 | 二つの世界 | 3 | wariant odcinka — w wykresie gry scena id 3 występuje 2 razy (wersje alternatywne) |
| 8 | 8 | rec5 | stg_004.bin | 02-prolog-setsuko | Setsuko (prolog) | 4 | 異星人襲来 | 4 |  |
| 9 | 9 | rec6 | stg_005.bin | 02-prolog-setsuko | Setsuko (prolog) | 5 | 目覚めの日 | 5 |  |
| 10 | 10 | rec7 | stg_006.bin | 02-prolog-setsuko | Setsuko (prolog) | 6 | 超重神降臨 | 6 |  |
| 11 | 11 | rec8 | stg_007a.bin | 02-prolog-setsuko | Setsuko (prolog) | 7 | 月光、怒りに染めて | 7 | wariant odcinka — w wykresie gry scena id 7 występuje 2 razy (wersje alternatywne) |
| 12 | 12 | rec9 | stg_007b.bin | 02-prolog-setsuko | Setsuko (prolog) | 7 | 月光、怒りに染めて | 7 | wariant odcinka — w wykresie gry scena id 7 występuje 2 razy (wersje alternatywne) |
| 13 | 13 | rec10 | stg_008.bin | 02-prolog-setsuko | Setsuko (prolog) | 8 | 世界の終わる時 | 8 |  |
| 14 | 14 | rec11 | stg_009a.bin | 02-prolog-setsuko | Setsuko (prolog) | 9 | 時空破壊 | 9 | wariant odcinka — w wykresie gry scena id 9 występuje 2 razy (wersje alternatywne) |
| 15 | 15 | rec12 | stg_009b.bin | 02-prolog-setsuko | Setsuko (prolog) | 9 | 時空破壊 | 9 | wariant odcinka — w wykresie gry scena id 9 występuje 2 razy (wersje alternatywne) |
| 16 | 16 | rec13 | stg_010.bin | 03-prolog-rand | Rand (prolog) | 1 | さすらいの修理屋 | 10 |  |
| 17 | 17 | rec14 | stg_011.bin | 03-prolog-rand | Rand (prolog) | 2 | 旅立ちの日 | 11 |  |
| 18 | 18 | rec15 | stg_012.bin | 03-prolog-rand | Rand (prolog) | 3 | 掟破りの助っ人達 | 12 |  |
| 19 | 19 | rec16 | stg_013.bin | 03-prolog-rand | Rand (prolog) | 4 | それぞれの旅、それぞれの事情 | 13 |  |
| 20 | 20 | rec17 | stg_014a.bin | 03-prolog-rand | Rand (prolog) | 5 | ムーン・ライダーズ | 14 | wariant odcinka — w wykresie gry scena id 14 występuje 2 razy (wersje alternatywne) |
| 21 | 21 | rec18 | stg_014b.bin | 03-prolog-rand | Rand (prolog) | 5 | ムーン・ライダーズ | 14 | wariant odcinka — w wykresie gry scena id 14 występuje 2 razy (wersje alternatywne) |
| 22 | 22 | rec19 | stg_015.bin | 03-prolog-rand | Rand (prolog) | 6 | 祭りの夜に | 15 |  |
| 23 | 23 | rec20 | stg_016.bin | 03-prolog-rand | Rand (prolog) | 7 | 月の女神 | 16 |  |
| 24 | 24 | rec21 | stg_017.bin | 03-prolog-rand | Rand (prolog) | 8 | 天翅の記憶 | 17 |  |
| 25 | 25 | rec22 | stg_018.bin | 03-prolog-rand | Rand (prolog) | 9 | 世界の終わりの日 | 18 |  |
| 26 | 26 | rec23 | stg_019.bin | 04-wspolna-odc-10-15 | wspólna fabuła | 10 | ブレイク・ザ・ワールド | 19 |  |
| 27 | 27 | rec24 | stg_020.bin | 04-wspolna-odc-10-15 | wspólna fabuła | 11 | パラダイム・シフト | 20 |  |
| 28 | 28 | rec25 | stg_021.bin | 04-wspolna-odc-10-15 | wspólna fabuła | 12 | ブルースカイ・フィッシュ | 21 |  |
| 29 | 29 | rec26 | stg_022.bin | 04-wspolna-odc-10-15 | wspólna fabuła | 13 | 立ち上がれ、宇宙の戦士！ | 22 |  |
| 30 | 30 | rec27 | stg_023.bin | 04-wspolna-odc-10-15 | wspólna fabuła | 14 | 集う異邦人たち | 23 |  |
| 31 | 31 | rec28 | stg_024.bin | 04-wspolna-odc-10-15 | wspólna fabuła | 15 | 見えない明日へ | 24 | wariant odcinka — w wykresie gry scena id 24 występuje 4 razy (wersje alternatywne) |
| 32 | 32 | rec154 | stg_400.bin | 05-pacyfik-odc-16-19 | rozgałęzienie Pacyfik/Gallia (wybór) | 15 | 太平洋／ガリア大陸 | 24 |  |
| 33 | 33 | rec155 | stg_401.bin | 05-pacyfik-odc-16-19 | rozgałęzienie Pacyfik/Gallia (wybór) | 15 | 太平洋ルート選択 | 24 |  |
| 34 | 34 | rec156 | stg_402.bin | 05-pacyfik-odc-16-19 | rozgałęzienie Pacyfik/Gallia (wybór) | 15 | ガリア大陸ルート選択 | 24 |  |
| 35 | 35 | rec29 | stg_025.bin | 05-pacyfik-odc-16-19 | Pacyfik | 16 | 交差する決意 | 25 |  |
| 36 | 36 | rec30 | stg_026.bin | 05-pacyfik-odc-16-19 | Pacyfik | 17 | 青い放浪者 | 26 |  |
| 37 | 37 | rec31 | stg_027.bin | 05-pacyfik-odc-16-19 | Pacyfik | 18 | 血に染まる瞳 | 27 |  |
| 38 | 38 | rec32 | stg_028a.bin | 05-pacyfik-odc-16-19 | Pacyfik | 19 | よみがえる翼 | 28 | wariant odcinka — w wykresie gry scena id 28 występuje 2 razy (wersje alternatywne) |
| 39 | 39 | rec33 | stg_028b.bin | 05-pacyfik-odc-16-19 | Pacyfik | 19 | よみがえる翼 | 28 | wariant odcinka — w wykresie gry scena id 28 występuje 2 razy (wersje alternatywne) |
| 40 | 40 | rec34 | stg_029.bin | 06-gallia-odc-16-19 | Gallia | 16 | 特異点 | 29 |  |
| 41 | 41 | rec35 | stg_030a.bin | 06-gallia-odc-16-19 | Gallia | 17 | 地獄のエキデン | 30 | wariant odcinka — w wykresie gry scena id 30 występuje 2 razy (wersje alternatywne) |
| 42 | 42 | rec36 | stg_030b.bin | 06-gallia-odc-16-19 | Gallia | 17 | 地獄のエキデン | 30 | wariant odcinka — w wykresie gry scena id 30 występuje 2 razy (wersje alternatywne) |
| 43 | 43 | rec37 | stg_031.bin | 06-gallia-odc-16-19 | Gallia | 18 | さらば、我が友よ | 31 |  |
| 44 | 44 | rec38 | stg_032a.bin | 06-gallia-odc-16-19 | Gallia | 19 | 建国のブリザード | 32 | wariant odcinka — w wykresie gry scena id 32 występuje 2 razy (wersje alternatywne) |
| 45 | 45 | rec39 | stg_032b.bin | 06-gallia-odc-16-19 | Gallia | 19 | 建国のブリザード | 32 | wariant odcinka — w wykresie gry scena id 32 występuje 2 razy (wersje alternatywne) |
| 46 | 46 | rec40 | stg_033.bin | 07-wspolna-odc-20-25 | wspólna fabuła | 20 | ウソのない世界 | 33 | wariant odcinka — w wykresie gry scena id 33 występuje 3 razy (wersje alternatywne) |
| 47 | 47 | rec163 | stg_409.bin | 07-wspolna-odc-20-25 | wspólna fabuła — scena rozgałęzienia | 20 | ウソのない世界 | 33 | scena rozgałęzienia przy odcinku 20 (w wykresie gry: id 33) |
| 48 | 48 | rec164 | stg_410.bin | 07-wspolna-odc-20-25 | wspólna fabuła — scena rozgałęzienia | 20 | ウソのない世界 | 33 | scena rozgałęzienia przy odcinku 20 (w wykresie gry: id 33) |
| 49 | 49 | rec41 | stg_034.bin | 07-wspolna-odc-20-25 | wspólna fabuła | 21 | 残されるもの | 34 |  |
| 50 | 50 | rec42 | stg_035.bin | 07-wspolna-odc-20-25 | wspólna fabuła | 21 | 父の思い出 | 35 |  |
| 51 | 51 | rec43 | stg_036.bin | 07-wspolna-odc-20-25 | wspólna fabuła | 22 | 自分だけのエクソダス | 36 |  |
| 52 | 52 | rec44 | stg_037a.bin | 07-wspolna-odc-20-25 | wspólna fabuła | 23 | 百鬼の挑戦状 | 37 | wariant odcinka — w wykresie gry scena id 37 występuje 2 razy (wersje alternatywne) |
| 53 | 53 | rec45 | stg_037b.bin | 07-wspolna-odc-20-25 | wspólna fabuła | 23 | 百鬼の挑戦状 | 37 | wariant odcinka — w wykresie gry scena id 37 występuje 2 razy (wersje alternatywne) |
| 54 | 54 | rec46 | stg_038a.bin | 07-wspolna-odc-20-25 | wspólna fabuła | 24 | 光子力研究所奪還作戦 | 38 | wariant odcinka — w wykresie gry scena id 38 występuje 2 razy (wersje alternatywne) |
| 55 | 55 | rec47 | stg_038b.bin | 07-wspolna-odc-20-25 | wspólna fabuła | 24 | 光子力研究所奪還作戦 | 38 | wariant odcinka — w wykresie gry scena id 38 występuje 2 razy (wersje alternatywne) |
| 56 | 56 | rec48 | stg_039a.bin | 07-wspolna-odc-20-25 | wspólna fabuła | 25 | 闇の住処 | 39 | wariant odcinka — w wykresie gry scena id 39 występuje 4 razy (wersje alternatywne) |
| 57 | 57 | rec49 | stg_039b.bin | 07-wspolna-odc-20-25 | wspólna fabuła | 25 | 闇の住処 | 39 | wariant odcinka — w wykresie gry scena id 39 występuje 4 razy (wersje alternatywne) |
| 58 | 58 | rec165 | stg_411.bin | 07-wspolna-odc-20-25 | wspólna fabuła — scena rozgałęzienia | 25 | 闇の住処 | 39 | scena rozgałęzienia przy odcinku 25 (w wykresie gry: id 39) |
| 59 | 59 | rec166 | stg_412.bin | 07-wspolna-odc-20-25 | wspólna fabuła — scena rozgałęzienia | 25 | 闇の住処 | 39 | scena rozgałęzienia przy odcinku 25 (w wykresie gry: id 39) |
| 60 | 60 | rec50 | stg_040.bin | 08-sciezka-a-odc-26-32 | ścieżka A (rozgałęzienie odc. 26–40) | 26 | ホンコン・シティ | 40 |  |
| 61 | 61 | rec51 | stg_041a.bin | 08-sciezka-a-odc-26-32 | ścieżka A (rozgałęzienie odc. 26–40) | 27 | 生じる亀裂 | 41 | wariant odcinka — w wykresie gry scena id 41 występuje 2 razy (wersje alternatywne) |
| 62 | 62 | rec52 | stg_041b.bin | 08-sciezka-a-odc-26-32 | ścieżka A (rozgałęzienie odc. 26–40) | 27 | 生じる亀裂 | 41 | wariant odcinka — w wykresie gry scena id 41 występuje 2 razy (wersje alternatywne) |
| 63 | 63 | rec53 | stg_042.bin | 08-sciezka-a-odc-26-32 | ścieżka A (rozgałęzienie odc. 26–40) | 28 | しろがねの牙 | 42 |  |
| 64 | 64 | rec54 | stg_043.bin | 08-sciezka-a-odc-26-32 | ścieżka A (rozgałęzienie odc. 26–40) | 29 | 灼熱の海原 | 43 |  |
| 65 | 65 | rec55 | stg_044.bin | 08-sciezka-a-odc-26-32 | ścieżka A (rozgałęzienie odc. 26–40) | 30 | 罪の在処 | 44 |  |
| 66 | 66 | rec56 | stg_045.bin | 08-sciezka-a-odc-26-32 | ścieżka A (rozgałęzienie odc. 26–40) | 31 | 絆が生むもの | 45 |  |
| 67 | 67 | rec57 | stg_046.bin | 08-sciezka-a-odc-26-32 | ścieżka A (rozgałęzienie odc. 26–40) | 32 | 悲しみという力 | 46 | wariant odcinka — w wykresie gry scena id 46 występuje 4 razy (wersje alternatywne) |
| 68 | 68 | rec157 | stg_403.bin | 08-sciezka-a-odc-26-32 | rozgałęzienie Gibraltar/pogranicze (wybór) | 32 | ジブラルタル／周辺警戒 | 46 |  |
| 69 | 69 | rec158 | stg_404.bin | 08-sciezka-a-odc-26-32 | rozgałęzienie Gibraltar/pogranicze (wybór) | 32 | ジブラルタル基地ルート選択 | 46 |  |
| 70 | 70 | rec159 | stg_405.bin | 08-sciezka-a-odc-26-32 | rozgałęzienie Gibraltar/pogranicze (wybór) | 32 | 周辺警戒任務ルート選択 | 46 |  |
| 71 | 71 | rec58 | stg_047.bin | 09-sciezka-a-odc-33-40 | ścieżka A (rozgałęzienie odc. 26–40) | 33 | Ｚの鼓動 | 47 |  |
| 72 | 72 | rec59 | stg_048a.bin | 09-sciezka-a-odc-33-40 | ścieżka A (rozgałęzienie odc. 26–40) | 34 | 偽りの女王、仮面の姫 | 48 | wariant odcinka — w wykresie gry scena id 48 występuje 2 razy (wersje alternatywne) |
| 73 | 73 | rec60 | stg_048b.bin | 09-sciezka-a-odc-33-40 | ścieżka A (rozgałęzienie odc. 26–40) | 34 | 偽りの女王、仮面の姫 | 48 | wariant odcinka — w wykresie gry scena id 48 występuje 2 razy (wersje alternatywne) |
| 74 | 74 | rec61 | stg_049.bin | 09-sciezka-a-odc-33-40 | ścieżka A (rozgałęzienie odc. 26–40) | 35 | 戦闘神の影 | 49 |  |
| 75 | 75 | rec62 | stg_050.bin | 09-sciezka-a-odc-33-40 | ścieżka A (rozgałęzienie odc. 26–40) | 33 | 星が輝く時 | 50 |  |
| 76 | 76 | rec63 | stg_051.bin | 09-sciezka-a-odc-33-40 | ścieżka A (rozgałęzienie odc. 26–40) | 34 | この星は誰のもの | 51 |  |
| 77 | 77 | rec64 | stg_052a.bin | 09-sciezka-a-odc-33-40 | ścieżka A (rozgałęzienie odc. 26–40) | 35 | 嘆きのロザリオ | 52 | wariant odcinka — w wykresie gry scena id 52 występuje 2 razy (wersje alternatywne) |
| 78 | 78 | rec65 | stg_052b.bin | 09-sciezka-a-odc-33-40 | ścieżka A (rozgałęzienie odc. 26–40) | 35 | 嘆きのロザリオ | 52 | wariant odcinka — w wykresie gry scena id 52 występuje 2 razy (wersje alternatywne) |
| 79 | 79 | rec66 | stg_053.bin | 09-sciezka-a-odc-33-40 | ścieżka A (rozgałęzienie odc. 26–40) | 36 | 慟哭の星空 | 53 |  |
| 80 | 80 | rec67 | stg_054a.bin | 09-sciezka-a-odc-33-40 | ścieżka A (rozgałęzienie odc. 26–40) | 37 | 新地球連邦再編 | 54 | wariant odcinka — w wykresie gry scena id 54 występuje 2 razy (wersje alternatywne) |
| 81 | 81 | rec68 | stg_054b.bin | 09-sciezka-a-odc-33-40 | ścieżka A (rozgałęzienie odc. 26–40) | 37 | 新地球連邦再編 | 54 | wariant odcinka — w wykresie gry scena id 54 występuje 2 razy (wersje alternatywne) |
| 82 | 82 | rec69 | stg_055.bin | 09-sciezka-a-odc-33-40 | ścieżka A (rozgałęzienie odc. 26–40) | 38 | 踊る悪夢 | 55 |  |
| 83 | 83 | rec70 | stg_056a.bin | 09-sciezka-a-odc-33-40 | ścieżka A (rozgałęzienie odc. 26–40) | 39 | レイズ・ザ・フラッグ | 56 | wariant odcinka — w wykresie gry scena id 56 występuje 2 razy (wersje alternatywne) |
| 84 | 84 | rec71 | stg_056b.bin | 09-sciezka-a-odc-33-40 | ścieżka A (rozgałęzienie odc. 26–40) | 39 | レイズ・ザ・フラッグ | 56 | wariant odcinka — w wykresie gry scena id 56 występuje 2 razy (wersje alternatywne) |
| 85 | 85 | rec72 | stg_057.bin | 09-sciezka-a-odc-33-40 | ścieżka A (rozgałęzienie odc. 26–40) | 40 | インパクト・アゲイン | 57 |  |
| 86 | 86 | rec73 | stg_058a.bin | 10-sciezka-b-odc-26-40 | ścieżka B (rozgałęzienie odc. 26–40) | 26 | イントゥ・ザ・ネイチャー | 58 | wariant odcinka — w wykresie gry scena id 58 występuje 2 razy (wersje alternatywne) |
| 87 | 87 | rec74 | stg_058b.bin | 10-sciezka-b-odc-26-40 | ścieżka B (rozgałęzienie odc. 26–40) | 26 | イントゥ・ザ・ネイチャー | 58 | wariant odcinka — w wykresie gry scena id 58 występuje 2 razy (wersje alternatywne) |
| 88 | 88 | rec75 | stg_059a.bin | 10-sciezka-b-odc-26-40 | ścieżka B (rozgałęzienie odc. 26–40) | 27 | １５年目の亡霊 | 59 | wariant odcinka — w wykresie gry scena id 59 występuje 2 razy (wersje alternatywne) |
| 89 | 89 | rec76 | stg_059b.bin | 10-sciezka-b-odc-26-40 | ścieżka B (rozgałęzienie odc. 26–40) | 27 | １５年目の亡霊 | 59 | wariant odcinka — w wykresie gry scena id 59 występuje 2 razy (wersje alternatywne) |
| 90 | 90 | rec77 | stg_060a.bin | 10-sciezka-b-odc-26-40 | ścieżka B (rozgałęzienie odc. 26–40) | 28 | 魂のコスプレイヤー | 60 | wariant odcinka — w wykresie gry scena id 60 występuje 2 razy (wersje alternatywne) |
| 91 | 91 | rec78 | stg_060b.bin | 10-sciezka-b-odc-26-40 | ścieżka B (rozgałęzienie odc. 26–40) | 28 | 魂のコスプレイヤー | 60 | wariant odcinka — w wykresie gry scena id 60 występuje 2 razy (wersje alternatywne) |
| 92 | 92 | rec79 | stg_061a.bin | 10-sciezka-b-odc-26-40 | ścieżka B (rozgałęzienie odc. 26–40) | 29 | アウトサイダー | 61 | wariant odcinka — w wykresie gry scena id 61 występuje 2 razy (wersje alternatywne) |
| 93 | 93 | rec80 | stg_061b.bin | 10-sciezka-b-odc-26-40 | ścieżka B (rozgałęzienie odc. 26–40) | 29 | アウトサイダー | 61 | wariant odcinka — w wykresie gry scena id 61 występuje 2 razy (wersje alternatywne) |
| 94 | 94 | rec81 | stg_062a.bin | 10-sciezka-b-odc-26-40 | ścieżka B (rozgałęzienie odc. 26–40) | 30 | アクペリエンス | 62 | wariant odcinka — w wykresie gry scena id 62 występuje 2 razy (wersje alternatywne) |
| 95 | 95 | rec82 | stg_062b.bin | 10-sciezka-b-odc-26-40 | ścieżka B (rozgałęzienie odc. 26–40) | 30 | アクペリエンス | 62 | wariant odcinka — w wykresie gry scena id 62 występuje 2 razy (wersje alternatywne) |
| 96 | 96 | rec83 | stg_063.bin | 10-sciezka-b-odc-26-40 | ścieżka B (rozgałęzienie odc. 26–40) | 31 | 引き裂かれる過去 | 63 |  |
| 97 | 97 | rec84 | stg_064.bin | 10-sciezka-b-odc-26-40 | ścieżka B (rozgałęzienie odc. 26–40) | 32 | 俺が俺であるために | 64 | wariant odcinka — w wykresie gry scena id 64 występuje 4 razy (wersje alternatywne) |
| 98 | 98 | rec160 | stg_406.bin | 10-sciezka-b-odc-26-40 | rozgałęzienie Renton/statki (wybór) | 32 | レントン捜索／留守番 | 64 |  |
| 99 | 99 | rec161 | stg_407.bin | 10-sciezka-b-odc-26-40 | rozgałęzienie Renton/statki (wybór) | 32 | レントン捜索ルート選択 | 64 |  |
| 100 | 100 | rec162 | stg_408.bin | 10-sciezka-b-odc-26-40 | rozgałęzienie Renton/statki (wybór) | 32 | 留守番ルート選択 | 64 |  |
| 101 | 101 | rec85 | stg_065.bin | 10-sciezka-b-odc-26-40 | ścieżka B (rozgałęzienie odc. 26–40) | 33 | ロンリー・ランナウェイ | 65 |  |
| 102 | 102 | rec86 | stg_066a.bin | 10-sciezka-b-odc-26-40 | ścieżka B (rozgałęzienie odc. 26–40) | 34 | ストレンジ・コンタクト | 66 | wariant odcinka — w wykresie gry scena id 66 występuje 2 razy (wersje alternatywne) |
| 103 | 103 | rec87 | stg_066b.bin | 10-sciezka-b-odc-26-40 | ścieżka B (rozgałęzienie odc. 26–40) | 34 | ストレンジ・コンタクト | 66 | wariant odcinka — w wykresie gry scena id 66 występuje 2 razy (wersje alternatywne) |
| 104 | 104 | rec88 | stg_067a.bin | 10-sciezka-b-odc-26-40 | ścieżka B (rozgałęzienie odc. 26–40) | 35 | モーニング・グローリー | 67 | wariant odcinka — w wykresie gry scena id 67 występuje 2 razy (wersje alternatywne) |
| 105 | 105 | rec89 | stg_067b.bin | 10-sciezka-b-odc-26-40 | ścieżka B (rozgałęzienie odc. 26–40) | 35 | モーニング・グローリー | 67 | wariant odcinka — w wykresie gry scena id 67 występuje 2 razy (wersje alternatywne) |
| 106 | 106 | rec90 | stg_068.bin | 10-sciezka-b-odc-26-40 | ścieżka B (rozgałęzienie odc. 26–40) | 33 | 遠き友へ | 68 |  |
| 107 | 107 | rec91 | stg_069.bin | 10-sciezka-b-odc-26-40 | ścieżka B (rozgałęzienie odc. 26–40) | 34 | 怒りの鉄道王 | 69 |  |
| 108 | 108 | rec92 | stg_070a.bin | 10-sciezka-b-odc-26-40 | ścieżka B (rozgałęzienie odc. 26–40) | 35 | オーバー・バトル | 70 | wariant odcinka — w wykresie gry scena id 70 występuje 3 razy (wersje alternatywne) |
| 109 | 109 | rec93 | stg_070b.bin | 10-sciezka-b-odc-26-40 | ścieżka B (rozgałęzienie odc. 26–40) | 35 | オーバー・バトル | 70 | wariant odcinka — w wykresie gry scena id 70 występuje 3 razy (wersje alternatywne) |
| 110 | 110 | rec94 | stg_070c.bin | 10-sciezka-b-odc-26-40 | ścieżka B (rozgałęzienie odc. 26–40) | 35 | オーバー・バトル | 70 | wariant odcinka — w wykresie gry scena id 70 występuje 3 razy (wersje alternatywne) |
| 111 | 111 | rec95 | stg_071.bin | 10-sciezka-b-odc-26-40 | ścieżka B (rozgałęzienie odc. 26–40) | 36 | 示される明日 | 71 |  |
| 112 | 112 | rec96 | stg_072a.bin | 10-sciezka-b-odc-26-40 | ścieżka B (rozgałęzienie odc. 26–40) | 37 | 粛清の嵐 | 72 | wariant odcinka — w wykresie gry scena id 72 występuje 2 razy (wersje alternatywne) |
| 113 | 113 | rec97 | stg_072b.bin | 10-sciezka-b-odc-26-40 | ścieżka B (rozgałęzienie odc. 26–40) | 37 | 粛清の嵐 | 72 | wariant odcinka — w wykresie gry scena id 72 występuje 2 razy (wersje alternatywne) |
| 114 | 114 | rec98 | stg_073.bin | 10-sciezka-b-odc-26-40 | ścieżka B (rozgałęzienie odc. 26–40) | 38 | 仕組まれた決戦 | 73 |  |
| 115 | 115 | rec99 | stg_074a.bin | 10-sciezka-b-odc-26-40 | ścieżka B (rozgałęzienie odc. 26–40) | 39 | スタート・イット・アップ | 74 | wariant odcinka — w wykresie gry scena id 74 występuje 2 razy (wersje alternatywne) |
| 116 | 116 | rec100 | stg_074b.bin | 10-sciezka-b-odc-26-40 | ścieżka B (rozgałęzienie odc. 26–40) | 39 | スタート・イット・アップ | 74 | wariant odcinka — w wykresie gry scena id 74 występuje 2 razy (wersje alternatywne) |
| 117 | 117 | rec101 | stg_075.bin | 10-sciezka-b-odc-26-40 | ścieżka B (rozgałęzienie odc. 26–40) | 40 | 崩壊序曲 | 75 |  |
| 118 | 118 | rec102 | stg_076a.bin | 11-wspolna-odc-41-47 | wspólna fabuła | 41 | クロス・ポイント | 76 | wariant odcinka — w wykresie gry scena id 76 występuje 2 razy (wersje alternatywne) |
| 119 | 119 | rec103 | stg_076b.bin | 11-wspolna-odc-41-47 | wspólna fabuła | 41 | クロス・ポイント | 76 | wariant odcinka — w wykresie gry scena id 76 występuje 2 razy (wersje alternatywne) |
| 120 | 120 | rec104 | stg_077.bin | 11-wspolna-odc-41-47 | wspólna fabuła | 42 | 終章開幕 | 77 |  |
| 121 | 121 | rec105 | stg_078a.bin | 11-wspolna-odc-41-47 | wspólna fabuła | 43 | 運命と自由と | 78 | wariant odcinka — w wykresie gry scena id 78 występuje 2 razy (wersje alternatywne) |
| 122 | 122 | rec106 | stg_078b.bin | 11-wspolna-odc-41-47 | wspólna fabuła | 43 | 運命と自由と | 78 | wariant odcinka — w wykresie gry scena id 78 występuje 2 razy (wersje alternatywne) |
| 123 | 123 | rec107 | stg_079.bin | 11-wspolna-odc-41-47 | wspólna fabuła | 44 | 舞い降りる太陽 | 79 |  |
| 124 | 124 | rec108 | stg_080.bin | 11-wspolna-odc-41-47 | wspólna fabuła | 45 | 遺産の継承者 | 80 |  |
| 125 | 125 | rec109 | stg_081.bin | 11-wspolna-odc-41-47 | wspólna fabuła | 46 | 混迷の中の正義 | 81 | wariant odcinka — w wykresie gry scena id 81 występuje 3 razy (wersje alternatywne) |
| 126 | 126 | rec167 | stg_413.bin | 11-wspolna-odc-41-47 | wspólna fabuła — scena rozgałęzienia | 46 | 混迷の中の正義 | 81 | scena rozgałęzienia przy odcinku 46 (w wykresie gry: id 81) |
| 127 | 127 | rec168 | stg_414.bin | 11-wspolna-odc-41-47 | wspólna fabuła — scena rozgałęzienia | 46 | 混迷の中の正義 | 81 | scena rozgałęzienia przy odcinku 46 (w wykresie gry: id 81) |
| 128 | 128 | rec110 | stg_082.bin | 11-wspolna-odc-41-47 | wspólna fabuła | 47 | カウント・ダウン | 82 | wariant odcinka — w wykresie gry scena id 82 występuje 3 razy (wersje alternatywne) |
| 129 | 129 | rec169 | stg_415.bin | 11-wspolna-odc-41-47 | wspólna fabuła — scena rozgałęzienia | 47 | カウント・ダウン | 82 | scena rozgałęzienia przy odcinku 47 (w wykresie gry: id 82) |
| 130 | 130 | rec175 | stg_421.bin | 11-wspolna-odc-41-47 | wspólna fabuła — scena rozgałęzienia | 47 | カウント・ダウン | 82 | scena rozgałęzienia przy odcinku 47 (w wykresie gry: id 82) |
| 131 | 131 | rec111 | stg_083.bin | 11-wspolna-odc-41-47 | wspólna fabuła | 47 | 俺達の行き先 | 83 | wariant odcinka — w wykresie gry scena id 83 występuje 3 razy (wersje alternatywne) |
| 132 | 132 | rec170 | stg_416.bin | 11-wspolna-odc-41-47 | wspólna fabuła — scena rozgałęzienia | 47 | 俺達の行き先 | 83 | scena rozgałęzienia przy odcinku 47 (w wykresie gry: id 83) |
| 133 | 133 | rec176 | stg_422.bin | 11-wspolna-odc-41-47 | wspólna fabuła — scena rozgałęzienia | 47 | 俺達の行き先 | 83 | scena rozgałęzienia przy odcinku 47 (w wykresie gry: id 83) |
| 134 | 134 | rec112 | stg_084.bin | 12-zeuth-odc-48-53 | ZEUTH (rozgałęzienie) | 48 | 楽園の追放者 | 84 |  |
| 135 | 135 | rec113 | stg_085.bin | 12-zeuth-odc-48-53 | ZEUTH (rozgałęzienie) | 49 | 幻想のメトロポリス | 85 |  |
| 136 | 136 | rec114 | stg_086a.bin | 12-zeuth-odc-48-53 | ZEUTH (rozgałęzienie) | 50 | ヒトの心、テンシの夢 | 86 | wariant odcinka — w wykresie gry scena id 86 występuje 4 razy (wersje alternatywne) |
| 137 | 137 | rec115 | stg_086b.bin | 12-zeuth-odc-48-53 | ZEUTH (rozgałęzienie) | 50 | ヒトの心、テンシの夢 | 86 | wariant odcinka — w wykresie gry scena id 86 występuje 4 razy (wersje alternatywne) |
| 138 | 138 | rec116 | stg_086c.bin | 12-zeuth-odc-48-53 | ZEUTH (rozgałęzienie) | 50 | ヒトの心、テンシの夢 | 86 | wariant odcinka — w wykresie gry scena id 86 występuje 4 razy (wersje alternatywne) |
| 139 | 139 | rec117 | stg_086d.bin | 12-zeuth-odc-48-53 | ZEUTH (rozgałęzienie) | 50 | ヒトの心、テンシの夢 | 86 | wariant odcinka — w wykresie gry scena id 86 występuje 4 razy (wersje alternatywne) |
| 140 | 140 | rec118 | stg_087.bin | 12-zeuth-odc-48-53 | ZEUTH (rozgałęzienie) | 51 | 決別 | 87 |  |
| 141 | 141 | rec119 | stg_088.bin | 12-zeuth-odc-48-53 | ZEUTH (rozgałęzienie) | 52 | 黒歴史の真実 | 88 |  |
| 142 | 142 | rec120 | stg_089.bin | 12-zeuth-odc-48-53 | ZEUTH (rozgałęzienie) | 53 | 月面決戦 | 89 |  |
| 143 | 143 | rec121 | stg_090a.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 48 | 裏切りの月光 | 90 | wariant odcinka — w wykresie gry scena id 90 występuje 4 razy (wersje alternatywne) |
| 144 | 144 | rec122 | stg_090b.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 48 | 裏切りの月光 | 90 | wariant odcinka — w wykresie gry scena id 90 występuje 4 razy (wersje alternatywne) |
| 145 | 145 | rec123 | stg_090c.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 48 | 裏切りの月光 | 90 | wariant odcinka — w wykresie gry scena id 90 występuje 4 razy (wersje alternatywne) |
| 146 | 146 | rec124 | stg_090d.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 48 | 裏切りの月光 | 90 | wariant odcinka — w wykresie gry scena id 90 występuje 4 razy (wersje alternatywne) |
| 147 | 147 | rec125 | stg_091a.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 49 | 絶望の光、希望の灯 | 91 | wariant odcinka — w wykresie gry scena id 91 występuje 2 razy (wersje alternatywne) |
| 148 | 148 | rec126 | stg_091b.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 49 | 絶望の光、希望の灯 | 91 | wariant odcinka — w wykresie gry scena id 91 występuje 2 razy (wersje alternatywne) |
| 149 | 149 | rec127 | stg_092.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 50 | 私はＤ．Ｏ．Ｍ．Ｅ．…… | 92 |  |
| 150 | 150 | rec128 | stg_093.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 51 | 紅い道 | 93 |  |
| 151 | 151 | rec129 | stg_094a.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 52 | ゲインオーバー | 94 | wariant odcinka — w wykresie gry scena id 94 występuje 2 razy (wersje alternatywne) |
| 152 | 152 | rec130 | stg_094b.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 52 | ゲインオーバー | 94 | wariant odcinka — w wykresie gry scena id 94 występuje 2 razy (wersje alternatywne) |
| 153 | 153 | rec131 | stg_095.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 53 | 歪んだ裁き | 95 |  |
| 154 | 154 | rec132 | stg_096.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 54 | 魂の凱歌 | 96 |  |
| 155 | 155 | rec133 | stg_097a.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 55 | 永遠に輝け、僕らの星よ | 97 | wariant odcinka — w wykresie gry scena id 97 występuje 4 razy (wersje alternatywne) |
| 156 | 156 | rec134 | stg_097b.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 55 | 永遠に輝け、僕らの星よ | 97 | wariant odcinka — w wykresie gry scena id 97 występuje 4 razy (wersje alternatywne) |
| 157 | 157 | rec171 | stg_417.bin | 13-zaft-odc-48-60 | ZAFT (domyślne) — scena rozgałęzienia | 55 | 永遠に輝け、僕らの星よ | 97 | scena rozgałęzienia przy odcinku 55 (w wykresie gry: id 97) |
| 158 | 158 | rec172 | stg_418.bin | 13-zaft-odc-48-60 | ZAFT (domyślne) — scena rozgałęzienia | 55 | 永遠に輝け、僕らの星よ | 97 | scena rozgałęzienia przy odcinku 55 (w wykresie gry: id 97) |
| 159 | 159 | rec135 | stg_098.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 56 | 君の姿、僕の姿 | 98 |  |
| 160 | 160 | rec136 | stg_099a.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 57 | 終末の光 | 99 | wariant odcinka — w wykresie gry scena id 99 występuje 2 razy (wersje alternatywne) |
| 161 | 161 | rec137 | stg_099b.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 57 | 終末の光 | 99 | wariant odcinka — w wykresie gry scena id 99 występuje 2 razy (wersje alternatywne) |
| 162 | 162 | rec138 | stg_100.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 56 | 最後の力 | 100 |  |
| 163 | 163 | rec139 | stg_101.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 57 | 星に願いを | 101 |  |
| 164 | 164 | rec140 | stg_102.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 58 | メモリーズ | 102 | wariant odcinka — w wykresie gry scena id 102 występuje 7 razy (wersje alternatywne) |
| 165 | 165 | rec173 | stg_419.bin | 13-zaft-odc-48-60 | ZAFT (domyślne) — scena rozgałęzienia | 58 | メモリーズ | 102 | scena rozgałęzienia przy odcinku 58 (w wykresie gry: id 102) |
| 166 | 166 | rec174 | stg_420.bin | 13-zaft-odc-48-60 | ZAFT (domyślne) — scena rozgałęzienia | 58 | メモリーズ | 102 | scena rozgałęzienia przy odcinku 58 (w wykresie gry: id 102) |
| 167 | 167 | rec141 | stg_103a.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 59 | 黒の世界 | 103 | wariant odcinka — w wykresie gry scena id 103 występuje 4 razy (wersje alternatywne) |
| 168 | 168 | rec142 | stg_103b.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 59 | 黒の世界 | 103 | wariant odcinka — w wykresie gry scena id 103 występuje 4 razy (wersje alternatywne) |
| 169 | 169 | rec177 | stg_423.bin | 13-zaft-odc-48-60 | ZAFT (domyślne) — scena rozgałęzienia | 59 | 黒の世界 | 103 | scena rozgałęzienia przy odcinku 59 (w wykresie gry: id 103) |
| 170 | 170 | rec178 | stg_424.bin | 13-zaft-odc-48-60 | ZAFT (domyślne) — scena rozgałęzienia | 59 | 黒の世界 | 103 | scena rozgałęzienia przy odcinku 59 (w wykresie gry: id 103) |
| 171 | 171 | rec143 | stg_104a.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 60 | 私の未来、みんなの未来 | 104 | wariant odcinka — w wykresie gry scena id 104 występuje 3 razy (wersje alternatywne) |
| 172 | 172 | rec144 | stg_104b.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 60 | 私の未来、みんなの未来 | 104 | wariant odcinka — w wykresie gry scena id 104 występuje 3 razy (wersje alternatywne) |
| 173 | 173 | rec145 | stg_104c.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 60 | 私の未来、みんなの未来 | 104 | wariant odcinka — w wykresie gry scena id 104 występuje 3 razy (wersje alternatywne) |
| 174 | 174 | rec146 | stg_105a.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 59 | 塗り潰される明日 | 105 | wariant odcinka — w wykresie gry scena id 105 występuje 4 razy (wersje alternatywne) |
| 175 | 175 | rec179 | stg_425.bin | 13-zaft-odc-48-60 | ZAFT (domyślne) — scena rozgałęzienia | 59 | 塗り潰される明日 | 105 | scena rozgałęzienia przy odcinku 59 (w wykresie gry: id 105) |
| 176 | 176 | rec180 | stg_426.bin | 13-zaft-odc-48-60 | ZAFT (domyślne) — scena rozgałęzienia | 59 | 塗り潰される明日 | 105 | scena rozgałęzienia przy odcinku 59 (w wykresie gry: id 105) |
| 177 | 177 | rec147 | stg_105b.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 59 | 塗り潰される明日 | 105 | wariant odcinka — w wykresie gry scena id 105 występuje 4 razy (wersje alternatywne) |
| 178 | 178 | rec148 | stg_106a.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 60 | 俺の未来、お前の未来 | 106 | wariant odcinka — w wykresie gry scena id 106 występuje 3 razy (wersje alternatywne) |
| 179 | 179 | rec149 | stg_106b.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 60 | 俺の未来、お前の未来 | 106 | wariant odcinka — w wykresie gry scena id 106 występuje 3 razy (wersje alternatywne) |
| 180 | 180 | rec150 | stg_106c.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 60 | 俺の未来、お前の未来 | 106 | wariant odcinka — w wykresie gry scena id 106 występuje 3 razy (wersje alternatywne) |
| 181 | 181 | rec151 | stg_107a.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 60 | 果てなき戦いの環へ | 107 | wariant odcinka — w wykresie gry scena id 107 występuje 3 razy (wersje alternatywne) |
| 182 | 182 | rec152 | stg_107b.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 60 | 果てなき戦いの環へ | 107 | wariant odcinka — w wykresie gry scena id 107 występuje 3 razy (wersje alternatywne) |
| 183 | 183 | rec153 | stg_107c.bin | 13-zaft-odc-48-60 | ZAFT (domyślne, rozgałęzienie) | 60 | 果てなき戦いの環へ | 107 | wariant odcinka — w wykresie gry scena id 107 występuje 3 razy (wersje alternatywne) |
| 184 | 184 | rec181 | stg_427.bin | 14-techniczne | poza wykresem scenariusza | 58 | ？？？ | 102 |  |
| 185 | 185 | rec182 | stg_428.bin | 14-techniczne | poza wykresem scenariusza | 58 | ？？？ | 102 |  |
| 186 | 186 | rec183 | stg_429.bin | 14-techniczne | poza wykresem scenariusza | 58 | ？？？ | 102 |  |
| 187 | 187 | rec184 | stg_430.bin | 14-techniczne | poza wykresem scenariusza | 58 | ？？？ | 102 |  |
| 188 | 188 | rec187 | stg_502.bin | 14-techniczne | poza wykresem scenariusza | — | — | — | prawie pusty rekord techniczny |
| 189 | 189 | rec188 | stg_503.bin | 14-techniczne | poza wykresem scenariusza | — | — | — | prawie pusty rekord techniczny |
| 190 | 190 | rec189 | stg_504.bin | 14-techniczne | poza wykresem scenariusza | — | — | — | prawie pusty rekord techniczny |
| 191 | — | rec190 | — | 14-techniczne | poza wykresem scenariusza | — | — | — | brak sceny w pakiecie (pusty rekord) |
| 192 | 191 | rec191 | stg_600.bin | 14-techniczne | poza wykresem scenariusza | — | — | — | prawie pusty rekord techniczny |
| 193 | 192 | rec192 | stg_601.bin | 14-techniczne | poza wykresem scenariusza | — | — | — | prawie pusty rekord techniczny |
| 194 | 193 | rec193 | stg_602.bin | 14-techniczne | poza wykresem scenariusza | — | — | — | prawie pusty rekord techniczny |
| 195 | 194 | rec194 | stg_603.bin | 14-techniczne | poza wykresem scenariusza | — | — | — | prawie pusty rekord techniczny |
| 196 | 195 | rec195 | stg_604.bin | 14-techniczne | poza wykresem scenariusza | — | — | — | prawie pusty rekord techniczny |
| 197 | 196 | rec196 | stg_605.bin | 14-techniczne | poza wykresem scenariusza | — | — | — | prawie pusty rekord techniczny |
| 198 | 197 | rec197 | stg_606.bin | 14-techniczne | poza wykresem scenariusza | — | — | — | prawie pusty rekord techniczny |
| 199 | 198 | rec198 | stg_607.bin | 14-techniczne | poza wykresem scenariusza | — | — | — | prawie pusty rekord techniczny |
| 200 | 199 | rec199 | stg_608.bin | 14-techniczne | poza wykresem scenariusza | — | — | — | prawie pusty rekord techniczny |
| 201 | 200 | rec200 | stg_609.bin | 14-techniczne | poza wykresem scenariusza | — | — | — | prawie pusty rekord techniczny |
| 202 | 201 | rec201 | stg_610.bin | 14-techniczne | poza wykresem scenariusza | — | — | — | prawie pusty rekord techniczny |
| 203 | 202 | rec202 | stg_611.bin | 14-techniczne | poza wykresem scenariusza | — | — | — | prawie pusty rekord techniczny |
| 204 | 203 | rec203 | stg_901.bin | 14-techniczne | poza wykresem scenariusza | — | — | — | rekord poza wykresem scenariusza |
| 205 | 204 | rec204 | stg_clear.bin | 14-techniczne | poza wykresem scenariusza | — | — | — | rekord poza wykresem scenariusza |
