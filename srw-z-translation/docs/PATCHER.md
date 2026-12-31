# Patcher i Czytanki SRW Z — jak to działa (2026-12-31)

To jest obowiązujący opis. Starsze próby (`tools/build_z_patch.py`, `tools/build_z_deliverable.py`,
`tools/*_surface.py`, `tools/build_pl1_reading.py`) zostają w repo jako historia i nie są używane.

## Polecenia

| Cel | Polecenie | Wynik |
|---|---|---|
| Paczka patchera | `python tools/build_patcher_zip.py` | `build/release/srw-z-translation-pl-vX.Y.zip` |
| Polskie ISO bez paczki | `python tools/srwz_build.py --iso GRA.iso --folder output` | `output/SRW_Z_PL_vX.Y.iso` i raport |
| Czytanki | `python tools/build_czytanki.py` | `build/czytanki/srwz_czytanki_PL_vX.Y.zip` |
| Dane liczbowe do Czytanek | `python tools/czytanki_dane.py --iso GRA.iso` | `data/czytanki-dane.json` (jest w repo) |

Numer wersji stoi w `VERSION` w `tools/srwz_build.py`. Żadne polecenie nie nadpisuje wcześniejszego wyniku.
Potrzebna jest tylko biblioteka standardowa Pythona 3.8+. Oryginalne ISO jest wyłącznie czytane.

## Co patcher robi z grą

| Plik | Zmiana |
|---|---|
| `STAGE.BIN` | dialogi, podpisy, wybory, cele, nazwy kluczy; rekord składany od nowa, wskaźniki w kodzie sceny przepisane |
| `COMPDATA.BN` | nazwy i opisy (pula napisów) oraz 933 rekordy pilotów z imionami wewnątrz rekordu |
| `SRVC.BIN/.SEG` | kwestie bitewne; indeks i tablica SEG przeliczone |
| `MTVZKN*.BIN`, `HSFC.BIN`, `MTV_PROS.BIN`, `MAPNAME.BIN` | encyklopedia, streszczenia, narracje, nazwy map |
| `SLPS_258.87` | napisy programu, czcionka 12 px z polskimi znakami, tablice położeń i rozmiarów archiwów |
| `VMAP.DAT` | nowe położenia plików; pliki, które urosły, leżą na początku `DMY.BIN`, rozmiar obrazu bez zmian |

Zmierzone zasady, których złamanie psuje grę:

- **Gra czyta pliki przez `VMAP.DAT`, a nie przez katalog ISO.** Sama zmiana katalogu nic nie daje.
  Archiwa BanLZ mają też tablice położeń i rozmiarów po rozpakowaniu (STAGE w `HEDBDY/HB.BIN`, reszta w programie).
- **Rekord sceny po rozpakowaniu nie może przekroczyć 211 328 B**, bo dalej leży kod czcionki (0x78A070). Największy ma 164 496 B.
- **Część napisów programu gra kopiuje (`strcpy`, `sprintf`) do pól o rozmiarze oryginału.** Polski napis nie może tam być
  dłuższy. Za długi typ krwi zawieszał ekran nazwiska bohatera. Wykrywa to `copied()`, krótsze wersje mają etykietę `[Skrót]`.
- **Czytnik menu traktuje bajty 0x2E–0x3D jak kody sterujące.** Cyfry, kropka i dwukropek idą kodami 2-bajtowymi.
- **Okno dialogu na mapie bitwy jest węższe:** 32 kolumny zamiast 34.

## Teksty

Dialogi: `translations/pl2/patch-plan.json`. Reszta: `translations/pl2/widoki/*.md`, dopasowana po japońskim tekście.
`12_uzupelnienia.md` (interfejs, frakcje, miejsca, cele, skróty) i `13_okrzyki_bitewne.md` (746 krótkich kwestii)
to uzupełnienia dopisane 2026-12-31 przez Claude'a, a nie zwrotka tłumacza; warto je przejrzeć.
Skrócono też cztery dialogi, które nie mieściły się w oknie, i pięć etykiet menu.

Bez polskiego tekstu zostaje: 7 392 napisy scen (końcówka fabuły), 1 348 rzadkich kwestii bitewnych,
695 pól encyklopedii (głównie aktorzy), 59 streszczeń. Pełną listę daje raport budowy.
Po japońsku zostają też napisy narysowane na teksturach i nazwy terenu (`MAP/MAPMODEL.BIN`).

## Sprawdzone

- Dwa niezależne przebiegi (repo i rozpakowana paczka) dały bajtowo to samo ISO, SHA-256
  `7da781f16411330e91d2cf4f5ce2efaf2b2218b601c78ef83095f61edf383f3f`. Każdy plik ma odczyt zwrotny.
- Emulator Play! (nie PCSX2): start, tytuł, obie trasy, narracje, mapa, pomoc, Back Log, cele, statusy, szyk, bitwa z animacją,
  koniec misji, przerwa między misjami, początek 2. misji Randa, opcje, zapis mapy na kartę pamięci.
  Zwycięstwo w pierwszej misji przyspieszono zmianą HP wroga w pamięci.
- **Niesprawdzone:** PCSX2, `PATCH.bat` na Windows, wczytanie zapisu z karty, bazar, treść biblioteki, dalsze misje.

## Dane do Czytanek

Układ rekordów jest opisany w `tools/czytanki_dane.py`. Najważniejsze: lista broni maszyny to wiersz tablicy
`COMPDATA+0x2A430` (21 numerów po 2 B) wskazany przez u16 na początku rekordu maszyny, tak jak liczy to program (0x148500).
Wcześniejsze dopasowanie „po kolei” z `compdata_index.py` jest błędne dla 395 z 806 maszyn; nie używać.
Rangi terenu: 0=S, 1=A, 2=B, 3=C, 4=D (S wywnioskowane z najsilniejszych maszyn, reszta potwierdzona na ekranie).
Nieodczytane: zdolności maszyn, liczba miejsc na części, strona (gracz/sojusznik/wróg) grup w scenach.
