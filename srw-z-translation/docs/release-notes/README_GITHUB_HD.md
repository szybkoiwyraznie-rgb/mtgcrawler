# Super Robot Wars Z — upscaler 4K (HD)

## Co to jest

Narzędzie **4K / HD** do tekstur **Super Robot Wars Z** (PS2, `SLPS-25887`) pod PCSX2.
Bierze **Twoje** ISO, liczy ostre zamienniki (Real-ESRGAN Anime 6B) i zapisuje je
jako `textures\SLPS-25887\replacements\`. **Nie zawiera** ISO ani gotowego zestawu
tysięcy tekstur.

W `paczka_startowa` są tylko **6 unikalnych** tekstur ze zrzutów, których upscaler
nie wyprodukuje. Nie ma `podglad/` ani zdublowanych portretów/mechów.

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
