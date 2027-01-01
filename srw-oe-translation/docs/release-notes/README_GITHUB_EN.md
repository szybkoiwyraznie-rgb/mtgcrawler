# Super Robot Wars OE — JP → EN patcher

## What this is

A one-click **English** patcher for **Super Robot Wars Operation Extend** (PSP, `NPJH50521`).
The zip **does not** include the ISO, DLC, or saves. You build the patch on your own
legally obtained Japanese **1.08** ISO and decrypted DLC.

## How complete

The game already ships with an English story. This kit is the **technical-parity**
English package: UI fit, DLC titles, captions, mission-select slots, and the same
engine/tooling fixes as the Polish kit. It is not a retranslation of the script.

## How to run

1. Unzip the archive to an ordinary folder.
2. Double-click `PATCH.bat`. Pick your ISO, then your decrypted DLC folder
   (`NPJH50521`), or Cancel to skip DLC.
3. Load `output\patched.iso` in PPSSPP. Overlay the files inside `output\DLC\`
   onto the existing `memstick\PSP\GAME\NPJH50521\` folder.
4. Keep your saves. Do not load old emulator save states.

Full instructions are in `README.md` inside the zip.
Python and Pillow are installed automatically if missing (Windows, `winget`).
