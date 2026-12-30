# Import i akceptacja zewnętrznego pakietu HD SRW Z — 2026-12-30

## Aktualna decyzja właściciela

**Jedyną poprawną i zaakceptowaną ścieżką HD jest importowana implementacja
`hd/` (zewnętrzna wersja v1.3, paczka `srwz-hd-v1.4.bundle`).** Wcześniejsze
próby Areny zakończyły się niepowodzeniem, bo żaden model Areny nie zdołał
napisać poprawnej ekstrakcji raw tekstur. Stare ścieżki i warianty D/Lanczos są
historią, nie aktywnymi alternatywami.

Importowana wersja zawiera **poprawiony upscaling D** (Real-ESRGAN Anime 6B ONNX
x4), w tym dodatkowe upscalingowanie krawędzi rysunku na łączeniach obrazów z
przezroczystym tłem oraz skalowanie alfa modelem. Opcjonalna ścieżka ncnn/Vulkan
pozostaje elementem tej samej implementacji.

**Potwierdzenie właściciela z 2026-12-30:** cała ścieżka została przetestowana
na Windows i PCSX2 z grą, działa poprawnie, a upscaling został zaakceptowany
wizualnie. Zapisujemy to jako:

- `runtime_tested=true` — raport właściciela o pełnym teście Windows/PCSX2 dla
  tej zaakceptowanej ścieżki;
- `owner_reported_game_test=true` — dowód właściciela;
- `independent_runtime_validation=false` — niezależny test PCSX2 nie został
  wykonany w sandboxie;
- `complete=false` — jedynie dla niezależnego audytu kompletności wszystkich
  6 457 pozycji katalogu, nie dla raportowanego testu runtime.

Nie generujemy kolejnych kandydatów ani nie przywracamy wcześniejszych ścieżek
jako alternatyw.

## Źródło i integralność

- Plik: `SRWZ/srwz-hd-v1.4.bundle` na Google Drive.
- Drive file ID: `1CKFR8vHCSodekszwb8sm0GrDmHSo3gcb`.
- Rozmiar: **16 872 829 B**.
- SHA-256: `1bda6ac75517b31be0afc2b80410299c2ce1d73472eb1ed73b8ba561d6256393`.
- MD5: `bf5cbb40e9f774c3ab4e71ae0ef1be5c`.
- Lokalny plik pobrany do ignorowanego katalogu `google_drive/`; nie jest on
  commitowany.
- Head paczki: `720d91f556e9d486055392989388a9f348a752d8`.
- Wymagany commit bazowy paczki: `9ff344e30919a25558b078483e6964209d39da09`;
  pobrano go z historii `origin` i `git bundle verify` zakończyło się powodzeniem.

## Zaimportowany zakres

- W `hd/` znajduje się **16 plików**: uruchamianie BAT, ekstraktor/upscaler,
  katalog, listy/hash'e obrazów, modele Real-ESRGAN Anime 6B oraz noty
  third-party. Nowe są także `docs/KODOWANIE_TEKSTUR.md` i
  `tests/test_srwz_hd.py`.
- Katalog `hd/dane/katalog.json` zawiera **6 457 unikalnych pozycji**:
  2 522 portrety, 1 883 mechy, 217 portretów bitewnych, 696 cut-inów,
  366 pozycji UI i 773 tła walki.
- Model ONNX w `hd/dane/` jest bajtowo identyczny z modelem
  `model/RealESRGAN_ANIME_6B_512x512.onnx`; SHA-256 obu plików to
  `497d31b68ab348dc64e2319791f87d06f1d7548c61d7058b51aaafa4950818a7`.

## Walidacja w sandboxie

- Integralność paczki i suma SHA-256 pobrania zgadzają się z metadanymi Drive.
- `git bundle verify`: OK; `py_compile` importowanych skryptów: OK.
- Testy importowanego modułu: **14/14 OK**.
- Pełny `unittest discover`: **181 testów OK, 8 pominiętych**.
- Rzeczywista inferencja ONNX na syntetycznym czarnym obrazie 512×512: wynik
  **2048×2048, uint8, wartości skończone** (min 0, max 3). To smoke test modelu,
  nie walidacja jakości ani tekstur z gry.
- W sandboxie nie uruchamiano rzeczywistego ISO, Windows BAT ani PCSX2. Pełny
  test na Windows i PCSX2 jest raportem właściciela, opisanym powyżej, a nie
  niezależnym dowodem sandboxowym.

## Granice repozytorium

Nie dodano ISO ani plików gry. Do Git trafiły kod, dokumentacja, indeksy/hash'e
obrazów i trzeciostronne modele AI; sam plik `.bundle` pozostaje w ignorowanym
`google_drive/`.
