> **Aktualny stan (2026-12-27): PL14 — pełna zwrotka Y_PL6, SRW Y zamknięte na 100 %.**
> Czwarta zwrotka tłumacza: `Y_PL6.zip` (11 766 655 B, md5 `e7c0819f…`), 45 plików
> zmienionych wobec Y_PL5, 97 513 przeniesionych tłumaczeń. Zwrotka przygotowana do
> importu: płaski ZIP, usunięty osierocony blok elementu 104 z `odcinek-20.md`
> (decyzja właściciela), puste linie wewnątrz ciała elementów usunięte. Naprawa
> `tools/realign_return.py`: mapa cofnięcia JP kluczuje się po (mówca, tekst),
> bloki wzorca nie są przenumerowywane po pozycji. Import przebiegł bez przerwy
> (`tools/one_click_patch.py --label PL14`): 0 kwarantanny, 0 korekt.
> `SRW_Y_PATCH_PL14.zip` (11 697 741 B, SHA-256 `2f1b7d52…ff9e4`, MD5
> `892d640a…`, 674 bundli, Drive `1CdMh1ae2jyuWZoV3UiaNQnrA7TcGzmQ7`) — pokrycie:
> sceny **116 359 / 116 359 linii (100 %)**, tabele **44 184 / 44 184 (100 %)**,
> 0 pustych slotów. **SRW Y zamknięte na 100 %** — 5 brakujących linii scen
> (wizerunki dodane do S6 po renderowaniu v8, bez slota tłumacza) ztranslateowane
> same. PL12 (`Y_PL4`) został odrzucony do korekt tłumacza i nie wchodzi do wydania.
> Czytanki: `SRW_Y_CZYTANKI_PL14_v22.zip` (3 134 893 B, MD5 `e46f7213…`,
> Drive `1HxoYUUtbKdXfNtv4vCPTl-cj1EKGRpKj`) — 341 misji, 65 739 wierszy scen,
> 0 braków. `translations/current_release.json` wskazuje **PL14**; wydania
> GitHub Release dokładnie po scaleniu PR-a (workflow buduje kit z tego wskaźnika).
> **Patch i czytanki w grze niesprawdzone** — oczekuje potwierdzenia właściciela.
> **Odtwarzalne z repo:** patch (md5 po zbudowaniu z repo zgadza się z Dyskiem),
> czytanki (MD5 z Dysku zgadza się z budową z repo). Testy: **985 passed,
> 4 578 subtests, 0 skipped**.

> **Potwierdzenie właściciela (2026-12-24): PL11 i patch 4K 1.0.2 sprawdzone w grze, bez zastrzeżeń.**
> Obejmuje łamanie opisów w liniach (`tools/ui_wrap.py`), pozostałe elementy PL11 oraz patch
> rozdzielczości 4K 1.0.2 (`srwy_140.py`, naprawa crasha przy starcie i Library w `save_y.py`).
> PR #44 scalono 2026-12-24; Release `patch-y-pl11-2026-12-24` jest opublikowany.

# SRW Y (Polish) — status

> **Aktualny stan (2026-12-22): PL11 — opisy łamią się w liniach.**
> Zgłoszone przez właściciela opisy zdolności, umiejętności i Duchów wychodziły
> za ramkę jako jedna linia; od PL11 łamie je importer (`tools/ui_wrap.py`,
> [`LAMANIE_LINII_TABEL.md`](LAMANIE_LINII_TABEL.md)). Ta sama treść co PL10,
> 2 289 wierszy tabel zmienionych tylko układem. `SRW_Y_PATCH_PL11.zip`
> (6 114 910 B, SHA-256 `a4623f80…9bbb`, Drive
> `1DpBqJ77iTErks6FQ-V5Z7GDArm-t6rwq`); `current_release.json` wskazuje PL11.
> **Łamanie w grze potwierdzone przez właściciela (2026-12-24).** Przed instalacją
> z patchem 4K: [`MOD_4K_I_PATCH_PL.md`](MOD_4K_I_PATCH_PL.md).

> **Aktualny stan (2026-11-13): PL8 działa w grze do misji 1-1C i zostało pomyślnie
> cofnięte po przeniesieniu gry; bieżąca paczka na Dysku to PL10.**
> Bieżący punkt wznowienia: [`HANDOFF_2026-11-11.md`](HANDOFF_2026-11-11.md)
> (aktualizacja z 2026-11-13).
> `SRW_Y_PATCH_PL10.zip` (6 113 177 B, SHA-256 `68a5d732…6f6c`, Drive
> `1ZXP59leWpwu9oCfuDD7AnEVmeW7ZqlTk`) ma **ten sam plan i tekst co PL9**
> (`PLAN_PL10.json` bajt w bajt równy `PLAN_PL9.json`, SHA-256 `d79a4745…819e`,
> 85 610 rekordów, 0 kwarantanny, 488 bundli); zmienił się wyłącznie patcher —
> domyślna **nakładka na pliki moda 4K** (instalacja na tym, co gra ma;
> ścisła weryfikacja 1.4.0 zostaje jako `--bez-nakladki`). Scenariusz:
> 41 286 / 116 359 linii (35,48%), 470 / 615 scen. Tabele:
> **44 184 / 44 184 = 100%**; osobno wykluczono 12 identyfikatorów
> technicznych, które nie są tekstem do tłumaczenia.
> `translations/current_release.json` wskazuje **PL10** dla
> ZIP-a, metadanych i workflow; metadane odrzucają paczkę z innym planem.
> GitHub Release [`patch-y-pl10-2026-11-21`](https://github.com/szybkoiwyraznie-rgb/mtgcrawler/releases/tag/patch-y-pl10-2026-11-21)
> ma PL10 od 2026-11-21 (ZIP o tej samej sumie SHA-256 co na Dysku). Testy: **942 passed,
> 4 578 subtests, 0 skipped** (pełny zestaw, zweryfikowany 2026-11-15);
> druga budowa PL10 bajtowo identyczna. Runtime potwierdzony
> dotyczy PL8 do misji 1-1C i cofnięcia PL8, nie całej gry ani jeszcze PL10.
> Poprzednia paczka PL9 (`SRW_Y_PATCH_PL9.zip`, 6 110 134 B, SHA-256
> `2852a3af…2db9`, Drive `105mYfEUAm-FYN5csM5iJtaN0F-AiP5c4`) jest zastąpiona.
> Starsze akapity poniżej zostają jako zapis historyczny.

> **Stan (2026-11-06): dwie zwrotki w planie, patch PL2 i czytanki PL2.**
> PL1 (26 279 wypełnionych slotów) i PL2 (64 833) to **14 z 45 numerowanych
> plików** — 78 703 z 160 396 elementów; wewnątrz zwróconych plików zostało
> 4 538 pustych slotów, a 31 plików (późne odcinki, wszystkie DLC) jeszcze nie wróciło.
> Plan: 73 341 wystąpień, 27 jawnych korekt, 0 kwarantanny
> ([`PATCH_PL2.md`](PATCH_PL2.md)). `SRW_Y_PATCH_PL3_OPISY_MISJI.zip`
> (SHA-256 `1c165fc2…2698f`; dialogi i narracja bez naszego łamania, opisy misji
> łamane jak EN),
> `SRW_Y_CZYTANKI_PL2_POPRAWIONE_v9.zip` (SHA-256
> `210289ee…79aa7`; v9 z 2026-11-08: cały scenariusz w jednym pliku
> `srwy_scenariusz_PL.md`, zestawienie jednostek osobno — cztery pliki),
> `SRW_Y_CZYTANKI_PL2_POPRAWIONE_v8.zip` (SHA-256
> `90a6b075…c2aa5`; v8 z 2026-11-08: bez znacznika cytatu `> ` przed dialogami
> i opisami w całym wydaniu; tekst bez zmian),
> `SRW_Y_CZYTANKI_PL2_POPRAWIONE_v7.zip` (SHA-256
> `ab3c3f30…f3ebd`; v7 z 2026-11-08: pod każdą misją hasła encyklopedii
> z dialogów tej misji, bez postaci i mechów, oraz opisy serii obecnych
> w misji; pliki misji bajtowo jak w v6),
> `SRW_Y_CZYTANKI_PL2_POPRAWIONE_v6.zip` (SHA-256
> `4f5675b6…4d14a99`; v6 z 2026-11-08: bez nagłówków strukturalnych, jedna
> tabela dialogowa = jeden blok — pojedyncze `\n` w bloku, `\n\n` między
> blokami, a w każdej serii wymian graf scenariusza zamyka serię blokiem
> oczyszczenia pola (4 157 tabel, 241 w tym bloku); 35 tekstów narracji
> z tabeli `prologue` **w plikach misji**).
> Instalacja/cofnięcie sprawdzone offline; **Windows i gra
> nietestowane**, `runtime_tested: false`. Układ: 16 pól systemowego UI
> przełamanych według EN, 3 z większą liczbą linii; dialogi i narracja bez
> naszego łamania (okno gry zawija samo, potwierdzone zrzutami). Otwarte: dalsza zwrotka, test w grze, pomiar
> szerokości glifów. Sekcje datowane niżej zostają jako zapis historyczny.
>
> **Stan z 2026-10-27: [`HANDOFF_READING_WYNIKI_2026-10-27.md`](HANDOFF_READING_WYNIKI_2026-10-27.md), §9.**
> Trzy zwroty właściciela przetworzone. 11 assetów encyklopedii daje **dokładne**
> powiązanie biografii/opisów przy pierwszym wystąpieniu; polska proza haseł
> nadal nie istnieje, więc braki są jawnym `[BRAK PL]`. 366 grafów zdarzeń
> rozwiązuje **0/91** PPtr i **nie** potwierdza chronologii wywołań
> (receipt `false`). Trzeci zwrot `SRW_Y_PRESETY.zip` (109 bundli) rozwiązał
> **88/91 PPtr** po dokładnej parze (CAB, PathID) — zostały **3** misje z jawnymi
> celami w `deployment.md`. Wydanie czytanek: 14 plików 100% PL, recepcik
> schema 4, `structural_issues: 3`, 115 369 jawnych braków,
> `polish_only: true`, `runtime_tested: false`. Starsze akapity poniżej są
> historyczne.

> **Testy (2026-10-27):** usunięto wszystkie testy wyciszone i zależne od plików
> z Drive. Pełny zestaw działa w czystym checkoucie: **561 passed, 0 skipped**.
> `tests/conftest.py` przerywa bieg przy jakimkolwiek pominięciu; CI uruchamia
> cały zestaw. Czwarty kit `SRW_Y_PRESETY3_PROSBA.zip` szuka 3 ostatnich
> presetów po wewnętrznej nazwie CAB — [`PROSBA_PRESETY3_Y.md`](PROSBA_PRESETY3_Y.md).

> **Czytanki Y (2026-10-27, iteracja po decyzjach właściciela):** jeden protagonista
> na całą misję, obowiązkowa weryfikacja kolejności tekstów Lua i deployment jako
> lista uczestników bez czasu wejścia, z osobnymi postaciami dialogów po PID. 964/964 renderowalne skrypty sprawdzone na
> odtworzonych źródłach. Otwarte: relacje 91 PPtr (nie diagnoza brakujących plików),
> właściwe biografie/opisy przy pierwszym wystąpieniu oraz chronologia zdarzeń
> wykraczająca poza porządek literałów. Nie jest to pełne wydanie PL. [Szczegóły](READING_Y.md).

> **Aktualizacja 2026-10-27 — importer:** `tools/pl_import.py` jest zaimplementowany
> i sprawdzony na danych syntetycznych. Pełny prywatny pakiet v8 i rzeczywista
> zwrotka nie zostały jeszcze zweryfikowane. Stan, użycie i ograniczenia:
> [Importer zwrotek](IMPORTER_Y.md). Starsze wzmianki o braku importera poniżej są historyczne.

> **Current state (2026-10-26, night): the project waits for the translator, the voice
> puzzle is solved.**
> The bundle cipher is recovered, all in-scope text is extracted (611 scenarios /
> 120,665 lines + 143 tables / 44,340 elements = 138,736 `PL:` slots), the translator
> package **v8** and patcher v2 are delivered, and rebuilding is proven in the game.
> Only the translation itself is missing. The package answers the translator's six questions
> — including the one that changed the data: **the protagonist exists as a man and as a
> woman, both routes ship in the scripts**, so 17,657 lines carry a
> `(wariant: bohater)` / `(wariant: bohaterka)` marker.
> Answers with evidence: [`ODPOWIEDZI_TLUMACZOWI_Y.md`](ODPOWIEDZI_TLUMACZOWI_Y.md).
>
> **Battle-voice speakers are no longer a hypothesis.** The owner's returned containers name
> them: `battle_voice` row → `Shared Data` (`m_Id → m_Key`) → container
> `WaveId → nameText`, giving **32,402 / 34,317 quotes (94.4 %) with the speaker the game
> itself prints, 290 distinct speakers, 28,763 with gender** — proof in
> [`GLOSY_BITEWNE_Y.md`](GLOSY_BITEWNE_Y.md) §8–9, per-quote table in
> [`VOICE_MAP_Y.md`](VOICE_MAP_Y.md), catchphrase check in
> [`VOICE_ANCHORS_Y.md`](VOICE_ANCHORS_Y.md). The last 1,915 quotes (5.6 %) point at voice
> sets whose containers are in **no file of the shipped build**: the fourth kit
> `SRW_Y_BVC4.zip` (145 files / 520,834 B, returned byte-exact) added 101 audio assets and
> zero containers, and the scan of all 1,520 `MonoBehaviour` objects across 783 bundles plus
> every asset of the containers' resource type closes the question — those 1,915 rows are
> table entries whose voice set was not shipped (5.6 %), reported as a number, never as a
> guess. The data phase is finished and **translator package v7 is delivered**
> (`plik_dla_tlumacza_v7.zip`, 8,338,936 B, SHA-256 `e6d789ff…4f80e1`, Drive
> `17Zfl09RM1AFpr7I2WE58G8oa3QcMH4XD`, read back byte-identical): `[Cytat bitewny —
> アムロ (Amuro), m]` for 32,402 quotes (28,763 with gender) and a `??? NNN` group id for the
> other 1,915 — 138 groups, indexed in the new `09_grupy_bez_mowcy.md`, so one number always
> means one voice. The owner's call: those quotes are translated, not left in English.
>
> **All packs on the owner's disk are covered, counted not promised** — 11 Addressables
> catalogues (base + Dlc1, Dlc2, ExpansionPack, Anniversary, BonusMission, EarlyPurchase,
> SeasonPassBonus, PremiumSound, Deluxe, Ultimate): 395 voice-set addresses, **0 missing**;
> 794 assets of the container class, the only absent entry being a CriWare anchor; the 137
> `WaveId` families of the 1,915 unnamed quotes appear in **none** of them. Audit:
> [`VOICE_DLC_AUDIT_Y.md`](VOICE_DLC_AUDIT_Y.md).
>
> **Scene → chapter/mission: solved from the game's mission data (package v8).** The link
> is not in the scripts (15 of 378 titles occur anywhere in the 946 scripts, as dialogue
> words only; 0 mission ids in any `Cmd_*`), it is in `missionRomList[]` of the
> `Mission*Data` assets returned in kit 5: each mission lists its scene files in
> `composition[]`, so a scene joins its mission by **exact file name**.
> Measured: **533 missions** (363 base + 170 DLC/bonus), **144 with `chapterNo` 1–7**,
> **588 of 611 scenes attributed** (580 by file name, 8 by the preset `ICE_OP_ADVICE_*`
> keys), **188 scenes inside chapters 1–7**, and **23 scenes with no mission record**,
> listed one by one instead of guessed. Package **v8** (`plik_dla_tlumacza_v8.zip`,
> 8,364,702 B, SHA-256 `71c07511…86b57c`, Drive `1N4RRwggKU6o8BWd-3LNpDqHXB98MqGih`, read
> back byte-identical) adds `spis-misji.md` — the whole flow, chapter 1 → 7, missions in
> order with title, scenes and lines, DLC packs after — plus `misja`/`rozdział` columns in
> `spis-scen.md`, `misja:`/`tytuł misji:` lines in every scene header and a `misja:` line
> next to every mission title. Element numbering and `PL:` lines are unchanged from v7,
> so nothing translated needs redoing. Map: [`MISJE_Y.md`](MISJE_Y.md).
> Delivery record: [`PAKIET_TLUMACZA_Y.md`](PAKIET_TLUMACZA_Y.md),
> [`HANDOFF_2026-10-26.md`](HANDOFF_2026-10-26.md); front page: [`../README.md`](../README.md).
> Delivery record: [`PAKIET_TLUMACZA_Y.md`](PAKIET_TLUMACZA_Y.md),
> [`HANDOFF_2026-10-26.md`](HANDOFF_2026-10-26.md); front page: [`../README.md`](../README.md).

*Historical start (2026-10-25): project opened on the owner's decision with a
feasibility spike, nothing translated, `runtime_tested = false`. The sections
below keep their original dates and wording as the chronological record.*

## S1 result — build inventory (2026-10-25, from the owner's listing)

The owner supplied `listing_sizes.txt` (3,006,746 B, SHA-256
`74854bf01f759f45c7a0ea16021e88f7cdad26b91966a677330c6f5ae20c0cba`, 26,763
entries, 22,181,372,434 B = 20.66 GiB). It lists **relative path + size** only, no
content. What it proves about the build:

- **The game is Unity Addressables based.** `SUPER ROBOT WARS Y_Data/StreamingAssets/`
  holds 26,718 files / 20,933 MiB, of which the asset bundles live in
  `aa/StandaloneWindows64/`: **19,923 bundles**, 16.74 GiB, median **81,597 B**,
  9,372 under 64 KiB, largest 441,154,782 B. Bundle names are content hashes
  (`2e1c004184c62d08997e13aed13a1004.bundle`), so the catalogue is what maps
  names to bundles — not the file names.
- **Ten Addressables catalogues**, i.e. the base game plus every content pack, each
  with its own `catalog_<name>.json` + `.hash`:
  `aa/catalog.json` (39.62 MiB, base), `Dlc1`, `Dlc2`, `SeasonPassBonus`,
  `BonusMission`, `ExpansionPack` (2.89 MiB), `AnniversaryExpansionPack`
  (5.06 MiB), `PremiumSound`, `EarlyPurchase`, `DeluxeEdition`,
  `UltimateEdition`. **This matches the announced final content line-up**, so the
  copy really is the complete build.
- **Stock Unity layout**: `SUPER ROBOT WARS Y.exe` (901,192 B),
  `GameAssembly.dll` (74,865,152 B — IL2CPP, as expected),
  `il2cpp_data/Metadata/global-metadata.dat` (18.03 MiB),
  `UnityPlayer.dll` (29.31 MiB), `resources.assets` (66.07 MiB), plus
  `boot.config`, `app.info`, `ScriptingAssemblies.json`.
- **No loader is installed** — no MelonLoader/BepInEx/Doorstop files present, so
  architecture A would be a new installation on the owner's machine.
- Files with unknown role, to identify later: `SUPER ROBOT WARS Y.rne` (0.86 MiB,
  beside the exe) and a repack scaffolding (`_Redist/`, `unins000.*`) that is not
  part of the game.
- Two zero-byte leftovers of the earlier failed attempt sit in the game folder
  (`listing.txt`, `listing_sizes.txt`); harmless, worth deleting so later
  inventories stay clean.

The path prefix in the listing was cut three characters short
(`S Y\GameAssembly.dll` instead of `SUPER ROBOT WARS Y\GameAssembly.dll`) because
the fallback command used a fixed substring length; the structure below is intact
and was restored during analysis.

### S2 blocked — the asset bundles are encrypted (2026-10-25)

The two bundles requested for the first extraction arrived intact and were read:
**they carry no `UnityFS` header**. Evidence: entropy 8.0 bits/byte in every
64 KiB window, all 256 byte values present, no repeated 16-byte block, XOR of the
two files still at entropy 7.997 (so each file has its own keystream), and not one
readable fragment of an expected string. `UnityPy` opens them and sees **0
objects** — the tools are fine, the input is ciphertext.

So the text cannot be read, counted or patched on disk until that is undone.

**The cheap half of key recovery is done and failed [confirmed].**
`global-metadata.dat` arrived (18,909,544 B, SHA-256 `b9937bc8…6386`) and was
swept: **2,249,429** literal-window candidates × 13 constructions (AES-ECB,
AES-CBC in three flavours, AES-CTR in four counter layouts, RC4, ChaCha20 in two
layouts, repeating XOR) and **3,836,487** MD5/SHA-1/SHA-256-derived candidates —
no hit. Single-byte masking, nibble/bit reversal, compression at any offset of
the first 4 KiB, and a repeating keystream (shifts 1…4096) are all excluded too.
The full table: `docs/S2_FINDINGS.md`.

**The mechanism is now identified [confirmed].** `GameAssembly.dll`
(74,865,152 B, SHA-256 `d96e91f5…68bb`) shows an IL2CPP image whose metadata
names `Assets/Scripts/Addressable/SeekableAesStreamcs.cs` — a **seekable AES
stream with `password` and `salt` fields** — plus
`Com.BBStudio.SRTeam.Encryption|EnctyptionInfo` (`KeySize`, `BlockSize`, `Mode`,
`IV`, `Padding`) and `CustomAssetBundleProvider.cs`. So the key is *derived from
a password and a salt*, which is exactly why every literal failed as a key.

**Static recovery is exhausted at the cheap end [confirmed negative].** All
non-executable sections of the DLL were swept at **every offset**: 61,201,575
key-sized windows against AES-ECB/CBC/CTR, RC4, ChaCha20 and XOR — no hit. Using
the bundle's own name/hash as password or salt through PBKDF2 — no hit. Full
table in `docs/S2_FINDINGS.md`; tool `tools/kdf_hunt.py` added for derivations.

**Route chosen: read the plaintext out of the running game [built, not yet run].**
The owner confirmed Python 3.12.9 on their machine, which removes the C# compiler
problem: `tools/mem_carve.py` is a **dependency-free, read-only** memory carver
(`ctypes`: `VirtualQueryEx` + `ReadProcessMemory`, access
`PROCESS_QUERY_INFORMATION | PROCESS_VM_READ`). It searches the game's committed
memory for `UnityFS` and `CAB-` headers, parses them, carves exactly the declared
size, re-parses the result to prove it, and writes a report with **counts and
names only** — no game text. `tools/read_carve.py` then opens the carved files
with UnityPy and measures the text.

Honest status: the carver passes a self-test and an end-to-end synthetic run, and
its parsing/carving logic carries 18 tests, but **it has never been pointed at
the real game** — that needs the owner's Windows machine. Instructions:
`docs/OWNER_STEPS_S3.md` (self-test, then one scan at the title screen and one
with a dialogue scene on screen, then two small JSON reports).
- **B — runtime dump** through MelonLoader (no key needed; also the delivery
  architecture). Blocked on tooling: **this sandbox has no C# compiler and cannot
  install one** (the .NET Core runtime needs `libunwind.so.8`, absent and not
  installable). Recorded as a constraint, not worked around by pretending.

**This is the central risk of the project.** The phase-0 outcome depends on A
succeeding or B becoming buildable; until then there is no honest scope number
and no go/no-go. No string count will be guessed in the meantime.

### S2 progress — the catalogue is read (2026-10-25)

The owner supplied `aa/catalog.json` (41,543,062 B, SHA-256 `12c17bf9…73b4`) and
`tools/map_catalog.py` resolved every address to its bundle. Full result and the
reasoning: **`docs/S2_FINDINGS.md`**. Short version:

- **187,039 addresses**, 104,118 of them assets resolved across **19,160
  bundles**; 49 unresolved (Unity built-ins and CriMana platform libraries), one
  synthetic CriWare anchor bundle that does not exist on disk. Resolution was
  validated against the owner's listing.
- **Two text systems.** Unity Localization tables (24 per language, UI/names/
  messages) — one bundle per language, ~940 kB, holding `dialog_text`,
  `mission_title`, `mission_detail`, `mission_outline`, `prologue`,
  `system_text`, `tutorial_text`, `stgmemory`; plus per-DLC table bundles of
  40–80 kB. And **scenario scripts**: 4,131 `*.lua.txt` files under
  `Assets/Datas/Scenario/{jp,en,cn,…}` in **30 bundles**, 32,267,543 B total.
- **[hypothesis]** the story text is in the `.lua.txt` scripts, not in
  `dialog_text` — 940 kB cannot hold the dialogue of 55 + 104 + 112 scenarios.
  To be settled by extraction, not by argument.
- **Next input:** two bundles, 6,531,163 B — `1cc7e02e…` (ja tables) and
  `1c12bbab…` (678 scenario scripts). Instructions: `docs/OWNER_STEPS_S2.md`.

**S1 = passed.** The text itself is not located yet: that needs the catalogue
(S2), because bundles carry no meaningful names. Next input requested from the
owner: `SUPER ROBOT WARS Y_Data\StreamingAssets\aa\catalog.json`
(41,543,062 B, address index only — no game content), scanned with
`tools/scan_catalog.py`. How to send it: **`docs/OWNER_STEPS_S2.md`**
(recommended: drag the file into Drive `SRW/SRWY`; alternative: a PowerShell
block that decodes only the name sections to a few-hundred-KB text file).

Note: the per-DLC catalogues are **not** under `aa/` — each pack has its own
folder (`StreamingAssets\Dlc1\catalog_dlc1.json` 1,640,455 B, `Dlc2`
1,593,357 B, `ExpansionPack` 3,031,427 B, `AnniversaryExpansionPack` 5,308,249 B,
`SeasonPassBonus` 1,148,607 B, `BonusMission` 416,490 B, `PremiumSound`
103,933 B, `EarlyPurchase` 68,160 B, `DeluxeEdition` 15,054 B, plus
`UltimateEdition`) — needed only after the base catalogue proves the method.

## Confirmed

- **Game:** *SUPER ROBOT WARS Y*, Bandai Namco Forge Digitals, released
  2025-08-27 on Steam (app `1909950`) and 2025-08-28 on PS5/Switch.
- **Languages in the build:** Japanese, English, Simplified Chinese, Traditional
  Chinese, Korean — **no Polish**.
- **Content is finished:** v1.4.0 update on 2026-08-04, *Anniversary Expansion
  Pack* on 2026-08-05, publicly described as the game's last DLC. Total DLC
  line-up: DLC 1, DLC 2, DLC 1&2 Set bonus, *Expansion Pack* (2026-04-21),
  *Anniversary Expansion Pack* (2026-08-05), *Bonus Mission Pack*, *Premium
  Sound & Data Pack*.
- **Scale:** 55 main + 104 optional + 112 DLC scenarios (Akurasu wiki).
- **Engine:** Unity with **IL2CPP** runtime, per public modding reports. An
  existing accessibility mod hooks the game through **MelonLoader v0.7.1** and
  reads dialogue, chapter titles, tutorials, battle subtitles and menus at
  runtime — direct evidence that the displayed text is reachable from a managed
  mod, and that the game already carries a five-language string set.
- **Owner's copy:** final PC build v1.4.0 with all DLC, outside Steam. The build
  version is what matters for patching; the project records the version, not the
  provenance, and distributes no game data either way.

## Hypothesis (to be measured in the spike)

- The text lives in the Addressables bundles as Unity text assets
  (`TextAsset`/`MonoBehaviour` with a string table), addressed by name in
  `catalog.json`; the "one large CPK" description in the datamining reports
  matches the 20 GiB `StreamingAssets` tree rather than a single container.
- The five languages are either separate assets per language (likely: separate
  `Text/English/...` style addresses) or one asset with five fields.
- The five-language string set is table-driven, so a Polish "language" can be
  produced either by a runtime lookup override (architecture **A**) or by
  patching the table (architecture **B**).
- Because English and Korean ship in the same build, the fonts already carry
  Latin glyphs and variable-width metrics; Polish diacritics (`ą ć ę ł ń ó ś ź
  ż`) are *probably* present in the same atlas — to be proven, not assumed.
- String volume is several times SRW OE's 47,056 prose entries. **No number is
  quoted until measured.**

## Unknown

- Which exact container/bundle holds which text surface (dialogue, UI, item
  descriptions, tutorials).
- Whether a Polish string can be inserted without a font swap, and what the
  per-line/per-box length caps are.
- Whether the text tables have stable ids (best case: a keyed table → stable
  translation memory) or only raw strings.
- How the build reacts to a modified container on the owner's non-Steam copy
  (checksums, signature checks, launcher behaviour).
- Whether baked-in image text (mission banners, tutorials images) is frequent
  enough to matter.

## Inputs

- Drive folder for everything the owner sends (inventory report, tiny extracts,
  screenshots): **`SRW/SRWY`** (`1NRzLJq9HFPO1in9ml4MbQBu1Sfnn03Lr`). Never a whole game folder.

## Milestones

| # | Milestone | State |
|---|---|---|
| 0 | Feasibility report: text location, string count, glyphs, line caps, install shape | **in progress** — S1 done, S2 needs the catalogue |
| 1 | Proof: one real scene rendered in Polish on the owner's screen + glossary skeleton | not started |
| 2 | Pipeline: extract → translation memory → build → install, reproducible, with tests | not started |
| 3 | Content translation in chapters, reviewed batch by batch | not started |
| 4 | Packaging: patcher or loader package, README for the owner, delivery receipt | not started |

## Where S3 stands

Measured: **235,000 unique managed strings** in the running game; **7,547
translatable / 132,038 characters** of Japanese in the layer we can read today —
mech and weapon names, pilot abilities, spirit commands, assist crew, mission
conditions, some dialogue lines. That is the UI and data-table layer.

**The story is not in it.** Scanning with a mission open changed nothing, and the
rows are dominated by table keys, so scenario text is not interned as
`System.String` — the `.lua.txt` assets are streamed through `SeekableAesStream`
into the Lua VM and released. `mem_carve.py --watch N` now re-scans for a given
time to catch text that exists only while a line is displayed; if that fails, the
fallback is dumping decrypted stream bytes.

So: a first Polish patch target exists (UI/data strings, all real
`System.String`s), but the story still needs a capture method before any
translation work is worth starting.

## Where S3 stood before the fourth run

The text is **managed `System.String` objects in an IL2CPP/Boehm heap** and can be
extracted with exact boundaries, lengths and addresses: from 7.6 MB of sampled
memory, 55,908 objects → **14.5 k unique strings / 418 k chars**, of which ~1,950
are Japanese (~32 k chars), with table identifiers (`RFN_B_DFNS_SLD`, `ja-JP`,
32-hex keys) sitting next to them. That is the whole reading story; a full-heap
pass (`strings_objects.tsv`) is the next run.

The write path now has a concrete candidate that needs no AES key: patch the
managed strings at runtime — in place for same-or-shorter text, by pointer swap to
an allocated object for longer text. The second variant carries a Boehm risk and
must be proved on a single string, undoably, with the owner's consent.

## Where S3 stood before the third run

Reading is measured: the Japanese is plaintext in memory and the harvest pulls
**17,000-18,000 unique UTF-16 strings (~310-340k chars) and 8,700-9,100 UTF-8
strings (~625-640k chars)** out of the running game, and the content is real game
text. Two structural defects found in the second run are already fixed — carves
never crossed the 8 MB chunk boundary, and false `CAB-` headers were accepted.
What is **not** solved is the write path: the disk bundles are AES-encrypted and
the key is still unrecovered, so installing a translation needs either the key, a
runtime string patcher, or an IL2CPP mod. See the decision section at the end of
`docs/S2_FINDINGS.md`. `runtime_tested` stays `false`.

## Where S3 stood after the first run

The first live run is in and it answers the central question. The carver works
(read-only, 1.8-2.2 GB scanned, 592 files carved, all re-parsed), **the Japanese
text is plaintext in memory** (~630,000 kana characters at the title screen and in
a dialogue scene, 92,000-93,000 runs), but **whole-bundle carving reaches only UI
bundles** — the text-carrying bundles are streamed and never contiguous. So the
next measurement harvests strings instead of bundles: `mem_carve.py` now writes
`strings_utf16.txt` / `strings_utf8.txt` and reports counts. The owner re-runs the
same block; volume, structure and the extraction design follow from that.
`runtime_tested` stays `false` until a modified build is seen running.

## Where S3 stood before the run

The runtime carver is written, self-tested and pushed; the owner's first run
failed only on the download step (old PowerShell + TLS 1.0 → GitHub refused the
connection). `docs/OWNER_STEPS_S3.md` now downloads the script **with Python**,
keeps a TLS 1.2 PowerShell fallback and a "browser → Ctrl+S" route, and checks the
file exists before running it. Waiting for: two `carve_report.json` files in Drive
`SRW/SRWY`. `runtime_tested` stays `false` — the carver has never seen the game.

## Explicit non-claims

- No Polish text exists yet; no coverage percentage exists yet.
- No claim that the game runs with any modification — `runtime_tested` is `false`
  and stays so until the owner supplies evidence.

## S3 — pivot back to file patching (2026-10-26)

The owner's correction stands: the deliverable is patched game files, not text
harvested from a running process. `mem_carve.py` (and its `--watch` mode) is now a
diagnostic only; nothing further is invested in it.

The static path is the one being built, and its first half is done:

- **The format allows in-place patching [confirmed].** 362 of 362 distinct carved
  plaintext sizes equal an on-disk size exactly, the 940,012 B sample is 12 bytes
  past a 16-byte boundary and has no repeated blocks — keystream, no padding, no
  extra header. See `docs/S3_KEY_RECOVERY.md` §1.
- **The key is not in any file [confirmed].** `GameAssembly.dll` has no
  `SeekableAesStream` / `Rfc2898` / `PasswordDeriveBytes` / `AesManaged` literal,
  and the static sweeps (61,201,575 windows) are negative. The key must be taken
  from the process, once, and then it is a constant for the build.
- **New tools, tested:** `tools/key_from_memory.py` (read-only; known-prefix test =
  one AES operation per candidate key; 656 MB/s heap scan) and
  `tools/bundle_crypt.py` (identifies the construction from the `UnityFS` header
  and the exact size, decrypts, re-encrypts byte-exactly). Suite **148**, green.
- **Not yet run against the game** — that is the owner's step, and `runtime_tested`
  stays `false` until it returns. Sheet: `docs/OWNER_STEPS_S3_KEY.md`.

### Step 0 on the owner's machine: fixed (2026-10-26)

The first download block failed for three reasons, all recorded in
`docs/EXPERIMENT_LOG.md`: PowerShell 5.1 negotiated TLS 1.0/1.1, the client turned
`memory.py` / `crypt.py` into markdown links (`.py` is a TLD), and the delivery was
two files. Now there is one script (`tools/srw_y_key.py`, pinned to `ad6286e`), the
sheet sets TLS 1.2 with a `curl.exe` fallback, names are built from
`[char]46`, the script is located with `Get-ChildItem *key*`, and everything is
written to `Desktop\srwytool` instead of `C:\`. Uploading the script to Drive was
refused by the connector provider's security filter, so GitHub remains the path.

### First real key run: one bug, fixed (2026-10-26)

Steps 0-2 passed on the owner's machine (TLS, single file, Desktop folder,
`selftest: PASS`). Step 3 attached to the game and scanned, then died on the first
progress tick: the callback closed over `keys`, which that same statement was
still assigning. `srw_y_key` is `2026-10-26.3`; the callback now receives the
counts, and the sheet warns that a `2026-10-26.2` banner means the old file is
being run. Suite **161** (both new regression tests fail against the old code).

### The key test itself was wrong (2026-10-26)

Six owner runs found nothing because the acceptance rule required the IV to exist
in the game's heap as a 16-byte array. A key is now judged from the ciphertext
alone: the bundles carry 38 known plaintext bytes, so blocks 1 and 2 can be
predicted and checked (16 + 16 + 6 bytes - no false hits). Seven constructions are
tested (`ctr-le`, `ctr-be`, `ofb`, `cfb128`, `cfb8`, `cbc`, `ecb`), payload
offsets at +4/+8/+12, and the report now lists candidate counts and any key that
matched the first blocks without opening the file. `srw_y_key 2026-10-26.5`,
suite **166**. If this still finds nothing, the report says whether the scan sees
candidate keys at all, which decides the next move.

### 276 plaintext/ciphertext pairs: patching without the key (2026-10-26)

The memory carve was never examined after it was counted. It holds **597 decrypted
bundles** (UnityFS at offset 0, declared size == file size, UnityPy reads them), and
**276 of them have exactly one file of that size on disk** - 3.1 MB in total. From
such a pair, `keystream = ciphertext XOR plaintext`; the keystream does not depend on
the bundle's bytes, so a rebuilt bundle zero-padded to the original size and XORed
with it is a drop-in replacement. No key, no running game, no mod.

`docs/OWNER_STEPS_S3_PAIRS.md` is the current owner sheet: one PowerShell block that
copies the 276 files (matched by size, nothing renamed) to the Desktop and zips them.
`docs/OWNER_STEPS_S3_KEY.md` stays as the fallback route and is marked as such.

`tools/pair_keystream.py` works with a pair (`info`, `save`, `check`, `encrypt`,
`survey`); `srw_y_key` is `2026-10-26.8` with 15 constructions, five key forms per
candidate, name-derived state hypotheses, `--dump` for offline analysis, and a
`check_key` that is 20x faster. Suite **187**.

### 276 keystreams: the first patched files (2026-10-26)

The owner's `srw_y_pairs.zip` (276 files, 3.16 MB) closed the loop: each of the 276
bundles has exactly one file of the same size on disk, all plaintexts are valid
UnityFS, and all 276 keystreams are distinct (0.2-0.4% zero bytes, i.e. random) -
per-file state confirmed on the whole set, not on two samples.

`tools/keystream_patch.py` turns a pair into a patched, re-encrypted bundle: the
text is edited **inside the LZ4 literal runs of the compressed stream**, so a
same-length replacement leaves the stream valid and the file size unchanged, and
the result is XORed with the keystream. Every patch is proven before it is shipped
(UnityPy loads it, content length unchanged, new text present, old text gone).

Pilot `srw_y_pilot.zip`: three bundles, 20 replacements (`a74bb206` BGM titles,
`f547a414` weapon ability text, `cd75854d` data handover screen). This is a
mechanism test, not a translation - if the game accepts them, whole-file patching
works without the key.

Still missing for real coverage: the base-game localization tables and the scenario
bundles are not in the carve (their ciphertext we already hold). A targeted memory
carve of those specific sizes is the next step.

### The opening screen, not UI bundles (2026-10-26)

The pilot bundles were the only text files with a known plaintext, and they sit deep in
the game - useless before the first mission. The opening narration lives in a
localization table (`2d69c099` 948,652 B en-US, `1cc7e02e` 940,012 B ja-JP) or in the
scenario scripts (`1c12bbab` 5,591,151 B), and for those we hold only ciphertext, so no
keystream exists for them yet. A plaintext has to come from the running game once.

`tools/srw_y_find_text.py` (2026-10-26.10) does that in a single run: the line the owner
sees on screen is the search key, the tool walks back to the enclosing `UnityFS` header
and carves that bundle, verifying the result; a second pass also collects the 19 bundles
whose sizes we know (text tables + scenario scripts) so later lines need no further runs.
`docs/OWNER_STEPS_S3_OPENING.md` is the sheet; `docs/OPENING_PL_DRAFT.md` holds the Polish
draft of the opening paragraph with the byte budget (English 326 B, faithful Polish 338 B,
tight Polish 255 B).

### S3 closed: the key is found (2026-10-27) — **confirmed**

The previous section assumed a plaintext had to come from the running game once. It no
longer does. The cipher is the published `SeekableAesStream` with
`password = "ComBBStudioSRTeam"`, salt = the bundle's own file name minus `.bundle`,
key = `PasswordDeriveBytes(password, salt).GetBytes(16)` (PBKDF1-SHA1, 100 rounds),
AES-128-ECB over `LE32(n) || 0^12` from n = 1. `tools/srw_y_bundle_crypt.py verify`
decrypts **276 of 276** known pairs byte for byte (32-byte oracle and the 32 KiB carved
head). Found by sweeping the 13,428 exact `Il2CppStringLiteral` records instead of
printable runs, and confirmed in the code (`CustomAssetBundleResource::LoadLocalBundle`
RVA `0xbce440`, `SeekableAesStream::.ctor` RVA `0x429cf0`). Full record:
[`S3_KEY_FOUND.md`](S3_KEY_FOUND.md).

Consequence: every bundle can be decoded and re-encoded on disk, offline, with no game
running and no memory capture — including the text tables and the scenario scripts that
were never in the pair set. The next deliverable is the opening narration;
[`OWNER_STEPS_S4_TEXT.md`](OWNER_STEPS_S4_TEXT.md) asks the owner for the four bundles
that hold it (`dialog_text_en-US`, `dialog_text_ja-JP`, en + jp scenario scripts).

Not yet run in the game: that a re-encrypted bundle loads. That is the first owner
install and the only claim this document does not make.

## S5: the opening in Polish is built and verified offline (2026-10-25) — **ready for the owner**

The four S4 bundles arrived and decrypt byte-exactly (`srw_y_bundle_crypt.py`), and
the opening narration was found in the two localization tables:

| bundle | object | strings | plaintext |
|---|---|---|---|
| `2d69c099bfdf0e252dabe84dbbba11df` (948,652 B) | `prologue_en-US` | 24 | 2,356,984 B serialized |
| `1cc7e02ee5711c6ba87a0e364f62198c` (940,012 B) | `prologue_ja-JP` | 24 | 2,756,536 B serialized |

Both tables hold the **same 24 narration screens** in the same order, so the Polish
text can be written into both and the game shows it in either locale. The Japanese
column is the source (`translations/opening_pl.json`), the English column is reference
only — and they do disagree (the JP announces 新宇宙正暦, the EN says "Sixty years ago").

`tools/srw_y_text_patch.py` is the whole pipeline the owner asked for, and every step
is on disk:

    cipher -> decrypt(key) -> replace 24 strings -> env.file.save() -> encrypt(key) -> cipher'

Build result (both re-verified by decrypting the built file and reading the strings back):

| | original | patched | SHA-256 (patched) |
|---|---|---|---|
| en-US | 948,652 B | 958,140 B | `e62ba6e39b5e4e0ce13c4bbd773bf48138141d6ef23006ba5424006d6fd04a7e` |
| ja-JP | 940,012 B | 950,862 B | `c5dc63ebb3f70af5a23646119dfae02250b5050392c881d3864a3c7caed2e294` |

Every other object in both bundles is byte-identical to the original (the builder
asserts it), the bundle is still a valid `UnityFS` file, and the plaintext length
change is absorbed by re-encrypting at the new length — the key is known, so the old
"same size only" restriction of the keystream patch no longer applies.

Delivery: `build/srw_y_pl_otwarcie_v1.zip` (1,910,257 B, SHA-256
`7c2f6eecdc9389458a80345567fa2a878e41611f87a4bbf46be52c2c8a64c49b`) on the owner's
Drive folder, sheet [`OWNER_STEPS_S5_OPENING.md`](OWNER_STEPS_S5_OPENING.md).
The two patched bundles are the owner's own game data rebuilt, so they are **not** in
the repository: `srw-y-translation/build/` is git-ignored and only the zip travels.

Still `runtime_tested = false`. Two open questions the owner's run answers:
does the game accept a bundle whose size changed (Addressables CRC question), and does
the game font carry `ą ć ę ł ń ó ś ź ż`.

## Update 2026-10-25 (later) - v1 crashed, v2 shipped in its place

**Owner report:** after installing `srw_y_pl_otwarcie_v1.zip` the game exits a few
seconds after launch, before anything is drawn.

**v2 = same file size, one merged block.** The builder no longer rebuilds the
container: it decompresses the blocks, rewrites only the 5,116-byte narration table
(padded to the original byte lengths), recompresses, and merges the two LZ4 blocks
around the text into one 256 KiB block. That merge compresses 2,638 B better than the
original pair, which pays for the +749 B the Polish text costs; the leftover 2,638 B
is zero padding at the end of the file and the header's size field is rewritten to
match. Nothing else in either file changes.

| | original | v2 | blocks | sha256 (v2) |
|---|---|---|---|---|
| en-US | 948,652 B | **948,652 B** | 18 -> 17 | `08bc13517dd7c354da2b6956ca0ec3ec51d8ab63c3e8e65fded11714e40879c5` |
| ja-JP | 940,012 B | **940,012 B** | 22 -> 21 | `c92c8764e6a62025d60870c4b648106f90a7874aa6f1017025d45b12a48f7672` |

Verified here: decrypt round-trip, container size == file length, decompressed blob
length unchanged, differences confined to the narration object (en-US
`0x806D4..0x81A67`, ja-JP `0x299FCC..0x29B86B`), UnityPy still reads 37 objects and
24 Polish strings, and the first 208,878 B / 183,465 B of the files are identical to
the originals. Tool: `tools/srw_y_fit_patch.py`. Builds stay git-ignored.

Delivery: `build/srw_y_pl_otwarcie_v2.zip` (1,889,926 B, SHA-256
`ebfec1692b96565b7c1991f0d22f6aa8b451fe610470cfa766ed379b9ce8f88c`) on the owner's
Drive folder, sheet [`OWNER_STEPS_S5B_OPENING_V2.md`](OWNER_STEPS_S5B_OPENING_V2.md)
(KROK 0 restores the originals from the backup, and prints their hashes so the state is
not guessed). The v1 sheet carries an "outdated" banner.

Still `runtime_tested = false` - no PowerShell, no game, no Windows here. Open
questions the owner's run answers: whether the game verifies the bundle against the
Addressables catalog, whether it tolerates a merged block plus zero tail, and whether
the font carries Polish diacritics. If it crashes again, `Player.log` names the
failing subsystem.

## Update 2026-10-25 (koniec dnia) - v2 PRZESZLA TEST U WLASCICIELA

**`runtime_tested = true`.** Po wykonaniu arkusza S5b (KROK 0-3) gra wystartowala,
narracja otwierajaca jest po polsku, wszystkie polskie znaki diakrytyczne sa
widoczne, zaden ekran nie wychodzi za ramke. To pierwsza dzialajaca podmiana plikow
w tym projekcie.

Co to definitywnie rozstrzyga (wczesniej hipotezy):

| pytanie | odpowiedz | dowod |
|---|---|---|
| czy gra sprawdza CRC/hash bundle'a z katalogu Addressables | **nie** | plik o zmienionej zawartosci zostal wczytany, katalog nietkniety |
| czy czcionka ma polskie znaki | **tak** | wlasciciel widzi pelny zestaw ogonkow |
| czy scalony blok LZ4 + zera na koncu pliku sa OK | **tak** | 18 -> 17 i 22 -> 21 blokow, 2,638 / 2,161 B zer na koncu |
| czy tekst dlugosci oryginalu miesci sie w ramkach | **tak** | brak wyjscia za ramke |

Wniosek na przyszlosc: metoda "ten sam rozmiar pliku, ten sam naglowek, podmiana
samych bajtow tekstu, brakujace bajty z placu merge'u dwoch blokow" jest
**potwierdzona w grze** i to ona jest standardem dla SRW Y (narzedzie
`tools/srw_y_fit_patch.py`). Nie przebudowywac kontenera od zera - to wlasnie
zabilo wersje 1.

## Update 2026-10-27 — pierwsze kompletne czytanki `.md` (wydanie referencyjne)

Dostarczono 14 plików `.md` w `docs/reading/pl-2026-10-27/` (sceny w rozdziałach,
deployment, piloci, mechy, encyklopedia) oraz paczkę na Drive
`SRW_Y_CZYTANKI_2026-10-27.zip` (18 375 102 B, SHA-256 `55322200…1ec71f`).
To **wydanie częściowe**: brak zwrotu od tłumacza, 115 153 jawne braki PL.
Tryb `--reference` pokazuje JP jako źródło i EN jako odniesienie, zawsze wyraźnie
oznaczone — nigdy jako polski tekst. Encyklopedia Y ma kompletny, czytelny indeks
tekstów `dic_text_*`, ale biografie/opisy **nie są przypisane** do postaci: 11
assetów właścicielskich z katalogu gry nie ma w żadnej odzyskanej paczce.
`runtime_tested = false`, chronologia wywołań zdarzeń nadal niepotwierdzona.
Szczegóły i lista pozostałych prac: `docs/HANDOFF_READING_CONT_2026-10-27.md`.
Testy: CI 180 passed / 57 subtests; pełne `pytest -q` 525 passed / 27 skipped /
80 subtests w odtworzonym środowisku.


## Update 2026-10-27 — korekta właściciela: czytanki wyłącznie po polsku + kit encyklopedii

Właściciel: „Pliki docelowe czytanek mają być w 100% po polsku — bez żadnych
opcjonalnych innych języków”; domyślny protagonista męski, żeński tylko w
misjach bez wariantu męskiego; powiązanie encyklopedii w deployment jest
niezbędne. Usunięto tryb `--reference` i wszystkie kolumny JP/EN, wycofano
starą paczkę z Drive. 14 plików `.md` w `docs/reading/pl-2026-10-27/` ma
0 linii z pismem CJK/kana i 115 153 jawne `[BRAK PL]`; nowa paczka
`SRW_Y_CZYTANKI_PL_2026-10-27.zip` (2 653 232 B). Zbudowano
`SRW_Y_ENCYKLOPEDIA_PROSBA.zip` (bat+ps1, 11 assetów / 58 461 B), który
właściciel ma uruchomić i odesłać `SRW_Y_ENCYKLOPEDIA.zip`. Testy: pełne
531 passed / 28 skipped / 90 subtests; CI 186 passed / 63 subtests.
Szczegóły: `docs/HANDOFF_READING_CONT_2026-10-27.md`.


## Update 2026-10-27 — drugi kit: 366 grafów zdarzeń

Właściciel poprosił o drugi pakiet po wyjaśnieniu 91 PPtr. Z metadanych
`data/script_graph_bundles.json` (366 bundli, 12 650 148 B, 8 folderów
`StreamingAssets`, w tym 89 priorytetowych / 2 618 505 B) zbudowano
`SRW_Y_GRAFY_PROSBA.zip` (11 749 B, SHA `5cd2220d…02586`) z
`URUCHOM_TO.bat`, `ZBIERZ_GRAFY.ps1`, `CZYTAJ_TO.txt`. Wynik do odesłania:
`SRW_Y_GRAFY.zip`. Generator `tools/build_graph_request.py`, opis
`docs/PROSBA_GRAFY_Y.md`, 7 testów w `tests/test_graph_request.py` + wpis
w `test_ps_kits.py` i CI. Kit encyklopedii pozostaje bez zmian (SHA
`05b684b1…2437`). Oba kity są niezależne.


## Update 2026-10-27 — `SRW_Y_PRESETY3.zip`: 91/91 PPtr, `structural_issues: 0`

Właściciel odesłał wynik czwartego, celowanego kita: 3 bundli (28 023 B,
SHA-256 `92de4597…1b36`), znalezione przez skan pierwszych 512 B każdego bundla
po wewnętrznej nazwie CAB. Wszystkie **3 dokładne pary (CAB, PathID)** trafiają
w obiekty `MonoBehaviour *_preset`; razem z poprzednimi 88 daje **91/91**
wskaźników bez żadnego fuzzy matching. Indeks finalny: `preset_links: 367`,
`presets: 383`, `unresolved_preset_links: 0`, `issues: 0`; misje / piloci /
mechy / tabele bez zmian (533 / 683 / 1 198 / 144).

Nowy dowód `data/final_preset_evidence.json` (generator
`tools/build_final_preset_evidence.py`) zachowuje historyczny
`data/preset_evidence.json` (88/91) bez zmian. `build_reading_y.py` dostał
`--final-preset-evidence`; czytanki w `docs/reading/pl-2026-10-27/` mają teraz
recepcik **schema 5**, `structural_issues: 0`, 115 407 jawnych braków PL,
`polish_only: true`, `runtime_tested: false`, chronologia nadal `false`.
`deployment.md` i `README.md` wypisują 88/91 + 3/3 = 91/91.

Paczka na Drive: `SRW_Y_CZYTANKI_PL_2026-10-27.zip`, 3 103 804 B,
SHA-256 `8bb038fc4b4f3439990d717c5212bb9d0cb8941c795561d47c4383d5175cf877`,
id `1DXBz0q9Nk9suXpIL1Ju9sVQm3KYpGPCV` (stare wersje w koszu). Nowy
deterministyczny generator paczki `tools/build_reading_package.py`.

Testy: **574 passed, 0 skipped, 4 558 subtests** — nowy
`tests/test_final_preset_evidence.py` ma 13 testów opartych wyłącznie na repo.
Szczegóły i komendy odtworzenia: `docs/HANDOFF_READING_WYNIKI_2026-10-27.md` §11.
**Wciąż brakuje zwrotu tłumacza, dowodu chronologii i testu runtime** — wydania
nie wolno ogłaszać pełnym.


## Update 2026-10-28 — Pierwszy częściowy patch PL od tłumacza (`Y_PL1.zip`)

Właściciel odesłał pierwszą, częściową paczkę od tłumacza: `Y_PL1.zip` na Drive
(id `1TaaVxCPfzYLwRluQLnU6QsQNXe0wFBIt`, 7 794 906 B, SHA-256
`eabb640094f076809949b4fd17c030015db1781dfc5527bb972bf768a495a9b9`).
Zawiera 10 plików `.md` w formacie pakietu tłumacza (numerowany element +
`limit:` + `EN:` + wypełnione `PL:`):

| plik | elementy | PL wypełnione | PL puste |
|---|---:|---:|---:|
| `PL/sceny/odcinek-00_a.md` | 7 761 | 2 701 | 2 885 |
| `PL/widoki/00_postacie.md` | 1 910 | 1 874 | 1 |
| `PL/widoki/01_roboty_i_bronie.md` | 1 248 | 1 192 | 0 |
| `PL/widoki/02_cytaty_bitewne.md` | 34 656 | 14 776 | 17 639 |
| `PL/widoki/03_umiejetnosci.md` | 2 694 | 2 150 | 0 |
| `PL/widoki/04_przedmioty_i_slowa.md` | 484 | 475 | 4 |
| `PL/widoki/05_interfejs.md` | 1 635 | 1 528 | 0 |
| `PL/widoki/06_teksty_misji.md` | 1 360 | 1 238 | 0 |
| `PL/widoki/07_swiat.md` | 318 | 310 | 0 |
| `PL/widoki/08_pokrewne.md` | 35 | 35 | 0 |
| **RAZEM** | **52 101** | **26 279** | **20 529** |

To jest **częściowy patch**: nie wszystkie elementy mają `PL:` (puste
pozostają do uzupełnienia w kolejnych zwrotkach). W gicie pod
`srw-y-translation/translations/pl1/PL/` (10 plików `.md` +
`MANIFEST.txt` + `README.md`).

Wyprodukowano deterministyczny ZIP patcha:
`SRW_Y_PATCH_PL1.zip`, 3 180 518 B, SHA-256
`ca67b1ebebd7879b8552c44bb5573c670fedd4e28a5dba1776a652bfd89bed78`,
Drive id `1RKPlZ_aZ2XLU2yDOfR2q4KI_NNdgGY_4` (checksum na Drive zweryfikowany,
bajtowo identyczny).

Pliki to **źródło tłumaczenia**, nie patch do gry — kolejny krok to import
przez `tools/pl_import.py` (wymaga prywatnych źródeł S6 w `local/s6/`,
poza repo) i dopiero wtedy zbudowanie patcha bundle'ów dla patchera v2.

**Wciąż otwarte:** reszta tłumaczenia (ok. 86 635 elementów bez PL w tym
partii), dowód chronologii, test runtime. Wydania nie wolno ogłaszać pełnym.

## 2026-11-04 — patch PL2

Druga zwrotka `Y_PL2.zip` została zweryfikowana i przygotowano patcher
`SRW_Y_PATCH_PL2.zip`; zakres, odtworzenie i testy: `docs/PATCH_PL2.md`.
64 833 wypełnione sloty / 73 341 wystąpień, 4 538 pustych; 27 jawnych
korekt, bez kwarantanny w planie. Przetestowano instalację i cofanie 12/12
oryginalnych bundli offline; nie testowano gry ani Windows. 17 wariantów
scen występuje w indeksie tylko jako EN, JP jest referencją pokrewną.
ZIP na Drive `1EOnylL66TcrsRgGXi6Cp3P3H9qDMdSDs`, SHA-256
`da542d35e2c5b3f734657b44e34762b48f5830c191499daa437ebf955040ff13`.
**2026-11-07:** ten ZIP jest zastąpiony przez
`SRW_Y_PATCH_PL2_v2_DIALOGI_BEZ_LAMANIA.zip` (Drive
`1JF2HezSf_po0nRDDxGqGOKeK27nRZHbU`, SHA-256 `3570cedd…`); poprzedni leży w koszu
Drive, bo różnił się tylko podziałem linii w dialogach — patrz `PATCH_PL2.md`.

## 2026-11-05 — poprawione czytanki PL2

Nowa wersja we wzorze zaakceptowanych czytanek: prolog i 51 misji,
26 251 rozpoznanych polskich wierszy, zestawienie z profilami i encyklopedią.
Misja 36 nie jest na głównej liście i jej scen nie ma w PL2; misja 53 ma
niepełny przekład. Dwa odwołania do plików scen nie są w dostępnym korpusie.
Wydanie, sposób doboru i źródłowe zastrzeżenia: `docs/CZYTANKI_PL2.md`.
ZIP Drive `1AVkLyHkQFrRX4V-TBUPfRMg2YOs2N7Wy`, SHA-256
`9d5ff8f3fc4acebfb8be66f32dcc3f827c2d2f4e5f04ba9fdc57b6039805d730`.

## 2026-11-09 — łamanie linii w opisach umiejętności

Ekran Data Help **nie zawija** tekstu sam — linie w stringu są liniami gracza.
Angielskie tabele mają przejścia, polskie dostały jedno zdanie, bo pakiet dla
tłumacza kazał pisać „w jednej linii”. `tools/wrap_like_en.py` przepisał
**804 wpisy** `translations/pl2/PL/widoki/03_umiejetnosci.md` na tyle samo linii
co `EN:` (18 do przejrzenia, 0 pominiętych, tekst bez zmian na wszystkich 2 694
elementach). Patch z tymi stringami wymaga prawdziwych obiektów tabel — pięć
bundli `*_ja-JP` zbiera `SRW_Y_ZBIERZ_TABELE_JA.zip` (Drive
`1jmyZg2UjBwxL2AgYA115ZPa3_hhw0Fl6`). Szczegóły, ograniczenia
i nazwy bundli: `docs/LAMANIE_LINII_TABEL.md`.

## 2026-11-09 — PL4: pełny patch z połamanymi opisami umiejętności

`SRW_Y_PATCH_PL4_LAMANIE_OPISOW.zip` (5 171 717 B, SHA-256 `136aab63…dfc9`, Drive
`14jd6uYzCjN-p6VhMIMGtzSQu-mYDWr1d`) to cały dotychczasowy patch tłumaczenia z
**1042 wierszami** opisów umiejętności i duchów połamanymi jak angielskie.
Plan wzięty z wydanego PL3 (`narzedzia/plan.json`), tekst podmieniony przez
`tools/apply_breaks_to_plan.py`; 2 wiersze z poprawioną pisownią zachowały ją.
Liczby bez zmian: 73 341 rekordów, 12 bundli, 142 tabele, 181 scen.
Szczegóły: `docs/LAMANIE_LINII_TABEL.md`.

## 2026-11-09 — czytanki PL2 v13: układ tabel i zdublowany akapit

Dwie poprawki ze zgłoszenia właściciela: długie opisy umiejętności pilota i efekty
komend Ducha łamane na dwa wiersze tabeli (dłuższy opis nie rozpycha wiersza poza
okno Notepad++), a akapit encyklopedii powtarzający początek dłuższego opisu jest
usuwany (Forte Tsukinowa, jedna maszyna — 2 przypadki w pliku).
`SRW_Y_CZYTANKI_PL2_POPRAWIONE_v13.zip` 1 542 819 B, SHA-256 `7ab648e6…d1992`,
Drive `1xn3b-ygVI6moaGqY2AcKGqLhXwI01Dxn`; treść bez zmian. Poprawki są w generatorze
(`build_reading_oe_style.py`), a wydane `.md` naprawia `tools/fix_reading_pl2_layout.py`
(idempotentnie). Wydanie **v14** powstaje już w całości z repozytorium
(`python3 tools/rebuild_reading_pl2.py --check`): korpus S6, indeks, linki, fazy,
`translations/pl2/PLAN_PL2.json` i jego audyt — żadnego pliku od właściciela gry.
ZIP: `SRW_Y_CZYTANKI_PL2_POPRAWIONE_v14.zip`, 1 542 817 B, SHA-256 `230b219e…502cc`,
Drive `1p_LK-GJAM755nYis88bNnC0UG3FY-zo6`.

**Cały warsztat jest odtwarzalny z repozytorium** (2026-11-09). Pakiet dla tłumacza
powstaje z `data/` (`--source-dir`), zwrotka zbudowana z planu wraca przez
`tools/pl_import.py` jako ten sam plan (73 296 rekordów, 64 811 slotów, 0 różnic),
a `SRW_Y_PATCH_PL4_LAMANIE_OPISOW.zip` odtwarza się bajt w bajt z
`translations/pl2/PLAN_PL2.json` + `AUDIT_PL2.json` (SHA `136aab63…11dfc9`).
Pilnuje tego `tests/test_patch_pipeline_repo.py`; `local/` nie jest potrzebne.
Pomiar limitów wskazał 25 linii dłuższych niż węższe powtórzone pole (plan powstał
w imporcie bez limitów). Tekst zostaje bez zmian — skrócone warianty czekają
w `docs/ZASTRZEZENIA_LIMITOW.md` na wypadek zrzutu z zachodzącym napisem; test
pilnuje, żeby nowych takich linii nie przybywało. Nic do decyzji właściciela.

## 2026-11-06 — dodatek 8.1: 299 elementów w 6 scenach, bez ruszania v8

Paczka v8 (ta z Dysku, `plik_dla_tlumacza_v8.zip`) ma 611 scen i 116 056 elementów;
korpus z japońskim ma 116 359. Różnicę — **299 elementów w 6 scenach** — dostaje tłumacz
jako osobny plik `odcinek-99-dodatek.md` w paczce `SRW_Y_PACZKA_v8_1_DODATEK.zip`
(17 921 B, SHA-256 `fd794deb…4215b2`). Numeracja dodatku jest lokalna (`D1/6 … D6/6`),
więc żaden numer v8 się nie zmienia i żadna wypełniona linia `PL:` się nie przesuwa.
Nowe wiersze i dolany japoński leżą w `data/s6-extra/` — korpus `data/s6-full/` jest
przypięty sumą do indeksu czytanek i musi zostać bajt w bajt. `data/s6-full/` wrócił do
sumy `03455b67…`, a warstwa `tools/s6_extra.py` dokłada dodatki we wszystkich miejscach,
które czytają korpus. Szczegóły: `docs/DODATEK_8_1.md`. Testy: 774 passed.

## 2026-11-06 — nazwy Rozkazów ducha: pełne słowa w budżecie 10 znaków (patch PL5, czytanki v15)

Do v8 limit nazwy Ducha liczył się z długości angielskiego słowa (`魂`/„Soul” → 4),
więc tłumacz pisał skróty: „Dus.”, „Mił.”, „Zawz.”, „Cel.str.”. Prawdziwa szerokość
pola to 10 znaków (`威圧`/„Intimidate”). `tools/improve_spirit_names.py` podmienia
w planie **30 nazw** na pełne słowa („Dusza”, „Miłość”, „Zawziętość”, „Pewny cel”),
nie ruszając niczego innego. Wyszło z tego: patch **`SRW_Y_PATCH_PL5_NAZWY_DUCHOW.zip`**
(5 172 143 B, SHA-256 `e392f77e…0989c`, Drive `1mrpSKP4zXzmctizyRKS0mKKqrzT7RgLk`)
i czytanki
**`SRW_Y_CZYTANKI_PL2_POPRAWIONE_v15.zip` (1 547 358 B, SHA-256 `9cb4e118…df9ab`,
Drive `1zUbRe-VNeXsxCZ2c-9m6imWd-XkLQPSf`). Szczegóły
i pełna tabela: `docs/NAZWY_DUCHOW.md`. Testy: 784 passed.

## 2026-11-06 — każde scalenie do `main` wydaje nową paczkę SRW Y

Wydania Y działają teraz tak jak OE: `.github/workflows/release-y.yml` po scaleniu do
`main` (zmiana w `srw-y-translation/**`) testuje, buduje paczkę, składa metadane i opis
i sam zakłada wydanie z tagiem `patch-y-<przebieg>-<sha8>` oraz czterema załącznikami
(instalator, `SHA256SUMS.txt`, `PL_COVERAGE.json`, `RELEASE_INFO.json`). Pull requesty
tylko budują i testują — nic nie publikują. Opis wydania składa nowe
`tools/build_y_release_notes.py`: liczby z JSON-ów, „Zmiany w tej wersji” z tematu
commita, przycięte do kilku linii (komunikat merge'a z GitHuba ma ich kilkaset).
Testy: `tests/test_release_notes.py` (8 przypadków: liczby, link do załącznika, brak
nieuzupełnionych pól, przycinanie komunikatu, zapis pliku). Całość: 792 passed.

## 2026-11-06 — pierwsze wydanie patchera SRW Y w GitHub Releases

Patch PL5 jest opublikowany jako wydanie
<https://github.com/szybkoiwyraznie-rgb/mtgcrawler/releases/tag/patch-y-pl5-e220dfef>
— obok paczek OE EN/PL, z jawną informacją, że tłumaczenie jest niepełne
(tabele 44 184/44 196 = 99,97%, scenariusz 29 017/116 359 linii = 24,94% w 181 z 615 scen).
Załącznik `srw-y-translation-pl-v5.zip` (5 172 143 B, SHA-256 `e392f77e…0989c`) jest
podlinkowany z Dysku, bo `uploads.github.com` jest zablokowany w piaskownicy budującej
paczkę; pliki wydania (`SHA256SUMS.txt`, `PL_COVERAGE.json`, `RELEASE_INFO.json`)
składa `tools/build_y_release_meta.py`, a dokłada je workflow
`.github/workflows/release-y.yml`. Testy: 784 passed.

## 2026-11-11 — czytanki SRW Y z przekładu PL8 (v16), w formacie właściciela

Wydanie `docs/reading/pl8-oe-format/`: **prolog + 58 misji**, 29 794 wiersze scen,
0 braków. Poprzednie `pl2-oe-format` (v15) miało prolog + 51 misji i 26 251 wierszy.
Układ zgodny z decyzją właściciela z 2026-11-08: **cały scenariusz w jednym pliku**
(`srwy_scenariusz_PL.md`, 1 988 650 B), osobno tylko `srwy_mission_deployments.md`
(8 061 498 B), gdzie profile pilotów, mechów i hasła encyklopedii są wklejane przy
pierwszym wystąpieniu obiektu (3 837 kart wobec 3 288 w v15).

`SRW_Y_CZYTANKI_PL8_v16.zip` — 1 787 350 B, SHA-256
`56e60ef61e66003c864198e674a0406786570f40eb5a5910a2706f19afe0c62f`, trzy człony,
bez zagnieżdżonego archiwum.

Odtwarzalne z samego repozytorium: `python3 tools/rebuild_reading_pl8.py --check`
(korpus S6, indeks, linki, fazy scen, `translations/pl3/PLAN_PL8.json` + audyt).
`rebuild_reading_pl2.py --check` nadal odtwarza v15 **bajt w bajt** — etykieta
zwrotki jest teraz parametrem (`--label`), a brzmienie tekstów PL2 nie drgnęło.

Testy SRW Y: **858 passed, 4 558 subtests**.

### Błąd, który to poprzedził

Wydania z 10 listopada (`docs/reading/pl-2026-11-10/`) **nie było w tym formacie**:
użyłem `build_reading_y.py`, czyli pierwszego generatora z początku projektu, który
dzieli skrypt na `rozdzial-01..07.md` i osobne `piloci/mechy/encyklopedia`, a paczkę
składa z zagnieżdżonym ZIP-em. Pominęło to kilkanaście wersji poprawek. Katalog
został usunięty, a historyczny `pl-2026-10-27/` przywrócony. Poprawki w
`build_reading_y.py` zostają, bo `Reader`/`jsonl` są wspólną podstawą także dla
`build_reading_oe_style.py`.

## 2026-11-15 — czytanki PL8 v17: misje samouczkowe i bonusowe + korekta „………”

Zlecenie właściciela: misje samouczkowe (m0900–m0939) i misje bonusowe/DLC
(m0951–m0965) mają być przetłumaczone i znaleźć się w Czytankach. Tekst był już
w zwrotce; brakowało 5 wierszy `「………」` (pusty korzeń powtórzenia w
`odcinek-09.md`) — domknięte korektą techniczną nr 25 (polecenie właściciela
2026-11-15), plany PL3/PL8 przebudowane: **85 620 rekordów** (SHA-256
`e704c2f2…`), scenariusz 41 296 / 116 359 (35,49%). Wydany patch PL9/PL10 bez
zmian. Szczegóły: `docs/EXPERIMENT_LOG.md`.

Wydanie `docs/reading/pl8-oe-format/` (v17): **prolog + 58 misji głównych +
45 misji dodatkowych + 5 scen bez wpisu misji**, 30 412 wierszy scen, 0 braków.
Sceny `cse20_0952–0955_0999900` i `cse20_0962_0999900` nie mają wpisu misji
w danych gry — stoją na końcu z jawną adnotacją, bez zmyślonej misji
(`docs/MISJE_Y.md`). Sceny samouczkowe `cse20_0900_0000000a–0000004a` (rozmowy
systemowe, 1002 wiersze) nie mają przekładu i nie wchodzą do wydania — podane
wprost w README i front matter.

`SRW_Y_CZYTANKI_PL8_v17.zip` — 1 808 002 B, SHA-256
`ee667fc285495973f89ef73c06ed342e95fb0d109d2abf7fb3e4b993be1dbf45`,
**Dysk** (folder wydań SRW Y, ten co PL10 i v16):
`1neT9VIx3oZOqzzebWd7xJZpO79Xg9iYV`.
Odtwarzalne z samego repozytorium: `python3 tools/rebuild_reading_pl8.py --check`
(wersja domyślna `v17`); `rebuild_reading_pl2.py --check` nadal odtwarza PL2
bajt w bajt. Testy SRW Y: **942 passed, 4 578 subtests, 0 skipped**.

## 2026-11-17 — czytanki PL8 v18: formy jednostek w deployment

Zlecenie właściciela: w `srwy_mission_deployments.md` mają się znaleźć mechy
w formach po transformacji (np. Getter Kirik), bo deployment pokazuje tylko
wersję bazową. Odczytane z danych **pięć mechanizmów** zmiany rekordu
(`transformations` — cykl Gettera z pilotami; `mapTransformation`
— para ląd/przestrzeń VF-31; `awakes` z `afterRobotBasisId` — przebudzenia
(Hyper Mode God Gundam, Bio-Sensor Zety, Psycho-Frame Nu, Super Mode
Shuffle Alliance); `retrofits` — pary Lancelot/Guren/Re-GZ/Mass-Nu;
`uniteds` — Dynazenon + Grid Knight → Kaiser Gridknight). Przy jednostce na
liście ląduje adnotacja z formami, a pod jej kartą stoją pełne karty form
(adnotacja + `## Nazwa — forma…`); formy o tej samej nazwie i rodzaju pokazano
w misji raz. **Łączeń nieobecnych w danych nie dopisujemy**: Cybaster→Cybird
istnieje tylko jako cytat bitewny („Cybird, change!"), Wing Gundam Zero ma
Zero System bez zmiany rekordu, Macross nie ma rekordów trybu pilota —
jedyna forma VF-31 to para ląd/przestrzeń.

Bramka wydania: treść aktywna tylko poza PL1/PL2 — `rebuild_reading_pl2.py
--check` nadal bajt w bajt (README/scenariusz PL8 bez zmian). Deployment
8 272 208 → 8 372 954 B (SHA-256 `8970d9fce42d…`), receipt `4de6b35b353e…`
(`translated_used` 32 628 → 32 654, `missing` 0). `SRW_Y_CZYTANKI_PL8_v18.zip`
— 1 815 595 B, SHA-256
`b5e87435f1617aa15dd00f40f00a962e8c402f0b94d45d272a046c1d1b16279c`,
**Dysk**: `1NVT87tjxSZ2l5F6ZWk2rCchrOtKMlc8m`. Testy: **942 passed,
4 578 subtests, 0 skipped**. Szczegóły: `docs/EXPERIMENT_LOG.md`.

## 2026-11-19 — czytanki PL8 v19: numeracja Akurasu i „Mapa taktyczna”

Zlecenie właściciela, dwie części. **(1) Nagłówki:** usunąć nazwę gry i numer
misji z danych gry („niezgodny z moimi danymi”), zamiast tego numeracja wiki
Akurasu z pliku `data/akurasu_missions_list.txt` (Dysk): `# Misja 1-2A:
Przebudzenie niebiańskiego demona`, misje poboczne jako `Misja poboczna …`
(wiki dzieli ten sam numer Main/Side — obie „2-2” są w wydaniu). Wiki nie
listuje samouczków i bonusów — decyzja właściciela (pytanie2026-11-19):
etykiety `# Samouczek 900…` / `# Bonus 963…` z numerem gry; prolog bez
numeru. **(2) Mapa taktyczna:** wymiany sytuacyjne (`dlgev`, w danych bez
wierszy-lokacji) dostają `### Mapa taktyczna` przy każdym wejściu z sekcji
lokalizacyjnej — kotwica właściciela trafiona dokładnie (przed „Żołnierz
oddziału D2”),98 nagłówków. Sceny `sdemo` bez nazwy lokacji to cutsceny —
nie etykietowane. Wszystko bramką `label not in ('PL1','PL2')`.

README `dbe38a1cd014`, scenariusz `5f22caaf3615`, deployment `4d7c6419eb61`,
receipt bez zmian `4de6b35b353e`. `SRW_Y_CZYTANKI_PL8_v19.zip` — 1 815 892 B,
SHA-256 `a9702f78e2419511c091d3969da7c12a748f3d0478d38651e93536e24e392801`,
**Dysk**: `13JHxdebHHdX-Zc2VU7p-XAjqwdhAmmy-`. `rebuild_reading_pl8.py
--check` zielony (domyślna wersja `v19`); PL2 `--check` i raport braków bajt
w bajt. Testy: **942 passed, 4 578 subtests, 0 skipped**. Szczegóły:
`docs/EXPERIMENT_LOG.md`.

## 2026-11-19 — czytanki PL8 v20: chronologia scen z grafów misji

Zlecenie właściciela (misja 1-3A): ciąg scenariuszowy na mapie taktycznej nie
może być rozdzielany wstawkami — wymagana kolejność `(1),(3),(4),(5),(6),(7),
(2),(8),(9)`. Zasada odkryta w `SRW_Y_GRAFY.zip`: **udowodniony liniowy
łańcuch scope'u grafu misji** (`TalkStartUnit`/`SubgraphUnit` po kolei w
korzeniu start/event/clear) jest chronologią — sceny w łańcuchu dostają
wspólną kotwicę (min. `string_id`) i pozycję, grupa jednej fazy jedzie
w kolejności grafu; tabele warunkowe i bez wpisu w grafie zostają jak były
(nowe `tools/build_scene_talk_chains.py` → `data/scene_talk_chains_y.json`:
176 assetów, 1613 tabel, 216 wywołań wariantowych, 2 konflikty odrzucone).
Misja 1-3A teraz dokładnie wg właściciela (Kopuła → mam tu → Halo → Ach →
Koniec → J-jest → Pilot → Tak po → Udało); scenariusz: 514 linii
przestawionych w 23 misjach, liczba linii bez zmian. Bramka `wiki_active` —
PL1/PL2 nietknięte.

README `dbe38a1cd014`, scenariusz `cea3f2303190`, deployment `4d7c6419eb61`,
receipt bez zmian `4de6b35b353e`. `SRW_Y_CZYTANKI_PL8_v20.zip` — 1 817 780 B,
SHA-256 `30d0f2e1b5c62380…`, **Dysk**: `1Ou48VDuFztiOYzlFAXasbF0g_s6eLEhG`.
`rebuild_reading_pl8.py --check` zielony; PL2 `--check` i raport braków bajt
w bajt. Testy: **942 passed, 4 578 subtests, 0 skipped**. Szczegóły:
`docs/EXPERIMENT_LOG.md`.

## 2026-11-23 — czytanki PL8 v21: deployment według faktycznego rozstawienia

Zlecenie właściciela (sześć punktów) do `srwy_mission_deployments.md`.
**(a) Rozstawienie:** pełne karty — parametry, zdolności, komendy Ducha,
uzbrojenie — mają tylko maszyny i piloci z presetów danej misji; postacie
mówiące wyłącznie w dialogach dostały minimalny wpis (nazwa, `**Seria:**`,
`**Encyklopedia:**`) w sekcji „Postacie występujące tylko w dialogach”.
Wcześniej każdy mówiący pilot z rekordem dostawał pełną kartę.
**(b) Braki:** bez formułek („opis przy pierwszym wystąpieniu…”, „Brak
umiejętności…”, „Brak rozkazów ducha…”, „Brak zdolności…”, „Brak uzbrojenia…”,
`[BRAK PARAMETRÓW]`, tabela samych zer, „Ruch: — · Sloty części: —”) — sekcja
po prostu się nie pojawia. **(c) Warianty danych:** przy powtórzonej nazwie
jeden rekord, ten z największą liczbą niezerowych danych
(`canonical_variants`); zniknęły numery „wariant danych 2/3”.
**(d) ???:** listy i karty pomijają byty nieoznaczone w danych (`is_unknown`).
**(e) Bohater:** dokument opisuje przebieg z Crossem; rozstawienia drugiego
protagonisty (flagi `M000A_MHERO`/`M000B_FHERO`) są odfiltrowane
(`hero_placement`), a Misja 1-1F — otwierana wyłącznie wariantem bohaterki —
jest pominięta w całości. Forte zostaje tylko tam, gdzie mówi w misji Crossa.
**(f) Bez zmian:** „Hasła encyklopedii w dialogach tej misji” i „Serie
reprezentowane w misji”.

Bramka: `compact = label not in ('PL1','PL2')`. Deployment
8 373 500 → 4 092 423 B; 102 bloki misji (bez 1-1F), 641 kart maszyn i form,
2 235 wpisów dialogowych. README `287800aded91`, scenariusz `cea3f2303190`
(bez zmian), deployment `9c1df887d5bb`, receipt `ccfb266da6bb…`
(`translated_used` 32 654 → 32 627, `missing` 0).
`SRW_Y_CZYTANKI_PL8_v21.zip` — 1 460 070 B, SHA-256
`e790fa5b52f251ecf36d1d6084e1c4f9a390cfbfcc51d8d7854fb4828ed89fc0`, MD5
`33339ab75ed691c7508534dd6003bbd4`, 3 pliki, **Dysk**:
`1mZxRG47e7szoBdrMqw-7t6g05V8O90DO` (folder
`1NRzLJq9HFPO1in9ml4MbQBu1Sfnn03Lr`; metadane po wysyłce zgodne — rozmiar
i MD5). v20 zostaje na Dysku (`1Ou48VDuFztiOYzlFAXasbF0g_s6eLEhG`).
`rebuild_reading_pl8.py --check` zielony (domyślna wersja **v21**);
`rebuild_reading_pl2.py --check` bajt w bajt (`998910abda45`). Testy:
**946 passed, 4 578 subtests, 0 skipped**. Szczegóły: `docs/EXPERIMENT_LOG.md`.
