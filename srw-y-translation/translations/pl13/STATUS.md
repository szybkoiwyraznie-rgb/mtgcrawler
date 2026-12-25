# SRW Y — PL13 (zwrotka Y_PL5, od Tłumacza Y)

**Patch i Czytanki zbudowane, wysłane na Dysk.**

- Źródło: Drive `Y_PL5.zip` (id `19zckfTC60CQcnpEoimzatjj6YlIrsk7G`), md5 `e97653f2…`, 11 641 301 B. Surowa kopia: `surowe/PL.zip` (bez zmian).
- Y_PL5 vs Y_PL4: 6 plików zmienionych. Naprawiono wszystkie 29 pozycji z `BLEDY_DO_TLUMACZA.md` (tokeny `$n` usunięte, 25 limitów skróconych).
- **Decyzja właściciela:** usunąć element 104 (`odcinek-20.md`, scena 414, osierocony blok wzorca v8). Zastosowano w kopii roboczej: usunięto blok od `104. [Dialog - ドロシー]` do `105. [Dialog - カナメ]`. Import bez tego usunięcia zatrzymuje się na tym elemencie.
- Import: OK (`tools/one_click_patch.py --label PL13`), 0 kwarantanny, 0 korekt.

## Patch

- `SRW_Y_PATCH_PL13.zip` — Drive id `1xdliJCG0OqvkoAZ2Md4Qx4CwgVW0WY_W`, md5 `64ee6d86…`, 11 292 778 B, 21 członków, 658 bundli.
- Pokrycie: sceny 110 608 / 116 359 linii (95,06 %), tabele 44 184 / 44 184 (100 %). Pustych slotów: 5 153.
- Plan i audyt: `PLAN_PL13.json`, `AUDIT_PL13.json` w tym katalogu.

## Czytanki

- `SRW_Y_CZYTANKI_PL13_v22.zip` — Drive id `1OQy3ddZAoHBwHF8UeMZOVfhDToqG2vJJ`, md5 `0d19f2da…`, 3 134 901 B.
- Składane: `tools/build_reading_pl2.py --label PL13 --version v22 --translations build/PL13/PLAN_PL13.json --audit build/PL13/AUDIT_PL13.json` (z `data/`). 341 misji, 65 739 wierszy scen, brakujących 0.
- Nagłówki misji bez kodu Akurasu: sama nazwa z tłumaczenia (np. „Front Afryki”, „Front zewnętrznej Sfery Ziemskiej”). Misje z kodem: „Misja 1-1C: …”, „Misja poboczna 6-4: …”.
- Dopasowanie do wiki: dokładne, a gdy brak — podobne (ta sama nazwa bez apostrofów, wielkości liter i interpunkcji; np. „The Iron Goddess's Challenge” → „Misja poboczna 6-4”). Inne różnice nazw nie są dopasowywane.
- Samouczki i bonusy (numery 900+) zachowują dotychczasowe etykiety „Samouczek N” / „Bonus N” — są już w wydanej czytance PL8.
- Pliki `.md` czytanki PL13 (14 MB) nie są w Git; odtwarza się je poleceniem wyżej.
- Kontrola regresji: `rebuild_reading_pl8.py --check` i `rebuild_reading_pl2.py --check` przechodzą.
