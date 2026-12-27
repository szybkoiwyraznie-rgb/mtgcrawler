# SRW Y — co dokładnie zostało do tłumaczenia

Raport wygenerowany z repozytorium (`tools/translator_gap_report.py`) dla wydania **PL13**, plan SHA-256 `1b0e9c5d789364188f1581b1df6f2370ed5d4d5a5d9a78cdb1c39f1702820934`. Pliki gry nie są do tego potrzebne; `--check` odtwarza dokument i dane.

## W jednym akapicie

- **Scenariusz:** 110 608 z 116 359 linii jest w planie, brakuje **5 751 linii** w 49 plikach gry (921 z 970 jest domkniętych w całości).
- **Tabele:** 44 344 wierszy w korpusie, wszystkie przetłumaczone w planie (12 identyfikatorów technicznych poza mianownikiem).
- **Pliki wzorca v8:** 16 z 45 plików ma wszystkie sloty `PL:` wypełnione; pustych slotów w całym wzorcu: 63 957.
- **Bez nowego tekstu da się odzyskać 700 linii** (554 różnych zdań japońskich, każde z jednym polskim brzmieniem w planie). Pozostałe linie wymagają tłumacza: nie ma dla nich tekstu w repo i nie wolno go dopisywać.
- **Wymagają tłumacza:** pozostałe 4 829 linii nie ma żadnego polskiego odpowiednika w repo. Osobno 222 linii (123 zdań) ma w planie **kilka** różnych polskich brzmień — to zależy od mówcy i kontekstu, więc nie jest „darmowe”.
- **Misje:** 522 z 525 rozpoczęte, 504 domknięte w całości, 3 nietknięte.

## Paczki

| paczka | pliki scenariusza | gotowe pliki | sceny | linie | przetłumaczone | % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `base` | 27 | 4 | 437 | 78 033 | 78 028 | 99.99% |
| `AnniversaryExpansionPack` | 3 | 0 | 58 | 18 752 | 13 006 | 69.36% |
| `ExpansionPack` | 1 | 0 | 46 | 7 918 | 7 918 | 100% |
| `Dlc2` | 1 | 0 | 32 | 4 378 | 4 378 | 100% |
| `BonusMission` | 1 | 0 | 17 | 4 222 | 4 222 | 100% |
| `FreePatch` | 1 | 0 | 10 | 1 514 | 1 514 | 100% |
| `SeasonPassBonus` | 1 | 1 | 3 | 795 | 795 | 100% |
| `EarlyPurchase` | 1 | 1 | 3 | 587 | 587 | 100% |
| `DeluxeEdition` | 1 | 1 | 1 | 4 | 4 | 100% |
| `PremiumSound` | 1 | 1 | 1 | 4 | 4 | 100% |
| `UltimateEdition` | 1 | 1 | 1 | 4 | 4 | 100% |
| `Dlc1` | 0 | 0 | 0 | 0 | 0 | 0% |

Sceny, których wzorzec v8 nie zawierał (dodatek do paczki, `odcinek-99-dodatek.md` i sąsiednie): **148 linii** w 4 plikach, przetłumaczone 148. Nie należą do żadnego pliku wzorca, więc nie są doliczane do paczek powyżej.

Tabele wszystkich paczek są przetłumaczone w 100% — wierszy tabel w planie: 142.

## Pliki wzorca v8, w których zostały puste sloty

| plik | sloty | puste | linie gry | przetłumaczone |
| --- | ---: | ---: | ---: | ---: |
| `sceny/dlc-AnniversaryExpansionPack_b.md` | 6 799 | 6 799 | 7 536 | 5 305 |
| `sceny/odcinek-00_g.md` | 6 765 | 6 765 | 7 931 | 7 931 |
| `sceny/dlc-AnniversaryExpansionPack_a.md` | 6 700 | 6 584 | 7 523 | 7 523 |
| `sceny/odcinek-00_f.md` | 6 236 | 6 236 | 7 801 | 7 801 |
| `sceny/odcinek-01_a.md` | 5 852 | 5 852 | 7 771 | 7 771 |
| `sceny/dlc-ExpansionPack.md` | 6 701 | 5 648 | 7 918 | 7 918 |
| `sceny/dlc-BonusMission.md` | 3 818 | 3 506 | 4 222 | 4 222 |
| `sceny/dlc-AnniversaryExpansionPack_c.md` | 3 112 | 3 112 | 3 693 | 178 |
| `sceny/dlc-Dlc2.md` | 3 952 | 3 012 | 4 378 | 4 378 |
| `sceny/odcinek-00_h.md` | 2 946 | 2 946 | 3 727 | 3 727 |
| `sceny/odcinek-01_b.md` | 2 559 | 2 559 | 2 907 | 2 907 |
| `sceny/odcinek-05.md` | 1 609 | 1 609 | 1 680 | 1 680 |
| `sceny/odcinek-20.md` | 4 125 | 1 592 | 4 578 | 4 578 |
| `sceny/odcinek-00_e.md` | 5 788 | 1 515 | 7 024 | 7 024 |
| `sceny/dlc-FreePatch.md` | 1 421 | 1 188 | 1 514 | 1 514 |
| `sceny/odcinek-09.md` | 1 367 | 846 | 1 475 | 1 475 |
| `sceny/odcinek-02.md` | 773 | 773 | 1 053 | 1 053 |
| `sceny/odcinek-03.md` | 702 | 702 | 1 812 | 1 812 |
| `sceny/odcinek-04.md` | 659 | 659 | 718 | 718 |
| `sceny/odcinek-07.md` | 598 | 598 | 604 | 604 |
| `sceny/odcinek-08.md` | 595 | 595 | 635 | 635 |
| `sceny/odcinek-28.md` | 398 | 398 | 406 | 406 |
| `sceny/odcinek-80.md` | 166 | 166 | 206 | 206 |
| `sceny/odcinek-25.md` | 96 | 96 | 99 | 99 |
| `sceny/odcinek-24.md` | 90 | 90 | 106 | 106 |
| `sceny/odcinek-23.md` | 69 | 69 | 119 | 119 |
| `sceny/odcinek-27.md` | 37 | 37 | 37 | 37 |
| `widoki/04_przedmioty_i_slowa.md` | 479 | 4 | 0 | 0 |
| `widoki/00_postacie.md` | 1 875 | 1 | 0 | 0 |

## Misje nietknięte (zero przetłumaczonych linii)

| misja | rozdział | tytuł | linie |
| --- | ---: | --- | ---: |
| `m6600_0999900` | 0 | エーストーク：クロウ | 26 |
| `m6602_0999900` | 0 | エーストーク：ヤザン | 20 |
| `m6603_0999900` | 0 | エーストーク：エラン | 11 |

## Najczęstsze brakujące teksty

Pierwsze 40 według liczby wystąpień. `odzyskiwalny` = to samo japońskie zdanie ma w planie **jedno** polskie brzmienie (można użyć bez tłumacza); `wieloznaczny` = ma ich kilka i wybór zależy od mówcy oraz sceny.

| # | tekst japoński | EN z gry | wystąpień | odzyskiwalny | wieloznaczny |
| ---: | --- | --- | ---: | --- | --- |
| 1 | `「………」` | 「...」 | 46 | tak | nie |
| 2 | `「！」` | 「Wh—?!」 | 27 | tak | nie |
| 3 | `「え…」` | 「Huh?」 | 16 | nie | tak |
| 4 | `「わかっています」` | 「Yes, I know.」 | 14 | nie | nie |
| 5 | `「私達は、一刻も早くプサイを… 　グーゴル・プレックスを討たなくては 　なりません」` | 「Psi—Googolplex—must be defeated as soon as possible.」 | 14 | nie | nie |
| 6 | `「うん」` | 「Yeah.」 | 10 | nie | tak |
| 7 | `「この一帯にもプサイの戦力が展開しています」` | 「Psi forces have been deployed in this area as well.」 | 8 | nie | nie |
| 8 | `「こんな所までプサイが現れるとはな…！」` | 「The heck's Psi doing here?」 | 8 | nie | nie |
| 9 | `「ですが、現地の部隊では 　プサイへの対応は難しいでしょう」` | 「Even so, I imagine they're too much for the local forces to deal with.」 | 8 | nie | nie |
| 10 | `「でも…」` | 「But...」 | 8 | nie | tak |
| 11 | `「グーゴル・プレックスは 　何を狙っている…？」` | 「What's Googolplex's goal?」 | 8 | nie | nie |
| 12 | `「グーゴル・プレックス！」` | 「Googolplex!」 | 8 | tak | nie |
| 13 | `「スレッタ！」` | 「Suletta!」 | 8 | tak | nie |
| 14 | `「ターゲット確認… 　攻撃目標、プサイ」` | 「Target acquired: Psi.」 | 8 | nie | nie |
| 15 | `「プサイを放置する事は出来ません！ 　各機、攻撃開始！」` | 「We cannot give Psi free rein to carry out their plan! 　 All units, commence the attack!」 | 8 | nie | nie |
| 16 | `「俺達のやる事は一つ…！」` | 「There's only one thing we need to do.」 | 8 | nie | nie |
| 17 | `「地球圏各地でプサイと思われる戦力が 　展開しているとの報告が入っています」` | 「We've received reports that forces believed to be Psi are being deployed 　 to multiple locations in South America.」 | 8 | nie | nie |
| 18 | `「奴の考えを読もうとしても無駄だ」` | 「It's pointless to try to understand their intentions.」 | 8 | nie | nie |
| 19 | `「放置しておけば、被害が広がります。 　迎撃のため、$cを動かします」` | 「The damage will only spread if we don't act. Deploy $c to intercept them.」 | 8 | nie | nie |
| 20 | `「放置しておけば、被害が広がるでしょう。 　迎撃のため、$cを動かします」` | 「The damage will only spread if we don't act. Deploy $c to intercept them.」 | 8 | nie | nie |
| 21 | `「来るぞ…！」` | 「Something's coming!」 | 8 | nie | tak |
| 22 | `「来るよ…！」` | 「Here they come!」 | 8 | tak | nie |
| 23 | `「状況を見る限り、 　散発的な攻撃を繰り返すだけですので 　まだ様子見と思われます」` | 「From what I can tell, they're only carrying out sporadic attacks, 　 which suggests that they're still testing the waters.」 | 8 | nie | nie |
| 24 | `「連中、本気で人類殲滅に 　動き出したんでしょうかね」` | 「Think they've finally started taking real action to wipe out humanity?」 | 8 | nie | nie |
| 25 | `「はい！」` | 「You bet!」 | 6 | nie | tak |
| 26 | `「あ…」` | 「Uh...」 | 5 | nie | tak |
| 27 | `「わからない…」` | 「...We don't know.」 | 5 | tak | nie |
| 28 | `「わからない！」` | 「I don't understand!」 | 5 | nie | nie |
| 29 | `「エリクト…」` | 「Ericht...」 | 5 | nie | nie |
| 30 | `「シロッコ！」` | 「Scirocco!」 | 5 | tak | nie |
| 31 | `「いぃやぁだぁぁぁぁぁぁ！！」` | 「NOOO!!」 | 4 | nie | nie |
| 32 | `「そうだね」` | 「Got that right.」 | 4 | nie | tak |
| 33 | `「それに何の意味が？」` | 「So, what does that mean for us?」 | 4 | tak | nie |
| 34 | `「わかるの？」` | 「You understand?」 | 4 | nie | nie |
| 35 | `「エリクト！」` | 「Ericht!」 | 4 | nie | nie |
| 36 | `「シロッコ…」` | 「Scirocco...」 | 4 | nie | nie |
| 37 | `「ジェットジャガー…」` | 「Jet Jaguar...」 | 4 | tak | nie |
| 38 | `「セイヴァースさん…」` | 「Seivas...」 | 4 | tak | nie |
| 39 | `「フレイアさん…」` | 「Freyja...」 | 4 | nie | tak |
| 40 | `「ペロ２！」` | 「Pelops II!」 | 4 | tak | nie |
