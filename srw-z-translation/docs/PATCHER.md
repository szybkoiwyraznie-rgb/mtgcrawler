# Patcher i Czytanki SRW Z — jak to działa (2026-12-31)

Wydanie **v1.13**: treść jak v1.12 (DejaVu Sans Mono Bold, narracja prologu
kodami MENU jak v1.6/v1.8, wszystkie 28 pól po polsku po skróceniu rec7 i
rec11, hooki flip/wrap cache glifów blita z v1.11, cache stempli w `_bhook`
z v1.12) **plus poprawka `$at` w `_bhook`**: kod blita po powrocie z hooka
czyta pióro spod `$at` (`0x13AB70: lh a0, 0x30(at)`, bazę ustawia
`lui at, 0x7000` z `0x13AB44`), a nowy kod cache stempli z v1.12 używał `$at`
jako rejestru pomocniczego i zostawiał w nim 2. Wykryte emulacją MIPS
(unicorn) w sandboxie, nie w emulatorze gry: v1.13 przywraca
`lui at, 0x7000` w slocie opóźnienia `jr ra`. Wersja v1.12 nigdy nie była
testowana przez właściciela w PCSX2. Czytanki osobno.

Historia: v1.9 (hook ADV2 na pen-1 blita) odrzucona przez właściciela —
zmasakrowane czcionki na screenshocie; v1.10 cofa ADV2, v1.11 dodaje
flip/wrap cache (czcionki wróciły, scroll nadal zły), v1.12 dodaje cache
stempli (hipoteza kosztu stempla). Objawy scrolla i kolejne próby opisuje
`EXPERIMENT_LOG.md`.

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
- **Narracja prologu paginuje po znakach nowej linii.** Każde pole `rawt` musi mieć
  dokładnie tyle linii co JP, a żadna linia PL nie może być szersza niż najszersza
  linia JP tego pola (inaczej miękko się zawija). Builder przełamuje PL programowo
  (`_pros_reflow`: DP o minimalnej szorstkości, puste linie i wcięcia U+3000 w pozycjach
  JP). Kodowanie: wyłącznie 2-bajtowe kody MENU atlasu (`encode_pros`, jak v1.6);
  pola i rekordy rosną, builder przelicza długości bloków i nagłówki.
  Wcześniejsze próby: v1.5 (same długości) i v1.6 (przełamanie jak JP +
  `modi 10`) nadal szarpały w PCSX2 właściciela; v1.7 przeszło na kodowanie
  upstream retro-trans (ASCII 1 bajtem, dopełnianie spacjami do rozmiaru JP,
  bez wzrostu) i było DUŻO gorsze (akapity od dolnego marginesu, przerwa
  w połowie słowa, wersy dopisywane w połowie ekranu, góra znika skokami) —
  cofnięte w v1.8. Wszystkie 28 pól po polsku (rec7 i rec11 pola 1–2
  skrócono w tłumaczeniu 2027-01-01, sens zachowany). Hipoteza z analizy
  kodu maszynowego (pen-1 blita alokuje sloty cache po 0x18/glyph przy
  rzędzie 504) została zaimplementowana jako hook ADV2 w v1.9 — właściciel
  odrzucił ją po teście (czcionki zmasakrowane); **v1.10 wycofuje ADV2**
  (funkcja zostaje niehookowana); patrz `EXPERIMENT_LOG.md`.

Instrukcja krok po kroku dla nowej zwrotki: [`PRZEPIS.md`](PRZEPIS.md).

## Teksty

Dialogi: `translations/pl2/patch-plan.json`. Reszta: `translations/pl2/widoki/*.md`, dopasowana po japońskim tekście.
`12_uzupelnienia.md` (interfejs, frakcje, miejsca, cele, skróty) i `13_okrzyki_bitewne.md` (746 krótkich kwestii)
to uzupełnienia dopisane 2026-12-31 przez Claude'a, a nie zwrotka tłumacza; warto je przejrzeć.
Skrócono też cztery dialogi, które nie mieściły się w oknie, i pięć etykiet menu.

Napisy, których nie było w paczce v25, zbiera `14_brakujace.md` (około 2,6 tys.). Pełną listę braków daje raport budowy.
Po japońsku zostają też napisy narysowane na teksturach i nazwy terenu (`MAP/MAPMODEL.BIN`).

## Sprawdzone

- Każda budowa kończy się odczytem zwrotnym każdego pliku; paczka daje to samo ISO co repozytorium.
- Emulator Play! (nie PCSX2): start, tytuł, obie trasy, narracje, mapa, pomoc, Back Log, cele, statusy, szyk, bitwa z animacją,
  koniec misji, przerwa między misjami, początek 2. misji Randa, opcje, zapis mapy na kartę pamięci.
  Zwycięstwo w pierwszej misji przyspieszono zmianą HP wroga w pamięci.
- **Niesprawdzone:** PCSX2, `PATCH.bat` na Windows, wczytanie zapisu z karty, bazar, treść biblioteki, dalsze misje.

## Dane do Czytanek

Układ rekordów jest opisany w `tools/czytanki_dane.py`. Najważniejsze: lista broni maszyny to wiersz tablicy
`COMPDATA+0x2A430` (21 numerów po 2 B) wskazany przez u16 na początku rekordu maszyny, tak jak liczy to program (0x148500).
Wcześniejsze dopasowanie „po kolei” z `compdata_index.py` jest błędne dla 395 z 806 maszyn; nie używać.
Rangi terenu: 0=S, 1=A, 2=B, 3=C, 4=D (S wywnioskowane z najsilniejszych maszyn, reszta potwierdzona na ekranie).

Rozstawienie misji: kod sceny ustawia trzy adresy (0x595258 jednostki po 22 B, 0x595260 klucze po 29 B, 0x595268 fale po 8 B).
Pierwszy bajt klucza to strona, sprawdzona w emulatorze po kolorze znacznika: 0 gracz, 1-3 sojusznicy sterowani przez grę,
4-7 strona trzecia (żółta), 8-11 zielona, 12-15 wróg. Bajt 24 to szyk; nazwa ma więc najwyżej 22 znaki.
Fale zależne od trudności: zdarzenie 4 (HARD, NORMAL, EASY). Zdolności i miejsca na części: bajty 31, 37-43 rekordu maszyny.
Stały skład gracza: scena woła 0x1b02a0 z tablicą (4 B nagłówka + rekordy 24 B). To start i posiłki wpisane przez scenę,
nie wybór z hangaru. Nieodczytane: tury i warunki wejścia fal.
