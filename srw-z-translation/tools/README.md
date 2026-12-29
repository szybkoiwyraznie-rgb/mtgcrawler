# Our tools

Project-owned tools. The pinned upstream retro-trans tools live in
[`../vendor/retro-trans/tools/`](../vendor/retro-trans/tools/) and are not
edited in place (see `../vendor/retro-trans/PROVENANCE.md`); our tools
import or drive them.

| Tool | Job |
|---|---|
| `gen_pl_atlas.py` | Renders the 87-glyph half-width atlas (69 upstream Latin + 18 Polish) from one TrueType font at identical metrics (12×24, 2bpp, 72 B/glyph) + preview sheet + assignments JSON. Needs Pillow. |
| `pl_font_codes.json` | Generated code/encoding assignments (regular/bold private codes, reserved dialogue bytes). Prototype freeze candidate — see `../docs/FONT_RESEARCH.md`. |
| `patch_hwfont_pl.py` | Polish extension of the vendored hwfont patcher (imported as a library): NART=87/NGLYPH=174, Polish setText-table entries, cave PT_LOAD extended 6,320 → 8,192 B. Input: ELF already processed by vendored `patch_renderer.py`. |
| `build_test_kit.py` | Assembles the owner P3 font-test kit zip in `local/dist/` (hash-pins the atlas; fails on drift). |
| `srwz_texture.py` | Structural TIM2/BanLZ parsing, explicit indexed/direct-color previews for PSMT4/PSMT8, PSMT8H, PSMT4HL/HH and PSMCT16/24/32, PCSX2-style GS/CLUT hashes and replacement names. Base-image, tightly packed payloads only; mip/region and runtime associations remain unvalidated. |
| `srwz_pipeline.py` | Local one-picture extraction, manifest, genuine xBRZ scaling and optional transparent canvas padding. See `../docs/TEXTURE_PIPELINE.md`. |
| `iso9660.py`, `srwz_batch.py` | Read-only ISO9660/directory inventory and batch TIM2/BanLZ extraction, explicit candidates, dry-run and PCSX2 candidate names. |
| `srwz_extras.py` | Operator-curated category maps, explicit image→CLUT associations, contact sheets and picture-level coverage/reject ledgers; never infers runtime associations. |
| `build_hd_kit.py` | Builds and verifies the self-contained Windows HD installer ZIP in ignored `local/dist/`; includes no game data. |
| `hash_file.py` | Streaming SHA-256 helper used by the owner-side BAT. |
| `xbrz.py`, `xbrz_wrapper.cpp` | Builds, caches and calls the vendored xBRZ C++17 implementation without SDL or a NEAREST fallback; the Windows kit bundles its DLL. |
| `gs_tables.py` | PCSX2 v2.9.144 GS swizzle/CLUT constants; provenance and GPL notices are in `THIRD_PARTY_NOTICES.md`. |

Texture-pipeline tests are synthetic and live in `../tests/test_srwz_pipeline.py`;
explicit metadata/coverage tests are in `../tests/test_srwz_extras.py`.
They require NumPy, Pillow and xxhash; xBRZ tests additionally require `g++` with
C++17 support. Build artifacts and all game inputs remain under ignored `local/`.

Owner-side kit sources (bat + patcher + Polish instructions) live in
[`../kit/`](../kit/). The patcher verifies source extent hashes, patches
only a `*_PLTEST` copy of the ISO, and logs everything to
`srwz_patch_log.txt`. The separate HD kit contains `INSTALUJ_HD.bat`, a
Windows x64 xBRZ DLL and offline CPython 3.10–3.14 Windows x64 wheels; its
BAT installs dependencies with `--no-index`. See `../kit/README_HD.txt` and
`../kit/WHEELS.md`. The HD kit is candidate extraction, not runtime validation.

Still to come: the production patch kit (full translation package, all
text surfaces) once phases 1–2 close — see `../docs/STATUS.md`.
