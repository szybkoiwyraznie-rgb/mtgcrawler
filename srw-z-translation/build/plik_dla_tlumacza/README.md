# SRW Z — pakiet dla tłumacza (japoński → polski), wersja 25

To jest cały tekst fabularny i cały tekst nazw tej gry, w jednej paczce w formacie
identycznym z pakietem do SRW Y i SRW OE. Tłumaczy się **tekst w plikach `.md`**,
wpisując polski po znaczniku `PL:`. Nie trzeba znać JSON-ów ani żadnych narzędzi.

## 0. W skrócie

1. Rozpakowujesz **`sceny.zip`** — fabuła: **204 scen**, **99199 linii**
   dialogu i narracji, w kolejności rozgrywki (chronologii gry —
   legenda tras w `spis-scen.md`). Do wpisania: **68220 linii `PL:`**.
2. Rozpakowujesz **`widoki.zip`** — narracja prologu z `MtV_ProS.BIN`,
   nazwy, biosy, cytaty bitewne, roboty, bronie, umiejętności, spirity,
   przedmioty, interfejs, encyklopedia, synopsy, nazwy map.
   Do wpisania: **29584 linii `PL:`** (razem w całym pakiecie
   **97804**). Wszystkie pola narracji prologu są w
   `00_narracje_prologu.md`, z polami `JP:` i `PL:`.
3. Każdy element ma tę samą budowę: krótkie linie kontekstu nad `limit:`
   (tylko do czytania), potem `JP:` (tekst do przetłumaczenia) i `PL:`
   (**polski wpisujesz po `PL:`**).
4. Odsyłasz pliki **tak jak są** (może być zip). Nie zmieniasz nazw plików, numerów
   ani linii japońskich.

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
  Długość tekstu **nie jest** ograniczona długością japońskiego oryginału:
  jeśli polska kwestia jest dłuższa niż miejsce po oryginale w pliku gry,
  narzędzie zapisujące dopisuje ją na koniec rekordu sceny i przepisuje
  wskaźniki (relokacja), więc ogranicza Cię tylko okno ekranu. Jeśli Twój
  tekst nie mieści się w oknie (po zawinięciu wychodzi więcej niż 3 linie),
  **skróć sensownie** — narzędzie odrzuci taki tekst przed zapisem
  i powie dlaczego. **Menu wyboru** (kilka linii `JP:`, każda w `「」`) ma
  limit specjalny: trzy pary `「」` po `PL:`, każda para = jedna linia
  w grze; wiążący jest limit 34 kolumn na linię, nie łączne 98 znaków.
- **Cytaty bitewne (`02_cytaty_bitewne.md`):** gra pobiera je po przesunięciach
  bajtowych, więc polski tekst musi mieć **dokładnie tyle bajtów co oryginał
  japoński** (mniej wolno — dopełniamy, więcej nie wolno). Limit przy cytacie
  to jego własny budżet; zwykle to kilkanaście–kilkadziesiąt znaków.
  (Cytaty tylko z puli COMPDATA mają limit długości oryginału JP.)
  **Podział linii:** `\n` wpisujesz jak w japońskim — to wymuszony koniec
  linii i **1 znak z limitu**. Łam na granicy słów tak, żeby linia nie
  przekroczyła **42 znaków** (tyle ma najszersza linia rysowana przez samą
  grę), a liczba linii była jak w oryginale: 1, 2 albo najwyżej 3. Polski
  znak = 1 kolumna (czcionka 12 px), więc mieści się ich dokładnie tyle, ile
  kolumn ma pole; cały budżet z `limit:` obejmuje wszystkie linie razem.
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
  6 bajtów), więc polska pisownia często się w nie nie mieści; dłuższe
  nazwy będzie trzeba przepakować w encyklopedii przy zapisie
  (osobny krok po stronie narzędzi).

## 4. Polskie znaki

`ą ć ę ł ń ó ś ź ż Ą Ć Ę Ł Ń Ó Ś Ź Ż` są przygotowane w polskiej czcionce
projektu (glify w ELF gry, kodowanie jednym bajtem na znak w dialogach).
**Czcionka została potwierdzona przez właściciela w PCSX2 28 grudnia 2026**
(kit v5): pangram wyświetlił się na trasie Rand, wszystkie 18 polskich liter
działało, a przycinanie Ó/Ą zostało naprawione. Potwierdzona jest ścieżka
dialogowa; ścieżka menu/bold nie została osobno zrzutowana. To nie jest
potwierdzenie całego przetłumaczonego ISO ani każdego pola tekstowego. Jeśli
po patchu zobaczysz krzaczki albo brak znaków, zgłoś to ze screenami zamiast
zgadywać. Poza polskimi literami nie używaj znaków spoza zwykłego ASCII i
japońskiej interpunkcji. Zamiast myślnika `—` pisz `-`. Nawiasy `「」` i `（）`
dopisuje narzędzie — nie wpisuj ich po `PL:`.

## 5. Pliki w pakiecie

| Plik | Treść |
|------|-------|
| `README.md` | Te instrukcje |
| `sceny.zip` | Fabuła w kolejności rozgrywki: prologi Setsuko i Rand, wspólna fabuła, rozgałęzienia (Pacyfik/Gallia, ścieżki A/B, ZEUTH/ZAFT) |
| `widoki.zip` | 13 plików: narracja prologu z `MtV_ProS.BIN`, postacie, biosy, cytaty, roboty, bronie, umiejętności, spirity, przedmioty, interfejs, encyklopedia, synopsy, nazwy map |
| `spis-scen.md` | Spis wszystkich scen (w `sceny.zip`) |

## 6. Mechanizm patchowania

Po wypełnieniu wszystkich `PL:` zwróć pliki MD z `sceny.zip` **i** z `widoki.zip`.

**a) Dialogi (`stage.bin`) — importer i testowana ścieżka dialogowa**

    python3 tools/apply_pl_translation.py --md-dir <folder_z_md> --iso <moje.iso>

Narzędzie zawija polski tekst do okna 3×34, koduje polskie litery na bajty
dialogowe, dokłada nawiasy i zapisuje kwestie do gry. Kwestie dłuższe niż
miejsce po japońskim oryginale dopisuje na koniec rekordu sceny
z przepisaniem wskaźników (relokacja), więc nie musisz skracać tekstu do
długości oryginału — liczy się tylko okno ekranu (pkt 3). Przed zapisem
odrzuca wyłącznie teksty, które nie mieszczą się w oknie (raport podpowie,
które i dlaczego); na końcu weryfikuje strukturę wskaźników.

**b) Widoki (nazwy/opisy/UI/cytaty) — importer częściowy**

Nie ma jeszcze jednego narzędzia MD→gra dla wszystkich widoków (pula COMPDATA,
ELF, SRVC, ZKN i MAPNAME mają osobne mechanizmy i własne limity z pkt 3).
Istnieje już importer nazw robotów `tools/apply_pl_robots.py`, który przepakowuje
pulę COMPDATA i sprawdza odczyt; pozostałe powierzchnie widoków wymagają osobnych
ścieżek zapisu. Wypełnione pliki `widoki` przechowujemy i wgramy etapami — nie
zakładaj, że cały pakiet widoków jest już obsługiwany. Limity w widokach są
konserwatywne (zapas po stronie oryginału JP), a pełne wgrywanie wymaga osobnej
walidacji.

**c) Samodzielny bat**

W katalogu `kit/` jest `PATCH_PL.bat` — kopiuje Twoje ISO do nowej kopii
(oryginał zostaje nietknięty), pyta o folder z plikami MD i o ISO, a potem
przeprowadza kroki z pkt a) na kopii. Patch polskiej czcionki (ELF) jest
osobnym krokiem `PATCH_TEST.bat` (polska czcionka potwierdzona w teście
PCSX2 właściciela).

## 7. Pliki źródłowe

- `stage.bin` — scenariusz główny (204 sceny fabuły + rekord systemowy; kolejność w pakiecie wg wykresu scenariusza z `compdata.bn`)
- `srvc.bin` — dialog bitwy (cytaty bitewne)
- `compdata.bn` — nazwy, biosy, teksty interfejsu, opisy jednostek i broni
- `HSFC.BIN` — synopsy etapów
- `mapname.bin` — nazwy map
- `SLPS_258.87` — boot ELF: umiejętności, spirity, teksty UI
- `MtVZknKW.bin` / `MtVZknPt.bin` / `MtVZknRt.bin` — encyklopedia (zukan)
- `MtV_ProS.BIN` — wszystkie pola `rawt` narracji prologu; pełny tekst jest
  w `widoki.zip/00_narracje_prologu.md` (pola `JP:` i `PL:`)

## 8. Wersja

Poniższa lista jest historią wersji; każdy wpis opisuje stan w momencie
odpowiedniej wersji, a nie aktualne ograniczenia. Aktualny stan i pomiary:
`docs/LIMITY_Z.md` (pomiar: §29; synchronizacja README: §30).

Wersja 24: pełny pakiet z wszystkimi tekstami z plików gry; limity
per element zmierzone na plikach gry (koniec z jedną liczbą 270 dla wszystkiego).
Uwagi do tej wersji: pakiet zawiera wyłącznie tekst japoński i miejsce na
polski. Kolejność scen w paczce to chronologia rozgrywki odtworzona
z wykresu scenariusza gry (trasa i odcinek każdej sceny są w jej nagłówku;
szczegóły i legenda tras w `spis-scen.md`). Przy robotach są listy broni
odtworzone z tabel gry (kolejność list broni w danych odpowiada kolejności
rekordów mechów; dopasowanie zweryfikowano na sygnaturach broni), a pełna
lista nazw broni z limitami jest w `04_bronie.md`. Limity scen są
wyłącznie limitami wyświetlania (okno 3×34); dłuższe od oryginału teksty
polskie obsługuje relokacja przy zapisie (pkt 6a). Widoki (v9)
przebudowane: postacie to prawdziwe postacie z encyklopedii gry
i mówcy scen (biosy w osobnym pliku), na górze pliku robotów jest
lista serii, a każda broń pokazuje mech(y), z których pochodzi;
cytaty bitewne są unikalne (bez powtórzeń). W v10: pliki robotów
zawierają już tylko nazwy z seriami (opisy robotów przeniesione do
biosów jako [Bio robota]); umiejętności, spirity, przedmioty
i encyklopedia rozdzielają nazwę i opis na osobne elementy
z osobnymi limitami; imiona/aliasy/serie to słownik pełnej pisowni
bez sztywnego limitu bajtowego JP. Format każdego elementu jest
jednoznaczny: krótkie linie kontekstu nad `limit:` (tylko do czytania —
wyjaśnione raz na górze każdego pliku, bez powtarzania przy każdym
elemencie), `JP:` (to tłumaczysz), `PL:` (tu piszesz po polsku);
w scenach nazwisko mówcy (`mówi:`) jest tylko kontekstem, a nawiasy 「」
dopisuje narzędzie (po `PL:` ich nie wpisujesz). W v14: cytaty z srvc.bin
mają dodatkowo linię `blok:` z numerem bloku w srvc.bin (pewny klucz
grupujący cytaty jednego mówcy). W v15: linia `mówi:` przy cytatach
bitewnych podaje już tylko PEWNEGO pilota/mecha (z dokładnych nazw broni
w całym bloku i encyklopedii ZKN) — przypuszczenia wycofano; brak linii
`mówi:` oznacza, że mówca nie wynika pewnie z danych (patrz nagłówek
pliku 02_cytaty_bitewne.md oraz LIMITY_Z.md §20).
W v16: aliasy różnych osób w `00_postacie.md` nie są już błędnie łączone
po samym tekście JP — każde pole odpowiada osobnemu rekordowi CHAR
(własne CHNN), więc np. サラ (Zeta / Gundam X / King Gainer) i レイ
(SEED / Eureka Seven) mają niezależne pola PL; przybyło 9 pól PL.
Menu wyboru w scenach mają teraz limit specjalny (3 osobne linie,
każda do 34 kolumn), a importer zachowuje wszystkie pary 「」 i zapisuje
każdą opcję w osobnej linii zamiast zawijać całość jednym ciągiem.
W v17: powtórzenia w scenach są rozpoznawane po rodzaju kwestii, mówcy
i pełnym tekście JP, a nie po samym JP. Identyczny napis u innego mówcy
ma własne pole PL — przybyło 2138 pól PL (sceny: 68220). Przykład:
sc. 8 el. 257 (szczekanie psa) i sc. 12 el. 203 (Kappei „One!”) mają
teraz niezależne tłumaczenia.
W v18 (Q15–Q17): nawiasy pełnoszerokie `＜…＞` nie są już traktowane jak
znacznik gry — są widocznym tekstem, więc tłumaczy się tekst w środku
(oba nawiasy zostają; importer pilnuje ich liczby). Znacznikiem ikony jest
tylko ASCII `<>` z liczbą (`<28>`, `<-5>`) i on jest w linii `tokeny:`.
Krótkie nazwy (spirity, umiejętności) mają limit **pola na ekranie**:
7 znaków w kolumnie spiritów (koszt SP przy 91 px), 10 w siatce
wyszukiwania umiejętności — zamiast dotychczasowej długości oryginału JP.
Puste `PL:` znaczy „bez zmian” (tekst japoński zostaje). Pomiar i źródła:
`docs/LIMITY_Z.md` §23. Przy okazji uzupełniono linie `tokeny:`: 118
elementów (głównie ％ w opisach umiejętności oraz ikony `<0>`, `<27>`,
`<28>` w biosach, cytatach, przedmiotach i tekstach UI) dostało teraz
wykaz znaczników, a 46 elementów straciło fałszywy wpis z `＜…＞`.
Ciągi paska spiritów (16 komórek, `05_umiejetnosci.md` el. 681–688)
mają w `limit:` wyraźną informację „zostaw puste” — dostaną osobny
mechanizm, dwuliterowe kody na komórkę.
W v19 (Q18): **pełne nazwy robotów.** Slot japoński w pliku gry nie jest
już limitem — 336 nazw w `03_roboty.md` ma teraz budżet 23 znaków zamiast
7–15 z pola JP. Pule nazw w COMPDATA przepakowuje nasze narzędzie
(`tools/apply_pl_robots.py`), więc „Hyaku Shiki” jest w porządku, a skróty
typu „H.Shiki” niepotrzebne. 23 znaki to granica **ekranu** (hipoteza:
tyle miały najdłuższe nazwy w wydaniu EN upstreamu; do potwierdzenia
w PCSX2). Bieg na prawdziwym `compdata.bn` i importer widoków opisuje
`docs/LIMITY_Z.md` §24 — stan: narzędzie gotowe, plik gry nie jest
jeszcze sprawdzony.
W v20 (doprecyzowanie po uwadze właściciela „przeczytałem i nie wiem, ile
mają mieć te pola”): **każda nazwa ma jedną, płaską liczbę znaków**, taką
samą dla całej grupy — komendy ducha 7 (kolumna z kosztem SP), umiejętności
pilota 10 (siatka wyszukiwania), nazwy robotów 23 (pełna nazwa). Koniec
z regułą „tyle, ile ma japońska nazwa”: liczba stoi w `limit:` i mówi też,
o które pole chodzi.
W v23 (Q18–Q20): **nazwy broni, części i map też są pełne.** Slot japoński
nie jest limitem: broń ma 20 znaków (kolumna broni mieści u samej gry
16 znaków JP pełnej szerokości, panel szczegółów 32 — „Moonlight Butterfly
i „Lód” się mieszczą), część 12 (wąski wiersz listy), mapa 24 (własny
rekord 256 B). „剣” i „爪” miały limit 2 znaków, czyli w praktyce żaden —
to był błąd i jest naprawiony. Nazwa japońska szersza niż ta liczba
zachowuje własny budżet bajtowy. Wszystkie nazwy z tej samej puli COMPDATA
mieszczą się w jej zapasie: 8 848 B, a najgorszy przypadek rośnie o 8 692 B
(roboty 3 201 + bronie 2 635 + części 2 856) — pomiar w `LIMITY_Z.md` §28.
W `05_umiejetnosci.md` wróciły budżety bajtowe 51 elementów, które były
połówkami zdań opisu (m.in. 18 i 56 znaków) — nazwą jest tylko element,
którego tekst jest prawdziwą nazwą umiejętności z tabeli gry; ten sam błąd
dotyczył 5 elementów, których tłumacz nie wypisał (69, 237, 239, 241, 243).
W v24 (Q21): w `02_cytaty_bitewne.md` jest opisana reguła podziału linii —
`\n` łamie linię i liczy się jako 1 znak limitu, linia ma najwyżej **42
znaki** (najszersza linia, jaką rysuje sama gra: 23 699 z 23 703 cytatów
mieści się w 42 kolumnach; cztery japońskie oryginały mają 44–51), a linii
jest tyle, ile w oryginale — najwyżej 3. Pomiar: `LIMITY_Z.md` §29.
Szczegóły: dokumentacja projektu, plik `LIMITY_Z.md`.
W v25: naprawiono pominięcie narracji prologu. Do `widoki.zip` dodano
`00_narracje_prologu.md` z wszystkimi polami `rawt` z `MtV_ProS.BIN`;
fragmenty zdań są połączone w pełne elementy, a każdy element ma osobne
pola `JP:` i `PL:`.
