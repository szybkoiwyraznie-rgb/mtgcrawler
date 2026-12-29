# SRW Z — audyt joinów koreańskich i referencji PCSX2 (2026-12-28)

> **Uzupełnienie:** ten raport opisuje pierwszy pass. Osiem asocjacji
> oznaczonych poniżej jako nierozstrzygnięte zostało później rozstrzygniętych
> przy jawnym `AEM=1`; pełny wynik i nowe joiny są w
> [`KOREAN_ALPHA_REFERENCE_AUDIT_2026-12-28.md`](KOREAN_ALPHA_REFERENCE_AUDIT_2026-12-28.md).

## Status i granice

To jest kontrolowany audyt diagnostyczny, nie nowy pakiet replacements i nie
walidacja runtime. W tym audycie nie wykonano nowego upscalingu, nie zapisano
nowych obrazów i nie zmieniono dekodera. Porównania pikseli dotyczą wyłącznie
wskazanych poniżej obrazów i palet.

Zakres joinów: `KvMData.bin` / widok `raw` oraz `mapmodel.bin` / pierwszy
rozpakowany rekord BanLZ (`banlz[0]`, kontener `0`). Referencje pochodzą z
100 PNG-ów w `srwz_real_pcsx_dumps.zip`. Nie jest to pełny katalog wszystkich
możliwych tekstur gry.

## Proweniencja wejść

| Wejście | Identyfikator / lokalizacja | Bajty | MD5 | SHA-256 |
|---|---|---:|---|---|
| `srwz_replacements_korean_upscaled_lista.txt` | Drive `1U85KT6pLHg1PHADSmeCNq9t8WX5OmxPS`; kopia w `docs/` | 118029 | `59e640ba4aacffdada949d8f5dcb4985` | `080d33e64b82e2e346438f5b04a423f7db1700194baede9abfb4218885e7dbb3` |
| `srwz_real_pcsx_dumps.zip` | Drive `1N_E4kef2QJaTX_kKXPdkSS-FSQcM2MRG`; lokalnie w ignorowanym `google_drive/` | 6514792 | `49c84884af2c9394548e2a55a2deb4e4` | `bb4b55ddbd1c37bcdc9a9e201e039fb8714e3d8f18e1bcc14e1b8e856242d69a` |
| `KvMData.bin` | Drive `19-AaPGhtAM6enhruDdufqC42aelg9TIW`; lokalnie w ignorowanym `google_drive/` | 3335408 | `afdaed208e55b49a03a689130968a773` | `cd469075dd56c5fe1ba0c03ad4b5878b1684e7b0d22a7129c1b71cb14087f9a8` |
| `mapmodel.bin` | lokalnie w ignorowanym `google_drive/`; ID Drive niezweryfikowane | 55136688 | `a682d685085917e94a62136d05581973` | `e33a7c33346de4be04fce50401dd62d294eb521e588188821c1b5a99267700e2` |

Drive zwróciło zgodne rozmiary i MD5 dla listy, ZIP-u i `KvMData.bin`.
Próba listowania `mapmodel.bin` zwróciła 403; nie próbowano obejść uprawnień.
Dla tego pliku tożsamość oparto na lokalnych rozmiarze, MD5 i SHA-256.
ZIP ma 100 członków, `testzip()=None`; wszystkie 100 wyodrębnionych PNG-ów jest
bajtowo identycznych z członkami ZIP-a.

Lista koreańska jest dołączona do tego checkpointu wyłącznie jako metadane
(nazwy i rozmiary), z powyższym pochodzeniem. Nie dołączono BIN-ów, zrzutów GS
ani PNG-ów.

## Jakość listy koreańskiej

- Parser znalazł **1964 wiersze PNG** i **1592 unikalne wartości TEX0**.
  Dodatkowo jest jeden wiersz nie-PNG: `srwz_replacements_korean_upscaled_lista.txt 0`;
  nie jest to tekstura i nie uczestniczy w joinach.
- **1963 wiersze** mają poprawny, ośmiocyfrowy sufiks. Jeden wiersz
  `f258a2b5207ce892-e962fe56d259b2db-000062531111.png` ma nieprawidłowy,
  dwunastocyfrowy sufiks i jest wykluczony z automatycznego nazewnictwa, bez
  zgadywania korekty.
- Suffiksy poprawnych wierszy: `00006253` (1874), `00006653` (48),
  `00006254` (32), `00006213` (6), oraz po jednym `00006214`, `00006693`
  i `00006654`.
- Wszystkie 1963 poprawne sufiksy mają bit 14 ustawiony i poza tym bitem nie
  mają dodatkowych bitów ponad PSM/TW/TH. Odpowiada to jawnemu wariantowi
  `unused0=1` (historyczny TCC), a nie domyślnemu `unused0=0` dla obecnych
  zrzutów PCSX2. Lista nie jest automatycznie przeliczana na nowe nazwy;
  wymaga to osobnej decyzji o wersji PCSX2.

## Metoda i niezależna kontrola pikseli

Najpierw `gs_hash` służył do wyszukania kandydackich asocjacji TEX0. Następnie
wykonano join obrazu z paletą (`picture`, `unit`, `permutation`) i porównano
RGBA z referencyjnym PNG. Wybrane joiny powtórzono niezależnym, prostym
dekoderem nibble/CLUT, bez `decode_indexed`. Przyjęto jawnie `AEM=0` oraz
`TA0=TA1=128`; przy tej konwencji również kolor o RGB `(0,0,0)` może mieć
alfa 128. Wynik niezależnej kontroli: **9 joinów picture-level, 8 unikalnych
referencyjnych PNG-ów, zero różnych pikseli RGBA we wszystkich 9 porównaniach**.

To nie jest dowód transferu GS, regionu, nakładania się zapisów, mipmap, CSM
ani rzeczywistego stanu CLUT/TEXA w PCSX2. Duplikaty palet nie są traktowane
jako niezależne potwierdzenia.

## Pixel-exact joiny

Wszystkie nazwy poniżej mają sufiks z bitem 14 (`unused0=1`). Offsety są
offsetami wewnątrz wskazanego widoku; dla BanLZ offset kontenera wynosi zero.

### `KvMData.bin` / `raw`

| Referencyjny PNG | Obraz: TIM2 / picture / image | CLUT: picture / unit / permutation | RGBA |
|---|---|---|---|
| `fe99b6ef2b13d416-a449ad5805b3bb2-00006653.png` | `0x5a2b0` / 0 / `0x5a2f0` | ten sam picture / 0 / `tested-256` | exact |
| `c589b1b304eefb09-645000d50f3a42a7-00006653.png` | `0x9a6f0` / 0 / `0x9a730` | ten sam picture / 0 / `tested-256` | exact |
| `1a4709cce8680429-e9fb59d144913145-00006653.png` | `0xdab30` / 0 / `0xdab70` | ten sam picture / 0 / `tested-256` | exact |
| `df97ee721201cf0-daae973edb816c11-00006653.png` | `0x19b7f0` / 0 / `0x19b830` | ten sam picture / 0 / `tested-256` | exact |
| `f4c08d23bdcce611-76fc5aa1c634492c-00006653.png` | `0x1dbc30` / 0 / `0x1dbc70` | ten sam picture / 0 / `tested-256` | exact |
| `b46ebb5e78226af3-36f2d5094877f186-00006214.png` | `0x186c0` / 0 / `0x18700` | ten sam picture / 0 / `none` | exact |

Dla `b46ebb…` cross-join znalazł pięć równoważnych źródeł palety o tym samym
haszu. Powyższy join z własnym picture/unit 0 wystarcza do kontroli pikseli,
ale nie ustala unikalnego runtime CLUT.

### `mapmodel.bin` / `banlz[0]`

| Referencyjny PNG | Obraz: TIM2 / picture / image | CLUT: picture / unit / permutation | RGBA |
|---|---|---|---|
| `836b5a70c6a651f-9c9d61b91e95067b-00005554.png` | `0xf90` / 0 / `0xfd0` | picture 0 / 0 / `none` | exact |
| `37b967763ab82421-4fac92d4af2db396-00005554.png` | `0xf90` / 2 / `0x14b0` | picture 3 / 0 / `none` | exact |
| `37b967763ab82421-4fac92d4af2db396-00005554.png` | `0xf90` / 3 / `0x1720` | picture 3 / 0 / `none` | exact |

Obrazy picture 2 i 3 mają ten sam TEX0 hash, ale własna paleta picture 2 nie
dawała poprawnego obrazu. Pixel-exact uzyskano dopiero po jawnie wskazanym
CLUT picture 3. Picture 1 ma inny TEX0 hash (`3f5fad9c736a4fc1`) i nie jest
częścią tego dopasowania. Dwa wiersze dla `37b967…` są dwoma joinami picture-
level jednego unikalnego PNG, nie dwoma niezależnymi referencjami.

## Nierozstrzygnięte asocjacje referencyjne

W tym samym zakresie `KvMData/raw` nie znaleziono odpowiadającej CLUT dla
następujących referencji. To ograniczony wynik negatywny dla tych widoków,
nie dowód braku tekstur gdzie indziej:

- `KvMData.bin` raw, TIM2 `0x8240`, picture 0, image `0x8280`, PSM 20,
  256×256; TEX0 hash `88313c84eb18177d`. Są siedem referencyjnych wariantów
  CLUT: `4381e998df3c68f`, `62d8c7604feab490`, `66889ca5cec5248c`,
  `71c870d5b4ccd0c6`, `7e5b7b425e8a6ec4`, `d4d26118ea823a5d` i
  `fc5f08c7f1f4cca3`.
- `KvMData.bin` raw, TIM2 `0x28b40`, picture 0, image `0x28b80`, PSM 20,
  256×256; referencja
  `f8c14062ef64c250-41b49e00c1d57b7d-00006214.png`.

Cross-join sprawdził 177 kandydackich hashy CLUT (picture/unit/permutation)
z tego widoku; dla powyższych ośmiu unikalnych referencji nie było pasującej
CLUT. Nie wykonano na ich podstawie upscalingu ani replacements.

## Dwa joiny z listą koreańską

1. `f4c08d23bdcce611-76fc5aa1c634492c-00006653.png` — `KvMData/raw`,
   TIM2 `0x1dbc30`, picture 0; TEX0 `f4c08d23bdcce611`, CLUT
   `76fc5aa1c634492c`, unit 0 / `tested-256`, bit 14 = 1. Jest również
   pixel-exact względem referencyjnego PNG.
2. `dd26b6ab5d2b6931-ffb1f330fa2176b3-00006653.png` — `KvMData/raw`,
   TIM2 `0x21c070`, picture 0, image `0x21c0b0`; TEX0
   `dd26b6ab5d2b6931`, CLUT `ffb1f330fa2176b3`, ten sam picture, unit 0 /
   `tested-256`, bit 14 = 1. **Nie ma referencyjnego PNG dla tej nazwy**, więc
   jest to wyłącznie zgodność TEX0+CLUT+bits, nie potwierdzenie pikseli.

Wśród 11 nazw wspólnych dla listy koreańskiej i ZIP-u referencyjnego tylko
`f4c08…` należy do ośmiu unikalnych PNG-ów z pixel-exact joinem w tym audycie.

## Artefacty diagnostyczne i decyzje

Szczegółowe, ignorowane przez Git wyniki znajdują się w
`local/real-pcsx-review-2026-12-28/`:

- `reference_cross_join.json` — pełny join obraz/paleta i porównania;
- `independent_pixel_validation.json` — dziewięć niezależnych kontroli RGBA;
- `reference_join_audit.json` — wcześniejszy audyt pojedynczych picture'ów.

Przerwany szeroki skan CLUT nie jest wynikiem eksperymentu; jego częściowe
liczby nie są cytowane. `vt1.bin` pozostaje nierozstrzygnięty, a nowy dump
PCSX2 nie został zamawiany. Przed jakimkolwiek upscalingiem lub podmianą
nadal potrzebny jest rzeczywisty stan GS/PCSX2 albo jawna decyzja właściciela
obejmująca runtime TEX0/CLUT/TEXA i wariant bitów nazwy.
