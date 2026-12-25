# SRW Y — PL12 (zwrotka Y_PL4, od Tłumacza Y)

Stan: **import zablokowany, patch nie zbudowany.** Surowa zwrotka zapisana bez zmian w `surowe/PL.zip`
(md5 600aaa7f…, 49 plików `.md`, źródło: Drive `Y_PL4.zip`).

## Blokady przy `tools/one_click_patch.py --return ... --label PL12`

1. Importer wymaga płaskiego ZIP-a; zwrotka ma podkatalogi `PL/sceny/` i `PL/widoki/` (nazwy plików się powtarzają). Obejście w `build/` (basename, bez zmiany treści).
2. `odcinek-20.md`, scena 414: kwestia `104. [Dialog - ドロシー] 「ワルキューはキラキラしている…」` — osierocony blok wzorca v8 (klasa 1 w `docs/WZORZEC_V8_A_SNAPSHOT.md`); poprawny wiersz jest w dodatku `odcinek-99-dodatek.md` (poz. 2). Usunięcie elementu 104 z pliku tłumacza to zmiana jego zwrotki — nie wykonano bez decyzji.
3. Po usunięciu elementu 104 (test w kopii roboczej) importer nadal zgłasza:
   - 25 przekroczeń limitu znaków (`02_cytaty_bitewne` ×16, `05_interfejs` ×8, `03_umiejetnosci` ×1) — wymagają skrótów zapisanych w `CORRECTIONS.json`;
   - 4 elementy z „niezgodną liczbą lub treścią tokenów” (`dlc-BonusMission.md` #4061, #4110; `odcinek-00_a.md` #3494, #3495).

Żadnej z powyższych zmian nie wprowadzono do repo.
