> **Nieaktualne od 2026-12-31.** Obowiązuje [`PATCHER.md`](PATCHER.md); ten dokument jest historią.

# Handoff — COMPDATA reindex + 0 refusals (architectural fixes)

Branch: `arena/b0b4d98b-mtgcrawler` (PR #53). Precedes: `eff698d` (rebuild to
0 refusals), `b61b7c5` (handoff). This commit finishes the COMPDATA/ELF
reindex work so that **no translation line is refused** — every relocatable
surface either places the translation (reindexed) or raises a genuine parser
error (hard stop), never a silent refusal.

## What was fixed

### 1. COMPDATA pool growth (reindex, not refuse) — `tools/compdata_pool.py`
`plan()` no longer refuses when the repacked pool outgrows `POOL_HI`. The pool
and the record GROW past `POOL_HI`; grown record bytes stay zero and the banlz
header carries the new length (the loader relocates nothing — the record is
loaded at a hardcoded address). In practice the tight repack usually *reclaims*
space, so the pool ends well inside the region with free bytes to spare.

### 2. Stray substring pointer degradation — `tools/compdata_pool.py`
A pointer that shows a deliberate substring `delta` bytes into a string, where
the Polish text is shorter than `delta`, no longer refuses the build. The
translation is still placed in full; the substring reference degrades to the
(empty) tail of the string (self-consistent: the pointer target lands in NUL
padding and reads empty).

### 3. Stale tail zeroing — `tools/compdata_pool.py`
The repacked pool is packed tightly and usually ends *before* `POOL_HI`. The
bytes between the new end and `POOL_HI` are stale original pool text that no
pointer references (every pointer was rewritten). They are now zeroed so the
region reads as empty slack instead of phantom strings (which broke the
entry-count verify).

### 4. Whole-string-first matching — `tools/compdata_surface.py`
`apply_compdata` pass 1 now tries a **whole-string** match (`by_text`, on
whitespace-collapsed text) before the line-wise match. A multi-line MD entry
whose collapsed text equals a (possibly single-line) pool string is written as
a whole-string replacement and claims that string. This fixes the case where
the MD breaks lines differently from the pool string. A `claimed` set tracks
offsets claimed by whole-string replacements so pass 2 (single-line entries)
skips them.

### 5. Pool quotes routed + merged into ONE COMPDATA pass — `tools/build_z_patch.py`
Quotes from `02_cytaty_bitewne.md` (no `blok:`) are routed by location: JP in
ELF → ELF surface, JP in COMPDATA pool → COMPDATA. They are **merged into the
single COMPDATA pass** (and the ELF entries into the ELF pass) instead of a
second `apply_compdata` over an already-patched pool (which lost whole-string
matches and produced false "nie w poolu" parser errors).

### 6. `♪` → `…` in SRVC quotes — `translations/pl2/widoki/02_cytaty_bitewne.md`
14 PL lines copied the JP `♪`, which is not cp932-encodable in the SRVC menu.
Replaced with `…` (encoded as `\x81c`). SRVC now builds with 0 errors.

### 7. Tests updated — `tests/test_q18_robots.py`
Two tests that asserted the old refusal behavior now assert the new reindex
behavior (over-budget grows the record; short substring degrades to empty).
194 tests OK.

## Build status (dry-run + full, on `/tmp/srwz_test.iso`)

| Surface | Result |
|---|---|
| STAGE.BIN | inplace 19915, relocated 4569, **0 refused** |
| COMPDATA.BN | 3195 pool strings written, pool ends 0x7ac48, 21176 B free, **0 errors** |
| SRVC.BIN | 54296 quotes written, 3313040 → 3314694 B, **0 errors** |
| MAPNAME.BIN | 53 names in place, **0 errors** |
| HSFC.BIN | 186 lines, readback OK, **0 errors** |
| MTVZKNPT.BIN (ZKN) | 411 CHFN + 300 CHNN + 411 PRDC, **0 errors** |
| MTVZKNKW.BIN (KW) | 52 WORD + 52 SRCE, **0 errors** |
| MTV_PROS.BIN | 28 fields, 0 skipped, **0 errors** |
| **SLPS_258.87 (ELF)** | **35 parser errors — hard stop** |

Every relocatable surface: **0 refusals**. The build stops ONLY on genuine
ELF parser errors.

## Remaining: 35 ELF parser errors (translator-fix items)

The ELF (`SLPS_258.87`) writes UI strings **in place** into a field+slack
budget. Inline fields have **no pointer to repoint**, so a Polish string
longer than `len(JP)+slack` cannot be relocated without changing game logic
(forbidden). Per the standing spec, "za długie" and conflicts are **parser
errors** (hard stop), not refusals. These 35 are genuine and need a translator
action:

- **`za długie` (32)**: PL encoded length exceeds the field+slack budget by
  1–50 B. Shorten the Polish line (or split the MD entry) so it fits. Examples:
  `軍が開発した強攻型アクエリオンを…` (192 > 191), `大豆を納豆菌で発酵させた食品…`
  (212 > 207), `インディーズ雑誌…` (225 > 224).
- **`konflikt: różne PL dla tego samego JP` (3)**: the MD gives two different
  PL for the same JP. Deduplicate/resolve: `創聖のアクエリオン`, `強化パーツ`,
  `特殊スキル`.

Once these 35 PL lines are adjusted, the full build completes and emits the
patched ISO. No patcher-side change is needed for them — they are data, not
architecture.

## Command

```
python3 tools/build_z_patch.py --iso /tmp/srwz_test.iso \
  --plan translations/pl2/patch-plan.json --md-dir translations/pl2/widoki \
  --out /tmp/srwz_test_PL2iso.iso --report /tmp/build_report_pl2.json
```
