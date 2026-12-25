# SRW Y — łamanie linii w opisach umiejętności

## 2026-12-22 — PL11: łamanie weszło do importera (`tools/ui_wrap.py`)

**Potwierdzenie właściciela (2026-12-24): w grze naprawione, bez zastrzeżeń (łamanie opisów i pozostałe elementy PL11).**

Zrzuty właściciela: panel „Efekt” i okienko „Słownik pojęć” pokazują opisy jako
jedną linię wychodzącą za ramkę. Łamanie z PL4 (niżej) żyło poza importerem,
więc paczki budowane później `one_click_patch.py` ze zwrotki (w tym PL10) go nie
miały. Teraz łamie `pl_import.layout`, więc każda następna zwrotka dostaje układ
sama.

- **Budżet** — szerokość linii w jednostkach czcionki Noto Sans (1000 = 1 em) na
  rodzinę tabel (`ui_wrap.BUDGET`), dobrany do najszerszych linii, które
  angielski łamie ręcznie w tym samym polu; `system_text` po przedrostku klucza.
- **Struktura** — punkty z japońskiego „・”, w opisach każde zdanie wraca do linii,
  w której stało po japońsku (albo angielsku), akapity samouczków i prologu z
  japońskiego; 44 teksty, których nie da się tak dopasować, mają układ zapisany
  w `translations/layout_structure.json`.
- **Misje** dostają co najmniej tyle linii, ile angielski; gdy polski się w nich
  nie mieści (24 wiersze) — 3, czyli tyle, ile angielski najwięcej tam używa.
- Wysokie pola (≥ 6 linii EN) mogą być szersze o maks. 20%, żeby polski nie był
  wyższy od angielskiego.
- **Nie łamiemy:** scen (okno dialogowe zawija samo, 2026-11-07), słownika
  `dic_text_*` (zawija sam), etykiet i nazw. Tekst mieszczący się w linii
  zostaje bajt w bajt.
- **Treść** bez zmian: spacja staje się `\n` (w punktach z wcięciem U+3000).
  PL11 = 2 289 wierszy tabel innych niż w PL10, wszystkie różnią się tylko
  układem.
- **Sprawdzone** przez `tests/test_ui_wrap.py` (wiersze ze zrzutów, szerokości,
  brak sierotek „a/i/o/u/w/z” na końcu linii). **W grze niesprawdzone.**

Gdy coś nadal wystaje: zmniejsz budżet rodziny w `ui_wrap.BUDGET` (albo dopisz
brakującą rodzinę) i przebuduj paczkę.

## O co chodzi

Właściciel przysłał zrzut ekranu z **Data Help**: polski opis umiejętności leci
jedną linią i wychodzi za ramkę, podczas gdy angielski łamie się w czterech
miejscach. Prośba: „Opisy umiejętności pilotów też nie zawijają się same, trzeba
je łamać jak w angielskiej wersji.”

## Dlaczego polski wyszedł jedną linią

Sprawdzone na danych, nie zgadywane:

- Ekran **nie zawija tekstu sam**. Bajty `\n` w stringu *są* liniami, które
  widzi gracz — akapitów nie składa silnik UI.
- Tabele angielskie (`*_en-US`) mają te przejścia zapisane; japońskie też.
- Nasz pakiet dla tłumacza mówił odwrotnie: **„cały tekst wpisujesz w jednej
  linii po `PL:`, łamaniem zajmują się narzędzia”**. Narzędzia do tej pory łamały
  tylko dialogi scen (tam gra faktycznie zawija), a tabele `widoki` szły do gry
  bez zmian. Stąd płaski tekst w każdej tabeli wystawionej na ekran.

Poprawka ma więc dwa ruchy: **przepisać katalog z łamaniami** i **przebudować
patch z prawdziwych obiektów tabel**, bo dotychczasowy patch był robiony z
płaskich stringów.

## Co robi `tools/wrap_like_en.py`

Dla każdego elementu, w którym `EN:` ma więcej niż jedną linię, a `PL:` dokładnie
jedną, dzieli polski tekst na **tyle samo linii co angielski**:

- dzieli **tylko na spacjach** — żadne słowo nie jest cięte;
- koszt to kwadrat odchyłki od *proporcjonalnej* długości odpowiedniej linii
  angielskiej (krótka linia EN → krótka linia PL), z karą za złamanie w środku
  zdania (`NO_PUNCT_COST = 30`) i przed słowem funkcyjnym typu „i”, „w”, „gdy”,
  „się” (`STOPWORD_COST = 40`);
- nie zaczyna linii znakiem interpunkcyjnym i nie kończy jej myślnikiem ani
  nawiasem otwierającym;
- traktuje jako nierozdzielne: cytaty w grze (`'Penetr. barier'`, `„…”`), rich
  text (`<link=0>…</link>`) i placeholdery (`{…}`);
- **nie zmienia ani jednego znaku tekstu**: spacja staje się `\n`, więc długość
  rekordu (i budżet `limit:`) zostaje ta sama.

Uruchomienie: bez `--write` to przebieg próbny, `--write` zapisuje, `--out`
odkłada raport JSON.

```
python tools/wrap_like_en.py --out /tmp/wrap_dry.json
python tools/wrap_like_en.py --write --out translations/pl2/WRAP_REVIEW.json
```

## Co zostało zrobione

- Przepisane **804 wpisy** w `translations/pl2/PL/widoki/03_umiejetnosci.md`
  (umiejętności pilotów, duchy, programy, bonusy ACE). 18 wpisów trafiło do
  raportu jako *do przejrzenia* — polska linia jest tam o ponad 12 znaków dłuższa
  od swojej angielskiej; łamanie jest poprawne, tylko tekst jest gęstszy.
- Sprawdzone na **wszystkich 2 694 elementach** pliku: po `PL:` jest ten sam
  tekst co przed łamaniem, różnią się wyłącznie spacje i przejścia linii.
- Nagłówek reguły poprawiony w plikach `widoki` i w generatorze pakietu
  (`tools/build_translator_package.py`, reguła 3 + wyjątek), żeby tłumacz od
  razu pisał z łamaniami tam, gdzie ekran ich wymaga.
- Testy: `tests/test_wrap_like_en.py` (10) — m.in. tokenizacja nie wstawia
  spacji w `('Baza danych')`, złożony katalog jest już połamany, a ponowne
  uruchomienie narzędzia nie ma nic do roboty.

## Czego jeszcze brakuje: prawdziwe tabele

Patch PL pisze do tabel **japońskich** (`*_ja-JP`), a nie do angielskich. Żeby
wstawić połamane stringi, muszę mieć prawdziwe obiekty tych tabel — katalog
`s6-full` ma tylko teksty, nie obiekty Unity. Wszystkie potrzebne tabele leżą w
**5 bundlach** (`data/ja_table_bundles.json`, razem 1 200 544 B):

| Bundel | Rozmiar | Tabele |
|--------|--------:|--------|
| `1cc7e02ee5711c6ba87a0e364f62198c.bundle` | 940 012 B | 15 tabel podstawki |
| `cfc11e93f1dadabea385427266e4e252.bundle` | 61 099 B | 8 tabel DLC1 |
| `59feeef15e1736ef5c7166d6b4ab2740.bundle` | 40 230 B | 9 tabel DLC2 |
| `08b8a34806d30abe7e38e3f6464d41e9.bundle` | 80 790 B | 8 tabel DLC3 |
| `af95e769e79a11b531fbf1629475bb58.bundle` | 78 413 B | 6 tabel DLC4 |

Zestaw `SRW_Y_ZBIERZ_TABELE_JA.zip` (3 179 B, SHA-256
`31a097c85db089be8afadf448c0064e3ce4703abebfc76484ed57acabdbcd16f`,
budowany przez `tools/build_ja_tables_kit.py`, Drive
`1jmyZg2UjBwxL2AgYA115ZPa3_hhw0Fl6`) **nic nie zmienia w grze**:
dwuklik `ZBIERZ_TABELE_JA.bat` kopiuje te pięć plików i pakuje je na Pulpit w
`TABELE_JA.zip`. Po ich otrzymaniu powstaje patch z połamanymi opisami.

## Dostawa: pełny patch PL4

`SRW_Y_PATCH_PL4_LAMANIE_OPISOW.zip` — **5 171 717 B**, SHA-256
`136aab63a04b832b61e704fcd98b935654a3c0293f0b37438cf6b7f6e711dfc9` (dwa przebiegi
bajtowo identyczne), Drive `14jd6uYzCjN-p6VhMIMGtzSQu-mYDWr1d`. To **cały**
dotychczasowy patch tłumaczenia (dialogi 29 017 wystąpień, 44 324 klucze tabel,
817 opisów misji) z jedną zmianą: **1042 wiersze** opisów umiejętności i duchów mają
teraz przejścia linii jak angielskie. 73 341 rekordów, 12 bundli, 142 tabele,
181 scen — bez zmian względem PL3.

Jak to powstało (`tools/apply_breaks_to_plan.py`): plan z wydanego PL3 leżał w
paczce na Drive (`narzedzia/plan.json`), więc nie trzeba było odtwarzać go ze źródeł
S6 — podmieniono w nim tekst **1040** wierszy na połamany, a **2** wiersze, w których
wydany patch ma poprawioną pisownię („Końcowa celność” zamiast „Końc.”), zachowały
tę pisownię (są jednolinijkowe w EN, więc nie ma czego łamać). Kluczy nie ubyło ani
nie przybyło, więc `accepted` i wszystkie liczby raportu zostały te same;
przeliczony jest tylko `plan_sha256`, dlatego `AUDIT_PL2.json` różni się jedną linią.
Sama paczka to narzędzia + plan, żadnych plików gry — patcher przebudowuje pliki na
komputerze właściciela.

Instalacja: cofnąć poprzedni patch jego własnym `COFNIJ.bat`, rozpakować PL4,
`PATCH_PL.bat`. Cofnięcie: `COFNIJ.bat` z PL4.

## Zakres i ograniczenia

- Połamanego jest `03_umiejetnosci.md`. Pozostałe pliki `widoki` to w większości
  nazwy własne i krótkie cytaty; przebieg próbny po całym katalogu pokazuje 4 737
  elementów z jednym `PL:` — jeśli właściciel zobaczy rozjechaną ramkę gdzie
  indziej, wystarczy puścić to samo narzędzie na tym pliku.
- `08_pokrewne.md` to tekst prologu z tabeli, nie plansza Data Help; zostawiony
  bez zmian do czasu, aż będzie wiadomo, czy to pole zawija samo.
- Kolejność i numeracja elementów są nietknięte, `limit:` bez zmian.
