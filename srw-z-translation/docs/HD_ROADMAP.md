# SRW Z — roadmapa lokalnego HD texture packa

**Aktualna decyzja właściciela (2026-12-30): jedyną poprawną i zaakceptowaną
ścieżką HD jest importowana implementacja [`../hd/`](../hd/) z pakietu
`srwz-hd-v1.4.bundle` (zewnętrzna wersja v1.3, katalog 6 457 tekstur).**
Wcześniejsze próby Areny zakończyły się niepowodzeniem, bo żaden model Areny
nie zdołał napisać poprawnej ekstrakcji raw tekstur. Są historią, nie aktywnymi
alternatywami. Importowana wersja zawiera **poprawiony upscaling D**, w tym
dodatkowe upscalingowanie krawędzi rysunku na łączeniach obrazów z
przezroczystym tłem i skalowanie alfa modelem.

Właściciel potwierdził pełny test całej ścieżki na **Windows i PCSX2 z grą**:
działa poprawnie, a upscaling jest wizualnie zaakceptowany. Zapisujemy to jako
`runtime_tested=true` i `owner_reported_game_test=true` dla tej ścieżki;
`independent_runtime_validation=false` (dowód właściciela, nie niezależny test
sandboxowy). `complete=false` dotyczy wyłącznie niezależnego audytu kompletności
katalogu, nie raportowanego testu runtime. Nie generujemy kolejnych
kandydatów. Szczegóły: [`HD_EXTERNAL_IMPORT_2026-12-30.md`](HD_EXTERNAL_IMPORT_2026-12-30.md)
i [`KODOWANIE_TEKSTUR.md`](KODOWANIE_TEKSTUR.md).

Poniższe sekcje opisują wcześniejsze próby i decyzję D/Lanczos; są historią.
ISO nie jest modyfikowane, przesyłane ani zawarte w repozytorium.

## Stan checkpointu (2026-12-28)

- Jawne mapy kategorii i powiązania obraz→CLUT są zaimplementowane w batchu;
  wildcardy, wielopictry, brak CLUT, odrzucenia wariantów i canvas są objęte
  syntetycznymi testami. Nie jest to walidacja rzeczywistych skojarzeń runtime.
- `srwz_extras.py` jest dołączany do samodzielnego offline'owego kitu Windows;
  BAT przekazuje opcjonalne manifesty i ustawienia canvasu. Offline wheels i
  dołączona DLL xBRZ pozostają bez zmian.
- `coverage.json` rozdziela picture od wariantów kandydatów i zachowuje
  `complete=false` oraz niezależne `runtime_validated=false`; raport testu gry
  właściciela jest prowadzony osobno. Ograniczony inwentarz 27 plików i jego
  sześć błędów: [`TEXTURE_COVERAGE_2026-12-28.md`](TEXTURE_COVERAGE_2026-12-28.md).
- Offline ZIP z rewizji `03e0ae0` przeszedł CRC/read-back oraz smoke test z
  rozpakowanego kitu (własny build xBRZ, syntetyczny batch i dry-run); receipt:
  [`HD_KIT_SMOKE_2026-12-28.md`](HD_KIT_SMOKE_2026-12-28.md). Windows BAT i
  rzeczywiste ISO nadal nie są niezależnie zwalidowane. Właściciel następnie
  zgłosił osobny test wybranego sposobu D w grze; nie był on wykonywany w tym
  sandboxzie.
- Właściciel wybrał **D (Real-ESRGAN 6B x4)** dla portretów i mechów oraz
  zgłosił, że wybrany sposób został przetestowany w grze. Zapisujemy to jako
  `owner_reported_game_test=true`; niezależny test PCSX2 w sandboxzie nie został
  wykonany. **Nie generujemy już kolejnych kandydatów.** Historyczne pakiety
  review i candidate pozostają archiwum, nie podstawą dalszych prac. Decyzja:
  [`D_VISUAL_SELECTION_2026-12-28.md`](D_VISUAL_SELECTION_2026-12-28.md).

## Finalizacja D — checkpoint 2026-12-28

- Integracja D została wykonana w commicie `e33fd50`: model i hash, ONNX
  Runtime, kafelkowanie, niezależna alfa Lanczos, domyślna szerokość 3840 px,
  finalny wrapper bez fallbacku xBRZ/NEAREST i bez filtra znanych nazw PCSX2.
- Syntetyczny suite: **65/65 OK**. Rzeczywisty model przeszedł kontrolę
  referencyjną 512×512 (zero różnic), test kafelkowania 513×513→3840×3840
  oraz smoke rozpakowanego kitu na katalogu i syntetycznym ISO.
- Nowy ZIP D: `local/dist-d/SRW_Z_HD_INSTALLER_D.zip`, 194 942 985 B, 69
  członków, SHA-256 `790a2a6c996cf233614559a5b98997535a74694e7ea662fd30ce291727f96dc2`.
  Stary ZIP xBRZ nie jest zamiennikiem. Szczegóły: [`HD_D_KIT_SMOKE_2026-12-28.md`](HD_D_KIT_SMOKE_2026-12-28.md).
- Nie wykonano Windows BAT, instalacji Windows wheels, pełnego katalogu wszystkich
  tekstur ani niezależnego testu PCSX2. `complete=false` i `runtime_validated=false`
  pozostają; raport właściciela o teście gry jest osobnym dowodem.

## Wiążący zakres docelowy — mechy i portrety (2026-12-28)

Właściciel doprecyzował zakres przed oddaniem instalatora:

- `docs/srwz_replacements_korean_upscaled_lista.txt` (identyczna lista jest na
  Drive) zawiera **faktyczną listę nazw bitmap mechów**. Instalator ma
  wyodrębniać mechy według dokładnych nazw z tej listy i porównywać z nią
  wynik. Lista może zawierać kilka braków lub nadmiarowych wpisów; różnice
  trzeba raportować, a nie dopasowywać sztucznie do zakładanej liczby.
- Portretów nie ma w wersji koreańskiej. Są one osobnym zakresem, o rząd
  wielkości podobnym do liczby bitmap mechów (około 2 tysiące). Nie wolno
  automatycznie przypisywać kategorii na podstawie nazwy pliku, pikseli ani
  samej struktury TIM2; potrzebna jest jawna mapa/weryfikacja właściciela.
- Nie wolno przetwarzać i upscalować wszystkich **10 112** wykrytych picture.
  Docelowy produkt ma obejmować około **4–5 tysięcy** bitmap: mechy z listy
  koreańskiej plus osobno zweryfikowane portrety.
- Nie dostarczamy wersji pośrednich ani częściowych jako finalnego produktu.
  Jeżeli do zamknięcia zakresu portretów potrzebna jest decyzja lub weryfikacja
  wizualna właściciela, należy ją jawnie poprosić.
- Dotychczasowy wynik `inventory-d` był wyłącznie `--dry-run`: 10 112
  wykrytych picture i **0 przetworzonych**. Nie jest to dowód poprawności
  bitmap ani dowód liczby mechów/portretów.

## Historyczny następny etap (wcześniejsza ścieżka D)

Najpierw należało zaimplementować i przetestować selekcję mechów według listy
koreańskiej oraz osobną, jawnie zdefiniowaną selekcję portretów. Dopiero po
rzeczywistym teście na danych z Drive i weryfikacji poprawności bitmap można było
rozważać oddanie finalnego instalatora. Nie generowano kolejnych pakietów
kandydackich ani arkusza kontaktowego.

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
5. **HD** — docelowo wybrany wariant D (Real-ESRGAN 6B x4) dla portretów i
   mechów, z jawną integracją modelu, zależności i alfą Lanczos. xBRZ pozostaje
   historycznym wariantem referencyjnym, nie kolejnym kandydatem do porównań.
   Brak kompilacji/środowiska/modelu kończy się komunikatem błędu, nie cichym
   obrazem o niższej jakości.
6. **Instalator właściciela** — `INSTALUJ_HD.bat` oraz komplet plików źródłowych
   w kit: wybór ISO i katalogu wyjścia, lokalny venv, offline wheels dla
   CPython 3.10–3.14 x64, dry-run, log, SHA-256 ISO i pakietu, bez dotykania
   oryginału. Instrukcja ma wskazywać wybrany D i jego zależności; historyczny
   Windows x64 xBRZ DLL nie może być przedstawiany jako implementacja D.
   Instrukcja końcowa wskazuje dokładnie, gdzie skopiować wynik i jakie
   ustawienia PCSX2 włączyć.
7. **Weryfikacja** — syntetyczne ISO i TIM2 przechodzą end-to-end; testy
   jednostkowe i smoke test rozpakowanego ZIP-a przechodzą. Raport właściciela
   o teście w grze jest zapisany jako `owner_reported_game_test=true`, ale nie
   jest to niezależne odtworzenie PCSX2 w sandboxzie. Windows BAT i rzeczywiste
   ISO wymagają osobnej weryfikacji, jeśli są potrzebne do zamknięcia etapu.
   Nie ogłasza się pełnej kolekcji ani działania replacements bez dowodu.

## Przepływ pracy

Każdy spójny kawałek kodu, testów i dokumentacji jest commity i wypychany na
bieżący branch; PR pozostaje otwarty. Dane gry, zrzuty i wygenerowane pakiety
pozostają lokalne/ignorowane. Roadmapa jest aktualizowana wraz z wynikami, nie
zastępuje raportu wykonania.
