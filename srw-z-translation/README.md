# SRW Z — Polish fan translation (active project)

> **Active project as of 2026-12-30.** The owner's suspension note from
> 2026-10-24 is historical and has been superseded. SRW Z is not SRW Y; SRW Y
> is a separate, already completed translation project and is not the target
> of routine SRW Z updates.

## Patcher i Czytanki (2026-12-31)

`python tools/build_patcher_zip.py` buduje samodzielną paczkę patchera ISO (`PATCH.bat`, układ jak w SRW OE),
a `python tools/build_czytanki.py` ZIP z Czytankami (skład i układ jak w SRW OE i SRW Y). Zasady działania,
pomiary i granice sprawdzenia: [`docs/PATCHER.md`](docs/PATCHER.md). Pokwitowanie importu v1.2:
[`docs/PATCHER_EXTERNAL_IMPORT_2026-12-31.md`](docs/PATCHER_EXTERNAL_IMPORT_2026-12-31.md).
Uwagi niżej o braku importerów widoków i pełnego ISO są starsze i już nieaktualne.

## Current state (2026-12-30)

There are two active work tracks in this directory:

1. **Japanese → Polish translator package, v25.** The current package contains
   **204 scenes / 99,199 dialogue and narration lines** and
   **97,804 `PL:` slots** (68,220 in scenes + 29,584 in views). It contains the
   Japanese source text and space for Polish; the English retro-trans column
   was removed by the owner's later decision. `widoki.zip/00_narracje_prologu.md`
   includes all 28 identified `MtV_ProS.BIN` `rawt` fields as 19 JP/PL narrative
   elements. The package instructions are in
   [`build/plik_dla_tlumacza/README.md`](build/plik_dla_tlumacza/README.md).
   The current limits and delivery receipt are in
   [`docs/LIMITY_Z.md`](docs/LIMITY_Z.md), especially **§31 (v25)**; the Drive
   delivery is `SRWZ/plik_dla_tlumacza_v25.zip`.
2. **HD textures — the only accepted path.** The owner supplied
   `srwz-hd-v1.4.bundle`; its work is imported under `hd/` as the **only correct
   and accepted HD implementation**, with a 6,457-entry catalogue. Earlier Arena
   attempts at raw-texture extraction failed and are historical, not alternative
   active paths. This implementation contains the corrected **D = Real-ESRGAN
   Anime 6B ONNX x4** upscaling, including additional upscaling of artwork edges
   at joins with transparent backgrounds and model-scaled alpha; optional
   ncnn/Vulkan is part of the same implementation. The owner reports a successful
   full Windows/PCSX2 game test and visual acceptance. See
   [`docs/HD_ROADMAP.md`](docs/HD_ROADMAP.md),
   [`docs/D_VISUAL_SELECTION_2026-12-28.md`](docs/D_VISUAL_SELECTION_2026-12-28.md)
   and [`docs/HD_EXTERNAL_IMPORT_2026-12-30.md`](docs/HD_EXTERNAL_IMPORT_2026-12-30.md).

### Validation boundaries

- The Polish font was **confirmed by the owner in PCSX2 on 2026-12-28** after
  font kit v5: the pangram rendered on the Rand route, all 18 Polish letters
  worked, and the Ó/Ą clipping was fixed. This confirms the **dialogue path**;
  the menu/bold path was not separately screenshotted. It does not confirm a
  complete translated ISO or every text surface. Details:
  [`docs/FONT_RESEARCH.md`](docs/FONT_RESEARCH.md).
- The scene importer and relocation were tested in the sandbox, but a full
  translated patch has not been runtime-validated. View importers are partial:
  mech names have a `compdata.bn` importer; the other view surfaces still need
  their own apply path, including a dedicated `MtV_ProS.BIN` importer. Do not
  turn a sandbox test into a runtime claim.
- For the accepted `hd/` implementation, sandbox checks are **14 focused tests
  OK; full suite 181 tests OK, 8 skipped**, plus a real ONNX smoke inference on
  synthetic input (2048×2048 output). The owner reports a successful full
  Windows/PCSX2 game test and visual acceptance: `runtime_tested=true` and
  `owner_reported_game_test=true` as owner-reported evidence for this accepted
  path, with `independent_runtime_validation=false`. No independent audit of
  the complete 6,457-entry catalogue was performed here;
  `complete=false` applies only to that separate audit. No new candidates.

## Accepted external HD v1.4 (2026-12-30)

[`hd/`](hd/) contains the owner-supplied v1.3 extractor and upscaler — **the
only accepted HD path**, not an additional alternative — with a
**6,457-entry catalogue**: 2,522 dialogue portraits, 1,883 mech sheets, 217
battle portraits, 696 cut-ins, 366 UI sheets and 773 battle backgrounds. The
catalogue records source offsets and PCSX2 name hashes; it is not a generated
runtime coverage claim. Start with [`hd/CZYTAJ_TO.txt`](hd/CZYTAJ_TO.txt); the
format and validation boundaries are in
[`docs/KODOWANIE_TEKSTUR.md`](docs/KODOWANIE_TEKSTUR.md). The source bundle and
its hashes are recorded in
[`docs/HD_EXTERNAL_IMPORT_2026-12-30.md`](docs/HD_EXTERNAL_IMPORT_2026-12-30.md).

## Game and edition

- **Game:** Super Robot Wars Z (Super Robot Taisen Z), PlayStation 2.
- **Edition:** original Japanese release **`SLPS-25887`** (owner's copy),
  identified by `SLPS_258.87` (3,471,624 B, md5
  `6789e0507c6180c7253a7984b93885bc`).
- **Game files are already on Drive:** the full unpacked ISO is in
  `SRW/SRWZ/rozpakowane ISO/` (folder id
  `1ujHDKXOlj_OtgY-A9i53JhS7Fuw14D1g`, parent `SRWZ`). Fetch only the files a
  step needs with the `google_drive` connector (`list_files` + `download_file`);
  downloads go to git-ignored `google_drive/` or `local/`. Inventory and hashes
  are in [`AGENTS.md`](AGENTS.md) § “Game data handling”. **Do not ask the owner
  for the game files and do not report them as missing before checking that
  folder.**
- **Goal:** a Polish fan translation written fresh from the Japanese original,
  plus the separately scoped HD texture pack for PCSX2.

## How we work

The disc image (~3.7 GB) **never enters the sandbox or this repository**. It
stays with the owner. Analysis and tool development use individual extracted
files, with Drive IDs, sizes and SHA-256/MD5 receipts recorded before use.
Owner-side kits write a **new** image and never modify the original in place.
Runtime evidence (PCSX2 screenshots, logs and hashes) comes from the owner and
is labelled as owner-reported evidence.

The upstream tools address the main script as a contiguous extent —
`DATA/STAGE.BIN` at LBA 1651029, 3,910,128 bytes. The extracted owner file has
that size, which made the sandbox extract → edit → apply → verify round-trip
possible on a sparse virtual image. Later work added display-limit relocation
for longer Polish scene lines; see `docs/LIMITY_Z.md` §§12 and 29.

## Documentation map

| Path | What it is for |
|---|---|
| `AGENTS.md` | project-specific working rules and current gates |
| `docs/STATUS.md` | concise current status; the old suspension note is history |
| `docs/PL1_SOURCE_BOUNDING.md` | PL1 source-bound tools, validation results and distribution blockers |
| `docs/LIMITY_Z.md` | measured text limits and package delivery receipts; latest section is **§31** (package v25) |
| `build/plik_dla_tlumacza/README.md` | instructions for the current translator package |
| `docs/FONT_RESEARCH.md` | font design, kits and owner-confirmed PCSX2 results |
| `docs/HD_ROADMAP.md` | accepted HD path and historical D pipeline notes |
| `docs/KODOWANIE_TEKSTUR.md` | imported external HD v1.4 format, catalogue and validation notes |
| `docs/HD_EXTERNAL_IMPORT_2026-12-30.md` | source bundle receipt, import scope and sandbox test results |
| `docs/TEXTURE_PIPELINE.md` | decoding, naming and validation boundaries for textures |
| `docs/EXPERIMENT_LOG.md` | dated tests, hashes, negative results and receipts |
| `docs/PRIOR_ART.md` | retro-trans survey and reuse policy |

## Prior art and layout

We build on the MIT-licensed
[retro-trans/SRW-Z](https://github.com/retro-trans/SRW-Z) project. An audited
core of its toolchain and docs is vendored, pinned at commit `fed4c8b…`, under
[`vendor/retro-trans/`](vendor/retro-trans/) with `LICENSE` and
`PROVENANCE.md`; do not edit vendored files in place.

The project owns `tools/`, `kit/`, `tests/`, the translator package in
`build/` and documentation in `docs/`. `local/`, `google_drive/` and generated
HD deliverables are ignored and must not be committed. No proprietary game
binaries, screenshots or derived game builds are distributed; every patch is
applied to the owner's own legally obtained copy. Not affiliated with Bandai
Namco.
