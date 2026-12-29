# SRW Z — Extract and Upscale ALL Textures to 4K (Local Scripts)

> **Historical experiment — not the current validated pipeline.** The claims of
> “53 textures”, complete coverage, direct-color decoding and NEAREST 4K
> upscaling were not accepted as a complete result. Do not use this document or
> the old scripts as a replacement for the genuine xBRZ pipeline described in
> [`TEXTURE_PIPELINE.md`](TEXTURE_PIPELINE.md). The text is retained only to
> preserve the experiment history.

## What this does

Scans ALL 15 SRW Z game archives for TIM2 bitmap blocks, decodes them to RGBA,
and upscales to 4K (3840 px wide) using NEAREST interpolation.

**53 textures extracted** — mech textures, item icons, UI elements from:
- `KvMData.bin` (20 textures: 256×256, 512×512)
- `jtim.bin` (24 textures: 320×168, 320×320, 512×256, 512×512)
- `op0.bin` (1 texture)
- `twp.bin` (5 textures from decompressed banlz records)
- `MtV_Item.BIN` (8 textures: 320×320)

## Requirements

- Python 3.10+
- numpy, Pillow (Pillow is a dependency of numpy in this context, but install explicitly)

```bash
pip install numpy Pillow
```

## Setup

1. Place all 15 game files in a directory, e.g.:
   ```
   srw-z-translation/local/inputs/data/
   ├── KvMData.bin
   ├── NisVData.bin
   ├── jtim.bin
   ├── MtV_ProP.BIN
   ├── op0.bin
   ├── twp.bin
   ├── MtV_BGc.bin
   ├── stage.bin
   ├── MtV_Item.BIN
   ├── HSFC.BIN
   ├── compdata.bn
   ├── MtVZknKW.bin
   ├── MtVZknPt.bin
   ├── MtVZknRt.bin
   └── MtV_ProS.BIN
   ```

2. Edit paths in `tools/extract_upscale_all.py`:
   ```python
   D = '/path/to/your/data/'           # game files directory
   OUT_DIR = '/path/to/all_textures/'    # originals output
   OUT_DIR_4K = '/path/to/all_textures_4k/'  # 4K upscales output
   ```

3. Make sure the helper scripts are in place:
   ```
   tools/
   ├── extract_upscale_all.py      ← main script
   └── experiments/
       ├── gsdec.py                ← swizzle decoder
       ├── tim2_scan.py            ← TIM2 parser
       ├── extract_catalog.py      ← banlz record decompression
       └── scan_all_files.py       ← full-file TIM2 scanner
   ```

## Run

```bash
# Extract + upscale to 4K (default)
python tools/extract_upscale_all.py --target-width 3840

# Only extract originals (no upscaling)
python tools/extract_upscale_all.py --no-4k

# Limit number of textures (for testing)
python tools/extract_upscale_all.py --limit 10

# Custom target width
python tools/extract_upscale_all.py --target-width 1920
```

## Output

```
all_textures/
├── KvMData.bin_off16_256x256_t4.png       ← original (decoded)
├── jtim.bin_off3686608_512x256_t4.png
├── manifest.json                          ← metadata for all textures
└── ... (53 total)

all_textures_4k/
├── KvMData.bin_off16_256x256_t4.png       ← 4K upscale
├── jtim.bin_off3686608_512x256_t4.png
└── ... (53 total)
```

## Using with PCSX2 Texture Replacements

The extracted textures can be used with PCSX2's `LoadTextureReplacements` feature.
The naming convention follows the GS texture replacement format:
`<TEX0Hash>-<CLUTHash>-<bits>.png`

To use with PCSX2:
1. Place upscaled PNGs in a `replacements/` subdirectory
2. Enable `LoadTextureReplacements` in PCSX2 settings
3. Point to the `replacements/` directory

## Known limitations

- `MtV_BGc.bin` (29.9 MB) has 196 TIM2 magic occurrences but a different header
  variant — not yet parsed. This file likely contains portraits and backgrounds.
- `twp.bin`: 5 textures skipped due to decompression edge cases (offset beyond
  decompressed buffer size).
- Files with 0 TIM2 blocks: `stage.bin`, `MtV_ProP.BIN`, `NisVData.bin`,
  `HSFC.BIN`, `compdata.bn`, `MtVZkn*.bin`, `MtV_ProS.BIN`

## Files in this package

| File | Purpose |
|------|---------|
| `tools/extract_upscale_all.py` | Main extraction + upscaling script |
| `tools/experiments/gsdec.py` | GS swizzle decoder (PSMT4/PSMT8) |
| `tools/experiments/tim2_scan.py` | TIM2 header parser |
| `tools/experiments/extract_catalog.py` | banlz record decompression (records_from) |
| `tools/experiments/scan_all_files.py` | Full-file TIM2 scanner (for debugging) |
| `docs/EXPERIMENT_LOG.md` | Full experiment log with technical details |
| `docs/SRW_Z_TEXTURE_EXTRACT_INSTRUCTIONS.md` | This file |
