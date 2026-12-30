# Decyzja projektowa: wariant D dla portretów i mechów (2026-12-28)

> **Aktualizacja 2026-12-30 — dokument historyczny:** powyższa decyzja dotyczyła
> wcześniejszego wariantu D/Lanczos. Obecnie jedyną zaakceptowaną implementacją
> jest `hd/` z pakietu `srwz-hd-v1.4.bundle`, z poprawionym upscalingiem D
> (w tym dodatkowe upscalingowanie krawędzi rysunku na łączeniach obrazów
> z przezroczystym tłem). Wcześniejsze próby Areny zakończyły się niepowodzeniem,
> bo żaden model Areny nie zdołał napisać poprawnej ekstrakcji raw tekstur.
> Właściciel potwierdził pełny test całej ścieżki na Windows i PCSX2 z grą;
> `runtime_tested=true` i `owner_reported_game_test=true` jako raporty właściciela,
> a `independent_runtime_validation=false`. Aktualny receipt:
> [`HD_EXTERNAL_IMPORT_2026-12-30.md`](HD_EXTERNAL_IMPORT_2026-12-30.md).

## Decyzja właściciela (historia 2026-12-28)

Właściciel ocenił porównanie wizualne i wskazał bez wahania, że **D wypada
zdecydowanie lepiej**. Polecił kontynuować projekt w wariancie D **zarówno dla
portretów, jak i mechów**.

Przyjęty kierunek wizualny:

- **D = Real-ESRGAN Anime 6B ONNX x4**;
- model SHA-256 `497d31b68ab348dc64e2319791f87d06f1d7548c61d7058b51aaafa4950818a7`;
- w reviewowanych wariantach RGB pochodzi z modelu, a alfa jest skalowana
  Lanczos z oryginalnego kanału;
- wybór dotyczy kierunku wizualnego dla obu kategorii: portretów i mechów.

## Dowody wizualne

- Rand, wielowariantowe review: wariant D
  `D_realesrgan_anime6b_x4_lanczos_alpha.png`, 2048×2048 RGBA,
  SHA-256 `9383ddc3658883163cda5024701bd187bb7c6dc6ddbaffb6bd711e1fca0fe20f`.
- Mech, porównanie wyłącznie B i D dla wskazanego pliku
  `f4c08d23bdcce611-76fc5aa1c634492c-00006653.png`: wariant D
  `D_realesrgan_anime6b_x4_lanczos_alpha.png`, 2048×2048 RGBA,
  SHA-256 `764ef54929400120a5ee0b371baaae972d3deea10feb9c484da5650e9d54eb9c`.

To są osobne obrazy i osobne werdykty; nie przenosi się automatycznie jednego
hash-a na drugi. AI może dopowiedzieć szczegóły nieobecne w źródłowym 512×512.
Wariant D nie jest pixel-exact ani dowodem literalnej 4K.

## Granica decyzji i późniejszy raport

Decyzja właściciela dotyczyła **wyboru wizualnego i kierunku projektowego**.
Nie oznaczała automatycznie zmiany domyślnego pipeline'u HD, zastąpienia plików
`current`, `legacy` albo zatwierdzenia całego pakietu replacements.

Następnie właściciel doprecyzował: **nie chce już żadnych kandydatów**, wybrany
sposób został przetestowany w grze, a projekt ma iść dalej w roadmapie. Aktualny
zapis jest więc rozdzielony:

- `owner_reported_game_test=true` — raport właściciela o teście w grze;
- `independent_runtime_validation=false` — test PCSX2 nie został wykonany w tym
  sandboxzie;
- `no_more_candidates=true` — nie generujemy kolejnych pakietów kandydackich;
- `replacement_validated=false`, `load_tested=false`, `complete=false` — test
  metody nie jest automatycznym zatwierdzeniem całego pakietu replacements.

Historyczne manifesty wgranych ZIP-ów pozostają snapshotami z stanu
`owner_visual_verdict=pending`; późniejsze decyzje i raport testu są zapisane
osobno i nie wymagają nadpisywania tych pakietów.

## Następny etap roadmapy

Przechodzimy do **finalizacji wybranego pipeline’u D dla portretów i mechów oraz
aktualizacji instalatora i dokumentacji**, bez generowania kolejnych kandydatów.
Integracja modelu ONNX i jego zależności wymaga osobnego, jawnie opisanego
zakresu; środowisko `/tmp` nie jest trwałym zasobem repozytorium. Nie wykonano
tej integracji przy zapisywaniu niniejszej aktualizacji roadmapy.
