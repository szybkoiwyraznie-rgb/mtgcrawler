SRW Z — FINALNY INSTALATOR HD / D (Windows)
===========================================

CO ROBI TEN ZESTAW
------------------
Rozpakuj CALY folder i uruchom INSTALUJ_HD.bat. Instalator otwiera wybrane ISO
tylko do odczytu albo skanuje wskazany katalog rozpakowanych plików. Skanuje
strukturalne TIM2 w plikach surowych i sekwencyjnych rekordach BanLZ. Nie zmienia
ISO, nie wgrywa danych gry i nie generuje pakietu kandydatów do przeglądu.

Wybierany upscaling to wyłącznie:
  D = Real-ESRGAN Anime 6B ONNX x4
  model: model/RealESRGAN_ANIME_6B_512x512.onnx
  SHA-256 modelu: 497d31b68ab348dc64e2319791f87d06f1d7548c61d7058b51aaafa4950818a7
RGB pochodzi z inference ONNX. Alfa jest skalowana osobno z oryginalnego kanała
metodą Lanczos. Domyślny wynik ma szerokość 3840 px z zachowaniem proporcji;
ie jest to przezroczysty canvas 3840x2160. Przy tej szerokości RGB i alfa są
końcowo skalowane Lanczos, ale alfa zawsze bezpośrednio z oryginału, nie z
wcześniejszego skalowania. Nie ma fallbacku xBRZ ani NEAREST.

Instalator nie używa listy znanych nazw PCSX2 jako filtra. Obraz, którego
nazwy nie da się bezpiecznie obliczyć, nadal zostaje w originals/ i hd/; nie
jest pomijany wyłącznie dlatego, że nie ma go na liście nazw. Nie generuje się
arkusza kontaktowego ani nowego pakietu kandydackiego do przeglądu.

URUCHOMIENIE
------------
1. Zainstaluj 64-bitowy CPython 3.10, 3.11, 3.12, 3.13 lub 3.14 z venv i pip;
   zaznacz "Add python.exe to PATH".
2. Uruchom INSTALUJ_HD.bat bez argumentów. Otworzy się okno wyboru ISO.
   Można też podać ścieżki bezpośrednio:

   INSTALUJ_HD.bat "D:\Gry\SRWZ\SLPS-25887.iso" "D:\SRWZ-HD-D"

   Drugi argument jest opcjonalny; domyślnie wynik trafia do hd-output obok BAT-a.
   Tylko inwentaryzacja, bez zapisywania obrazów:

   INSTALUJ_HD.bat --dry-run "D:\Gry\SRWZ\SLPS-25887.iso" "D:\SRWZ-HD-test"

Przy pierwszym uruchomieniu BAT tworzy .venv-hd i instaluje NumPy, Pillow,
xxhash, ONNX Runtime oraz ich zależności z dołączonego wheels przez pip
--no-index. Sieć nie jest potrzebna. Python sam musi być już zainstalowany.
Model ONNX i wszystkie wymagane wheels są w zestawie.

WYNIK
-----
originals/       zdekodowane RGBA w rozdzielczości źródłowej
hd/              wynik D; domyślnie 3840 px szerokości, proporcje zachowane
replacements/    tylko pliki z obliczalną, bezpieczną nazwą PCSX2
report.json      źródła, hashe, błędy, palety, odrzucenia i status replacements
coverage.json    pełny rejestr odkrytych picture i nierozstrzygniętych przypadków
manifest.json    skrót wyników
iso-sha256.txt   suma kontrolna wejściowego ISO
installer.log    log uruchomienia

Nie kopiuj originals/ ani hd/ jako replacements.

Aby użyć podmian, skopiuj zawartość replacements/ do katalogu PCSX2:

   textures/SLPS-25887/replacements/

i włącz Load Texture Replacements w PCSX2. Najpierw przejrzyj report.json:
replacement_file oznacza faktycznie zapisany plik; replacement_pending oznacza,
że nie ma bezpiecznego replacementu. Nie należy kopiować plików z conflicts/.

JAWNE MAPOWANIA I OGRANICZENIA
------------------------------
Opcjonalne manifesty kategorii i powiązań obraz→CLUT można przekazać przez
SRWZ_HD_CATEGORY_MAP i SRWZ_HD_PALETTE_ASSOCIATIONS. Nie wolno zgadywać palet,
pixelów, duplikatów ani nazw plików. Nierozstrzygnięte CLUT, TEXA, regiony,
mipmapy i kolizje nazw pozostają w raporcie. structural coverage nie jest dowodem
kompletności gry ani walidacją runtime. Test Windows BAT, rzeczywistego ISO i
PCSX2 wymaga osobnego potwierdzenia właściciela.

Kolor: Shade Boost PCSX2 jest efektem po złożeniu sceny. Surowe RGBA nie są
nadpisywane efektem wyświetlania; nie wypala się go w replacementach.
