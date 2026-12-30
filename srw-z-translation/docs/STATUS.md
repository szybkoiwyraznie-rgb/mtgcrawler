# SRW Z (Polish) — current status

**Status: ACTIVE (2026-12-30).** The owner's 2026-10-24 suspension note is
historical and has been superseded. SRW Z is the active project; SRW Y is a
separate completed translation project.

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
`iso_pack.patch_iso`):

- **STAGE.BIN** — 13,700 scene rows; greedy relocation; verified.
- **COMPDATA.BN** — 2,986 pool strings (+313 pool quotes); 144,990 → 150,239 B.
- **SRVC.BIN/SEG** — 53,224 battle quotes byte-exact; size unchanged.
- **MAPNAME.BIN** — 53/53 map names in place; 49,920 B unchanged.
- **HSFC.BIN** — 72 synopsis lines → 84 writes; 250,112 → 249,843 B.
- **MTVZKNPT.BIN (ZKN)** — 411 `CHAR` records; 411 `CHFN` + 300 `CHNN`
  Polish names written (full spelling, menu-encoded, records rebuilt +
  recompressed); 293,696 → 292,011 B; readback OK. Source:
  `00_postacie.md` (`[Postać]`→`CHFN`, `[Alias]`→`CHNN`). `KW` and `Rt`
  encyclopedia archives have no translation source yet.

Remaining surfaces: **SLPS_258.87** (boot ELF UI strings, in-place SJIS) and
**MtV_ProS.BIN** (opening narration, 28 `rawt` → 19 narrative elements;
writer unimplemented). After those: full real-ISO build, verify, self-contained
deliverable + czytanki, upload to Drive.

**Test suite, 2026-12-30 re-run** (local venv `.venv-test`, Python 3.11.2,
numpy/pillow/xxhash installed): 189 tests, 188 pass, 1 failure. The single
failure is `test_q18_robots.RealRecordTests.test_pool_can_be_repacked_without_changes`
(`AssertionError: 8848 not greater than or equal to 22000`), which is stale:
it asserts a pre-measurement pool reserve (22000 B) against the actual Drive
`compdata.bn`, whose measured free reserve is 8848 B with 3,435 pool entries
(pool `0x61680–0x7ff00`, end `0x7dc70`, slack 116,208). The test was skipped
when the file was absent, so the stale expectation only surfaced once the real
file was fetched. Reported to the user; not yet changed.

## Source documents

- Project instructions: `../AGENTS.md` and `../README.md`.
- Experiment history and exact evidence: [`EXPERIMENT_LOG.md`](EXPERIMENT_LOG.md).
- Prior art: [`PRIOR_ART.md`](PRIOR_ART.md).
- Text surfaces: [`TEXT_SURFACES.md`](TEXT_SURFACES.md).
- Texture decoding and validation limits: [`TEXTURE_PIPELINE.md`](TEXTURE_PIPELINE.md).
- Imported external HD format and catalogue: [`KODOWANIE_TEKSTUR.md`](KODOWANIE_TEKSTUR.md).
- External bundle receipt: [`HD_EXTERNAL_IMPORT_2026-12-30.md`](HD_EXTERNAL_IMPORT_2026-12-30.md).

The old 2026-10-24 suspension, prototype-only font status and “no runtime
results” statements are historical context, not the current status. The dated
entries in `FONT_RESEARCH.md`, `LIMITY_Z.md` and `EXPERIMENT_LOG.md` preserve
that history without treating it as current.
