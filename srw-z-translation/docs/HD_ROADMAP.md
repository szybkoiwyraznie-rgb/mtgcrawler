# SRW Z — roadmapa lokalnego HD texture packa

Aktualizacja: 2026-12-28. Ten dokument zastępuje wcześniejsze węższe
przedstawienie zadania jako samego dekodera. Cel to zestaw do uruchomienia na
komputerze właściciela: **ISO → pliki/bitmapy → oryginalne PNG → prawdziwe
xBRZ → lokalny pakiet dla PCSX2**. ISO nie jest modyfikowane, przesyłane ani
zawarte w repozytorium.

## Stan checkpointu (2026-12-28)

- Jawne mapy kategorii i powiązania obraz→CLUT są zaimplementowane w batchu;
  wildcardy, wielopictry, brak CLUT, odrzucenia wariantów i canvas są objęte
  syntetycznymi testami. Nie jest to walidacja rzeczywistych skojarzeń runtime.
- `srwz_extras.py` jest dołączany do samodzielnego offline'owego kitu Windows;
  BAT przekazuje opcjonalne manifesty i ustawienia canvasu. Offline wheels i
  dołączona DLL xBRZ pozostają bez zmian.
- `coverage.json` rozdziela picture od wariantów kandydatów i zachowuje
  `complete=false` oraz `runtime_validated=false`. Ograniczony inwentarz 27
  plików i jego sześć błędów: [`TEXTURE_COVERAGE_2026-12-28.md`](TEXTURE_COVERAGE_2026-12-28.md).
- Offline ZIP z rewizji `03e0ae0` przeszedł CRC/read-back oraz smoke test z
  rozpakowanego kitu (własny build xBRZ, syntetyczny batch i dry-run); receipt:
  [`HD_KIT_SMOKE_2026-12-28.md`](HD_KIT_SMOKE_2026-12-28.md). Windows BAT,
  rzeczywiste ISO i PCSX2 nadal nie są zwalidowane.
- Siedem kandydatów `KvMData.bin` ma osobny pakiet przeglądu i **pozytywny werdykt
  wizualny właściciela** dla wszystkich siedmiu: [`VISUAL_REVIEW_MECHS_PORTRAITS_2026-12-28.md`](VISUAL_REVIEW_MECHS_PORTRAITS_2026-12-28.md).
  Przygotowano i wgrano na Drive pakiet **TEST_ONLY_NOT_RUNTIME** z krótką instrukcją;
  pięć kandydatów ma pixel-exact referencyjny PNG, dwa pozostałe tylko nazwy/listy.
  To nie są zatwierdzone replacements. Dla pierwotnego zestawu osobny test jednego
  pliku w PCSX2 i zrzut wyniku pozostają osobnym krokiem. Po zgłoszeniu pikselacji
  Rand przygotowano dodatkowy, wyłącznie wizualny kandydat AI x4; następnie
  właściciel wybrał wariant D (Real-ESRGAN 6B x4) jako kierunek wizualny dla
  portretów i mechów. To decyzja projektowa, nie zatwierdzenie replacements ani
  runtime. Szczegóły pierwotnego pakietu:
  [`APPROVED_KVM_CANDIDATE_PACK_2026-12-28.md`](APPROVED_KVM_CANDIDATE_PACK_2026-12-28.md),
  decyzji D: [`D_VISUAL_SELECTION_2026-12-28.md`](D_VISUAL_SELECTION_2026-12-28.md),
  a wcześniejszego review AI:
  [`RAND_AI_UPSCALING_REVIEW_2026-12-28.md`](RAND_AI_UPSCALING_REVIEW_2026-12-28.md).

## Etapy i kryteria zamknięcia

1. **Wejście i katalog** — czytelny ISO9660 (PVD, katalogi, wieloczęściowe
   extenty), skan wszystkich plików z dysku oraz opcjonalny katalog
   rozpakowanych plików. Raport zawiera każdy plik, błąd i źródło kandydatury;
   nie ma twardych ścieżek sandboxa.
2. **Bitmapy i archiwa** — strukturalny TIM2, surowe wystąpienia oraz
   sekwencyjne rekordy BanLZ. Każdy rekord dostaje identyfikator źródła,
   offset/rekord i powód odrzucenia. Nie wolno zgadywać palet z duplikatów,
   pikseli ani nazw plików.
3. **Dekodowanie** — obsługa znanych formatów indeksowanych i direct-color,
   jawne kandydackie palety/TEXA oraz osobny raport nieobsługiwanych wariantów
   (mip, regiony, transfery, CLUT/CSM). Nie ma NEAREST jako fallbacku.
4. **PCSX2** — hashe i nazwy tylko tam, gdzie input wystarcza do ich
   obliczenia; niezweryfikowane skojarzenia trafiają do raportu, nie do
   udawanego kompletnego replacements. Wynik ma układ
   `textures/SLPS-25887/replacements/` i manifest.
5. **HD** — prawdziwy xBRZ z załączonych źródeł, warianty x2/x4 i czytelny
   raport rozmiarów. Brak kompilacji/środowiska kończy się komunikatem błędu,
   nie cichym obrazem o niższej jakości.
6. **Instalator właściciela** — `INSTALUJ_HD.bat` oraz komplet plików źródłowych
   w kit: wybór ISO i katalogu wyjścia, lokalny venv, offline wheels dla
   CPython 3.10–3.14 x64, dołączony Windows x64 xBRZ DLL, dry-run, log,
   SHA-256 ISO i pakietu, bez dotykania oryginału. Instrukcja końcowa
   wskazuje dokładnie, gdzie skopiować wynik i jakie ustawienia PCSX2 włączyć.
7. **Weryfikacja** — syntetyczne ISO i TIM2 przechodzą end-to-end; testy
   jednostkowe, rzeczywista kompilacja xBRZ i smoke test rozpakowanego ZIP-a
   przechodzą. Test na prawdziwym ISO/PCSX2 jest oznaczony jako wymagany od
   właściciela, dopóki nie ma jego wyniku. Nie ogłasza się pełnej kolekcji ani
   działania replacements bez dowodu; wykonanie BAT na Windows również wymaga
   potwierdzenia właściciela.

## Przepływ pracy

Każdy spójny kawałek kodu, testów i dokumentacji jest commity i wypychany na
bieżący branch; PR pozostaje otwarty. Dane gry, zrzuty i wygenerowane pakiety
pozostają lokalne/ignorowane. Roadmapa jest aktualizowana wraz z wynikami, nie
zastępuje raportu wykonania.
