# SRW Z — HD texture pack / PCSX2

## Zakres (decyzja właściciela, 2026-12-28)

Wznowienie SRW Z dotyczy wyłącznie tekstur: wyodrębnienie bitmap z plików
gry, dekodowanie i przygotowanie lokalnego pipeline'u skalowania xBRZ do 4K
oraz podmian dla PCSX2. Nie jest to kontynuacja produkcji tłumaczenia ani
praca nad SRW Y.

## Zasady

- Obraz ISO pozostaje u właściciela i nie jest pobierany do sandboxa.
- Pracujemy na pojedynczych plikach pobranych z Drive do ignorowanego
  `local/inputs/data/`; przed przetworzeniem zapisujemy identyfikator Drive,
  rozmiar i SHA-256.
- Dane gry, zrzuty i wygenerowane pakiety tekstur nie trafiają do GitHub.
  Kod, testy i dokumentację techniczną trzymamy w tym projekcie.
- Nie zakładamy działania w PCSX2 bez dowodu od właściciela.

## Aktualny stan (2026-12-28)

Dodano lokalny, testowany pipeline `tools/srwz_pipeline.py`, moduł
`tools/srwz_texture.py` i prawdziwy wrapper xBRZ. Testy syntetyczne przechodzą
12/12; kontrolny probe odtwarza 80/80 exact porównań dla 11 wybranych PNG-ów.
Katalog strukturalny ma 9 246 rekordów i zero błędów. Są to wyniki sandboxowe
dla określonych kandydatów, nie dowód runtime ani pełnej kolekcji.

Szczegóły, komendy, hashe, audyt źródeł skanów i receipt paczki Drive są w
[`TEXTURE_PIPELINE.md`](TEXTURE_PIPELINE.md). Stare instrukcje
`SRW_Z_TEXTURE_EXTRACT_INSTRUCTIONS.md` są historyczne: ich twierdzenia o
„53 teksturach” i NEAREST nie są zatwierdzoną specyfikacją.

## Kolejne kroki

1. Zweryfikować PSMT4HL/PSMT4HH (w tym wartość PSM 36), PSMT8H,
   1024×512, kolory bezpośrednie, częściowe bloki i regiony; obecny
   pipeline je odrzuca zamiast zgadywać.
2. Ustal runtime TEXA i rzeczywiste skojarzenia CLUT/CSM dla kandydatów;
   duplicate palet i zbieżne piksele nie wystarczają.
3. Oddzielić generowanie obrazów od nazewnictwa podmian PCSX2; hashe GS,
   wariant bit 14 i poprawne zamieszczenie wymagają osobnej walidacji.
4. Przygotować decyzję o prawdziwym pakiecie 4K dopiero po walidacji skal i
   canvasów; obecne przezroczyste dopełnienie nie jest pełnym pakietem 4K.
5. Uzyskać dowód właściciela z PCSX2 2.9.144 przed jakimkolwiek twierdzeniem
   o działaniu podmian.
