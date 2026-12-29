# Odpowiedzi dla Tłumacza — Q18, Q19, Q20 (pakiet v23, 2026-12-29)

> Liczby i źródła: `LIMITY_Z.md` §28. Paczka: **v23**
> (`plik_dla_tlumacza_v23.zip`, 3 552 456 B, md5 `31d137890f875f11ada6899a34fc3517`,
> Drive id `16lHSXtBx7Mgu4IPMY4g0UMm3Z7Uab9iE`). Wcześniejsze odpowiedzi: Q15–Q17 (v22).

## Najważniejsze: nazwy broni, części i map są teraz pełne

Ta sama zasada, co przy nazwach robotów w v19: **slot japoński w pliku gry
nie jest limitem**. Zapis przepakowujemy po naszej stronie, więc piszesz
pełną nazwę, a nie skrót. Liczba znaków stoi w linii `limit:` przy
elemencie — jest jedna dla całej grupy i nie zależy od długości napisu JP.

| co | ile znaków | gdzie w paczce |
|---|---|---|
| **nazwa broni** | **20** | `04_bronie.md` — `limit: do 20 znaków (pełna nazwa broni…)` |
| **nazwa części** | **12** | `07_przedmioty.md` — `limit: do 12 znaków (nazwa części…)` |
| **nazwa mapy** | **24** | `11_nazwy_map.md` — `limit: do 24 znaków (nazwa mapy…)` |
| nazwa robota | 23 | `03_roboty.md` (bez zmian) |
| komenda ducha | 7 | `06_spirity.md` |
| umiejętność pilota | 10 | `05`, `06` |

Jeśli japońska nazwa jest **szersza niż ta liczba**, w `limit:` stoi jej
własna długość w bajtach (np. `do 63 znaków (długość oryginału JP
w bajtach)`) — wtedy trzymasz się tej większej liczby. Nic nie straciło
miejsca, które miało wcześniej.

## Q18 — bronie i mapy: przepakowanie i ile realnie mieści ekran

**Tak, bronie i mapy można przepakować tak samo jak roboty w v19.**
Nazwy broni nie mają osobnej tabeli: siedzą w tej samej puli napisów
COMPDATA co nazwy mechów (3 435 wpisów, 9 483 wskaźniki), więc przepakowuje
je to samo narzędzie. Nazwy map mają własny plik `MAP/MAPNAME.BIN`
(rekord 256 B na mapę) — tam miejsca jest tyle, że przepakowanie nie jest
w ogóle potrzebne.

**Ile mieści ekran** — odczytane z danych gry, nie z sufitu: sama gra
wyświetla w kolumnie broni japońskie nazwy **krótkie do 16 znaków pełnej
szerokości** (`フル・ウェポン・コンビネーション`,
`シザーズ・ビームキャノン（連射）`), czyli kolumna ma co najmniej 16
komórek pełnej szerokości = **32 kolumny połówkowe**. Panel szczegółów
pokazuje nazwy **długie do 32 znaków JP**. Dlatego limit nazwy broni to
**20 znaków**: „Moonlight Butterfly” (18) się mieści, „Lód” też.

**Błąd z dwuznakowymi limitami jest naprawiony.** Bronie 2849 `剣` i 3033
`爪` miały limit **2 znaków**, bo limitem była długość napisu JP w bajtach
(2 B) — czyli w praktyce zakaz polskiej nazwy. Teraz oba mają 20.

**Czy zapas wystarczy:** przepakowana pula ma 8 848 B wolnego; najgorszy
przypadek to roboty 3 201 + bronie 2 635 + części 2 856 = **8 692 B**.
Mapy nie zużywają nic (własny plik). Gdyby trzeba było podnieść któryś
limit, suma musi się zmieścić w 8 848 B — powiedz, a przeliczę.

## Q19 — części i „etykiety pilotów 195–844”

**Tak, to nazwy widoczne w grze** — ale nie wszystkie są częściami.
Grupa `[Przedmiot]` w `07_przedmioty.md` (1 189 elementów) to:

* **847 prawdziwych części** (np. `ブースター`, `ハロ`),
* **318 nazw pilotów** — dokładnie te same napisy, co w `00_postacie.md`
  (numery 203–882, np. `サヤカ`, `レコアＥ`),
* **24 warianty z końcówką `Ｓテキ`** (`コウジＳテキ`, `アデットＳテキ`,
  numery 199–632).

Wszystkie trzy rodzaje to nazwy rysowane na ekranie (lista części, listy
pilotów, ekran statusu), więc wszystkie dostają ten sam limit nazwy
(**12 znaków**). Nagłówek pliku mówi to wprost. Jeśli wolisz, żeby etykiety
pilotów miały inną liczbę niż części — powiedz, rozdzielę je na dwie grupy.

**Przepakowanie:** te napisy są w tej samej puli COMPDATA, więc obowiązuje
ten sam mechanizm i ten sam zapas, co w Q18.

## Q20 — połówki zdań w `05_umiejetnosci.md` mają z powrotem stary limit

Miałeś rację: to **nie są nazwy**. 51 elementów (Twoje 46 plus **69, 237,
239, 241, 243**, których nie wypisałeś) to pierwsze połówki zdań opisu:

```
5.   JP: 自機のＥＮを全回復                          → do 18 znaków
121. JP: パイロットの精神状態を数値化したもので、…   → do 56 znaków
```

Stary test patrzył na **kształt** elementu (`[Umiejętność]`, potem
`[Opis umiejętności]` i zgodna linia `umiejętność:`), a nie na to, czy tekst
jest nazwą. Teraz nazwą jest wyłącznie element, którego tekst jest
**prawdziwą nazwą umiejętności z tabeli gry** (36 nazw: 底力, カウンター,
援護攻撃…). Wszystkie 51 elementów ma z powrotem budżet bajtowy —
**od 16 do 56 znaków**, dokładnie jak w v17. Żaden prawdziwy element
z nazwą umiejętności nie stracił swojego limitu 10.

## Co się zmieniło w paczce v23 (bez zmiany liczby pól)

* `04_bronie.md`: 3 434 elementy, wszystkie z limitem nazwy (2 625 dostało
  nową, większą liczbę; reszta to długie nazwy JP z własnym budżetem).
* `07_przedmioty.md`: 1 189 elementów `[Przedmiot]` (855 nowych liczb);
  opisy części bez zmian.
* `11_nazwy_map.md`: 53 nazwy, limit 24 (52 nowe liczby, jedna dłuższa
  nazwa JP zachowuje bajty).
* `05_umiejetnosci.md`: 51 elementów wraca do budżetu bajtowego,
  884 elementy, numeracja bez zmian.
* `06_spirity.md`, `03_roboty.md`, `sceny.zip`: bez zmian. Liczba pól
  `PL:` bez zmian: 68 220 (sceny) + 29 565 (widoki) = **97 785**.

To pomiary na danych gry (najdłuższe napisy, które gra sama rysuje w tych
polach) i testy narzędziowe — nie test w PCSX2. Jeśli w grze okaże się, że
któreś pole ucina wcześniej, napisz przy którym elemencie, a poprawię
liczbę i przeliczę zapas puli.
