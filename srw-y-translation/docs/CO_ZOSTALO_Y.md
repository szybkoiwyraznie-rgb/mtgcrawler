# SRW Y — co dokładnie zostało do tłumaczenia

Raport wygenerowany z repozytorium (`tools/translator_gap_report.py`) dla wydania **PL14**, plan SHA-256 `e9fb40474b034052204d64c9071bef89ab98af7624fa9d737fc379b9bba80ae7`. Pliki gry nie są do tego potrzebne; `--check` odtwarza dokument i dane.

## W jednym akapicie

- **Scenariusz:** 116 359 z 116 359 linii jest w planie, brakuje **0 linii** w 0 plikach gry (970 z 970 jest domkniętych w całości).
- **Tabele:** 44 344 wierszy w korpusie, wszystkie przetłumaczone w planie (12 identyfikatorów technicznych poza mianownikiem).
- **Pliki wzorca v8:** 16 z 45 plików ma wszystkie sloty `PL:` wypełnione; pustych slotów w całym wzorcu: 63 957.
- **Bez nowego tekstu da się odzyskać 0 linii** (0 różnych zdań japońskich, każde z jednym polskim brzmieniem w planie). Pozostałe linie wymagają tłumacza: nie ma dla nich tekstu w repo i nie wolno go dopisywać.
- **Wymagają tłumacza:** pozostałe 0 linii nie ma żadnego polskiego odpowiednika w repo. Osobno 0 linii (0 zdań) ma w planie **kilka** różnych polskich brzmień — to zależy od mówcy i kontekstu, więc nie jest „darmowe”.
- **Misje:** 525 z 525 rozpoczęte, 525 domknięte w całości, 0 nietknięte.

## Paczki

| paczka | pliki scenariusza | gotowe pliki | sceny | linie | przetłumaczone | % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `base` | 27 | 4 | 437 | 78 033 | 78 033 | 100% |
| `AnniversaryExpansionPack` | 3 | 0 | 58 | 18 752 | 18 752 | 100% |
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
| `sceny/dlc-AnniversaryExpansionPack_b.md` | 6 799 | 6 799 | 7 536 | 7 536 |
| `sceny/odcinek-00_g.md` | 6 765 | 6 765 | 7 931 | 7 931 |
| `sceny/dlc-AnniversaryExpansionPack_a.md` | 6 700 | 6 584 | 7 523 | 7 523 |
| `sceny/odcinek-00_f.md` | 6 236 | 6 236 | 7 801 | 7 801 |
| `sceny/odcinek-01_a.md` | 5 852 | 5 852 | 7 771 | 7 771 |
| `sceny/dlc-ExpansionPack.md` | 6 701 | 5 648 | 7 918 | 7 918 |
| `sceny/dlc-BonusMission.md` | 3 818 | 3 506 | 4 222 | 4 222 |
| `sceny/dlc-AnniversaryExpansionPack_c.md` | 3 112 | 3 112 | 3 693 | 3 693 |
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

## Najczęstsze brakujące teksty

Pierwsze 40 według liczby wystąpień. `odzyskiwalny` = to samo japońskie zdanie ma w planie **jedno** polskie brzmienie (można użyć bez tłumacza); `wieloznaczny` = ma ich kilka i wybór zależy od mówcy oraz sceny.

| # | tekst japoński | EN z gry | wystąpień | odzyskiwalny | wieloznaczny |
| ---: | --- | --- | ---: | --- | --- |
