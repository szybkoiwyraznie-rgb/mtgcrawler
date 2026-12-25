# SRW Y — PL13 (zwrotka Y_PL5, od Tłumacza Y)

**Patch zbudowany; Czytanki zatrzymane (decyzja o formacie).**

- Źródło: Drive `Y_PL5.zip` (id `19zckfTC60CQcnpEoimzatjj6YlIrsk7G`), md5 `e97653f2…`, 11 641 301 B. Surowa kopia: `surowe/PL.zip` (bez zmian).
- Y_PL5 vs Y_PL4: 6 plików zmienionych. Naprawiono wszystkie 29 pozycji z `BLEDY_DO_TLUMACZA.md` (tokeny `$n` usunięte, 25 limitów skróconych). Element 104 w `odcinek-20.md` (scena 414) ma już tekst z gry (`Walkure lśnią. Chcesz temu zaprzeczyć?`).
- **Decyzja właściciela:** usunąć element 104 (osierocony blok wzorca v8). Zastosowano w kopii roboczej: usunięto blok od `104. [Dialog - ドロシー]` do `105. [Dialog - カナメ]` w `odcinek-20.md`. Import bez tego usunięcia zatrzymuje się na tym elemencie.
- Import: OK (`tools/one_click_patch.py --label PL13`), 0 kwarantanny, 0 korekt (`CORRECTIONS` nie potrzebne).
- Patch: `SRW_Y_PATCH_PL13.zip`, sha256 `b96b457c…`, 11 292 778 B, 21 członków, 658 bundli. Plik nie jest w Git (wersja release); trafia na Dysk.
- Pokrycie: sceny 110 608 / 116 359 linii (95,06 %), tabele 44 184 / 44 184 (100 %). Pustych slotów: 5 153.
- Plan i audyt: `PLAN_PL13.json`, `AUDIT_PL13.json` w tym katalogu.

## Czytanki — zatrzymane

`tools/build_reading_pl2.py --label PL13 --version v22` przerywa się: 123 misje planu PL13 (fronty
„The … Front”, „Assist Chat …”, „A Robot's Heart” i inne, numery 201–230, 714–808 i pokrewne) nie mają kodu
na wiki Akurasu (`data/akurasu_missions_list.txt`). Generator wymaga kodu dla misji głównych.
Poprawka w `tools/build_reading_oe_style.py`: wyjątek apostrofu dla „The Iron Goddess's Challenge” (m0088, Side Mission 6-4).
Do decyzji: jak nazywać te misje w czytance (np. „Misja N” z numerem gry albo etykieta z danych gry).

## Dysk

- `SRW_Y_PATCH_PL13.zip` — Drive id `1xdliJCG0OqvkoAZ2Md4Qx4CwgVW0WY_W` (folder `1NRzLJq9HFPO1in9ml4MbQBu1Sfnn03Lr`), md5 `64ee6d86…`, 11 292 778 B.
- Czytanki PL13: niewysłane (patrz wyżej).
