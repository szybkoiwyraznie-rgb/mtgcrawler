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

## Stan wyjściowy

W repozytorium znajdują się eksperymentalne skrypty TIM2/GS oraz instrukcja
`SRW_Z_TEXTURE_EXTRACT_INSTRUCTIONS.md`. Nie są one jeszcze wiarygodnym,
kompletnym pipeline'em: część zawiera ścieżki absolutne i przybliżone
dekodowanie, a wcześniejsze wyniki ekstrakcji nie mają pozytywnej kontroli
obrazu. Nie należy traktować liczby „53 tekstur” jako potwierdzonej pełnej
kolekcji.

## Kolejne kroki

1. Ustalić poprawny format TIM2/TIM i układ GS dla każdego występującego
   formatu, zweryfikować dekoder na znanych podglądach/zrzutach.
2. Zbudować katalog źródeł i czytelny manifest bez duplikatów oraz błędnych
   trafień magicznych bajtów.
3. Dodać skalowanie xBRZ z testami i trybem podglądu, bez zastępowania go
   nearest-neighbor.
4. Oddzielić generowanie obrazów od nazewnictwa podmian PCSX2; hashe GS i
   poprawne dopasowanie zamieszczenia wymagają osobnej walidacji.
5. Udokumentować wyniki, ograniczenia i wymagany test właściciela.
