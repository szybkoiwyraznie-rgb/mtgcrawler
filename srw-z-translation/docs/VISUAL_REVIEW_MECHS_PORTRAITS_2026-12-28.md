# SRW Z — siedem kandydatów mech/portrait do przeglądu właściciela (2026-12-28)

## Status: WERYDYK WIZUALNY WŁAŚCICIELA — WSZYSTKIE 7 ZATWIERDZONE

Właściciel ocenił osobny zestaw siedmiu kandydatów z `KvMData.bin` i przekazał:
**wszystkie siedem to ładne, prawidłowe bitmapy mechów i postaci**. Zatwierdzamy
zatem wizualną wiarygodność i etykiety mech/portrait dla offsetów
`0x1dbc30`, `0x21c070`, `0x5a2b0`, `0x9a6f0`, `0xdab30`, `0x19b7f0` i
`0x15b3b0` przy założonym CLUT unit 0/`tested-256`.

To werdykt dotyczy wyłącznie tego zestawu; nie przenosimy go na wcześniejsze
V02–V07 ani na inne kontrolne obrazy. Nie oznacza on potwierdzenia kategorii
runtime, prawidłowego skojarzenia z konkretnym texture target, działania
replacementu ani kompletnego pakietu. Nie wykonano testu PCSX2, nie odtworzono
runtime GS/CLUT/TEXA i nie zbudowano zatwierdzonego pakietu replacements. ISO
właściciela nie było używane, pobierane ani modyfikowane.

## Źródło i metoda

| Pole | Wartość |
|---|---|
| Plik | `KvMData.bin` |
| Drive file ID | `19-AaPGhtAM6enhruDdufqC42aelg9TIW` |
| Rozmiar | 3 335 408 bajtów |
| SHA-256 | `cd469075dd56c5fe1ba0c03ad4b5878b1684e7b0d22a7129c1b71cb14087f9a8` |
| Widok / picture | `raw`, picture 0 dla każdego kandydata |
| Dekodowanie | liniowe PSMT8, jawny CLUT unit 0, 256 wpisów, `tested-256` |
| Skalowanie | prawdziwe xBRZ x4 z lokalnej biblioteki; 512×512 → 2048×2048 |
| Runtime | `runtime_validated=false` dla wszystkich siedmiu |

Offsety są offsetami TIM2 wewnątrz widoku raw. Original PNG jest obrazem
źródłowej rozdzielczości; xBRZ x4 jest osobnym kandydeckim skalowaniem, nie
dowodem poprawności palety ani replacementu.

## Kandydaci

| Offset TIM2 | Etykieta wizualna | Original PNG / SHA-256 | xBRZ x4 / SHA-256 |
|---|---|---|---|
| `0x1dbc30` | mech | `KvMData_1dbc30_p0_mech_original.png` / `2f34b7e268c12bf7e8cfc4f9c9aa4e4b49bf47bb88c72e6033dced94a0085f3a` | `KvMData_1dbc30_p0_mech_xbrz_x4.png` / `6ec154cea7eeea1b39962494c6b3a220c6f50bc3d459bd24f2edacb9690a640f` |
| `0x21c070` | mech | `KvMData_21c070_p0_mech_original.png` / `db19bc7b2dcbea7fce475c809e7c53d5bbbfe98416dd800af919327bdfebfd9a` | `KvMData_21c070_p0_mech_xbrz_x4.png` / `679fc85da7cd8ec39d83f769e22189230efe1b9876c030a89b195ad0f8d41a5f` |
| `0x5a2b0` | portrait | `KvMData_5a2b0_p0_portrait_original.png` / `491c5b4dc4387e9a36c026ee3224649a679716b728aefabe9297dae711a2aaf2` | `KvMData_5a2b0_p0_portrait_xbrz_x4.png` / `c780380b4a28dfdd8263f52e686466d135340863ba03b15bfd0e55c2ec54fdca` |
| `0x9a6f0` | portrait | `KvMData_9a6f0_p0_portrait_original.png` / `f2ec1ffc8d2299de825df8b139bdeb17254aa96d59d32580d14d75f89b88e360` | `KvMData_9a6f0_p0_portrait_xbrz_x4.png` / `c47055c43148489bad7cd64e6a082a446ef039eb62939afc42882903ef43a46d` |
| `0xdab30` | portrait | `KvMData_dab30_p0_portrait_original.png` / `e2be9b9f141c55ff6dad927814adfe3405aaf0ffdf02a6625e3e18334f48d572` | `KvMData_dab30_p0_portrait_xbrz_x4.png` / `3aaef6aa6db0441f4a5f71fefaa44146c4e56022dde50ad66ebb5829c05b9d17` |
| `0x19b7f0` | portrait | `KvMData_19b7f0_p0_portrait_original.png` / `28338f7a63c4f0486afae0e291cc90edc4ab0c54157a9e0e0ab1e22e2821a0d3` | `KvMData_19b7f0_p0_portrait_xbrz_x4.png` / `fbfe37245bc84ca4ba8a9d116d42a7ac66536321817a9e3c22849d5f9e8b77f0` |
| `0x15b3b0` | portrait | `KvMData_15b3b0_p0_portrait_original.png` / `fb79de1ebec69e9af01a57d0f1bc74066b41a0e35986897ee6d79edff891600d` | `KvMData_15b3b0_p0_portrait_xbrz_x4.png` / `02cbae790a52a142d1b19e6a27a36b832e7f2b4ad40c17939588e48ff9ac0b16` |

Wszystkie siedem ma PSM 19 (PSMT8), wymiary 512×512 i jawny wariant CLUT
unit 0/`tested-256`. Zgodność strukturalna lub pixel-exact join z wcześniejszym
referencyjnym PNG nie zastępuje oceny tego pakietu ani dowodu runtime.

Dodatkowy audyt przed przygotowaniem pakietu testowego potwierdził pixel-exact
RGBA dla pięciu referencyjnych PNG-ów (`0x1dbc30`, `0x5a2b0`, `0x9a6f0`,
`0xdab30`, `0x19b7f0`). Dla `0x21c070` i `0x15b3b0` nie ma referencyjnego PNG;
mają one tylko kandydackie nazwy/hash-e i wpisy list. Szczegóły i ograniczenia:
[`APPROVED_KVM_CANDIDATE_PACK_2026-12-28.md`](APPROVED_KVM_CANDIDATE_PACK_2026-12-28.md).

## Pakiet przeglądu i proweniencja Drive

Lokalny, ignorowany katalog: `srw-z-translation/local/texture-review-mechs-portraits-2026-12-28/`.
Folder Drive: `1yW95qgqROFWB2egr42KigAy2MQ_WYRUr`.

| Artefakt | Drive file ID | Lokalny rozmiar / SHA-256 |
|---|---|---|
| `contact_sheet.png` | `1npwyMB8doBMdbEHRShUGDN3IbhTRoLwX` | 370 374 B / `71ae93241f122a914a5bb3e387b4b1af4f9607837c19222880be2f058e0c6dc7` |
| `manifest.json` | `1bTtj2kZO3HXfe_BbwRsR2ILZajzpvN3W` | 8 057 B / `24a8d834af3e8200080befa14a36bade141b22df20d4784a5ef4f5b279821f0a` |
| `README.txt` | `1EV685drug4TQMpACRNAY8qFfrA-uhcyO` | 276 B / `9a88265188d3750d94393203dabd7053c2919827b77479fb3d7be3c955032850` |
| `SRWZ_mech_portrait_review_2026-12-28.zip` | `1wz4WT74rLK-zso4uM-LInoKNE049ff9S` | 6 047 583 B / `1be9f1662b00e0febaf75f7b2cfd9bcaae8d803fcfbe21925072d1473f3dcf73` |

ZIP ma 17 członków i `testzip()=None`. Upload zwrócił powodzenie dla pakietu,
arkusza, manifestu, README, siedmiu originalów oraz dwóch osobnych x4 PNG-ów
(mech `1VaGXR60lvRsRTGWiQwzVA5jaxMJdI5El`, portrait
`1R-YaADgBg2l0y-wyWpG98TxJkg3madql`). **Nie wykonano download-back
weryfikacji tych uploadów**; nie opisujemy ich jako bajtowo zweryfikowanych.

## Werdykt właściciela i kolejny krok

Werdykt wizualny dla wszystkich siedmiu offsetów został zapisany powyżej.
Przygotowano osobny, ignorowany pakiet kandydacki do testu PCSX2 z instrukcją
`ZACZNIJ_TUTAJ_PL.txt`; jest on oznaczony `TEST_ONLY_NOT_RUNTIME`. Pierwszy test
ma użyć jednego oryginalnego PNG 512×512 z wariantu `pcsx2-current`, nie wszystkich
siedmiu naraz. Wynik wymaga zrzutu z gry; pakiet nie jest zatwierdzonym replacements.
Szczegóły: [`APPROVED_KVM_CANDIDATE_PACK_2026-12-28.md`](APPROVED_KVM_CANDIDATE_PACK_2026-12-28.md).
