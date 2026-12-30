# SRW Z (SLPS-25887) – kodowanie bitmap

> **Aktualna decyzja 2026-12-30:** ten dokument opisuje `hd/` z pakietu
> `srwz-hd-v1.4.bundle`, który jest **jedyną poprawną i zaakceptowaną ścieżką
> HD**. Wcześniejsze próby Areny zakończyły się niepowodzeniem, bo żaden model
> Areny nie zdołał napisać poprawnej ekstrakcji raw tekstur; są historią.
> Implementacja zawiera poprawiony upscaling D,
> w tym dodatkowe upscalingowanie krawędzi rysunku na łączeniach obrazów z
> przezroczystym tłem. Właściciel potwierdził pełny test na Windows i PCSX2 z
> grą; `runtime_tested=true` i `owner_reported_game_test=true` jako raporty
> właściciela, a `independent_runtime_validation=false` dla niezależnego testu
> sandboxowego. `complete=false` dotyczy wyłącznie niezależnego audytu katalogu.
> Szczegóły: [`HD_EXTERNAL_IMPORT_2026-12-30.md`](HD_EXTERNAL_IMPORT_2026-12-30.md).

Stan na 29.12.2026, narzędzie v1.3. **Zacznij od tego dokumentu**, zanim ruszysz tekstury.
Kod: [`../hd/dane/srwz_hd.py`](../hd/dane/srwz_hd.py), adresy: [`../hd/dane/katalog.json`](../hd/dane/katalog.json),
budowa katalogu od zera: [`../hd/dane/zbuduj_katalog.py`](../hd/dane/zbuduj_katalog.py).

## Reguła

1. Rekord archiwum rozpakować BanLZ. `KVMDATA.BIN` nie jest spakowany.
2. Obraz 8-bitowy `w x h` jest zapisany jako transfer **PSMCT32 `w/2 x h/2`**. Trzeba go wpisać
   do pamięci GS układem 32-bitowym (TBW = w/128) i odczytać układem PSMT8 (TBW = w/64).
3. Obraz 4-bitowy: transfer PSMCT32 `w/2 x h/4`, odczyt PSMT4.
4. `KVMDATA.BIN` jest wyjątkiem: obrazy leżą liniowo.
5. Nazwa PCSX2: XXH3-64 z bloków GS w kolejności bloków, potem XXH3-64 z rozwiniętej palety RGBA.

Wcześniejsze skany `TWP.BIN` dawały 0 dopasowań, bo liczyły sumę bez kroku 2.

## Palety

| Źródło | Format | Kolejność |
|---|---|---|
| `VT1.BIN` | 256 x 16 bit, offset 0 rekordu | CSM1; alfa 0x80, a dla koloru 0 – 0 |
| archiwa TIM2, 8 bit | 256 x 32 bit | CSM1 |
| archiwa TIM2, 4 bit | 16 x 32 bit | w grupie 32 kolorów: [0–7, 16–23] i [8–15, 24–31] |

Paleta często leży przy innym obrazie tego samego rekordu. Jeden obraz może mieć ich kilka
i wtedy powstaje kilka nazw.

## Portrety

- **Rozmowy:** ELF `SLPS_258.87` ma od 0x2FA100 tablicę grup `VT1.BIN`. Grupa 11 (baza 0x3920850)
  ma od 0x310430 tablicę 2516 offsetów. Rekord po rozpakowaniu: 512 B palety, 262144 B obrazu
  512x512 i 16 B stopki. Do tego 6 obrazów z `KVMDATA.BIN`.
- **Ekran walki:** `TICI.BIN`, 217 obrazów 256x256. Nazwy wyliczone tą samą regułą, ale żaden
  zrzut ich jeszcze nie potwierdza.
- **Małe 128x128:** gra skleja do 4 naraz w teksturę 256x256, więc suma zależy od tego, kto jest
  na ekranie. Statyczny pakiet ich nie obejmie. Źródła na dysku nie ustalono.

## Mechy

Źródła: `TWP.BIN`, `TRB.BIN`, a pojedyncze pozycje z listy także w `VEFF2DX`, `TCI`, `TBG`, `TBA` i `KVMDATA`.
Granice rekordów daje plik `.SEG` obok archiwum; `VEFF2DX.BIN` to kolejne strumienie BanLZ.

## Która paleta do którego obrazu

PCSX2 wymaga dokładnej palety w nazwie, a rekordy mają ich dużo na zapas. Użycie zapisano w danych.

**Animacje (`TCI`, `TWP`, `TRB`, `TBA`).** Prostokąt: kolor (4 B), x i y (s16), 0, dx i dy (s16), w i h (u16), u i v (u16),
deskryptor `[44|48] 80 VV TT`:

- `44`/`48`: mieszanie zwykłe / addytywne;
- `TT` bit 0: 1 = obraz 4-bitowy, 0 = 8-bitowy; `TT >> 2`: slot obrazu (0 lub 1);
- paleta 8-bitowa: `VV & 7`; paleta 4-bitowa: `(VV & 7) * 16 + (VV >> 3)`.

Sprawdzenie: `TCI` 15/15 pozycji z listy i 3/3 zrzuty, `TRB` 335/337, `TWP` 1387/1601 i 25/29 zrzutów.
W rekordach z więcej niż dwoma obrazami nie ustalono, który z nich siedzi w slocie, dlatego `TWP` nie jest z tego budowany.

**Tła walk (`TBG`).** Warstwa: liczba kafli (u16), wymiary kafla, deskryptor `.. .. [44|48] 1X`, kolor, 0, potem kafle po 8 B:
`u16 u, u16 v, u8 ?, u8 obraz, u8 paleta, u8 ?`. Sprawdzenie: 14/14 pozycji z listy, 2/2 zrzuty.
Zamiast 2785 możliwych par zostaje 787 używanych.

**UI.** `KVMDATA.BIN`: arkusze 4-bitowe 256x256, liniowe, po 16 palet 5551 (16 kolorów po kolei, najstarszy bit = krycie 128).
Dwa pierwsze arkusze są rysowane także paletami arkuszy 1–3 (potwierdzone zrzutami). `TRICMN.BIN` (napisy i panele walki) nie jest spakowany.

**Efekty.** Ponad 13 tysięcy używanych wariantów, więc nie ma ich w katalogu. Robi je tryb `--zrzuty`: bierze zrzuty z PCSX2 i przepuszcza
tylko obrazy z `znane_obrazy.txt` i `znane_dodatkowe.txt`. Na próbce 100 zrzutów przeszło 95, a odpadło dokładnie 5 jednorazowych
(3 zestawy małych portretów i 2 tła dialogów).

Nie powtarzać: wybór palety po gładkości obrazu. Na 714 obrazach trafiał gorzej niż losowo.

## Kontrola na pełnej sesji

Zrzut właściciela od startu gry do końca pierwszej potyczki Randa: 637 plików. Nazwy są takie same jak w osobnej, wcześniejszej sesji,
więc sumy nie zależą od uruchomienia. Pokrycie par obraz–paleta w katalogu: cut-iny 3/3, `TRICMN` 13/13, tła walk 6/7,
`KVMDATA` 42/42 po dodaniu reguły o cudzych paletach. Właściciel używa PCSX2 1.7.28 (przyjęto wydania
1.7.28xx), które zrzuca komplet tekstur także wtedy, gdy podmiana jest w `replacements`; potwierdza to kod 1.7.2850 (`DumpTexture`
nie sprawdza podmian, robią to dopiero nowsze wydania, np. 1.7.4500). Z obecności nazwy wśród zrzutów **nie wolno** więc
wnioskować, czy podmiana zadziałała. Przy dwóch plikach o tej samej nazwie w podfolderach `replacements` 1.7.2850 używa
pierwszego znalezionego i pomija drugi bez ostrzeżenia.

## Tekstury jednorazowe

Czcionka dialogów i tła dialogów mają inną nazwę przy każdym użyciu lub uruchomieniu (potwierdził właściciel). Poza zakresem.

## Co jest potwierdzone

- 38 z 38 sprawdzanych zrzutów PCSX2 (8 bit): identyczne wszystkie piksele RGBA.
- Lista koreańska: 1897 z 1964 obrazów znalezionych sumą kontrolną, 1883 także z paletą.
- 6457 z 6457 pozycji katalogu odczytane z ISO ze zgodną sumą obrazu i palety.
- `zbuduj_katalog.py` odtworzył z ISO część v1.0 (4622 pozycje) bez żadnej różnicy. Nowe kategorie zbudowała
  jego funkcja `dodatki()`; cały skrypt v1.2 od początku do końca w jednym przebiegu nie był uruchamiany.
- Właściciel potwierdził w PCSX2 działanie i wygląd paczki startowej v1.1 (portrety i mechy).
- **2026-12-30:** właściciel potwierdził pełny test całej importowanej ścieżki
  na Windows i PCSX2 z grą — działa poprawnie, a upscaling jest wizualnie
  zaakceptowany. To raport właściciela (`runtime_tested=true`), nie niezależny
  test sandboxowy.

## Czego nie wiadomo lub czego nie sprawdzono niezależnie

- Niezależne sprawdzenie w sandboxie cut-inów, UI, teł walk, efektów i plików
  BAT na Windowsie nie zostało wykonane. Właściciel raportuje natomiast pełny
  test całej ścieżki na Windows i PCSX2 z grą, który działa poprawnie.
- Które z 16 palet każdego arkusza UI gra naprawdę wybiera. Katalog zawiera wszystkie palety własne arkusza.
- `MTV_PROP` i `MTV_ITEM` (ilustracje) mają rozmiary spoza potęg dwójki i nie są obsługiwane.
- 67 obrazów z listy nie znaleziono w skanowanych plikach. Sprawdzono bez skutku: sklejki dwóch obrazów
  512x256 w 512x512 oraz mieszanie pasów dwóch obrazów z jednego rekordu. Nie powtarzać.
- 14 obrazów znaleziono, ale ich palety nie ma w tym samym rekordzie ani w innych skanowanych rekordach.
  Hipoteza: paleta animowana w grze.
- Pełna lista 81 braków: [`../hd/dane/brakujace_z_listy.txt`](../hd/dane/brakujace_z_listy.txt).

## Upscaling na karcie graficznej

`RealESRGAN_ANIME_6B.param/.bin` to te same wagi w formacie ncnn (`konwertuj_ncnn.py`). Wobec ONNX na CPU: średnio 0,03/255,
maksymalnie 3 (kafle 256 px z otoczeniem 32 px, sterownik programowy llvmpipe). Tryb fp16 dał na llvmpipe NaN, dlatego program
sprawdza każdy tryb w osobnym procesie i odrzuca niezgodne z CPU. Niezależny test
na fizycznej karcie w sandboxie nie został wykonany; właściciel raportuje pełny
test całej ścieżki na Windowsie. DirectML nie działa na Windows 10 bez `dxcore.dll`, a
ONNX Runtime po cichu wraca wtedy do CPU.

## Upscaling

Wariant D wybrany przez właściciela (Real-ESRGAN Anime 6B, ten sam plik modelu). Kolor na arkuszu mecha
`5bf36a6606bd6e0f…` jest identyczny z `tools/srwz_realesrgan.py`. Różnice:

- wynik x4 bez rozciągania do 3840 px (opcja `--szerokosc 3840` je przywraca);
- **alfę powiększa ten sam model**, a nie Lanczos. Alfa w grze jest przeważnie zero-jedynkowa, więc Lanczos
  zostawiał na konturach schodki i wychodził ponad 128 (pełne krycie w PS2). Wynik jest ograniczony do
  zakresu z sąsiedztwa 3x3 oryginału, więc model zmienia alfę tylko przy krawędziach.
- Wersja zaakceptowana przez właściciela zawiera **poprawiony D**, dodatkowo
  upscalujący krawędzie rysunku na łączeniach obrazów z przezroczystym tłem.
  To część jedynej zaakceptowanej ścieżki `hd/`, nie osobny alternatywny wariant.

Kolor i alfa idą w jednym przebiegu 512x512, gdy mieści się między nimi odstęp 16 px. Bez odstępu biały kontur
barwił ostatni rząd koloru. Kategorie z v1.0 to 7615 przebiegów, nowe z v1.2 dalsze 3215.

Sprawdzone i odrzucone: rozlewanie koloru pod przezroczystość (psuje czarny obrys) oraz rozmycie z progiem
(zjada cienkie kosmyki).
