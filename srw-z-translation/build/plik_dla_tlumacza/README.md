# SRW Z — pakiet dla tłumacza (japoński → polski), wersja 3

To jest cały tekst fabularny i cały tekst nazw tej gry, w jednej paczce w formacie
identycznym z pakietem do SRW Y i SRW OE. Tłumaczy się **tekst w plikach `.md`**,
wpisując polski po znaczniku `PL:`. Nie trzeba znać JSON-ów ani żadnych narzędzi.

## 0. W skrócie

1. Rozpakowujesz **`sceny.zip`** — fabuła: **204 scen**, **99199 linii**
   dialogu i narracji, w kolejności plików gry. Do wpisania: **66356 linii `PL:`**.
2. Rozpakowujesz **`widoki.zip`** — nazwy, biosy, cytaty bitewne, roboty, bronie,
   umiejętności, spirity, przedmioty, interfejs, encyklopedia, synopsy, nazwy map.
   Do wpisania: **28972 linii `PL:`** (razem w całym pakiecie
   **95328**).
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

## 3. Limity

`limit:` podaje **liczbę polskich znaków, jaka mieści się w grze**.

- **Dialogi i narracja (`sceny.zip`): `do 270 znaków`.**
- **Nazwy i tabele (`widoki.zip`): `do N znaków`.** `N` to długość najdłuższego tekstu.
- **Roboty i encyklopedia:** bez zmierzonego limitu — tłumaczysz pełny opis.

## 4. Polskie znaki

`ą ć ę ł ń ó ś ź ż Ą Ć Ę Ł Ń Ó Ś Ź Ż` działają. Poza nimi nie używaj innych znaków
spoza zwykłego ASCII i japońskiej interpunkcji. Zamiast myślnika `—` pisz `-`.

## 5. Pliki w pakiecie

| Plik | Treść |
|------|-------|
| `README.md` | Te instrukcje |
| `sceny.zip` | Fabula: dialogi i narracja z `stage.bin` |
| `widoki.zip` | 12 plików: postacie, biosy, cytaty, roboty, bronie, umiejętności, spirity, przedmioty, interfejs, encyklopedia, synopsy, nazwy map |
| `spis-scen.md` | Spis wszystkich scen (w `sceny.zip`) |

## 6. Mechanizm patchowania

Po wypełnieniu wszystkich `PL:` zwróć pliki MD z `sceny.zip`. Patch składa się z
dwóch skryptów w repozytorium:

**a) Dialogi (`stage.bin`)**

    python3 tools/apply_pl_translation.py --md-dir <folder_z_md> --iso <moje.iso>

**b) Nazwy/opisy/UI (`compdata.bn` + ELF)**

    python3 tools/apply_pool.py <iso> --from names.json --write

**c) Samodzielny bat**

W katalogu `kit/` jest `PATCH_PL.bat` — uruchamia cały proces dialogów.
Wskazujesz tylko folder z plikami MD i swoje ISO.

## 7. Pliki źródłowe

- `stage.bin` — scenariusz główny (205 odcineków, dialogi i narracja)
- `srvc.bin` — dialog bitwy (cytaty bitewne)
- `compdata.bn` — nazwy, biosy, teksty interfejsu, opisy jednostek i broni
- `HSFC.BIN` — synopsy etapów
- `mapname.bin` — nazwy map
- `SLPS_258.87` — boot ELF: umiejętności, spirity, teksty UI
- `MtVZknKW.bin` / `MtVZknPt.bin` / `MtVZknRt.bin` — encyklopedia (zukan)

## 8. Wersja

Wersja 3: pełny pakiet z wszystkimi tekstami z plików gry.
