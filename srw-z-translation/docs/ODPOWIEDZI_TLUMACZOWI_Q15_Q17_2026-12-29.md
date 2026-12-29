# Odpowiedzi dla Tłumacza — Q15, Q16, Q17 (pakiet v19, 2026-12-29)

> Tekst do przekazania tłumaczowi. Opis liczb i źródeł: `LIMITY_Z.md` §23
> (Q15–Q17) i §24 (pełne nazwy mechów). Paczka: **v19**, sceny i widoki bez
> zmian w numeracji elementów — wypełnione wcześniej pola `PL:` zostają ważne.

## Q15 — ile znaków naprawdę mieści nazwa

**Limitu nie wyznacza długość japońskiej nazwy, tylko pole, w którym gra
rysuje nazwę.** Dlatego limity są różne i nie ma jednej liczby dla wszystkich
nazw. W v19 wygląda to tak:

| gdzie nazwa jest rysowana | limit | przykłady |
|---|---|---|
| komenda ducha (kolumna spiritów, koszt SP przy ~91 px) | **7 znaków** | 愛 → „Miłość” (6) ✔, 集中 → „Skupienie” (8) ✘ → „Skupin.” (7) |
| nazwa umiejętności w siatce wyszukiwania | **10 znaków** | カウンター → „Kontra” (6), „Kontratak” (9) |
| krótka nazwa JP (2–6 B) | 7 (dolna granica pola) | 底力 → „Zapał” (5) |
| dłuższa nazwa JP (7–10 B) | tyle, ile ma JP (7–10) | 援護攻撃 (8) → „Wsp.atak” (8) |
| dłuższa niż 10 | 10 | — |

**Czy wystarczy 10–14 znaków?** Dla **nazw spiritów i umiejętności — nie.**
Kolumna komend ducha ma 7 znaków, siatka wyszukiwania umiejętności 10, więc
„Wsparcie ataku” (14) się nie zmieści: na ekranie wejdzie na koszt SP albo na
sąsiednią kolumnę. Zamiast skracać do „Wsp.atk.” proponujemy „Wsp.atak” (8)
albo „Wsparcie” (8) — oba się mieszczą.

Jeśli konkretna nazwa umiejętności w grze pojawia się tylko w szerszej siatce
i 7 znaków to dla niej za mało — napisz, które elementy; podniesiemy im limit
punktowo do 10.

**Nazwy robotów — to zmieniło się w v19: pełne nazwy.** Slot japoński w pliku
gry nie jest już limitem (pulę nazw przepakowujemy po naszej stronie), więc
wszystkie 336 nazw w `03_roboty.md` mają teraz:

```
limit: do 23 znaków (pełna nazwa; zapis przepakujemy po naszej stronie)
```

„Hyaku Shiki” (11), „Walker Galliar” (14), „Zambot 3” — wchodzą, skróty typu
„H.Shiki” niepotrzebne. **23 znaki to granica ekranu**: najszersza nazwa
japońska w tej grze zajmuje 30 kolumn (15 znaków po 2 kolumny), a polska litera
to 1 kolumna — więc 23 znaki są węższe niż to, co gra już rysuje; w wydaniu
angielskim (ta sama gra) nazwy jednostek mają do 23 znaków. To nadal hipoteza
do potwierdzenia w PCSX2, więc prosimy nie przekraczać 23.

**Krótkie pola w `05_umiejetnosci.md`:** nazwy (pary `[Umiejętność]` +
`[Opis umiejętności]`) mają limit pola, jak wyżej. Etykiety efektów
(np. `敵フェイズ回避率＋２０％`) zostają przy budżecie „długość oryginału JP
w bajtach” i to jest w porządku: znak japoński zajmuje 2 kolumny ekranu,
polski 1, więc taki budżet odpowiada dokładnie szerokości, jaką zajmuje
oryginał.

## Q16 — `＜小改造ゲージ明＞`, `＜小武器改造ゲージ明＞`

**To widoczny tekst, nie ikona.** Gra rysuje te znaki normalnie na ekranie —
nawiasy pełnoszerokie `＜…＞` nie są żadnym znacznikiem. Znacznikiem ikony jest
**wyłącznie ASCII `<>` z liczbą**: `<28>`, `<-5>` — i tylko takie wpisy
pojawiają się w linii `tokeny:`.

Wniosek: te dwa napisy tłumaczymy tak samo jak pozostałe `＜…＞`, zachowując
oba nawiasy — np. `＜設定画面へ＞` → `＜Do ekranu ustawień＞`,
`＜小改造ゲージ明＞` → `＜jasny wskaźnik ulepszeń＞`. Jeśli zostaną po
japońsku, gracz zobaczy japoński fragment w zdaniu.

Gdzie dokładnie: `05_umiejetnosci.md` el. 233, 234 oraz `08_interfejs.md`
el. 136–139 — `＜小改造ゲージ明＞` / `＜小武器改造ゲージ明＞` występuje
w drugiej linii opisu.

To był nasz błąd w v17: `＜…＞` było wpisywane do `tokeny:` (czyli kazaliśmy
zostawić japoński tekst). W v18/v19 `＜…＞` **nie jest już** znacznikiem,
a importer sprawdza tylko, że liczba `＜` i `＞` jest taka sama jak w JP.

## Q17 — puste `PL:`

**Tak: puste `PL:` znaczy „bez zmian”.** Importer zbiera wyłącznie wiersze
z niepustym `PL:` (`PL:` ze spacją też jest puste), więc tekst japoński
zostaje w grze nietknięty. Nic nie trzeba dopisywać — zostawiasz `PL:` puste.

Co to za elementy i co z nimi:

| element | co to jest | decyzja |
|---|---|---|
| `05`: 305 | tabela kana dla ekranu wpisywania imienia (alfabet, nie proza) | zostaw puste |
| `05`: 681–684 | pełne ciągi paska spiritów (16 komórek, 1 spiryt = 1 komórka 24 px) | zostaw puste — w `limit:` jest teraz „nie dotyczy … zostaw puste” |
| `05`: 685–688 | te same ciągi rozdzielone przez builder na „nazwę” i „opis” | zostaw puste |
| `05`: 689 | separator `ーーーーーーーー` | zostaw puste |
| `08`: 347, 348, 395 | komunikaty deweloperskie (m.in. „戦闘準備にNULLロボット設定はやばいっしょ”) | zostaw puste (tłumaczenie nie psuje, ale nic nie daje) |

Pasek spiritów dostanie osobny mechanizm: dwuliterowe kody, 2 × 12 px = jedna
komórka 24 px.

## Co jeszcze warto wiedzieć z v18/v19

- `tokeny:` jest teraz w **każdym** elemencie, który ma znaczniki — przybyło
  m.in. `％` w 96 opisach umiejętności oraz ikony `<0>`, `<27>`, `<28>`
  w biosach, cytatach, przedmiotach i tekstach UI. Wpisane tam tokeny muszą
  zostać dokładnie takie same.
- Puste `PL:` nie liczy się jako brak pracy — tak zostawiasz elementy, których
  nie tłumaczymy.
- Numeracja elementów i liczba pól `PL:` bez zmian: 68 220 (sceny) +
  29 546 (widoki) = **97 766**.

Paczka: `SRWZ/plik_dla_tlumacza_v19.zip`, 3 549 497 B, SHA-256
`71ba96950598ecf8f3f5867203f66198a0474ef451f194285c0fdb20f68801da`
(https://drive.google.com/file/d/1xZY1fHO-rrLHCr_wfFMrdfWq1qyB1KmW/view?usp=drivesdk).
Wersje v17 i v18 są nieaktualne.
