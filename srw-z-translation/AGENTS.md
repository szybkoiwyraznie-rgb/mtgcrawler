# SRW Z project — agent instructions

Read the root [`../AGENTS.md`](../AGENTS.md) first (mandatory PR/checkpoint
workflow, multi-title rules), then this file, `README.md`, `docs/STATUS.md`,
the tail of `docs/LIMITY_Z.md` (currently **§31**; package v25 is measured there),
`docs/PATCHER.md`, `docs/HD_ROADMAP.md`, the latest font entries in `docs/FONT_RESEARCH.md`, and
the latest entries of `docs/EXPERIMENT_LOG.md`. For translator instructions also
read `build/plik_dla_tlumacza/README.md`.

## Patcher i Czytanki (2026-12-31)

Obowiązuje [`docs/PATCHER.md`](docs/PATCHER.md): `tools/srwz_build.py`, `tools/build_patcher_zip.py`,
`tools/build_czytanki.py`. Nie wracaj do `build_z_patch.py`, `build_z_deliverable.py`, `*_surface.py`
ani `build_pl1_reading.py`. Zmianę w patcherze sprawdzaj pełną budową z ISO i uruchomieniem w emulatorze.
Import z Drive (`srwz-patcher-v1.2.bundle`): [`docs/PATCHER_EXTERNAL_IMPORT_2026-12-31.md`](docs/PATCHER_EXTERNAL_IMPORT_2026-12-31.md).

## Accepted HD texture implementation (2026-12-30)

The owner supplied `srwz-hd-v1.4.bundle`; its work is imported under [`hd/`](hd/)
and is **the only accepted and correct HD texture path**. Earlier Arena attempts
at raw-texture extraction ended unsuccessfully and are historical, not active
alternatives. The imported implementation has a 6,457-entry catalogue, model
files and synthetic tests. Before using it read
[`docs/KODOWANIE_TEKSTUR.md`](docs/KODOWANIE_TEKSTUR.md) and
[`hd/CZYTAJ_TO.txt`](hd/CZYTAJ_TO.txt).

It contains the corrected D upscaling (Real-ESRGAN Anime 6B ONNX x4), including
additional upscaling of artwork edges at joins with transparent backgrounds and
model-scaled alpha; optional ncnn/Vulkan is part of the same implementation.
The owner reports that the whole path was tested on Windows and PCSX2 with the
game, works correctly, and is visually accepted. This is owner-reported runtime
evidence (`runtime_tested=true` and `owner_reported_game_test=true`), not an
independent sandbox PCSX2 test; see
[`docs/HD_EXTERNAL_IMPORT_2026-12-30.md`](docs/HD_EXTERNAL_IMPORT_2026-12-30.md)
and [`docs/EXPERIMENT_LOG.md`](docs/EXPERIMENT_LOG.md).

Do not restart the format search or use `tools/srwz_final.py` for this pack: earlier
Arena extraction attempts failed, and `tools/srwz_final.py` hashes `TWP`/`TRB`
pictures without undoing the PSMCT32 upload. Do not generate new candidates or
contact sheets.

## Scope and independence

- **SRW Z is the active project (2026-12-29).** Do not treat SRW Y as the
  current work target; SRW Y and SRW OE are separate projects. All SRW Z work
  stays under `srw-z-translation/`. Never mix another title's paths, hashes,
  packages or status notes into this project (and vice versa).
- There are two current tracks: the JP→PL translator package and the HD texture
  pipeline. Keep their validation claims separate.
- The only planned cross-project input is shared SRW terminology: import it
  later as a deliberate, documented glossary export — never reach silently into
  `srw-oe-translation/` internals.

## Game data handling (owner decision, updated 2026-12-29)

- The owner's `SLPS-25887` ISO (~3.7 GB) stays on the owner's PC. **Never ask
  for it, download it to the sandbox, or commit it.** The full unpacked ISO is
  already on Drive — `SRW/SRWZ/rozpakowane ISO/` (folder id
  `1ujHDKXOlj_OtgY-A9i53JhS7Fuw14D1g`, parent folder `SRWZ` =
  `1HnENcLdKxc_2j3k5CBewUhyvYrXFhKl0`). **Check this location before saying
  that game files are missing.**
- Contents measured 2026-12-29:

  | file | size | md5 |
  |---|---|---|
  | `SLPS_258.87` (boot ELF) | 3 471 624 B | `6789e0507c6180c7253a7984b93885bc` |
  | `IOPRP310.IMG` | 278 353 B | `101e423a9b898a22de8978a0ecc4355d` |
  | `SYSTEM.CNF` | 57 B | `c38ed2304a28d073d74bd774fed9be41` |
  | `vmap.dat` | 3 072 B | `43e02bfc9bd041c270d64b0584a8a21c` |
  + directories `DATA`, `EFF`, `HEDBDY`, `KURODATA`, `MAP`, `AID_DATA`,
  `MODULES`, `btl`.

  Fetch with the `google_drive` connector: `list_files` with
  `q="'<folder id>' in parents"`, then `download_file`. Downloads land in
  `<workspace>/google_drive/` or the project's ignored `local/`; neither is
  committed. Record Drive ID, size and SHA-256 (or MD5 where the receipt uses
  it) in `docs/EXPERIMENT_LOG.md` or a receipt before use. Work on individual
  extracted files rather than the whole ISO and download only what a step needs.
- **Git boundary:** proprietary game binaries (ISO/EDAT/CPK/BIN/DAT/PBP, game
  containers, saves, screenshots and derived builds) stay out of Git. Extracted
  game **text** and non-binary indices are allowed and expected when they are
  needed for translation or reproducible tooling, following the root owner
  decision. Proprietary game data belongs only in ignored storage/Drive, never
  in GitHub; a Drive upload is not a substitute for committing repository-
  eligible code and documentation.
- Deliverables that touch the real image are owner-side kits (`PATCH.bat` +
  tools + translation package). The kit must write a **new** image and never
  modify the owner's original in place; it should print/keep logs and hashes the
  owner can send back.
- Runtime claims require owner evidence (PCSX2 screenshots/logs). Label
  everything else confirmed / hypothesis / unknown. Owner-reported evidence is
  not the same as an independent sandbox runtime test.

## Upstream (retro-trans) rules

- `vendor/retro-trans/` is pinned at commit
  `fed4c8b910028e964c5c6de87b2d58b3b92628b9` (MIT; see its `LICENSE` and
  `PROVENANCE.md`). **Do not edit vendored files in place.** Put our
  wrappers/adapters in `tools/`; if a vendored file ever must change, record the
  patch and reason in `PROVENANCE.md` in the same commit.
- Import further upstream tools only when a step needs them, after the same
  audit (dependency closure; no personal absolute paths; no embedded translated
  text we would end up reusing). `analysis/` (including the English script) is
  fetched pinned only when building translator views, with hashes recorded.
- The Polish translation is written fresh from Japanese. The current translator
  package is **JP→PL only**: the owner removed the English retro-trans reference
  column in package v7. Do not reintroduce an EN column or use English translated
  phrasing as a source unless the owner explicitly requests it. Prior-art format
  knowledge is allowed; copied translated text is not.

## Current technical gates

- The translator package is already **v25**, not a phase-1 prototype. Preserve
  its numbering, Japanese source text and per-element `limit:` rules. The
  `widoki.zip/00_narracje_prologu.md` member must retain all 28 identified
  `MtV_ProS.BIN` `rawt` fields as 19 JP/PL narrative elements. Scene
  limits are display budgets with relocation for longer Polish lines; battle
  quotes retain their byte budgets and the measured 42-column/maximum-3-line
  rule. The quote measurements remain in §29; the complete ProS/v25 receipt is
  in `docs/LIMITY_Z.md` §31.
- The scene importer and relocation were sandbox-tested, but a full translated
  ISO is not runtime-validated. View support is partial: `apply_pl_robots.py`
  handles mech names through the COMPDATA pool; other view surfaces still need
  their own apply path, including a dedicated `MtV_ProS.BIN` importer. Do not
  claim that all views are writable yet.
- The Polish font kit v5 was **owner-confirmed in PCSX2 on 2026-12-28** for the
  dialogue path, including the Ó/Ą clipping fix. The menu/bold path remains
  unscreenshotted; keep that distinction. Font work is done on a copy of the
  extracted `SLPS_258.87`, never the original.
- For HD textures, the imported `hd/` implementation is **the only accepted
  path**. It uses the corrected D = Real-ESRGAN Anime 6B ONNX x4 upscaling,
  including additional upscaling of artwork edges at joins with transparent
  backgrounds and model-scaled alpha. The owner reports a successful full
  Windows/PCSX2 game test and visual acceptance: `runtime_tested=true` and
  `owner_reported_game_test=true` as owner-reported evidence, while
  `independent_runtime_validation=false`. `complete=false` applies only to an
  independent audit of the full 6,457-entry catalogue. Do not generate new
  candidates or contact sheets.
- No translation production gate from the 2026-10-24 phase-1 plan is still
  outstanding in the same form: the package exists. Remaining gates are the
  specific unvalidated surfaces and runtime checks listed above, not a request
  to repeat the old prototype work.
