# Projects in this repository

This repository hosts fan-translation projects for **Super Robot Wars**
games. **One game title = one self-contained directory** at the repository
root. Projects are independent: each has its own tools, translation package,
documentation, tests and delivery pipeline, so work on one title never
disturbs another.

## Current projects

**Active project: SRW Z** (`srw-z-translation/`) — translator package **v25**,
imported **patcher v1.2** (`srwz-patcher-v1.2.bundle`), plus the **only accepted
external HD v1.4 implementation** imported under
`srw-z-translation/hd/`; earlier Arena raw-texture extraction attempts failed
because no Arena model produced correct extraction; they are historical. The
accepted path includes corrected D upscaling, including additional upscaling of
artwork edges at joins with transparent backgrounds. **SRW Y is a separate
project whose Polish translation is closed at 100 %** (PL14 awaits the owner's
in-game check); it is not the current SRW Z work target. **SRW OE is complete**
(2026-10-26) and changes only when an owner report from the game arrives.

### SRW OE — `srw-oe-translation/`

- **Game:** Super Robot Taisen: Operation Extend, PSP, `NPJH50521`,
  Japanese release 1.08.
- **Languages:** English and Polish (fresh translations from the Japanese
  original).
- **Status:** **complete (2026-10-26)**, kept as a maintained release. English
  kit **v17**; full Polish translation **v4.6** (2026-10-26 — first language
  review of the non-dialogue prose: the unit-data panel completed and the
  save-failure/full-version system messages translated). The whole non-dialogue
  corpus was audited in the same session and closed with no further text
  changes. Polish reading editions of episodes 00–34 published with the kits
  (unchanged by v4.6). Further work happens only on owner reports from the game
  (bug fixes), not as planned development.
- **Start here:** [`srw-oe-translation/README.md`](srw-oe-translation/README.md),
  status in [`srw-oe-translation/docs/STATUS.md`](srw-oe-translation/docs/STATUS.md),
  user instructions in
  [`srw-oe-translation/README_DIST.md`](srw-oe-translation/README_DIST.md) /
  [`srw-oe-translation/README_DIST_PL.md`](srw-oe-translation/README_DIST_PL.md),
  experiment history in
  [`srw-oe-translation/docs/EXPERIMENT_LOG.md`](srw-oe-translation/docs/EXPERIMENT_LOG.md).
- **CI:** [`.github/workflows/release-oe-pl.yml`](.github/workflows/release-oe-pl.yml)
  (JP→PL) and
  [`.github/workflows/release-oe-en.yml`](.github/workflows/release-oe-en.yml)
  (JP→EN). Each publishes only after merge to `main` and only when that
  language kit's files changed.

### SRW Z — `srw-z-translation/`

- **Game:** Super Robot Wars Z (Super Robot Taisen Z), PlayStation 2,
  `SLPS-25887` (original Japanese release, owner's copy).
- **Languages:** Polish, translated fresh from the Japanese original. The
  current translator package is JP→PL only, including all identified `MtV_ProS.BIN`
  narration fields; the earlier retro-trans English
  reference column was removed by the owner's decision.
- **Status:** **active project (2026-12-31)**. Translator package **v25** has
  204 scenes / 99,199 lines and 97,804 `PL:` slots, including 19 JP/PL narrative
  elements from all 28 identified `MtV_ProS.BIN` `rawt` fields; current limits and
  delivery receipt are in `docs/LIMITY_Z.md` §31. The **accepted ISO patcher is
  the imported external v1.2 pipeline** (`docs/PATCHER.md`; Drive bundle
  `srwz-patcher-v1.2.bundle`); Play! runtime is the external agent's report,
  owner PCSX2 check is still pending. The Polish font kit v5 was confirmed
  by the owner in PCSX2 on 2026-12-28 for the dialogue path (menu/bold was not
  separately screenshotted). The HD track is the **only accepted external HD
  v1.4 implementation** under `srw-z-translation/hd/` (6,457 catalogue entries,
  corrected Real-ESRGAN Anime 6B D upscaling, including additional upscaling of
  artwork edges at joins with transparent backgrounds, model-scaled alpha and
  optional ncnn/Vulkan). Earlier Arena attempts failed because no Arena model
  produced correct extraction; they are historical. For HD the owner reports a
  successful full Windows/PCSX2 game test and visual acceptance
  (`runtime_tested=true` and `owner_reported_game_test=true` as owner-reported
  evidence; independent sandbox runtime validation remains false). Do not
  generate more candidates. The ISO stays with the owner and individual
  extracted files are fetched from Drive into ignored storage. Current resume
  point: the project's `docs/STATUS.md`, `docs/PATCHER.md` and `docs/HD_ROADMAP.md`.
- **Start here:** [`srw-z-translation/README.md`](srw-z-translation/README.md),
  status in [`srw-z-translation/docs/STATUS.md`](srw-z-translation/docs/STATUS.md),
  current text limits in [`srw-z-translation/docs/LIMITY_Z.md`](srw-z-translation/docs/LIMITY_Z.md)
  (§31; package v25 is measured there), patcher in
  [`srw-z-translation/docs/PATCHER.md`](srw-z-translation/docs/PATCHER.md),
  HD roadmap in
  [`srw-z-translation/docs/HD_ROADMAP.md`](srw-z-translation/docs/HD_ROADMAP.md),
  prior-art survey in
  [`srw-z-translation/docs/PRIOR_ART.md`](srw-z-translation/docs/PRIOR_ART.md),
  experiment history in
  [`srw-z-translation/docs/EXPERIMENT_LOG.md`](srw-z-translation/docs/EXPERIMENT_LOG.md).
  The pinned MIT-licensed retro-trans core toolchain is vendored under
  `srw-z-translation/vendor/retro-trans/` (see its `PROVENANCE.md`).
- **CI:** [`.github/workflows/release-z-pl.yml`](.github/workflows/release-z-pl.yml)
  (JP→PL translation, WIP) and
  [`.github/workflows/release-z-hd.yml`](.github/workflows/release-z-hd.yml)
  (4K upscaler). Each publishes only after merge to `main` and only when that
  product's files changed.

### SRW Y — `srw-y-translation/`

- **Game:** SUPER ROBOT WARS Y (スーパーロボット大戦Y), Bandai Namco Forge
  Digitals; Steam app `1909950`, PC build **v1.4.0 + all DLC** (final content:
  2026-08-04 update + *Anniversary Expansion Pack* on 2026-08-05). Unity/IL2CPP
  engine, ships Japanese + English + Chinese (simp./trad.) + Korean, **no
  Polish**.
- **Languages:** Polish, translated fresh from the Japanese text; the official
  English is a reference column only.
- **Status:** **translation complete at 100 % (PL14); not the active SRW Z
  work target.** The detailed delivery notes below are historical through
  2026-12-27; the current summary is above. Four returns are in: **PL1**
  (26,279 filled slots), **PL2** (64,833 filled slots), **PL13** (częściowa
  zwrotka Y_PL5) and **PL14** (pełna zwrotka
  Y_PL6). The current kit is **PL14**: scenes **116,359 / 116,359 lines
  (100 %)**, tables **44,184 / 44,184 (100 %)**, 0 blank slots, 674 bundles —
  `SRW_Y_PATCH_PL14.zip` (11,697,741 B, SHA-256 `2f1b7d52…ff9e4`, Drive id
  `1CdMh1ae2jyuWZoV3UiaNQnrA7TcGzmQ7`) plus the reading edition
  `SRW_Y_CZYTANKI_PL14_v22.zip` (3,134,893 B, MD5 `e46f7213…`), both
  reproducible from the repository. **SRW Y is closed at 100 %** (the last 5
  missing scene lines, added to S6 after the v8 template was rendered, were
  translated by the agent per the owner's instruction). PL12 (`Y_PL4`) was
  rejected for translator corrections; PL11 (line wrapping of descriptions) is
  confirmed in-game by the owner. Remaining: the in-game check of PL14.
  `SRW_Y_PATCH_PL3_OPISY_MISJI.zip` (5,235,407 B, SHA-256 `1c165fc2…2698f`, Drive
  `1qvtz7blYhkslWB5gFKUnVIRiMrNRtwZw` — dialogues and narration carry no line breaks of ours, the game
  wraps them; mission descriptions are now broken exactly like EN) and the PL2
  reading edition
  (`SRW_Y_CZYTANKI_PL2_POPRAWIONE_v9.zip`, 1,594,817 B, SHA-256
  `210289ee…79aa7`, Drive `1pPVuW5Qoa5rgbma3np31hG1sL2dnDy38`) are delivered.
  v9 (2026-11-08) keeps the whole script in one file — prologue and 51 missions
  with per-mission editorial notes — and the deployments document apart; four
  files instead of 55, with the verifier splitting the file back into missions.
  v8 (2026-11-08) removes the Markdown quotation marker from every line of every
  reading document — 11,911 lines, text otherwise identical to v7.
  v7 (2026-11-08) puts, under every mission of the deployment document, the
  encyclopedia terms found in that mission's dialogues (47 terms, 308 mentions,
  characters and mechs excluded by a hand split) and the descriptions of the 22
  series represented there; the mission files are byte-identical to v6. v6
  (2026-11-08) re-formats the reading — no
  structural headings, one source dialogue table = one block (single newlines
  inside, a blank line between blocks) — and orders each run of situational
  exchanges with the owner's mission script graphs (4,157 tables: 995 start,
  2,375 event, 787 stage-clear, that block last in its run).
  Installation and rollback pass offline on copies of the owner's bundles;
  Windows and the game are still unconfirmed for PL2, and the UI wrapping rests
  on a character budget, not on measured glyphs. The remaining 31 files (later
  episodes and all DLC) have not been returned.
  Feasibility is long past: the bundle cipher is recovered
  (`SeekableAesStream`, 276/276 known pairs decrypt byte for byte), all
  in-scope text is extracted — 611 scenarios (120,665 lines) plus 143 tables
  (44,340 elements), **138,736 `PL:` slots** — and the translator package **v7**
  (`plik_dla_tlumacza_v7.zip`, SHA-256 `e6d789ff…4f80e1`, Drive
  `17Zfl09RM1AFpr7I2WE58G8oa3QcMH4XD`) is delivered: every battle quote now carries the
  speaker the game names (`[Cytat bitewny — アムロ (Amuro), m]`, 32,402 / 94.4 %) or a
  `??? NNN` group id (1,915 in 138 groups, indexed for the translator). All 11 catalogues
  on the owner's disk were audited for voice containers (0 missing), and the scene → chapter
  link was tracked down to the game's own mission data — kit `SRW_Y_MISSION_PROSBA.zip`,
  18 files / 681,877 B, now with the owner. It also answers the
  translator's six questions of 2026-10-26: the protagonist has a male and a female
  version (both ship in the scripts, 17,657 lines are now tagged), the `font` table
  of machine keys is no longer shipped, `～` is dropped in Polish, and `鋼鉄ジーグ` was a
  repeat. The scene→chapter map is **not** in the scripts (15 of 378 mission titles occur
  there, only as words in dialogue) but it is in the game's own mission data — that kit is
  now with the owner. On the battle quotes:
  the owner rejected "no speaker recoverable" and was right, and it is now **measured** —
  `battle_voice` row → `Shared Data` (`m_Id → m_Key`) → container (`WaveId → nameText`)
  gives **32,402 of 34,317 quotes (94.4 %) with the speaker the game itself prints, 290
  speakers, 28,763 with gender** (`docs/VOICE_MAP_Y.md`, proof in
  `docs/GLOSY_BITEWNE_Y.md` §8–10, catchphrase check `docs/VOICE_ANCHORS_Y.md`). The 683
  pilots (`bvcFile`), 1,198 units (`ipnameId`) and 34,317 keys came from the returned data
  bundles, and the remaining 1,915 quotes carry `??? NNN` group ids (138 groups); the four
  container kits were followed by an audit of all 11 catalogues on disk
  (`docs/VOICE_DLC_AUDIT_Y.md`).
  Rebuilding (mode B, seen in the game) is standard, and the delivered kits —
  `SRW_Y_PATCH_PL1_v5.zip` (SHA-256 `be1a2a33…997d`) and
  `SRW_Y_PATCH_PL3_OPISY_MISJI.zip` (SHA-256 `1c165fc2…2698f`) — carry
  tools, plan and
  reports only: they rebuild the bundles from the owner's own originals, keep
  hash-verified `.srwy-original.bak` copies and undo with `COFNIJ.bat`.
  Each new return goes bind → audit → layout plan → kit with no gaming files
  in Git. Handoffs: `docs/WARSZTAT_PL_Y.md`, `docs/PATCH_PL2.md`,
  `docs/CZYTANKI_PL2.md`.
- **Start here:** [`srw-y-translation/README.md`](srw-y-translation/README.md),
  session handoff in
  [`srw-y-translation/docs/HANDOFF_2026-10-26.md`](srw-y-translation/docs/HANDOFF_2026-10-26.md),
  status in [`srw-y-translation/docs/STATUS.md`](srw-y-translation/docs/STATUS.md),
  package shape in
  [`srw-y-translation/docs/PAKIET_TLUMACZA_Y.md`](srw-y-translation/docs/PAKIET_TLUMACZA_Y.md),
  limits in [`srw-y-translation/docs/LIMITY_Y.md`](srw-y-translation/docs/LIMITY_Y.md),
  prior art in
  [`srw-y-translation/docs/PRIOR_ART.md`](srw-y-translation/docs/PRIOR_ART.md).
- **CI:** [`.github/workflows/srw-y-import.yml`](.github/workflows/srw-y-import.yml)
  — the full repo-only suite (`pytest -q -rs`, no skips) on Python 3.11 and 3.12.

## Planned

Further Super Robot Wars titles may follow the three registered projects. Any
new one starts as its own directory created with the checklist below —
repository-level documents only gain a registry row; nothing about existing
projects changes.

### Candidate still open: SRW 30 — not started

Recorded 2026-10-25 for a later decision; **SRW Y was chosen first** by the
owner ("celowałbym w Y… powiew świeżości"), so this stays a note, not a project.

- Confirmed: *Super Robot Wars 30*, PC/Steam worldwide since 2021-10-27 (app
  `898750`, sold in Europe), PS4/Switch Asia-only; ships Japanese **and** official
  English; content finished (Season Pass = DLC1/DLC2, *Expansion Pack*, *Bonus
  Mission Pack*, *Premium Sound & Data Pack*); 62 key + 166 optional + 87 DLC
  scenarios.
- Confirmed about the files: text in CRI `.cpk` under `pc/` (Blowfish +
  CRILAYLA; mission dialogue inside Lua), with public tooling and a documented
  full Russian fan translation of the SRW V/X/T generation as a method template.
- Why it stays a fallback: identical scope (Polish-only, JP source, official EN
  as reference) and easier tooling, but the owner prefers Y for freshness.

## Adding a new title — checklist

1. **Directory:** create `<slug>-translation/` (conventionally
   `srw-<slug>-translation/`) at the repository root. Never place a new
   title's files inside another project's directory or loose in the root.
2. **Skeleton:** inside it, create at least
   - `README.md` — game, exact edition/version, scope, status, how to run;
   - `AGENTS.md` — project-specific working instructions (point back to the
     root `AGENTS.md` checkpoint workflow);
   - `docs/STATUS.md` and `docs/EXPERIMENT_LOG.md`;
   - `tools/` and `tests/` as the work grows.
3. **No game data in Git:** ISOs/discs, extracted containers, saves,
   screenshots and derived builds stay out of the repository. Keep them in
   the project's ignored `local/` (the root `.gitignore` already covers
   `srw-*-translation/local/`) and exchange larger artifacts via Drive,
   recording file IDs, sizes and SHA-256/MD5 in the project's docs/receipts.
4. **Translation policy:** translate fresh from the Japanese original. Do not
   base text on machine translations and do not lift translated text from
   other fan translations; format and tooling knowledge from prior art is
   fine — credit it in the project's docs (e.g. `docs/PRIOR_ART.md`).
5. **Workflow:** follow the root `AGENTS.md` (draft PR at session start,
   small pushed checkpoints, session branch only). Log every experiment —
   with exact counts and hashes, labelled confirmed vs hypothesis — in the
   project's `docs/EXPERIMENT_LOG.md`. Never claim emulator/hardware runtime
   results without owner-provided evidence.
6. **Registry:** add the project to the tables in the root `README.md` and
   in this file. Add a dedicated GitHub Actions workflow (named after the
   project) only when the project actually ships kits.
7. **Independence:** do not reference another project's internal paths, IDs
   or hashes. Share code across projects only by deliberate, documented
   extraction — not by reaching into a sibling directory.

## Repository-level conventions

- The root stays thin: `README.md`, `PROJECTS.md`, `AGENTS.md`,
  `.gitignore`, `.github/workflows/`, and the project directories.
- Deleting or archiving one project directory must not break any other.
- Delivery receipts and Drive manifests live in the owning project's docs.
- Game-specific handoff notes belong to the owning project's `AGENTS.md` /
  `docs/`; root documents describe only the workspace as a whole.
