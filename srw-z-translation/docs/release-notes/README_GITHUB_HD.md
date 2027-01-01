# Super Robot Wars Z — upscaler 4K (HD) / 4K (HD) upscaler

## Co to jest

Narzędzie **4K / HD** do tekstur **Super Robot Wars Z** (PS2, `SLPS-25887`) pod PCSX2.
Bierze **Twoje** ISO, liczy ostre zamienniki (Real-ESRGAN Anime 6B) i zapisuje je
jako `textures\SLPS-25887\replacements\`. **Nie zawiera** ISO ani gotowego zestawu
tysięcy tekstur.

W `paczka_startowa` są tylko **6 unikalnych** tekstur ze zrzutów, których upscaler
nie wyprodukuje.

## Zaawansowanie

Zaakceptowana implementacja **HD v1.4**: katalog **6457** tekstur (cutiny, UI, tła,
portrety, mechy, bitewne). Karta przez Vulkan jest wybierana sama, gdy jest
szybsza od CPU.

Nie obejmuje czcionki dialogów, teł dialogów, małych portretów 128×128 ani
ilustracji prologu (`MTV_PROP` / `MTV_ITEM`).

## Jak odpalić

1. Rozpakuj ZIP. Wejdź do folderu `SRW_Z_HD`.
2. (Test) Skopiuj `paczka_startowa` do `textures\SLPS-25887\replacements\` i włącz
   **Load Textures** w PCSX2.
3. Kliknij `URUCHOM_HD.bat`, wskaż własne ISO, potem ten sam folder `replacements`.
4. `TYLKO_PORTRETY_I_MECHY.bat` liczy tylko te dwie kategorie;
   `EFEKTY_ZE_ZRZUTOW.bat` jest opcjonalny.

Potrzebny 64-bitowy **Python 3.10+**; biblioteki dociągają się same.
Można przerwać (Ctrl+C) i wznowić. Nie zapisuj wyniku w OneDrive.
Szczegóły: `CZYTAJ_TO.txt` w paczce.

---

## What this is

A **4K / HD** tool for **Super Robot Wars Z** textures (PS2, `SLPS-25887`) for PCSX2.
It takes **your own** ISO, generates sharp replacements (Real-ESRGAN Anime 6B) and
saves them as `textures\SLPS-25887\replacements\`. It **does not include** the ISO
or a ready-made set of thousands of textures.

The `paczka_startowa` folder contains only **6 unique** textures from dumps that
the upscaler will not produce.

## How complete

The accepted **HD v1.4** implementation: a **6,457**-entry catalogue (cut-ins, UI,
backgrounds, portraits, mechs, battle). The GPU via Vulkan is selected
automatically when it is faster than the CPU.

It does not cover the dialogue font, dialogue backgrounds, small 128×128 portraits,
or prologue illustrations (`MTV_PROP` / `MTV_ITEM`).

## How to run

1. Unzip the ZIP. Enter the `SRW_Z_HD` folder.
2. (Test) Copy `paczka_startowa` to `textures\SLPS-25887\replacements\` and enable
   **Load Textures** in PCSX2.
3. Double-click `URUCHOM_HD.bat`, pick your own ISO, then the same `replacements` folder.
4. `TYLKO_PORTRETY_I_MECHY.bat` processes only those two categories;
   `EFEKTY_ZE_ZRZUTOW.bat` is optional.

Requires 64-bit **Python 3.10+**; libraries are downloaded automatically.
You can interrupt (Ctrl+C) and resume. Do not save the output to OneDrive.
Details: `CZYTAJ_TO.txt` inside the package.
