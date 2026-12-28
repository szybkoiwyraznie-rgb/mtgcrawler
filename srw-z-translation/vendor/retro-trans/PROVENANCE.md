# Vendored upstream: retro-trans/SRW-Z

- **Source:** https://github.com/retro-trans/SRW-Z
- **Pinned commit:** `fed4c8b910028e964c5c6de87b2d58b3b92628b9`
  ("Document SRW Z English v0.9.88 release")
- **Imported:** 2026-10-24, into `srw-z-translation/vendor/retro-trans/`
- **License:** MIT (see `LICENSE` in this directory; upstream scope covers
  the tools, docs and the English text data in their `analysis/`).
- **Local modifications at import:** none — files are byte-pinned copies.
  Only `README.md` was renamed to `UPSTREAM_README.md` to avoid clashing
  with project documentation.

## Imported paths (22 files, 225,346 B; two batches, 2026-10-24)

- `tools/` — batch 1: the 7-file dependency closure of the script
  pipeline (66,772 B): `extract_script.py`, `apply_script.py`,
  `verify_pointers.py`, `scan_visible_defects.py`, `build_compare.py`,
  `banlz.py`, `rewrap_dialogue.py`. Batch 2 (font track, 45,258 B):
  `patch_renderer.py` (19,463 B), `patch_hwfont.py` (21,887 B),
  `patch.py` (3,908 B) — stdlib-only except `patch.py` → `patch_hwfont`;
  imported after the owner chose the ambitious half-width font route
  (see `../../docs/FONT_RESEARCH.md`).
- `docs/` — all 9 upstream documents (`BASE_RULES.md`, `CUSTOM_FONT.md`,
  `DEBUGGER_TRACE.md`, `FINDINGS.md`, `LZ_FORMAT.md`, `RENDERER.md`,
  `STANDARD_RELEASES.md`, `TECHNICAL.md`, `VWF.md`).
- `LICENSE`, `TRANSLATING.md`, `UPSTREAM_README.md`.

## Deliberately not imported

- The remaining upstream tools (~269 Python one-offs + 6 PowerShell
  helpers): many embed English string data, and three contain the
  upstream author's personal absolute Windows paths
  (`build_texture_pack.py`, `gen_intro_cards.py`, `zkn_deepseek.py`).
- `analysis/` (~26 MB, incl. `english_script.json`, `glossary.json`):
  fetched pinned only when translator views are built (phase 2), with
  hashes recorded in `../../docs/EXPERIMENT_LOG.md`.

## Batch 3 (documented retroactively 2026-12-28)

Files below were present in the tree by 2026-12-28 without a provenance
entry (previous agent session). Audited and recorded here 2026-12-28;
contents are byte-pinned copies from the same commit `fed4c8b…`
(verify with `sha256sum` against the table). This batch brings the
vendor tree to 28 files / 264,579 B.

| file | bytes | SHA-256 |
|---|---|---|
| `tools/pool.py` | 8,493 | `bbbca468d723b71a58e9b818b11a0a4a0a3c906b961b0ab0944a2d8d7246c84a` |
| `tools/apply_pool.py` | 4,459 | `a4b812a73ecb7c5fb2ebdba92cf7260785881198675bb1360abc19ca30c59c9c` |
| `tools/srvc.py` | 4,898 | `eee5e0b7d949333be08bdb8d06a1e3e954b7474ecbd021cb3b27723f706f7795` |
| `tools/srvc_apply.py` | 16,015 | `49845615a22da3c1059b3019b18c10786ba62f1b61892542a7d66e0285bf6565` |
| `tools/srvclib.py` | 1,134 | `5cdfa79e098c6f9314dff075357eaaa4a318f80cdb9c3e23e205bfc4b540d2b8` |
| `tools/zkn.py` | 4,234 | `78cd5bbf1c9010646423f4de9d24c8b52f09611c3bfde8f8a61a0191ec43252e` |

Audit notes (dependency closure):

- `pool.py` + `apply_pool.py`: COMPDATA string-pool repack. Closure is
  `banlz` + `pool` + `patch.encode` (all vendored). `apply_pool.py`
  docstring references upstream `patch_compdata.py`, which is NOT
  vendored and is not needed for the repack step itself.
- `srvc.py`: SRVC.BIN/.SEG parser/rebuilder, stdlib only. Used by
  `tools/measure_limits_z.py`.
- `srvc_apply.py`: **incomplete closure — not runnable as vendored.**
  It imports `srvc_fit`, `srvc_records`, `srvc_work` (none vendored)
  and hardcodes `WORK = r"E:\Projects\SRW Z\_work"`. Kept for its
  documented invariant (SRVC replacements must match the JP byte
  length exactly — see `docs/LIMITY_Z.md` §2). Do not wire it into any
  kit until the closure is imported and audited.
- `srvclib.py`: standalone ISO9660 file reader (stdlib only).
- `zkn.py`: MtVZkn* encyclopedia chunk reader/writer (stdlib only).

`verify_pointers.py` (SHA-256
`47a6ee0753f6ec5e03cfd4d1233bd193120ae51930da0025560c715e5bd2c186`)
was already part of batch 1; listed here only for the hash record.

## Rules

- Do not edit vendored files in place. Our adapters live in `../../tools/`.
- Any future import from the same pinned commit (or a deliberate re-pin)
  must update this file and `../../docs/EXPERIMENT_LOG.md` in the same
  commit, after the audit: dependency closure, no personal absolute
  paths, no proprietary game data.
- Audit evidence: `docs/EXPERIMENT_LOG.md` entries 2026-10-24 (batch 1:
  closure computation, byte counts, `ast` parse, personal-path scan =
  none; batch 2: font tools — imports/sizes/`ast` parse, personal-path
  scan = none).
