# Super Robot Wars OE — patcher JP → PL

## Co to jest

Jednoklikowy **polski** patcher **Super Robot Wars Operation Extend** (PSP, `NPJH50521`).
Paczka **nie zawiera** ISO, DLC ani zapisów. Łatkę budujesz na własnym, legalnym
japońskim ISO **1.08** i odszyfrowanym DLC.

## Zaawansowanie

Tłumaczenie **ukończone** (2026-10-26): odcinki 00–34, symulator, cytaty bitewne,
widoki, UI. Kolejne wydania to poprawki zgłoszone z gry, nie nowy zakres tekstu.

## Jak odpalić

1. Rozpakuj cały ZIP do zwykłego folderu.
2. Kliknij dwa razy `PATCH.bat`. Wskaż własne ISO 1.08, potem folder DLC
   (`NPJH50521`) albo Anuluj, jeśli DLC pomijasz.
3. Wynik jest w `output\`: `patched.iso` otwórz w PPSSPP; pliki z `output\DLC\`
   skopiuj do istniejącego `memstick\PSP\GAME\NPJH50521\`.
4. Zachowaj zapisy. Nie wczytuj starych save state’ów emulatora.

Pełna instrukcja i lista poprawek: `CZYTAJ_TO.txt` w paczce.
Python i Pillow doinstalują się same, jeśli ich brakuje (Windows, `winget`).
