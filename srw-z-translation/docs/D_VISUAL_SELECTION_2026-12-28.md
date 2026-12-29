# Decyzja projektowa: wariant D dla portretów i mechów (2026-12-28)

## Decyzja właściciela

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

## Granica decyzji

Decyzja właściciela dotyczy **wyboru wizualnego i kierunku projektowego**.
Nie oznacza ona automatycznie:

- wygenerowania lub zatwierdzenia kandydatów dla wszystkich plików gry;
- zmiany domyślnego pipeline'u HD albo istniejących replacements;
- zastąpienia plików `current`, `legacy` lub wcześniejszych pakietów;
- wykonania testu PCSX2, GS/TEXA, Windows BAT albo rzeczywistego ISO.

Dlatego nadal obowiązują: `runtime_validated=false`,
`replacement_validated=false`, `load_tested=false`, `complete=false`.
Historyczne manifesty wgranych ZIP-ów pozostają snapshotami z stanu
`owner_visual_verdict=pending`; późniejszy werdykt właściciela jest zapisany
osobno i nie wymaga nadpisywania tych pakietów.

## Następny krok wymagający osobnego zakresu

Jeżeli właściciel poleci implementację, należy przygotować osobny pakiet
kandydatów D dla określonego zestawu portretów i mechów, z nowymi nazwami i
manifesten, **TEST_ONLY_NOT_RUNTIME**, a dopiero potem wykonać test PCSX2 na
wyniku właściciela. Model ONNX i środowisko `/tmp` nie są trwałymi zasobami
repozytorium. Nie wykonano tego kroku przy zapisywaniu niniejszej decyzji.
