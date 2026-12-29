# Odpowiedź dla Tłumacza — Q21 (pakiet v24, 2026-12-29)

> Pytanie: czy `\n` między słowami przy przekroczeniu 42 kolumn to dobra
> reguła i czy 42 kolumny to właściwa granica dla polskiej czcionki.
> Pomiar: `LIMITY_Z.md` §29. Paczka: **v24**
> (`plik_dla_tlumacza_v24.zip`, 3 553 253 B, md5 `83dc6617fb25fde489f8ceb15d0f3ffc`).

## Krótka odpowiedź

**Tak — reguła jest dobra, a 42 kolumny to właściwa liczba.** Twój przykład
(`Tak długo, jak noszę w sercu dumę\nGlory Star, nie cofnę się ani o krok!`)
jest poprawny: `\n` na granicy słów, żadna linia ponad 42 znaki.

Trzy rzeczy warte dopisania do Twojej reguły:

1. **`\n` to 1 znak z limitu.** Linia `limit:` obejmuje cały cytat razem
   ze znakami `\n`, a nie każdą linię osobno. Jak limitu nie starcza,
   skracaj sensownie — nie dokładaj kolejnych łamań.
2. **Liczba linii: jak w japońskim, maksymalnie 3.** W grze japońskie
   cytaty mają 1 linię (16 219 z 23 703), 2 linie (7 481) i 3 linie
   (3 cytaty). Trzy linie są udowodnione, czwartej w danych gry nie ma.
   Jeśli jednolinijkowy oryginał nie mieści się po polsku w 42 znakach —
   złam go na dwie linie, to mieści się na pewno.
3. **Nawiasów `「」` nie wpisujesz** — dokłada je narzędzie. Limit jest już
   policzony bez nich (stąd „mniej wolno, więcej nie”).

## Skąd 42 — pomiar, nie założenie

* Z **23 703** cytatów z `srvc.bin` **23 699** ma wszystkie linie
  ≤ 42 kolumny. Szerokość liczę tak, jak gra: znak japoński pełnej
  szerokości = 2 kolumny, półszerokości = 1. Mediana linii to 28 kolumn,
  p95 = 40.
* Cztery japońskie oryginały przekraczają 42 — i **wszystkie cztery to
  cytaty jednolinijkowe** (44, 44, 48, 51 kolumn, np.
  `「ガイゾック…！ その存在を許すわけにはいかない！」`). To przeoczenia
  autorów japońskich, nie szersze pole — dlatego nie bierzemy z nich
  limitu.
* Ta sama liczba wychodzi z kodu renderera: upstream opisuje pole tekstu
  jako `COLS=42` przy 12 px na kolumnę (`vendor/retro-trans/docs/
  CUSTOM_FONT.md`), czyli 504 px szerokości. Nasza polska czcionka ma
  dokładnie 12 px na znak, więc **1 polski znak = 1 kolumna = 42 znaki
  w linii**.

## Dlaczego budżet bajtowy i 42 kolumny się nie kłócą

Znak japoński to 2 bajty i 24 px, polski — 1 bajt i 12 px. Budżet bajtowy
jest więc **jednocześnie** budżetem szerokości: tekst, który mieści się
w `limit:`, nigdy nie jest szerszy niż japoński oryginał. Sprawdziłem to na
wszystkich 23 703 cytatach: 23 682 mają budżet ≤ szerokość oryginału,
21 różni się o jedną kolumnę (12 px) — to zaokrąglenie przy odejmowaniu
nawiasów. Praktyczny wniosek: **trzymaj się `limit:` i łam linie na 42 —
jedno i drugie naraz jest zawsze spójne.**

## Co doszło do paczki

* Nagłówek `02_cytaty_bitewne.md` ma teraz akapit „Podział linii:” z całą
  regułą (42 znaki, granica słów, maksymalnie 3 linie, `\n` = 1 znak,
  nawiasy dokłada narzędzie).
* Ten sam punkt jest w `README.md` paczki (część 3, „Cytaty bitewne”).
* Nic więcej się nie zmieniło: limity i pola `PL:` bez zmian
  (68 220 + 29 565 = 97 785), same cytaty są nietknięte.

To pomiar na danych gry i testy narzędziowe — nie zrzut ekranu z PCSX2.
Jeśli w grze okaże się, że któraś linia się nie mieści, napisz numer
elementu i długość, a przeliczę regułę.
