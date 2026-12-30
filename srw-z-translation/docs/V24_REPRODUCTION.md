# Odtworzenie pakietu v24 — receipt diagnostyczny

Data: 2026-12-29. Ten dokument opisuje diagnostykę, nie nowe wydanie. Nie
zmieniono archiwów v24 ani v25 i nie wykonano ponownego uploadu na Drive.

## Wynik

Z archiwalnego `widoki.zip` v20 oraz historycznych wersji
`add_spirits_to_package.py` i `repack_translator_package.py` da się odtworzyć
**bajtowo** kolejne archiwalia v21–v24. Odtworzone pliki ZIP mają dokładnie
te same bajty i SHA-256 co archiwa z commitów:

| archiwum | rozmiar | SHA-256 |
|---|---:|---|
| v20 (wejście replayu) | 979 933 B | `12607b816b12f89ffa7641d06390b6a6663bc6efd05da264ea2d41308bcd6f42` |
| v21 | 980 536 B | `02badfcc603788f69ded6deff8f5ccfd5ad9fd301d5fde5868a9a9af5c1ee79f` |
| v22 | 981 596 B | `2c26f978df2ada68f73168703187cd453ea620cd02cfc99a2c65841c7d828d92` |
| v23 | 981 752 B | `98e158e42b6fd2e099d82b44515368b9b3f178551072b5a17fdb40b2f437c7a7` |
| v24 | 982 236 B | `955ddff9ef74dd0a60d1241bfa76c8a3fb3697b7dd45aafec04f6d49a07c1a4e` |

Źródła historyczne pochodzą z commitów `d5d9b3b6c938` (v20),
`6f76516497fb` (v21), `bc3e40c8ebd8` (v22), `ff1a420a53af` (v23) i
`6788448c60bf` (v24). Krok v23 wymaga dostępności `build/spirit_table.json`:
bez niego historyczny repack błędnie klasyfikuje 51 zawiniętych fragmentów
jako nazwy i daje inny `05`.

**Ważne:** jest to replay rzeczywistej, inkrementalnej ścieżki wydań, nie
dowód, że sam świeży builder z surowego ISO odtwarza v24. Wydania v20–v24
zawierały późniejsze operacje dodawania/oznaczania elementów; surowy output
buildera jest wyłącznie diagnostyczny i nie jest finalnym artefaktem.

## Sekwencja replayu

1. v20 → v21: `add_spirits_to_package.py` z `spirit_table_evidence.json`
   (9 rekordów, 18 nowych elementów), następnie repack v21.
2. v21 → v22: `add_spirits_to_package.py` z 71-wierszową `spirit_table.json`
   (26 nowych rekordów, 52 nowe elementy; 45 rekordów już obecnych),
   następnie repack v22.
3. v22 → v23: repack v23 z dostępną tabelą spiritów.
4. v23 → v24: repack v24; dla `02_cytaty_bitewne.md` zastosowano opisaną
   poniżej sekwencję nagłówka.

Po każdym kroku porównano wszystkie pliki w ZIP, a po zapisaniu również
całe archiwum. Wszystkie porównania zakończyły się zgodnością bajtową.

## Co pochodzi z danych wejściowych, a co z repack

Diagnostyczną odbudowę wykonano builderem v22 na obecnych plikach wejściowych
z Drive, a następnie historycznym repackiem v23 z tabelą spiritów. Wynik:

| plik | surowy builder względem v24 | po historycznym repacku | wniosek |
|---|---|---|---|
| `00_postacie.md`, `01_biosy.md`, `03_roboty.md`, `08_interfejs.md`, `09_encyklopedia.md`, `10_synopsy.md` | bajtowo zgodne | bez zmian | brak rozbieżności |
| `02_cytaty_bitewne.md` | 24 035 elementów i 24 035 slotów `PL:` po obu stronach; różni się nagłówek | zgodne po sekwencji `M → M → S` | etap repack/nagłówek, nie dane cytatów |
| `04_bronie.md` | różnice korekty limitów/nagłówka | bajtowo zgodne z v24 | etap repack |
| `07_przedmioty.md` | różnice korekty limitów/nagłówka | bajtowo zgodne z v24 | etap repack |
| `11_nazwy_map.md` | różnice korekty limitów/nagłówka | bajtowo zgodne z v24 | etap repack |
| `05_umiejetnosci.md` | 670 slotów `PL:` zamiast 696; różna struktura elementów | nadal inny, 670 slotów | ścieżka buildera/inkrementalnej aktualizacji spiritów, nie sam repack |
| `06_spirity.md` | 152 sloty `PL:` zamiast 142; inna kolejność/zawartość | nadal inny, 152 sloty | ścieżka buildera/inkrementalnej aktualizacji spiritów, nie sam repack |

Wydany v22→v24 `06_spirity.md` ma 71 nazw i 142 sloty `PL:`. Jego bajty
odtworzono przez historyczne kroki `add_spirits_to_package.py`, a nie przez
zastępowanie go outputem nowszego buildera.

## Nagłówek `02`: potwierdzony mechanizm

W v23 nagłówek ma 6 linii fizycznych; w v24 ma 10. Linie 5=7 i 6=8 są
powielonymi fragmentami notatki. Elementy, bloki i wszystkie 24 035 slotów
`PL:` są zgodne.

Kanoniczna `QUOTES_HEADER_NOTE` ma 685 znaków i zawiera dwa dosłowne
znaki backslash, po których następuje litera `n`. Wariant `M` powstaje przez
zamianę każdej takiej sekwencji na rzeczywisty znak nowej linii. `add_header_note()`
usuwa wtedy tylko linię zaczynającą się od
`Podział linii:`; kontynuacje notatki pozostają w nagłówku. Dwa przejścia
`M`, a potem jedno kanoniczne `S`, dają dokładnie wydany nagłówek:

```text
M → M → S
```

Pozostałe pliki otrzymały jedno przejście repacka v24. Cały
`widoki.zip` po tym replayu jest bajtowo identyczny z v24, włącznie z
SHA-256 `955ddff9ef74dd0a60d1241bfa76c8a3fb3697b7dd45aafec04f6d49a07c1a4e`.
Commit v24 zawiera w komentarzu repacka wzmiankę o wcześniejszym przejściu z
rzeczywistym złamaniem linii. Nie przypisujemy tego rozbieżności ręcznym
edycjom; repozytorium nie zachowuje jednak dokładnej historii wywołań, więc nie
twierdzimy, że znamy dosłowne polecenia sesji wydania.

Obecna funkcja jest idempotentna wobec już uszkodzonego nagłówka v24, ale nie
usuwa samych fragmentów kontynuacji. Test idempotenecji sam w sobie nie
dowodzi kanonicznego nagłówka. Naprawa tego zachowania powinna być osobną,
jawną zmianą; nie wykonano jej w tym receiptcie.

## Granice

Nie wykonano importera zapisu `MtV_ProS.BIN`, testu PCSX2 ani nowego pełnego
zestawu testów po tych diagnostykach. Pakiet v25 z 28 polami `rawt` jako 19
elementami JP/PL pozostaje nietknięty.
