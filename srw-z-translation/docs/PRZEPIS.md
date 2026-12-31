# Przepis: od zwrotki tłumacza do patchera i Czytanek

Wszystko, czego trzeba, jest w repozytorium. Z zewnątrz potrzebne jest tylko oryginalne ISO właściciela
(SLPS-25887); jest wyłącznie czytane i nigdy nie trafia do Git. Wystarczy Python 3.8+ bez dodatkowych bibliotek.

## Nowa zwrotka

```
python tools/importuj_zwrotke.py --zwrotka Z_PL3.zip --iso GRA.iso   # -> translations/plN+1 i raport-importu.json
python tools/srwz_build.py --iso GRA.iso --folder output             # próbne ISO i raport
python tools/build_patcher_zip.py                                    # paczka patchera
python tools/build_czytanki.py                                       # Czytanki
python tools/pakiet_tlumacza.py --iso GRA.iso --version 27           # następna paczka dla tłumacza
python -m unittest discover -s tests
```

Dane liczbowe i japońskie opisy do Czytanek są w `data/czytanki-dane.json`. Po zmianie `tools/czytanki_dane.py` odśwież je:
`python tools/czytanki_dane.py --iso GRA.iso`. Gra trzyma dwie wersje opisów encyklopedii; Czytanki pokazują dłuższą,
a krótszą tylko wtedy, gdy dłuższa nie ma przekładu.

Przed budową podnieś `VERSION` w `tools/srwz_build.py`. Narzędzia same biorą najnowszy folder `translations/plN`
i niczego nie nadpisują.

1. **Import** łączy zwrotkę z obecnym tłumaczeniem element po elemencie. Zwrotka może być częściowa i może powstać na
   starszej paczce. Uzupełnienia (`12`, `13`, `14`) i poprawki z `translations/poprawki.json` zostają.
2. **Do poprawy** po imporcie: lista za długich kwestii i zgubionych tokenów (`raport-importu.json`). Takie kwestie zostają
   w grze po japońsku. Skróć je w `translations/plN` albo odeślij tłumaczowi i dopisz do `poprawki.json`.
3. **Raport budowy** (`*_raport.json`) wymienia wszystko, co zostało po japońsku. `pakiet_tlumacza.py --iso` sam przenosi
   prawdziwe braki do `14_brakujace.md`.
4. **Sprawdzenie w grze**: start, ekran nazwiska bohatera, mapa, walka, przerwa między misjami, zapis.

## Próba na pełnej zwrotce (2026-12-31)

Wszystkie puste pola wypełniono sztucznym polskim tekstem typowej długości i wykonano powyższe kroki. Import objął
70 485 kwestii (150 za długich trafiło na listę), patcher zbudował się bez błędu, a największa scena ma 210 448 B przy
limicie 211 328 B. Czytanki objęły 183 sceny. Tego wariantu nie uruchamiano w emulatorze.

## Czego nie robić

- Nie używać starych narzędzi oznaczonych „[Historia…]”.
- Nie wydłużać wpisów `[Skrót]` w `12_uzupelnienia.md`: to pola o stałym rozmiarze, za długi tekst zawiesza grę.
- Nie zmieniać `JP:` ani numeracji; po nich narzędzia znajdują miejsce w grze.

Zasady formatu gry i pomiary: [`PATCHER.md`](PATCHER.md).
