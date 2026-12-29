# SRW Z — offline HD kit build and extracted smoke receipt (2026-12-28)

## Build identity

- Source revision: `03e0ae0463df1f556a7004448faf893fc48d5290`.
- Ignored local artifact: `srw-z-translation/local/dist/SRW_Z_HD_INSTALLER.zip`.
- ZIP: **98 841 065 bytes**, **53 files**, SHA-256
  `bffffe483a620db21a271a732b3ec0fda72d434fb08d2a883b9cf958ee2ddd7e`.
- `ZipFile.testzip()` returned `None`; the builder also verified every staged
  member against the ZIP bytes. `tools/srwz_extras.py` is present and
  byte-identical to the repository source.
- The kit manifest records the source revision above. No ISO, extracted game
  binary, generated texture or owner screenshot is included in the ZIP.

## Extracted smoke checks

The ZIP was extracted into ignored `local/dist/smoke/`; the following commands
used the extracted kit's own Python files, not the repository's `tools/` directory:

1. Built xBRZ from the extracted `tools/vendor/xbrz/` sources with the extracted
   `tools/xbrz.py`. The resulting Linux smoke library has SHA-256
   `849069ade545ecb37e14f726abfc4291f73a53497756374d0444cb3f1ab897b1`.
   This is a source-build smoke test, not execution of the bundled Windows DLL.
2. Ran the extracted `tools/srwz_batch.py` on two synthetic TIM2 files with an
   explicitly referenced external CLUT and category map. The image without its
   own CLUT decoded through that association; category `mech`, explicit palette
   metadata, genuine xBRZ x2 output (64×32), contact sheet and coverage JSON
   were produced. Both input hashes remained unchanged. The report retained
   `complete=false` and `runtime_validated=false`.
3. Ran the extracted batch in `--dry-run`: two pictures were inventory-only,
   `not_processed_pictures=2`, and no `originals/` directory or images were
   written.

## Not validated here

- `cmd.exe`/Windows BAT execution and the Windows Forms ISO picker were not run.
- Offline wheel installation on Windows was not run; repository checks verify
  the bundled wheel checksums, not a Windows installation.
- No owner ISO was requested, downloaded, opened or modified.
- No PCSX2/runtime texture replacement, GS state, CLUT association or visual
  verdict is claimed. The seven `KvMData.bin` candidates still require the
  owner's review described in
  [`VISUAL_REVIEW_MECHS_PORTRAITS_2026-12-28.md`](VISUAL_REVIEW_MECHS_PORTRAITS_2026-12-28.md).
