# SRW Y — PL12: lista do korekty przez Tłumacza

Źródło: zwrotka `translations/pl12/surowe/PL.zip` (Y_PL4), bez zmian, z jednym wyjątkiem opisanym niżej.

## Decyzja właściciela: usunąć element 104 z `odcinek-20.md`

Scena 414, `104. [Dialog - ドロシー] 「ワルキューはキラキラしている。それを否定するの？」` (PL: `Walkure błyszczą…`).
To osierocony, zdezaktualizowany blok wzorca v8; tekstu nie ma w grze. Poprawna kwestia jest w `odcinek-99-dodatek.md`, poz. 2 (`Walkure lśnią…`), i jest już przetłumaczona.

## A. Przekroczenie limitu znaków (25)

Do skrócenia tak, by mieściło się w limicie (skróty tylko wymuszone limitem).

| plik | element | limit | wpisano | JP | PL (obecnie) |
|---|---|---|---|---|---|
| 02_cytaty_bitewne.md | #1768 | 28 | 36 | 私とエアリアルが相手です！ | Ja i Aerial będziemy z tobą walczyć! |
| 02_cytaty_bitewne.md | #2056 | 10 | 11 | そこかっ！ | Tam jesteś! |
| 02_cytaty_bitewne.md | #2100 | 10 | 11 | そこかっ！ | Tam jesteś! |
| 02_cytaty_bitewne.md | #9785 | 20 | 21 | 龍牙一閃！！ | Błysk smoczych kłów!! |
| 02_cytaty_bitewne.md | #10352 | 34 | 38 | 防空システム、作動！ | System obrony przeciwlotniczej, start! |
| 02_cytaty_bitewne.md | #10391 | 24 | 38 | 防空システム、作動！ | System obrony przeciwlotniczej, start! |
| 02_cytaty_bitewne.md | #11922 | 35 | 41 | あり得ない…！　わ、我らは不滅だ！！ | Nie może być…! J-jesteśmy nieśmiertelni!! |
| 02_cytaty_bitewne.md | #12390 | 17 | 19 | これで決める！ | Tym to rozstrzygnę! |
| 02_cytaty_bitewne.md | #12606 | 14 | 15 | 轟け、雷鳴！ | Huknij, gromie! |
| 02_cytaty_bitewne.md | #15700 | 10 | 11 | そこかっ！ | Tam jesteś! |
| 02_cytaty_bitewne.md | #17118 | 19 | 23 | 装甲に救われたか…！ | Pancerz mnie uratował…! |
| 02_cytaty_bitewne.md | #17474 | 8 | 12 | まだだ！ | Jeszcze nie! |
| 02_cytaty_bitewne.md | #23694 | 22 | 24 | 先手はもらった…！ | Pierwszy ruch jest mój…! |
| 02_cytaty_bitewne.md | #25611 | 17 | 32 | 直ちに応戦を！ | Natychmiast odpowiedzieć ogniem! |
| 02_cytaty_bitewne.md | #28021 | 10 | 11 | そこかっ！ | Tam jesteś! |
| 02_cytaty_bitewne.md | #28979 | 21 | 29 | さあ、おまえの罪を… | A teraz policz swoje grzechy… |
| 03_umiejetnosci.md | #909 | 10 | 14 | 風都の探偵 | Detektyw Fuuto |
| 05_interfejs.md | #372 | 6 | 7 | サイズ | Rozmiar |
| 05_interfejs.md | #391 | 15 | 20 | 必要スキル | Wymagana umiejętność |
| 05_interfejs.md | #541 | 4 | 7 | 機体 | Maszyna |
| 05_interfejs.md | #724 | 16 | 21 | スキルプログラム | Programy umiejętności |
| 05_interfejs.md | #1126 | 13 | 14 | 機体改造 | Ulepsz maszyny |
| 05_interfejs.md | #1138 | 11 | 12 | パーツ装備 | Załóż części |
| 05_interfejs.md | #1355 | 44 | 51 | [p1:]・[p2:]・[p3:]・[p4:]、いずれかの撃墜。 | Zestrzelenie jednego z: [p1:], [p2:], [p3:], [p4:]. |
| 05_interfejs.md | #1407 | 77 | 92 | ・これまでの戦いで学んだ全てをぶつけて / 　最後の戦いに勝利しよう。 | - Rzuć do walki wszystko, czego nauczyły cię dotychczasowe bitwy, i wygraj ostatnie starcie! |

## B. Niezgodne tokeny (4)

Tłumacz wpisał `$n` tam, gdzie w japońskim tekście nie ma żadnego znacznika. Proszę usunąć `$n` i napisać bez niego (np. zwrot „panienka/pani” zamiast znacznika), albo wskazać właściwe źródło.

| plik | element | JP | PL (obecnie) |
|---|---|---|---|
| dlc-BonusMission.md | #4061 | 「あなたと出会ってから、 / 　お嬢様はわたくしに対して / 　反対意見を述べるようになりました！」 | 「Odkąd u boku panienki jest $n, panienka zaczęła mi się sprzeciwiać!」 |
| dlc-BonusMission.md | #4110 | 「あなたと出会ってから、 / 　お嬢様はわたくしに対して / 　反対意見を述べるようになりました！」 | 「Odkąd u boku panienki jest $n, panienka zaczęła mi się sprzeciwiać!」 |
| odcinek-00_a.md | #3494 | 「用事があるといって / 　この会にも不参加です」 | 「$n ma podobno coś do załatwienia i nie bierze udziału w tym spotkaniu.」 |
| odcinek-00_a.md | #3495 | 「エーアデントの一大事に / 　どこほっつき歩いてんだよ、あいつ…」 | 「Ważą się losy A. Adventu, a $n gdzieś się szwenda…」 |
