# SRW Z (Polish) — current status

**Status: ACTIVE (2026-12-30).** The owner's 2026-10-24 suspension note is
historical and has been superseded. SRW Z is the active project; SRW Y is a
separate completed translation project.

## Patcher i Czytanki — stan na 2027-01-02

Obowiązująca ścieżka to patcher **v1.13** (DejaVu Sans Mono Bold; narracja
prologu kodowana kodami MENU jak v1.6/v1.8, wszystkie 28 pól po polsku po
skróceniu rec7 i rec11; baza to zaimportowany v1.2: `tools/srwz_build.py`,
`tools/build_patcher_zip.py`, `tools/build_czytanki.py`).
Właściciel zgłosił z PCSX2: v1.5/v1.6 — scroll szarpie, zdania od połowy
ekranu; v1.7 (kodowanie upstream) — DUŻO gorzej (przerwa w połowie słowa
„stwor”, dopisywanie po czasie, góra znika skokami); **v1.9 — katastrofa:
hook ADV2 zmasakrował wszystkie czcionki (screenshot), wycofany w v1.10**.
v1.10 = zachowanie v1.8 (czcionki poprawne, scroll nadal do naprawy).
v1.11 (flip strony cache wymuszony na stronę A + wrap piór) naprawił
czcionki, ale NIE scroll (raport właściciela: linie z coraz większym
opóźnieniem) — hipoteza flipu odrzucona jako przyczyna. Analiza ELF
wykazała: viewer nie paginuje (rysuje całe pole przy budowie sprite'a,
scroll = animacja `modi`), a _bhook stemplował kształt każdego glifu przy
każdym renderze. v1.12 dodaje cache stempli w _bhook (każdy kształt raz);
**v1.12 nie była testowana przez właściciela, a sandboxowa kontrola wykryła
w niej regresję**: kod blita po powrocie z BHOOK czyta pióro spod `$at`
(`0x13AB70: lh a0, 0x30(at)`), a cache stempli używał `$at` i zostawiał 2.
**v1.13 przywraca `lui at, 0x7000` na wyjściu z `_bhook`** (potwierdzone
emulacją MIPS w sandboxie: `$at = 0x70000000` na wszystkich ścieżkach).
**v1.13 przetestowana przez właściciela (PCSX2, 2027-01-02): regresja `$at`
usunięta (czcionki i tekst dobre), ale scroll narracji nadal zły** — wersy
dopisują się coraz wyżej, góra znika wersami. Pomiar z dwóch screenów: frontier
rysowania to ~168 znaków (174 tokeny) od górnej linii widocznego okna;
w JP (~16 znaków/linia) to ~10 linii (poniżej okna `clip` = 7 linii, niewidoczne),
w PL (~31 znaków/linia) tylko ~5 linii — dlatego cięcie widać w środku okna.
Hipoteza „koszt stempla” obalona. Dalej: limit znaków/gęstość linii — patrz
`EXPERIMENT_LOG.md` (2027-01-02 cd.).
Bundel zgłasza test w emulatorze Play! od startu do początku drugiej misji Randa;
szczegóły: [`PATCHER.md`](PATCHER.md).
Pokwitowanie importu z Drive: [`PATCHER_EXTERNAL_IMPORT_2026-12-31.md`](PATCHER_EXTERNAL_IMPORT_2026-12-31.md)
(`runtime_tested=true` jako raport zewnętrznego agenta o Play!;
`owner_reported_game_test=false`; `independent_runtime_validation=false`).
Sekcja „Translation surface progress (2026-12-30)” niżej opisuje wcześniejszą próbę, której wynik nie był
uruchamiany w grze; jej wnioski o kompletności są nieaktualne.

## Current work tracks

### PL1 source-bound return — provisional checkpoint

- The returned PL1 Markdown is preserved byte-for-byte. The new source-bound plan,
  reading-tool and fail-closed speaker-ownership code is documented in
  [`PL1_SOURCE_BOUNDING.md`](PL1_SOURCE_BOUNDING.md).
- Real-input diagnostics bound 14,212 entries with zero source mismatches and
  matched 13,700 planned rows exactly; one known token-count quarantine remains.
- Raw pointer/stream candidates are not speaker ownership evidence. Without
  explicitly validated links, speaker labels remain unresolved. Raw diagnostics
  are preserved under `diagnostics/pl1/` with provisional-only warnings.
- Provisional `reading/` output (including the historical `reading/pl1-after/`
  snapshot), ZIPs, stale patch plans and quarantine files are included only as
  unaccepted handoff artifacts. No PL1 patch, image or PCSX2 runtime validation
  is claimed; ISO binaries remain excluded.

### Translator package

- Current package: **v25**, Japanese → Polish only, with
  **204 scenes / 99,199 lines** and **97,804 `PL:` slots**
  (68,220 scenes + 29,584 views). `widoki.zip/00_narracje_prologu.md` contains
  all 28 identified `MtV_ProS.BIN` `rawt` fields as 19 elements with `JP:` and
  `PL:` fields.
- Current instructions: `../build/plik_dla_tlumacza/README.md`.
- Current measured limits and delivery receipts: [`LIMITY_Z.md`](LIMITY_Z.md),
  latest section **§31** (package v25 is measured there). Earlier sections are the measurement history,
  including the superseded v4-era slot limits and open-item list.
- Scene relocation and the scene importer were tested in the sandbox. View
  support is partial: mech names have a COMPDATA importer; other view surfaces
  still need their own apply path, including a dedicated `MtV_ProS.BIN`
  importer. A complete translated ISO has not been runtime-validated.

### Polish font

- Font kit **v5** was confirmed by the owner in **PCSX2 on 2026-12-28**: the
  pangram rendered on the Rand route, all 18 Polish letters worked, and the
  Ó/Ą clipping was fixed.
- This confirms the **dialogue path**. The menu/bold path was not separately
  screenshotted, and this is not a full-translation runtime claim. Full details
  and hashes: [`FONT_RESEARCH.md`](FONT_RESEARCH.md).

### HD textures — only accepted path

- **The imported external HD v1.4 implementation in `hd/` is the only correct
  and accepted path.** Earlier Arena attempts at raw-texture extraction failed
  and are historical; old D/Lanczos and other candidates are not active
  alternatives. The catalogue contains **6,457 entries** (2,522 portraits,
  1,883 mechs, 217 battle portraits, 696 cut-ins, 366 UI and 773 battle
  backgrounds).
- This implementation contains the **corrected D = Real-ESRGAN Anime 6B ONNX
  x4** upscaling, including additional upscaling of artwork edges at joins
  with transparent backgrounds and model-scaled alpha. Optional ncnn/Vulkan is
  part of the same implementation. See [`KODOWANIE_TEKSTUR.md`](KODOWANIE_TEKSTUR.md)
  and [`HD_EXTERNAL_IMPORT_2026-12-30.md`](HD_EXTERNAL_IMPORT_2026-12-30.md).
- **Owner confirmation (2026-12-30):** the whole path was tested on Windows and
  PCSX2 with the game, works correctly, and the upscaling is visually accepted.
  Record this as `runtime_tested=true` and `owner_reported_game_test=true` for
  this accepted path; `independent_runtime_validation=false` because no
  independent PCSX2 test was run in this sandbox. `complete=false` applies only
  to an independent audit of the complete catalogue, not to the owner-reported
  runtime result.
- Sandbox checks: **14 focused tests OK; full suite 181 tests OK, 8 skipped**,
  plus a real ONNX smoke inference on synthetic input (2048×2048 output). No new
  candidates. See [`HD_ROADMAP.md`](HD_ROADMAP.md) and
  [`EXPERIMENT_LOG.md`](EXPERIMENT_LOG.md).

## Game files and workflow

The unpacked ISO is already on Google Drive in `SRW/SRWZ/rozpakowane ISO/`
(folder `1ujHDKXOlj_OtgY-A9i53JhS7Fuw14D1g`). Fetch only needed individual
files into ignored `google_drive/` or `local/`; never ask the owner to resend
them and never commit proprietary game binaries. Extracted text and non-binary
indices may be committed under the root policy. Record Drive IDs, sizes and
hashes before processing.

## Translation surface progress (2026-12-30)

Patch surfaces implemented and verified end-to-end in `tools/build_z_patch.py`
(one pass over the ISO, each member patched in memory, one patched ISO via
`iso_pack.patch_iso`). **All 9 surfaces are complete, wired and verified.**
A full build patches **10 ISO members** (including `SLPS_258.87`,
`MTV_PROS.BIN`, `MTVZKNKW.bin`) with readback OK on every surface.

- **STAGE.BIN** — 24,863 scene rows (PL2 plan); greedy relocation; verified.
- **COMPDATA.BN** — pool strings + pool quotes; repack preserves the 8848 B
  free reserve; verified.
- **SRVC.BIN/SEG** — 53,224 battle quotes byte-exact; size unchanged.
- **MAPNAME.BIN** — 195 map names in place; verified.
- **HSFC.BIN** — stage synopses; verified.
- **MTVZKNPT.BIN (ZKN)** — `CHAR`/`CHFN`/`CHNN` Polish names written; verified.
- **MTVZKNKW.BIN (KW)** — 52 WORD + 52 SRCE written, readback OK (PL2).
- **MTV_PROS.BIN** — 28 `rawt` fields across 14 records, readback OK.
- **SLPS_258.87 (ELF)** — boot ELF UI strings, in-place SJIS, readback OK.

**Self-contained patcher Deliverable** — `tools/build_z_deliverable.py` builds
`build/SRW_Z_PATCHER.zip` (39 files): `PATCHER.bat`/`PATCHER.ps1` launcher
(OE/Y style: double-click, locate ISO, verify manifest, write `*_PL.iso`),
`MANIFEST.txt` (SHA-256 of every file), the PL2 `plan/patch-plan.json`, all
13 `widoki/*.md`, and the vendored toolkit under `narzedzia/` (stdlib only,
**no external dependencies, no network**). The packaged patcher was run
against a real test ISO: **9/9 surfaces applied, 0 problems, patched ISO
readback OK**.

**Test suite, 2026-12-30 re-run** (local venv `.venv-test`, Python 3.11.2,
numpy/pillow/xxhash installed): **194 tests, 194 pass** (189 + 5 new
deliverable tests in `tests/test_z_deliverable.py`). The one historical
failure, `test_q18_robots.RealRecordTests.test_pool_can_be_repacked_without_changes`,
asserted a pre-measurement pool reserve of 22000 B against the actual Drive
`compdata.bn`, whose measured free reserve is **8848 B** (3,435 pool entries,
pool `0x61680–0x7ff00`, end `0x7dc70`, slack 116,208). The test was skipped
when the file was absent, so the stale expectation only surfaced once the real
file was fetched. **Fixed 2026-12-30**: the assertion now pins the measured
8848 B reserve, and the suite is fully green.

**Czytanki (reading editions)** — generator generalized for PL2
(`tools/build_pl1_reading.py`, 10 scenes → episodes 00–09, 24,863 rendered
lines, plan cross-checked); output built under `local/reading/pl2`.
**Holding per owner request**: Czytanki will be assembled in full OE format
and scope only after the patcher deliverable is delivered. The current build
is a skeleton, not the final OE-style package.

## Source documents

- Project instructions: `../AGENTS.md` and `../README.md`.
- Experiment history and exact evidence: [`EXPERIMENT_LOG.md`](EXPERIMENT_LOG.md).
- Prior art: [`PRIOR_ART.md`](PRIOR_ART.md).
- Text surfaces: [`TEXT_SURFACES.md`](TEXT_SURFACES.md).
- Texture decoding and validation limits: [`TEXTURE_PIPELINE.md`](TEXTURE_PIPELINE.md).
- Imported external HD format and catalogue: [`KODOWANIE_TEKSTUR.md`](KODOWANIE_TEKSTUR.md).
- External HD bundle receipt: [`HD_EXTERNAL_IMPORT_2026-12-30.md`](HD_EXTERNAL_IMPORT_2026-12-30.md).
- External patcher bundle receipt: [`PATCHER_EXTERNAL_IMPORT_2026-12-31.md`](PATCHER_EXTERNAL_IMPORT_2026-12-31.md).
- Current patcher and Czytanki: [`PATCHER.md`](PATCHER.md).

The old 2026-10-24 suspension, prototype-only font status and “no runtime
results” statements are historical context, not the current status. The dated
entries in `FONT_RESEARCH.md`, `LIMITY_Z.md` and `EXPERIMENT_LOG.md` preserve
that history without treating it as current.
