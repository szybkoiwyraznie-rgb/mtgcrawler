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
| `xbrz.py`, `xbrz_wrapper.cpp` | Builds and calls the vendored xBRZ C++17 implementation without SDL or a NEAREST fallback. |
| `gs_tables.py` | PCSX2 v2.9.144 GS swizzle/CLUT constants; provenance and GPL notices are in `THIRD_PARTY_NOTICES.md`. |

Texture-pipeline tests are synthetic and live in `../tests/test_srwz_pipeline.py`.
They require NumPy, Pillow and xxhash; xBRZ tests additionally require `g++` with
C++17 support. Build artifacts and all game inputs remain under ignored `local/`.

Owner-side kit sources (bat + patcher + Polish instructions) live in
[`../kit/`](../kit/). The patcher verifies source extent hashes, patches
only a `*_PLTEST` copy of the ISO, and logs everything to
`srwz_patch_log.txt`.

Still to come: the production patch kit (full translation package, all
text surfaces) once phases 1–2 close — see `../docs/STATUS.md`.
