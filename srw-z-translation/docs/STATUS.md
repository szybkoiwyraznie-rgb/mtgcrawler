# SRW Z (Polish) — current status

**Status: ACTIVE (2026-12-30).** The owner's 2026-10-24 suspension note is
historical and has been superseded. SRW Z is the active project; SRW Y is a
separate completed translation project.

## Current work tracks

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

### HD textures

- The previously selected pipeline remains **D = Real-ESRGAN Anime 6B ONNX x4**
  for mechs and portraits, with independently Lanczos-scaled alpha. xBRZ is
  historical reference material, not the selected fallback. The earlier target
  was approximately 4–5 thousand bitmaps from the Korean mech list plus
  separately verified portraits, not all 10,112 detected pictures.
- **Imported external HD v1.4 (2026-12-30):** `hd/` now contains the
  owner-supplied v1.3 extractor/upscaler and a **6,457-entry catalogue**
  (2,522 portraits, 1,883 mechs, 217 battle portraits, 696 cut-ins, 366 UI and
  773 battle backgrounds). It uses the same ONNX model
  (`497d31b6…0818a7`), but scales alpha with the model and optionally uses
  ncnn/Vulkan. This is an additional implementation, not an automatic replacement
  for D. See [`KODOWANIE_TEKSTUR.md`](KODOWANIE_TEKSTUR.md) and
  [`HD_EXTERNAL_IMPORT_2026-12-30.md`](HD_EXTERNAL_IMPORT_2026-12-30.md).
- Sandbox validation of the import: **14 focused tests OK; full suite 181 tests
  OK, 8 skipped**, plus a real ONNX smoke inference on synthetic input
  (2048×2048 output). No real owner ISO, Windows BAT or independent PCSX2 test
  was run here. Owner-reported game results are recorded separately in
  [`EXPERIMENT_LOG.md`](EXPERIMENT_LOG.md).
- Keep `complete=false` and `runtime_validated=false` until the corresponding
  real evidence exists. Adoption of the external pipeline requires an explicit
  owner decision. Do not generate more candidate packages. See
  [`HD_ROADMAP.md`](HD_ROADMAP.md) and
  [`HD_D_KIT_SMOKE_2026-12-28.md`](HD_D_KIT_SMOKE_2026-12-28.md).

## Game files and workflow

The unpacked ISO is already on Google Drive in `SRW/SRWZ/rozpakowane ISO/`
(folder `1ujHDKXOlj_OtgY-A9i53JhS7Fuw14D1g`). Fetch only needed individual
files into ignored `google_drive/` or `local/`; never ask the owner to resend
them and never commit proprietary game binaries. Extracted text and non-binary
indices may be committed under the root policy. Record Drive IDs, sizes and
hashes before processing.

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
