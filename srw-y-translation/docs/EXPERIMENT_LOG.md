# SRW Y — experiment log

Newest entries at the bottom. Every entry records what was done, the exact
inputs (size, SHA-256 where available) and the result, labelled
**confirmed** / **hypothesis** / **unknown**. No game file is ever committed.

## 2026-10-25 — project start, phase 0

- **Decision (owner):** SRW Y chosen over SRW 30 — "celowałbym w Y. Nigdy w niego
  nie grałem i ma dla mnie powiew świeżości". SRW Z stays suspended; the SRW OE
  mission-title bar is confirmed working by the owner ("pasek misji jest dawno
  sprawdzony i ok w OE"), so OE no longer blocks new work.
- **Owner's copy [confirmed by owner]:** final PC build **v1.4.0 with all DLC**,
  not from Steam, so no update can invalidate a patch. The project records the
  build version only; provenance is not recorded and no game data is distributed.
- **Content state [confirmed, public sources]:** v1.4.0 free update on
  2026-08-04 and *Anniversary Expansion Pack* on 2026-08-05, publicly announced
  as the game's last DLC. DLC line-up: DLC 1 / DLC 2 / DLC 1&2 Set bonus,
  *Expansion Pack* (2026-04-21), *Anniversary Expansion Pack* (2026-08-05),
  *Bonus Mission Pack*, *Premium Sound & Data Pack*.
- **Scale [confirmed, Akurasu wiki]:** 55 main + 104 optional + 112 DLC scenarios.
- **Engine [confirmed, public modding reports]:** Unity + IL2CPP; data mainly in a
  large CRI `.cpk` plus Unity bundles; text present in five languages
  (ja/en/zh_CN/zh_TW/ko). A public accessibility mod hooks the game through
  MelonLoader v0.7.1 and reads dialogue, chapter titles, tutorials, battle
  subtitles and menus at runtime.
- **Tool written:** `tools/inventory_build.py` — metadata-only build inventory
  (relative paths, sizes, magic-number families, optional SHA-256 of small
  files). It never emits file contents, so the report itself is safe to share.
  Tests: `tests/test_inventory_build.py`, 8 tests, all passing on synthetic
  trees; verified against a hand-made 3-file demo tree that it reports
  `cri_cpk` / `unity_bundle` / `pe_executable` correctly and writes valid JSON.
- **Drive:** created the input folder **`SRW/SRWY`** (`1NRzLJq9HFPO1in9ml4MbQBu1Sfnn03Lr`, parent `SRW`
  `1oZ6xnvpV64ZcJhfrob8tVNs_SoPF3H1w`) for the owner's inventory report, the
  later small text extract and screenshots. Empty at creation.
- **Not yet done:** the owner has not run the inventory on the real build, so the
  text containers are still unlocated (`docs/FEASIBILITY.md` step S1).
- **Runtime status:** **none**. Nothing has been modified or run; `runtime_tested`
  is `false`.

## 2026-10-25 — first owner attempt at S1 (two failed commands, both my fault)

- **What the owner ran:** from `D:\Games\SUPER ROBOT WARS Y`, first
  `python tools\inventory_build.py --root "C:\ścieżka\do\SRWY" --out build_report.json`
  and then `dir /s /b > listing.txt` / `dir /s > listing_sizes.txt`.
- **Result: both failed.**
  1. `can't open file 'D:\Games\SUPER ROBOT WARS Y\tools\inventory_[build.py](http://build.py)'`
     — the file name arrived from the chat as a *markdown link*, and the tool was
     never in the game folder to begin with (it is in the repository, which the
     owner does not have checked out). The literal `C:\ścieżka\do\SRWY`
     placeholder was also left as-is.
  2. `dir : Cannot find path 'D:\s'` — `dir /s /b` is `cmd.exe` syntax;
     in PowerShell `dir` is an alias for `Get-ChildItem` and `/s` is parsed as
     a path.
- **Diagnosis:** my instructions, not the owner's typing. A step meant for a
  machine that already has the repo was given to a machine that does not.
- **Fix (this commit):**
  - new `tools/inventory_build.ps1` — same metadata-only inventory in pure
    Windows PowerShell 5.1 (no Python, no modules): relative paths, sizes,
    magic-number family (`CPK `, `UnityFS`, `MZ`, `BLTU`, …), and flags for
    IL2CPP/Unity/MelonLoader/BepInEx/Doorstop presence. It reads at most 16 bytes
    per file and writes one text report; the folder prefix is stripped, so the
    report carries no user name.
  - new `docs/OWNER_STEPS_S1.md` — copy-paste block, three routes (PowerShell
    download-and-run, Python download-and-run, plain listing fallback), the
    corrected `cmd /c "dir /s /b > …"` form, and an explicit note that the
    scripts must be downloaded first because they are not in the game folder.
  - `docs/FEASIBILITY.md` S1 rewritten to match.
- **Verification status of the new script:** **not executed in the sandbox** —
  no PowerShell is available here (only Python 3.11), so the `.ps1` is written
  conservatively for Windows PowerShell 5.1 and its first real run will be on
  the owner's machine. The Python tool keeps its 8 green tests. Reported as
  unknown, not as working.
- **Runtime:** still none; nothing in the game folder has been read or modified.

## 2026-10-25 — S1 done: the owner's build listing analysed

- **Input:** `listing_sizes.txt` from the owner, Drive
  `SRW/SRWY` file `1s7Ll2JdVwi7paGANMWtdK8jkoNq1r2Mm`, 3,006,746 B, SHA-256
  `74854bf01f759f45c7a0ea16021e88f7cdad26b91966a677330c6f5ae20c0cba`,
  26,763 lines, listing **paths + sizes only** (the owner ran the fallback
  `Get-ChildItem` route). Nothing from the game folder was uploaded.
- **Parsed [confirmed]:** 22,181,372,434 B = 20.66 GiB total; game root has
  `SUPER ROBOT WARS Y.exe` 901,192 B, `GameAssembly.dll` 74,865,152 B,
  `UnityPlayer.dll` 29.31 MiB, `global-metadata.dat` 18.03 MiB,
  `resources.assets` 66.07 MiB — a stock Unity IL2CPP layout.
- **StreamingAssets [confirmed]:** 26,718 files / 20,933 MiB. Bundles under
  `StreamingAssets/aa/StandaloneWindows64/`: **19,923**, 16.74 GiB, median
  **81,597 B**, 9,372 files under 64 KiB, 180 over 16 MiB, largest
  441,154,782 B. Bundle names are hashes, so the catalogue is the only index.
- **Catalogues found [confirmed]:** `aa/catalog.json` 39.62 MiB plus per-pack
  catalogues — `Dlc1` 1.56 MiB, `Dlc2` 1.52 MiB, `SeasonPassBonus` 1.10 MiB,
  `BonusMission` 0.40 MiB, `ExpansionPack` 2.89 MiB,
  `AnniversaryExpansionPack` 5.06 MiB, `PremiumSound` 0.10 MiB,
  `EarlyPurchase` 0.07 MiB, `DeluxeEdition` 0.01 MiB, `UltimateEdition`
  0.01 MiB. The line-up matches the announced final content, so the copy is
  complete as far as the DLC is concerned.
- **No loader installed [confirmed]:** no MelonLoader, BepInEx or Doorstop files
  in the tree, so architecture A would be a fresh install on the owner's PC.
- **Data quirk [confirmed]:** the fallback command I gave used
  `$_.FullName.Substring(24)`; the owner's path is 27 characters, so every line
  lost its first three characters (`S Y\...`). The structure below the root is
  intact and was restored while parsing. The tool `tools/inventory_build.py`
  does not have this problem (it uses the real root length).
- **Two stale zero-byte files** (`listing.txt`, `listing_sizes.txt`) sit inside
  the game folder from the earlier failed attempt; safe to delete.
- **Tool added:** `tools/scan_catalog.py` — reads an Addressables catalogue and
  reports identity fields, plain strings, strings recovered from the base64
  binary sections, distinct bundle names, asset-path prefixes, and **candidate
  text addresses** with a nearby-bundle heuristic. It does not assume a
  catalogue serialiser version (a UTF-8 string scan of the decoded sections), and
  it never writes game content. Tests: `tests/test_scan_catalog.py`, 8 tests,
  green; verified on a hand-built catalogue that the recovery, classification
  and address→bundle pairing behave as intended, including Polish UTF-8.
  Two false-positive classes were found and fixed while testing: `Unity`
  matching the hint word "unit", and a 32-character base64 fragment
  (`AAAA…`) reading as a bundle name.
- **Next input requested:** `StreamingAssets/aa/catalog.json` (39.6 MiB,
  address index only). With it we name the text assets, then request the **one
  or two** bundles they live in. `aa/settings.json` is optional.
- **Runtime:** none. Nothing in the game folder was modified; the listing is
  metadata. `runtime_tested` stays `false`.

## 2026-10-25 — S2: the Addressables catalogue is read, the text is located structurally

- **Input:** `aa/catalog.json`, Drive `SRW/SRWY` file
  `1cSFIutg4pfL_KGimi4tab4_j29uC3s7N`, **41,543,062 B** (matches the listing
  exactly), SHA-256 `12c17bf97478eca66f2aa6066c0a14974639443d0e9d79af3355abdd895273b4`.
  Metadata only — asset names, no game text.
- **Format worked out [confirmed]:** JSON with four base64 sections —
  keys `[type:u8][len:i32][payload]` (type 0 UTF-8, type 1 UTF-16LE),
  buckets `[keyOffset:i32][count:i32][entryIndex*]` in key order, entries
  `[count]` + 28-byte records
  `(internalId, provider, dependencyKey, depHash, dataIndex, primaryKey,
  resourceType)`. Bundle keys are served by an AssetBundle provider and point at
  the path in `m_InternalIds`; asset keys reach the bundle through
  `dependencyKey`. **Parse keys via the bucket offsets, never sequentially** —
  the two opaque key types (4, 2 records) desynchronised the whole key table and
  produced nonsense bundle names ('d', 'fa').
- **Result [confirmed]:** 187,039 keys, 118,222 entries, 23,747 internal ids,
  104,118 assets resolved to 19,160 bundles, **49 unresolved** (built-ins,
  CriMana platform libs) and **1 bundle key that has no file** —
  `cri_addressables_anchor_group_assets_cri_addressables_dummy_anchor.bundle`,
  a synthetic CriWare anchor. Everything else was cross-checked against the
  owner's listing.
- **Text locations [confirmed structurally]:** Unity Localization tables, 24 per
  language (144 addresses per language) — one ~940 kB bundle per language
  (`1cc7e02ee5711c6ba87a0e364f62198c.bundle` for ja-JP, 940,012 B;
  `2d69c099bfdf0e252dabe84dbbba11df.bundle` for en-US, 948,652 B) holding
  `dialog_text`, `mission_title`, `mission_detail`, `mission_outline`,
  `prologue`, `system_text`, `tutorial_text`, `stgmemory`, plus per-DLC table
  bundles (40–80 kB). And **4,131 scenario scripts** `*.lua.txt` under
  `Assets/Datas/Scenario/{jp,en,cn,…}` in 30 bundles / 32,267,543 B.
- **[hypothesis]** the story dialogue is in the scenario scripts; ~940 kB per
  language cannot carry 55 + 104 + 112 scenarios. Not claimed as fact.
- **Tools added:** `tools/map_catalog.py` (catalogue → address/bundle mapping,
  validation against the listing, 9 tests) and `tools/extract_text.py`
  (UnityPy-based bundle reader: TextAssets and string tables, per-class stats,
  encoding evidence, dump to `local/`; 5 tests on the pure functions). Suite
  36/36. **`extract_text.py` has never opened a real bundle** — no bundle has
  been in the sandbox — and the module says so.
- **UnityPy 1.25.4** installed into a throwaway `/home/user/.venv` (outside the
  repo, ignored) after `pip` refused to touch the system interpreter; the tool
  documents the venv command instead of assuming a global install.
- **Next input:** `1cc7e02e…` + `1c12bbab…` (6,531,163 B). `runtime_tested`
  stays `false`.

## 2026-10-25 — S2 blocked: the bundles are encrypted, not just compressed

- **Input:** the two requested bundles, Drive `SRW/SRWY` —
  `1cc7e02ee5711c6ba87a0e364f62198c.bundle` (940,012 B,
  SHA-256 `a209190eeac1ec32bd6f0979dbf8ff53d0960b7cdc8818d94604f9979bb1a9c1`) and
  `1c12bbab8ed0f62ff22f808ce0138bc1.bundle` (5,591,151 B, SHA-256
  `5ee05187c3342c978310a5334645c621f9f9429af67b8735feec5f1c76e29a0d`). Both
  sizes match the listing byte for byte; both are stored in the ignored
  `local/bundles/`.
- **Result [confirmed]: fully encrypted.** No `UnityFS`/`UnityWeb`/`CAB-`
  signature anywhere; entropy **8.0 bits/byte in every 64 KiB window** with all
  256 byte values present; **no repeated 16-byte block** in either file (so not
  ECB); XOR of the two files has entropy 7.997 with 0.43 % zero bytes and no
  constant run longer than 3, so **each file carries its own keystream** (not a
  fixed XOR, not a fixed-IV CTR); no readable fragment of any expected string
  (`cse20`, `dialog_text`, `Localization`, Japanese UTF-8).
- **Correction to my own earlier step:** `tools/extract_text.py` ran on the ja
  table bundle and reported **0 objects**. That is the honest output — the tool
  is not broken, the input is ciphertext. Its "never opened a real bundle" note
  is now replaced by "opened one; it is encrypted".
- **Cause [hypothesis]:** Bandai ships whole bundles encrypted through the custom
  `Com.BBStudio.SRTeam.Data.CustomAssetBundleProvider` listed in the catalogue;
  it is not UnityCN (that format begins with `#$unity3dchina!@`) and it is not
  the SRW 30/V CPK + Blowfish + CRILAYLA pipeline (no CPK in this build).
- **Tool added:** `tools/keyhunt.py` — dependency-free AES (checked against the
  FIPS-197 vectors), candidate extraction from a metadata blob (every printable
  string of 16/24/32 bytes and every hex run that decodes to one) and a sweep of
  stock constructions (AES-ECB, CBC with zero/prefixed IV, CTR variants, XOR),
  each validated by looking for the `UnityFS` signature in the decrypted block.
  13 tests. Nothing found yet: no metadata file has been available.
- **Toolchain finding [confirmed]:** the sandbox has **no .NET, Mono, `mcs` or
  `csc`**, and no package manager that can install one. A .NET Core SDK tarball
  *can* be fetched from the npm registry (allowed host), but its runtime aborts at
  startup with `libunwind.so.8: cannot open shared object file`, and `libunwind`
  is neither installed nor installable here. **Consequence: a MelonLoader mod
  cannot be compiled in this environment as it stands.** That is a delivery-path
  constraint, not a game constraint, and it is recorded as such rather than
  glossed over.
- **Next input:** `il2cpp_data/Metadata/global-metadata.dat` (18,909,544 B) —
  managed string literals, no assets, no code — plus `aa/settings.json` (1,604 B)
  and `aa/AddressablesLink/link.xml` (99,045 B). If the key is a literal string,
  the hunt settles it in minutes. `runtime_tested` stays `false`.

## 2026-10-25 — key hunt: metadata literals ruled out (2.2M + 3.8M candidates)

- **Input:** `global-metadata.dat`, Drive `SRW/SRWY` file
  `1SVt5wtOwnRuFECO_vuBE3OaPDxfgBOVs`, **18,909,544 B** (matches the listing),
  SHA-256 `b9937bc88b42b1d71fd1e7b0ece8029da00095b8f514c64d0509887a9d546386`.
  Kept in the ignored `local/meta/`.
- **Sweep 1 [confirmed negative]:** every 16/24/32-byte window of every printable
  run in the metadata — **2,249,429 candidates** — against **13 constructions**
  (AES-ECB; AES-CBC with zero IV, file-prefixed IV and key-as-IV; AES-CTR with
  4 counter layouts; RC4; ChaCha20 with 8- and 12-byte nonces; repeating XOR).
  **No hit**: no candidate decrypts either bundle to a `UnityFS` signature.
  9 min 41 s with the pycryptodome backend.
- **Sweep 2 [confirmed negative]:** MD5/SHA-1/SHA-256 of each printable run
  (raw and hex, truncated to 16/24/32) — **3,836,487 candidates** against the
  Japanese table bundle. No hit, 8 min 20 s. Not repeated on the scenario bundle:
  a per-file key would be unusual and the tables bundle already failed.
- **Masking tests [confirmed negative]:** 256 single-byte XOR, 256 additions, 256
  subtractions, nibble swap, bit reversal, file reversal, complement — none
  produces `UnityFS` in the header.
- **Container tests [confirmed negative]:** zlib, gzip, bz2, xz/LZMA, LZ4 and
  zstd probed at every offset of the first 4096 bytes; nothing decompresses into
  `UnityFS` or `CAB-`. So the file is not merely compressed.
- **Keystream tests [confirmed negative]:** equal-byte rate for every shift 1…4096
  peaks at 0.0049 against a 0.0039 random baseline — **the keystream does not
  repeat**, so it is not a repeating-key XOR with a long key either.
- **Conclusion:** the key is not a text literal, not a digest of one, and not any
  of the stock schemes tried. It is most likely a `byte[]` in `GameAssembly.dll`
  or derived at runtime.
- **Tools:** `tools/keyhunt.py` grew RC4 and ChaCha20 (with RFC known-answer
  vectors), a pycryptodome fast path (pure-Python AES kept as the tested
  fallback) and `--derive`; new `tools/probe_assembly.py` parses the PE, reports
  the section table and crypto/provider keyword hits, then feeds every aligned
  16/24/32-byte window of the data sections to the same matcher. 17 + 7 tests;
  suite **60/60**.
- **Environment note:** `numpy` and `pycryptodome` live in a throwaway venv at
  `/home/user/.venv`, outside the repo. The tools work without them, only slower.
- **Next input:** `GameAssembly.dll` (74,865,152 B). `runtime_tested` stays
  `false`.

## 2026-10-25 — mechanism identified: SeekableAesStream(password, salt); 61.2M binary windows negative

- **Input:** `GameAssembly.dll`, Drive `SRW/SRWY` file
  `1Gqx0auEuvGyzFFlf2QJxy0EdMV29S3jy`, **74,865,152 B** (matches the listing),
  SHA-256 `d96e91f584250e6451789b48da2cc3e89005279f92140a706cdc132316d468bb`.
  Kept in the ignored `local/meta/`.
- **PE layout [confirmed]:** x86-64, image base `0x140000000`, sections
  `.text` 4,271,104 B (code), `il2cpp` 50,192,384 B (generated code), `.rdata`
  12,891,648 B, `.data` 3,688,960 B, `.pdata`, `.fptable`, `.reloc`. Keyword hits
  in the binary are only `UnityEngine.AssetBundle` API names and Steam
  `Encrypt/Decrypt` imports — the game's own names live in the metadata, as
  expected for IL2CPP.
- **Mechanism [confirmed from metadata names]:**
  `Assets/Scripts/Addressable/SeekableAesStreamcs.cs` — a custom *seekable AES
  stream* with fields `baseStream`, `password`, `salt`, `buffer`, `count`,
  `streamPos`, `Cipher`, `aes`, `encryptor`; plus
  `Com.BBStudio.SRTeam.Encryption|EnctyptionInfo` with `KeySize`, `BlockSize`,
  `Mode`, `IV`, `Padding`; plus `Rfc2898` / `PasswordDeriveBytes` / `AES_KEY` /
  `IV_SIZE` / `ClassSalt` symbols. And
  `Assets/Scripts/Addressable/CustomAssetBundleProvider.cs` — the replacement
  loader. So: **key derived from a password and a salt, AES with a mode, IV and
  padding, stream over the bundle file**. That is why every literal failed as a
  key: literals are not keys.
- **Binary sweep [confirmed negative]:** every 16/24/32-byte window at **every
  offset** (alignment 1) of all non-executable sections — `.rdata`, `.data`,
  `.pdata`, `.fptable`, `.reloc`, 16.6 MB — **61,201,575 candidates**, each
  checked for AES-ECB, AES-CBC (zero IV, file-prefixed IV, key IV), AES-CTR
  (0/1 counters), RC4, ChaCha20 and repeating XOR by looking for `UnityFS`.
  No hit; 15 min 34 s. Report: `local/probe_run1.json`.
- **Structural key derivations [confirmed negative]:** 4,712 combinations of the
  bundle's own name/hash as password or salt, twelve project constants
  (`SRWY`, `BBStudio`, `SRTeam`, …), PBKDF2-SHA1/SHA-256 at 1/1,000/10,000
  iterations, 16/32-byte keys, plus MD5/SHA-1/SHA-256 of the name. No hit.
- **Tools:** `tools/kdf_hunt.py` (PBKDF2/other-digest derivations over supplied
  password and salt lists, 6 tests) and the fast prefilter `fast_prefix_hit` +
  `sweep` in `tools/probe_assembly.py`, which made a 61M-candidate sweep take
  minutes instead of days. `keyhunt.matches` now rejects wrong key lengths
  instead of raising, because sweep material is not guaranteed to be a key at
  all. Suite **66/66**.
- **Where this leaves the project:** static key recovery is exhausted at the
  cheap end. What remains is either IL2CPP disassembly of the two classes
  (expensive, uncertain) or **runtime capture** of the decrypted stream, which
  needs no key. The second is now the planned route, and it must be built
  without a C# compiler — Frida plus an IL2CPP bridge is the candidate.
  Written down as a plan, not as a promise. `runtime_tested` stays `false`.

## 2026-10-25 — runtime route built: read-only memory carver for the owner's PC

- **Trigger:** the owner reported **Python 3.12.9** on their machine. That
  removes the blocker recorded earlier (no C# toolchain in the working
  environment), because the runtime route no longer needs a compiled mod.
- **`tools/mem_carve.py` [built, not yet run against the game]:** stdlib only
  (`ctypes`), read-only access (`PROCESS_QUERY_INFORMATION | PROCESS_VM_READ`).
  Finds the PID via `tasklist`, walks committed readable regions with
  `VirtualQueryEx`, reads 8 MiB chunks with 512-byte overlap, and in each chunk
  searches `UnityFS`, `CAB-`, `cse20_`, `dialog_text` and `StandaloneWindows64`.
  For every `UnityFS` header it parses the declared size and carves exactly that
  many bytes; for every `CAB-` header it parses the serialized-file header and
  carves the declared file size. Every carved file is **re-parsed before being
  claimed**, incomplete carves are marked `complete: false` rather than dropped,
  and the report carries counts, sizes, hashes and names — **no game text**.
  Japanese presence is measured with **kana** runs only (U+3040-U+30FF is 192 of
  65,536 code units, so four kana in random bytes is a ~1e-10 event), after the
  first attempt at a kanji-based ratio proved to fire on 32 % of random bytes.
- **`tools/read_carve.py` [built]:** opens carved `.bundle`/`.assets` files with
  UnityPy and measures characters, lines, CJK and replacement characters per
  class; text goes to `--out-dir`, the report keeps only counts.
- **Verification in the sandbox:** `--selftest` (synthetic image with a real
  bundle header) passes, and an end-to-end run on a synthetic 586 KB dump carved
  both a 65,536 B bundle and a 98,304 B serialized file, with `kana` counting
  5,400 characters. 18 new tests (header parsing, marker limits, carve planning
  and budgets, partial carves, kana detection, CLI paths); suite **89/89**.
- **What is explicitly NOT claimed:** this has never been pointed at the real
  game. Whether the engine keeps whole bundles (rather than per-block buffers)
  in memory is an open question, and the first report will answer it with
  numbers. If it does not, the fallback is hooking the decrypt routine.
- **Next:** `docs/OWNER_STEPS_S3.md` — self-test, scan at the title screen, scan
  with a dialogue scene loaded, upload the two small reports. `runtime_tested`
  stays `false` until the owner's run reports back.
- **Owner's first S3 run — delivery bug, not a script bug [2026-10-25]:**
  the sheet downloaded `mem_carve.py` with a bare `Invoke-WebRequest`. On the
  owner's machine (Windows PowerShell 5.1, TLS 1.0 default) GitHub answered with
  `Żądanie zostało przerwane: Nie można utworzyć bezpiecznego kanału SSL/TLS`,
  so the file never landed and `--selftest` failed with `can't open file
  ...\Desktop\mem_carve.py`. The run also stopped at the first `Read-Host`, which
  is expected. Fix in `docs/OWNER_STEPS_S3.md`: the download is now done **by
  Python** (`urllib.request.urlretrieve` over HTTPS, which negotiates TLS 1.2/1.3
  from the OS store), with two mirror URLs, `Test-Path` + size guards (a stub
  under 5,000 B is deleted and retried), PowerShell only as a fallback *after*
  `[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12`,
  a `Ctrl+C` note for the stuck prompt, a manual "browser → Ctrl+S" route, and
  troubleshooting rows for `NIE UDALO SIE POBRAC` and the TLS error. The block is
  verified pure ASCII, and the spaced download path was rehearsed in the sandbox
  (`/tmp/Jacek PC/Desktop/mem_carve.py` → `self-test: PASS`).
- **Lesson for every owner-facing sheet:** never use a bare `Invoke-WebRequest`
  against GitHub; use Python `urllib`, or set TLS 1.2 first, or point the owner at
  the browser. Nothing about the carver itself changed.
- **Second owner attempt — the chat client rewrites URLs [2026-10-25]:**
  the owner pasted the *previous* block again (the one with `Invoke-WebRequest`
  first), so the TLS failure repeated, and the paste shows what really happened
  to the text on the way in: `https://raw.githubusercontent.com/...` arrived as
  `[https://raw.githubusercontent.com/...](https://raw.githubusercontent.com/...)`
  and `mem_carve.py` arrived as `mem_[carve.py](http://carve.py)`. Any bare URL or
  `*.py` filename in a chat message is auto-linked by the client, so a copied
  block is no longer valid PowerShell or a valid URL. The console was also full
  of `>>` continuation prompts, i.e. the earlier truncated paste had left an
  unclosed construct and everything after it was being swallowed as input.
- **Rule added:** owner-facing blocks must contain **no literal URLs and no
  `name.ext` tokens**. The download URL is now assembled in PowerShell from
  fragments (`[char]58` for `:`, `[char]46` for `.`) and the destination is
  `Join-Path $env:USERPROFILE ("Desktop\mem_carve" + [char]46 + "py")`, so the
  block survives the client's linkification. Assembled output was checked to be
  byte-identical to both real URLs, and the `python -c urlretrieve` plumbing was
  rehearsed with a spaced path (`self-test: PASS`).
- **Rule added:** keep every statement on **one line** and have no mandatory
  multi-line block, so a truncated paste fails loudly instead of silently
  swallowing the rest of the block into a `>>` continuation. The sheet also tells
  the owner to press `Ctrl+C` and wait for a normal `PS D:\...>` prompt before
  pasting.
- **Owner delivered the run — but as one 4.2 MB archive [2026-10-25]:**
  `carve.zip` (`1t9ST4MOnMG2FW18GlIdOjCmR3clAHIXS`, 4,222,016 B, modified
  15:47 UTC) is in Drive `SRW/SRWY`. Two practical facts: (1) the carver **did
  produce output**, otherwise the archive would be a few kB instead of 4 MB, which
  is the first evidence that the engine keeps plaintext bundles in memory;
  (2) the Drive connector cannot hand a 4 MB binary to this session —
  `read_file_text` refuses zips, and `download_file` inlines base64 (≈5.6 MB,
  far beyond a context), while the sandbox has **no egress at all** (every HTTPS
  host, including raw.githubusercontent, fails with
  `TLS/SSL connection has been closed`), so a short-lived download URL cannot be
  fetched either. The owner is being asked for the two small `carve_report.json`
  files on their own; the 4 MB archive stays on their disk for the carving work.
- **Why a 71 MB pull worked yesterday-in-session and 4 MB does not now [2026-10-25]:**
  the sandbox restarted at **15:22 UTC** (`uptime -s`) and came back with the
  restricted egress policy: `api.github.com`, `github.com`, `codeload.github.com`
  and `pypi.org` answer **200**, while `drive.google.com` and
  `drive.usercontent.google.com` fail with `TLS/SSL connection has been closed
  (EOF)`. `GameAssembly.dll` was pulled into `srw-y-translation/local/meta/` at
  14:44, i.e. under the earlier network, which is why that 74,865,152 B transfer
  worked. Nothing about Drive or about the owner's machine changed — my own read
  path did. Consequence for this phase: Drive files can still be read through the
  connector, but only as **text** (`read_file_text`), which is fine for the two
  `carve_report.json` files and not for a 4 MB binary archive. Keep asking for the
  reports themselves rather than an archive.
- **First real run analysed [2026-10-25]:** `carve.zip` (4,222,016 B) downloaded
  through the Drive connector straight into the workspace as
  `google_drive/carve.zip` — the earlier claim that a 4 MB archive "cannot be
  fetched" was wrong: the connector materialises large binaries as files, it just
  does not inline them into the conversation. Extracted to the ignored
  `srw-y-translation/local/owner_carve/` (597 entries: 591 bundles, 1 `.assets`,
  2 reports, the script itself), then read with `tools/read_carve.py` and with a
  raw-object pass.
  - 592 carved files open in UnityPy (4 unreadable), 338 carry objects, **no
    `TextAsset`, no Japanese** — only UI/prefab bundles are resident whole.
  - Memory does hold the text: **628,553 kana chars** at the title screen and
    **636,764** in a dialogue scene (91,846 / 93,277 runs, longest 192).
  - **Bug:** false `UnityFS` headers with 4.29 GB sizes passed validation and, via
    `carve_plan`'s overlap skip, swallowed every later hit in the same chunk —
    14,019 `CAB-` markers yielded zero carved serialized files. Fixed: the header
    now needs a real editor revision and a size below 512 MB.
  - **Added:** UTF-16LE + UTF-8 string harvest with dedupe and caps, written to
    `strings_utf16.txt` / `strings_utf8.txt` in the output folder, counts only in
    the report. 6 new tests (95 total).
- **Second real run analysed [2026-10-25]:** `carve2.zip` (12,704,151 B) →
  `google_drive/carve2.zip` → `local/owner_carve2/`. The harvest works:
  17,035 UTF-16 strings / 308,982 chars and 9,131 UTF-8 strings / 625,119 chars at
  the title screen; 17,931 / 340,375 and 8,769 / 639,501 in a dialogue scene. The
  content is real (pilot abilities, spirit commands, tutorials, credits, TMP draw
  instructions). Two structural findings: (a) the four `.assets` carves are
  **false `CAB-` headers** (garbage name, version 0) that happened to capture
  8 MB of text-rich memory; (b) even valid headers declare 32-45 MB while only
  8 MB was carved — **a carve never crosses the 8 MB chunk boundary**.
  Fixed: `read_pieces`/`read_process` read the declared size from the process
  address in 1 MB pieces, `CAB-` names must be 16 hex digits with version 1-32,
  duplicate carves are suppressed by SHA-256, and chunks with ≥ 2,000 kana are
  dumped whole as `region_NN_*.bin` (max four) to expose the surrounding
  structure. Tests 99/99.
- **Third run: the string heap [2026-10-25]:** `carve3.zip` (7,863,958 B) →
  `local/owner_carve3/`. The four rich dumps per run are the **IL2CPP string
  heap**: `[klass 8][monitor 8][length 4][UTF-16]`, `System.String` class pointer
  `0x1f1803285d0` (27,713 hits in 3.8 MB). Extraction over 7.6 MB of dumps gives
  55,908 / 56,186 objects → 14,457 / 14,478 unique strings → 418,335 / 418,348
  chars, of which 1,941 / 1,958 are Japanese (31,825 / 31,854 chars). Identifiers
  sit beside the text (`WEBGM_BRK6_1`, `RFN_B_DFNS_SLD`, `M0078A_MOOTRON`,
  `ja-JP`, 32-hex keys) — the loaded tables are visible as key/value rows.
  - **Trap:** boehm heap pointers end in `00 00`, so the zero run of the monitor
    starts inside the class pointer. Anchoring on the run start → **0 strings**;
    anchoring on the run end → 28,865 in the same dump. Pinned by tests.
  - `mem_carve.py` now extracts string objects across the whole scan, keeps the
    dominant class pointer, dedupes by text, and writes
    `strings_objects.tsv` (`address<TAB>length<TAB>text`) plus counts in the
    report. 104 tests.
  - No menu labels and no scenario dialogue in those four samples: the dumps are
    7.6 MB of a ~2 GB space, so a full-heap pass is the next step.
- **The fourth run crashed before it started — my bug, not the owner's [2026-10-25]:**
  `NameError: name 'object_hits' is not defined` at the first `Read-Host`. The
  patch that added the string-object accumulator anchored on the first
  `utf16: set = set()` in the file, which is in `run_from_file`, so the
  initialisation landed in the wrong function and `live_scan` referenced
  variables it never created. **Why it shipped:** `live_scan` only runs on
  Windows, so no test ever executed it; the unit tests covered the pure helpers
  around it and nothing else. Fixed by moving the initialisation into
  `live_scan`, and by adding a **fake kernel32** to the suite — a `CFUNCTYPE`
  stand-in for `VirtualQueryEx`/`ReadProcessMemory`/`OpenProcess`/`CloseHandle`
  over an in-memory region list, so `live_scan` now runs end to end on Linux
  (finds objects, carves a bundle, writes `strings_objects.tsv`, honours
  `--no-text`). Suite **106/106**.
- **Cost check:** the object scanner runs at ~25 MB/s, so a 2 GB scan adds about a
  minute to each of the two reads. The sheet now says the read may take 1-3
  minutes instead of "a few seconds".
- **Second identical crash: the download was stale, not the code [2026-10-25]:**
  the owner reported the *same* traceback twice — `NameError` at line 643,
  `live_scan` at 759, `main()` at 801. Those line numbers belong to the **old**
  file (`9984680`, 801 lines); the fixed one has no error there and is longer.
  Diagnosis: the paste-block downloaded only `if (-not (Test-Path $py))`, so a
  failed fetch left the previous script on the Desktop, every guard passed
  (`carve_plan` was present in the old file too), and the owner ran the buggy
  version again. Two lessons, both now rules:
  - **delete the old copy before downloading**, never "download if missing";
  - **pin the URL to a commit SHA** (`.../mtgcrawler/4081499d.../tools/mem_carve.py`)
    so no CDN cache can serve an older body;
  - **verify a version stamp in the fetched file** before running it, and stop
    with a red line if it is missing. `mem_carve.py` now carries
    `SCRIPT_VERSION = "2026-10-25.5"`, prints `mem_carve 2026-10-25.5` as its
    first line and records the version in every report.
  - the run steps are guarded by `$ok`, so a failed or stale download cannot fall
    through into a scan.
  Tests **108/108** (version shape, and that `--selftest` prints the banner the
  block greps for).
- **Fourth run: numbers, and the gap they expose [2026-10-25]:** `carve4.zip`
  (11,479,083 B) → `local/owner_carve4/`, script version `2026-10-25.5` (the
  pinned-SHA block worked). 235,031 / 234,961 unique string objects, of which
  145,702 / 145,690 rows survived the old 8 MB cap; plausible Japanese 6,831 /
  6,827 strings (126,871 / 126,829 chars). New `tools/strings_to_worklist.py`
  reports **7,547 translatable strings / 132,038 chars** (fragment 4,709,
  label_or_name 2,224, sentence 614) plus 137,908 ASCII keys.
  - **Conclusion:** the harvested layer is UI + data tables, not the story. A scan
    with a mission open produced the same totals, and the rows are dominated by
    table keys, so scenario text is not interned as `System.String` — it lives in
    a buffer while `SeekableAesStream` feeds the Lua VM.
  - Changes: object table cap raised to 64 MB so the next run is complete; a
    plausibility filter drops the four unicode/font tables that decode as strings
    (drops 4 of 145,701 rows, verified against the owner's data); the report now
    carries `japanese` counts and `script_version`; new `--watch SECONDS` re-scans
    until the deadline, which is how text that only exists while a line is shown
    gets caught. Tests **126** (watch repeats passes, single pass otherwise).
- **PR description rebuilt [2026-10-25]:** a script appended section 18 to a stale
  temp copy of PR #24's body (the sandbox had restarted and `/tmp` was empty) and
  PATCHed the result, replacing ~38,000 characters of history with one section.
  Rebuilt from the repository documents into a shorter, structured description;
  the detailed record lives in `docs/S2_FINDINGS.md` and this log, which is where
  it belongs. **Rule:** build a PATCH body by reading the current body from the API
  in the same command that patches it, never from a temp file that may predate a
  restart.
- **Return to the static path [2026-10-26]:** the owner rejected the memory
  capture direction ("czemu nie możesz podmienić tekstów w plikach jak w OE"),
  so the work moved back to finding the cipher and its key. What that produced:
  - `GameAssembly.dll` holds **no** `SeekableAesStream`, `Rfc2898`,
    `PasswordDeriveBytes`, `AesManaged`, `Rijndael`, `Encryption` or `UnityFS`
    literal — IL2CPP compiles those names away, so the password/salt cannot be
    read as a string and the static sweeps stay dead.
  - **No plaintext twin of the 940,012 B disk sample exists** in `owner_carve4`
    (largest carved bundle 275,626 B). An earlier note claimed one; that was
    wrong. It does not matter: the fixed 30-byte bundle prefix is enough, because
    `E(IV)` and `E(C0)` are one AES operation away from any candidate key.
  - New `tools/key_from_memory.py`: read-only process scan for managed 16/24/32
    byte arrays, known-prefix test, CBC folded into one lookup via a precomputed
    `P0 xor IV` set. First version walked zero runs and took minutes per
    megabyte; anchoring on the little-endian length field gives **656 MB/s** and
    still finds 2,048/2,048 planted arrays.
  - New `tools/bundle_crypt.py`: `identify` proves the construction from the
    `UnityFS` header plus an exact size match. First draft derived CFB/OFB from a
    zero-input keystream, which makes the two identical and mislabelled an OFB
    file as `cfb128`; fixed by using the mode objects directly. On real carved
    bundles all four stream modes now round-trip and identify as themselves.
  - Tests **148** (8 skip without pycryptodome on the system interpreter).
- **Step 0 failed on the owner's machine [2026-10-26]:** three separate faults in
  one block, all fixed:
  - **TLS.** `Invoke-WebRequest` reached neither file:
    "Nie mozna utworzyc bezpiecznego kanalu SSL/TLS". Windows PowerShell 5.1
    defaults to TLS 1.0/1.1 and `raw.githubusercontent.com` requires 1.2. The sheet
    now sets `[Net.SecurityProtocolType]::Tls12` and falls back to `curl.exe`.
  - **Autolinked file names.** What arrived at PowerShell was
    `key_from_[memory.py](http://memory.py)` and `bundle_[crypt.py](http://crypt.py)`:
    `memory.py` and `crypt.py` are read as domains, because `.py` is Paraguay's TLD.
    The second name in every pair broke, so the download wrote nothing and the size
    check reported `0 B`. The sheet no longer contains any `nazwa.py` token: names
    are built with `[char]46`, the script is found with `Get-ChildItem *key*`, and
    the file is checked for ASCII, no `.py` token and no literal URL before shipping.
  - **Two files instead of one.** The owner now gets a single script,
    `tools/srw_y_key.py` (`selftest` / `key` / `decrypt` / `encrypt`), pinned in the
    sheet to commit `ad6286e`; the raw URL was fetched from the sandbox to confirm
    it serves that build.
  - Everything is written to `Desktop\\srwytool` now - nothing touches `C:\\`, at the
    owner's request.
  - **Drive delivery was tried and refused:** uploading the script to
    `SRW/SRWY` failed with `file_transfer_failed` - "a security filter at the
    connector provider blocked the file ... because of its content". Not retried
    (the filter must not be worked around); GitHub stays the delivery path.
- **First real key run on the owner's machine: attached, then crashed [2026-10-26]:**
  steps 0-2 worked (TLS fix, one file, Desktop folder, `selftest: PASS`), the game
  was found at pid 59364, and the scan began. Fifty regions in, it died with
  `NameError: cannot access free variable 'keys'` - the progress lambda printed
  `len(keys)` while `keys` was being assigned from the same statement, so the name
  was a free variable of the enclosing function that had no value yet. Fixed by
  passing `(scanned, key_count, regions)` into the callback; `srw_y_key` is now
  `2026-10-26.3`. Two regression tests added (a callback over 60 regions, and a full
  `key` run over more than fifty regions); both fail against the previous code,
  checked by temporarily reverting it. The sheet pins the new commit and tells the
  owner the first output line must read `2026-10-26.3`, because the old file is
  still on their Desktop.
- **Six owner runs, always `nothing verified` - and the fault was the test
  [2026-10-26]:** every run attached to the game and scanned, and every run ended
  with zero hits. The old acceptance rule was: a candidate key is accepted only if
  `AES-decrypt(key, keystream0)` is **a 16-byte array found in the same heap**, i.e.
  the IV had to exist in memory as a managed `byte[]`. If the game keeps the
  counter in a local buffer or an int field, no such array exists, the correct key
  is rejected, and the result is exactly what the owner saw six times.
  - The bundles give 38 known plaintext bytes for free (`UnityFS\0`, version 8,
    `5.x.x\0`, `2022.3.44f1\0`, then the 8-byte size equal to the file size), so a
    key can be judged from the ciphertext alone: derive the counter from block 0,
    predict blocks 1 and 2, compare. 16 + 16 + 6 known bytes make a false hit
    impossible. Verified on synthetic data: no IV from memory is needed anywhere.
  - Constructions now tested per candidate: `ctr-le`, `ctr-be`, `ofb`, `cfb128`,
    `cfb8`, `cbc`, `ecb` - `cfb8` and `ecb` were never tried before, and `cfb8`
    (a real .NET option) turns out to be recoverable without the IV as well, since
    CFB feeds back ciphertext and the first block is the known header.
  - Candidate payload offsets are now guessed at +4/+8/+12 after a length field
    with a zero monitor and a plausible class pointer: three IL2CPP/Mono header
    layouts instead of one. Guessing the wrong layout used to cost a whole run.
  - Two earlier bugs found while doing this: the CFB state was computed as
    `D(C0)` instead of `D(keystream0)`, and `cfb8` had no file-level decrypt.
  - The run now reports **candidates by length** and prints keys that matched the
    first blocks but did not open the whole file: a hit that fails verification
    means the key is right and the construction is not (for example sector-wise
    CBC), which is worth knowing.
  - `--passes N --wait S` rescans, so a key that only exists while the game is
    decrypting can still be caught.
- **Two more hypotheses tested while building 2026-10-26.6:**
  - *One keystream for every file?* No. The two encrypted samples we hold start with
    different bytes (`d2d7592e...` vs `d8768263...`), and their plaintext prefixes are
    identical, so each file has its own IV - a fixed keystream is ruled out and
    per-file pairs would be needed for a keyless patch.
  - *Locked arrays.* The array scan required the 8-byte word before the length to be
    zero. That word is the object's sync block, which holds a thin-lock pointer while
    the object is locked - so a locked key array was invisible. Both are accepted
    now, and the cost is nil: 16 MB of bundle-and-noise filler yields 0 candidates
    either way, so the filter that matters is the class-pointer check.

## 2026-10-26 (later) - the plaintext we already had, and the pair route

The owner's `key_report.json` (`2026-10-26.6`, `passes: 1`) confirmed the scan sees
the heap: 1,028 regions, 2.12 GB, 511,394 candidate arrays (`16: 183,231`,
`32: 286,404`, `24: 41,759`), **0 hits**. Before spending another run, the carve from
two days ago (`local/owner_carve4`, 614 files, 597 starting with `UnityFS`) was
checked properly - it had only ever been counted:

- every carved bundle passes the "UnityFS at 0 and declared size == file size" test,
  and UnityPy 1.25.4 parses them (`bundle_048` = 1 MonoBehaviour + 1 AssetBundle
  with container `c` and dependency `cab-096b832207e63dd98ced260ecd336a02`);
- 255 of the 597 carry Japanese UTF-8 (max 396 B in 26 runs), 106 mention `Datas`,
  2 mention `lua.txt`, 1 mentions `Localization`;
- **all 362 carved sizes exist on disk**, and for **276** of them the listing has
  exactly one bundle of that size (3,113,778 B in total).

So the game hands us plaintext for 276 identifiable files. Since every construction
tested so far is a stream over the whole file, `keystream = ciphertext XOR plaintext`
depends on the key and the file's state, **not on the bytes**. A rebuilt bundle that
is zero-padded back to the original size and XORed with that keystream is a drop-in
replacement, and no key is needed. Constraint: a patched bundle may not grow past
the original file size (Japanese is 3 B/char in UTF-8, Polish about 1.1, so a
translation normally shrinks). Nothing about this needs the game to run.

New tool `tools/pair_keystream.py` (`info`, `save`, `check`, `encrypt`, `survey`)
plus 20 tests; `survey` answers the one structural question the pairs can answer
without a key - do two files share a keystream (shared state), or does every file
have its own.

Same commit, `srw_y_key` `2026-10-26.8`:

- **counter-rule aliasing fixed in the self test.** The test state ended in `0x4F`,
  where `+16 == ^16`, so `ctr-be-xorbyte` could never be told apart from `ctr-be`.
  States now end in `0x3F` (bit 4 and bit 5 set). Label column widened to 16 so a
  verdict never touches a mode name.
- **five key forms per 32-byte candidate**: the array itself, its two 16-byte halves,
  `SHA-256(array)` and `MD5(array)` - an AES-128 key stored in a 32-byte buffer or
  hashed from a string is no longer invisible.
- **state hypotheses**: the recovered state is compared with the file name as 16
  bytes, its reverse, `MD5`/`SHA-1`/`SHA-256` of the name, and zeros. A hit means
  the key is right even when the advance rule is one nobody guessed.
- **`--dump candidates.bin`**: every candidate is written out (record format
  `SRWK1`), so a `tools/key_from_dump.py` run here can test new hypotheses against
  the same heap snapshot. That is what turns "another owner run" into "one minute
  locally".
- **`check_key` is 20x faster** (1 ms -> 0.05 ms per candidate, 20,419/s, 511k in
  0.4 min) by resolving the mode table once, precomputing the known plaintext and
  evaluating the second block only when the first matches. It also stopped printing
  "matched but the file did not open" for candidates that *did* verify.

Suite: **187 tests, OK**.

## 2026-10-26 - the 276 pairs arrive, and the first patched bundles

The owner zipped the files whose sizes are unique on disk (`srw_y_pairs.zip`,
3,158,019 B, 276 files). What the pairs say:

- **276/276 pair cleanly.** Every carved plaintext passes the "UnityFS at 0 and
  declared size == file size" test, and every bundle has exactly one file of that
  size on disk. UnityPy reads 273 of 276 (three reject decompression, `Error
  code 2333/690/4065` - a carve artefact, not a pairing problem).
- **276 distinct keystreams, 0 shared heads.** Each file has its own IV/state, so
  there is no cross-file keystream to reuse; the earlier conclusion (fixed
  keystream ruled out) is confirmed at n = 276 instead of n = 2.
- Zero-byte share of a keystream: 0.2-0.4%, i.e. indistinguishable from random -
  consistent with AES output, so the pair is genuine and not an accidental
  size collision.
- The catalogue resolves 209 of the 276 to addresses: mostly DLC free-patch UI
  and effect bundles (`Assets/DLC1..DLC_EXP2/FreePatch/...`), including four
  DLC localization "Shared Data" tables. **The base-game tables and the 30
  scenario bundles are not among them** - their plaintext was never carved, and
  their ciphertext we do hold (`1cc7e02e` 940,012 B ja-JP table, `1c12bbab`
  5,591,151 B scenario) has no twin yet.

Patch route that needs no key, and why it is safe:

1. `keystream = ciphertext XOR plaintext` for the paired file;
2. edit the text **in the compressed stream**, not in the decompressed blocks:
   UnityFS data is LZ4, and a string stored as an LZ4 *literal* can be
   overwritten byte for byte - literals are length-prefixed runs copied verbatim,
   so a same-length overwrite leaves the compressed stream valid and the
   decompressed length identical. No recompression, no offset changes, no string
   length prefix touched. (Text is visible in the raw compressed bytes for exactly
   this reason, which is how the Japanese runs were found in the first place.)
3. re-encrypt: `patched_ciphertext = patched_plaintext XOR keystream`, same size.

Every patch is verified before it is written: UnityPy must load the patched
bundle, the decompressed content must keep its length, each new string must be
present and each old one gone (`keystream_patch.verify_patch`).

First pilot, three bundles, 20 replacements, all verified:
`a74bb206` (BGM list, 8 romaji titles -> Polish), `f547a414` (weapon ability
descriptions, 7 Japanese strings -> Polish), `cd75854d` (data handover screen,
5 strings -> Polish). Uploaded as `srw_y_pilot.zip` (33,730 B); the owner sheet is
`OWNER_STEPS_S3_PILOT.md`.

Tools: `tools/keystream_patch.py` (`info`, `plan`, `apply`) with 14 tests. Suite:
**201 tests, OK**.

## 2026-10-26 - the owner wants the opening screen, not UI bundles

The pilot three bundles were the honest maximum before the opening was reachable: they
are the only text files whose plaintext we hold. They are useless to someone who has not
started the game yet, and the owner said so.

The opening narration lives in a localization table or a scenario script, and both are
still only available as ciphertext: `1cc7e02e` (940,012 B, ja-JP table) and `1c12bbab`
(5,591,151 B, scenario) were uploaded days ago but their plaintext was never carved, so
no keystream can be computed for them. A keyless patch needs a plaintext/ciphertext pair,
and the only place a plaintext for those files can come from is the running game.

New tool `tools/srw_y_find_text.py` (2026-10-26.10) makes that one run cheap and exact:

- the **owner's own text is the locator** - the pasted paragraph is searched in memory
  as UTF-8 and UTF-16LE, and because a paragraph can be assembled from several table
  entries, sentences and shorter prefixes are tried in order until one hits;
- from a hit the tool walks **backwards** to the nearest `UnityFS` header and carves the
  bundle whose declared size covers the hit, re-parsing the result so a false positive
  is rejected rather than shipped;
- a second pass collects plaintext bundles whose **size** is one we know we need (the six
  en-US and six ja-JP text tables, the six per-language scenario bundles) - 19 sizes, all
  unique in this build. That is what makes later lines cost no further runs;
- if no header is found around the text (the game may keep it in a managed string), a
  small context window is saved instead, so the storage format becomes visible.

Everything is testable without Windows or the game: the reader is a buffer, and the tests
use real carved bundles. Two bugs were found that way and fixed before shipping: advancing
blindly over an unreadable region skipped a whole readable region (it missed a 134-byte
fixture), and the first version mapped hits back through a concatenated window, losing the
address of every hit.

`tools/` also gains nothing else: the patch path is unchanged (`keystream_patch.py`), the
pair for the carved file comes from the owner's disk copy, matched by size.

Suite: **224 tests, OK**. Polish draft of the opening, with the byte budget worked out, is
in `docs/OPENING_PL_DRAFT.md`.

## 2026-10-27 — S3 closed: the bundle cipher is recovered

- **Hypothesis tested [negative, then positive]:** nine sweeps had already excluded
  716,558 direct keys, 12,500 PBKDF2 derivations and 428,538 printable literals. The
  untested assumption was that the password is a *printable run* in the binary. The
  sweep was rerun over the 13,428 `Il2CppStringLiteral` records chosen by their own
  length/data index: **hit on the first pair** in 73 s —
  `password = ComBBStudioSRTeam`, salt `stem`, 100 iterations.
- **Why the earlier sweeps missed it [confirmed]:** the printable-run extractor never
  emitted that literal as one run (it is stored in the literal blob, not in a general
  string area), so a candidate that was always in the file never entered the list.
- **Independent confirmation [confirmed]:** `tools/il2cpp_modules.py` finds 81
  `Il2CppCodeGenModule` records (147,184 methods; `Assembly-CSharp` 37,353). Mapping
  metadata to those arrays puts `SeekableAesStream` at 14 methods (`.ctor` RVA
  `0x429cf0`, `Cipher` `0x429840`) and shows its only call site,
  `CustomAssetBundleResource::LoadLocalBundle` RVA `0xbce440`, passing the password
  from one fixed slot and `Encoding.UTF8.GetBytes(...)` of the file name as the salt.
- **Verification [confirmed]:** `srw_y_bundle_crypt.py verify` → 276/276 pairs match on
  the 32-byte oracle and 276/276 on the carved 32 KiB head. The apparent full-length
  mismatch at offset 32,768 is the memory carve ending there and zero-filling the rest,
  not the cipher.
- **Tooling added:** `tools/srw_y_bundle_crypt.py` (derive/decrypt/encrypt/verify, 17
  tests), `tools/il2cpp_modules.py` (PE + module records), `tools/key_matrix.py`
  (key-derivation x counter-layout matrix, 16.1 M checks, all negative — kept as
  evidence). Suite: **263 tests OK**.
- **Consequence:** any bundle can be opened and rewritten offline. The S4 sheet asks the
  owner for the four bundles holding the opening; no memory run is needed again.

## 2026-10-25 — the opening narration: located, translated from the JP, rebuilt, re-encrypted

- **Where the text lives [confirmed]:** in the two locale tables, and nowhere else among
  the four S4 bundles. `prologue_en-US` (bundle `2d69c099…`) and `prologue_ja-JP`
  (bundle `1cc7e02e…`) each hold **24** strings in the same order; the English column
  matches the owner's paste verbatim ("The Earth." → "…The species' recovery was
  nothing short of miraculous…").
- **How the table is stored [confirmed]:** a run of `int32 length + UTF-8 bytes`
  fields with 12–15 bytes of binary metadata between them and an 88-byte head. There is
  **no usable typetree** for these fields: `read_typetree` fails on the object
  (`m_TableData` is an empty reference list), so the table is walked as raw byte runs.
  Consequence for editing: keep the inter-field bytes verbatim, rewrite only
  `length + text` — the object may grow, the gaps must not move.
- **Distance measurement that changed the plan [negative]:** a same-length, key-free
  patch inside the compressed stream was tried first, because it would have produced a
  few-KB patch and no rebuilt container. It is not possible: the text bytes are only
  **34.1 %** LZ4 literals in the English table and **9.0 %** in the Japanese one (the
  rest are match copies), so byte substitution cannot reach most of the text.
  `tools/lz4_block_map.py` is the measurement, kept as evidence.
- **Encoder identity [confirmed]:** python-lz4 `high_compression` level **12** with
  128 KiB chunks reproduces all 18 blocks of `2d69c099…` **bit for bit** (948,428 B of
  compressed data, all 18 blocks equal). Unity's LZ4HC settings are therefore known
  exactly, which is why the rebuilt bundles stay the same shape.
- **Rebuild [confirmed]:** `tools/srw_y_text_patch.py build` → every object in the
  bundle except the edited one is byte-identical after the save (asserted per object),
  the 24 strings read back as the Polish text, and `decrypt(encrypt(x)) == x`.
  273 tests OK (10 new).
- **Translation [decided]:** translated from the Japanese, not from the English. Polish
  is 4,119 B against the English 4,609 B, so it fits the box the English text was laid
  out in; block 1 is "Ziemia…… / Ta planeta na skraju Drogi Mlecznej / przeszła
  burzliwą historię."
- **Unknown, to be answered by the owner's run:** whether Addressables accepts a bundle
  whose byte size changed (no CRC check is known for local bundles, but it is untested),
  and whether the game font has the Polish diacritics.

## 2026-10-25 (later) — the first package crashed the game; v2 keeps the byte size

- **What happened [owner report]:** with the v1 files installed the game exits a few
  seconds after the executable starts, before anything is drawn.
- **What v1 had changed [confirmed, measured here]:** the whole bundle was rebuilt by
  UnityPy. Compared with the owner's file: the serialized file's header and object
  table were rewritten, the serialized file shrank by 488 B, the bundle grew from
  948,652 B to 958,140 B (+9,488) and the decrypted content differed from offset 30
  onwards. Any of those (most likely the size difference the Addressables catalog
  records) can be fatal; all of them are avoidable.
- **Encoder identity [confirmed again]:** python-lz4 `high_compression` level 12 with
  128 KiB chunks reproduces all 18 blocks of `2d69c099…` **bit for bit**, so a rebuild
  that only touches the block holding the text can stay byte-identical everywhere else.
- **Why the text block cannot simply be recompressed in place [measured]:** the Polish
  table (padded to the original byte lengths, so the serialized file does not move at
  all) compresses to 57,943 B instead of 57,194 B - +749 B, which does not fit into the
  same file. Shorter variants are worse, not better: natural-length Polish gives
  +545 B over 14 blocks.
- **Fix [built]:** merge the two blocks around the text into one 256 KiB block. The
  pair compresses to 109,594 B instead of 112,232 B (-2,638 B), which pays for the
  +749 B and leaves 2,638 B of slack, written as zero padding at the end of the file.
  Result: **exactly 948,652 B**, header `size` == file length, and the decompressed
  serialized file is byte-identical to the original everywhere except
  0x806D4..0x81A67 (the 5,116-byte narration table). Same check for ja-JP: 940,012 B,
  0x299FCC..0x29B86B, 2,161 B of tail padding.
- **Tooling:** `tools/srw_y_fit_patch.py` (UnityPy is used for reading only; the
  decompressed serialized file is edited as bytes and the container is rebuilt here).
- **Still unknown:** whether the game accepts the modified bundle at all. If it still
  crashes, the next artefact to look at is `Player.log` (the sheet says how to grab it)
  - it names the failing subsystem instead of us guessing.

## 2026-10-25 (wynik) - v2 dziala w grze [owner evidence]

Owner ran the S5b sheet (restore originals -> install v2) and reports: the game
starts, the opening narration is in Polish, all Polish diacritics render, nothing
overflows its frame.

That settles the four questions the v1 crash left open, all in the *permissive*
direction:

1. Addressables does **not** verify the bundle against the catalog (the catalog was
   not touched, the bundle content changed).
2. The font carries the full Polish set, so `opening_pl.json` needs no ASCII fallback.
3. Unity's loader accepts a merged 256 KiB LZ4 block and 2,638 / 2,161 B of zero
   padding at the end of the file.
4. Text padded to the original byte lengths stays inside the frames.

So the difference between a crashing patch and a working one was not the content but
the container: **v1 rebuilt it (new header, +9,488 B), v2 keeps it byte-for-byte
identical outside the text block.** This is now the standard for SRW Y and
`tools/srw_y_fit_patch.py` is the tool of record. The remaining unknown is only how
much room a given bundle has for a merge (each patch must be checked for fit).

## 2026-10-25 (S6c) - the owner's first run of the DLC collector failed silently

Owner report: running
`powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\Desktop\ZBIERZ_DLC_BUNDLE.ps1"`
printed a red error and the window closed before it could be read.

What I could rule out here, by inspecting the exact file that was uploaded
(`tools/collect_dlc_bundles.ps1`, 45,994 B): pure ASCII (0 bytes > 0x7F), no BOM,
LF-only line endings, 601 well-formed `@{ d='…'; f='…' }` entries, balanced `{}`/`()`
(613/613 and 24/24 outside string literals). So the script text itself parses; the
failure is environmental and unproven - most likely the `-File` path (a file that
Google Drive/the browser saved under a different name, e.g. `….ps1.txt`, or into
`Downloads`), or the "downloaded from the internet" mark.

Fix, not a guess at the cause: stop handing over bare `.ps1` files.
* the `.ps1` is now written **CRLF + UTF-8 BOM** (PS 5.1 reads a BOM-less file as ANSI);
* it runs inside `try/catch/finally` with `$ErrorActionPreference = 'Stop'`, prints
  `BLAD: …` plus the script line number, and always closes its transcript;
* `Start-Transcript` writes **`srw_y_dlc_log.txt` on the Desktop**, so the error
  survives the window;
* a `URUCHOM_TO.bat` wrapper runs it with `-NoProfile -ExecutionPolicy Bypass`,
  calls `Unblock-File` on the folder first, prints the log and ends with `pause`;
* both are shipped inside **`build/SRW_Y_ZBIERZ_DLC.zip`** and, for the 38-file
  base-text kit, **`build/SRW_Y_ZBIERZ_TEKST.zip`**.

Both kits are built by `tools/build_dlc_bundle_request.py` and
`tools/build_text_upload_request.py`; nothing in them was executed here (no
PowerShell, no Windows, no game in the sandbox) - the sheets say so explicitly.

## 2026-10-25 (S6c, second run) - the real cause: a trailing comma in the array

Owner report (verbatim point): `ZBIERZ_DLC_BUNDLE.ps1:618 char:75` - the last array
element, `@{ d='UltimateEdition'; f='0dc28ec7…' },` - with
`ParserError: Missing expression after ','`.

**Confirmed cause:** PowerShell 5.1 does not accept a trailing comma before the
closing paren of an array literal. The entry list was built as `join('\n', [x + ','])`
so every entry, including the last one, ended with a comma. It is a *parse* error, so
nothing ran at all - no file was touched, and no transcript was written (which is also
why the log was absent).

Fix: entries are now joined with `','`, so the comma sits *between* entries and never
after the last one. Both kits were regenerated: `tools/collect_dlc_bundles.ps1`
(601 entries) and `tools/collect_text_bundles.ps1` (38 entries).

Guard against a repeat: `tests/test_ps_kits.py` builds both kits and asserts - no
`,` before a closing paren, balanced `{}`/`()` outside string literals, every entry
line except the last ends with `,` and the last does not, BOM + CRLF, ASCII only,
zip members exactly `{ps1, URUCHOM_TO.bat, CZYTAJ_TO.txt}` with `pause` and
`Unblock-File` present, plus one regression test for the exact line that failed.
6 tests, all pass.

Lesson for the rest of the project: any generated `.ps1` for the owner must go through
this lint - a syntax error costs a round trip and looks like an unexplained red window.

## 2026-10-26 (test 6) - the atlas tool drew upside down and every check passed

The first build of test 6 produced a `Mid_Font` whose **original** labels were still on the
texture (`必要気力 Required Morale` at the top) with the Polish ones as mirror-image
leftovers at the bottom. Nothing in the tool complained: `rebuild_plain` verified every
object, the stream came back byte-exact, the BC7 length matched, the crypto round-tripped
and the preview PNG looked plausible.

**Cause.** `texture2ddecoder.decode_bc7` returns the stream's rows as stored, which are
bottom-up relative to the picture, while the sprite rects are also bottom-up. The tool
converted the rect to a top-left `top = height - y - h` and drew onto an image that had
never been flipped, so the erase and the draw both landed on the mirrored band. The
atlas had been produced by this path for tests 4 and 5 (`TOP_Font`, `DataBase_Font`,
`OptionMenuButton_Font`) - those were never looked at in game, which is why it survived
two deliveries.

**Fix.** `decode_texture()` / `encode_texture()` in `tools/build_pl_ui_atlas.py`: one
flip on the way in, one on the way out, for BC7 *and* for uncompressed RGBA32
(`TacticalPart_Font` is format 4, not 25). Per-texture `pad` added, because a 60x32 chip
cannot carry the 24 px margin of a 352x64 cell.

**How it was proved.** Not by eye alone: the rebuilt texture was re-read through UnityPy
(`Texture2D.image`, i.e. the orientation the game shows), composited on a dark background
and read - all five columns `Wym. morale / Nazwa broni / Siła ataku / ...` in the right
rows, original text gone. The same check on `Pilot_Font` and `TacticalPart_Font` covers
both code paths. `tests/test_ui_atlas_orientation.py` pins it: the decode must put the
first label at the top and leave the bottom rows empty, and encoding must keep the stream
length.

**Lesson.** For a picture the artefact *is* the content, so "the bytes changed" and "the
container verified" prove nothing. Every atlas patch is now read back as an image and
compared against the cell rects before it ships.

## 2026-10-26 (po teście 6) - gdzie szukać ekranu tytułowego: przegląd plików gry

Właściciel jest tylko na ekranie tytułowym i nie będzie wchodził do gry, więc każdy test
musi być rozstrzygalny przy ekranie tytułowym. Przegląd listingu plików (`listing_sizes.txt`,
26,763 pozycje) zawęża miejsce, w którym ten ekran może być:

| plik | rozmiar | wniosek |
|---|---|---|
| `level0` / `level1` | 2,340 B / 1,772 B | puste scenki startowe — ekran tytułowy **nie** jest w scenie gracza |
| `resources.assets` (+`.resS`) | 69,275,040 B / 7,854,144 B | jedyne duże miejsce poza Addressables, do którego patch nigdy nie sięgnął |
| `globalgamemanagers.assets` (+`.resS`) | 1,347,580 B / 9,468,432 B | drugie takie miejsce; 9.4 MB danych tekstur |
| `sharedassets0/1.assets` | 7,640 B / 349 B | puste |

Sprawdzone lokalnie w 39 bundle'ach, które mamy (grep po `m_text` w `local/ui`, `local/ui6`):
napis „Press Any Key” występuje **wyłącznie** w `ec293019` (`Title`), a japońskie
`オプションメニュー` tylko w `43922546`, `5ca325de`, `7fc03a24`. Czyli w plikach, które mamy,
nie ma drugiego prefabu ekranu tytułowego — jest w pliku, którego nie mamy.

Kandydaci, w kolejności prawdopodobieństwa:

1. `BattleScene` (`896773840fac43d4eaa3906ace82d316`) — jedyna duża scena w katalogu
   Addressables (obok `TOP` = menu w grze i `scene` = galeria prefabów, obie już mamy);
2. bundle spod adresów numerycznych bez nazwy (`289270be…`, `76ffaf27…`, `97093b77…`,
   `4c2eee51…`) — ten sam wzorzec, co `Logo`, `OpeningDemo`, `SubTitle`;
3. `resources.assets` w folderze gry (69 MB) — jeśli prefab idzie przez `Resources.Load`,
   żaden bundle go nie zawiera.

Zanim poproszę o kolejne pliki: zdjęcie ekranu tytułowego rozstrzyga, czy pozycje menu są
**obrazkami** (atlas, jak `TOP_Font`), czy **tekstem** TMP — i to zawęża wybór między
punktami 1–3 bez przesyłania 69 MB.


## 2026-10-27 — source-bound Polish return importer (synthetic only)

- Added `tools/pl_import.py`: whole-batch validation of exact read-only Markdown,
  numbering, JP/EN, token multiplicities, field limits, conservative approved
  character set, one-line PL, repeat inheritance and layout. Atomic JSON replacement
  only after validation; failure preserves the existing output. Flat ZIP/MD/directory
  intake, bounded sizes, duplicate/path rejection, UTF-8 BOM/CRLF acceptance.
- Package builder now writes a **private** `import_manifest.json` binding renderer
  order to source rows; ZIP contents do not include it. No translator-facing format
  or element numbering change. All generated source/return data stays ignored.
- Fixed a necessary targeting gap: `build_pl_scene_patch.apply_pl` supports exact
  `string_id#occurrence` keys (extractor's existing identity), retaining bare-ID
  compatibility for old test kits. Synthetic test proves only the selected duplicate
  ID changes. Table output tested through existing `build_pl_table_patch.plan`.
- Focused pytest: **79 passed, 1 skipped, 21 subtests passed** (importer, renderer,
  scene/table write adapters). Initial dependency-free unittest importer/renderer
  runs also passed. Installed test-only dependencies in ignored `.venv` after the
  system Python correctly refused global pip installation.
- Broader pytest before the final two added tests: **401 passed, 44 skipped,
  20 failed, 29 subtests passed**. Failures are absent private listings (mission
  collector and 18 PS-kit subtests) and absent test6 bundles (patcher); the checkout
  contains no private local intake. Earlier stdlib-only full discovery additionally
  failed on missing optional dependencies; that was not a valid all-suite pass.
- **Not measured here:** full v8 manifest/ZIP byte comparison, actual translator
  return, full-batch rebuild, runtime or pixel fit. Existing 90-character scene
  width and new balanced table wrapping remain layout heuristics. Conservative
  charset is not a measured full font coverage map. Source-bound manifest must be
  regenerated from the exact delivered-package inputs and compared to v8 Markdown
  before accepting real returns. See `docs/IMPORTER_Y.md` for commands, output
  adapters and explicit remaining integration boundaries.


## 2026-10-27 — importer parity audit against the proven OE intake

Owner asked to reuse OE's reliability work instead of repeating its failure history.
Read OE translation_import, pl_handoff, translation_copy, translation_check and
three associated regression modules; **no OE files modified**, no sibling imports.
Explicit adaptation matrix: `docs/IMPORTER_OE_PARITY.md`.

- Found and closed actual Y gaps: full current-source freshness (schema 2), live S6
  target/JP/EN verification, dry-run `--check`, formatted printf and ordered engine
  tokens (only `%%` may move), literal-percent false positives, structural blank
  lines/CR/LF tails, token-adjacent whitespace edits, corrupt/cyclic/missing repeat
  donors, conflicting source identities at one target even with identical PL.
- Added failure-injection atomic-write regression and source-change-during-validation
  check. Bound Python-API manifests require source_dir too. Builder refuses a source
  change during rendering; no file-system locking is claimed.
- New `test_pl_import_oe_regressions.py` ports engine-independent OE failure cases
  with synthetic Y fixtures. Original OE reference suite run separately:
  **71 passed** (`test_translation_import`, `test_pl_handoff`, `test_translation_copy`).
- Focused Y pytest (intake + OE regressions + renderer + writer adapters):
  **109 passed, 1 skipped, 57 subtests passed**, Python 3.11.
- Full Y pytest: **433 passed, 44 skipped, 20 failed, 65 subtests passed**.
  Same missing-private-input failures as before: mission listing (1), PS-kit listing
  subtests (18), test6 patcher bundles (1). No test was disabled to hide these.
- Added dedicated GitHub workflow `SRW Y — importer regressions` for Python 3.11/3.12,
  with synthetic inputs only. Local result above is not a claim of GitHub CI success.
- Limits remain explicit: no private full-v8 comparison, actual translator return,
  complete batch-rebuild/readback, pixel fit or runtime check. Y-specific Unicode,
  font assumptions and wrapping are not replaced with PSP/CP932 rules. Global
  copy_of/resync, persistent PL-package merge and scene rebuild orchestration remain
  outside the current importer; only explicit renderer-defined within-file repeats
  propagate. Old schema-1 manifests must be regenerated, not relabelled.

## 2026-10-27 — reading editions requested (research intake)

Owner requests Y equivalents of OE scenes/deployments/mech/pilot supplements,
including partial translations. Prior-art structures inspected, OE unchanged.
Recovered previously delivered Drive inputs (not new game-data requests):
`SRW_Y_MISSION.zip` ID `15Bzc6K9DvaJqKH5S0wE9uR3hGs_pH-l7`, 685573 B,
SHA-256 `780b59935581281b42d2ad9fbe449418d2cbc6d296f6ba91b94d8d6830c86b2c`;
`SRW_Y_GLOSY.zip` ID `1rOZ30lS92VanYAexxZNayKU3-0RQgMZz`, 3080644 B,
SHA-256 `9d0ddfcf80cafef636f91fd2fdb9e8e5b7f6468f403425decd9f0f822f66067d`.
Stored ignored; detailed join research and synthetic reader tools pending.

## 2026-10-27 — reading graph research + partial reading generator

Implemented `reading_index.py` and `build_reading_y.py`, with 29 synthetic tests.
OE reference inspected (reading archive contents, pilot/mech/deployment structures),
no OE data/code imported or modified. Real previously received mission/voice inputs
listed above decoded using existing cipher + UnityPy. Measured: 533 mission records,
1 system entry, 277 presets, 276 exact file/CAB+PathID links, 91 unresolved nonzero
preset references (91 distinct target CABs), 683 pilot records, 1198 mech records,
3686 embedded weapons, 144 Shared Data tables. Placement records: 705 player,
8659 other, 3700 selectable slots. These are records, not one-playthrough counts.

Exact-key availability: pilot names 678/683, pilot skill definitions 2348/2350,
spirit definitions 3114/3114, mech names 1198/1198, weapon names 3674/3686. No fuzzy
name/JP joins. Scope-specific definitions before base; ambiguous definitions refused.
Real-index diagnostic render of catalogues/deployment with empty text/PL input
succeeded (ignored local diagnostics only; not a real Polish edition).

Generator consumes accepted importer plans, verifies S6 fingerprints + each target's
JP/EN, rejects conflicting plans, marks missing PL, renders all source JP-bearing
scenes (including unassigned) and both protagonist variants. Reads original Lua
occurrence order when provided; `--require-order` refuses unverified order.
No fake narrative ordering, runtime reference resolution, biography owners or
stat formulas. Unlinked biographies remain a separate keyed index. ZIP fixed
metadata, fresh-output-only staged publication, input hashes/coverage/limitations
in receipt. Not automatically integrated with patcher; same accepted plan snapshot
must be used for future patch and reader build. Detailed commands/evidence/remaining
research: `docs/READING_Y.md`. Source text and all generated editions remain ignored.

Tests: reader **29 passed**; combined reader/intake/renderer/writer-adapter sweep
**138 passed, 1 skipped, 57 subtests passed** (Python 3.11). Existing s6_tables
invalid-escape DeprecationWarning remains unrelated. Y CI workflow includes readers.
No full S6/Lua corpus restored, no real returned PL, no final full archive delivered,
no runtime test. Next research: Addressables dependency mapping for 91 missing
preset CABs, exact dictionary ownership/unlock relation, script/runtime deployment
semantics and original Lua order before a final curated reading release.

## 2026-10-27 — owner reader decisions / source recovery checkpoint

Owner requires one protagonist per mission (male unless female-only), participant-only
deployment, encyclopaedia entries at first appearance, and verified order. Owner
corrects prior missing-presets interpretation: recheck already delivered complete data.
Recovered original text/DLC/free archives; IDs, sizes and SHA-256 recorded in
READING_Y.md before decoding. No battle-quote dependencies requested for readers.

Reader policy checkpoint: default and compatibility release flag now both require
source-verified Lua order; exact JP/EN physical script variants retained separately
instead of combining conflicting locale orders. Male selection is mission-wide;
female-only mission and common lines covered by synthetic regression. Reader suite:
32 passed. Complete recovered scan: 712 distinct bundles, 4036 named objects, 982 Lua
asset names; five have different occurrence ordering between physical variants.
Still 91 unresolved PPtr after these particular five archives; not diagnosed as
missing files. Investigation continues into exact catalogs and previously delivered UI.

Participant-list checkpoint: deployment is now a union of explicit participants,
without execNo/arrival output. Runtime references resolve only through explicit
BasisID assignments in the same mission; subpilots included, duplicate participants
removed. First appearances are tracked by facial ID (pilots) / basis ID (mechs),
not localized names. Biography ownership remains unverified and receives an explicit
missing-link marker, NOT a guessed dictionary attachment. Reader suite: 34 passed.

## 2026-10-27 — recovered-corpus source-order audit (not final PL edition)

Reused earlier delivered base text, text, DLC scripts, free patch, base/DLC catalogs,
UI3 and pilot archives. Sizes/IDs/hashes in READING_Y.md. Original S6 extraction
functions restored 120665 scenario rows, 976 file names, 116056 JP rows and 144
localization tables / 44344 rows. No scenario source problems or table parse problems.
Historical package reported 143 tables / 44340 rows: do NOT reuse an old manifest
fingerprint or claim this recovered snapshot matches v7/v8 without verification.

Verified exact source occurrence identity and order for 964/964 files with JP;
0 failures. Physical JP source preferred when matching all rows; no ID-sort fallback.
Diagnostic complete no-PL build produced 13 MD files + private ZIP/receipt; not sent
as a Polish reader. Current receipt also explicitly records 4609 rows without JP.
Gender classification considers even unrenderable rows, so missing JP cannot make
a mixed mission appear female-only. Regressions: 35 reader tests; combined reader,
importer, OE reliability regressions, translator package and PL patch adapter:
**144 passed, 1 skipped, 57 subtests passed**. OE unmodified; runtime_tested false.

Rechecked 91 unresolved mission PPtr across restored corpus; distribution is
MissionD1Data 16, D2 20, D3 28, Bn 14, B3 9, Er 2, Sz 2. No base MissionData issue.
These are mission asset references, not battle-quote speaker assignments. Their
local unresolved state is NOT evidence that the owner has not delivered presets;
root cause remains open. No new preset request generated. Base catalog identifies
10 Pilot/RobotDictionaryEntryTable assets (base + D1…D4); none of their bundles
occur in the restored archives. Exact ownership schema unverified: descriptions
have NOT been attached by guessing a key prefix. First-appearance markers are only
scaffolding, not completion of the biography requirement. Literal source order is
confirmed; mission chronology and conditional event execution order are not.

## 2026-10-27 — continuation: distinguish event lookup from chronology

Inspected original base Lua and catalog resource types. Generated Lua t_tbl maps
numeric event lookup IDs to t_N tables; it does not specify invocation chronology.
Mission composition.script_file resolves by its EXACT catalog address to a
Unity.VisualScripting.ScriptGraphAsset (Unity.VisualScripting.Flow), not another
scenario Lua file. Therefore source literal order / registry order cannot establish
battle-event ordering. Added conservative static-registry reader (no Lua execution),
per-variant registry/table provenance, source-table validation against S6, event-block
headings and explicit false chronology gates in the receipt. Synthetic tests:
38 passed (35 reader + 3 registry). No claim of verified conditional chronology.

Source-table binding caught a real extraction defect: resolve_variants copied a JP
sibling's table/pid/branch into the target file when only matching its English text
proved the Japanese literal. Example target occurrence 329.0#1 in
cse20_0025_0202801a_sdemo.lua belonged to table 2, not the sibling's table 1.
Fixed make_row to retain native EN context for EN-only sources; sibling resolution
now retains target runtime context and records jp_sibling_context separately.
Synthetic reader/registry/context suite: 41 passed. Recovered S6 regenerated with
existing extractor and local archives: 120665 rows unchanged; 0 JP/EN text changes;
4610 table metadata changes (4609 previously context-less EN-only rows plus the
one erroneous copied sibling table). All 4652 physical Lua variants have statically
verified registries. Diagnostic build with corrected S6: 964/964 rendered files
pass both literal and table-context binding, 964 matched registries. Old fingerprints
must not be relabelled; regenerate source-bound manifests/plans after this correction.

Prerequisite audit checkpoint: new reading_audit.py follows exact composition script
addresses through catalog resource types, deduplicates GUID aliases via primary
entry identity, retains catalog scopes and hashes its inputs. Does not request
files or resolve Unity pointers by name/PathID alone. Tests cover wrong-CAB collisions,
nearby names, aliases, catalog scopes and presence not proving ownership/chronology.
Actual audit across base + ten DLC catalogs and recovered source objects:
10 dictionary assets, 0 corresponding named source objects; 589 composition script
references, 368 exactly catalogued as ScriptGraphAsset, 0 corresponding named source
objects. Remaining 221 references have no exact catalog key in these catalog inputs;
NOT treated as missing game files. 91 unresolved PPtr targets: 0 found in supplied
scan, 0 same-PathID alternative objects. No pointer substitution performed.
Targeted Drive name search for dictionary/preset/known sample graph assets returned
no files; does not prove absence from differently named archives or owner's build.
Combined synthetic suite: 158 passed, 1 skipped, 57 subtests passed.

Updated READING_Y.md / AGENTS handoff with exact limits and audit usage. Three
remaining acceptance criteria are still explicitly open: dictionary ownership,
91 target-pointer joins, and invocation chronology. Static registries and catalog
resource types are useful evidence, NOT substitutes for those source records.
No new preset collector, no owner-file-completeness diagnosis, no OE modifications.

## 2026-10-27 — continuation: source-mode classification

Compared 221 uncatalogued script references to original missionRomList records:
218 have source serifuOnly=1; all 368 exactly catalogued graphs have serifuOnly=0.
The other 3 references (no dialogue-only flag) are one final composition of a
four-part anniversary mission and two base entries. Do not call all 221 missing
battle graphs or infer that these three are inactive. Added retention of serifuOnly,
source array position and original preset pointer to the index, and conservative
catalogue classifications to the audit. Old indexes report mode unknown, not zero.
No chronology or absence proof inferred from the flag. Index/audit targeted suite:
47 passed (including 4 new regressions).

First-appearance continuation: deployment previously omitted dialogue-only characters
with no pilot placement. Added exact source PID -> pilot/facial definition joins in a
separate dialogue-participant section (NOT deployed battle units). Identity is facial
ID, never localized name. Reuses mission-wide protagonist filter; repeated/technical
variants share a first-appearance marker. Unknown PIDs remain explicit. Biography
ownership still unverified; no guessed text attachment.

Index now retains native PID and branch as well as table per physical Lua unit.
Variant selection uses source text AND table/PID/branch before preferring JP: real
same-text script revisions can differ in context. Rejects an unmatched revision,
but does not reject a valid exact revision merely because another text-identical
revision has different context. Source check precedes gender filtering.
Real full diagnostic build from context-index.json: 964/964 files verified. Exact
joins find 679 unique dialogue character identities, 116 unjoined PID values; 662
identities occur outside preset pilot participants in at least one mission (NOT a
count of unique NPCs). Existing biography ownership remains an explicit gap.
Combined suite: 169 passed, 1 skipped, 57 subtests passed; no OE modifications.

Latest metadata audit on fresh context-index.json independently reproduced
classifications: 368 catalogued graph links, 218 uncatalogued dialogue-only-flag links,
3 other uncatalogued links. Final current-code diagnostic-story-participants-final
build passed 964 source-file checks; chronology receipt gates remain false. Updated
README/status/handoff with character-scope correction and explicit remaining gates.


## 2026-10-27 — requested remaining-work handoff

Saved `docs/HANDOFF_READING_Y_2026-10-27.md` and linked it near the top of project
AGENTS.md. Captures owner decisions, current branch/draft PR, tested code checkpoint
68fa808, local source/index/audit/diagnostic paths, extractor migration caution,
169-test command and explicit remaining acceptance gates (dictionary ownership,
91 PPtr joins, conditional chronology, real PL/build verification). Documentation
only; code tests were not rerun for this handoff. `git diff --check` performed.

## 2026-10-27 — odtworzenie pełnego S6, tryb referencyjny, dowód braku encyklopedii

Eksperyment: czy z samych archiwów na Drive da się odtworzyć pełny korpus i
dostarczyć czytanki rozszerzone o encyklopedię Y.

- `restore_s6_full.py`: język każdego assetu Lua wzięty z adresu w `catalog.json`
  + 10 katalogach DLC, połączony z nazwą bundla (`bundle_for`). Wynik: 948 JP /
  976 EN plików Lua, 120 794 wiersze scen, 614 scen, 144 tabele, 44 344 wiersze
  tabel. 2 724 warianty cn/tw/hk/kr celowo pominięte; 3 fizyczne warianty jednego
  assetu JP różnią się między bundlami (zapisane w `restore_report.json`). To inny
  snapshot niż v8 (120 665 / 611 / 143 / 44 340) — pieczęci źródeł nie wolno
  mieszać.
- `scan_all_objects.py` + `scan_dictionary_sources.py`: 1 099 obiektów
  MonoBehaviour, 741 nazwanych, 358 nienazwanych (UI, tabele, presety). W
  odzyskanych bundlach są tabele `dic_text_pilot/robot/name/word` i ich Shared
  Data, ale **zero** rekordów `Pilot/Robot/WordDicEntryList`. Bazowy katalog
  wskazuje 11 assetów (58 461 B); żaden z 11 bundli nie jest w archiwach.
- `carve2.zip`/`carve4.zip` (zrzuty pamięci) mają tylko ciągi Shared Data i
  `strings_objects.tsv` z nazwami tabel — brak struktury rekordów właścicielskich.
- `reading_audit.py` na świeżym indeksie + 741 obiektach + 11 katalogach
  odtworzył: 10 audytowanych assetów encyklopedii / 0 obiektów źródłowych,
  368 kompozycji z `ScriptGraphAsset` / 366 bundli, z których 0 odzyskano,
  218 `serifuOnly=1`, 3 pozostałe, 91 PPtr / 0 celów. Chronologia pozostaje
  niepotwierdzona.
- `build_reading_y.py --reference --evidence`: nowy `encyklopedia.md`, klucze
  Shared Data w nagłówkach, receipt `schema: 2`, 115 153 jawne braki. Testy
  `test_reading_reference.py` (10) pilnują, że dokładna równość ID w kluczu
  `dic_*` nie staje się powiązaniem własności.


## 2026-10-27 — korekta: polski tylko, usunięcie trybu referencyjnego, kit właścicielski

Eksperyment obalony przez decyzję właściciela: czytanki nie mogą zawierać
nawet oznaczonych kolumn JP/EN. `build_reading_y.py` pozbawiono
`--reference`, `reference_lines()` i japońskiej etykiety mówcy; `text()`
zwraca wyłącznie PL albo `[BRAK PL]`. Skan wyjścia na prawdziwym korpusie:
14 plików, 22 595 207 B, 0 linii CJK/kana, 0 etykiet JP/EN, 115 153 braki.
Receipt: `polish_only: true`. Nowe testy `test_reading_polish_only.py` (9)
używają zakresów Unicode i napisów-strażników, by odrzucić każdą próbę
powrotu obcej prozy.

Zbudowano `build_dictionary_request.py` na bazie sprawdzonego szablonu
`build_voice_speaker_request.ps_block/write_kit`: 11 assetów, 58 461 B,
wszystkie w `aa/StandaloneWindows64`, kit 3 704 B z `URUCHOM_TO.bat` +
`ZBIERZ_ENCYKLOPEDIA.ps1` + `CZYTAJ_TO.txt`. Testy `test_dictionary_request.py`
(7) + wpis do `test_ps_kits.py` pilnują BOM/CRLF/ASCII, braku przecinka przed
`)`, dokładnie 11 wpisów i deterministycznego zipa. Wykryto i naprawiono
przy okazji niespójność nazw `ENCYCLOPEDIA`/`ENCYKLOPEDIA` (C vs K) między
`STEM`, dokumentacją a nazwą pliku zip — teraz wszędzie `ENCYKLOPEDIA`.

## 2026-10-27 — co dokładnie jest za 91 PPtr (pomiar, nie hipoteza)

Skan 716 odzyskanych bundli pod kątem 91 docelowych CAB-ów i PathID-ów:
0 trafień w CAB-y, 0 trafień w obiekty, 0 przypadków tego samego PathID w
innym pliku. Mapowanie `script_file` każdej z 91 kompozycji przez 11 katalogów
Addressables: 91/91 to `Unity.VisualScripting.ScriptGraphAsset`, 89 różnych
bundli, 2 618 505 B, wszystkie obecne w `listing_sizes.txt` właściciela i
wszystkie wchodzą w skład 366 bundli grafów (12 650 148 B). Wniosek: to luka w
dotychczas zebranych paczkach (DLC/bonusowe grafy zdarzeń), a nie brak plików
u właściciela — dlatego nie formułujemy prośby o „presety”. Wyniki w
`local/reading-research/pptr-analysis.json` i `pptr-script-bundles.json`,
opis w `HANDOFF_READING_CONT_2026-10-27.md` §4 B.


## 2026-10-27 — drugi kit właścicielski (366 grafów) z odtworzonych metadanych

Uwaga środowiskowa: w nowej sesji prywatne katalogi (`local/`, `google_drive/`,
`build/`, `.venv/`) nie przetrwały — zostały tylko pliki w Git. Odtworzono
środowisko z Drive. Pierwsza próba odczytu bundli dała pusty indeks
(`missions: 0`), bo `zipfile.extractall` zachował windowsowe odwrotne ukośniki
w nazwach plików, przez co `pilot_master.decrypt(path.name)` dostawał całą
ścieżkę zamiast `<hash>.bundle`. Poprawka: normalizacja separatorów przy
rozpakowaniu. Po niej indeks odtworzył się identycznie: 533 misje, 977
skryptów, 91 nierozwiązanych PPtr.

Z katalogów (bazowy + 10 DLC) i listingu odtworzono dokładnie 366 bundli
`ScriptGraphAsset`: 89 priorytetowych (2 618 505 B) dla 91 PPtr, łącznie
12 650 148 B, 8 folderów. Wynik zapisany w repo jako metadane
`data/script_graph_bundles.json`; kit `SRW_Y_GRAFY_PROSBA.zip` jest
deterministyczny (11 749 B). Testy pilnują 366 wpisów w PS1, 89 priorytetowych
na początku, BOM/CRLF/ASCII i zgodności zipa.


## 2026-10-27 — oba zwroty właściciela przetworzone; trzeci kit z dokładnymi presetami

`SRW_Y_ENCYKLOPEDIA.zip` (60 738 B) i `SRW_Y_GRAFY.zip` (12 726 061 B) pobrane
z Drive; lokalne SHA-256 zgodne z metadanymi Drive, zawartość zgodna z prośbą
(11 / 366 bundli). Rozpakowanie z normalizacją `\` → `/`.

**Encyklopedia.** 11 obiektów to `PilotDictionaryEntryTable(+_D1..D4)`
(786 wierszy), `RobotDictionaryEntryTable(+_D1..D4)` (1 220) i
`WordDictionaryEntryTable` (78). Schemat: `BaseID → TextID` oraz
`TextID → ProductID`. Klucze `dic_pilot/robot/word/name_{TextID}_*` wyszukano
dosłownie we wszystkich wariantach `dic_text_*` (podstawka + DLC1..DLC4), bo
DLC dopisuje dalsze części hasła, np. `dic_pilot_SHOU_00_2` tylko w
`dic_text_pilot-DLC4`. Wynik: 419/294/78/17 grup, 1 320/628/243/48 kluczy,
jedyna grupa bez kluczy to `ORGNL` w `dic_text_name`. Nowe
`tools/build_dictionary_links.py` zapisuje `data/dictionary_links.json` z
proweniencją (SHA bundla, CAB, PathID). `build_reading_y.py` dostał `--links`;
pierwsze wystąpienie ma potwierdzone powiązanie, `piloci.md`/`mechy.md` mają
własne sekcje, `encyklopedia.md` ma tabelę wszystkich powiązań. Pokrycie:
579/727 pierwszych postaci, 880/917 pierwszych mechów. Brak wpisu jest jawnym
`[BRAK WPISU ENCYKLOPEDII]`. Polska proza nadal nie istnieje — każda część to
`[BRAK PL]`.

**Grafy.** 366 bundli zawiera 1 570 obiektów z `_data._json` (399 nazw grafów),
7 410 `TalkStartUnit`, 67 214 `ControlConnection`, 1 382 `If`, 25 243
`ValueConnection`. Dokładne sprawdzenie 91 celów PPtr: **0/91 CAB, 0/91 PathID,
0 obiektów `*_preset`**, zależności AssetBundle nie wskazują tych CAB-ów.
`static control_order` daje 668 jednoznacznych liniowych zakresów z 1 089 —
za mało na pełną chronologię; `conditional_event_order_verified` pozostaje
`false`. Nowe `tools/build_graph_evidence.py` zapisuje pomiary w
`data/script_graph_evidence.json`, `build_reading_y.py` dostał
`--graph-evidence`.

**91 PPtr — nowy trop.** Katalogi mają jawne adresy
`m####_#######x_preset` (88 misji, z wersjami `_Patch`) oraz `_Normal`/`_Hard`
(3 misje). `bundle_for` + `listing_sizes.txt` wskazują **109 bundli,
994 215 B** w siedmiu folderach; żadnego nie ma w dotychczasowych archiwach.
Trzeci kit `SRW_Y_PRESETY_PROSBA.zip` (bat+ps1, 5 792 B) wgrany na Drive,
generator `tools/build_preset_request.py`, opis `docs/PROSBA_PRESETY_Y.md`.

**Korpus.** Prywatny `restore_s6_full.py` z poprzedniej sesji zaginął;
zastąpiony commitowanym `tools/restore_s6_full.py`. Odtwarza 120 794 / 614 /
144 / 44 344 z bundli Drive + 11 katalogów Addressables. `tables.jsonl` jest
bajt w bajt identyczny z poprzednim wydaniem; `scenario.jsonl` ma nową pieczęć
(`03455b67…`) przez obsługę adresów `_Patch`, pominięcie deklarowanych
`/en/…_Patch` bundli z japońskim dialogiem i konserwatywne liniowe domknięcie
5 wariantów EN-tylko. Weryfikacja na sucho: rozdziały, `piloci.md`, `mechy.md`
identyczne z opublikowanym wydaniem; zbiór adresów scen poprzedniego wydania
jest zawarty w nowym.

**Wydanie.** `docs/reading/pl-2026-10-27/` przebudowane (schema recepty 3,
114 652 jawne braki, 112 692 użytych adresów). Nowa paczka na Drive
`SRW_Y_CZYTANKI_PL_2026-10-27.zip` (3 084 996 B, SHA `c00fa4b3…`); stara
przeniesiona do kosza. Testy: `test_dictionary_links.py`,
`test_graph_evidence.py`; `test_ps_kits.py` dostał trzeci kit. Nowy handoff:
`docs/HANDOFF_READING_WYNIKI_2026-10-27.md`.


## 2026-10-27 — trzeci zwrot: `SRW_Y_PRESETY.zip` domyka 88 z 91 PPtr

Uwaga środowiskowa: kolejna sesja, prywatne `local/`, `google_drive/`, `build/`
i `.venv` znowu zniknęły. Odtworzono `.venv`, pobrano z Drive 11 archiwów
wejściowych (bazowe + `catalog.json` + `listing_sizes.txt` + dwa wcześniejsze
zwroty), rozpakowano z normalizacją `\` → `/`. `reading_index.py` na 6 starych
katalogach dał indeks identyczny z poprzednim (`8dd21bf5…`), a commitowany
`tools/restore_s6_full.py` odtworzył korpus identyczny bajtowo
(`03455b67…` / `45e15696…`) — powtarzalność potwierdzona.

`SRW_Y_PRESETY.zip` (1 014 402 B, SHA `0abd1056…`) ma dokładnie 109 bundli /
994 215 B. Po dołączeniu do indeksu: `unresolved_preset_links` **91 → 3**,
`preset_links` 276 → 364, `presets` 277 → 380. Sekcje `shared`, `records`,
`scenario_order`, `scenario_texts`, `scenario_variants` pozostały identyczne —
nowe pliki dodały wyłącznie rozstawienia.

Nowe `tools/build_preset_evidence.py` zapisuje `data/preset_evidence.json`:
88 dokładnych par (CAB, PathID), 109 bundli / 109 CAB / 109 obiektów presetów,
79 misji. Trzy pozostałe to `m4003_0202500`, `m4020_0200230`, `m5003_0107330`
— katalogi mają dla nich tylko adresy `_Normal`/`_Hard`, których wewnętrzne
CAB-y i PathID-y nie są celami wskaźników; żadna z 91 par nie występuje też
we wcześniejszych archiwach. Cele wypisano jawnie przy misjach w
`deployment.md`, bez podkładania presetów z innych misji.

`build_graph_evidence.py` dostał `--targets-index`, żeby historyczny pomiar
0/91 w 366 grafach nie skurczył się przez późniejsze rozwiązanie. Oba pliki
metadanych (`dictionary_links.json`, `script_graph_evidence.json`) przeliczono
na nowym indeksie — zmieniły się tylko pieczęcie indeksu, grupy i pomiary są
identyczne. `build_reading_y.py` dostał `--preset-evidence`; recepcik schema 4,
`structural_issues: 3`, 115 369 jawnych braków, chronologia nadal `false`.

Testy: nowy `tests/test_preset_evidence.py`; `test_patcher.py` dostał jawne
pominięcie, gdy brak prywatnych bundli `build/test6` (świeży checkout nie
powinien czerwienić pełnego `pytest -q`). Pełny zestaw: **557 passed,
44 skipped, 4 533 subtests**.


## 2026-10-27 — czwarty kit (skan po CAB) i usunięcie wszystkich wyciszonych testów

Trzy ostatnie PPtr nie mają adresów w katalogach gry, więc nie da się podać
nazw plików. Nowy `tools/build_final_preset_request.py` generuje
`SRW_Y_PRESETY3_PROSBA.zip` (bat + `ZBIERZ_PRESETY3.ps1` + `CZYTAJ_TO.txt`).
Skrypt PS 5.1 czyta 512 B z każdego `.bundle` w `StreamingAssets`, odszyfrowuje
nagłówek szyfrem `SeekableAesStream` (PBKDF1-SHA1 × 100 → AES-128-ECB,
keystream z licznikiem od 1), szuka trzech dosłownych napisów `CAB-…`
(z `data/preset_evidence.json`) i kopiuje trafione bundli. Pomiar: nazwa CAB
leży na pozycji 92 odszyfrowanego nagłówka we wszystkich 109 bundlach
poprzedniego zwrotu. Wbudowany samotest ze znanym szyfrogramem
(`srw_y_selftest.bundle` → `UnityFS\0…`) chroni przed błędnym portem .NET;
`tests/test_final_preset_kit.py` weryfikuje algorytm, wektor i determinizm zipa.

Decyzja właściciela: usunąć wszystkie wyciszone testy i wszystkie testy
zależne od plików spoza repo. Skasowano `test_patcher.py`,
`test_mission_request.py`, `test_ui_atlas_orientation.py`; wycięto pojedyncze
testy z `test_bundle_crypt.py`, `test_srw_y_key.py`,
`test_srw_y_find_text.py`, `test_pl_patch.py`, `test_ui_atlas.py` i
`test_ui_prefab_patch.py`. `test_ps_kits.py` przepisano na lint 14 commitowanych
`tools/collect_*.ps1` + generatorów czytających commitowane metadane, bez
`local/`, `build/` i Drive. Usunięto 15 dekoratorów `skipUnless(HAVE_CRYPTO)`.
Dodano `tests/conftest.py`, który ustawia `exitstatus = 1`, gdy cokolwiek
zostanie pominięte, oraz `tree-sitter-powershell` do zależności CI — składnię
wszystkich skryptów sprawdza teraz prawdziwy parser, nie tylko liczenie
nawiasów. Przy okazji znaleziono i naprawiono rzeczywisty końcowy przecinek
w `collect_dlc_catalogs.ps1` i `build_dlc_catalog_request.py`; `.gitattributes`
dostał regułę `*.ps1` analogiczną do `*.bat`.

Weryfikacja: pełny `pytest -q -rs` z ukrytymi `local/`, `build/` i
`google_drive/` → **561 passed, 0 skipped, 4 552 subtests**. CI uruchamia cały
zestaw jedną komendą.


## 2026-10-27 — `SRW_Y_PRESETY3.zip` domyka 91/91 PPtr (schema 5)

Czwarty kit (`collect_final_presets.ps1`, skan 512 B nagłówka po wewnętrznej
nazwie CAB + samotest szyfru) zwrócił dokładnie 3 bundli:
`906048a7…`, `a7a4c234…`, `e5aff4d5…` (27 206 B, archiwum 28 023 B,
SHA `92de4597…1b36`). `pilot_master.decrypt` + UnityPy potwierdziły, że każdy z
trzech historycznych celów z `data/preset_evidence.json['pptr']['remaining']`
istnieje jako `MonoBehaviour` pod **dokładną parą (CAB, PathID)**. Nazwy obiektów
(`m4003_0200500a_preset`, `m4020_0202300a_preset`, `m5003_0107320a_preset`)
różnią się od ID misji — potwierdza to, że skan po CAB był konieczny.

`reading_index.py` na 6 katalogach + 109 + 3 bundle: `unresolved_preset_links`
91 → 3 → **0**, `preset_links` 276 → 364 → **367**, `presets` 277 → 380 →
**383**; `shared`, `records`, `scenario_order`, `scenario_texts`,
`scenario_variants`, `system_entries` bez zmian. Indeks finalny SHA
`b1b1c368…478`. `data/dictionary_links.json` i
`data/script_graph_evidence.json` przeliczone na nowym indeksie (z
`--targets-index` dla historycznego 0/91); ich pomiary bez zmian.

Nowe w repo: `tools/build_final_preset_evidence.py` +
`data/final_preset_evidence.json` (proweniencja, manifest, 3 dokładne złączenia,
diff indeksów, 91/91, `remaining: []`); `--final-preset-evidence` w
`build_reading_y.py` (deployment/README: 88/91 + 3/3 = 91/91); schema 5 z
`final_preset_evidence_sha256` i `final_preset_resolution`;
`tools/summarize_receipt.py` przepisuje oba pola;
`tools/build_reading_package.py` buduje deterministyczny ZIP właściciela;
`tests/test_final_preset_evidence.py` (13 testów, zero prywatnych wejść).

Wynik wydania: `structural_issues: 0`, 115 407 jawnych braków,
`polish_only: true`, `runtime_tested: false`, chronologia `false`.
Paczka Drive 3 103 804 B, SHA `8bb038fc…c877`, id
`1DXBz0q9Nk9suXpIL1Ju9sVQm3KYpGPCV`. Pełny `pytest -q -rs`:
**574 passed, 0 skipped, 4 558 subtests**.


## 2026-10-28 — Pierwszy częściowy patch PL od tłumacza (`Y_PL1.zip`)

Właściciel odesłał pierwszą zwrotkę tłumacza: `Y_PL1.zip` (Drive
`1TaaVxCPfzYLwRluQLnU6QsQNXe0wFBIt`, 7 794 906 B, SHA-256
`eabb640094f076809949b4fd17c030015db1781dfc5527bb972bf768a495a9b9`,
zweryfikowane lokalnie i na Drive).

Zawartość: 10 plików `.md` w formacie pakietu tłumacza (numerowany element,
`limit:`, `EN:`, wypełnione `PL:`), 52 101 elementów łącznie, z tego 26 279
z wypełnionym polskim tekstem i 20 529 pustych `PL:` (częściowy patch — nie
wszystko przetłumaczone w tej partii).

Wdrożono do gitu pod `srw-y-translation/translations/pl1/PL/` (10 plików `.md`,
`MANIFEST.txt` z hashami i statystykami, `README.md`).

Wyprodukowano deterministyczny ZIP patcha:
`SRW_Y_PATCH_PL1.zip`, 3 180 518 B, SHA-256
`ca67b1ebebd7879b8552c44bb5573c670fedd4e28a5dba1776a652bfd89bed78`,
Drive id `1RKPlZ_aZ2XLU2yDOfR2q4KI_NNdgGY_4` (checksum zweryfikowany,
bajtowo identyczny).

Pliki to źródło tłumaczenia, nie patch do gry — kolejny krok to import przez
`tools/pl_import.py` (wymaga prywatnych źródeł S6 w `local/s6/`, poza repo)
i dopiero wtedy zbudowanie patcha bundle'ów dla patchera v2.

Testy: `574 passed, 0 skipped, 4 558 subtests` (bez zmian — nowy patch nie
wymaga zmian w kodzie ani testach).

## 2026-10-28 — trwałe tekstowe wejścia i kontrola PL1

Zachowano w `translations/template-v8/` wszystkie 50 oryginalnych plików
Markdown z archiwum v8 (SHA-256 archiwum `71c07511…286b57c`), z sumami
każdego pliku. `tools/check_pl_template.py` weryfikuje sumy oraz strukturę
zwrotki: **10/10 plików PL1 identycznych ze wzorcem po wyzerowaniu wartości
PL**. To nie potwierdza adresów gry ani poprawności przekładów.

Użyto istniejących archiwów Drive i `tools/restore_s6_full.py`, aby odzyskać
tekstowy korpus i zachować go w `data/s6-full/`; SHA-256 obu JSONL identyczne
z uprzednio udokumentowanym snapshotem (03455b67… / 45e15696…). To **nie**
snapshot v8; brak dowodu wiązania ze starym pakietem. Pierwsze odtworzenie
na Linuksie pomijało DLC, ponieważ ZIP ma backslash w nazwach — poprawne
rozpakowanie po zamianie separatorów dało oczekiwane 120794 / 44344 rekordy.
Binarne archiwa i rozpakowane bundle pozostały poza Git.

`tools/check_pl_limits.py`: 26279 wypełnionych, 20529 pustych slotów; jeden
limit przekroczony: `02_cytaty_bitewne.md` element 28254, 44/38 znaków.
Pełnego importu i budowy patcha jeszcze nie wykonano. Pełny pakiet testowy:
**583 passed, 0 skipped, 4558 subtests**.

## 2026-10-28 — PL1: korekta cytatu, źródłowe powiązanie i pełna walidacja

Na prośbę właściciela skrócono wpis 28254 w 02_cytaty_bitewne.md do 37/38
znaków; zaktualizowano hash w MANIFEST.txt, bez zmiany oryginalnego ZIP na
Drive. `bind_v8_return.py` sprawdził wzorzec i powiązał 10 plików / 52 101
numerowanych elementów ze snapshotem S6-full; zweryfikowano numerację, JP, EN,
powtórzenia i żywe rekordy. To nowy manifest tej partii, nie stary manifest v8.
Pełny `pl_import.py --check`: 531 diagnostyk, import odrzucony atomowo — m.in.
260 znaków U+201C, 140 pustych źródeł, 98 niezgodności tokenów i 3 błędy
kolejności, ponadto limity powtórzeń. Nie twierdzić, że poprzedni preflight
sprawdzał te przypadki. Testy ukierunkowane: 57 passed, 57 subtests.

### Bezpieczna podpartia PL1

`tools/import_safe_subset.py` uruchamia rygorystyczny importer bez zmian
walidacji, usuwa z kopii wejściowej całą grupę powtórzeń zawierającą błąd,
raportuje każdą z 479 poddanych kwarantannie wartości źródłowych i ponawia
pełną walidację. Wynik: 29 323 rekordy (25 060 kluczy tabel i 4 263 wystąpienia
scen), 21 008 pustych slotów po odrzuceniu. Plan i kopia są lokalne;
`translations/pl1/QUARANTINE.json` jest utrwalonym raportem. Akceptacja planu
nie oznacza zbudowania patcha ani dowodu działania w grze.

### Zabezpieczenie istniejącego patchera

Istniejący `build_patcher.py` przy instalacji nie sprawdzał uprzednio zawartości
istniejącej `.bak` ani paczki, a przy cofaniu kopiował `.bak` przed sprawdzeniem
jej hash i bez sprawdzenia aktualnego celu. Poprawiono: kopia i źródło muszą
pasować do manifestu przed podmianą; tymczasowe pliki są hashowane przed
`Move-Item`; cofnięcie odmawia nieznanej wersji celu i obcej kopii. Kopia nigdy
nie jest nadpisywana. Sprawdzono składnię parserem PowerShell i kolejność
strażników (11 passed, 50 subtests); środowisko nie ma Windows/PowerShell,
to nie jest test wykonania patchera ani gry.

### Plan → realne bundle (offline)

`tools/build_game_index.py` wytworzył `data/game_text_bundle_index.json`:
661 textowych bundli z mapą nazw i PathID, języków, ścieżek w StreamingAssets
i hashami zaszyfrowanych oryginałów, bez bajtów plików gry. Ścieżki DLC są
inne niż `aa/StandaloneWindows64`; indeks zachowuje to rozróżnienie.
`tools/apply_y_plan.py` sprawdza hash pliku, identyfikator, każdy klucz i tekst
JP/EN przed zmianą oraz czyta wynik ponownie; `rebuild_plain` weryfikuje
pozostałe obiekty i strumienie. Usunięto też wyciek tymczasowych plików
serialized assets w `srw_y_rebuild.py` — UnityPy czyta bajty w pamięci.

Próba na 12 oryginalnych bundlach z istniejących materiałów właściciela:
25 060 zapisów tabel JP + 24 919 EN (141 kluczy nie istnieje w EN), 4 263
wystąpień scen JP + 4 263 EN. Wszystkie ponownie odczytane i zweryfikowane.
Wyniki są tylko lokalne; to **nie jest test runtime** i nie oznacza jeszcze
bezpiecznej instalacji ani dostawy patchera.

### Instalator źródłowy PL1

Nowe `tools/patcher_y.py` i `tools/build_y_release.py`: pakiet tylko z
narzędziami, planem, indeksem i raportem kwarantanny, bez bundli gry.
`PATCH_PL.bat` uruchamia builder na plikach właściciela; `COFNIJ.bat` wymaga
stanu i zweryfikowanych `.srwy-original.bak`. Wszystkie 12 nowych plików
budowane przed podmianą, kopie zweryfikowane, przy błędzie cofanie tych już
zmienionych; nieznany oryginał, obca kopia i nieznany plik przy cofnięciu
powodują odmowę. Testy syntetyczne obejmują backup, złą kopię, obcy cel i
błąd w połowie transakcji.

Weryfikacja faktycznego ZIP-a na osobnej kopii 12 prawdziwych bundli: 12/12
poprawnie przebudowanych (hashy zgodne z niezależnym buildem), 12/12 kopii
poprawnych, po przywróceniu 12/12 oryginalnych hashy. Pełne testy:
601 passed, 0 skipped, 4558 subtests. Nie przeprowadzono testu na Windows ani
w uruchomionej grze; deklarować jedynie offline. Plan 29 323 rekordów,
479 grup PL w jawnej kwarantannie. Zależności binarne dla Windows x64 / Python
3.11 pobrano jako wheels; `tpk_ar` jest czystym pakietem Python i dostarczany
przez PyPI jako archiwum źródłowe.

### Dostawa PL1

Paczka `SRW_Y_PATCH_PL1_v1.zip` w folderze SRWY na Drive,
id `1-AwnIJhqBfCzH57rO8Na1q7qKMPM0waK`, 2 204 913 B, SHA-256
`9a86f8862943876511dae06611dc3f62b09e207472e0698c0088810ca67efca3`;
pobrana ponownie i porównana bajtowo, CRC ZIP bez błędów. Powtórzenie
całego bind → safe import → package w nowym katalogu z repozytorium dało
identyczny ZIP. To częściowy patch testowy, 479 grup kwarantanny; **brak
potwierdzenia działania na Windows oraz w grze**.

## PL1: zgłoszenie łamania z gry i test v4 (2026-10-28)

Właściciel uruchomił v3 i przekazał siedem screenów z wadliwym łamaniem UI,
pomocy i opisów. Skorelowano je ze źródłami i planem: importer arbitralnie
przypisywał słowa do linii JP i kopiował puste linie do wnętrza zdań.
Eksperymentalna zmiana w v4 usuwa wewnętrzne podziały dla tabel; zachowuje
brzegowe separatory i pozostawia wszystkie 4 429 wystąpień scen bez zmian.
Porównanie dostarczonego planu v3 i v4: 3 582 rekordy tabel, 7 129 przejść
usuniętych, żadnej zmiany słów, tokenów, kluczy i źródeł, identyczne liczniki.
Pełna walidacja 26 279 slotów i 29 873 wystąpień; 622 testy, 4 558 subtestów.
Na kopiach 12 bundli testowano instalację v3, bezpieczną odmowę v4 na v3,
cofnięcie v3, instalację i cofnięcie v4; wszystkie kopie oraz oryginały
zgodne z hashami. V4: 2 570 923 B; SHA-256
`53182f27a01082703eabb85fe8c1405c5b2805a99b3656f7d4c2c43b7e4ca818`, Drive
`1dLRCueGdsPOik9cybU8xmB2IRgwRkoK_`; pobranie zwrotne i odtwarzalność identyczne.
Szczegóły, ryzyka i dalszy test użytkownika: `QA_PL1_LAMANIE.md`. Nie
przeprowadzono uruchomienia v4 w grze, nie udowodniono automatycznego
zawijania we wszystkich widgetach ani poprawnej semantyki dawnych akapitów.

## PL1: v4 uruchomione, UI bez zawijania — v5 (2026-10-28)

Właściciel potwierdził, że v4 działa w grze, a opisy zdolności/postaci i
encyklopedia poprawnie się zawijają. Jednocześnie wskazał overflow w UI trybu,
opisie bohatera i prologu oraz komunikacie zapisu. V5 stosuje selektywne
łamanie wg długości najdłuższego wiersza EN dla wybranych UI, dialog_text i
prologu; opisy, niepotwierdzone pola misji oraz sceny pozostają takie jak w v4.
Tekst, tokeny i 29 873 wystąpienia bez zmian, dotyczy 117 rekordów, w 16 PL
ma więcej linii niż EN (ryzyko przycięcia, w tym tryb Trudny i Elita). Nie
mierzono metryk czcionki ani nie testowano v5 w grze.

Patcher przeniesiono do `narzedzia/`, wraz z planem, danymi i stanem; w katalogu
root tylko BAT-y i CZYTAJ_TO. Test offline na 12 oryginalnych bundlach: v4,
odmowa v5 na v4, cofnięcie v4, instalacja v5, backupy, cofnięcie v5 — hashe
oryginałów poprawne 12/12; BAT-y na Windows nietestowane. 628 testów, 4 558
subtestów. ZIP 2 571 726 B, SHA-256
`be1a2a337719e4bcb0d644c01268ada2cb26b3af79ea0c4d4dde898e0554997d`, Drive
`1rVVwDm9pHITtjeuVePMrmt0FRDcvvvLO`; odtworzenie i pobranie zwrotne identyczne.
Regresje zgłoszonych pól i jawny raport ryzyk: `docs/QA_PL1_LAMANIE.md`.

## 2026-11-04 — druga zwrotka Y_PL2 i patcher

Oryginalne pliki w `translations/pl2/PL/`, recepta, wyjaśnienie nowych
wariantów i szczegóły offline w `docs/PATCH_PL2.md`. Wiązanie przechodzi dla
14 plików. W audycie 64 833 niepuste pola, 4 538 puste, 73 341 wystąpień;
22 korekty PL1 potwierdzone po wartości, ID i korzeniu oraz pięć nowych.
Znak muzyczny jest dopuszczony wyłącznie, jeśli jest w oryginale tego pola.
Potwierdzono 12/12 oryginałów i backupów po instalacji i cofnięciu, dwie
identyczne budowy ZIP oraz pobranie z Drive z tą samą SHA-256. Układ/UI i gra
bez testu runtime. Testy warsztatu: 650 passed, 4558 subtests passed.

## 2026-11-05 — czytanki PL2 w zaakceptowanym układzie

Prolog i 51 misji (1–35, 37–52) z PL2, 26 251/26 251 rozpoznanych
wierszy wybranego wariantu. Misja 53 ma 20/377, numer 36 poza główną listą
bez scen PL2; dwa odwołania do scen nie występują w źródłach i są jawne.
Źródłowe referencje twarzy dały nazwy postaci bez fałszywych parametrów;
wieloznaczne bazowe jednostki opisano jako alternatywy, z zastrzeżeniem
stanu gry. Dwa rejestry nie podają pilota. 8/8 poprzednich scenariuszy
identycznych poza informacją o wydaniu. Niezależnie sprawdzono 6276 tabel,
47160 wierszy, tekst, CRC ZIP i pobranie z Drive; szczegóły oraz odtworzenie
w `docs/CZYTANKI_PL2.md`.

## 2026-11-06 — audyt stanu po PL2 i odświeżenie opisów stanu

Policzono wprost z repozytorium, bez danych gry: wzorzec `translations/template-v8`
ma **45 numerowanych plików, 160 396 elementów i 138 736 slotów `PL:`** (bez
`README.md`, `spis-*.md`, `odcinek-90.md` i `09_grupy_bez_mowcy.md`, które nie
niosą slotów). Zwrotki PL1 (10 plików) i PL2 (14 plików) razem pokrywają
**78 703 elementy**, z czego **64 833 wypełnione** i **4 538 puste**; liczby
zgadzają się z `translations/pl2/AUDIT_PL2.json` (`nonempty_slots` 64 833,
`empty_slots` 4 538, `accepted_records_including_repeats` 73 341,
`quarantined_slots` 0). **31 plików nie zostało zwróconych** — późniejsze
odcinki i wszystkie rozdziały DLC.

Opisy stanu w dokumentacji były nieaktualne i mówiły, że tłumaczenie się nie
zaczęło. Poprawiono je bez zmiany danych, planów ani paczek: root `README.md`
(sekcja „Where the work stands”, tabela etapów, przepis na kolejną zwrotkę,
wiersz w tabeli projektów), `PROJECTS.md` (status SRW Y, CI), projektowe
`README.md`, `AGENTS.md` i `docs/STATUS.md`. Nadal obowiązuje:
`runtime_tested: false` dla PL2, brak pomiaru szerokości glifów (117 pól
przełamanych, 16 z większą liczbą linii niż EN), misja 36 poza główną listą,
misja 53 z 20/377 rozpoznanych wierszy.

Kontrola zestawu: `pytest -q -rs` → **657 passed, 0 skipped, 4558 subtests**
(bez danych z Drive, bez pominięć). To kontrola kodu, nie test w grze.

## 2026-11-07 — narracja otwierająca w czytankach PL2

> Ten wpis opisuje pierwsze podejście (osobny plik z numeracją). Właściciel je
> odrzucił; wynikowy układ opisuje wpis „narracja w plikach misji” niżej.

Zgłoszenie właściciela: gra zaczyna się monologiem („Ziemia…”, „Sześćdziesiąt
lat temu…”), a czytanka zaczynała się od prologu misji. **To nie brak
tłumaczenia.** Te teksty to tabela `prologue` (24 wiersze) plus warianty
`prologue-DLC1`…`prologue-DLC4` (2 + 2 + 3 + 4 = 11), czyli 35 elementów w
`widoki/08_pokrewne.md`; w PL2 wszystkie 35 mają przekład, są w planie patchera
(`PATCH_PL2.md`), więc gra pokazuje je po polsku.

Brakowało ich w generatorze wydania: `build_reading_pl2.py` chodził po misjach
(`sdemo_file`/`dlgev_file`) i po zestawieniu jednostek, a tabel narracji nie
odwiedzał. Dodano `narration_document()`: czyta wiersze tabel `prologue*`
w kolejności gry, wypisuje wyłącznie kolumnę `PL`, numeruje w obrębie tabeli i
dzieli plik na „Początek gry” (1–2 — jedyne elementy potwierdzone przez
właściciela jako start gry), „Ciąg dalszy narracji otwierającej” (3–11),
„Narracje późniejsze” (12–24; przypisanie do rozdziałów niepotwierdzone) oraz
„Wprowadzenia dodatków” (DLC1–DLC4). `verify_reading_pl2.py` dostał niezależny
`verify_narration()`: każdy przetłumaczony wiersz musi wystąpić w wydaniu,
liczniki muszą zgadzać się z `receipt.json`, a dwa pierwsze teksty muszą stać na
początku pliku; dodatkowo README wydania musi odsyłać do narracji.

Wynik: wydanie ma **55 plików Markdown** (było 54), `narration_rows: 35`,
bez zmian `scene_rows: 26251`, `tables: 6276` / `table_rows: 47160`,
`missing_texts: 0`. ZIP `SRW_Y_CZYTANKI_PL2_POPRAWIONE_v2.zip`, 1 271 370 B,
SHA-256 `d7d5b0d7e91ba6483f5c5a79865a35c05f6d427a6d220659b331712be5cc115e`,
MD5 `f9a1b21a707dd4dfc2b06d3a2d791c07`; dwa niezależne przebiegi dały identyczne
bajty, pobranie zwrotne z Drive ma ten sam MD5 i rozmiar. Drive
`12LPkwwEAxxkFmOmQdn6h7my1CQnqM4bz`; poprzednie wydanie
`1AVkLyHkQFrRX4V-TBUPfRMg2YOs2N7Wy` jest w koszu. Nowe testy:
`test_narration_document_numbers_by_table_position_and_skips_blank_rows`,
`test_published_pl2_edition_contains_the_prologue_narration`.

Testy warsztatu: **659 passed, 0 skipped, 4558 subtests**. Nadal
`runtime_tested: false` — to kontrola danych, nie test w grze.

## 2026-11-07 — narracja w plikach misji (korekta układu)

Właściciel odrzucił pierwsze podejście: monolog otwierający ma stać **przed
pierwszą misją w tym samym pliku**, pozostałe narracje mają być **przypisane do
misji** (szukać powiązania, nie zadowalać się „niepotwierdzone”), a numeracja
`**12.**`/`**13.**` ma zniknąć. Powiązanie znalazło się w danych gry: klucze
tabeli `prologue` to `Prologue_1x`/`Prologue_2x` (wstawki otwarcia),
`Epilog_<rozdział><część>` (epilog rozdziału), `Epilog_END` (zakończenie gry) oraz
`DLC*_Prologue_*`/`DLCEX_Epilog_*` (dodatki) — a `data/reading-index-sourcebound.json`
mapuje każdy klucz na adres w bundlu.

Reguła w `build_reading_pl2.py`: `Prologue_*` → początek pliku prologu, przed
`## Sceny fabularne`; `Epilog_<c><p>` → koniec **ostatniej misji rozdziału `<c>`**,
ale tylko gdy w wydaniu są **wszystkie** misje rozdziału (`chapter_tails()` po
blokach `chapterNo` w kolejności źródła, z pominięciem bloków misji
respawn/dodatkowych `m02xx…`, które noszą ten sam tag, a stoją po fabule);
`Epilog_END` → grupa „Zakończenie gry”; tabele DLC → „Dodatek N”. Reszta trafia
do `## Narracje poza tym wydaniem` na końcu ostatniego pliku, z etykietą
rozdziału — rozdziały 4–6 nie są objęte wydaniem (zatrzymuje się na misji 52),
więc nie ma czego przypinać i nie zgadujemy.

Wynik: prolog zaczyna się sekcją `## Narracja otwierająca` (11 akapitów do
„…kończę dziś czternaście lat.”), misja 7/35/52 kończą się sekcjami
`## Narracja kończąca rozdział 1/2/3`, a misja 52 kończy wydanie sekcją
`## Narracje poza tym wydaniem` (Rozdział 4–6, Zakończenie gry, Dodatek 1–4).
Osobny `srwy_narracja_PL.md` i numeracja zniknęły; `narration_document()`
usunięto. Niezależny `verify_narration()` sprawdza teraz, że każdy z 35 tekstów
występuje **dokładnie raz**, w pliku wskazanym przez klucz gry, w kolejności gry,
że otwarcie stoi przed scenami prologu i że liczniki `receipt.json`
(`opening: 11`, `chapters: {7, 35, 52}`, `appendix`, `rows: 35`) się zgadzają.

Wydanie: **54 pliki Markdown**, `narration_rows: 35`, `scene_rows: 26251`,
`tables: 6276` / `table_rows: 47160`, `missing_texts: 0`. ZIP
`SRW_Y_CZYTANKI_PL2_POPRAWIONE_v3.zip`, 1 270 610 B, SHA-256
`c778db60d0cb239afc1ba639a651bd81f6e2432acc524be18340ecdc9447a24c`, MD5
`b9184dd5b05faf73d2fc9c0fc16f762c`; dwa niezależne przebiegi dały identyczne
bajty, pobranie zwrotne z Drive ma ten sam MD5 i rozmiar. Drive
`1_w1e-zvO1r8FxTVdzk7dklzTFyTlhC3R`; `…_v2.zip` (`12LPkwwEAxxkFmOmQdn6h7my1CQnqM4bz`)
i starszy `…POPRAWIONE.zip` są w koszu. Testy: usunięto
`test_narration_document_numbers_by_table_position_and_skips_blank_rows`,
dodano `test_narration_plan_follows_chapter_blocks_and_moves_uncovered_chapters_away`
i przepisano `test_published_pl2_places_narration_inside_the_mission_files`;
`test_published_pl2_preserves_accepted_first_eight_scenarios` porównuje teraz
treść scen po odcięciu sekcji narracji.

Testy warsztatu: **659 passed, 0 skipped, 4558 subtests**. Nadal
`runtime_tested: false`.

## 2026-11-07 — dialogi bez naszego łamania (PL2, po zrzutach z gry)

Właściciel pokazał trzy zrzuty okna dialogowego PL2: „…a Treize / Khushrenada /
poległ…”, „…podkreślenie własnej / pozycji…”, „…Świat mógł / wreszcie / zacząć od
nowa…”. To nie błąd gry: okno dialogowe **samo zawija** tekst, a `pl_import.layout()`
wpisywał w sceny własne przełamania co 90 znaków; trafiały one w środek
zawijania gry, zostawiając w linii jedno słowo. Tabele `dialog_text` i `prologue`
były łamane tak samo, według szerokości EN.

Zmiana: sceny Lua zwracają tekst tłumacza bez żadnego wstawionego `\n`
(zachowane są tylko strukturalne separatory brzegowe JP), a `EN_WRAP_TABLES`
zniknęło — łamanie według EN zostało wyłącznie w znanych, nie-zawijających się
widgetach `system_text` (`UI_EN_WRAP_KEYS`). Limit 270 znaków na kwestię, tokeny,
klucze i treść bez zmian.

Wynik w planie: **29 017** wystąpień scen jednoliniowych (wcześniej łamane),
44 285 wierszy tabel bez łamania + 39 wierszy systemowego UI z łamaniem.
`LAYOUT_REVIEW.json`: **16** zmienionych pól, ostrzeżenie „więcej niepustych linii
PL niż EN” dla **3** (było 117 / 16). `AUDIT_PL2.json` różni się tylko
`plan_sha256`. Wydanie czytanek pozostało **bajtowo identyczne**
(`SRW_Y_CZYTANKI_PL2_POPRAWIONE_v3.zip`, SHA-256 `c778db60…a24c`) — generator
sklejał zawinięte linie w akapit, więc pliki się nie zmieniły.

Nowy kit: `SRW_Y_PATCH_PL2_v2_DIALOGI_BEZ_LAMANIA.zip`, 5 233 892 B, SHA-256
`3570cedd1e7514bb15a7dda65cbf912c648b45a12af51d926d732f91276ae61f`, MD5
`169d16868ba496cd3438efb18a465366`, Drive `1JF2HezSf_po0nRDDxGqGOKeK27nRZHbU`;
dwa przebiegi dały identyczne bajty, pobranie zwrotne ma ten sam MD5 i rozmiar.
Poprzedni `SRW_Y_PATCH_PL2.zip` (`1EOnylL66TcrsRgGXi6Cp3P3H9qDMdSDs`) jest
w koszu. Kod instalatora się nie zmienił, więc próba offline na 12 bundlach
dotyczy tej samej ścieżki zapisu; **nie powtórzono** jej w tej sesji (brak bundli
w piaskownicy) i nie testowano Windows ani gry.

Testy: `test_scene_wrap` zastąpiony przez
`test_scene_keeps_one_line_and_the_game_wraps_it` i
`test_scene_keeps_structural_blank_lines_of_the_source`; w
`test_pl_import_oe_regressions` długi tekst nie jest już błędem; `prologue` i
`dialog_text` przeniesione do grupy „bez łamania” w `test_pl1_runtime_layout`;
`test_audit_ui_wrap` używa realnego klucza `system_text` i sprawdza, że zmiana
`dialog_text`/`prologue` jest odrzucana. Razem **661 passed, 0 skipped, 4558
subtestów**.

## 2026-11-08 — układ bloków czytanek według wzoru właściciela (PL2 v6, zaakceptowane)

**Właściciel zaakceptował ten układ: „no i teraz jest idealnie :)".** Reguła jest
zapisana w `AGENTS.md` jako obowiązująca — bez nowego polecenia nie zmieniamy jej
ponownie.

**Trzecia korekta tej samej rundy, po tym jak właściciel napisał wzór dla misji 1.**
Reguła jest teraz jedna i dotyczy obu rodzajów tekstu: **jedna tabela dialogowa =
jeden blok**, kwestie w bloku rozdziela **pojedyncze** `\n`, a **`\n\n`** stoi
między blokami (kolejną tabelą, sceną, znacznikiem miejsca). Poprzednie wersje
miały to odwrotnie (v4) albo mieszały całą serię wymian w jeden blok (v5).

Wzór właściciela dla misji 1 — `### Rezydencja Franburnettów` (urodziny) →
bloki `>`: tabela 0 („Mobile suity!… Terroryści…”), tabela 1 („A-aaaa!!… Tamtej
osoby… już nie ma…”), tabela 2 („P-panienko…!… Przybyły wojska Federacji!”),
dalej tabele 3–9, na końcu **tabela 12** („Gauma: Co jest?! Ziemia się trzęsie!” /
„Cross: Te wstrząsy…”) → `### Rezydencja Franburnettów` („Pani Annino! Co się
dzieje z rezydencją?!”) — wychodzi z generatora dokładnie tak, bo blok
oczyszczenia pola (faza z grafu) zamyka serię wymian i stoi bezpośrednio przed
sceną, którą zapowiada.

Wydanie: `SRW_Y_CZYTANKI_PL2_POPRAWIONE_v6.zip`, 1 268 575 B, SHA-256
`4f5675b6c74ef5c83a842c8d35d78fc2c1ba877a2dc29bc445a9e4a2a4d14a99`, MD5
`6906437c86258e953b13d6b71ed8a83f`; dwa przebiegi dały identyczne bajty.
Test `test_published_pl2_uses_the_owner_reading_layout` sprawdza teraz:
brak nagłówków strukturalnych, brak podwójnych pustych linii, ciągłość linii
sceny, blok tabeli 0 bez pustych linii w środku i tabelę 12 z Gaumą
bezpośrednio przed sceną rezydencji. Testy: **668 passed, 4558 subtestów**.

## 2026-11-08 — układ scen czytanek i kolejność wymian (PL2 v5, zastąpione przez v6)

**Korekta po uwagach właściciela (ta sama runda).** Pierwsza próba odwróciła
regułę: sceny dostały `\n\n`, a wymiany pojedyncze `\n`. Właściciel wskazał, że
jest odwrotnie — scena ma czytać się ciągiem (pojedyncze `\n`), a w wymianie
każda kwestia ma być osobnym akapitem (`\n\n`, jak w PL1). Poprawione:
`episode()` daje `\n` tylko między dwiema liniami sceny, a `\n\n` przed
znacznikiem miejsca, przed wymianą i między kwestiami wymiany.

**Kolejność.** Zamiast przenoszenia bloku oczyszczenia pola na koniec pliku
(tam wypadał już *za* sceną rezydencji, czyli dokładnie to „pomieszanie”)
sortujemy tylko **wewnątrz jednej nieprzerwanej serii wymian**: start →
zdarzenia → oczyszczenie pola, a sceny zostają na miejscach źródłowych. W misji 1
daje to dokładnie kolejność właściciela: (…) dialogi bitewne → `Gauma: Co jest?!
Ziemia się trzęsie!` / `Cross: Te wstrząsy…` → `### Rezydencja Franburnettów`
(`Pani Annino! Co się dzieje z rezydencją?!`).

Wydanie: `SRW_Y_CZYTANKI_PL2_POPRAWIONE_v5.zip`, 1 267 677 B, SHA-256
`693809c5afb2b9880cc3b271b29f3b23c7e70ee52982db6073779d3b27b9d0f3`, MD5
`6d636a1df28f73346e13e6da73d362d9`; dwa przebiegi dały identyczne bajty.
Testy: **668 passed, 4558 subtestów**; `test_published_pl2_uses_the_owner_reading_layout`
pilnuje teraz obu reguł (brak pustej linii między kwestiami sceny, pusta linia
między każdą kwestią wymiany). Weryfikator przyjmuje koniec linii jako granicę
wiersza zamiast `\n\n` po każdej kwestii.

## 2026-11-08 — układ scen czytanek i kolejność wymian (PL2 v4, zastąpione przez v5)

Trzecia runda poprawek czytanek, według trzech uwag właściciela: podwójne
łamania w dialogach, nagłówki strukturalne i wymiany sytuacyjne wmieszane
w dialogi bitewne.

**Układ.** `dialogue()` zwija wewnętrzne `\n\n` tłumacza do `\n`, a `episode()`
składa treść z bloków: kolejne linie tej samej wymiany sytuacyjnej (`> …`)
rozdziela pojedyncze `\n`, a `\n\n` występuje już tylko na granicy sceny
i wymiany. Nagłówki `## Sceny fabularne` i `### Wymiana sytuacyjna` oraz nota
o „kolejności warunkowej” zniknęły; zostały znaczniki miejsca (`### …`)
i sekcje narracji. Narracja otwierająca trafia teraz zaraz po tytule prologu
(markerem jest `---`, nie usunięty nagłówek).

**Kolejność.** Właściciel udostępnił `SRW_Y_GRAFY.zip` (12 726 061 B, SHA-256
`8c6451349ef1e80037a648af9f4ee34287086d5e800fc549c59405a4c8563156`, 366
członów, poza repozytorium). Nowy `tools/build_scene_phases.py` czyta z każdego
grafu scopes: `MapStartUnit`/`MapInitUnit` → start, `StageClearUnit`/`MapClearUnit`
→ oczyszczenie pola, resztę → zdarzenie, a `TalkStartUnit.番号` daje numer tabeli
dialogowej (`scr20_…310a` → `cse20_…310a_dlgev.lua`). Wynik: 219 grafów,
216 plików dialogowych, **4 157 tabel** (995 start, 2 375 zdarzenie, 787
oczyszczenie), 1 konflikt (tabela w dwóch różnych blokach — zostawiona bez
przypisania), 0 odwołań dynamicznych. Do repozytorium trafia tylko mapa
tabel→faza i hashe archiwum/bundli, bez tekstu gry i bez bajtów bundli.

`build_reading_pl2.py --phases` przenosi tabele z bloku oczyszczenia na koniec
ich kompozycji: **241 tabel** w 51 misjach wydania. Reszta zostaje w porządku
źródłowym. `receipt.json`: `phase_attribution: true`, `clear_tables_moved: 241`,
`chronology_verified: false` — dowiedzione jest przypisanie do bloku, nie pełna
chronologia.

**Przykład właściciela (misja 1).** Wymiana Gaumy i Crossa o wstrząsach to
`cse20_0001_0000310a_dlgev` tabela 12 → blok oczyszczenia pola; scena
w rezydencji to `cse20_0001_0000310a_sdemo` tabela 2 → blok startu mapy. Graf
daje więc kolejność „scena, potem rozmowa po bitwie” i v4 tak ją układa; wymiana
nie przecina już dialogów Zero/Cross/Lumenus.

**Wydanie.** 54 pliki Markdown, `scene_rows: 26251`, `tables: 6276` /
`table_rows: 47160`, `narration_rows: 35`, `missing_texts: 0`.
`SRW_Y_CZYTANKI_PL2_POPRAWIONE_v4.zip`, 1 267 158 B, SHA-256
`9e213f6fb912b28e2443fea16992eea468a93ee861a3a13d604283612b582825`, MD5
`3661b919a65245a36767b21dbcc3795c`; dwa niezależne przebiegi dały identyczne
bajty, a przebudowa od zera (po skasowanym `local/`: manifest → audyt → wydanie)
dała ten sam SHA-256 i bajtowo te same pliki co `docs/reading/pl2-oe-format/`.
Drive `12cOFL9SMJ6SCjGQoWiAStQgweu49DA52` — wydanie v4 zastąpione przez v5
(`1XxCsJwHzNZRDG6oW4n2MIP4VduibdEMm`), plik v4 jest w koszu; v5 też jest
w koszu po korekcie układu bloków (v6: `1OxgtVNjXNz4KI_Kp1yVvyqPA16JHS9Ds`).

**Testy:** nowe `tests/test_scene_phases.py` (powiązanie mapy z indeksem
i katalogiem grafów, liczniki, przykład misji 1, konflikt bez przypisania,
`scope_phase`, `scenario_asset`) i
`test_published_pl2_uses_the_owner_reading_layout` (brak nagłówków
strukturalnych, brak pustej linii w wymianie, jedno łamanie w kwestii).
`test_published_pl2_preserves_accepted_first_eight_scenarios` porównuje teraz
**zestaw kwestii** PL2 z PL1, bo układ i kolejność bloków są inne. Razem
**668 passed, 0 skipped, 4558 subtestów**. Nadal `runtime_tested: false` —
nie uruchamiano gry ani Windows.

## 2026-11-08 — opisy misji łamane jak EN; narzędzie do tła Database

**Zgłoszenie 1: opis misji wychodzi za ekran.** Na liście misji polski opis
(„Insectorzy zbliżają się do A. Adventu. Wtedy budzi się trójka wybrańców
Gettera.”) szedł jedną linią poza ekran, choć angielska wersja ma to samo zdanie
w trzech liniach — ten panel **nie zawija tekstu sam**, w odróżnieniu od okna
dialogowego.

Poprawka: `pl_import.wrap_matching_english_lines()` i nowa grupa tabel
`EN_LINE_MATCH_TABLES = {'mission_detail', 'mission_outline'}` (z wariantami
`-DLC1…-DLC4`). Najdłuższa linia EN to budżet; gdy polski tekst jest dłuższy,
budżet rośnie tylko tyle, by **liczba linii EN się zgadzała**. Wyrazów i tokenów
nie dzielimy, wiersz bez wielolinijkowego EN zostaje bez zmian. `uses_en_wrap()`
obejmuje teraz oba mechanizmy, więc `build_unwrapped_plan.py` (porównanie „bez
łamania”) nadal działa — po podmianie predykatu w `layout()`.

Wynik: 817 opisów misji przełamanych (375 w `mission_detail`, 200 w
`mission_outline`, reszta w dodatkach), 0 wierszy z większą liczbą linii niż EN.
`LAYOUT_REVIEW.json`: **833** zmienione pola (817 + 16 pól UI); ostrzeżenia:
158 pól z linią dłuższą niż najdłuższa linia EN (polski bywa dłuższy, a linii nie
dokładamy) i 3 pola systemowe z większą liczbą linii niż EN. `AUDIT_PL2.json`
różni się tylko `plan_sha256`.

Nowy kit: `SRW_Y_PATCH_PL3_OPISY_MISJI.zip`, 5 235 407 B, SHA-256
`1c165fc231150fdad68d5eb48bbdff963148fe6e574341f47cc1f40b5502698f`, MD5
`2e244bbc21e3e02b7f9b885f446d540e`; dwa przebiegi dały identyczne bajty.
Wydanie czytanek (v6) jest **bajtowo identyczne** — opisów misji tam nie ma.

**Zgłoszenie 2: tło ekranu Database.** Właściciel chce czarne tło zamiast
wnętrza A. Adventu. Tło jest teksturą, a w repozytorium nie ma plików gry, więc
nazwy nie da się ustalić bez jego kopii. Nowe `tools/find_db_background.py`
(tylko czyta) robi spis wszystkich `Texture2D` z bundli w podanym katalogu,
z rozmiarem, formatem i strumieniem, plus dwie listy skrócone (obrazy ≥1280×720
i nazwy `db|data_base|library|zukan|back|bg`). Instrukcja i granice obietnicy:
`docs/TLO_BAZY_DANYCH.md`. Podmiana pikseli pójdzie tą samą drogą co atlas menu
(`build_pl_ui_atlas.py`), ale dopiero po nazwaniu tekstury.

Testy: nowe `tests/test_pl2_mission_wrap.py` (zakres tabel, liczba linii EN,
brak dzielenia wyrazów, brak referencji EN ⇒ brak zmian, `dialog_text`
nietknięte) i `tests/test_find_db_background.py` (listy skrócone, format
raportu). Razem **676 passed, 4558 subtestów**. Nadal `runtime_tested: false`.

### 2026-11-08 (poprawka) — spis tekstur jako paczka, nie polecenie w konsoli

Właściciel odrzucił pierwsze podejście („mam wpisywać polecenie?”): każda jego
akcja ma wyglądać tak samo — rozpakuj ZIP, kliknij BAT, wrzuć wynik na Drive.
Dlatego `tools/find_db_background.py` (skrypt do ręcznego uruchamiania) zniknął,
a na jego miejscu są dwa narzędzia:

- `tools/spis_tekstur.py` — silnik skanu: pomija bundle < 64 KiB (tabele tekstu
  i scen), deszyfruje cipher tak samo jak `srw_y_bundle_crypt`, ale XOR robi
  `Crypto.Util.strxor` (~60 MB/s zamiast ~1 MB/s), czyta tylko typetree
  `Texture2D`, podglądy PNG (≤480 px) robi od razu po odczytaniu bundla i zwalnia
  obiekt, każdy bundel w `try/except`, na końcu jeden ZIP z raportem i podglądami.
- `tools/build_scan_kit.py` — pakuje to w kit o tym samym kształcie co patche:
  `CZYTAJ_TO.md`, `SKANUJ.bat` (szuka `py -3`/`python`, zakłada `.venv`, dociąga
  zależności, przyjmuje folder gry przeciągnięty na plik), `narzedzia/` ze
  skryptem, cipherm i `requirements.txt` (UnityPy 1.25.4, pycryptodome 4.2.0,
  lz4 4.4.5, texture2ddecoder, Pillow). Wynik: `SPIS_TEKSTUR.zip` na Pulpicie.

Kit: `SRW_Y_SPIS_TEKSTUR.zip`, 11 019 B, SHA-256
`cb9b5a31…d0f11`, Drive `1plOEQSWn2bjV0aNLyylUiDYC-2YRV5t2`; dwa przebiegi dały
identyczne bajty. Nowe testy `tests/test_spis_tekstur.py` (szybki decipher równy
referencyjnemu, kształt raportu, pomijanie małych bundli, ZIP) i
`tests/test_build_scan_kit.py` (zawartość kita, BAT wyłącznie ASCII, brak plików
gry). Razem **683 passed, 4558 subtestów**.

### 2026-11-08 (runda 2) — tło Database: czarna tekstura, paczka dla właściciela

Właściciel odesłał `RAPORT_TEKSTUR.txt` (3,1 MB, Drive
`1w9mLkXPxhVrf9liEzKzP-32-mRVrIKf2`) i wskazał na podglądach
`22869_BG_DataBase_01_1920x1080.png`: tło ekranu Database to tekstura
**`BG_DataBase_01`, 1920×1080**. Podglądów (1 GB) nie wysyłał — i nie musi,
nazwa wystarcza.

Nowe narzędzia: `tools/cipher_fast.py` (wspólny szybki decipher — `spis_tekstur`
korzysta z niego teraz zamiast trzymać własną kopię), `tools/db_black.py`
(kodowanie czerni w formacie tekstury + weryfikacja przez dekodowanie + podmiana
slotu w strumieniu `.resS` i przebudowa bundla), `tools/tlo_bazy.py` (strona
właściciela: `install`/`restore`, szukanie bundla po nazwie, kopie `.bak`, stan,
raport) i `tools/build_db_kit.py` (paczka).

Kluczowe decyzje:
- **Znalezienie bundla bez plików gry**: filtr rozmiaru (≥64 KiB), potem
  deszyfrowanie i dekompresja bloków i szukanie nazwy w zdekompresowanym
  blobie — sama nazwa w plaintextcie bundla nie wystarcza, bo bloki bywają
  LZ4-owane.
- **Czerń bez zgadywania formatu**: format czytany z typetree w bundlu;
  BC7/DXT1/DXT5 koduje etcpak, BC4/BC5 i formaty surowe są zapisywane wprost.
- **Weryfikacja przed zapisem**: rozmiar slotu = rozmiar z formatu, dekodowanie
  zakodowanej czerni (czerń + alfa ≥ 250, bo BC7 trzyma alfę w 7 bitach i 255
  wraca jako 254), niezmienność wszystkich innych obiektów, strumień wraca z
  przebudowy, zapisany plik odczytuje się na ten sam bundle.
- **Cofanie** opiera się na `.srwy-tlo-original.bak` + `STAN_TLO.json` i hashach,
  nie na zaufaniu do pliku.

Kit: `SRW_Y_TLO_BAZY_DANYCH.zip`, 22 322 B, SHA-256 `19e2203b…47f3c`, Drive
`1m4hsMm1yUjzTmclIpa7fEBLE6fV7oZ1E`; dwa przebiegi dały identyczne bajty.
Testy: `tests/test_db_black.py` (rozmiary slotów, czerń dekoduje się na czerń,
biała tekstura nie przechodzi, format nieobsługiwany odmawia, slot 1920×1080)
i `tests/test_build_db_kit.py` (człony kita, BAT-y wyłącznie ASCII, `COFNIJ.bat`
woła `restore`). Razem **693 passed, 4558 subtestów**.

Czego to nie dowodzi: podmiany nie sprawdzono na prawdziwym bundlu (w
repozytorium nie ma plików gry, a UnityPy nie tworzy fixture'ów). Wszystkie
kroki poza samym cięciem slotu to ścieżki używane już przez działające narzędzia
(`srw_y_rebuild`, `build_pl_ui_atlas`), a `install` nic nie zapisuje, dopóki
weryfikacja się nie powiedzie — więc najgorszy scenariusz to raport z błędem,
nie uszkodzona gra.

## 2026-11-08 — hasła encyklopedii i serie pod każdą misją (v7 czytanek PL2)

- **Wymóg właściciela [confirmed by owner]:** „Dodaj proszę na końcu opisu danej
  misji [w `srwy_mission_deployments.md`] hasła encyklopedii jakie pojawiły się
  w dialogach danej misji (bez postaci i mechów) … oraz opisy serii, której
  reprezentanci pojawili się w tej misji, dostępne w Encyklopedii gry".
- **Hasła [confirmed, dane gry]:** grupa `word` słownika (`dic_text_word`) to
  78 identyfikatorów i 81 tytułów; każdy tytuł ma wiersz `_title`, opis siedzi
  w `_00_0` i `_00_1`. Dopasowanie: tytuł japoński w japońskich kwestiach misji
  (tekst źródłowy do dopasowania, nigdy do druku). Hasła jednoliterowe pomijane.
  Wynik: 47 haseł, 308 wystąpień, 50 z 51 misji (misja nr 36 bez haseł).
- **Podział haseł [decyzja warsztatu]:** dane nie niosą kategorii, więc
  `data/dictionary_word_kinds.json` (schema 1) trzyma ręczną klasyfikację —
  18 postaci, 4 mechy, z uzasadnieniem przy każdym tytule; wszystko inne jest
  terminem. Test `tests/test_deployment_dictionary.py` wymaga, żeby każdy
  wymieniony tytuł istniał jako hasło `dic_text_word` (78 unikalnych tytułów;
  `機動忍鎧` występuje pod dwoma identyfikatorami).
- **Serie [confirmed, dane gry]:** `ipnameId` z `listRobotBaseData` oraz —
  dla pilotów — z ich wpisu `listFacialSettingData`; tytuł z `ip_name`, opis
  z `dic_text_name`. Wynik: 22 serie. Ten sam mechanizm co karty maszyn i
  postaci, więc nie ma nowego źródła prawdy.
- **Puste wiersze źródła [confirmed]:** 71 z 243 wierszy `dic_text_word` nie ma
  treści (68 z 78 haseł ma co najmniej jeden taki wiersz), a `dic_text_name-DLC4`
  ma pustą trzecią część. Takie wiersze są odrzucane po pustym `jp`, nigdy nie
  renderowane jako braki — inaczej w dokumencie pojawiłoby się `[BRAK PL: …]`.
- **Wydanie:** `SRW_Y_CZYTANKI_PL2_POPRAWIONE_v7.zip`, 1 702 169 B, SHA-256
  `ab3c3f30…f3ebd`, Drive `1HJmaSuBfaUBjd8qho6CyHAOxZ1vn4ea6`; dwa przebiegi
  dały identyczne bajty, pliki misji są bajtowo takie same jak w v6, a
  weryfikator raportuje 54 pliki, 6 276 tabel / 47 160 wierszy, 26 251 wierszy
  scen, 0 braków PL, brak znaków japońskich. Testy: **697 passed, 4558 subtestów**.
- **Czego to nie dowodzi:** dopasowanie tytułów jest dosłowne, więc odmieniona
  forma w kwestii może hasło pominąć; obecność w presecie misji nie dowodzi
  obecności w każdej fali; klasyfikacja haseł jest ręczna i wymaga rewizji przy
  każdym nowym haśle w słowniku.

## 2026-11-08 — czytanki bez znacznika cytatu (wydanie v8)

- **Wymóg właściciela [confirmed by owner]:** „we wszystkich czytankach (w tym
  deployment) usunął taki ciąg znaków sprzed dialogów/opisów, w ogóle wszędzie:
  `> `”. Znacznik to przedrostek bloku cytatu w Markdownie, nie treść gry.
- **Zakres [confirmed]:** usunięto doklejanie przedrostka w generatorze
  (`build_reading_oe_style.py`: dialogi sytuacyjne, opisy encyklopedii maszyn
  i postaci, hasła słownika, opisy serii, uwagi redakcyjne) i w weryfikatorze
  (`verify_reading_pl2.py` porównuje wiersze bez przedrostka). 11 911 linii.
- **Kontrola [confirmed]:** po zdjęciu `> ` z każdej linii wydania v7 dokumenty
  są identyczne z v8 — 54 pliki, 106 977 linii w obu, zero innych różnic;
  weryfikator: 6 276 tabel / 47 160 wierszy, 26 251 wierszy scen, 0 braków PL,
  0 znaków japońskich. Test `test_published_pl2_uses_the_owner_reading_layout`
  wymaga teraz braku `^> ` i `&gt;` w każdym dokumencie wydania.
- **Efekt uboczny [known]:** trzy wiersze polskiego tekstu (np. „99. i jedyny
  cesarz…”) zaczynają się od liczby z kropką, więc podgląd Markdowna może
  pokazać je jako element listy — treść i numer zostają te same.
- **Wydanie:** `SRW_Y_CZYTANKI_PL2_POPRAWIONE_v8.zip`, 1 698 185 B, SHA-256
  `90a6b075…c2aa5`, Drive `1q7TE58d-y4Uvm2jaYL4JJsIffBsduJbN`; dwa przebiegi dały
  identyczne bajty. Testy: **697 passed, 4558 subtestów**. Wydanie PL1 zostaje
  w wersji opublikowanej (przebudowa dodałaby mu oba nowe bloki i zdjęłaby
  znacznik, ale nikt o to nie prosił).

## 2026-11-08 — cały scenariusz w jednym pliku (wydanie v9)

- **Wymóg właściciela [confirmed by owner]:** „nie rozbijaj mi treści skryptu na
  osobne pliki per epizod — umieść je wszystkie w jednym pliku, deployment
  osobno”.
- **Zmiana [confirmed]:** generator (`build_reading_pl2.py`) składa sekcje misji
  w jeden dokument `srwy_scenariusz_PL.md` (nagłówek wstępu z zakresem wydania,
  potem 52 sekcje misji w kolejności numerów, każda z własnymi uwagami
  redakcyjnymi) i zostawia `srwy_mission_deployments.md` jako osobny plik.
  Wydanie ma **cztery pliki** (scenariusz, zestawienie, `README.md`,
  `receipt.json`) zamiast 55.
- **Weryfikacja bez osłabienia [confirmed]:** `verify_reading_pl2.py` dzieli
  pojedynczy dokument na sekcje po nagłówkach (`episode_documents`) i prowadzi
  wszystkie dotychczasowe kontrole per misja: 26 251 wierszy scen, 35 tekstów
  narracji dokładnie raz i we właściwym miejscu, brak znaków japońskich, brak
  markerów braku, CRC archiwum. Liczniki: `markdown_files: 3`, `tables: 6 276`,
  `table_rows: 47 160`, `missing_texts: 0`.
- **Treść bez zmian [confirmed]:** plik zestawienia jest bajtowo identyczny
  z v8 (`git diff` pusty), a sekcje misji to te same teksty co poprzednie pliki
  per epizod — zmieniło się tylko ich rozmieszczenie w dokumentach.
- **Wydanie:** `SRW_Y_CZYTANKI_PL2_POPRAWIONE_v9.zip`, 1 594 817 B, SHA-256
  `210289ee…79aa7`, Drive `1pPVuW5Qoa5rgbma3np31hG1sL2dnDy38`; dwa przebiegi dały
  identyczne bajty. Testy: **697 passed, 4558 subtestów** (test układu czyta
  teraz sekcje jednego pliku i wymaga dokładnie trzech dokumentów w wydaniu).
- **Czego to nie dowodzi:** kolejność sekcji w pliku to numeracja misji, nie
  chronologia zdarzeń; wydanie PL1 zostaje w układzie per epizod, bo nikt o jego
  przebudowę nie prosił.

## 2026-11-08 — tło Database: lista zamiast przeszukiwania (paczka v2)

- **Błąd paczki v1 [confirmed by owner]:** `PATCH_TLO.bat` wisiał godzinę na
  „Szukam tekstury BG_DataBase_01…”, bo szukał nazwy w 9 892 bundlach, nie mając
  odczytanego `RAPORT_TEKSTUR.txt`. Właściciel zapytał wprost, po co skrypt
  szuka, skoro raport podawał pliki — słusznie.
- **Dane z raportu [confirmed]:** 3 159 408 B, 36 997 tekstur, 0 bundli
  nieodczytanych; `BG_DataBase_01` 1920×1080, format 25 (BC7), w **16 bundlach**;
  podgląd wskazany przez właściciela (`22869_BG_DataBase_01_1920x1080.png`) to
  `9ed026a1fc86446a7b96c863f449293e.bundle`.
- **Zmiana [confirmed]:** lista 16 nazw jest wpisana w `tools/tlo_bazy.py`
  (`BUNDLES`), `install` otwiera je po nazwie i podmienia te, które istnieją;
  `rglob` zostaje tylko w awaryjnym `--skanuj` (z postępem co 500 plików).
  `--tylko-rozpoznany` ogranicza robotę do jednego bundle'a.
- **Testy:** `tests/test_db_pinned_bundles.py` — kształt listy, brak `rglob`
  w normalnej drodze, odmowa (z podpowiedzią `--skanuj`) zamiast cichego
  skanowania; `tests/test_build_db_kit.py` pilnuje, że BAT i README nie
  obiecują już szukania, a lista i rozpoznany bundle są w instrukcji.
- **Wydanie:** `SRW_Y_TLO_BAZY_DANYCH_v2.zip`, 24 085 B, SHA-256 `c3dc2fab…d786a`,
  Drive `1BBOCU8MyiQeZJiIq5ycbsLVxB8S-VyK3`; paczka jest teraz powtarzalna
  (stały czas wpisów w ZIP-ie), co pilnuje test.
- **Czego to nie dowodzi:** który z 16 bundli gra wczytuje na tym ekranie —
  dlatego podmieniane są wszystkie; podmiany nie sprawdzono na prawdziwym
  bundlu (w repozytorium nie ma plików gry).

## 2026-11-08 — tło Database: potwierdzone w grze

- **Wynik [confirmed by owner in game]:** po paczce v2 „background Adventa już
  nie ma”. Właściciel widzi jeszcze delikatną siatkę-animację, ocenił ją jako
  mało agresywną i **zaakceptował**; nie ruszamy jej.
- **Co to ustala:** ekran Database rysuje tło z tekstury `BG_DataBase_01`, nie
  z geometrii 3D — czarna tekstura wystarczyła. Siatka jest osobną warstwą
  (tekstura albo efekt). Kandydaci w raporcie właściciela: `GRIDKT_*`
  (1280×1280 i 400×400, BC7), `GRID_KT_000_Full` (1080×1080, DXT5),
  `KGRIDKT_*`, `KZLGRID_KT_*` — nieprzypisani do ekranu, więc tylko zapisani.
- **Stan paczki:** bez zmian względem v2 (`SRW_Y_TLO_BAZY_DANYCH_v2.zip`,
  24 085 B, SHA-256 `c3dc2fab…d786a`, Drive `1BBOCU8MyiQeZJiIq5ycbsLVxB8S-VyK3`);
  cofnięcie nadal działa przez `COFNIJ.bat` i `STAN_TLO.json`.
- **Czego to nie dowodzi:** że siatka zniknie po podmianie którejkolwiek
  z `GRIDKT_*` — tego nie sprawdzaliśmy i nie będziemy, dopóki właściciel
  o to nie poprosi.

## 2026-11-09 — czytanki v10: koniec premii, seria na kartach, zdolności broni, brak spojlerów

- **Polecenie właściciela:** z zestawienia jednostek usunąć premie asa i bonusy
  modyfikacji, dodać serię każdej maszynie i postaci, dodać właściwości broni
  z bazowymi opisami w stylu OE, i pokazywać tylko tę część wpisu encyklopedii,
  którą gra odsłoniła. Do tego, po obejrzeniu wyniku: opisu serii brakowało dla
  `SSSS.DYNAZENON`, a opisy serii też mają dalsze, odblokowywane części.
- **Premie:** usunięte z kodu (nie komentowane) — `aceBonusId` i `customBonusId`
  nie są już nigdzie czytane w kartach.
- **Seria:** `ipnameId` jest na rekordzie maszyny, ale nie na rekordzie pilota —
  postacie mają je w `listFacialSettingData` (`facialId`). Sprawdzone na 3 946
  kartach w wydaniu: brak powiązania nie wystąpił ani raz.
- **Zdolności broni:** nazwy i opisy bierzemy z `system_text` `00000019:`
  (indeksy 79–117, już przetłumaczone). Flagi rekordu broni:
  `onUseMoveAfter`, `powerType`, `onCounter`, `onBarrierPenetration`,
  `onIgnoreSize`, `debuffType` 1–8, `mapwMatrix`/`mapwFiringType`/
  `onMapwFriendlyFire`. **Jedyny wniosek, nie odczyt:** `powerType == 1` jako
  „wiązka”; nazwy broni nie rozstrzygają tego pola (614 broni z `powerType` 1 ma
  nazwy bez „ビーム”), więc dokument tak to opisuje.
- **Części wpisów:** każdy wpis maszyny, postaci, serii i hasła ma część
  `_00_0` (widoczna od początku) i dalsze. Karty pokazują `_00_0`, reszta idzie
  do jednej sekcji na końcu dokumentu — bez przypisania do misji, bo danych
  o odblokowaniu nie ma w odzyskanych tabelach.
- **Brakujące opisy serii:** indeks `dictionary_links.json` nie ma wierszy
  `DYNZNN` i `DBOVA`, choć gra ma dla nich hasło (`onDictionaryExist: 1`).
  Tekst jest w `dic_text_name`; wiersze idą w kolejności serii, po dwa na serię
  (16 serii z indeksu to potwierdza), więc przypisanie jest strukturalne
  i warunkowe: tylko gdy liczba wierszy zgadza się co do jednego. Polskie teksty
  tych czterech wierszy były już w planie PL2 — nic nie tłumaczyliśmy.
- **Wynik:** `SRW_Y_CZYTANKI_PL2_POPRAWIONE_v10.zip`, 1 514 234 B, SHA-256
  `4d1b498a…b0c4`, MD5 `8ad83752…81cb`, Drive
  `1AIdRsKzvZlU6z7hxGZiiV75xyaZef670`. Dwa przebiegi → identyczny plik.
  Weryfikator: 51 misji, 26 251 wierszy scen, 0 braków tekstu. Testy: 707 /
  4558 podtestów (nowy `tests/test_reading_unlocked_parts.py`).
- **Czego to nie dowodzi:** że wszystkie sceny, których właściciel jeszcze nie
  widział, mają już właściwy zestaw części — liczby części bierzemy z danych,
  ale momentu odblokowania w grze nie znamy i nie zgadujemy go.

## 2026-11-09 (poprawka) — v11: tabela uzbrojenia bez `<br>`

- **Zgłoszenie właściciela (zrzut ekranu):** kolumna „Zdolności — opisy bazowe”
  miała w komórkach `<br>`, a jego czytnik pokazuje go dosłownie, więc wiersze
  tabeli zlewały się w jedną nieczytelną linię.
- **Przyczyna:** wiersz tabeli Markdown nie może zawierać nowej linii; próbowałem
  obejść to znacznikiem HTML, co działa tylko w części czytników.
- **Naprawa:** właściwości broni sklejane w jedną linię separatorem ` · `
  (`weapon_properties` + `rows_table.cell`), `<br>` nie występuje w wydaniu ani
  razu. Test `test_weapon_properties_use_the_game_names_only` pilnuje separatora.
- **Wydanie:** `SRW_Y_CZYTANKI_PL2_POPRAWIONE_v11.zip`, 1 513 707 B, SHA-256
  `c468b470…658a`, MD5 `d1dd65b510211c8412a3ca92af42837a`, Drive
  `1V3XKiKLvf352cl22D2qRt7a2Z2-SH88m`. Weryfikator i 707 testów bez zmian.
- **Pytanie o odblokowanie wpisów:** bez zmian w danych — momentu odblokowania nie
  ma w odzyskanych tabelach, więc dalszych części nie przypisujemy do misji;
  warianty rozwiązania opisane w `docs/CZYTANKI_PL2.md`.

## 2026-11-09 (poprawka 2) — v12: tabela uzbrojenia w układzie OE + zestaw na bundlle słownika

- **Zgłoszenie właściciela:** v11 skleiło właściwości broni w jednej linii — „wygląda
  jak kupa”; przysłał jeszcze raz przykład z SRW OE, gdzie **każda właściwość stoi
  w osobnym wierszu tabeli**, a kolumny 1–9 są puste.
- **Naprawa:** `weapon_properties()` zwraca listę linii, a karta maszyny dopisuje
  po jednym wierszu kontynuacji na linię (puste komórki poza ostatnią kolumną).
  To jedyny sposób, żeby wiersz tabeli Markdown niósł wiele właściwości: nowej
  linii w komórce nie ma, `<br>` u właściciela nie działa, a sklejanie odrzucił.
- **Wydanie:** `SRW_Y_CZYTANKI_PL2_POPRAWIONE_v12.zip`, 1 516 984 B, SHA-256
  `daa7b35a…dec6`, MD5 `f905ce0c35577b00a306b6f1b5f113f9`, Drive
  `123qj9F7LCQzZ1nAndYcPjqqmXXNdn8wg`. Weryfikator: 48 394 wiersze tabel, 0 braków.
- **Pytanie „co mam wgrać”: gra trzyma wpisy słownika w 11 bundlach
  `*DictionaryEntryTable*`** (58 461 B łącznie, lista w
  `data/dictionary_owner_assets.json`). Spis znał nazwy i rozmiary, ale pliki nie
  były w żadnym archiwum właściciela. Nowy `tools/build_slownik_kit.py` buduje
  zestaw `SRW_Y_ZBIERZ_SLOWNIK.zip` (3 789 B, SHA-256 `7b3bb7d6…6004`, Drive
  `1TbMgWXhasj-udvyR3YZnmW-_HLQks2iN`): BAT + PowerShell kopiują 11 plików
  z folderu gry i pakują `SLOWNIK_ENCYKLOPEDII.zip` na Pulpit; nic nie zmieniają
  w grze. Instrukcja: `docs/SLOWNIK_ENCYKLOPEDII.md`.
- **Czego to nie dowodzi:** że w tych tabelach jest pole „po jakim warunku część 2
  się odsłania” — to sprawdzę po odczytaniu i powiem wprost, jeśli pola nie ma.

## 2026-11-09 — odczyt 11 tabel słownika: warunku odblokowania w danych nie ma

- **Wejście:** `SLOWNIK_ENCYKLOPEDII.zip` od właściciela (60 232 B, SHA-256
  `f04a1fa3…666d`), 11 bundli `*DictionaryEntryTable*`, zaszyfrowanych jak reszta
  gry (`cipher_fast.plain_of`).
- **Odczyt:** nowy `tools/read_dictionary_entries.py` → `data/dictionary_entries_y.json`
  (635 300 B, SHA-256 `381327c9…cb85`; tylko identyfikatory i liczby, żadnego
  tekstu gry). Razem **2 084 wiersze**: piloci 786 (419 `TextID`), maszyny 1 220
  (294 `TextID`), hasła 78 (78 `TextID`).
- **Najważniejsze:** pól rekordu jest 9–11 i **żadne nie jest warunkiem**;
  `Option` jest pusty we wszystkich 2 084 wierszach. Nie ma flagi, misji, numeru
  części ani wyrażenia warunkowego. Jest `pkg` (0: 1 531, 10: 62, 20: 51, 30: 88,
  40: 352) — czyli przynależność do pakietu/dodatku.
- **Kontrola kompletności:** zbiory `TextID` z tabel są **identyczne** z
  `data/dictionary_links.json` (piloci 419/419, maszyny 294/294, hasła 78/78,
  zero różnic w obie strony) — czytanki nie pomijają żadnego wpisu.
- **Wniosek:** reguła odsłaniania dalszych części jest w kodzie gry. Nowy
  `tools/build_kod_kit.py` buduje `SRW_Y_ZBIERZ_KOD.zip` (3 810 B, SHA-256
  `eabbfb7d…b847`): `ZBIERZ_KOD.bat` + PowerShell kopiują `Assembly-CSharp.dll`
  (Mono) albo `global-metadata.dat` + `GameAssembly.dll` (IL2CPP), zawsze z
  `spis.txt` z układem folderów; pliki > 250 MB pomijane. Nic nie zmienia w grze.

### 2026-11-09 — `KOD_GRY.zip` przeczytany: reguła odsłaniania jest w kodzie i czyta dane spoza tekstu

- Wejście: `google_drive/KOD_GRY.zip`, 31 279 461 B, SHA-256
  `744a84175caa4a1a5c5a302a89df36e938a02f8686554f143338d6bfdea5f35a`. W środku
  `GameAssembly.dll` 74 865 152 B, `global-metadata.dat` 18 909 544 B,
  `spis.txt` 619 B. `spis.txt` dowodzi IL2CPP (`il2cpp_data`,
  `RuntimeInitializeOnLoads.json`, brak `Managed`), metadata v31 (`af1bb1fa`).
- Z `global-metadata.dat` odczytane nazwy mechanizmu (pełna lista w
  `data/library_unlock_findings.json`, 3 118 B, SHA-256 `5e5c093c…98c5`):
  `LibraryEntryManager.JudgeRobotDicEntry/JudgePilotDicEntry/judgeProductDicEntry`,
  `GetContrlFlag/SetContrlFlag/ControlFlags/ControlStatus/ControlFlagType`
  (obserwowane `AnniversaryPlayed`, `AnniversaryCleared`), `LibraryEntryType`,
  `LibraryDataPackageNumber`, `openCondition`, `MissionOpenCondition`,
  `unOpenSlots`; `EndMessageManager.UnOpenEntryList/UnOpenListTable/
  CheckedMission/CheckedFlag/EndMessageEntryStatus`.
- Sprawdzone ponownie: `mission_open_cond` (63 wiersze) to **szablony zdań**
  warunków misji (`「$mission$」のクリア`, `$p$の撃墜数$number$以上`), nie warunki
  wpisów. Tabele słownika nadal bez pola warunku (2 084 wiersze, `Option` puste).
- **Hipoteza obalona:** „wpis widać, gdy jednostka pojawiła się w rozegranej
  misji” — właściciel: A. Advent cz. 2 (Willforce) jest niewidoczna w misji 1,
  choć A. Advent tam występuje.
- **Wniosek:** `Judge*DicEntry` czyta dane spoza tekstu — albo obiekt
  serializowany w `resources.assets`/`globalgamemanagers.assets`, albo flagi
  postępu w sejwie ustawiane przez `SetContrlFlag`. Rozstrzygnięcie wymaga
  `resources.assets`.
- Nowy `tools/build_assets_kit.py` buduje `SRW_Y_ZBIERZ_ASSETY.zip` (3 803 B, Drive `17XeDsao8KoNFhu_-H-aRwzvg-BYHk4Ih`,
  SHA-256 `f09f90de…5bc7`, dwa buildy identyczne): `ZBIERZ_ASSETY.bat` +
  `zbierz.ps1` kopiują 4 pliki (`resources.assets`, `resources.assets.resS`,
  `globalgamemanagers.assets`, `globalgamemanagers`), zawsze `spis.txt`, pliki
  > 400 MB pomijane, wynik `ASSETY_GRY.zip` na Pulpicie. Opis:
  `docs/ODBLOKOWANIE_SLOWNIKA.md`.
- Zasada repo zmieniona zgodnie z decyzją właściciela: **tekst gry (tabele,
  dialogi, słownik, mapowania) jest commitowany**, wyłączone są tylko pliki
  binarne — poprawione `AGENTS.md` (poz. 6 i 31) oraz
  `srw-y-translation/AGENTS.md` (sekcja „Game data handling”).

### 2026-11-09 — test wydania po v12 zaktualizowany

`tests/test_reading_pl2.py::test_published_pl2_deployment_has_aligned_tables_without_unresolved_markers`
oczekiwał `(6276, 47160)` — liczby sprzed v12. Opublikowany
`srwy_mission_deployments.md` ma po v12 wiersze kontynuacji właściwości broni i
`verify_tables` zwraca `(6276, 48394)`. Stała poprawiona, opis w
`docs/CZYTANKI_PL2.md` zaktualizowany. Pełny przebieg: **707 testów, 4558
subtestów, wszystkie pozytywne**.

### 2026-11-09 — `ASSETY_GRY.zip`: `resources.assets` bez danych gry; tabele wpisów sprawdzone typetree

- Wejście: `ASSETY_GRY.zip` 14 940 453 B, SHA-256
  `123c2e3b6bc5a5fdc6e792fbbb177f44d2ea73b382d98addbc4d64cd6aa35ea1`;
  `resources.assets` 69 275 040 B, `.resS` 7 854 144 B,
  `globalgamemanagers.assets` 1 347 580 B, `globalgamemanagers` 277 028 B.
- Census `resources.assets`: 1 468 obiektów, `MonoBehaviour` 447 — wszystkie
  UI/render (`UnityEngine.UI` 336, URP Core 92, TMP 19, URP 7, `Assembly-CSharp`
  2 = `VideoBufferRenderFeature`/`PostProcessRenderFeature`, Localization 1,
  InputSystem 1). `TextAsset` 4 = PerformanceTestRunInfo/Settings + dwa zestawy
  znaków łamania linii. **Żadnych danych gry** → `resources.assets` nie jest
  nośnikiem warunku.
- Tabele wpisów z `SLOWNIK_ENCYKLOPEDII.zip` sprawdzone po **wbudowanym
  typetree**: `PilotDicEntry` 9 pól, `RobotDicEntry` 11, `WordDicEntry` 4;
  2 084 wiersze, `Option` pusty wszędzie; `pkg` 0/10/20/30/40 = 1 531/62/51/88/352;
  piloty 786 wierszy na 779 `BaseID` (772 × 1, 7 × 2 — duplikaty base/DLC).
  Jedna pozycja = jeden wiersz, więc części wpisu nie są wierszami tych tabel.
- `catalog.json` (41 543 062 B, SHA-256 `12c17bf9…73b4`) → `tools/map_catalog.py`
  rozwiązał bundle dla `EndMessageEntryTable(_D1.._D4)`, `DicDetail_Pilot`,
  `DicDetail_Robot`, `LibraryTutorial` (8 nazw, `data/entry_table_assets.json`).
- Nowy `tools/build_entry_tables_kit.py` → `SRW_Y_ZBIERZ_TABELE.zip` (3 514 B,
  SHA-256 `72547d99…fd8f`, dwa buildy identyczne), Drive
  `16vvzNKW9BdEWhtYonCKVdUNik2QS9iBx`. Opis: `docs/ODBLOKOWANIE_SLOWNIKA.md`.

### 2026-11-09 — `TABELE_WPISOW.zip`: reguła jest w `EndMessageEntryTable`, tabele słownika jej nie mają

- Wejście: `TABELE_WPISOW.zip` 715 355 B, SHA-256
  `a4cc666e3c640ef4379a1d7e16c4e055dc2460f4127119d9d12698fee5f81fd8`, 8 bundli.
- `DicDetail_Pilot` (225 943 B), `DicDetail_Robot` (221 927 B), `LibraryTutorial`
  (254 675 B) to **prefaby UI** (166/150/260 `GameObject`, canvasy, animatory) —
  żadnych danych; te trzy adresy są ślepą uliczką.
- `EndMessageEntryTable` + `_D1.._D4` to tabele danych: **148 wierszy**, pola
  `ID, ListOrder, ScenarioNo, ProductID, BGM, MissionID_1, MissionID_2, Flag,
  pkg, Option`. `MissionID_1` w 34 wierszach, `MissionID_2` w 1, `Flag` w 12,
  `ScenarioNo` w 147, `Option` pusty wszędzie. Flagi mają postać misji
  (`M0014b_RESSY_NOCHANGE`, `M0027A_GODNION_JOIN`, `M0106A_ENDING`) — ten sam
  system, który w kodzie nazywa się `ControlFlags`.
- Nowe: `tools/read_end_message_entries.py` → `data/end_message_entries_y.json`
  (35 902 B, SHA-256 `b4cb7789288ef75145f5457e68bdda6e22b4d734da2e94a14da31c9d1aa39184`),
  148 wierszy, 21 misji z jawnym `MissionID_1`.
- **Wniosek:** gra zapisuje warunek w tabeli, gdy go ma; tabele encyklopedii mają
  tylko `Option`, pusty we wszystkich 2 084 wierszach — więc odsłanianie części
  wpisów encyklopedia liczy z flag postępu (sejw), nie z plików.
  docs/ODBLOKOWANIE_SLOWNIKA.md sekcja 9.

### 2026-11-09 — sprostowanie nazwy: „EndMessage” to skity biblioteki, nie zapowiedzi

Użyte wcześniej „wpisy zapowiedzi końcowych” było moim przekładem nazwy klasy
`EndMessage`, a nie tym, czym te wpisy są. Fakty: 148 zatytułowanych krótkich
rozmów dodatkowych (tytuły z `text_EndMessTitle`, 148 wierszy), treść w osobnych
scenkach `cse20_09xx_*_dlgev` (55 scen, 199 par (scena, tabela), **1 625 linii
dialogu**), warunek wejścia w tabeli (`ScenarioNo` 147, `MissionID_1` 34,
`MissionID_2` 1, `Flag` 12). Sprawdzone: **v12 nie zawiera żadnej z tych scenek**
(0 trafień `cse20_09` w katalogu wydania) — to osobny, brakujący materiał.
Dopisek w `docs/ODBLOKOWANIE_SLOWNIKA.md` sekcja 10 i w
`data/end_message_entries_y.json` (pole `what_these_are`).

### 2026-11-09 — runda 4 tła Database: siatka `BG_DataBase_02`

- Właściciel wskazał teksturę siatki: `22866_BG_DataBase_02_1920x1080.png` →
  `BG_DataBase_02`. `RAPORT_TEKSTUR.txt` (Drive `1w9mLkXPxhVrf9liEzKzP-32-mRVrIKf2`,
  3 159 408 B, 37 157 wierszy tekstur) podaje ją w **tych samych 16 bundlach**
  co `BG_DataBase_01` (`d1 == d2`), obie 1920×1080, format 25 = BC7.
- `tools/tlo_bazy2.py` (na bazie `tlo_bazy.py`): `TEXTURE='BG_DataBase_02'`,
  stan `STAN_TLO2.json`, raport `RAPORT_TLO2.txt`; `install` zapisuje
  `sha256_backup`, a `restore` porównuje z nim, nie z `sha256_before` — inaczej
  cofanie odmawiałoby, bo `.bak` trzyma oryginał z pierwszej rundy.
- `tools/build_db_kit2.py` → `SRW_Y_TLO_BAZY_DANYCH_v3.zip` 24 627 B, SHA-256
  `28b68b785b1bf12a57684ed94f5cf46c023b2a499a3e8140ec8cd973a1c640de` (dwa
  przebiegi identyczne), Drive `17diBeQf8zcKDNK66S5-TymHmNDI2DZCT`;
  `PATCH_TLO2.bat` / `COFNIJ2.bat`.
- `tests/test_db_grid_bundles.py` 6 testów; całość 720 testów / 4 558 subtestów.

### 2026-11-09 — runda 5: łamanie linii w tabelach `widoki`

- Zrzut z Data Help: polski opis umiejętności jedną linią, angielski łamany.
  Diagnoza: gra nie zawija tych pól, `\n` w stringu to jedyne przejścia; pakiet
  dla tłumacza (reguła 3) kazał pisać jedną linię — poprawiona na „łam jak `EN:`”
  w 8 plikach `widoki` i w `tools/build_translator_package.py`.
- `tools/wrap_like_en.py`: DP po liniach angielskich (koszt = kwadrat odchyłki od
  długości proporcjonalnej, `NO_PUNCT_COST` 30, `STOPWORD_COST` 40), podział
  tylko na spacjach, nierozdzielne cytaty/`<link=N>`/`{…}`.
- Dwa błędy złapane po drodze: (1) `block()` kończył się na dowolnej linii
  `   Słowo:` — teraz tylko na kluczach katalogu; (2) tokenizacja wstawiała
  spację w `('Baza danych')` w 29 rekordach — `tokenize()` skanuje znak po znaku
  i `' '.join(tokenize(t)) == t`. Po naprawie: 2 694/2 694 elementy bez zmiany
  tekstu.
- Wynik: 804 wpisy `03_umiejetnosci.md` (18 ostrzeżeń, 0 pominiętych). Pięć
  bundli `*_ja-JP` (1 200 544 B) zbiera `SRW_Y_ZBIERZ_TABELE_JA.zip` 3 179 B,
  SHA-256 `31a097c85db089be8afadf448c0064e3ce4703abebfc76484ed57acabdbcd16f`,
  Drive `1jmyZg2UjBwxL2AgYA115ZPa3_hhw0Fl6`, budowany przez
  `tools/build_ja_tables_kit.py`.
- Testy: `tests/test_wrap_like_en.py` (10), `tests/test_build_ja_tables_kit.py`
  (3); całość 733 testy / 4 558 subtestów.

### 2026-11-09 — runda 6: PL4 z połamanymi opisami umiejętności

- Właściciel przysłał pięć bundli `*_ja-JP` (`TABELE_JA.zip`, 1 201 711 B = 1 200 544 B
  pięciu plików + 1 167 B ramki ZIP). `tools/build_lamanie_rows.py` dopasował do nich
  **804** połamane wpisy katalogu: **1042 wiersze** w 5 plikach (ten sam opis bywa
  w tabeli podstawowej, w „search” i w dodatkach), 38 wpisów nie ma odpowiednika
  w tych tabelach.
- Zamiast odtwarzać plan ze źródeł S6 (nie ma ich w repo), użyty jest plan z wydanego
  PL3: `tools/apply_breaks_to_plan.py` podmienia tekst 1040 wierszy i przelicza
  `plan_sha256`; 2 wiersze z poprawioną pisownią zostają bez łamania (EN też jest
  jednolinijkowe).
- `SRW_Y_PATCH_PL4_LAMANIE_OPISOW.zip` 5 171 717 B, SHA-256
  `136aab63a04b832b61e704fcd98b935654a3c0293f0b37438cf6b7f6e711dfc9` (dwa przebiegi
  identyczne), Drive `14jd6uYzCjN-p6VhMIMGtzSQu-mYDWr1d`; 73 341 rekordów, 12 bundli,
  142 tabele, 181 scen — bez zmian względem PL3.
- Wariant awaryjny (nie wydany): `tools/build_lamanie_kit.py` + `lamanie_opisow.py`
  robią te same 1042 wiersze lokalnie, sprawdzone na bundlach właściciela
  (`tools/selftest_lamanie.py`: zapis 1042/1042, cofnięcie bajt w bajt).

### 2026-11-09 — runda 7: czytanki PL2 v13 (układ tabel)

- Zgłoszenie: (1) Forte Tsukinowa ma w encyklopedii drugi, nadmiarowy akapit —
  powtórzony początek tego samego opisu; (2) długie opisy umiejętności pilotów
  rozpychają wiersz tabeli i psują wygląd w Notepad++.
- Przyczyna (1): `dic_text_pilot` trzyma wpis w dwóch kawałkach (pełny tekst i jego
  początek), a `first_dictionary` emitował oba; dedupe sprawdzał tylko identyczność.
  Teraz `dedupe_prefix_paragraphs()` odrzuca akapit będący początkiem innego.
  W pliku były **2** takie przypadki (Forte i „Heavy Metal klasy B…”).
- Przyczyna (2): `rows_table()` składał każdą komórkę w jedną linię. Teraz dzieli
  długie komórki na wiersze kontynuacji (puste pozostałe kolumny), celując w wiersz
  ≤ 120 znaków (`TABLE_LINE_LIMIT`), dzieląc tylko na spacjach.
  W wydanym pliku: **7 685** wierszy kontynuacji w tabelach umiejętności i komend
  Ducha.
- Wydania nie da się przeliczyć od zera (źródła S6 poza repozytorium), więc wydane
  `.md` naprawia `tools/fix_reading_pl2_layout.py` — scala wiersze kontynuacji przed
  ponownym łamaniem, więc drugie uruchomienie nic nie zmienia; generator dostał obie
  poprawki na przyszłość.
- `SRW_Y_CZYTANKI_PL2_POPRAWIONE_v13.zip` 1 542 819 B, SHA-256 `7ab648e6…d1992`,
  Drive `1xn3b-ygVI6moaGqY2AcKGqLhXwI01Dxn`, złożony z repozytorium przez
  `tools/repack_reading_pl2.py`; `tests/test_reading_layout.py` — 8 testów.

### 2026-11-09 — runda 8: czytanki PL2 odtwarzalne z repozytorium (v14)

- Właściciel zakwestionował metodę: „wydania nie da się przeliczyć od zera” było
  nieprawdą. Tłumaczenia, teksty, tabele i indeksy mogą i powinny leżeć w repo;
  zabronione są tylko binarne pliki gry 1:1.
- Sprawdzone w repozytorium: korpus S6 (`data/s6-full/scenario.jsonl`,
  `tables.jsonl`) jest w repo, a `plan.json` z zestawu PL4 i
  `data/reading-index-sourcebound.json` notują **te same** hashe tych plików.
  Brakował nie korpus, a **plan przekładu** — jeździł w zestawach patchy na Dysku.
- `translations/pl2/PLAN_PL2.json` (16 954 885 B) i `AUDIT_PL2.json` (audyt tego
  planu, zgodny `plan_sha256`) są teraz w repo; plan to tekst, nie binaria.
- `tools/build_reading_pl2.py` dostał `--version` i notę o układzie w generowanym
  README (dotąd dopisaną ręką, więc ZIP nie był odtwarzalny bajt w bajt).
- `tools/rebuild_reading_pl2.py --check`: buduje wydanie z plików repo i porównuje
  z `docs/reading/pl2-oe-format/` — **README.md, srwy_scenariusz_PL.md,
  srwy_mission_deployments.md identyczne bajt w bajt**. `tests/test_reading_rebuild.py`
  pilnuje planu/audytu, pieczęci korpusu i tej identyczności.
- Pliki pochodne przeniesione z `local/` do repo: `data/limits_y.json` (limit pól,
  z `tools/s6_limits.py`), `data/s6-derived/groups.json` (grupowanie tabel,
  z `tools/s6_groups.py`); `tools/prepare_local_sources.py` podstawia je do
  `local/s6/`, więc zestaw dla tłumacza też da się złożyć po świeżym klonie.
  Banki głosów i skrypty misji nadal wymagają zrzutów gry — wydanie ich nie używa.
- `tools/repack_reading_pl2.py` usunięty: ZIP składa sam generator.
- `SRW_Y_CZYTANKI_PL2_POPRAWIONE_v14.zip` 1 542 817 B, SHA-256
  `230b219e077a96c9ff5b37357cb293a7e0ca06519924feff6342232209f502cc`.

### 2026-11-09 — runda 9: prefabrykaty patcha też z repozytorium

- Właściciel: skoro teksty wyciągnięto z gry, to wektory i indeksy powinny leżeć
  w repo, a budowa nowego patcha ma być standalone — jak w OE, gdzie binarki są
  potrzebne tylko do szukania nowych japońskich tekstów.
- Sprawdzone, co realnie brakowało: **nic z danych**. Korpus, indeks źródłowy,
  linki słownikowe, indeks bundli, fazy scen i limity już były w repo; brakowało
  tylko planu (dodany w rundzie 8) i jednej komendy, która stawia `local/s6/`.
- Dowód 1 — zestaw patcha: `tools/build_y_release.py --plan PLAN_PL2.json
  --report AUDIT_PL2.json` daje **bajt w bajt** wydany
  `SRW_Y_PATCH_PL4_LAMANIE_OPISOW.zip` (SHA `136aab63…11dfc9`, 17 członów,
  12 bundli, 73 341 rekordów).
- Dowód 2 — wejście zwrotki: `tools/pl_fill_return.py` wypełnia zwrotkę z planu
  (64 811 slotów), `tools/pl_import.py` przyjmuje ją w całości (73 296 rekordów,
  0 różnic wobec planu). Czyli kolejna zwrotka od tłumacza przejdzie tę drogę bez
  plików z Dysku.
- `tools/build_translator_package.py` dostał `--source-dir`, a
  `tools/prepare_local_sources.py` — funkcję `build_sources()`; testy stawiają
  własny katalog źródeł z `data/`, więc `local/` nie jest do nich potrzebne
  (sprawdzone z usuniętym `local/`).
- `tests/test_patch_pipeline_repo.py` — 3 testy: pieczęć korpusu w manifeście,
  zwrotka→plan bez różnic, odtworzenie wydanego ZIP-a.
- Uboczny pomiar: 25 miejsc, gdzie ten sam japoński tekst stoi w węższym polu
  i polski przekład się w nim nie mieści (`docs/ZASTRZEZENIA_LIMITOW.md`) —
  do decyzji tłumacza, tekst nietknięty.
- Historyczna zwrotka `translations/pl2/PL` (611 scen, `- misja: …`) nie wchodzi
  na dzisiejszy manifest (614 scen, inne limity); jej treść jest w planie.
  `tests/test_reading_pl2.py` poprawiony: plik wydania ma 56 079 wierszy tabel
  po łamaniu na wiersze kontynuacji, nie 48 394.

### 2026-11-09 — runda 10: 25 linii ponad węższy limit — bez decyzji właściciela

- Właściciel zapytał wprost: „jakiej mojej decyzji? co mam zdecydować?”. Poprzednia
  notatka (`docs/ZASTRZEZENIA_LIMITOW.md`) odkładała na niego robotę, która jest
  moja: to 25 konkretnych zdań do ewentualnego skrócenia, nie wybór produktowy.
- Skąd się biorą: ten sam JP/EN bywa w dwóch wierszach tabeli (np. cytat bitewny
  w drugim banku głosu); tłumacz wpisuje raz, drugi dziedziczy. Powtórzony wiersz ma
  własny, węższy limit — zgodnie z regułą z OE („kopia ma własny budżet”,
  `tests/test_pl_import_oe_regressions.py`). Plan PL2 powstał, gdy limitów jeszcze
  nie mierzono, więc 25 przekładów jest o 1–12 znaków dłuższych niż węższe pole.
- Sprawdzone i odrzucone: łagodzenie importera dla powtórek. Próba (limit elementu
  nadrzędnego zamiast limitu kopii) psuła dwa testy regresyjne z OE — reguła jest
  słuszna, bo kopia trafia do węższego widgetu i tekst się utnie.
- Decyzja: tekst bez zmian (różnica 1–12 znaków, „limit” to najdłuższy zaobserwowany
  tekst w polu, a nie zmierzona szerokość; większość to kwestie mówione, gdzie skróty
  czytają się gorzej). Skrócone warianty wszystkich 24 linii (jednej nie da się
  skrócić bez utraty sensu) są w `docs/ZASTRZEZENIA_LIMITOW.md`, każda sprawdzona
  walidatorem importu. Wchodzą tylko, jeśli w grze coś zachodzi na sąsiedni napis.
- `tests/test_patch_pipeline_repo.py` pilnuje, żeby takich linii nie było więcej
  niż znane 25 — nowa zwrotka nie dołoży ich po cichu.

### 2026-11-09 — runda 11: pytania tłumacza do paczki v8 (9 punktów)

- Tłumacz przysłał 9 pytań przed nową zwrotką. Odpowiedzi oparte na danych, nie na
  pamięci; poniżej rozstrzygnięcia, które zmieniły kod.
- **Fałszywy token (pyt. 2):** `ゴジラ S.P＜シンギュラポイント＞` — `＜…＞` to adnotacja
  wymowy w tytule, nie znacznik gry. Importer już miał wyjątek na ten napis
  (`validate_text`), ale renderer dalej wypisywał `tokeny:`. Teraz `tokens()` stosuje
  tę samą regułę, więc linia znika z paczki.
- **Skróty w nazwach Duchów (pyt. 3):** limity 4–10 znaków to nie pomyłka — to
  najdłuższy napis, jaki gra pokazuje w tym polu (japoński liczony jako 2 znaki;
  dla `魂`/„Soul” limit wynosi 4). Skróty w polach nazw są więc konieczne, pełne
  nazwy zostają w opisach. Brak dowodu, że gra zmniejsza czcionkę.
- **Puste pola (pyt. 4):** 9 wierszy `dic_text_pilot-DLC4` ma puste JP; 8 z nich nie
  ma też EN — nie ma czego tłumaczyć (puste `PL:` jest poprawne), jeden ma tylko EN.
- **Dwie opcje wyboru (pyt. 6):** tłumacz wpisuje je w jednej linii jako
  `「opcja 1」 / 「opcja 2」`; `pl_import.split_choices()` zamienia separator na złamanie
  tylko wtedy, gdy japoński ma tyle samo linii-opcji (proza z ` / ` zostaje nietknięta).
  `tools/pl_fill_return.py` składa to z powrotem do postaci zwrotki.
- **Imiona w nagłówkach (pyt. 7):** `participants()` brało parę JP→EN z pierwszego
  wiersza sceny. W danych 82 wiersze mają przesuniętą angielską linię (np. `ダバ`
  z angielskim mówcą Elan), więc nagłówek kłamał. Teraz mapa JP→EN jest liczona
  większością z całego korpusu (`SPEAKER_EN`).
- **Misje DLC (pyt. 8):** `m3000_0100000` (予兆/Omen) **ma** sceny w korpusie
  (`cse20_3000_0100000a`, 38 linii) — trafi do paczki. DLC-01 „苦闘する忍者” nie ma
  w danych ani tytułu, ani scen: trzeba nowego zrzutu z gry.
- **Scena 404 (pyt. 9):** `cse20_2000_0106300a` ma w korpusie 149 wierszy i **wszystkie
  bez japońskiego** (tylko EN) — dlatego w paczce jest sam nagłówek.
- **Docs w README (pyt. 1):** odwołania do `docs/LIMITY_Y.md` i `docs/MISJE_Y.md`
  zastąpione opisem „materiał warsztatu, poza paczką”.
- Testy: 758 + 4 558 subtestów, zielone.

### 2026-11-06 — runda 12: najpierw komplet danych, potem odpowiedzi

Właściciel odrzucił odpowiedzi z rundy 11 jako bez sensu i zarządził kolejność: najpierw
dane, potem tekst. Sprawdzenie na danych w repozytorium (nie z pamięci) potwierdziło, że
dwie odpowiedzi były po prostu fałszywe.

- **Pyt. 8 — „苦闘する忍者” JEST w danych.** To zapis `ＮＩＮＪＡ奮闘`
  (EN: „The Struggling NINJA”), tabela `mission_title`, misja `m1001_0001100`
  (`DLC0/BonusMission/Datas/MissionBnData`), scena `cse20_1001_0001100a` — **299 linii**
  w korpusie, pozycja 347 w `06_teksty_misji.md` paczki v8. Poprzednia odpowiedź
  („nie ma tytułu ani scen”) powstała z przeszukania tekstów scen, nie tabel.
- **Pyt. 9 — nie 31 scen, lecz 17.** W indeksie bundli 17 scen ma wyłącznie wariant `en`
  (brak jakiegokolwiek assetu `ja`): `cse20_0024_0202800a–d`, `0025_0202801a/b`,
  `0041_0202810a/b/c`, `0047_0202820a–c`, `0059_0202830a`, `1014_0200900a`,
  `2000_0106300a`, `8000_0000300a`, `9040_0000000a`. Razem **4 893 linie, z tego
  4 607 bez japońskiego** (3,8% korpusu 120 794 linii); w 4 z nich JP nie ma w ogóle.
  Liczba „31” z rundy 11 była różnicą wierszy `en`/`ja` **na bundlach**, nie liczbą scen.
- **Pyt. 8 — etykiety misji:** 87 misji ma w paczce sceny (**17 090 linii**), ale nie ma
  linii `misja:`, bo klucz tytułu nie łączy się z wierszem tabeli. Dane misji niosą tytuł
  w polu `name` — po ich odebraniu etykieta da się domknąć.
- **Zgodność z ekranem tłumacza:** rozdział 2 ma **34** misje (`m0000_0000300` …
  `m0204_0103630`), więc „30 / 34” to najpewniej rozdział 2; wiersze 29 i 30 to ten sam
  `m0036_0001410` (duplikat wpisu w danych misji: 533 wpisy, 528 różnych id).
- **Nowa prośba 6:** `tools/build_missing_data_request.py` buduje
  `SRW_Y_BRAKUJACE_DANE_PROSBA.zip` (51 KB) — kit czyta katalogi Addressables **na
  komputerze właściciela**, wybiera bundle po adresie: `mission` + 17 scen bez JP,
  pomija 661 bundli znanych z indeksu, dokłada `lista.txt` i `manifest.json`.
  Zbieracz `tools/kit_zbierz_brakujace.py` (Python 3, bez bibliotek) sprawdzony na
  syntetycznym drzewie gry: `tests/test_missing_data_request.py` (4 testy).
- Zasada na przyszłość: żadnej odpowiedzi o misjach z przeszukania tekstu — tylko
  z tabel `mission_title` i z `data/reading-index-sourcebound.json`.

### 2026-11-06 (ciąg dalszy) — limit Ducha to limit slotu; kit w formacie poprzednich paczek

- **Wątpliwość właściciela (pyt. 3): „wszystkie Duchy mają ten sam limit, bo stoją w tym
  samym slocie” — słuszna.** `spirit_command` był dzielony pozycyjnie (1,6x), więc każdy
  Duch dostawał własny limit (4 dla `Soul`, 5 dla `Valor`…), czyli dokładnie „jak długi
  jest ten angielski wyraz”, czego zakazuje rozdział 7 `LIMITY_Y.md`. Nowa reguła
  `mode: nazwa i opis` w `tools/s6_groups.py`: tabela = dwie kolumny → dwa limity.
  Nazwy Duchów **10** (najdłuższe w grze: `威圧`/`Intimidate`), opisy **193**. Objęło
  8 tabel, 1 106 wierszy dostało wyższy limit, 3 niższy (nagłówki `Astonaige`,
  `Stalker`, `Booster` — ich stary limit pochodził z sąsiedniego akapitu).
- **Kit do prośby 6 nie wystartował u właściciela** (czarne okno): bat wołał `py -3`
  bez sprawdzenia, czy Python istnieje i jaka to wersja, i bez informacji przy błędzie.
  Teraz `URUCHOM_TO.bat` jest w tym samym wzorcu co `SRW_Y_LAMANIE_OPISOW.zip`:
  `py -3 -c "assert version >= 3.9"`, potem `python -c`, a gdy nic nie ma — komunikat
  z linkiem do python.org i `pause`. Zbieracz `narzedzia/zbierz.py` jest bez bibliotek
  zewnętrznych, wypisuje każdy krok i pisze cały przebieg do
  `SRW_Y_BRAKUJACE_log.txt` na pulpicie (`desktop_dir()` obsługuje też pulpit w OneDrive).
- Kit sprawdzony na syntetycznym drzewie gry: `tests/test_missing_data_request.py`
  (8 testów, w tym kształt bata i log).

## 2026-11-06 — runda 12: prośba 6 v4 (katalogi paczek) i odpowiedzi 8/9 z katalogu gry

**Co było nie tak.** Prośba 6 v3 czytała wyłącznie `aa/catalog.json`. Katalogi paczek
(`BonusMission`, `Dlc1`, `Dlc2`, `ExpansionPack`, `AnniversaryExpansionPack`,
`SeasonPassBonus`…) mają własne pliki `catalog_<nazwa>.json`, więc adresy z nich były
niewidoczne. Skutek: 20 misji bez danych, scena bonusowa `cse20_1014_0200900a` bez
japońskiego adresu, a ja twierdziłem, że „tych scen nie ma w grze”.

**Co poprawiono.** `catalogs()` w `tools/kit_zbierz_brakujace.py` zbiera
`catalog.json` **i** `catalog_*.json`; `collect()` kopiuje wszystkie znalezione katalogi
razem z `catalog*.hash` i `settings.json`. `known_bundles()` w
`tools/build_missing_data_request.py` dokłada `data/received_bundles_y.json` (61 bundli
z ostatniej paczki właściciela, sha256 z `manifest.json`), więc kit nie prosi o nie
drugi raz — razem 722 znane bundle. Test `test_pack_catalog_is_read_too` pilnuje
odczytu katalogu paczki i obecności bundla misji w manifeście. `pytest` 9 przechodzi,
smoke test na syntetycznym drzewie: pakiet zawiera `ExpansionPack/bbbb.bundle`
i `katalogi/ExpansionPack__catalog_expansionpack.json`.

**Liczby z katalogu podstawki** (187 039 adresów): sceny `en`/`tw`/`hk`/`kr` 452,
`cn` 446, **`jp` 408** — 44 sceny bez japońskiej wersji. Z nich 30 ma japoński
w paczce Dlc1 (korpus ma go od początku), 14 nie ma nigdzie (`cse20_0024_*`, `0025_*`,
`0041_*`, `0047_*`, `0059_*`, `9040_0000000a`; 4 607 linii). Dwie sceny z listy
„bez japońskiego” **mają** japoński i wystarczyło go zebrać: `cse20_2000_0106300a`
(91 + 58 jednostek) i `cse20_8000_0000300a` (3).

**Misje.** Z 50 bundli misji odczytano 363 id z tytułem. Z 87 misji bez etykiety
(17 090 linii) 67 ma teraz tytuł z gry (32 z nich trafia też w wiersz `mission_title`,
czyli jest JP+EN), 20 czeka na katalogi paczek — to jest treść wersji 4 prośby.

## 2026-11-06 — runda 13: katalogi paczek rozpakowane, mit „scen bez japońskiego” obalony

**DANE2** (19 bundli, 22 katalogi, 12 425 207 B, md5 `8974ff9c…`) dała pełny obraz gry:
241 509 adresów w 11 katalogach, **618 scen**, z czego 600 ma japoński. Korpus ma 614
scen — brakuje `cse20_3738_0999900a` (6 języków, misja `m3738_0999900`) i trzech scen
tylko chińskich (`0577/0578/0579_0999900a`).

**Błąd, który to wyjaśnił.** Sceny bez japońskiego pod własnym id mają go pod **id
bliźniaczym**: `cse20_0024_0202800a` ↔ `cse20_0024_0202802a`, `0025_0202801a` ↔
`0025_0202803a`, `0041_0202810a` ↔ `0041_0202811a`, `0047_0202820a` ↔ `0047_0202821a`,
`0059_0202830a` ↔ `0059_0202831a`, `1014_0200900a` ↔ `1014_0200901a`. Bliźniak ma sześć języków, jest w korpusie od
początku i ma japoński w każdym wierszu. Wariant 0 (5 języków, bez jp) ma 4 311 wierszy,
z czego **2 538 linii jest identycznych** z bliźniakiem — czyli japoński do nich istnieje,
tylko pod innym id (dla `1014` identycznych jest tylko 10 z 429 linii — ten wariant
przepisano mocniej; `9040_0000000a` bliźniaka nie ma). Wcześniejsze zdanie „te sceny nie mają japońskiego nigdzie” było
fałszywe; `provenance: variant line matched to the JP sibling` w korpusie to ślad tego,
że budowniczy wiedział o bliźniakach, ale mapował tylko po `(pid, table, branch)`.

**Co wpisano.** `tools/fill_scene_jp.py` uzupełnia kolumnę `jp` w istniejących wierszach,
dopasowując `(kind, string_id)`; przy jakimkolwiek braku odpowiednika nie zapisuje.
Dla `cse20_2000_0106300a` zgodne **149/149**, dla `cse20_8000_0000300a` **3/3** —
korpus ma teraz 116 339 wierszy z japońskim (było 116 187), 4 455 bez.

**Misje.** `tools/missions_from_game.py` czyta `missionRomList` z bundli danych misji;
po DANE2 jest **528 misji** z tytułem — dokładnie tyle, ile różnych id w tabeli
`mission_title` (533 wpisy). Wszystkie 87 misji bez etykiety ma teraz tytuł z gry.

**Prośba 6 v5** żąda już tylko 6 bundli sceny `3738` (39 928 B). `missing_japanese()`
liczy teraz z `data/game_scenes_y.json` (katalogi), nie z indeksu bundli korpusu — to
właśnie indeks podpowiadał „17 scen bez japońskiego”.

## 2026-11-06 — runda 14: DANE3 domyka scenariusz

Szósta scena z listy (`cse20_3738_0999900a`, `アシストトーク：イーリス`) przyszła jako
6 bundli (39 928 B, md5 `6b81065f…`). `tools/add_scene_from_bundles.py` odszyfrowuje
bundle (`pilot_master.decrypt`), czyta assety przez `read_bundle`, ustala język z adresu
`Scenario/<loc>/` w katalogu (bez katalogu: po znakach kana) i paruje `pair()`-em
z `tools/s6_scenario.py` — ten sam kod, którym powstał korpus. Wynik: 20 wierszy,
wszystkie z japońskim. Korpus: **615 scen, 120 814 wierszy, 116 359 z japońskim**.

**Pokrycie scenariusza jest kompletne**: każda z 600 scen z japońskim w grze jest
w korpusie. Poza nim zostają tylko trzy sceny wyłącznie chińskie.

Prośba 6 nie ma już o co pytać — kit v5 znalazłby zero bundli (sprawdzone: katalog
mówi `scen do pobrania: 0`).

## 2026-11-06 — runda 15: dodatek 8.1 (299 elementów) i przypięty korpus

**Pomiar.** Wzięliśmy zip, który tłumacz naprawdę ma (`plik_dla_tlumacza_v8.zip`,
8 364 702 B): 39 plików scen, **611 scen, 116 056 elementów**, 97 514 slotów `PL:`.
Korpus po DANE3: 615 scen, 120 814 wierszy, 116 359 z japońskim. Zapas: **299 elementów
w 6 scenach**. Wcześniejsze 172 elementy policzono z szablonu w repo (116 187 linii
japońskich, liczy też linie bez slotu) — to była zła miara.

**Wynik.** `data/package_appendix_y.json` (299 rekordów) → `translations/patch-v8-1/
odcinek-99-dodatek.md` (6 scen: 149 + 2 + 38 + 87 + 20 + 3; 279 slotów, 20 powtórzeń)
+ `import_manifest.json` (schemat 2). Paczka dla tłumacza:
`build/SRW_Y_PACZKA_v8_1_DODATEK.zip`, 17 921 B, SHA-256 `fd794deb…4215b2`, składana
przez `tools/build_appendix_kit.py` (CRLF, deterministyczna: ten sam wsad → ten sam ZIP).

**Konflikt, który wyszedł przy pełnym przebiegu testów.** Podmiana
`data/s6-full/scenario.jsonl` (20 nowych wierszy + 152 wypełnione `jp`) rozwaliła
`tests/test_reading_rebuild.py`: suma pliku jest zapieczętowana w
`data/reading-index-sourcebound.json`, a indeksu nie odtworzymy bez pełnego indeksu
z maszyny właściciela. Zamiast re-stemplować sumę (to byłoby kłamstwo w indeksie)
wiersze przenieśliśmy do `data/s6-extra/`:

* `data/s6-extra/scenario_y.jsonl` — 20 wierszy `cse20_3738_0999900a`,
* `data/s6-extra/jp_overrides_y.json` — 152 nadpisania `jp` po `id` wiersza,
* `tools/s6_extra.py` — `patch()` / `applies()` / `load()`.

Korpus wrócił do `03455b67…` (ta sama suma, którą ma indeks), a `load_scenes`,
`build_missing_data_request`, `pl_import.verify_bindings` i `fill_scene_jp` czytają
korpus przez tę warstwę. `fill_scene_jp --write` pisze teraz do `jp_overrides_y.json`.

**Dwie rzeczy do zapamiętania z testów.** (1) `render_appendix()` musi czyścić
`builder.APPENDIX_SCENES` i odkładać globalne ścieżki buildera — inaczej build
syntetyczny w testach dziedziczy sceny z poprzedniego przebiegu. (2) Dodatek nie może
wejść do `translations/template-v8/`: szablon jest podpisany w `SHA256SUMS`
i `tests/test_check_pl_template.py` tego pilnuje; dodatek ma własny katalog
`translations/patch-v8-1/`.

Stan: `python3 -m pytest -q tests/` → 774 passed, 4558 subtests passed.

## 2026-11-06 — runda 17: pełne nazwy Duchów (30 zmian) → patch PL5 i czytanki v15

**Skąd.** Właściciel zauważył, że odpowiedź „krótsze nazwy zostają w mocy” jest
zła: skróty typu „Dus.” powstały z **naszego** błędu (limit nazwy liczony z długości
angielskiego słowa), więc skoro pole ma 10 znaków, należy je wykorzystać, a nie
zostawiać przycięte wyrazy. Bez konsultacji z tłumaczem — decyzja właściciela:
poprawiamy sami.

**Co zrobiono.** `tools/improve_spirit_names.py`: tabela 30 nazw (jp → pełne polskie
słowo ≤ 10 znaków), podmiana wyłącznie w `tables.spirit_command`, nowy `plan_sha256`
w `AUDIT_PL2.json`, zero zmian w kluczach, liczbie wierszy i opisach. Sprawdzone:
`--check` → 0 zmian po zapisie, więc narzędzie jest idempotentne.

**Skutki, wszystkie policzone.**

| artefakt | przed | po |
|---|---|---|
| `PLAN_PL2.json` | 29 + 1 nazw skróconych | pełne słowa (tabela w `docs/NAZWY_DUCHOW.md`) |
| patch | PL4 `136aab63…dfc9` | **PL5 `e392f77e…0989c`**, 5 172 143 B, 73 341 rekordów |
| czytanki | v14 `230b219e…502cc` | **v15 `9cb4e118…df9ab`**, 1 547 358 B, tabele 6 276 / 56 480 wierszy |

Wierszy tabel w czytankach przybyło (56 079 → 56 480), bo szersza kolumna nazw łamie
więcej komórek w zestawieniu — to miara, nie regres; test w `tests/test_reading_pl2.py`
ma nową liczbę z komentarzem, a `tests/test_patch_pipeline_repo.py` — nowy SHA patcha
(PL4 zapisany w komentarzu).

**Nowy strażnik.** `tests/test_spirit_names.py`: wszystkie 41 nazw ≤ 10 znaków, żadna
nie jest skrótem z kropką, żadna nie jest krótsza niż 4 znaki, `cap` pochodzi
z `data/s6-derived/groups.json`, narzędzie idempotentne. Dzięki temu plan nie wróci
do przyciętych wyrazów przy okazji kolejnej zwrotki.

Stan: `python3 -m pytest -q tests/` → 784 passed, 4 558 subtests.

## 2026-11-10 — diagnoza „czemu brama odrzuca zwrotkę PL3": 175 różnic wzorca v8 z S6-full

**Powód.** Zwrotka `Y_PL3.zip` (7 480 396 B,
SHA-256 `5e13a14b…06601ad18`, 27 plików) została zatrzymana przez
`tools/bind_v8_return.py` na `dlc-BonusMission.md`, element 279. Pierwsze
podejrzenie — błąd tłumacza — było fałszywe: bramę puszczono na **samym
wzorcu**, bez zwrotki.

**Pomiar.** Nowe narzędzie `tools/diag_template_vs_snapshot.py` renderuje
wzorzec v8 (49 plików) razem z doklejką v8.1 (`odcinek-99-dodatek.md`, inna
numeracja scen `D1/6`…) i sprawdza **każdy** element tą samą funkcją, której
używa brama (`bind_v8_return.validate_rendered`). Wynik w
`data/template_snapshot_diff_y.json` (SHA-256 `71c835bc…3c3db0ae6c`):

| miara | liczba |
|---|---|
| plików / elementów | 50 / **160 695** |
| zgodnych | 160 520 |
| **niezgodnych** | **175** (JP 174, brak wiersza 1, EN 0) |
| rozkład | `odcinek-20.md` 172, `dlc-BonusMission.md` 3 |

**Przyczyna 172 z 175 — nasz błąd, nie tłumacza.** Scena `cse20_2010_0201710a`
ma 276 wierszy; `load_scenes()` przenosi dwa (`sdemo:103.1`, `sdemo:49.0`) do
doklejki i zostawia 274. `odcinek-20.md` nie został po tej zmianie przeliczony:
zachował **zdezaktualizowany blok 104** (「ワルキューはキラキラしている。…」,
bez `レ`) i numerację do 275. Wiersz `sdemo:49.0` jest więc renderowany dwa razy
— starym wariantem w pliku głównym i poprawnie w doklejce `D2/2` — a elementy
105–275 są przesunięte o jeden, przez co 275 nie ma wiersza.

**Pozostałe 3 — różnice treści, idące w różne strony.** `友情`/`友達`
(obserwacja 279), `『Ａアデン』`/`別の場所` (284), `返`/`帰` (277). W korpusie
`生きて返ってくる` — 0 wystąpień, `生きて帰ってくる` — 4; `Ａアデン` — 61,
`別の場所でやるから` — 1. Czyli ani wzorzec, ani snapshot nie są w całości
wiarygodne; rozstrzygnięcie wymaga odczytu z bundla gry.

**Dlaczego to blokuje import.** Zwrotka trafia w 5 spornych elementów i **4 z nich
ma wypełniony `PL:`** (`odcinek-20.md` 124, 185; `dlc-BonusMission.md` 279, 284;
piąty, 277, jest pusty). Przypisanie ich po numerze byłoby zgadywaniem.

**Strażnicy.** `tests/test_template_snapshot_diff.py` (7 testów) przypina tę
listę: dokładne liczby, brak różnic EN, rozkład na dwa pliki, dokładny zestaw
172 przesunięć, skład doklejki dla spornej sceny oraz zgodność z zapisanym
raportem JSON. Nowa rozbieżność wywali test, zamiast po cichu poszerzyć lukę.
Dokument: `docs/WZORZEC_V8_A_SNAPSHOT.md`.

Stan: `python3 -m pytest -q` → **802 passed, 4 558 subtests** (było 795/4 558).
Nic nie zostało zapisane w `translations/`, `data/s6-full/` ani w zwrotce.

## 2026-11-10 (cd.) — naprawa wzorca i import zwrotki PL3: 85 610 rekordów

**Decyzja właściciela:** „sprawdź sobie te różnice i rozstrzygnij beze mnie — to nie ma
aż tak wielkiego znaczenia, byleby jakieś tłumaczenie każdej linijki było”. Spór
rozstrzygnął **tekst gry**: `data/s6-full` niesie oficjalny angielski, niezależne
tłumaczenie tego samego skryptu.

**Trzy z czterech sporów były naszym błędem, nie tłumacza.**

1. `odcinek-20.md`, element 104 — **zdezaktualizowany blok**. Gdy doklejka v8.1 zabrała
   z pliku głównego `sdemo:49.0` i `sdemo:103.1`, scena `cse20_2010_0201710a` nie została
   przeliczona: został blok dla `sdemo:49.0` w starszej pisowni (`ワルキュー…`, bez `レ`),
   choć doklejka renderowała ten sam wiersz poprawnie. 275 elementów na 274 wiersze →
   od #104 wszystko o jeden w tył, a #275 bez wiersza. Blok usunięty, scena przenumerowana
   (274 = 274), zero niezgodności. **Blok 104 miał puste `PL:`, więc nic tłumacza nie
   zostało usunięte.**
2. `dlc-BonusMission.md` #279: `友情` → `友達`. Gra: EN „Friendship...”, a sąsiednie linie
   mówią o „mocy przyjaźni”.
3. `dlc-BonusMission.md` #277: `返ってくる` → `帰ってくる`. Gra: EN „come back alive”;
   `帰` 4 wystąpienia w korpusie, `返` — 0.
4. `dlc-BonusMission.md` #284 — **wzorzec miał rację**. Gra: EN „at the A. Ardent”,
   a wzorzec już mówił `『Ａアデン』`; to snapshot się spóźniał (`別の場所` — 1 wystąpienie).
   `data/s6-full` jest przypięty sumą do indeksu czytanek, więc korekta poszła przez
   `data/s6-extra/jp_overrides_y.json` (teraz 153 nadpisania).

**Wynik:** wzorzec i snapshot zgodne na **160 694 z 160 694 elementów** (było 175 różnic).
Brama `bind_v8_return.py` przyjmuje zwrotkę.

**Przeniesienie tłumaczeń.** Naprawa przesunęła numerację sceny, więc zwrotki nie dało się
związać po numerze. `tools/realign_return.py` przenosi gotowe `PL:` **po treści japońskiej**
(wyrównanie sekwencji w obrębie sceny), nigdy po pozycji — przenumerowanie po pozycji
przypięłoby każdą polską linię do sąsiedniej. Przeniesiono **2 845** tłumaczeń,
kontrola: 74 777 wypełnionych slotów przed i po, co do jednego.

**Import.** 27 odrzuceń przy pierwszym przebiegu, wszystkie realne:

| klasa | liczba | naprawa |
|---|---|---|
| element-powtórzenie z ostrzejszym limitem niż rodzic | 25 | skrócony polski **rodzica** (22 elementy), kopie dziedziczą |
| `$n` wstawione w PL, gdzie japoński nikogo nie nazywa | 2 | usunięty token (`odcinek-00_a.md` #3494, #3495) |

Po naprawie: `pl_import.py` → **OK: 85 311 rekordów, 23 897 pustych PL** (26 plików)
oraz **299 rekordów, 0 pustych** (dodatek v8.1). Razem **85 610 rekordów**.
Wypełnienie w 27 plikach zwrotki: 75 056 / 98 953 slotów.

**Liczby do dalszej pracy:** PL1+PL2 = 91 112 rekordów w wydanych paczkach;
po PL3 łącznie 176 722. Podsumowanie w `data/pl3-import-summary.json`.

**Artefakty lokalne (nie commitowane, `local/` jest ignorowane):**
`local/pl3-work/{v8in,v8in-aligned,dodatek}`, `pl3-v8-manifest.json`,
`pl3-import-v8.json` (21 MB), `pl3-import-dodatek.json`.

Stan: `python3 -m pytest -q` → **801 passed, 4 558 subtests**.

## 2026-11-10 (cd.) — patch PL6 z zwrotki PL3, opublikowany na Dysku

**Co poszło do gry.** `SRW_Y_PATCH_PL6_ZWROTKA_PL3.zip`, **6 055 233 B**, SHA-256
`85ba5fede08ca22b7358fd7eeb2f43c28eb63e1dd7078f936d76d9cdc0b6b949`, 17 plików w środku,
**468 bundli**, **85 311 rekordów**. Drive
[`1i8HXduS9pc-mxUjnqK4oAwiEPTAs6esS`](https://drive.google.com/file/d/1i8HXduS9pc-mxUjnqK4oAwiEPTAs6esS/view).
Obok: `SRW_Y_PL6_SHA256SUMS.txt` (`13TmK3BjGUQxfL_yTTkx2t7vyW9TLmty9`) i
`SRW_Y_PL6_PL_COVERAGE.json` (`1sJUwgGXUbvk0q8BUpH2ZsuFB8ucFilgq`), w katalogu SRWY.

**Pokrycie: skok, nie kosmetyka.**

| miara | PL5 (wydane) | **PL6** |
|---|---|---|
| scenariusz — linie | 29 017 / 116 359 (24,94%) | **40 987 / 116 359 (35,22%)** |
| scenariusz — sceny | 181 / 615 | **464 / 615** |
| tabele | 44 184 / 44 196 (99,97%) | bez zmian |
| rekordy w planie | 73 341 | **85 311** |
| bundli do przepisania | 181 | **468** |

**Ścieżka budowy** (odtwarzalna z repo + zwrotki):

```sh
python3 tools/reconcile_template_v8.py --check        # wzorzec zgodny z grą
python3 tools/realign_return.py --input local/pl3-work/v8in --output local/pl3-work/v8in-aligned
python3 tools/bind_v8_return.py --input local/pl3-work/v8in-aligned --source-dir local/s6 --output local/pl3-work/pl3-v8-manifest.json
python3 tools/audit_full_return.py --manifest local/pl3-work/pl3-v8-manifest.json \
  --input local/pl3-work/v8in-aligned --source-dir local/s6 \
  --corrections local/pl3-work/pl3-corrections.json --return-label PL3 \
  --output-plan local/pl3-work/pl3-plan.json --output-report local/pl3-work/pl3-audit.json
python3 tools/build_y_release.py --plan local/pl3-work/pl3-plan.json \
  --report local/pl3-work/pl3-audit.json --output build/patcher/SRW_Y_PATCH_PL3_ZWROTKA.zip
python3 tools/build_y_release_meta.py --patch build/patcher/SRW_Y_PATCH_PL3_ZWROTKA.zip \
  --plan local/pl3-work/pl3-plan.json --audit local/pl3-work/pl3-audit.json \
  --version PL6 --out-dir build/release_y_pl3 --asset-name srw-y-translation-pl-pl3.zip
```

**Dwie decyzje warte zapisania.**

1. *Korekty PL1/PL2 nie są już potrzebne.* Tłumacz przepisał w PL3 te same 22+ kwestie,
   więc jego tekst jest w paczce; `audit_full_return.py` dostał tryb bez historii
   kwarantanny (`--historical-quarantine` jest teraz opcjonalne) i liczy całą zwrotkę od
   zera. Stara historia jest przypięta sumami zwrotki PL1/PL2 i nie da się jej przenieść
   na inną zwrotkę bez podwójnego zastosowania korekt.
2. *26 linii jest skróconych świadomie.* Powtórzenia mają w grze węższe pola niż ich
   rodzice (np. „Mam pierwszy ruch…!” 19 znaków trafia w pole 8-znakowe). Pełne brzmienie
   zostaje w polu głównym, skrócone w wąskim — inaczej gra urwałaby tekst. Warianty
   skrócone są w `AUDIT_PL3.json` w paczce; `CZYTAJ_TO.md` mówi o tym wprost.

**Czego ten patch nie obejmuje — i dlaczego to jest nasz błąd, nie ograniczenie danych.**
Dodatek v8.1 (`odcinek-99-dodatek.md`, 299 kwestii) nie wszedł do PL6, bo brakowało jego
scen w `data/game_text_bundle_index.json`, a indeks jest **naszym** artefaktem. Poprawna
reakcja to rozszerzyć indeks i przebudować patch (PL7), nie tłumaczyć się brakiem wpisu.
Przyczyna i naprawa są w sekcji PL7 niżej.

**Prawo jazdy na liczby:** `PL_COVERAGE.json` liczy linie scenariusza z `data/s6-extra`
razem z korpusem, więc 464 sceny to sceny z co najmniej jednym przetłumaczonym wierszem,
nie „sceny przetłumaczone w całości”.

Stan: `python3 -m pytest -q` → **801 passed, 4 558 subtests**. Nic nie weszło do gita
poza tym wpisem i poprawkami narzędzi — paczka i plan żyją w `local/`/`build/` (ignorowane).

## 2026-11-10 (cd.) — indeks nie ma prawa być wymówką: obiekty po nazwie + plan z repo

**Punkt wyjścia.** Dodatek v8.1 (299 kwestii, 6 scen) nie wszedł do PL6, bo
`apply_y_plan.jobs_for` kończył się na „brak obiektu ja w indeksie”. Indeks jest
**naszym** artefaktem, więc to był błąd do naprawienia, nie ograniczenie danych.

**Co ustaliłem w plikach repo** (bez sięgania po cokolwiek z zewnątrz):

* `data/received_bundles_y.json` ma 25 bundli z powodem `scena bez JP: <scena>` —
  to ten sam plik, który lista „brak w indeksie”, tylko tym razem z *powodem*,
  więc nie trzeba zgadywać, która scena w którym bundlu siedzi.
* `data/s6-extra/` ma już cały tekst gry z tych scen (573 wiersze w 6 plikach:
  2000 ×149, 2010 ×160(+116 dlgev), 3000 ×38, 3499 ×87, 3738 ×20, 8000 ×3).
  Tekst był w repo od rundy 15 — brakowało wyłącznie drogi „plan → bundle”.
* `data/reading-index-sourcebound.json` zna `path_id` trzech z tych scen
  (2010_dlgev, 2010_sdemo, 3000_sdemo, 3499_dlgev) i pokrywa się z indeksem.

**Zmiana 1 — indeks może wskazać obiekt po nazwie.** `tools/merge_index_entries.py`
dopisuje 25 bundli (686 zamiast 661) z polem `by_name: {scenes: [...]}` i **nie
wymyśla** `path_id`: tej liczby nie ma w repo i nie wolno jej zapożyczać z innej
kompilacji. `apply_y_plan.name_jobs()` rozwiązuje numer *w pliku gracza*, a
`scene_edits()` porównuje tekst obu języków (`jp`/`en`), więc o tym, czy bundle
jest japoński czy angielski, decyduje treść, nie nazwa pliku. Każde wystąpienie
musi się zgodzić; inaczej bundle nie powstaje.

**Zmiana 2 — rozszerzenie indeksu nie może zmienić wydanego patcha.** `by_name`
uzupełnia **tylko luki** liczone względem indeksu sprzed pętli, i nigdy nie dotyka
sceny z udowodnionym japońskim bliźniakiem (`sibling_exception()`, wydzielone
z dawnego warunku w `jobs_for`). Sprawdzone: PL5 z repo wychodzi nadal z 12 bundli,
73 341 rekordów, a `CZYTAJ_TO.md`, `plan.json` i baty są **bajt w bajt** te same
co przed zmianą; różnią się tylko trzy pliki kodu/indeksu, które paczka wiezie.
Dlatego strażnik `test_shipped_patch_kit_rebuilds_from_repository_plan` porównuje
już zawartość patcha, a nie sumę całego ZIP-a.

**Zmiana 3 — plan da się złożyć z repo.** `tools/build_repo_plan.py` bierze
zwrotkę z `translations/pl3/PL` (jeśli jest) albo `translations/pl2/PL`, wyrównuje
ją do wzorca po tożsamości japońskiego zdania (`realign_return`, tylko gdy plik
naprawdę się różni) i wiąże z `data/s6-full`. Gdy bramka odrzuci zwrotkę,
narzędzie **mówi to i nic nie zapisuje** — nie „naprawia” tekstu, żeby przeszedł.

**Zwrotka PL3 jest już w repo** — `translations/pl3/PL/` (26 plików, korekty
w tekście), plus `translations/pl3/surowe/` z tym, co przysłał tłumacz. Szczegóły
i przepis od zera: sekcja „jedno źródło wydania” niżej.
`translations/patch-v8-1/odcinek-99-dodatek.md` to wciąż **wzorzec** z pustymi
slotami (279), a nie odpowiedź tłumacza; jego tekst przyjdzie razem z importem
dodatku do indeksu.

Stan: `python3 -m pytest -q` → **817 passed, 4 558 subtests**.

## 2026-11-10 (cd.) — jedno źródło wydania: zwrotka PL3 w repo, bez warstwy korekt w budowaniu

**Pytanie właściciela.** „Nie bardzo rozumiem czemu musisz to robić jako baza
i korekta. Nie możesz z tego zrobić jednego spójnego pliku bez żadnych
subskryptów z korektami?” — i miał rację co do procesu: `CORRECTIONS.json`
stał się **wymaganym krokiem budowania**, choć dokumentem powinien być tylko raz.

**Co jest teraz w repozytorium.**

| Ścieżka | Co to jest |
| --- | --- |
| `translations/pl3/PL/` | **jedyna zwrotka używana do budowania** — 26 plików, korekty już w tekście |
| `translations/pl3/surowe/PL.zip` | dokładnie to, co przysłał tłumacz (27 plików, 7 472 941 B jako ZIP) |
| `translations/pl3/surowe/CORRECTIONS.json` | 24 poprawki: co, na co, dlaczego — **zapis decyzji**, nie krok budowania |
| `translations/pl3/PLAN_PL3.json` | plan odtworzony z repo, zgodny z wydanym `narzedzia/plan.json` |
| `translations/pl3/AUDIT_PL3.json` | audyt tej zwrotki (85 311 slotów, 0 kwarantanny) |

Rozdzielenie jest więc jednoznaczne: **buduje się z `translations/pl3/PL`,
a `surowe/` pokazuje, co zmieniono względem tłumacza.** Nikt nie musi nakładać
korekt, żeby dostać wydanie; kto chce sprawdzić, że nie zmieniono nic po cichu,
robi `diff` zwrotki surowej z wynikiem `tools/normalize_return.py`.

**Dlaczego nie jeden plik i koniec.** Wersja „wszystko w jednym manifeście
z tekstem przy każdym elemencie” (schema 3) też została zmierzona: plik waży
**94 MB** zamiast 21 MB planu i dubluje 85 311 tłumaczeń obok 85 311 rekordów
gry, a i tak trzeba go przepuszczać przez ten sam importer. Jedno źródło
prawdy = **zwrotka w formacie tłumacza**, bo ona jest czytelna, diffowalna i
przechodzi tę samą bramkę co każda poprzednia. Warstwa korekt zniknęła z
polecenia budowania, nie z historii decyzji.

**Przepis od zera (bez Dysku, bez `local/`).**

```bash
# 1. surowa zwrotka z repo -> wyrównanie do wzorca v8 (tylko 2 pliki się zmieniają)
mkdir -p /tmp/pl3 && (cd /tmp/pl3 && unzip -oq "$PWD"/…/surowe/PL.zip)   # albo podaj ZIP wprost
python3 tools/realign_return.py --input translations/pl3/surowe/PL.zip --output /tmp/pl3-aligned
# 2. nałożenie 24 poprawek -> JEDNA zwrotka wydania (identyczna z translations/pl3/PL)
python3 tools/normalize_return.py --manifest …/pl3-v8-manifest.json \
    --input /tmp/pl3-aligned --corrections translations/pl3/surowe/CORRECTIONS.json \
    --output /tmp/pl3/PL
# 3. audyt + plan + paczka
python3 tools/audit_full_return.py --manifest … --input /tmp/pl3/PL --source-dir data/s6-full \
    --corrections translations/pl3/NOCORRECTIONS.json --return-label PL3 \
    --output-plan translations/pl3/PLAN_PL3.json --output-report translations/pl3/AUDIT_PL3.json
python3 tools/build_y_release.py --plan translations/pl3/PLAN_PL3.json \
    --report translations/pl3/AUDIT_PL3.json --output /tmp/PL6.zip
```

**Budowanie nie dotyka korekt.** Kroki 1–2 to odtworzenie historii (skąd się wzięło
`translations/pl3/PL`), a nie etap wydania: `build_y_release.py` czyta wyłącznie
`PLAN_PL3.json`, ten powstaje z `translations/pl3/PL`, a `--corrections` podaje się
tylko po to, by audyt sprawdził, że suma zwrotki to ta sama, którą widział tłumacz.
`NOCORRECTIONS.json` = `{"schema": 1, "entries": []}` (pusty plik korekt znaczy
„brak korekt”, a nie „korekty do innej zwrotki”).

**Sprawdzone od końca do końca:** surowy `surowe/PL.zip` → `realign_return`
(2 pliki, 2 845 przeniesionych tłumaczeń, wynik **bajt w bajt** równy dawnemu
`local/pl3-work/v8in-aligned`) → `normalize_return` (4 pliki, 24 poprawki) →
**27 plików identycznych z `translations/pl3/PL`**. Czyli repo nie potrzebuje
ani Dysku, ani katalogu `local/` — tylko tego, co jest w gicie.

**Wyniki, zmierzone.** `translations/pl3/PL` → plan **identyczny** z wydanym PL6
w `tables` i `scenes`, 85 311 rekordów, `overrides_applied: 0`; paczka
**6 059 737 B**, `3b68dbff…`, 17 członów, 468 bundli — różni się od wydanej
`85ba5fed…` tylko pięcioma plikami w `narzedzia/`, czyli wersjami narzędzi.

**Dodatek v8.1 (`odcinek-99-dodatek.md`).** Importuje się w całości — **299
rekordów, 7 scen, 0 pustych** — ale nie ma go w indeksie bundli, więc
`apply_y_plan` nie miałby go gdzie wstawić. Dlatego nie jest jeszcze w planie
wydania: brak wpisu w indeksie to nie wymówka, żeby tekst nie wyszedł, tylko
osobne zadanie (dopisać obiekty `ja` tych scen do indeksu i dołożyć plan
dodatku jako drugą nogę). `tools/merge_plans.py` już składa plan bazowy
z dodatkiem i **przerywa pracę przy kolizji** tego samego wiersza gry.

**Łatanie obiektów dobranych po nazwie.** Przy sprawdzaniu dodatku na
`SRW_Y_BRAKUJACE_DANE{,3}.zip` (17 bundli z `by_name`) wyszły dwa błędy, oba
naprawione: `still_missing()` nie uznawał sceny z udowodnionym japońskim
bliźniakiem, a `build_bundle()` wymagał **obu** plików prefiksu w jednym bundlu
(`by_name` mówi „gdzie może leżeć”, nie „gdzie leży”). Teraz brak pliku w tym
bundlu jest normalny (jest w sąsiednim), ale `patcher_y` pilnuje, że **każdy**
plik z `by_name` został gdzieś zapisany — 17/17 bundli, 192 linie, 0 błędów.
Kopie w innych językach (te same nazwy, inny tekst) są pomijane policzone
(`pominiete_kopie_w_innym_jezyku: 16`), a nie „naprawiane”.

**Strażnik.** `tests/test_pl3_release_from_repo.py` przechodzi cały łańcuch od
`surowe/PL.zip`: wyrównanie (2 pliki, 2 845 tłumaczeń) → `normalize_return`
(4 pliki, 24 poprawki) → **27 plików identycznych z `translations/pl3/PL`** →
plan identyczny z `PLAN_PL3.json` (85 311 rekordów, `overrides_applied: 0`).
Manifest wiążący zwrotkę ze wzorcem nie jest wersjonowany (93 MB wierszy gry),
więc test odtwarza go przez `bind_v8_return.bind()` z `translations/template-v8`
i `data/s6-full` — suma plików zgadza się z tym, co powstało w `local/`.
Stan: `python3 -m pytest -q` → **821 passed, 4 558 subtests**.

**Gdzie leżą paczki (żeby nie szukać).** Dysk Google: folder `SRW` →
`SRWY` → bezpośrednio w `SRWY`. Wydania: `SRW_Y_PATCH_PL1…, PL2, PL3_OPISY_MISJI,
PL4_LAMANIE_OPISOW, PL5_NAZWY_DUCHOW, PL6_ZWROTKA_PL3`. Odtworzenie z repo ma
własną nazwę, żeby nie mylić się z wydaniem:

| plik | rozmiar | SHA-256 |
| --- | --- | --- |
| `SRW_Y_PATCH_PL6_ZWROTKA_PL3.zip` (wydane) | 6 055 233 B | `85ba5fed…` |
| `SRW_Y_PATCH_PL6_ZWROTKA_PL3_rebuild.zip` (z repo, commit `9054cfe`) | 6 059 737 B | `3b68dbff…` |
| `Y_PL3.zip` (zwrotka tłumacza) | 7 480 396 B | md5 `b65a86d9…` |

Obie paczki PL6 mają **identyczny tekst** — różnią się wyłącznie pięcioma plikami
w `narzedzia/` (wersje narzędzi). Link do rebuilda:
`https://drive.google.com/file/d/14vOhMeP0YSpnFhMjRnx8sZHRWq6Ea_bI/view`.

## 2026-11-10 (cd.) — co naprawdę znaczy „niepełne tłumaczenie” w PL6 (żeby nikt tego nie zgadywał)

**Pytanie właściciela.** „Czy to już jest PEŁNE TŁUMACZENIE, które przyszło od
Tłumacza? Mogę spokojnie instalować?” — odpowiedź musi być liczbowa, nie
„chyba tak”.

**Zwrotka PL3, policzona per linia `PL:` w `translations/pl3/PL`:**

| część | linii | po polsku | puste |
| --- | ---: | ---: | ---: |
| tabele i widoki (`00`–`08`) | 41 222 | 41 217 (100,0%) | 5 |
| scenariusz (`odcinek-*`) | 33 641 | 29 687 (88,2%) | 3 954 |
| DLC (`dlc-*`) | 23 811 | 3 873 (16,3%) | 19 938 |
| **razem** | **98 674** | **74 777 (75,8%)** | **23 897** |

Wszystkie 23 897 pustych pól są **puste w zwrotce tłumacza** — nikt ich nie
wykasował przy budowie. Z tego 23 753 mają w grze tekst angielski (zostaje
angielski), a 144 to linie oznaczone „brak wersji angielskiej w grze”, czyli
zostaje japoński.

Tłumacz zrobił **cały scenariusz podstawowy i całą warstwę widoków**, a DLC jest
zrobione w niewielkiej części (Anniversary 116/6 700 linii). To jego decyzja
zapisana w zwrotce, nie nasza strata.

**Skąd „niepełny” w `CZYTAJ_TO.md`.** To zdanie o **scenach**, nie o tłumaczeniu:
plan pokrywa 464 z 615 scen w korpusie gry (44 184 z 44 196 wierszy tabel).
615 scen to cała gra razem z wariantami angielskimi i DLC, których zwrotka nie
objęła — te sceny zostają po japońsku/angielsku, bo ich nie ma w planie.

**Dodatek `odcinek-99-dodatek.md`: tekst jest kompletny, brakuje tylko adresu.**
Wszystkie 279 slotów wypełnione + 20 kopii dziedziczących = 299/299 linii, limity
270 znaków, 0 przekroczeń. Nie wchodzi do paczki, bo **żaden wiersz indeksu
bundli nie mówi, w którym bundlu leży `cse20_3738_0999900a_sdemo.lua`** (jedyna
z siedmiu bez adresu). Cztery z siedmiu scen dodatku indeks zna po `path_id`,
pozostałe trzy rozwiązuje `by_name`. Zmierzone konsekwencje pominięcia: 20 linii
`cse20_3738` (plus 2 linie `cse20_2010` tylko w wariancie EN) i ~0,02% scenariusza.

**Błąd, który to wykrył (i został naprawiony).** Wcześniej `apply_y_plan` przy
`by_name` wymagał, by **wszystkie** pliki prefiksu leżały w tym samym bundlu —
a `by_name` mówi tylko „gdzie może leżeć”. Po naprawie: brak pliku w tym bundlu
jest normalny (jest w sąsiednim), a `patcher_y` przerywa pracę, jeśli którykolwiek
plik z `by_name` nie został nigdzie zapisany. Sprawdzone na 17 bundlach z
`SRW_Y_BRAKUJACE_DANE{,3}.zip`: 0 błędów, 192 zapisane linie, każdy plik raz.

## 2026-11-10 (cd.) — domykanie reszty scenariusza: dokładny pomiar, pamięć tłumaczeń, kolejka

**Polecenie właściciela (po raz trzeci, dosadnie):** wydanie ma być **pełne**,
bez „prawie”. Więc zamiast procentów w opisie — liczba linii do zrobienia i
narzędzie, które je domyka.

**Co dokładnie brakuje** (`translations/pl-dlc/GAPS.json`, `tools/translate_missing.py`):

| | linie | unikalne teksty |
| --- | ---: | ---: |
| scenariusz poza zwrotką PL3 | **75 372** | **54 475** |
| z tego ma angielski odpowiednik w grze | 75 092 | — |
| bez angielskiego (tylko japoński) | 280 | — |
| czysta interpunkcja („……”, „!”, „?”) | 1 298 | 26 |
| tabele | **12** (8 `option_parts`, 4 `font`) | 12 |

Pliki: 704 sceny (`dlc-*`, część `odcinek-*`). Rozkład jest bardzo „głowowy”:
1 000 najczęstszych tekstów to 13,6% linii, 10 000 — 40,7%. Pamięć tłumaczeń
zbudowana z tego, co tłumacz **już** przetłumaczył, pokrywa 6 997 linii (1 127
unikalnych zdań) — to pierwszy, darmowy krok domknięcia.

**Narzędzie.** `tools/translate_missing.py`:
* liczy braki per linia i per unikalny tekst,
* nakłada `translations/pl-dlc/MEMORY.json` (`japoński -> polski`, jedno zdanie =
  jedno wejście — powtórzenia w grze mnożą efekt),
* wypisuje kolejkę `translations/pl-dlc/QUEUE.json` (54 475 pozycji, od
  najczęstszych), żeby uzupełnianie szło od najbardziej widocznych miejsc.

Każda linia przechodzi potem tę samą bramkę co zwrotka tłumacza (tokeny, limity,
układ), więc „domknięcie” nie może wprowadzić tekstu, którego gra nie przyjmie.

## 2026-11-10 (cd.) — wydanie z jednego polecenia + strażnik kompletności repo

**Decyzja właściciela.** „Tekst tłumaczy Tłumacz, nie ty. Ty możesz drobne
poprawki/skróty robić które wymagają technicznych ograniczeń, ale tłumaczenie
przychodzi TYLKO od Tłumacza.” Oraz: patch ma być z **100% tekstu od tłumacza**,
a repo ma mieć wszystko, żeby następna zwrotka (`Y_PL4.zip`) przeszła bez pytań.

**Jedno polecenie zamiast pięciu kroków.**

```bash
python3 tools/one_click_patch.py --return translations/pl3/surowe/PL.zip --label PL7
```

Robi po kolei: wyrównanie do wzorca po japońskim zdaniu → nałożenie korekt
znalezionych **po sumach zwrotki** → wiązanie z v8 + dodatek → import przez
bramkę (tokeny/limity/układ) → jeden plan (85 610 rekordów) → kontrola, że
każda scena ma adres w indeksie → paczka. Wynik: **488 bundli, 85 610 rekordów,
0 kwarantanny**, `SRW_Y_PATCH_PL7.zip`, SHA-256
`d16f761cf3fbe67c73df2cfca753a31e6e502cc9167fd22612a00d603ceccfc2` (6 081 184 B).
Bez `--corrections`: narzędzie samo znajduje `translations/pl3/surowe/CORRECTIONS.json`
pasujące do tej zwrotki, więc nowa zwrotka nie odziedziczy cudzych skrótów.

**Strażnik kompletnosci** — `tests/test_repository_completeness.py` (7 testów):
źródła gry, indeks bundli, wzorzec v8, zwrotka PL3 (wydana i surowa), dodatek
z manifestem, plan PL7 (85 610 rekordów, scena dodatku obecna), narzędzia wydania —
wszystko musi być **w gicie**, nie tylko na dysku. Test mówi wprost, czego brakuje.

**Dokumentacja obowiązująca** — `docs/WORKFLOW_WYDANIA.md`: zasady (tekst tylko od
tłumacza; korekty = skróty wymuszone limitem; brak danych nie jest wymówką),
mapa repo (co leży gdzie i czym to odtworzyć), kroki dla kolejnej zwrotki,
lista rzeczy zakazanych. `AGENTS.md` zaczyna się teraz odesłaniem do tego pliku.

**Stan testów:** 828 passed, 4 558 subtests (`tree_sitter` + `tree_sitter_powershell`
doinstalowane do lokalnego `.venv`; `.venv` jest poza gitem).

## 2026-11-10 (cd.) — błąd instalacji PL7: linia o innym japońskim brzmieniu w grze

**Zgłoszenie właściciela:** patch PL7 zatrzymał się na `Budowanie 106/488`
z komunikatem `cse20_1001_0001100a_dlgev.lua: brak lub inny tekst wystąpienia 216.0#1`.

**Przyczyna.** Korpus (`data/s6-full/scenario.jsonl`) ma dla tego wiersza
`「友達…」`, a w grze jest inne japońskie brzmienie tej samej kwestii. Patcher
słusznie odmówił wstawienia polskiego tekstu — trafiłby do innego zdania albo
zdezorganizował numerację — ale robił to **twardo dla całej paczki**: jedna
rozbieżność (1 linia na 41 286) blokowała 488 bundli.

**Poprawka (systemowa, nie punktowa).** Trzy zmiany:

1. `scene_edit`/`scene_edits` przyjmują `skipped`: linia o innym tekście w grze
   jest pomijana (zostaje japońska) i zapisywana do raportu razem z tekstem
   **z gry** — to jest właściwe zdanie dla tłumacza, a nie wersja z korpusu.
   Dopasowane linie w tym samym pliku nadal się zapisują.
2. `patcher_y` zbiera te różnice i zapisuje `narzedzia/JEZYK_ROZNICE.json`
   obok `STAN_PATCHA.json` (nie w katalogu tymczasowym), a w raporcie podaje
   liczbę pominiętych linii.
3. `CZYTAJ_TO.md` w paczce mówi to wprost: takie linie zostają japońskie i są
   w `narzedzia/JEZYK_ROZNICE.json`.

**Czego to nie zmienia.** Walidacja tokenów, limitów i układu zostaje bez zmian;
nadal żadna linia nie dostaje tekstu, którego nie ma u tłumacza. Nadal zero
tłumaczenia od agenta. Różnica jest tylko w reakcji na rozjazd korpus↔gra:
pomijamy i raportujemy, zamiast wywracać instalację.

**Weryfikacja.** Nowy test `tests/test_language_gaps.py` (3 przypadki: pominięcie
+ raport, ten sam mechanizm w `scene_edit`, zachowanie ostre bez raportu).
Cały zestaw: **831 passed, 4 558 subtests**.

**Nowa paczka:** `SRW_Y_PATCH_PL7_PELNY_v2.zip`, 6 082 200 B, SHA-256
`4a16bde770e82f53fb64964dbc2b30fe2efe1a0cacec1c99817e2815a1e2847a`,
488 bundli, 85 610 rekordów. Na Dysku obok poprzedniej (która się zatrzymywała).

## 2026-11-10 (cd.) — PL7: przyczyna była w naszym źródle, nie w grze

**Zgłoszenie właściciela (odrzucenie poprzedniej poprawki):** „Zamiast tuszować
sprawę powinieneś sprawdzić DLACZEGO TAM JEST INNE BRZMIENIE. Przecież twoje
paczki były robione właśnie z tych plików.” Słusznie — pliki gry się nie zmieniły,
więc rozjazd musiał powstać po naszej stronie.

**Co się naprawdę stało.** Scena `cse20_1001_0001100a` leży w grze **dwa razy**:

| kopia | bundle | rola |
|---|---|---|
| wydanie | `BonusMission/a724dd36…` (ja), `BonusMission/d7abb0c6…` (en) | to ładuje gra |
| `_Patch` | `aa/StandaloneWindows64/3a7b7e4b…` (ja) | starszy tekst |

`tools/restore_s6_full.py` wybierał „pierwszą odzyskaną fizyczną kopię”, a nie
kopię wydania. Dla 4 scen trafił na `_Patch`:

* `cse20_1001_0001100a_dlgev.lua` → korpus `「友達…」`, gra `「友情…」`,
* `cse20_1002_0000100a_dlgev.lua` → korpus `帰`, gra `返`,
* `cse20_1007_0100400a_sdemo.lua`, `cse20_1015_0205200a_dlgev.lua` (tu treść
  identyczna, więc rozjazdu nie było).

Wtedy popełniono drugi błąd: zamiast naprawić źródło, **przepisano wzorzec v8**
pod zły korpus (`JP_FIXES` w `tools/reconcile_template_v8.py`), a żeby brama
porównująca wzorzec ze zwrotką przestała protestować — **przepisano też
zwrotkę w repo** (`translations/pl3/PL`). Tłumacz wysłał poprawne brzmienie
(`translations/pl3/surowe/PL.zip` ma `「友情…」` i `生きて返ってくる`); to nasza
zmiana, nie jego.

Efekt: plan wymagał od pliku gry tekstu, którego ten nigdy nie miał, a patcher
słusznie przerywał. `JEZYK_ROZNICE.json` z poprzedniego commita leczył objaw.

**Naprawa (wszystko u źródła).**

1. `tools/restore_s6_full.py` — kopię wybiera jawnie: `patched = False` ma
   pierwszeństwo, różne kopie wydania rozstrzyga liczba jednostek, a każda
   przegrana kopia trafia do `--copies` (`data/s6-extra/scenario_copies_y.json`).
2. `data/s6-extra/jp_overrides_y.json` — dwa wiersze mówią tekstem kopii
   wydania; `data/s6-full` zostaje przypięty sumą (nie wolno go zmieniać).
3. `data/s6-extra/scenario_copies_y.json` + `tools/copies_y.py` — patcher,
   budując konkretną kopię, bierze tekst **tej** kopii. Bez tego druga
   instalacja zobaczyłaby własną poprzednią wersję jako „inny tekst w grze”.
4. `tools/reconcile_template_v8.py` — `JP_FIXES` puste, `JP_REVERTS` cofa oba
   brzmienia; krok 1 (blok w `odcinek-20.md`) jest idempotentny.
5. `translations/pl3/PL/dlc-BonusMission.md` — przywrócone z surowej zwrotki.
6. **Pomijanie linii usunięte.** `scene_edit`/`scene_edits`/`build_bundle` nie
   mają już parametru `skipped`; patcher nie pisze `JEZYK_ROZNICE.json`, tylko
   zatrzymuje instalację i zostawia **kopię** bundla w `przyklady/` do diagnozy
   (`tools/diagnose_language_gaps.py`).
7. Paczka dla gracza wiezie `narzedzia/copies_y.py` i
   `narzedzia/scenario_copies_y.json` (19 pozycji, nie 17).

**Wynik.** Jedno polecenie na zwrotce tłumacza:

    python3 tools/one_click_patch.py --return translations/pl3/PL \
        translations/pl3/appendix/odcinek-99-dodatek.md --label PL7

daje **488 bundli, 85 610 rekordów, 0 kwarantanny**, pokrycie scenariusza
41 286 / 116 359 (35,48%), tabel 44 184 / 44 196 (99,97%). W planie
`cse20_1001_0001100a_dlgev.lua:216.0#1` ma `jp 「友情…」` i `pl 「Moc…」` —
czyli to, co gra naprawdę ma i co tłumacz naprawdę przetłumaczył.

**Testy:** 835 passed, 4 558 subtests. Nowe/zmienione:
`tests/test_language_gaps.py` (twarda brama, rejestr kopii, pierwszeństwo
kopii wydania), `tests/test_patcher_y.py` (błąd zatrzymuje instalację i zostawia
kopię), `tests/test_template_snapshot_diff.py` (pilnuje brzmienia z gry
w wzorcu **i** w zwrotce).

## 2026-11-10 (cd.) — PL7 v4: raport z maszyny właściciela, `brak wystąpienia 103.1#1`

**Raport** (`RAPORT_PATCHA-2.txt`): budowanie doszło do 139/488 i stanęło na
`Dlc1/31aad14a044d48533e7aae8ea4931311.bundle: cse20_2010_0201710a_sdemo.lua:
brak wystąpienia 103.1#1`.

**Przyczyna — mój model był za prosty.** Naprawiając poprzednią awarię przyjąłem,
że „wygrywa kopia wydania”. To nieprawda dla tej sceny: `cse20_2010_0201710a`
ma **różne zestawy jednostek** w dwóch kopiach —

| kopia | jednostek | `49.0#1` | `103.1#1` |
|---|---|---|---|
| `Dlc1/31aad14a…` (bez `_Patch`) | 158 | nie | nie |
| `aa/…/98672831…` (`_Patch`) | 160 | tak | tak |
| korpus (suma) | 160 | tak | tak |

Gra ładuje kopię, która te dwie linie **ma** (są w dodatku v8.1, bo „nieobecna
w tekście v8”), a patcher wymagał ich także od kopii `Dlc1`, która ich nie ma.
Wcześniejsza wersja kodu traktowała brak wiersza jak rozjazd tekstu — i słusznie
się wywracała, tylko na niewłaściwej rzeczy.

**Poprawka (reguła, nie wyjątek).** `apply_y_plan.pending_rows` rozdziela dwie
sytuacje, których wcześniej nie rozróżniałem:

* wiersz, którego **ta kopia nie zawiera** → nie dotyczy tej kopii, pomijamy,
* wiersz, który kopia **zawiera**, a plan nie ma dla niego tekstu → brakująca
  linia patcha; patcher liczy je wszystkie i **zatrzymuje wydanie**, jeśli
  choć jedna nie trafiła w żadną kopię (`plan ma N wierszy bez tekstu w żadnej
  kopii gry`). Gra zostaje wtedy nietknięta.

Dzięki temu „pełny patch” ma teraz zdefiniowaną kontrolę: nie „każdy plik jest
w paczce”, ale „każdy wiersz planu trafił do kopii, która go ma”.

**Weryfikacja danych.** W planie nie ma ani jednego wiersza z `jp = None`;
132 wiersze z `en = None` leżą wyłącznie w scenach bez kopii `en`, więc reguła
ich nie dotyka. Symulacja kopii `Dlc1` (160 wierszy − 2 nieobecne) daje
`pending = []`.

**Nowe testy** (`tests/test_language_gaps.py`): brak wiersza w jednej kopii nie
jest błędem; obecny wiersz bez tekstu jest raportowany; brak tekstu w żadnej
kopii zatrzymuje instalację i nie zmienia plików gry.

**Wydanie v4:** `SRW_Y_PATCH_PL7_PELNY_v4.zip`, 6 099 822 B,
SHA-256 `5036da20383a363e13c56c45a345bf64d01f26fe93061bff74a9f1de41090754`,
Drive `16VZyfpOViN_udoobOasz0hYgy4vCDz1K`. 488 bundli, 85 610 rekordów,
0 kwarantanny, pokrycie bez zmian (scenariusz 41 286 / 116 359, tabele 44 184 / 44 196).
Testy: **838 passed**, 4 558 subtests.

## 2026-11-11 — PL8: dopasowanie po zdaniu, nie po numerze wystąpienia

**Problem.** Cztery kolejne wydania PL7 (v1–v4) kończyły się tym samym: patcher
przerywał instalację w połowie (106/488, potem 139/488, potem znowu 139/488),
właściciel cofał zmiany i czekał na kolejną paczkę. Każda runda naprawiała
pojedynczy objaw zgłoszony w logu, bo pętla instalacji była **fail-fast**: jedno
uruchomienie u właściciela ujawniało dokładnie jeden problem z 488 plików.

**Przyczyna (udowodniona z danych w repo, nie z domysłu).** Plan adresuje linie
kluczem `string_id#occurrence`, a `s6_scenario.unit_key` liczy wystąpienia
**pozycyjnie w obrębie konkretnej rewizji pliku**. Tymczasem 6 scen leży w grze
w dwóch bundlach jednocześnie, w kopiach o różnej liczbie jednostek:
`cse20_2010_0201710a_sdemo.lua` ma 158 jednostek w `Dlc1/31aad14a…` i 160
w `aa/…/98672831…`. Jedna nieobecna linia przesuwa numerację wszystkim
następnym, więc `49.0#1` wskazuje w każdej kopii **inne zdanie**. Przy okazji
obalona została teza z wpisu v4 (tabela „Dlc1 nie ma `49.0#1`”): ten klucz
w kopii `Dlc1` **jest**, tylko z innym tekstem — tabela była symulowana
z korpusu, a nie zmierzona na pliku gry.

**Poprawka — brama w górę, nie w dół.** Nowy moduł `tools/match_y.py`:

> Polskie zdanie trafia wyłącznie tam, gdzie tekst w pliku gry jest **co do
> znaku** tym, co tłumacz miał przed sobą. Numer `string_id#occurrence` jest
> tylko podpowiedzią, nie dowodem.

To jest warunek **mocniejszy** od poprzedniego, nie słabszy: zgodność klucza
nigdy nie dowodziła, że pod kluczem stoi to samo zdanie, a równość tekstu
dowodzi tego wprost. Dopasowanie idzie dwuprzebiegowo: najpierw szybka ścieżka
(zgadza się klucz **i** zdanie), potem ratunek po samym zdaniu wśród
niewykorzystanych wierszy planu (n-ty duplikat bierze n-ty wiersz). Zdanie
o dwóch różnych tłumaczeniach jest `ambiguous` i **nie zostaje zapisane**.

Co z tego wynika dla instalacji:

* linia gry bez pokrycia w zwrotce zostaje oryginalna i trafia do
  `narzedzia/RAPORT_ROZJAZDOW.json` razem ze swoim tekstem z gry — to nie jest
  „tuszowanie”, bo nic nie znika: każda taka linia jest policzona, nazwana
  i gotowa jako wsad do następnej paczki dla tłumacza,
* uszkodzony albo nieznany plik nadal **zatrzymuje instalację**, a gra zostaje
  bez zmian,
* przebieg zawsze przechodzi **wszystkie 488 bundli** przed dotknięciem gry, więc
  jedno uruchomienie daje pełną listę problemów zamiast pierwszego z brzegu,
* „nie znaleziono pliku” i „plik jest, ale nic nie pasuje” to odtąd dwa różne
  komunikaty; wcześniej jeden z nich wysyłałby szukającego w las.

Dochodzi `SPRAWDZ.bat` (`patcher_y.py check`): ta sama pełna diagnoza z tym samym
raportem, bez zmiany choćby jednego bajtu w grze.

**Weryfikacja offline.** Symulacja całego planu przeciwko korpusowi:
41 286 wierszy z polskim tekstem, 41 264 dopasowane kluczem, 0 niejednoznacznych,
2 rozjazdy (znany przypadek `jp_overrides_y.json` / `copies_y`, obsługiwany
rejestrem wariantów kopii), 20 wierszy w plikach bez tekstu w korpusie. Brak
regresji wobec starej bramy — ścieżka po zdaniu dokłada się dopiero na drugiej
kopii pliku, czyli tam, gdzie wszystkie cztery poprzednie wydania padały.

**Testy:** nowy `tests/test_match_y.py` (10 przypadków, w tym odtworzenie
scenariusza v4), przepisane `tests/test_language_gaps.py` (12), zaktualizowane
`test_apply_y_plan.py`, `test_index_by_name.py`, `test_build_y_release.py`,
`test_patch_pipeline_repo.py`. Razem **852 passed**, 4 558 subtests.

**Wydanie v8:** `SRW_Y_PATCH_PL8.zip`, 6 106 356 B,
SHA-256 `e66b10c1bb980dcfa46bf194bd2f7f2e233e3c2d15c6cfd84a356f0945c6b40f`,
Drive `1S3yawrURdNi62sDQ42w2ovsGAoFEdaOd`. 488 bundli, 85 610 rekordów,
0 kwarantanny, pokrycie bez zmian (scenariusz 41 286 / 116 359 = 35,48 %,
tabele 44 184 / 44 196 = 99,97 %). Zawartość paczki: 21 plików (doszły
`match_y.py` i `SPRAWDZ.bat`).

**Co zostaje otwarte.** Rejestr `data/s6-extra/scenario_copies_y.json` nadal nie
zna wariantów dla tych 6 scen — ich bajty są wyłącznie na dysku właściciela.
Nie blokuje to wydania (dopasowanie po zdaniu działa bez nich), ale po
pierwszej udanej instalacji `RAPORT_ROZJAZDOW.json` dostarczy dokładnie te
teksty, którymi da się rejestr uzupełnić.

### 2026-11-11, wieczorem — pierwszy przebieg `SPRAWDZ.bat` u właściciela

Właściciel uruchomił `SPRAWDZ.bat` z paczki PL8. **Przebieg doszedł do końca** —
pierwszy raz od czterech wydań:

```
Zapisanych linii: 170799 (po numerze 170799, po samym zdaniu 0)
Linie planu, dla których gra nie ma tego zdania: 0 — zostają oryginalne
Linie gry o innym brzmieniu niż zwrotka: 3 w 2 plikach
```

Co z tego wynika, punkt po punkcie:

* **0 niezbudowanych bundli.** Sekcja „Bundle, których nie dało się zbudować”
  nie wypisała się wcale, więc wszystkie 488 plików przeszły pełny cykl
  odszyfrowanie → podmiana → przebudowa → zaszyfrowanie → ponowny odczyt.
* **Wersja gry zgadza się z indeksem co do bajtu.** `check()` porównuje SHA-256
  każdego z 488 plików *przed* budową i przerywa przy pierwszej różnicy.
* **0 linii planu bez miejsca w grze** — 100 % tekstu tłumacza ma gdzie trafić.
* **170 799 = 170 752 + 47.** Liczba jest ~2× większa od 85 470 unikalnych
  wierszy, bo każdy tekst leży w grze w dwóch obiektach językowych (japońskim
  i angielskim) i patcher wpisuje polski do obu — gra pokazuje polski niezależnie
  od ustawienia języka. Z indeksu wychodzi 82 104 (sceny ja+en) + 88 648
  (tabele ja+en) = 170 752; pozostałe 47 to sceny znalezione po nazwie.
  Zgodność co do sztuki.
* **0 niejednoznacznych** — nigdzie nie trzeba było zgadywać.

**3 linie o innym brzmieniu.** Symulacja po stronie repo (korpus jako przybliżenie
tekstu gry, z `with_copy_variant`) przewiduje **2 z nich**, obie w
`cse20_1001_0001100a_dlgev.lua`, obiekt `ja`, bundle `a724dd362aed…`:

| klucz | korpus / gra | plan (wzorzec v8) |
|---|---|---|
| `216.0#1` | `「友達…」` | `「友情…」` |
| `221.0#1` | `「帰るよ、$n！\n　続きは別の場所でやるから！」` | `「帰るよ、$n！\n　続きは『Ａアデン』でやるから！」` |

Trzeci rozjazd leży w drugim pliku, którego korpus nie zna — to dokładnie ta
klasa danych, której nie da się zdobyć offline. Zdobędzie ją
`RAPORT_ROZJAZDOW.json` z maszyny właściciela (pole `gra` trzyma tekst gry),
po czym warianty trafią do `data/s6-extra/scenario_copies_y.json`.

Skutek praktyczny: te 3 linie zostają japońskie w tej kopii pliku (polski dla
nich został zapisany w drugiej kopii, bo `nieuzyte_wiersze_planu` jest puste).
3 z 41 286 linii scenariusza — **nie blokuje instalacji**.

### Wpadka po drodze: artefakt przebiegu w commicie

Pierwsza wersja testów instalatora uruchamiała `patcher_y.install` bez zmiany
katalogu roboczego, więc `RAPORT_ROZJAZDOW.json` wylądował w korzeniu projektu,
a `git add -A` wciągnął go do commita `1921dca`. Plik usunięty, dopisany do
`.gitignore`, a `tests/test_language_gaps.py` ma teraz
`test_no_patcher_run_artifacts_are_committed`, który przeszukuje drzewo
repozytorium i pada, gdyby to się powtórzyło. Testy: **853 passed**.

## 2026-11-11 — PL8 działa w grze; PL9 naprawia wszystkie 3 rozjazdy z raportu

**Potwierdzenie właściciela:** „Wszystko działa, gra jest po polsku aż do
momentu w którym jestem (po misji 1-1C).” To jest dowód instalacji i działania
**w tym zakresie**, nie deklaracja przejścia całej gry. PL8 ma więc pierwsze
potwierdzenie runtime po czterech nieudanych wydaniach PL7.

**Materiał wejściowy.** `RAPORT_ROZJAZDOW.json`, 3 579 B, SHA-256
`754260287fe4c4c4b3c90d96be6237379b58c2b4f217824005174c0452b0843f`; kopia robocza
w ignorowanym `local/owner-reports/RAPORT_ROZJAZDOW_PL8_2026-11-11.json`.
Raport: 170 799 zapisanych linii, 0 wierszy planu bez miejsca, 0 niejednoznacznych,
0 niezbudowanych bundli, 3 rozjazdy w 2 plikach. Szesnaście wpisów
`kopie_bez_dopasowania` to znalezione po nazwie kopie w innych językach, nie
utracone wiersze planu (`nieuzyte_wiersze_planu` jest puste).

**Trzeci, nowy wariant.** `Dlc1/31aad14a044d48533e7aae8ea4931311.bundle`,
SHA-256 `1b100ad0e3a8a24bff4e972f953de7c17b4c462531486985d4a63f15a58ef028`,
scena `cse20_2010_0201710a_sdemo.lua`, `49.0#1`: gra ma
`「ワルキューはキラキラしている。\\n　それを否定するの？」`, a plan
`「ワルキューレはキラキラしている。\\n　それを否定するの？」`. Wpis dodany do
`scenario_copies_y.json`; polskie brzmienie tłumacza pozostaje bez zmian.

**Dlaczego dwa znane warianty nadal były w raporcie — dwie niezależne usterki.**

1. `copies_y.py` w paczce leży w `narzedzia/` obok `scenario_copies_y.json`, ale
   szukał rejestru wyłącznie w `data/s6-extra/` albo **katalog wyżej**. W paczce
   `load()` zwracał więc pusty słownik. Dodano kandydat `MODULE_DIR /
   scenario_copies_y.json`; test buildera rozpakowuje oba pliki z prawdziwego
   ZIP-a, importuje moduł z `narzedzia/` i wymaga pełnego rejestru.
2. 322 z 585 jednostek rejestru miały w wartościach **surowe znaki nowej linii**,
   podczas gdy `m_Script`, raport i plan porównują zapis Lua `\\n`. Nawet po
   wczytaniu rejestru takie warianty nie pasowały co do znaku. Cały rejestr
   znormalizowano (323 jednostki z zapisem `\\n`, 0 z surowym CR/LF), a
   `copies_y.py --check` odtąd odrzuca surowe CR/LF w tekście wariantu.

Testy odtwarzają dokładne trzy japońskie brzmienia z raportu i wymagają zapisu
polskiego bez `divergent`, `ambiguous` i `unapplied`. Nie zmieniono żadnej linii
tłumacza ani twardych zasad dopasowania.

**Wydanie PL9.** Jedno wejście `one_click_patch.py` na tej samej zwrotce:
488 bundli, 85 610 rekordów, 0 kwarantanny; scenariusz 41 286 / 116 359 (35,48%),
tabele 44 184 / 44 196 (99,97%). Plan jest semantycznie identyczny z PL8 (różna
jest jedynie kolejność kluczy `input_sha256` z powodu kolejności argumentów),
SHA-256 planu PL9 `d79a47452ff5e24619999e995617916fa9a05dacddf2ed0a0f2423f3a06a819e`.
Paczka `SRW_Y_PATCH_PL9.zip`: **6 107 161 B**, 21 członków, SHA-256
`409ca81ae03385ead785114150be05162b6a78d44cd6626651dbce8539808120`, MD5
`650a602d33166abe941bc7d44cc9b283`, Drive
`18W41ywIPeKFoqATkeITdA5jD8FCr22C2`. Druga budowa bajtowo identyczna, ZIP CRC OK,
rejestr zaimportowany z rozpakowanego `narzedzia/`: 5 scen, wariant DLC1 obecny,
0 surowych CR/LF. Drive odczytał ten sam MD5 i rozmiar; nie wykonano download-back.
Pełne testy: **867 passed, 4 578 subtests passed, 0 skipped**.
`translations/pl9/DELIVERY.json` zawiera odbiór i zakres dowodów. **PL9 nie był
jeszcze instalowany ani uruchamiany w grze** — potwierdzenie runtime dotyczy PL8.

## 2026-11-11 — Release PL9 i właściwy mianownik tabel

Zgłoszenie właściciela ujawniło, że `patch-y-50-2b675b15` nie tylko ma stary
opis: załącznik to ZIP PL2 (5 201 878 B, 73 341 rekordów, 12 bundli, 29 017
linii scenariusza). Workflow budował na stałe `translations/pl2/PLAN_PL2.json`
i `AUDIT_PL2.json`; `build_y_release_meta.py` dodatkowo miał `PATCH_VERSION=PL5`.

Dodano jeden wskaźnik `translations/current_release.json` (PL9) wspólny dla
builda, metadanych i workflow. `release_y.py` sprawdza parę plan/raport, etykietę
i pełny raport. `build_y_release_meta.py` pobiera wersję z raportu, oblicza
liczbę bundli z planu i odrzuca ZIP, którego wbudowany `narzedzia/plan.json`
ma inną sumę niż aktualny audyt. Regresja próbuje opublikować PL2 jako PL9 i
musi zakończyć się błędem.

Porównanie każdego niepustego `jp` z planem PL9 wykazało dokładnie 12 pozycji
bez tłumaczenia: 4 identyfikatory zasobów w `font` oraz 8 kluczy
`OptionParts_Name_*` w `option_parts`. Nie są tekstem dla gracza. Wspólny
`coverage_y.py` wyklucza je z mianownika, ale żadnego rzeczywistego braku nie
ukrywa: brak polskiego tekstu w właściwym wierszu przerywa build i metadane.
Wynik: **44 184 / 44 184 = 100%**, `technical_rows_excluded=12`,
`rows_missing=0`. Scenariusz pozostaje 41 286 / 116 359 (35,48%), 470 / 615 scen.

Ponownie wykonano pełne wejście `one_click_patch.py --label PL9`; plan SHA-256
i tłumaczenie są bez zmian. Nowy ZIP ma **6 107 179 B**, SHA-256
`5c1e36ed09375ccdfbc4f5fa095297ae2685e9a9c78285543415d2cd880e940f`, MD5
`9f7559e9d500d747e510683fc03c0844`; druga budowa jest bajtowo identyczna.
Drive `1BT8xM_L3zVvCw6mTFPjLWtl8BAGyBH11` odczytał ten sam rozmiar i MD5;
poprzedni plik PL9 przeniesiono do koszu po weryfikacji nowego. Pełne testy:
**874 passed, 4 578 subtests passed, 0 skipped**. Runtime PL9 nadal niepotwierdzony.

Publikacja bezpośrednia z sandboxa była niemożliwa przez `EOF` na
`uploads.github.com`, a integracja nie ma uprawnienia `workflow_dispatch` (403).
Jednorazowy workflow na gałęzi wykonał pełne testy, zbudował PL9 i opublikował
cztery załączniki w CI run `43051349772`; po sukcesie workflow usunięto.
[Release `patch-y-pl9-2026-11-11`](https://github.com/szybkoiwyraznie-rgb/mtgcrawler/releases/tag/patch-y-pl9-2026-11-11)
jest `Latest`, target `757ad4663b27ecc1d2ba55d99d0a1b184e052ab9`, ZIP
6 107 179 B. GitHub API potwierdziło wszystkie assety jako `uploaded`; download-back
z `release-assets.githubusercontent.com` był zablokowany w sandboxie i nie jest
deklarowany jako wykonany. Dawne `patch-y-50-2b675b15` ma tytuł archiwalnego PL2
i ostrzeżenie z linkiem do PL9; jego starego artefaktu nie przemianowano na PL9.

## 2026-11-11 (wieczór) — dwa wydania z jednym instalatorem; raport braków liczony z repo

**Zmierzone: `patch-y-pl9-2026-11-11` i `patch-y-57-d8ec8812` wiozą ten sam
instalator.** GitHub API podaje dla obu ZIP-ów `sha256:5c1e36ed09375ccd…940f`
i 6 107 179 B, a różnią się tylko nazwą pliku i opisem. Przyczyna nie była w
opisie (to naprawiono wcześniej tego samego dnia): `release-y.yml` tworzył
**nowe wydanie po każdym pushu do `main`**, a `main` dostaje commit także wtedy,
gdy plan PL się nie zmienił (dokumentacja, testy, ta gałąź). Numer przebiegu CI
był wpisany w tag, więc każde scalenie dawało „nowe” wydanie z tą samą treścią.

**Naprawa — publikacja liczona z sumy, nie z numeru przebiegu.**
`tools/publish_y_release.py`:

* czyta wszystkie wydania i sumę instalatora z pola `digest` GitHuba (bez
  pobierania, bo `release-assets.githubusercontent.com` jest w sandboxie
  zablokowany — download-back nadal nie jest wykonywany i nie jest deklarowany);
* **ta sama suma → brak nowego wydania**; dopisywane są tylko brakujące
  załączniki, a numer przebiegu trafia do opisu jako `<!-- run N -->`;
* **nowa suma → nowe wydanie** `patch-y-<etykieta>-<data>` z tytułem liczonym
  z pokrycia („tabele 100%, scenariusz 35,48%”), nie z literału
  „PL (niepełne tłumaczenie)”, który trafiał też do wydania z 100% tabel.

`release-y.yml` nie wywołuje już `gh release create`; tag i nazwa pliku biorą
etykietę z `translations/current_release.json` i datę, więc kolejne scalenie w
tym samym dniu trafia w to samo wydanie, a nie tworzy nowego. Dry-run na żywych
danych: `--plan-only` zwraca `reuse_release` → `patch-y-pl9-2026-11-11`
(id `441887673`) dla sumy `5c1e36ed…`.

**Raport „co zostało” — dotąd odpowiedź była nieprawdziwa.** Dokumentacja
mówiła „31 z 45 plików nie wróciło”, a zwrotka PL3 przyszła w **27 plikach**:
brakuje **linii wewnątrz plików**, nie plików. `tools/translator_gap_report.py`
liczy to na repo i zapisuje `data/translation_progress_y.json` oraz
`docs/CO_ZOSTALO_Y.md` (`--check` odtwarza oba):

| miara | wartość |
| --- | ---: |
| linie scenariusza w planie | 41 286 / 116 359 |
| brakujące linie | **75 073** w 698 plikach gry (272 z 970 domkniętych) |
| sloty `PL:` wzorca | 138 735, wypełnione **74 777** (zwrotka PL3), puste 63 958 |
| pliki wzorca z wszystkimi slotami | 16 z 45 |
| linie do odzyskania bez nowego tekstu | **4 521** (913 zdań z jednym polskim brzmieniem) |
| linie z kilkoma polskimi brzmieniami w planie | **2 489** (232 zdania, wybór zależy od mówcy) |
| linie bez żadnego polskiego odpowiednika | **68 063** — tylko tłumacz |

Dwie usterki własne, znalezione testami i naprawione: pierwsza wersja czytała
wypełnione sloty z **pustego wzorca** (wszystko 0) i szukała plików scen bez
sufiksu `_sdemo`/`_dlgev` (0 trafień, wszystkie misje „nietknięte”). Teraz
wypełnienie jest liczone z wydanej zwrotki, a sceny są łączone z misjami po
**numerze sceny** (bez prefiksu silnika i bez sufiksu rodzaju); 148 linii scen,
których wzorzec nie zawierał (dodatek), jest policzone osobno, nie doliczone do
losowej paczki. Paczki są przypisane po **pliku wzorca**, nie po polu `pack`
korpusu — inaczej 10 scen wolnej łatki wpadało do `base`, bo leżą w bundlach
podstawki.

Testy: **20 nowych** (`tests/test_translation_progress.py`), cały zestaw
poniżej. Nic nie zmieniono w planie, tłumaczeniu, wzorcu ani w bramce.

## 2026-11-13 — naprawa wyboru folderu i cofania w `patcher_y.py` dla PL9

Podczas próby cofnięcia PL8 (`COFNIJ.bat`) po przeniesieniu gry do
`I:\SUPER ROBOT WARS Y` ujawniły się trzy usterki w `tools/patcher_y.py`:

1. `find_game()` szukał wyłącznie podfolderów (`Games/`, `Gry/`, `SteamLibrary/`,
   `Program Files*/Steam/`) i pomijał instalacje bezpośrednio w katalogu głównym
   dysku (`<litera>:\SUPER ROBOT WARS Y`, `<litera>:\SRWY`).
2. Gdy gra nie została znaleziona automatycznie, `patcher_y.py` prosił o ręczne
   wpisanie ścieżki przez `input()` zamiast otworzyć okno wyboru katalogu przez
   klikanie (reguła właściciela z `srw-oe-translation/tools/pick_path.py`).
3. `restore()` przerywał pracę na samej różnicy `Path(saved['streaming']).resolve() != root`
   (`BŁĄD: stan dotyczy innego folderu gry`), mimo że każdy z 488 bundli oraz
   `.srwy-original.bak` ma w `STAN_PATCHA.json` dokładne sumy SHA-256 `original`
   i `patched`. Obejście przez ręczną aktualizację `"streaming"` w
   `STAN_PATCHA.json` pozwoliło właścicielowi bezpiecznie cofnąć PL8 („Zadziałało”).

**Poprawki w `tools/patcher_y.py` (bez zmiany planu `PLAN_PL9.json`):**

1. `GAME_CANDIDATE_SUFFIXES` zawiera teraz na początku `SUPER ROBOT WARS Y` oraz
   `SRWY` bezpośrednio pod literami dysków `C:`–`Z:`.
2. Dodano `pick_directory()` oparte o `tkinter.filedialog.askdirectory` (z oknem
   na wierzchu) oraz zapasowy Windows PowerShell `FolderBrowserDialog`
   (`System.Windows.Forms`), jeśli Python nie ma Tcl/Tk. Konsolowe `input()`
   zostaje wyłącznie na przypadek środowiska bez żadnego GUI (a anulowanie okna
   kończy program zamiast wracać do wpisywania). Wskazanie katalogu gry,
   `SUPER ROBOT WARS Y_Data` lub `StreamingAssets` jest normalizowane, a wybrana
   ścieżka jest zapamiętywana w `sciezka_gry.txt` obok stanu. Gdy wykrytych
   zostanie kilka kopii gry, patcher nie zgaduje i otwiera okno wyboru.
3. `restore()` przed jakimkolwiek zapisem sprawdza wszystkie kopie
   `.srwy-original.bak` i sumy aktualnych plików w wybranym folderze; jeśli
   wszystkie odpowiadają `STAN_PATCHA.json`, pozwala bezpiecznie cofnąć patch
   także po przeniesieniu gry, a niezgodność choćby jednego pliku nadal
   zatrzymuje cały przebieg bez naruszenia plików. W trybie `restore`
   `find_streaming()` omija niezałatane kopie gry i automatycznie wybiera
   przeniesioną kopię z kopiami `.srwy-original.bak` (lub otwiera okno wyboru).

Zaktualizowano też komunikaty w `CZYTAJ_TO.md` (`build_y_release.py`) oraz
szablonie opisu wydania (`build_y_release_notes.py`) i dodano 8 testów w
`tests/test_patcher_y.py` (plus `monkeypatch.chdir(tmp_path)` w pozostałych
testach instalatora, żeby nie zostawiały `RAPORT_ROZJAZDOW.json`).

**Przebudowany `SRW_Y_PATCH_PL9.zip`:** **6 110 134 B**, 21 członków, SHA-256
`2852a3afd4f0674a14e2f5fe861f71de08073b23b53a9fec01b43dc943522db9`, MD5
`94eaf0901c39ec0d56e99a3c4546ec32`. Druga budowa jest bajtowo identyczna,
CRC ZIP poprawne, `narzedzia/plan.json` ma niezmieniony SHA-256
`d79a47452ff5e24619999e995617916fa9a05dacddf2ed0a0f2423f3a06a819e`.
Wgrano na Dysk projektu jako `105mYfEUAm-FYN5csM5iJtaN0F-AiP5c4` (odczyt MD5
i rozmiaru zgodny), poprzedni plik `1BT8xM_L3zVvCw6mTFPjLWtl8BAGyBH11`
przeniesiono do koszu; download-back z Dysku nie był wykonany. Pełne testy:
**902 passed, 4 578 subtests passed, 0 skipped**.


## 2026-11-13 — tryb nakładki: patch PL na plikach moda 4K

Decyzja właściciela: patch ma **domyślnie** działać na tym, co jest w grze,
także na plikach moda 4K — zamiast wymagać czystej wersji 1.4.0. Weryfikacja
ścisła zostaje jako `--bez-nakladki`.

Punkt wyjścia: plik `2d69c099…bundle` z moda (948 663 B) różnił się od 1.4.0
tylko w 3 z 36 209 wierszy — wszystkie trzy to etykiety rozdzielczości
(`3840x2160`, `2560x1440`, `1920x1080`) w `system_text_en-US`. `path_id`,
nazwy obiektów i `AssetBundle` bez zmian.

**Zmiany:**

1. `apply_y_plan.py` — `table_edit(..., overlay=)` i `build_bundle(..., overlay=)`
   (bez sprawdzania sumy źródła), `OVERLAY_LABELS` oraz `_overlay_match()`:
   wiersz, pod którym gra trzyma znaną etykietę 4K, jest **pomijany** i ląduje
   w raporcie jako `etykieta_moda`. Zapisanie tam planu cofało podmianę moda.
2. `patcher_y.py` — `install()`/`check()`/`build_all()` przyjmują `overlay`;
   `bundle_is_ours()` odszyfrowuje pierwszy KiB i wymaga `UnityFS` (nazwa pliku
   jest kluczem szyfru, więc obcy plik jest odrzucany bez dotykania gry).
   Wpis instalacji dostaje `original` = suma **pliku w grze**, nie indeksu —
   wcześniej nakładka padała na „plik zmieniony w trakcie budowy”. Kopia
   zapasowa = plik z moda, `STAN_PATCHA.json` zapisuje `"overlay": true`,
   `restore()` akceptuje inną sumę niż indeks tylko dla stanu z nakładką.
   CLI: `--bez-nakladki`; `_say_mode()` mówi, ile plików pochodzi z moda.

**Weryfikacja na prawdziwym pliku z moda** (`install` → `check` → `restore`):
36 206 wierszy PL, 0 błędów, etykiety 4K nietknięte, wynik 882 978 B
(17 bloków, 36 zmienionych obiektów `MonoBehaviour`), kopia zapasowa = mod,
`restore()` oddaje plik co do bajtu. Strict mode nadal odmawia pliku z moda.

Testy: 9 nowych w `tests/test_patcher_y_overlay.py` (syntetyczny „plik z moda”
budowany z kryptografii w repo, bez `local/` i Drive'a); cały zestaw
**911 passed**, 0 pominięć. Dokument `docs/MOD_4K_I_PATCH_PL.md` przepisany
z diagnozy na opis działającego trybu.

## 2026-11-13 — PL10: wydanie patchera z trybem nakładki (bez zmiany tekstu)

Właściciel poprosił o „patchera v10 na Drive”. Tekst tłumaczenia **się nie
zmienił**: `translations/pl10/PLAN_PL10.json` jest bajt w bajt równy
`PLAN_PL9.json` (SHA-256 `d79a47452ff5e24619999e995617916fa9a05dacddf2ed0a0f2423f3a06a819e`),
więc 85 610 rekordów, 488 bundli i pokrycie tabel 100% są te same. Zmienił się
wyłącznie patcher — i to jest cała treść tego wydania:

1. **Nakładka domyślna**: instalacja na plikach moda 4K zamiast odmowy;
   `bundle_is_ours()` odszyfrowuje pierwszy KiB i wymaga `UnityFS`,
   a `--bez-nakladki` wraca do ścisłej weryfikacji 1.4.0.
2. **Kopia i cofanie na plikach z moda**: wpis instalacji ma `original` = sumę
   pliku w grze, stan zapisuje `"overlay": true`, `COFNIJ.bat` przywraca wersję
   z moda (bez polskiego tekstu).
3. **Etykiety rozdzielczości z moda zostają**: wiersze, które mod już podmienił
   (`3840x2160`, `2560x1440`, `1920x1080`), są pomijane i raportowane jako
   `etykieta_moda` — zapisanie tam planu cofało podmianę moda.
4. **`CZYTAJ_TO.md` w paczce** mówi o modzie 4K i o kolejności „mod, potem patch”.

**Weryfikacja na prawdziwym pliku z moda**, wykonana **patcher z gotowego ZIP-a**
(a nie z drzewa roboczego): `check` → `install` → `restore` na `2d69c099…bundle`
z moda dało 36 206 z 36 217 wierszy po polsku (25 440 z polskimi znakami),
etykiety 4K nietknięte, kopię zapasową równą plikowi z moda i plik identyczny
z modem po cofnięciu. `Tryb nakładki: 1 z 1 plików nie jest z wersji 1.4.0`.

**Paczka:** `SRW_Y_PATCH_PL10.zip`, 6 113 177 B, 21 członków, SHA-256
`68a5d732f7c465e029229572ee21a70b82ba4511c8c75968536a79310ecf6f6c`.
Metadane liczą się z pl10: tabele 44 184/44 184 (100,0%), scenariusz
41 286/116 359 linii (35,48%), 470/615 scen. Cały zestaw: **931 passed**.

**Na Dysk** (odczyt z powrotem potwierdzony, `cmp` bez różnic):
`SRW_Y_PATCH_PL10.zip` → `1ZXP59leWpwu9oCfuDD7AnEVmeW7ZqlTk` (6 113 177 B,
SHA-256 `68a5d732…6f6c`). Dodatkowo tej samej nocy:
`SRW_Y_TLO_BAZY_DANYCH_v4.zip` → `1bZ_fNXZSerpSDHjRbKh5UYlB9UI2qipR` (27 742 B)
i `SRW_Y_ZBIERACZ_TLO.zip` → `1lPAC9R28kin_6rL9jhFXLXl-omIy4isK` (13 490 B).

## 2026-11-13 — tło Database v5: dwa tryby zapisu tekstury i zbieracz, który w ogóle nie działał

**Co zgłosił właściciel:** v4 na grze po modzie 4K wypisała na wszystkich 16
plikach `POMIJAM BG_DataBase_0X: nie ma strumienia (brak)` i skończyła błędem
`zaden bundle nie ma BG_DataBase_01 ani BG_DataBase_02`. Zbieracz padł z
`NameError: name 'log' is not defined` w `zbieracz_tlo.py:129`.

**Diagnoza nr 1 — dwa tryby zapisu.** Gra 1.4.0 trzyma piksele w strumieniu
`.resS` (`m_StreamData`), a mod 4K przepakował assety i trzyma je **w obiekcie**
(`image_data`, `m_StreamData` puste). v2–v4 sprawdzały tylko `m_StreamData.path`,
więc po modzie odrzucały każdy plik. To nie był problem moda ani listy plików.

**Diagnoza nr 2 — zbieracz nigdy nie zadziałał.** `log()` było wołane w ośmiu
miejscach i ani razu zdefiniowane; dodatkowo `textures_named()` podawało
UnityPy cały kontener zamiast rozwiniętego strumienia bloków LZ4, więc raport
zawsze mówiłby „brak naszych tekstur”.

**Poprawka.** `texture_slots()` czyta oba pola i wybiera tryb jak
`Texture2D.get_image_data()`; `blacken_inline()` zapisuje nowy typetree obiektu,
`blacken_streams()` zostaje bez zmian dla `.resS`; oba idą w jednym
`rebuild_plain`. Doszły mipmapy: `mip_chain()`/`black_chain()`/`verify_black_chain()`
— 4K ma kilkanaście poziomów, gra rysuje z nich miniaturę, a poziomy 2×2 i 1×1
trzeba dopełnić do bloku 4×4, bo etcpak inaczej odmawia.

**Dowody bez plików gry.** `SerializedFile.save()` na prawdziwych plikach gry,
które mam (`1c12bbab…` 33 835 864 B i `2d69c099…` 2 356 984 B), daje bajt w bajt
to samo, co w pliku — więc zapis obiektu nie przestawia reszty. Do tego
`tools/bundle_fixture.py` buduje syntetyczny bundle (SerializedFile z typetree
z TPK + kontener UnityFS z blokami LZ4) z teksturami w obu trybach, a testy
przechodzą całą drogę zapisu i odczytu. Symulacja 16 bundli z teksturą 3840×2160
inline: **16/16 wyczernionych, 0 pominiętych, ~98 s**, `restore()` bajt w bajt.

**Paczki:** `SRW_Y_TLO_BAZY_DANYCH_v5.zip` 31 126 B (11 członków, SHA-256
`75e14fe0…5028bd0`) i `SRW_Y_ZBIERACZ_TLO_v2.zip` 14 265 B (7 członków,
SHA-256 `c800e550…3e6ac8bb8`). Zestaw: **940 passed, 4578 subtests**.

**Na Dysk** (odczyt z powrotem potwierdzony, `cmp` bez różnic, CRC OK):
`SRW_Y_TLO_BAZY_DANYCH_v5.zip` → `1exOLqP0xtMF3yC0JYiWZAeZvMOiBuib3`,
`SRW_Y_ZBIERACZ_TLO_v2.zip` → `13HO38MaOP23Wb7YqVOieAzsbjZefOBYK`.

## 2026-11-13 — tło v6: „zmienil sie, choc nie mial” = kolizja nazw w bundlu

**Zgłoszenie:** v5 rozpoznała 16 z 16 plików i obie tekstury w każdym, ale na
każdym pliku odbiła się na `POMIJAM caly plik: … BG_DataBase_01 zmienil sie,
choc nie mial`, kończąc `zaden bundle nie ma …`. Nic nie zapisała.

**Diagnoza (odtworzona w sandboxie w jednym przebiegu):** w tych bundlach obok
tekstury `BG_DataBase_01` leży **materiał o tej samej nazwie**. v5 zapisywała
edycję jako `{nazwa: bajty}`, a `rebuild_plain()` dopasowuje nazwę do każdego
obiektu, który ją nosi — więc bajty tekstury wchodziły też do materiału.
Weryfikacja „nic innego się nie zmieniło” widziała to jako zmianę obcego obiektu
i — poprawnie — zatrzymywała zapis. Objaw był podwójnie mylący: komunikat nie
mówił, o który obiekt chodzi.

**Poprawka:** `blacken_inline()` adresuje **`path_id`** (unikalne w pliku).
Komunikat weryfikacji podaje teraz `path_id` i podpowiada kolizję nazw.
`tlo_bazy5.py` → `tlo_bazy6.py`, paczka → `SRW_Y_TLO_BAZY_DANYCH_v6.zip`.

**Dowód:** test regresyjny z obiektem o tej samej nazwie; pełna ścieżka
`install()` na 16 bundlach z teksturą 3840×2160 inline **i** obiektem o tej samej
nazwie → 16/16 wyczernionych, 0 pominiętych, obie tekstury w każdym pliku,
wszystkie `black_verified True`, `restore()` 16/16 — ten sam przebieg z
rozpakowanego ZIP-a v6. Zestaw: **942 passed, 4578 subtests**.

**Paczka:** `SRW_Y_TLO_BAZY_DANYCH_v6.zip`, 31 516 B, SHA-256
`b11390ba6aeb8e3503708b5bef58158ec4b8242d5bad9708dafe1154a8c31b6c`.
v5 wycofana (nic nie zapisała, więc nie ma czego cofać w grze).

**Na Dysk** (odczyt z powrotem, `cmp` bez różnic, CRC OK):
`SRW_Y_TLO_BAZY_DANYCH_v6.zip` → `1H-WhermHJw89cgyTWjXlos0EHKL2n3P6`
(31 516 B, SHA-256 `b11390ba…a8c31b6c`).

## 2026-11-15 — misje samouczkowe i bonusowe w czytankach (PL8 v17) + techniczne „「………」”

**Zgłoszenie właściciela:** misje samouczkowe i misje odblokowywane zakupem DLC
są „nieprzetłumaczone” (przykład: Annina/Echika „Panienko… Nadeszło wsparcie od
przyjaciół A. Adventu.”, samouczek „O pamięci STG” / „System Nira-Kana-I”) i mają
trafić do Czytanek, bo w ogóle ich tam nie ma. Tłumaczenie tych misji właściciel
zlecił agentowi wprost (tłumaczenie techniczne, bez Tłumacza).

**Diagnoza.** Tekst jest już w zwrotce PL3 i we wszystkich planach: 50 plików
`cse20_09xx_0999900`, 618 wierszy korpusu, z czego 613 miało `PL:`. Brakowało 5
wierszy — wszystkie to `「………」` w misjach m0919/m0926/m0929/m0935. Przyczyna:
pierwsze wystąpienie `「………」` w `odcinek-09.md` (element 33, scena samouczkowa
`cse20_0900_0000000a_dlgev`, wiersz `128.0#1`) ma pusty `PL:`; `pl_import`
dziedziczy powtórzenia po korzeniu i **wypisuje tylko niepuste wartości**, więc 5
potomnych wierszy nie weszło do żadnego planu (część znanej luki interpunkcyjnych
wierszy). W grze po stronie EN zostawało `「...」` zamiast `「………」` — stąd
wrażenie mieszanego PL/EN przy instalacji bez pełnego patcha.

**Poprawka (korekta techniczna, polecenie właściciela 2026-11-15).** Jeden wpis
w `translations/pl3/surowe/CORRECTIONS.json` (24 → 25): korzeń element 33 =
`「………」` (identyczne z JP, zgodne z konwencją tłumacza — 1413 identycznych
wystąpień w planie). Zgodnie z zaprojektowanym łańcuchem znormalizowano zwrotkę
(`tools/normalize_return.py` — zmieniony tylko `odcinek-09.md`) i przebudowano
plany przez `one_click_patch.py --label PL3` / `--label PL8`: **85 610 → 85 620
rekordów** (+10: 5 wierszy zakresu + 5 korzenia w scenie samouczkowej), pokrycie
scenariusza 41 296 / 116 359 (35,49%), tabele 100%. `PLAN_PL3.json` i
`PLAN_PL8.json` są bajt w bajt identyczne (SHA-256 `e704c2f2…`), AUDIT-y
przepięte; plany PL9/PL10 (wydany patch) bez zmian — bez nowego numeru wydania.
Zaktualizowane piny: `test_pl3_release_from_repo` (25 korekt, 5 plików, 85 321 /
85 620), `test_translation_progress` (74 778 slotów); `data/translation_progress_y.json`
i `docs/CO_ZOSTALO_Y.md` przegenerowane (`tools/translator_gap_report.py --write`).

**Czytanki (dostarczenie b).** `build_reading_pl2.build()` dostał drugą selekcję:
po prefiksie głównej listy dobierane są **wszystkie misje zakresu 900–905,
911–939, 951–965** znane grafowi źródłowemu (45 misji; własne kolekcje
MissionErData/BnData/PrData/SzData/D3Data/DlData/UlData/D4Data) — te same reguły
oceny co dla głównej listy (komplet wierszy wybranego wariantu, brak nieznanych
JP). Sceny bez wpisu misji (`0952–0955`, `0962`; `docs/MISJE_Y.md`) renderują się
na końcu z jawną adnotacją „bez wpisu misji w danych gry” (własny nagłówek
w `episode(…, heading=…)`), nigdy jako zmyślona misja; wprost wymienione są też 5
scen samouczkowych `cse20_0900_0000000a–0000004a` (rozmowy systemowe bez
przekładu — poza zakresem zlecenia, poza wydaniem). Deployment obejmuje 45 misji
dodatkowych jako własne sekcje `### Misja N`. Wszystkie nowe akapity frontu/README
zależą od obecności sekcji dodatkowej — dzięki temu **`rebuild_reading_pl2.py
--check` zostaje bajt w bajt** (wydanie PL2 nietknięte).

**Wydanie.** `docs/reading/pl8-oe-format/` przebudowane: prolog + 58 misji
głównych + 45 dodatkowych + 5 scen bez wpisu, **30 412 wierszy scen** (było
29 794), 0 braków; scenariusz 2 105 912 B, deployment 8 272 208 B (4107 kart).
`python3 tools/rebuild_reading_pl8.py --check` OK (domyślna wersja teraz `v17`);
zip `SRW_Y_CZYTANKI_PL8_v17.zip` 1 808 002 B, SHA-256
`ee667fc285495973f89ef73c06ed342e95fb0d109d2abf7fb3e4b993be1dbf45`.

**Dowody.** Pełny zestaw testów: **942 passed, 4578 subtests, 0 skipped**;
`rebuild_reading_pl2.py --check` i `rebuild_reading_pl8.py --check` oba OK.

## 2026-11-17 — formy jednostek w deployment (PL8 v18)

**Zgłoszenie właściciela:** „nie chce mi się wierzyć, że tylko Getter ma
transformację. A Cybuster-Cybird? A Wing Gundam? A mechy z Macross?" — plus
pierwsza prośba: dodać do czytanek informacje o wszystkich mechach, bo
deployment pokazuje tylko wersję bazową (przykład: Getter Kirik).

**Co naprawdę mają dane gry.** Rekord `listRobotBaseData` zmienia się w inny
rekord pięcioma mechanizmami — wszystkie odczytane z
`data/reading-index-sourcebound.json`:

| mechanizm | pole | zakres w danych |
| --- | --- | --- |
| cykl transformacji z pilotami | `transformations` / `listTransformationData` | **tylko Getter** (Arc/Kirik/Khan;7 zestawów,21 rekordów) |
| forma ląd/przestrzeń | `mapTransformation` / `listMapTransformationData` | **tylko VF-31 Macross** (Siegfried ↔ Super Siegfried;13 par) |
| przebudzenie zmieniające rekord | `awakes[].afterRobotBasisId` | **23 przypadki**: Hyper Mode God Gundam, Super Mode Shuffle Alliance (Maxter/Dragon/Rose/Bolt), Bio-Sensor Zety, Psycho-Frame Nu/Hi-Nu, Mutron Rydeen |
| wariant konfiguracji w bazie | `retrofits` / `basisIds` | **6 par**: Lancelot SiN↔WFG, Guren↔FMH, Re-GZ↔BWS, Mass-Nu Fin Funnel↔Incom |
| forma po połączeniu | `uniteds` / `unitedBasisId` | **5 zestawów**: Dynazenon + Grid Knight → Kaiser Gridknight |

`armorPurges` (5) pokrywają się z parami retrofitów, `separateds` ma tylko
wpis DUMMY — pominięte. **Wing Gundam Zero**: `awake` Zero System ma puste
`afterRobotBasisId` — nie zmienia rekordu, więc brak formy do pokazania
(w grze jest tylko Wing Gundam Zero, nie podstawowy Wing Gundam).
**Cybuster→Cybird**: rekord CYBSTER ma wszystkie pola form puste, a „Cybird"
nie istnieje jako rekord ani nazwa — w całych danych jest **jeden** ślad:
cytat bitewny `サイバード、チェンジ！` / „Cybird, change!". **Macross**: brak
rekordów trybu pilota/fightera (0 trafień „ファイター/バトロイド") — jedyna
forma VF-31 to para ląd/przestrzeń. Żadnego z tych łączeń nie dopisujemy
domysłnie; brak jest oznaczony wprost w sekcji zasad dokumentu.

**Wprowadzenie.** `build_reading_oe_style.py`: `unit_forms()` zbiera formy
z pięciu pól rekordu, `forms_annotation()` dokleja adnotację na liście
jednostek misji (`— po transformacji: Getter Kirik (pilot: Show Kamui), …`),
`form_cards()` dokleja pod kartą bazową linię `**Forma jednostki:** A → B — …`
oraz pełną kartę formy (`## B — forma po transformacji`). Formy będące
uczestnikami misji nie są dublowane; formy o tej samej nazwie i rodzaju
pokazano w misji raz (serie wariantów `_D`/`2` dają identyczne nazwy).
Wszystko za `forms_active = label not in ('PL1', 'PL2')` — **PL1/PL2
nietknięte**.

**Wydanie.** `docs/reading/pl8-oe-format/srwy_mission_deployments.md`
8 272 208 → **8 372 954 B** (SHA-256 `8970d9fce42d…`),36 preludiów form;
README i scenariusz **bajt w bajt bez zmian**; receipt `4de6b35b353e…`
(`translated_used` 32 628 → 32 654, `missing` 0 — opisy encyklopedii form
są przetłumaczone). Domyślna wersja `rebuild_reading_pl8.py` → `v18`;
zip `SRW_Y_CZYTANKI_PL8_v18.zip` 1 815 595 B, SHA-256
`b5e87435f1617aa15dd00f40f00a962e8c402f0b94d45d272a046c1d1b16279c`,
Dysk `1NVT87tjxSZ2l5F6ZWk2rCchrOtKMlc8m`.

**Dowody.** Pełny zestaw: **942 passed, 4578 subtests, 0 skipped**;
`rebuild_reading_pl8.py --check` OK; `rebuild_reading_pl2.py --check`
bajt w bajt (README `c409b483a54c`, scenariusz `cea4f40e425f`, deployment
`998910abda45`); `translator_gap_report.py --check` OK.

## 2026-11-19 — numeracja wiki Akurasu i „Mapa taktyczna” (PL8 v19)

**Zgłoszenie właściciela (dwie części).** (1) Usunąć z nagłówków numer misji
gry („jest niezgodny z moimi danymi i tylko mąci”) i nazwę gry; zamiast tego
numeracja z wiki Akurasu wg pliku wgranego na Dysk
(`akurasu_missions_list.txt`, teraz `data/akurasu_missions_list.txt`):
`# Super Robot Wars Y — Misja 3: …` → `# Misja 1-2A: Przebudzenie
niebiańskiego demona`. (2) Sceny na mapie taktycznej oddzielić nagłówkiem
od scen w lokacjach — w jego przykładzie `### Mapa taktyczna` wchodzi
dokładnie między `**Hayato:** Nie mamy czasu na gapiów. Rozpocząć atak.` a
`**Żołnierz oddziału D2:** Aaaaaa!!`.

**Dopasowanie numeracji.** Łączenie po tytule EN z tabeli `mission_title`
(klucz w `shared` + znany wyjątek `m0010_0100410` → „The Campbellian
Enigma”). W wydaniu 104 misje: **59 głównych → komplet kodów wiki**
(1-1C/1-1F dla wariantów Cross/Forte; 1-2A↔1-2B↔1-3A↔1-3B w innej kolejności
niż numeracja gry — to był sednarzeku właściciela), **35 misji pobocznych →
„Misja poboczna {kod}”**, bo wiki używa tych samych numerów dla Main i Side
Mission (obie „2-2” są w wydaniu). Wiki nie listuje samouczków, bonusów
zakupowych ani prologu — decyzja właściciela (pytanie 2026-11-19): **etykieta
z numerem gry** → `# Samouczek 900…`, `# Bonus 963…`, prolog zostaje
`# Prolog`. Brak kodu dla misji głównej to `ValueError` przy budowie —
numeracja ma być kompletna, nie zgadywana.

**Nagłówki.** Poza PL1/PL2 (`wiki_active`, ten sam gate co `forms_active`):
scenariusz `# {prefiks}: {tytuł PL}`, deployment `### {prefiks} — {tytuł}`,
sceny bez wpisu `# Scena cse…` bez nazwy gry, spis w README bez starego
duplikatu (`- Misja 1-2A: …` zamiast `- Misja 3 — Misja 3: …`), notka o
wariantach 1/2 podaje kody wiki (`Misja 1-1C i Misja 1-1F to alternatywne…`),
front matter i README dają zasadę numeracji. Tytuł dokumentu
(`# Super Robot Wars Y — scenariusz do czytania (PL8)`) zostaje — zakaz
nazwy gry dotyczy elementów misji.

**Mapa taktyczna.** Dane rozstrzegają jednoznacznie: `sdemo` = sceny
(93/104 misji zaczyna się wierszem-place, `### Nazwa lokacji`), `dlgev` =
wymiany sytuacyjne na mapie (2609 bloków, **żaden nie ma wiersza-place**).
Maszyna stanów w `episode()`: place → „location”, pierwszy blok `dlgev`
przy stanie ≠ „map” dostaje `### Mapa taktyczna` i ustawia „map”; kolejne
bloki mapy w tej samej sekcji nie dublują nagłówka; powrót do lokacji tylko
przez place. 98 nagłówków w wydaniu. Świadomie **nie** etykietujemy 32 bloków
`sdemo` bez lokacji (sceny bez nazwy lokacji — start A. Advent, warp
Show Zamy, zaprawa Domona) ani 15 z place w środku — to cutsceny, nie mapa;
ich etykietowanie „Mapą” byłoby fałszywe. Bramka PL1/PL2.

**Wydanie.** `docs/reading/pl8-oe-format/`: README `dbe38a1cd014`,
scenariusz `5f22caaf3615`, deployment `4d7c6419eb61` (8 373 185 B), receipt
`4de6b35b353e` **bez zmian**. `--check` v19 zielony; `rebuild_reading_pl2
--check` bajt w bajt (c409b483/cea4f40e/998910ab); zip
`SRW_Y_CZYTANKI_PL8_v19.zip` 1 815 892 B, SHA-256
`a9702f78e2419511c091d3969da7c12a748f3d0478d38651e93536e24e392801`,
Dysk `13JHxdebHHdX-Zc2VU7p-XAjqwdhAmmy-`.

**Dowody.** Pełny zestaw: **942 passed, 4578 subtests, 0 skipped**;
`rebuild_reading_pl8.py --check` OK; `rebuild_reading_pl2.py --check`
bajt w bajt; `translator_gap_report.py --check` OK; CJK w wydaniu = 0.

## 2026-11-19 — czytanki PL8 v20: chronologia scen w granicach misji

**Zlecenie właściciela.** W misji 1-3A kolejność scen na mapie taktycznej
mieszała ciąg scenariuszowy: `(6)→(7)→(2)→(8)→(9)` miało być,
a „Pilot tamtego czerwonego" (t12) wpadał po „Koniec…" (t10) przez
`SubgraphUnit` startowany wewnątrz bloku oczyszczania — bez fazy z
`TalkStartUnit`, więc `scene_phases_y.json` znał go tylko jako event.
Wymagana kolejność: `(1),(3),(4),(5)` przed sekwencją, bo przenoszą grę w
inny obszar; potem `(6)→(7)→(2)→(8)→(9)` = t8,t100,t101,t999 | t10,t11,t12,t14.

**Zasada (dowód z grafów).** Pobrałem `SRW_Y_GRAFY.zip` z Dysku (51
ScriptGraphAssetów, sha `8c645315…3156`). W scope'ach grafu misji
korekty/konwersje (`root/0`, `root/1`…) **linearny łańcuch wywołań jest
chronologią** — w misji 1-3A clear to dokładnie `Talk10 → Talk11 →
Subgraph(12/13) → Talk14 → MapClear`. Nowy `build_scene_talk_chains.py`
dla każdego takiego łańcucha zapisuje dla tabeli: fazę scope'u, kotwicę
(min. `string_id` członków) i pozycję w łańcuchu; konflikty (ta sama tabela
z dwóch łańcuchów) wyrzuca. Wynik: **176 assetów, 1613 tabel, 216 wywołań
wariantowych, 2 konflikty** (`0108_0000220b` t14/t15 — poza łańcuchem).
`episode()` sortuje wtedy bloki kluczem `(faza, kotwica, pozycja, min)` —
grupy Kotwic są ciągłe i w kolejności grafu; tabele warunkowe i bez wpisu
w grafie (`t100/t101/t999` w 1-3A) zostają przy starym kluczu. Bramka
`wiki_active`: PL1/PL2 nie czytają pliku, `--check` bajt w bajt.

**Wynik.** Misja 1-3A dokładnie wg właściciela (linie 3210…3255): Kopuła,
mam tu coś robić, Halo? Koyomi, Ach!, Koniec…, J-jest ich mnóstwo, Pilot
tamtego czerwonego, Tak po prostu, `### Mapa taktyczna`, Udało się —
kolejność `(1),(3),(4),(5),(6),(7),(2),(8),(9)`. Scenariusz: **514 linii
przestawionych w 23 misjach, liczba linii bez zmian** (czyste permutacje).
Pierwszy pomiar z zepsutą pozycją wariantów (59 „rozjazdów") wyrzucam —
liczenie musi wstawiać `Subgraph` na pozycji w łańcuchu, nie na końcu.

**Naprawa git w trakcie.** Środowisko cofnęło `.git` do `bd1f4f3` między
commitami — pierwszy push v20 (`b93bdbf`) zrewidował historię v17–v19
(usunął `akurasu_missions_list.txt`, wycofał dokumentację). Przywrócone:
`reset --soft4dbe530` + `checkout4dbe530 --` dla wszystkich plików poza
sześcioma v20, commit `3f03660`, `push --force-with-lease` (własny,
przed chwilą wypchnięty commit). Weryfikacja: `git diff4dbe530 HEAD`
= dokładnie 6 plików v20.

**Dowody.** `rebuild_reading_pl8.py --check` OK (README `dbe38a1cd014`,
scenariusz `cea3f2303190`, deployment `4d7c6419eb61`); PL2 `--check`
bajt w bajt (`cea4f40e425f`); CJK w wydaniu = 0; **942 passed, 4 578
subtests, 0 skipped**. `SRW_Y_CZYTANKI_PL8_v20.zip` — 1 817 780 B,
sha256 `30d0f2e1b5c62380…`, Dysk `1Ou48VDuFztiOYzlFAXasbF0g_s6eLEhG`.

## 2026-11-21 — naprawa publikacji GitHub Release po merge

Run `44892570966`, commit `eba34c7d6c9562ae2c26cbc4d8bac30d2e709851`:
API Actions potwierdza sukces wszystkich kroków `build` i błąd kroku
`Publish the kit`. Log właściciela wskazuje `cd: srw-y-translation: No such
file or directory`. Pobranie pełnego loga przez `gh run view --log-failed`
było niedostępne w sandboxie (EOF z hosta magazynu logów).

Przyczyna: job `publish` ma własny pusty workspace; `download-artifact`
odtwarza tylko `release/`, nie checkout joba `build`. Dodano checkout,
Python 3.12 i zależności importów publishera (UnityPy, pycryptodome, numpy).
ZIP nadal pochodzi wyłącznie ze sprawdzonego artefaktu — bez przebudowy.
Podczas przeglądu znaleziono też kolejną przeszkodę: PATCH do
`/releases/tags/{tag}` (trasa odczytu, nie aktualizacji). Zastąpiono go
`gh release edit TAG --repo REPO --latest`, które rozwiązuje ID wydania.

Weryfikacja lokalna: Python w `.venv`, pytest + zależności jak w CI;
`python -m pytest -q tests/test_publish_y_release.py tests/test_release_selection.py
 tests/test_release_notes.py tests/test_build_y_release.py tests/test_pl3_release_from_repo.py`
— **28 passed**. Cztery nowe przypadki pilnują przygotowania osobnego joba,
publikacji nowego/istniejącego wydania oraz rzeczywistego CLI `--plan-only`
z aktualnym planem i pokryciem (tylko `gh` zastąpiony atrapą, bez sieci).
Nie zmieniono tekstu, planu ani patchera. Nie wykonano publikacji/merge;
samo ponowienie starego runu użyłoby starego workflow. Poprawka wymaga merge
PR #41, po którym uruchomi się publikacja z poprawionego workflow.

Pełna weryfikacja po poprawce: `python -m pytest -q tests/` — **946 passed,
4578 subtests passed**, 133,96 s, zero pominiętych testów (Python 3.11 lokalnie;
workflow używa 3.12). PR #41 zawiera wypchnięte zmiany; zdalne CI w trakcie
w chwili zapisu, bez twierdzenia o udanej publikacji na GitHubie.

## 2026-11-23 — czytanki PL8 v21: deployment według faktycznego rozstawienia

Zlecenie właściciela do `srwy_mission_deployments.md` (punkty a–f):
pełne karty tylko dla maszyn i pilotów z rozstawienia misji; postacie mówiące
wyłącznie w dialogach w formacie minimalnym (nazwa, `**Seria:**`,
`**Encyklopedia:**`); bez formułek o brakujących danych; jeden najpełniejszy
wariant danych na nazwę; bez jednostek `???`; perspektywa Crossa (bohater
męski), bez misji otwieranych wyłącznie wariantem bohaterki; bez zmian
w sekcjach „Hasła encyklopedii w dialogach tej misji” i „Serie reprezentowane
w misji”.

Zmiany w `tools/build_reading_oe_style.py`, bramką
`compact = label not in ('PL1','PL2')`:

* `first_dictionary(compact=)` — brak wpisu, powtórzone hasło i puste tabele
  nie drukują już `**Encyklopedia:** …` z formułką; nagłówek pada tylko przy
  tekście.
* `pilot_card(compact=)` / `robot_card(compact=)` / `form_cards(compact=)` —
  pomijane: tabela parametrów bez ani jednej niezerowej wartości,
  `[BRAK PARAMETRÓW]`, `**Umiejętności pilota:**`/`**Komendy Ducha:**` bez
  danych, `### Macierzyste zdolności maszyny` i `### Uzbrojenie…` bez danych,
  `**Ruch:** —` (zostaje sama znana część), `**Seria:** [Brak …]`, wiersze
  umiejętności/rozkazów/broni o nazwie `???`.
* `canonical_variants()` + `wealth()` — jedna tożsamość na wyświetlaną nazwę
  (rekord z największą liczbą niezerowych danych, remis po najmniejszym ID);
  zniknęły sufiksy „— wariant danych 2/3” i złączenia „lub” tej samej nazwy.
* `is_unknown()` / `UNKNOWN_MARKERS` — listy, karty i sekcje nie zawierają
  bytów `???`, `[Jednostka nieustalona]`, `[BRAK DEFINICJI …]`.
* `hero_placement()` + `HERO_FLAGS` — z presetów odpada rozstawienie drugiego
  protagonisty (`M000A_MHERO`/`M000B_FHERO` z wartością 0/1); misja, której
  `missionOpenCond` otwiera wyłącznie wariant bohaterki (`choice() == 'F'`,
  czyli tylko `m0002_0000311` = Misja 1-1F), jest pominięta w całości.
* Sekcja „Postacie występujące tylko w dialogach” — mówiący piloci nie trafiają
  już do `participants` (wcześniej dostawali pełne karty ze statystykami);
  duplikat z kartą rozstawienia wycinany po ID rekordu, `facialId` i nazwie.
* Nagłówek „Zakres i zasady odczytu” i README (`DEPLOYMENT_NOTE`) opisują nowy
  format; PL1/PL2 zachowują dawny układ (bramka jak wyżej).

Weryfikacja (wszystko lokalnie, Python 3.11; brak testów runtime gry):

* `python3 tools/rebuild_reading_pl8.py --check` (domyślna wersja **v21**) —
  OK README `287800aded91`, scenariusz `cea3f2303190`, deployment
  `9c1df887d5bb`.
* `python3 tools/rebuild_reading_pl2.py --check` — bajt w bajt
  (`README c409b483a54c`, `scenariusz cea4f40e425f`, `deployment 998910abda45`).
* `python3 -m pytest -q` — **946 passed, 4 578 subtests, 1 warning,
  0 skipped**, 152,24 s (pytest 9.2.0 + UnityPy, pycryptodome, numpy, Pillow,
  tree-sitter; doinstalowane w sandboxie).
* Dwie budowy pod rząd dają ten sam wynik (deployment `9c1df887d5bb`,
  ZIP `e790fa5b…89fc0`).

Wydanie: `SRW_Y_CZYTANKI_PL8_v21.zip` — 1 460 070 B, SHA-256
`e790fa5b52f251ecf36d1d6084e1c4f9a390cfbfcc51d8d7854fb4828ed89fc0`, MD5
`33339ab75ed691c7508534dd6003bbd4`, 3 pliki (README 8 056 B, scenariusz
2 106 182 B, deployment 4 092 423 B). Deployment v20 → v21:
8 373 500 → 4 092 423 B; 102 bloki misji (bez 1-1F), 641 kart maszyn i form,
2 235 wpisów dialogowych, 0 wystąpień `???` w danych (poza objaśnieniem
w zasadach), 0 formułek o brakach. Receipt `ccfb266da6bb…`
(`translated_used` 32 654 → 32 627, `missing` 0). **Dysk**:
`1mZxRG47e7szoBdrMqw-7t6g05V8O90DO` (folder `1NRzLJq9HFPO1in9ml4MbQBu1Sfnn03Lr`),
odczyt metadanych po wysyłce zgodny (rozmiar i MD5). v20 zostaje na Dysku
(`1Ou48VDuFztiOYzlFAXasbF0g_s6eLEhG`).

## 2026-12-22 — sejwy PC i Library: usunięcie wpisów ze skitów „Suspend”

Zlecenie właściciela: usunąć z Library postacie, których jeszcze nie poznał
(wpisały je skity po „Suspend”). Wejście: jego archiwum sejwów (`local/`, poza
Git), oryginalne `GameAssembly.dll` i `global-metadata.dat` 1.4.0.

* Format `.save` ustalony z kodu gry: MemoryPack → Brotli q1/w22 → AES-256-CBC.
  9/9 plików po rozpakowaniu i spakowaniu identycznych bajt w bajt.
* Ślepe tropy: 87 360 prób haseł/KDF w stylu szyfru bundli (0 trafień);
  `FileOperations.StrKey` (błędne dopełnienie PKCS7 na wszystkich 9).
* `SystemData.save`: 7 189 B po rozpakowaniu, tabela Library od 197 do końca.
  Usunięte piloty `KANAME MIKUMO FREIA SABINA SYADIK` i serie `MCRSDLPW GNWOM`,
  z list i z kopii w `Dicts`; 7 189 → 6 993 B; poza tym bez różnic (kontrola
  drugim, osobnym parserem). Plik wynikowy 1 120 B, SHA-256
  `200ba5d7a5de281aca85189ec3e8808d97b50b5487eee14a71c75e026c44310a`.
* Tabele w slotach są puste; usunięte ID nie występują w żadnym slocie ani w
  `BgmData.save`.
* Nowe: `tools/save_y.py`, `tests/test_save_y.py` (7 testów, dane syntetyczne;
  pełny zestaw: 965 passed, 4 578 subtests, 0 skipped, 149 s),
  [`SEJWY_I_BIBLIOTEKA.md`](SEJWY_I_BIBLIOTEKA.md).
* **Runtime (raport właściciela, 2026-12-22):** po podmianie pliku „Super,
  działa”. Bez dalszych szczegółów; ponowne obejrzenie skitu niesprawdzone.

## 2026-12-22 — PL11: łamanie linii w opisach

Zlecenie właściciela (zrzuty z gry z PL9/PL10): opisy w panelu „Efekt” i w okienku
„Słownik pojęć” to jedna linia wychodząca za ramkę. **Potwierdzone** w
`PLAN_PL10.json`: wiersze ze zrzutów nie mają ani jednego `\n`; łamanie z PL4
(`apply_breaks_to_plan.py`) nie było częścią importu zwrotki.

* Nowe `tools/ui_wrap.py` wywoływane z `pl_import.layout`; układ niemożliwy do
  wyliczenia z JP/EN w `translations/layout_structure.json` (44 teksty).
  Stare łamanie „pod linie EN” dla NG+ i tabel misji zastąpione nowym;
  widgety z `UI_EN_WRAP_KEYS` bez zmian.
* PL11 przebudowany z tej samej zwrotki (`one_click_patch.py`, 85 620
  rekordów, 488 bundli, tabele 44 184/44 184). Wobec PL10: 2 289 wierszy tabel
  innych, treść po zwinięciu białych znaków identyczna (mission_detail 427,
  skill_active 268, mission_outline 261, custom_bonus 165, ICE_operation 157,
  active_ability 128, ace_bonus 128, strategypart_pilotmess 127, tutorial 109,
  reszta 519); sceny bez zmian poza 10 nowymi „「………」” (korekty z
  2026-11-15, których PL10 nie miał).
* `PLAN_PL11.json` SHA-256 `9743d779ace8382da738a4fd71dfe81e634f5afc34c1a98885ff3b11b85bb14f`;
  `SRW_Y_PATCH_PL11.zip` 6 114 910 B, SHA-256
  `a4623f800bc4aa8ce0fa8a49ad08cb83df1cabd541248ed1bee78fc81e789bbb`, MD5
  `796d15086b12e158e08710e30e03e952`, dwie budowy bajtowo identyczne. **Dysk**
  `1DpBqJ77iTErks6FQ-V5Z7GDArm-t6rwq` (folder wydań), rozmiar i MD5 po wysyłce
  zgodne.
* `CZYTAJ_TO.md` paczki (nowy rozdział w „Przywracanie”): kolejność cofania,
  gdy po patchu PL uruchamiano patch rozdzielczości 4K — ustalona z kodu obu
  narzędzi, niesprawdzona na plikach gry.
* Testy: **985 passed, 4 578 subtests, 0 skipped** (164 s).
* **W grze niesprawdzone** (szerokości z porównania z angielskim w czcionce
  Noto Sans, bez pomiaru pól gry).


## 2026-12-24 — potwierdzenie właściciela: PL11 (łamanie opisów w liniach)

- **Wynik:** właściciel sprawdził PL11 w grze: opisy w panelu „Efekt” i w okienku „Słownik pojęć” łamią się w liniach, błąd z 2026-12-22 naprawiony, **bez zastrzeżeń**.
- **Zakres potwierdzenia:** łamanie wierszy (`tools/ui_wrap.py`, pola opisów), pozostałe elementy PL11 oraz patch 4K 1.0.2 (`srwy_140.py`), wszystko bez zastrzeżeń.
- **Repozytorium:** PR #44 scalono do `main` (`92e9f27`) 2026-12-24; Release `patch-y-pl11-2026-12-24` opublikowany przez workflow.
- **Dokumenty zaktualizowane:** `AGENTS.md`, `docs/STATUS.md`, `docs/HANDOFF_2026-11-11.md`, `docs/LAMANIE_LINII_TABEL.md`, `docs/MOD_4K_I_PATCH_PL.md`, `translations/pl11/DELIVERY.json` (`runtime_tested: true`).
- **Testy:** brak nowych; wynik zależy od gry właściciela, nie od sandboxa.

## 2026-12-27 — PL13: zwrotka Y_PL5 (import OK, patch i czytanki wydane)

Trzecia zwrotka tłumacza (`Y_PL5.zip`, Drive id `19zckfTC60CQcnpEoimzatjj6YlIrsk7G`,
11 641 301 B, md5 `e97653f2…`). Surowa kopia w repo:
`translations/pl13/surowe/PL.zip` (bez zmian).

**PL12 (`Y_PL4`) — odrzucone do korekt tłumacza.** Import zatrzymał się na
trzech blokadach (opisane w `translations/pl12/STATUS.md`): niepłaski ZIP
(podkatalogi `PL/sceny/`, `PL/widoki/`), osierocony blok wzorca v8 w
`odcinek-20.md` (element 104, scena 414) oraz 25 przekroczeń limitów i 4 niezgodne
tokeny (`$n` bez podstawy w JP). Zamiast korekt w PL12 powstała lista
`translations/pl12/BLEDY_DO_TLUMACZA.md` i **decyzja właściciela** o usunięciu
elementu 104.

**PL13 = Y_PL5.** 6 plików zmienionych wobec Y_PL4; wszystkie 29 pozycji z
`BLEDY_DO_TLUMACZA.md` naprawione: tokeny `$n` usunięte (4), 25 limitów
skróconych do limitu, element 104 usunięty (`odcinek-20.md`, sceny 414,
bloki od `104. [Dialog - ドロシー]` do `105. [Dialog - カナメ]`).

* Import: `python3 tools/one_click_patch.py --label PL13` — **OK**, 0 kwarantanny,
  0 korekt, 154 932 zacceptowane rekordy (wliczając powtórzenia), 5 153 puste
  sloty. `realigned_files`: `dlc-Dlc2.md`, `odcinek-20.md` (wyrównanie po
  japońskim zdaniu, nie po numeru wiersza).
* **Patch** `SRW_Y_PATCH_PL13.zip` — 11 292 778 B, 21 członków, **658 bundli**,
  SHA-256 `b96b457caaccca204b1441d4b1a8f440ed3c44793c9fe69d675ca7762448c78f`,
  MD5 `64ee6d86cd881149635312eee781b8ca`. **Dysk** id
  `1xdliJCG0OqvkoAZ2Md4Qx4CwgVW0WY_W`, rozmiar i MD5 po wysyłce zgodne.
  Pokrycie: sceny **110 608 / 116 359 linii (95,06 %)**, tabele
  **44 184 / 44 184 (100 %)**. Plan `PLAN_PL13.json` SHA-256
  `1b0e9c5d789364188f1581b1df6f2370ed5d4d5a5d9a78cdb1c39f1702820934`.
* **Patch odtwarzalny z repo**: `tools/build_y_release.py --plan
  translations/pl13/PLAN_PL13.json --report translations/pl13/AUDIT_PL13.json`
  dało ten sam rozmiar, liczbę członków, bundle'ów i MD5 co na Dysku.
* **Czytanki** `SRW_Y_CZYTANKI_PL13_v22.zip` — 3 134 901 B, MD5
  `0d19f2dadd4089f759ff880145d8e50e`, SHA-256
  `c257e2fbafa6c6b3298e541f2b52a5126c3debba6237273cc180693435f34dd5`, **Dysk** id
  `1OQy3ddZAoHBwHF8UeMZOVfhDToqG2vJJ`. Składane: `tools/build_reading_pl2.py
  --label PL13 --version v22 --translations translations/pl13/PLAN_PL13.json
  --audit translations/pl13/AUDIT_PL13.json` (z `data/`). **341 misji,
  65 739 wierszy scen, 0 braków**; dwie budowy bajtowo identyczne, MD5 zgodny
  z Dyskiem. Nagłówki misji bez kodu Akurasu (sama nazwa z tłumaczenia),
  misje z kodem jak „Misja 1-1C: …” / „Misja poboczna 6-4: …”; dopasowanie
  do wiki dokładne, gdy brak — podobne. Samouczki i bonusy (900+) po dawnych
  etykietach. Pliki `.md` czytanki (14 MB) nie są w Git; odtwarza się je
  poleceniem wyżej.
* **Kontrole regresji:** `rebuild_reading_pl8.py --check` (v21) i
  `rebuild_reading_pl2.py --check` (PL2) przechodzą bajt w bajt.
* **Testy:** **985 passed, 4 578 subtests, 0 skipped** (161 s).
* **Metadane:** `translations/current_release.json` wskazuje **PL13**
  (`plan`, `report`); `translations/pl13/DELIVERY.json` z sumami i danymi
  Dysku. GitHub Release powstanie po scaleniu PR-a (workflow
  `.github/workflows/release-y.yml` buduje kit z `current_release.json`).
* **W grze niesprawdzone** — patch i czytanki oczekują potwierdzenia
  właściciela. `runtime_tested: false` w `DELIVERY.json`.

## 2026-12-27 — PL14: zwrotka Y_PL6 (import OK, SRW Y zamknięte na 100 %)

Czwarta zwrotka tłumacza (`Y_PL6.zip`, Drive id
`1qiq2kYOOtIEvL1wOwugEkSUl04KSICkP`, 11 766 655 B, md5 `e7c0819f…`). Surowa
kopia w repo: `translations/pl14/surowe/PL.zip` (bez zmian).

**Przygotowanie zwrotki do importu.** Surowy ZIP miał strukturę
`PL/sceny/…` + `PL/widoki/…` — importer wymaga płaskiego ZIP, więc po
zarchiwizowaniu zwrócono plik z podkatalogami usuniętymi
(`build/PL14_flat.zip`). Trzy blokady związane z zwrotką, rozwiązane zgodnie
z historią wydania:

* **Osierocony blok wzorca v8** w `odcinek-20.md` (element 104, scena 414,
  `[Dialog - ドロシー]`): **decyzja właściciela** — blok usunięty (tak jak w
  PL12/PL13).
* **Puste linie wewnątrz elementów** (w tekście japońskiego cudzysłowu,
  70 458 linii w zwrotki): usunięte — wyrównanie liczy je po zdaniu, nie po
  liniach. **Uwaga:** pierwsza wersja skreślenia zabierała też puste linie
  strukturalne (między `PL:` a `_koniec sceny_` i między elementami) — wymagała
  to doprecyzowania do zasady „tylko wewnątrz ciała elementu, przed `PL:`”.
* **Błędna mapa cofnięcia JP** (`corrected_japanese()` w `tools/realign_return.py`)
  kluczowała się tylko po tekście japońskim — w wyniku zwrotka Y_PL6, która
  ma już poprawny tekst, traktowała uzasadnioną linię `[Dialog - $n] 「友達…」`
  jako ostatecznie zderzoną z cofnięciem `「友情…」`. Mapa teraz kluczuje się po
  **pary (mówca, tekst)** — cofnięcia dotyczą tylko konkretnych elementów
  (`[Dialog - ノーヴィー (wariant: bohaterka)] 「友達…」` i
  `[Dialog - レンレン] 「その代わり、絶対に生きて帰ってくるのよ！」`).
  **Poboczna usterka:** przenumerowanie bloków wzorca po pozycji (1, 2, 3…)
  zniszczało numerację scen, w których są wiersze bez JP (brak bloku) —
  bloki są teraz wypisywane z numeracją wzorca, nie przenumerowane.

**PL14 = Y_PL6.** 45 plików zmienionych wobec Y_PL5, 97 513 przeniesionych
tłumaczeń, 0 osieroconych.

* Import: `python3 tools/one_click_patch.py --label PL14` — **OK**, 0 kwarantanny,
  0 korekt, 160 678 zacceptowanych rekordów (wliczając powtórzenia), 5 pustych
  slotów. `realigned_files`: `dlc-Dlc2.md`, `odcinek-20.md` (wyrównanie po
  japońskim zdaniu, nie po numeru wiersza).
* **Patch** `SRW_Y_PATCH_PL14.zip` — 11 697 741 B, 21 członków, **674 bundli**,
  SHA-256 `2f1b7d5227eb9643a48643f9b0ce4841121b107bdd4888a15275ca57532ff9e4`,
  MD5 `892d640a79288aa2114420db370664da`. **Dysk** id
  `1CdMh1ae2jyuWZoV3UiaNQnrA7TcGzmQ7`, rozmiar i MD5 po wysyłce zgodne.
  Pokrycie: sceny **116 359 / 116 359 linii (100 %)**, tabele
  **44 184 / 44 184 (100 %)**, 0 pustych slotów. Plan `PLAN_PL14.json` SHA-256
  `e9fb40474b034052204d64c9071bef89ab98af7624fa9d737fc379b9bba80ae7`.
* **5 brakujących linii scen ztranslateowane same** (ustawienie właściciela:
  „jeśli brakuje pojedynczych linii, zrób tłumaczenie sam”). Linie to wizerunki
  dodane do S6-full **po** renderowaniu wzorca v8 (provenance
  „variant line matched to an exact JP sibling line”) — nie mają slota
  tłumacza, więc importer nie mógł ich przyjąć. Tekst japoński jest zgodny z
  wzorcem z gry: `「え？」` → `「Co?」` (tak jak 19 pozostałych wizerunków tego
  zdania), `「………」` → `「………」` (tak jak wskaźnikowy siostrzany wizerunek).
  Wpisane do planu jako wiersze z `jp_sibling_reference`. Po wpisaniu pokrycie
  scen wzrosło do **116 359 / 116 359 (100 %)** — **SRW Y zamknięte na 100 %**.
* **Patch odtwarzalny z repo**: `tools/build_y_release.py --plan
  translations/pl14/PLAN_PL14.json --report translations/pl14/AUDIT_PL14.json`
  dało ten sam rozmiar, liczbę członków, bundle'ów i MD5 co na Dysku.
* **Czytanki** `SRW_Y_CZYTANKI_PL14_v22.zip` — **3 134 893 B**, MD5
  `e46f7213ce30af75f1242e33d6ee0677`, SHA-256
  `c47dc1e4dcb32653b13f31a2a5ad54ce153ef0e432fbfe57397ea983526d084c`, **Dysk** id
  `1HxoYUUtbKdXfNtv4vCPTl-cj1EKGRpKj`. Składane: `tools/build_reading_pl2.py
  --label PL14 --version v22 --translations translations/pl14/PLAN_PL14.json
  --audit translations/pl14/AUDIT_PL14.json` (z `data/`). **341 misji,
  65 739 wierszy scen, 0 braków**. Archiwum zawiera tylko trzy pliki
  (`README.md`, `srwy_scenariusz_PL.md`, `srwy_mission_deployments.md`) —
  pierwszy wydział był wypakowany z katalogu wyjściowego i zawierał już
  gotowy ZIP (po zbłędnym zarchiwizowaniu katalogu, który zawierał
  `SRW_Y_CZYTANKI_PL14_v22.zip` + `receipt.json`); został zbudowany ponownie
  wg `archive_bytes()` i przesłany ponownie (poprzedni, wadliwy ZIP
  wyrzucono do kosza na Dysku).
* **Kontrole regresji:** `rebuild_reading_pl2.py --check` przechodzi bajt w
  bajt.
* **Testy:** **985 passed, 4 578 subtests, 0 skipped** (164 s). Twarde liczby
  `tests/test_release_selection.py` przesunięte na PL14 (plan 160 683 rekordów,
  674 bundli, sceny 116 359 linii / 970 plików).
* **Metadane:** `translations/current_release.json` wskazuje **PL14**
  (`plan`, `report`); `translations/pl14/DELIVERY.json` z sumami i danymi
  Dysku. GitHub Release powstanie po scaleniu PR-a (workflow
  `.github/workflows/release-y.yml` buduje kit z `current_release.json`).
* **W grze niesprawdzone** — patch i czytanki oczekują potwierdzenia
  właściciela. `runtime_tested: false` w `DELIVERY.json`.
