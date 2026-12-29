SRW Z — lokalny HD texture installer (Windows)
=============================================

CO ROBI TEN ZESTAW
------------------
Rozpakuj CALY folder, nie samego BAT-a. INSTALUJ_HD.bat otwiera lokalny ISO9660
tylko do odczytu, skanuje pliki i strukturalne bitmapy TIM2, rozpakowuje
sekwencyjne rekordy BanLZ, zapisuje oryginalne PNG i skaluje je prawdziwym
xBRZ. Wynik zostaje na Twoim komputerze. ISO nie jest zmieniane, wgrywane ani
dołączane do pakietu.

URUCHOMIENIE
------------
1. Zainstaluj 64-bitowy CPython 3.10, 3.11, 3.12, 3.13 lub 3.14 z venv i pip;
   zaznacz "Add python.exe to PATH". Inne wersje/architektury wymagają
   odpowiednich wheel i nie są obsługiwane przez ten zestaw.
2. Uruchom INSTALUJ_HD.bat bez argumentów. Otworzy się okno wyboru ISO
   (Windows Forms/OpenFileDialog). Wybierz plik .iso i kliknij Otwórz.
   Nie trzeba wpisywać ścieżki. Okno wymaga powershell lub pwsh na Windows.

   Ścieżkę można też podać jako pierwszy argument:

   INSTALUJ_HD.bat "D:\Gry\SRWZ\SLPS-25887.iso" "D:\SRWZ-HD"

   Drugi argument jest opcjonalny w trybie wiersza polecenia; domyślny katalog
   to hd-output obok BAT-a. Domyślny scaling to xBRZ x4. Inny faktor:

   INSTALUJ_HD.bat --factor 2 "D:\Gry\SRWZ\SLPS-25887.iso" "D:\SRWZ-HD-x2"

3. Tylko inwentaryzacja, bez zapisywania obrazów:

   INSTALUJ_HD.bat --dry-run "D:\Gry\SRWZ\SLPS-25887.iso" "D:\SRWZ-HD-test"

Przy pierwszym uruchomieniu BAT tworzy .venv-hd obok siebie i instaluje NumPy,
Pillow oraz xxhash z dołączonego katalogu wheels przez pip --no-index. Sieć nie
jest potrzebna do instalacji zależności. Python sam musi być już zainstalowany.
Natywny xBRZ jest już dołączony jako bin/libsrwz_xbrz.dll; nie trzeba instalować
kompilatora ani SDL. Linux/source checkout może zbudować własną bibliotekę z
tools/vendor/xbrz. Szczegóły wheel i ich hashes: WHEELS.md i wheels/SHA256SUMS.

WYNIK
-----
originals/       surowe zdekodowane kandydaty w rozdzielczości źródłowej
hd/              surowe prawdziwe xBRZ, gdy faktor > 1
previews/        opcjonalne podglądy Shade Boost tylko w CLI Pythona;
                 nigdy nie kopiuje się ich jako replacementów
replacements/    surowe bezpieczne kanoniczne pliki z kandydackimi nazwami PCSX2
conflicts/       kolizje nazw zachowane zamiast nadpisywania; przy różnej
                 zawartości żaden kandydat tej nazwy nie jest gotowym plikiem
report.json      źródła, hashe, błędy, kolizje i nierozstrzygnięte przypadki;
                 replacement_name jest nazwą kandydacką, replacement_file jest
                 faktycznym bezpiecznym plikiem; replacement_pending oznacza
                 podgląd bez takiego pliku
manifest.json    skrót wyników
coverage.json    pokrycie strukturalne obrazów, kategorie i odrzucenia wariantów;
                 complete=false oznacza brak kompletności semantycznej/runtime
contact_sheet.png / contact_sheet.json
                 opcjonalny arkusz zdekodowanych kandydatów do przeglądu
iso-sha256.txt   suma kontrolna wejściowego ISO
installer.log    log uruchomienia

Aby spróbować podmian, skopiuj zawartość replacements/ do katalogu PCSX2:

   textures/SLPS-25887/replacements/

i włącz podmianę tekstur w ustawieniach graficznych PCSX2 2.9.144. Nie kopiuje
się całego ISO ani surowych plików gry do tego katalogu.

JAWNE KATEGORIE I POWIĄZANIA OBRAZ→CLUT
---------------------------------------
BAT dziedziczy do pipeline'u opcjonalne manifesty JSON przez zmienne
środowiskowe; `srwz_batch.py` stosuje je jako fallback po jawnych argumentach
CLI. Ustaw je przed uruchomieniem, np. (ścieżki są przykładowe, nie zawierają
danych gry):

   set SRWZ_HD_CATEGORY_MAP=D:\SRWZ\category-map.json
   set SRWZ_HD_PALETTE_ASSOCIATIONS=D:\SRWZ\palette-associations.json
   INSTALUJ_HD.bat "D:\Gry\SRWZ\SLPS-25887.iso" "D:\SRWZ-HD"

Kategorię można też ograniczyć arkusza kontaktowego przez
SRWZ_HD_CONTACT_SHEET_CATEGORY. Canvas 4K włącza się przez SRWZ_HD_TARGET_4K=1;
customowe wymiary przez SRWZ_HD_TARGET_WIDTH i SRWZ_HD_TARGET_HEIGHT. Canvas
jest tylko przezroczystym dopełnieniem po całkowitym xBRZ i nie tworzy
replacementu runtime.

Przykładowy kategori map:

   {"categories": [{"source": "a.bin", "view": "raw",
     "tim2_offset": "0x20", "picture": 1, "category": "mech"}]}

Przykładowy manifest powiązań:

   {"associations": [{"image": {"source": "a.bin", "view": "raw",
     "tim2_offset": "0x20", "picture": 1},
     "palette": {"source": "b.bin", "view": "raw",
     "tim2_offset": "0x40", "picture": 0},
     "unit": 0, "entries": 16, "permutation": "none"}]}

`view="*"` i `picture=-1` są jawne wildcardami dla kategori i strony image;
pominięcie picture w image oznacza cały rekord TIM2. Strona palette musi
wskazywać jeden widok i jeden picture. Bez takiego wpisu brak CLUT pozostaje
nierozstrzygnięty; narzędzie nie dobiera palety z pikseli, duplikatów ani nazw.
Wszystkie kandydaty i odrzucenia są opisane w coverage.json. Nie jest to
dowód runtime ani potwierdzenie skojarzenia przez PCSX2.

WAŻNE OGRANICZENIA I KONTROLA
-----------------------------
To jest lokalny kandidacki pakiet, nie potwierdzenie runtime. Palety są
wybierane tylko z jawnie obecnych struktur CLUT albo z jawnie podanych
wariantów; nie zgaduje się ich z duplikatów, podobieństwa pikseli ani nazw.
Nierozstrzygnięte mipa, regiony, transfery, CLUT/CSM i TEXA są w report.json.
Nie ma fallbacku NEAREST: błąd xBRZ nie tworzy cicho gorszego replacementu.

Kolor: PCSX2 Shade Boost jest efektem po złożeniu sceny, a nie konwersją
wczytywanego PNG. Surowe originals/, hd/ i replacements/ są celowo pozostawione
bez wypalania tego efektu. Opcja --shade-boost-preview w tools/srwz_batch.py
lub tools/srwz_pipeline.py tworzy tylko oddzielny podgląd; nie należy go
wypalać w replacementach, jeśli Shade Boost jest włączony w PCSX2.

Dla direct-color PSMCT16/PSMCT24 nazwy wymagają jawnych wartości TEXA. Jeśli
są znane z wcześniejszej kontroli, można je przekazać przez zmienne:

   set SRWZ_HD_TA0=128
   set SRWZ_HD_TA1=128
   set SRWZ_HD_AEM=0
   INSTALUJ_HD.bat "D:\Gry\SRWZ\SLPS-25887.iso" "D:\SRWZ-HD"

Nie należy wpisywać zgadywanych wartości tylko po to, by uzyskać nazwę.
Przed testem w emulatorze przejrzyj report.json i sprawdź, które kandydaty
mają replacement_name, które mają replacement_file, oraz pola
replacement_pending, replacement_collision i replacement_conflict. Identyczne
duplikaty nazw są widoczne w warnings; konflikty różnej zawartości pozostają
tylko w conflicts/ i mają replacement_pending=true.

POCHODZENIE BIBLIOTEKI
----------------------
bin/PROVENANCE.md zawiera wersję źródeł xBRZ, komendę builda i SHA-256 DLL.
Licencje xBRZ i PCSX2 są dołączone w tools/vendor/. DLL jest narzędziem, nie
daniem gry. Testy syntetyczne i golden xBRZ są w repozytorium; test na Twoim
ISO i PCSX2 nadal wymaga Twojego wyniku.
