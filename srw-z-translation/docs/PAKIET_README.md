# SRW Z — pakiet dla tłumacza (japoński → polski), wersja {WERSJA}

Pełny tekst gry w jednej paczce **razem z tym, co jest już po polsku** (zwrotka {ZWROTKA} z poprawkami).
Pracuj na tych plikach, a nie na starszej paczce. Tłumaczy się tekst w plikach `.md`, wpisując polski po `PL:`.

## 0. W skrócie

1. **`sceny.zip`** — fabuła, 204 sceny w kolejności rozgrywki (legenda tras w `spis-scen.md`).
   Pól `PL:` jest {SCENY}, **pustych zostało {SCENY_PUSTE}**.
2. **`widoki.zip`** — {PLIKI} plików z nazwami, opisami, cytatami, interfejsem i encyklopedią.
   Pól `PL:` jest {WIDOKI}, **pustych zostało {WIDOKI_PUSTE}**.
3. Tłumaczysz **puste** pola. Wyjątek: 8 w `05` (układ kana i ciągi ikon) i 3 w `08` (komunikaty testowe) zostają puste.
   Wypełnione zostaw; popraw je tylko wtedy, gdy znajdziesz błąd.
4. **Kolejność pracy:** dokończ `09-sciezka-a-odc-33-40.md`, potem pliki `10`-`13` w scenach, potem `14_brakujace.md` w widokach.
5. Odsyłasz pliki tak jak są (może być zip). Nie zmieniasz nazw plików, numerów, kolejności ani linii `JP:`.
   Możesz odesłać tylko zmienione pliki; resztę import bierze z obecnego tłumaczenia.

### Co jest nowe w tej wersji

- `12_uzupelnienia.md` — interfejs, frakcje, oddziały, miejsca i cele misji, których brakowało w paczce. Już po polsku; przejrzyj, czy pasują do Twojego słownika.
- `13_okrzyki_bitewne.md` — wspólne okrzyki bitewne. Też już po polsku, do przejrzenia.
- `14_brakujace.md` — napisy, których **nie było w żadnej wcześniejszej paczce**: rzadkie kwestie bitewne, dłuższe
  wersje biogramów, streszczenia odcinków, hasła, cele i podpisy z późniejszych misji. Do przetłumaczenia.
- Etykieta `[Skrót]` w `12` to krótsza wersja napisu użyta tam, gdzie gra ma ciasne pole. Nie wydłużaj jej ponad `limit:`.
- Kilka dialogów w plikach `07` i `08` skrócono, bo nie mieściły się w oknie gry.

## 1. Jak wygląda jeden element

```text
14. [Dialog]
   mówi: ヘンケン
   limit: do 61 znaków
   JP: 「ん…？」
   PL:
```

Liczba przy `limit:` jest **inna dla każdego elementu** — to zmierzony budżet
miejsca tego konkretnego tekstu w grze (pkt 3). Przykład wyżej jest ilustracyjny.

- Linie nad `limit:` (`mówi:`, `blok:`, `seria:`, `właściciel:`, `mechy:`, `część:`
  itd.) — **tylko do czytania, nie tłumacz**: mówią, kogo lub czego dotyczy
  element. Na górze każdego pliku jest o tym jedna uwaga — celowo nie
  powtarzamy jej przy każdym elemencie. Nazwisk mówców w scenach nie
  tłumaczysz; ich pisownię ustalasz raz w `00_postacie.md`.
- `JP:` — **dokładnie ten tekst tłumaczysz**, nic więcej i nic z linii
  kontekstowych. Jeśli tekst ma kilka linii, kolejne linie są **wcięte
  trzema spacjami** pod `JP:`.
- Nawiasów `「」` / `（…）` po `PL:` **nie wpisuj** — dopisuje je narzędzie
  przy zapisie (limit przy kwestii już uwzględnia je w koszcie). Jeśli je
  mimo to wpiszesz, narzędzie zdejmie je i dopisze raz — nic się nie podwoi.
  **Wyjątek: menu wyboru** — tam zachowujesz trzy pary `「」` (zasada 3
  w pkt 2).
- `limit:` — ile polskich znaków mieści się w grze (patrz punkt 3). Jedna liczba.
- `tokeny:` — kody gry, które zostają nietknięte (m.in. znaczniki ikon
  w postaci `<>` z liczbą, np. `<28>`).
- `PL:` — tu wpisujesz polski, w tej samej linii co znacznik. **Puste `PL:`
  znaczy „bez zmian”** — tekst japoński zostaje w grze i nic nie jest
  zapisywane. Tak zostawiasz elementy, których nie tłumaczymy (np. ciągi
  ikon, znaki testowe, układ kana).
- Nawiasy pełnoszerokie `＜…＞` w `JP:` **są widocznym tekstem** — to nie ikona
  ani znacznik gry. Tłumaczysz tekst w środku, a oba nawiasy `＜` `＞`
  zostawiasz (narzędzie sprawdza, że jest ich tyle samo co w japońskim).
  Przykład: `JP: ＜設定画面へ＞` → `PL: ＜Do ekranu ustawień＞`. Znacznikiem
  ikony jest **wyłącznie** ASCII `<>` z liczbą (`<28>`, `<-5>`) — tego nie ruszasz.

## 2. Zasady

1. **Piszesz tylko po `PL:`.** Blok `JP:` nad `PL:` jest nienaruszalny — po nim
   narzędzia znajdują miejsce w grze.
2. **Nie zmieniasz numerów ani kolejności elementów** (`1.`, `2.`, `3.`).
3. **Cały tekst jednej kwestii wpisujesz w jednej linii po `PL:`** — nie łamiesz linii
   i nie liczysz, gdzie wypada przejście do następnej. Łamaniem i wcięciami zajmują się
   narzędzia. Liczysz tylko znaki: `limit:` podaje, ile ich wolno.
   **Wyjątek — menu wyboru:** jeśli `JP:` ma kilka linii, a każda jest w `「」`
   (np. `「…選択」` + `「１．…」` + `「２．…」`), wpisz po `PL:` **wszystkie
   pary `「」` w tej samej kolejności i w jednej linii**, np.:
   `PL: 「Wybór Denzila」「1. Ucieczka z kolonii」「2. Odzyskanie Gundamów」`.
   Importer rozdzieli pary z powrotem na osobne linie — opcje nie mogą się
   zlać ani zostać rozcięte. Limit takiego elementu mówi, że każda linia ma
   mieć najwyżej 34 kolumny (pary `「」` też się w niej mieszczą).
   **Wyjątek — pliki `widoki`:** tam, gdzie ekran gry nie zawija tekstu sam (np. opisy
   umiejętności w ekranie Database), łamiesz linie **tak samo jak w japońskim**:
   tyle samo linii, a przejście w tym samym miejscu zdania.
4. **Nie tłumaczysz tokenów gry** — zostają dokładnie takie, jakie są: `$n`, `$c`,
   `$F`, `$l`, `％`, `＃`, `{0}`, `《…》`. Wiersz `tokeny: zachowaj dokładnie: [...]`
   pod elementem wylicza je wszystkie. `$n`/`$f` to imię bohatera wpisywane
   przez grę (7 kolumn po rozwinięciu), `$F` — pełne imię i nazwisko (14 kolumn),
   `$l` — 6 kolumn, a `$c` to **nazwa drużyny wpisana przez gracza** (długość
   nieograniczona — przy `$c` zostaw w tekście wyraźny zapas).
5. **Jedna nazwa — jedna pisownia** w całym pakiecie. Imiona i nazwy ustalasz w plikach
   `00_postacie.md` i tam ich potem używasz w dialogach.
6. Tekst japoński pokazujemy **bez znaków, których nie widać**: bez wcięć, bez pustych
   linii, bez znaczników formatowania. To, jak tekst jest ustawiony na ekranie,
   odtwarzają narzędzia — Ty piszesz sam tekst. (Nawiasy `「」` i `（…）`
   dopisuje narzędzie — nie wpisuj ich po `PL:`; wyjątek to menu wyboru
   z zasady 3.)

7. **Powtórzenie tylko przy tym samym mówcy.** Jeśli `JP:` jest identyczne,
   ale linia `mówi:` wskazuje inną osobę, każdy element ma własne `PL:` —
   nawet gdy japoński napis jest taki sam. Nie dziedzicz tłumaczenia po
   samym JP: np. `「ワン！」` może być szczekaniem psa u jednego mówcy
   i „One!” Kappeia u drugiego.

8. **Nazwy mają jedną, zmierzoną liczbę znaków — przeczytaj ją z `limit:`.**
   Liczba jest **taka sama dla całej grupy** i nie zależy od długości nazwy
   japońskiej:
   - **komendy ducha** (愛, 集中, 熱血, ひらめき…) — **7 znaków** (kolumna
     z kosztem SP, 91 px),
   - **umiejętności pilota** (底力, 援護攻撃, カウンター…) — **10 znaków**
     (siatka wyszukiwania umiejętności),
   - **nazwy robotów** — **23 znaki** (pełna nazwa; zapis przepakujemy po
     naszej stronie, patrz `03_roboty.md`),
   - **nazwy broni** — **20 znaków** (`04_bronie.md`; pełna nazwa, nie skrót),
   - **nazwy części** — **12 znaków** (`07_przedmioty.md`; wąski wiersz listy),
   - **nazwy map** — **24 znaki** (`11_nazwy_map.md`; własny rekord 256 B).

   Gdy japońska nazwa jest **szersza** niż ta liczba, w `limit:` stoi jej
   własna długość w bajtach (zawsze większa) — wtedy trzymaj się tej liczby.

   W linii `limit:` podajemy też, o które pole chodzi, np.
   `do 7 znaków (komenda ducha — kolumna z kosztem SP)`. **Nie licz nic
   sam** — jeśli `limit:` mówi 7, wpisujesz najwyżej 7 znaków.

## 3. Limity

`limit:` podaje **liczbę polskich znaków, jaka mieści się w grze w miejscu tego
tekstu**. Limity są zmierzone na plikach gry (dokumentacja projektu
`docs/LIMITY_Z.md`); nie ma jednej liczby dla wszystkich kwestii.

- **Dialogi i narracja (`sceny.zip`):** okno gry to **3 linie × 34 kolumny**.
  Limit przy kwestii to wyłącznie budżet wyświetlania: ile polskich znaków
  mieści okno po odjęciu nawiasów (dopisywanych przez narzędzie)
  i rozwinięć tokenów (`$n` zajmuje 7 kolumn,
  `$F` 14, choć widać 2 znaki) — typowo **98 znaków**, mniej przy tokenach.
  Długość tekstu **nie jest** ograniczona długością japońskiego oryginału,
  ogranicza Cię tylko okno ekranu. Jeśli Twój
  tekst nie mieści się w oknie (po zawinięciu wychodzi więcej niż 3 linie),
  **skróć sensownie** — narzędzie odrzuci taki tekst przed zapisem
  i powie dlaczego. **Menu wyboru** (kilka linii `JP:`, każda w `「」`) ma
  limit specjalny: trzy pary `「」` po `PL:`, każda para = jedna linia
  w grze; wiążący jest limit 34 kolumn na linię, nie łączne 98 znaków.
- **Cytaty bitewne (`02_cytaty_bitewne.md`, `13_okrzyki_bitewne.md`, `[Kwestia bitewna]` w `14`):**
  okno mieści **3 linie po 42 znaki**. Limit bajtowy z dawnych wersji już nie obowiązuje: patcher przelicza
  przesunięcia, więc polski tekst może być dłuższy od japońskiego. `limit:` przy cytatach w `02` traktuj jako
  wskazówkę. Znak `\n` wymusza koniec linii; bez niego tekst łamie narzędzie.
- **Nazwy, opisy, UI, roboty, bronie, synopsy, mapy (`widoki.zip`):** limit to
  albo **zmierzone pole na ekranie** (nazwy), albo długość oryginału
  japońskiego w bajtach (polski znak = 1 bajt). Trzymanie się liczby zawsze
  się mieści; gdy polski tekst jest dłuższy niż jego miejsce w pliku gry,
  przepakowanie/relokację robimy po swojej stronie — nie przekraczaj limitu
  bez konsultacji.
- **Zmienione pola na ekranie** (pomiary z tej samej wersji gry, opis
  i źródła: `docs/LIMITY_Z.md` §23). Polski znak = 1 kolumna, bo czcionka
  projektu jest w połowie szerokości (12 px):

  | pole | pojemność | czego dotyczy |
  |---|---|---|
  | kolumna komend ducha (koszt SP rysowany przy 91 px) | **7 znaków** | komendy ducha w `06_spirity.md` |
  | siatka wyszukiwania umiejętności (cztery kolumny) | **10 znaków** | umiejętności pilota w `06` i nazwy w `05` |
  | kolumna umiejętności w okienku awansu (147 px) | 12 znaków | — |
  | panel pomocy / opisy w `05`, `07`, `08`, `09` | **42 znaki w linii**, maks. 4 linie | opisy |
  | komórka paska spiritów (jedna na spirita) | **2 znaki** | ciągi paska spiritów (zostaw puste) |
  | nazwa robota (`03_roboty.md`) | **do 23 znaków** (pełna nazwa; slot JP już nie ogranicza — pulę COMPDATA przepakowujemy) |
  | nazwa broni (`04_bronie.md`) | **do 20 znaków** (pełna nazwa; kolumna broni mieści 16 znaków JP pełnej szerokości, panel szczegółów 32) |
  | nazwa części (`07_przedmioty.md`) | **do 12 znaków** (wąski wiersz listy części; dłuższy oryginał JP ma własny budżet) |
  | nazwa mapy (`11_nazwy_map.md`) | **do 24 znaków** (rekord 256 B w `MAP/MAPNAME.BIN` — miejsca jest dużo) |

  Wartości w tabeli to **maksimum, nie sugestia**: 10–14 znaków w komendzie
  ducha się nie zmieści (kolumna ma 7), a w nazwie umiejętności zmieści się
  najwyżej 10. Nazwy robotów, broni i części mają własne liczby, bo ich zapis przepakowujemy
  (§24 w `LIMITY_Z.md`). Dłuższe opisy w `05`/`08` łamiesz na tyle samo
  linii co japoński, pilnując 42 znaków w linii.
- Tokeny `$n`, `$F`, `$c` itd. liczą się z **rozwiniętą** szerokością, nie
  z liczbą znaków. Przy `$c` (nazwa drużyny gracza) zostaw dodatkowy zapas.
- **Imiona postaci, aliasy i serie (`00_postacie.md`, góra
  `03_roboty.md`):** to słownik pisowni — wpisuj pełne polskie nazwy
  (imię i nazwisko), bez sztywnego limitu bajtowego. Pola JP tych nazw
  w encyklopedii gry są dokładne co do bajta (np. imię 兜甲児 to tylko
  6 bajtów), ale patcher je przepakowuje, więc wpisujesz pełną nazwę.

## 4. Polskie znaki

`ą ć ę ł ń ó ś ź ż Ą Ć Ę Ł Ń Ó Ś Ź Ż` są przygotowane w polskiej czcionce
projektu (glify w ELF gry, kodowanie jednym bajtem na znak w dialogach).
Czcionka działa w dialogach, w menu i w walce.
Poza polskimi literami nie używaj znaków spoza zwykłego ASCII i
japońskiej interpunkcji. Zamiast myślnika `—` pisz `-`. Nawiasy `「」` i `（）`
dopisuje narzędzie — nie wpisuj ich po `PL:`.

## 5. Pliki w pakiecie

| Plik | Treść |
|------|-------|
| `README.md` | Te instrukcje |
| `sceny.zip` | Fabuła w kolejności rozgrywki: prologi Setsuko i Randa, część wspólna, rozgałęzienia (Pacyfik/Gallia, ścieżki A/B, ZEUTH/ZAFT) i `spis-scen.md` |
| `widoki.zip` | Narracje prologu, postacie, biogramy, cytaty, roboty, bronie, umiejętności, Duchy, części, interfejs, encyklopedia, streszczenia, mapy, uzupełnienia, okrzyki, braki |

## 6. Co dzieje się ze zwrotką

Zwrotkę wczytuje `tools/importuj_zwrotke.py`: sprawdza numery i tekst `JP:`, łączy ją z obecnym tłumaczeniem i wypisuje
pola do poprawy (za długie, ze zgubionym tokenem). Potem z tych samych plików powstają patcher i Czytanki.
Opis dla opiekuna repozytorium: `docs/PRZEPIS.md`.
