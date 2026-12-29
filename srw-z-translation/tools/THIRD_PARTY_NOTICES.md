# Third-party notices for the SRW Z texture tools

## xBRZ

`vendor/xbrz/` is an unmodified copy of the `xbrz/` directory from
`atheros/xbrzscale` commit `a2d8dce723e8fab548bf8460b46eeebfc64abca6`.
It is xBRZ by Zenju, distributed under GNU GPL v3 or later.  See
`vendor/xbrz/License.txt` and the source header notices.  `xbrz_wrapper.cpp`
is our small C ABI adapter and does not use SDL.

## PCSX2 GS tables

`gs_tables.py` contains swizzle/CLUT constants transcribed from PCSX2
`pcsx2/GS/GSTables.cpp`, reference commit `265d123dc` (PCSX2 v2.9.144).
PCSX2 is distributed under GNU GPL v3; the license text is reproduced in
`vendor/PCSX2-COPYING.GPLv3`.  The constants describe hardware layouts, not
proof of SRW Z runtime state.

## PCSX2 Shade Boost preview

`srwz_color.py` implements the brightness/contrast/saturation/gamma operation
from PCSX2's `bin/resources/shaders/*/shadeboost.*` at tag `v2.9.144`, using
the same 1..100 setting scale and division by 50 as `GSDevice::ShadeBoost`.
PCSX2 is distributed under GNU GPL v3 or later; the license text is reproduced
in `vendor/PCSX2-COPYING.GPLv3`.  This is a CPU preview approximation with
explicit clamping and 8-bit rounding, not a claim of pixel-identical GPU
rendering or of the owner's PCSX2 settings.
