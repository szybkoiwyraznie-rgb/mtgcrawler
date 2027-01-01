# Our tools

Project-owned tools. The pinned upstream retro-trans tools live in
[`../vendor/retro-trans/tools/`](../vendor/retro-trans/tools/) and are not
edited in place (see `../vendor/retro-trans/PROVENANCE.md`); our tools
import or drive them.

| Tool | Job |
|---|---|
| `gen_pl_atlas.py` | Renders the 96-glyph half-width atlas (DejaVu Sans Mono Bold 16 px, 12×24, 2bpp, 72 B/glyph) without bbox-squeezing. Needs Pillow; the committed `srwz_atlas_pl.bin` is what the patcher uses. |
| `pl_font_codes.json` | Generated code/encoding assignments (regular/bold private codes, reserved dialogue bytes). Prototype freeze candidate — see `../docs/FONT_RESEARCH.md`. |
| `patch_hwfont_pl.py` | Polish extension of the vendored hwfont patcher (imported as a library): NART=87/NGLYPH=174, Polish setText-table entries, cave PT_LOAD extended 6,320 → 8,192 B. Input: ELF already processed by vendored `patch_renderer.py`. |
| `build_test_kit.py` | Assembles the owner P3 font-test kit zip in `local/dist/` (hash-pins the atlas; fails on drift). |
| `srwz_texture.py` | Structural TIM2/BanLZ parsing, explicit indexed/direct-color previews for PSMT4/PSMT8, PSMT8H, PSMT4HL/HH and PSMCT16/24/32, PCSX2-style GS/CLUT hashes and replacement names. Base-image, tightly packed payloads only; mip/region and runtime associations remain unvalidated. |
| `srwz_pipeline.py` | Local one-picture extraction, manifest, genuine xBRZ scaling and optional transparent canvas padding. See `../docs/TEXTURE_PIPELINE.md`. |
| `iso9660.py`, `srwz_batch.py` | Read-only ISO9660/directory inventory and batch TIM2/BanLZ extraction, explicit candidates, dry-run and PCSX2 candidate names; selected D and historical xBRZ paths are explicit. |
| `srwz_realesrgan.py` | Selected D = Real-ESRGAN Anime 6B ONNX x4, model-hash verification, bounded tiling and independent Lanczos alpha; no silent scaler fallback. |
| `srwz_final.py` | Fixed-D owner entry point: default aspect-preserving 3840 px width, no contact sheet and no historical scaler/canvas override. |
| `srwz_extras.py` | Operator-curated category maps, explicit image→CLUT associations, contact sheets and picture-level coverage/reject ledgers; never infers runtime associations. |
| `build_hd_kit.py` | Builds and verifies the self-contained Windows D installer ZIP in ignored `local/dist-d/`; includes no game data. |
| `hash_file.py` | Streaming SHA-256 helper used by the owner-side BAT. |
| `xbrz.py`, `xbrz_wrapper.cpp` | Historical xBRZ reference implementation; it is not a fallback in the fixed-D owner entry point. |
| `gs_tables.py` | PCSX2 v2.9.144 GS swizzle/CLUT constants; provenance and GPL notices are in `THIRD_PARTY_NOTICES.md`. |

Texture-pipeline tests are synthetic and live in `../tests/test_srwz_pipeline.py`;
explicit metadata/coverage tests are in `../tests/test_srwz_extras.py`, and
selected-D tests are in `../tests/test_srwz_realesrgan.py`. They require NumPy,
Pillow and xxhash; xBRZ tests additionally require `g++` with C++17 support.
Build artifacts and all game inputs remain under ignored `local/`.

Owner-side kit sources (bat + patcher + Polish instructions) live in
[`../kit/`](../kit/). The patcher verifies source extent hashes, patches
only a `*_PLTEST` copy of the ISO, and logs everything to
`srwz_patch_log.txt`. The separate HD kit contains `INSTALUJ_HD.bat`, the
selected D ONNX model, historical xBRZ reference files and offline CPython
3.10–3.14 Windows x64 wheels; its BAT installs dependencies with `--no-index`
and invokes the fixed-D `srwz_final.py` entry point. See `../kit/README_HD.txt`
and `../kit/WHEELS.md`. The HD kit is local extraction/scaling, not runtime
validation or a claim of complete texture coverage.

The translator package is now **v25** (JP→PL only), including the complete
identified `MtV_ProS.BIN` narration; see
`../build/plik_dla_tlumacza/README.md` and `../docs/LIMITY_Z.md` §31. A full
all-surface production patch kit and complete runtime validation remain open —
see `../docs/STATUS.md`. The selected HD pipeline is D; xBRZ is historical
reference only.

## Translator package

| Tool | Job |
|---|---|
| `build_translator_package.py` | Builds the whole translator package (`build/plik_dla_tlumacza.zip`: `README.md` + `sceny.zip` + `widoki.zip`, `VERSION` at the top of the file). Extracts every `rawt` field from `MtV_ProS.BIN`; needs the owner's extracted game files in the ignored `local/inputs/data/`. |
| `repack_translator_package.py` | Mechanical correction of an already built package with the current rules (token lines, measured name limits, README), for when the game inputs are not on disk. Idempotent; `--write` rewrites the zips. |
| `apply_pl_translation.py` | Importer: validates a returned `PL:` file and writes it into the game files (relocation for longer stage lines). |
| `compdata_pool.py` | COMPDATA string-pool repack: lays the pool out again on the 8-byte grid, rewrites every absolute pointer, carries over the real "stray" pointers (padding = empty string, mid-string = shortened label) and verifies by reading back. Refuses instead of guessing. |
| `apply_pl_robots.py` | First view importer: writes the filled `PL:` mech names from `03_roboty.md` into a copy of `compdata.bn` (pool repacked, menu encoding, banlz recompress, readback check). `--check` = dry run. |
| `measure_limits_z.py` | Measures the on-screen limits from the game files (results in `../docs/LIMITY_Z.md`). |
