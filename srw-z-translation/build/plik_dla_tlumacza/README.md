# SRW Z — pakiet dla tłumacza (japoński → polski), wersja 2

To jest cały tekst fabularny i cały tekst nazw tej gry, w jednej paczce w formacie
identycznym z pakietem do SRW Y i SRW OE. Tłumaczy się **tekst w plikach `.md`**,
wpisując polski po znaczniku `PL:`. Nie trzeba znać JSON-ów ani żadnych narzędzi.

## 0. W skrócie

1. Rozpakowujesz **`sceny.zip`** — fabuła: **204 scen**, **99199 linii**
   dialogu i narracji, w kolejności plików gry. Do wpisania: **66356 linii `PL:`**.
2. Rozpakowujesz **`widoki.zip`** — nazwy, biosy, cytaty bitewne, roboty, bronie,
   umiejętności, przedmioty, interfejs, synopsy, nazwy map.
   Do wpisania: **28093 linii `PL:`** (razem w całym pakiecie
   **94449**).
3. Pod każdym japońskim tekstem jest linia `EN:` (SRW Z to japońska wersja oryginalna,
   nie ma angielskiego w grze) i `PL:` — **polski wpisujesz po `PL:`**.
4. Odsyłasz pliki **tak jak są** (może być zip). Nie zmieniasz nazw plików, numerów
   ani linii japońskich.

## 1. Jak wygląda jeden element

```text
14. [Dialog - ヘンケン] 「ん…？」
   limit: do 270 znaków
   EN: (brak wersji angielskiej w grze)
   PL:
```

- Pierwsza linia: numer, kto mówi (`[Dialog - imię]`, `[Narracja - imię]`…)
  i tekst japoński. Jeśli japoński ma kilka linii, kolejne linie są **wcięte trzema
  spacjami**.
- `limit:` — ile polskich znaków mieści się w grze (patrz punkt 3). Jedna liczba.
- `tokeny:` — kody gry, które zostają nietknięte.
- `EN:` — SRW Z to japońska wersja oryginalna; w grze nie ma angielskiego.
- `PL:` — tu wpisujesz polski, w tej samej linii co znacznik.

## 2. Zasady

1. **Piszesz tylko po `PL:`.** Linia japońska nad `PL:` jest nienaruszalna — po niej
   narzędzia znajdują miejsce w grze.
2. **Nie zmieniasz numerów ani kolejności elementów** (`1.`, `2.`, `3.`).
3. **Cały tekst jednej kwestii wpisujesz w jednej linii po `PL:`** — nie łamiesz linii
   i nie liczysz, gdzie wypada przejście do następnej. Łamaniem i wcięciami zajmują się
   narzędzia. Liczysz tylko znaki: `limit:` podaje, ile ich wolno.
   **Wyjątek — pliki `widoki`:** tam, gdzie ekran gry nie zawija tekstu sam (np. opisy
   umiejętności w ekranie Database), łamiesz linie **tak samo jak w japońskim**:
   tyle samo linii, a przejście w tym samym miejscu zdania.
4. **Nie tłumaczysz tokenów gry** — zostają dokładnie takie, jakie są: `$n`, `$c`,
   `$F`, `$l`, `％`, `＃`, `{0}`, `《…》`. Wiersz `tokeny: zachowaj dokładnie: [...]`
   pod elementem wylicza je wszystkie. `$n` to imię bohatera wpisywane przez grę,
   `$c` — jego skrócona forma, `$F` — pełne imię i nazwisko.
5. **Jedna nazwa — jedna pisownia** w całym pakiecie. Imiona i nazwy ustalasz w plikach
   `00_postacie.md` i tam ich potem używasz w dialogach.
6. Tekst japoński pokazujemy **bez znaków, których nie widać**: bez wcięć, bez pustych
   linii, bez znaczników formatowania. To, jak tekst jest ustawiony na ekranie,
   odtwarzają narzędzia — Ty piszesz sam tekst.

## 3. Limity — jedna liczba, którą można policzyć

`limit:` podaje **liczbę polskich znaków, jaka mieści się w grze**. Liczy się każda
litera i każdy znak interpunkcji; polska litera (`ą`, `ł`, `ż`) to jeden znak, znak
japoński — dwa.

- **Dialogi i narracja (`sceny.zip`): `do 270 znaków`.** Tyle mieści się w oknie
  dialogowym: ma ono trzy linie, każda do 90 znaków polskich (zapas na różnicę między
  japońskimi a polskimi znakami). To jeden budżet na całą kwestię.
- **Nazwy i tabele (`widoki.zip`): `do N znaków`.** `N` to długość najdłuższego tekstu,
  jaki gra wyświetla w tym samym polu.

## 4. Polskie znaki i interpunkcja

`ą ć ę ł ń ó ś ź ż Ą Ć Ę Ł Ń Ó Ś Ź Ż` działają — polska czcionka w grze została
zaprojektowana z tymi znakami. Poza nimi nie używaj innych znaków spoza zwykłego ASCII
i japońskiej interpunkcji, którą widzisz w tekście japońskim (`…`, `―`, `‘ ’ “ ”`, `♪`,
`×`). Zamiast myślnika `—` pisz `-`.

## 5. Pliki w pakiecie

| Plik | Treść |
|------|-------|
| `README.md` | Te instrukcje |
| `sceny.zip` | Fabula: dialogi i narracja z `stage.bin` |
| `widoki.zip` | Nazwy, biosy, cytaty, roboty, bronie, umiejętności, przedmioty, interfejs, synopsy, nazwy map |
| `spis-scen.md` | Spis wszystkich scen (w `sceny.zip`) |

## 6. Pliki źródłowe

Tekst pochodzi z plików gry:
- `stage.bin` — scenariusz główny (205 odcineków, dialogi i narracja)
- `srvc.bin` — dialog bitwy (cytaty bitewne)
- `compdata.bn` — nazwy, biosy, teksty interfejsu, opisy jednostków i broni
- `HSFC.BIN` — synopsy etapów
- `mapname.bin` — nazwy map

## 7. Mechanizm patchowania (po zakończeniu tłumaczenia)

Po wypełnieniu wszystkich `PL:` zwróć pliki MD z `sceny.zip` (nie musisz zmieniać
niczego innego). Mechanizm patchowania składa się z dwóch skryptów w repozytorium:

**a) Patch dialogów (`stage.bin`)**

    Python3 tools/apply_pl_translation.py --md-dir <folder_z_md> --iso <moje.iso>

Skrypt:
1. Czyta pliki MD, parsuje linie `PL:`
2. Łączy każdy PL wpis z oryginalnym wierszem w `stage.bin` (przez pasujący tekst japoński)
3. Tworzy JSON w formacie przyjmowanym przez `apply_script.py`
4. Uruchamia `apply_script.py`, który wstrzykuje tłumaczenia do ISO w miejscu
5. Uruchamia `verify_pointers.py` do weryfikacji struktury

**b) Patch nazw/opisów/UI (`compdata.bn`)**

Nazwy, opisy jednostków, broni i teksty UI wymagają osobnego narzędzia
(`apply_pool.py` od vendora). To narzędzie nie zostało jeszcze wplecione do batch-a
— będzie dołączone w kolejnej wersji pakietu.

**c) Samodzielny bat (dialogi)**

W katalogu `kit/` znajduje się `PATCH_PL.bat`, który uruchamia cały proces
dialogów w jednym kroku:
1. Wskazujesz folder z plikami MD
2. Wskazujesz swoje ISO
3. Bat tworzy JSON, patchuje ISO i zweryfikowuje wskaźniki

**Uwaga:** Zrób backup ISO przed patchowaniem. Always test the patched ISO in PCSX2.

## 8. Wersja

Wersja 2: pełny pakiet z wszystkimi tekstami z plików gry, z kontekstem
scen (uczestnicy), pełną złożonością widoków i mechanizmem patchowania.
