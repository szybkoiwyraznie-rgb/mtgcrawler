# SRW Z — siedem wizualnie zatwierdzonych kandydatów: pakiet do testu (2026-12-28)

## Status i granica wniosków

Właściciel potwierdził, że wszystkie siedem kandydatów z `KvMData.bin` to
**ładne, prawidłowe bitmapy mechów i postaci**. Ten werdykt dotyczy wyłącznie
wymienionych poniżej siedmiu wystąpień raw/picture 0. Nie przenosi się go na
wcześniejsze V02–V07 ani na inne obrazy.

Poniższy ZIP jest **pakietem kandydackim do testu**, nie gotowym ani
zatwierdzonym pakietem replacements. `runtime_validated=false`,
`replacement_validated=false`, `complete=false`; liczba unikalnych tekstur
runtime pozostaje `null`. Nie wykonano ISO/PCSX2/GS runtime validation i ISO
nie było używane ani modyfikowane.

## Pakiet i kontrola integralności

- Lokalny katalog: `srw-z-translation/local/approved-kvm-candidates-2026-12-28/`.
- ZIP: `srw-z-translation/local/SRWZ_kvm_candidates_TEST_ONLY_NOT_RUNTIME_2026-12-28.zip`.
- Rozmiar: **8 101 589 B**; **39 członków**; SHA-256
  `9b96b12daec7ff8e7e0cbd3ced23c2e9b8be8bcd70bb9b5018244dfe54b85238`.
- `ZipFile.testzip()=None`; read-back wszystkich członków ZIP względem lokalnych
  plików przeszedł. Po rozpakowaniu wszystkie **38 wpisów SHA256SUMS** przeszło
  kontrolę hash, a 14 kandydackich plików PCSX2 (7 current + 7 legacy) ma
  wymiary 512×512 RGBA i piksele identyczne z odpowiednimi originals.
- ZIP nie zawiera ISO, BIN-ów ani IMG. Zawiera PNG-i, README, manifest,
  arkusz kontaktowy i sumy kontrolne.
- Syntetyczny suite: **56/56 OK w 6,460 s**.

## Dowód dla poszczególnych kandydatów

Dekodowanie dla wszystkich siedmiu: `KvMData.bin` / `raw` / picture 0,
PSMT8 512×512, jawny CLUT unit 0, 256 wpisów, `tested-256`.

| Offset | Etykieta wizualna | TEX0 | CLUT | Referencyjny PNG / wynik |
|---|---|---|---|---|
| `0x1dbc30` | mech | `f4c08d23bdcce611` | `76fc5aa1c634492c` | pixel-exact RGBA |
| `0x21c070` | mech | `dd26b6ab5d2b6931` | `ffb1f330fa2176b3` | brak referencyjnego PNG; tylko nazwa/listy |
| `0x5a2b0` | portrait | `fe99b6ef2b13d416` | `a449ad5805b3bb2` | pixel-exact RGBA |
| `0x9a6f0` | portrait | `c589b1b304eefb09` | `645000d50f3a42a7` | pixel-exact RGBA |
| `0xdab30` | portrait | `1a4709cce8680429` | `e9fb59d144913145` | pixel-exact RGBA |
| `0x19b7f0` | portrait | `df97ee721201cf0` | `daae973edb816c11` | pixel-exact RGBA |
| `0x15b3b0` | portrait | `e450858a9082e102` | `d249004e0f18967b` | brak referencyjnego PNG; tylko nazwa/listy |

Pixel-exact dotyczy porównania RGBA z istniejącymi referencyjnymi PNG-ami z
wcześniejszego audytu, nie dowodu runtime GS/CLUT/TEXA. Dwa braki referencyjnych
PNG-ów są zachowane jako ograniczenie, nie jako dowód nieistnienia tekstur.
Pełne nazwy current/legacy i hashe plików są w `manifest.json` pakietu.

## Warianty nazw i pierwszy test

Pakiet zawiera osobno:

- `pcsx2-current/...` — kandydackie nazwy dla PCSX2 v2.9.144, `unused0=0`;
- `pcsx2-legacy/...` — alternatywne starsze nazwy, `unused0=1`.

Nie wolno mieszać tych wariantów. Do pierwszego testu używa się wyłącznie
oryginalnych PNG-ów 512×512 z `pcsx2-current/` dla v2.9.144. `xbrz-x4/` jest
tylko podglądem do późniejszego osobnego testu.

Krótka instrukcja dla właściciela: `ZACZNIJ_TUTAJ_PL.txt` w ZIP-ie. W skrócie:
pobrać i rozpakować ZIP, skopiować **jeden** plik z `pcsx2-current/` do
`textures/SLPS-25887/replacements/`, włączyć podmianę tekstur, uruchomić grę
i podeśłać zrzut sceny. Nie kopiować wszystkich siedmiu naraz i nie wysyłać ISO.

## Drive

Folder: `1yW95qgqROFWB2egr42KigAy2MQ_WYRUr`.

| Plik | Drive file ID | Lokalny rozmiar |
|---|---|---:|
| `SRWZ_kvm_candidates_TEST_ONLY_NOT_RUNTIME_2026-12-28.zip` | `1T22IRnSnM3g2s0r0XDa1JrHdIBSQ-Npo` | 8 101 589 B |
| `SRWZ_kvm_candidates_ZACZNIJ_TUTAJ_PL.txt` | `1SHffbqfNYy1II6U-tPhsWU5s73cgFdmy` | 757 B |
| `SRWZ_kvm_candidates_TEST_ONLY_receipt_2026-12-28.json` | `1FULUZRNQxeDR8u1F0rCG_GtCLe9geSvv` | 524 B |

Lista Drive potwierdziła 16 plików w folderze, w tym nowe trzy z powyższymi
rozmiarami. Instrukcja i receipt przeszły odczyt tekstowy download-back.
Dla ZIP-a wykonano lokalną kontrolę CRC/read-back; **nie wykonano bajtowej
weryfikacji ZIP-a przez download-back z Drive**.

## Jednoplikowe pakiety dla Rand i Setsuko

Po wyjaśnieniu ścieżki gry przygotowano dwa mniejsze pakiety, aby nie trzeba było
wybierać spośród siedmiu długich nazw. Oba zawierają tylko jeden kandydacki PNG
512×512 z wariantu `pcsx2-current`, README, manifest i SHA256SUMS. Nie zawierają
x4, `pcsx2-legacy`, ISO ani BIN-ów. `runtime_validated=false` i
`replacement_validated=false`.

| Bohater / offset | Pakiet i Drive ID | Rozmiar / SHA-256 |
|---|---|---|
| Rand / `0x5a2b0` | `SRWZ_rand_TEST_ONLY_NOT_RUNTIME_2026-12-28.zip` / `1uJ02loDnPYDLXGk-L1zJ_pPhJpNctsz2` | 85 269 B / `71cdda9eceddb91269291725c212f3b0f3146b2146b73ce3083649c8edbc1461` |
| Setsuko / `0x9a6f0` | `SRWZ_setsuko_TEST_ONLY_NOT_RUNTIME_2026-12-28.zip` / `15kC5-YepI766E1_wkx3kEZ5BsSwP4Ov4` | 89 278 B / `10b008ea5641e25235db6e9c807ab9e017fc82c91de1af3b77c1af5a50d3c18a` |

Oba ZIP-y przeszły lokalną kontrolę CRC/read-back oraz test po rozpakowaniu;
pliki kandydackie mają hashe zgodne z odpowiednimi originals. Lista Drive
potwierdziła oba nowe pliki i ich rozmiary. Nie wykonano bajtowej weryfikacji tych
dwóch ZIP-ów przez download-back z Drive. Ścieżka testu: **Load/Start → wybór
Rand lub Setsuko → zatwierdzenie bohatera → prolog → zrzut wyniku**. Nie należy
kopiować obu pakietów do tego samego katalogu replacements.

## Rand x4 — osobny test wczytania skalowanego obrazu

Odtworzono prawdziwe xBRZ x4 z originala Rand `0x5a2b0` przy użyciu biblioteki
o SHA-256 `849069ade545ecb37e14f726abfc4291f73a53497756374d0444cb3f1ab897b1`.
Wynik jest pixel-exact i bajtowo identyczny z wcześniejszym review x4:
**2048×2048 RGBA**, SHA-256
`c780380b4a28dfdd8263f52e686466d135340863ba03b15bfd0e55c2ec54fdca`.

Pakiet `SRWZ_rand_x4_TEST_ONLY_NOT_RUNTIME_2026-12-28.zip` zawiera jeden plik
o **tej samej kandydackiej nazwie** co wersja 512:
`fe99b6ef2b13d416-a449ad5805b3bb2-00002653.png`. ZIP ma **581 671 B, 4 pliki**,
SHA-256 `c24a6b00f9ea10ac9d1c880558a76e53bbe21594f56e0e69ff6c96dfba029fe1`.
Drive file ID: `1YEiFW19v51PykzHg1M2ZU-G9UGX8_ULV`; lista Drive potwierdziła
rozmiar. Pakiet przeszedł CRC/read-back oraz kontrolę po rozpakowaniu.

Przed testem należy nadpisać wcześniejszy plik Rand 512 tym plikiem x4 albo
użyć czystego katalogu replacements; nie zostawiać dwóch wariantów. Test ma
sprawdzić, czy PCSX2 wczyta skalowany obraz w tym samym prologu. Nie wykonano
tego testu: `runtime_validated=false`, `replacement_validated=false`,
`load_tested=false`. Identyczny obraz bez podmiany nie jest sam w sobie dowodem
ani braku wczytania.
