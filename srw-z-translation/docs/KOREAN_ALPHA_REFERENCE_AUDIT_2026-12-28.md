# SRW Z — uzupełnienie audytu TEXA AEM=1 (2026-12-28)

## Status

To jest następny, osobny krok po
[`KOREAN_REFERENCE_AUDIT_2026-12-28.md`](KOREAN_REFERENCE_AUDIT_2026-12-28.md).
Pierwszy pass znalazł pixel-exact joiny dla ośmiu referencji, ale osiem
innych pozostawił nierozstrzygniętych, ponieważ porównywał je z domyślnym
`AEM=0`. Ten pass sprawdził jawny wariant `AlphaMode(ta0=128, ta1=128, aem=1)`
a tych samych, wcześniej zidentyfikowanych obrazach i paletach.

Wynik: **8 dodatkowych unikatowych referencyjnych PNG-ów i 8 wybranych
joinów picture-level; wszystkie mają zgodny CLUT hash i dokładne RGBA**.
Łącznie z pierwszym passem: **17 wybranych joinów picture-level dla 16
unikatowych referencyjnych PNG-ów**. Zbiory referencji z obu passów się nie
pokrywają; wszystkie 16 unikatowych nazw z pierwotnego zakresu audytu ma teraz
co najmniej jeden pixel-exact join. Liczba 17 liczy przypadki niezależnej
kontroli, nie wszystkie równoważne źródła duplikatów palet.

To nadal jest reprodukcja referencyjnych plików przy jawnie przyjętym TEXA,
nie pomiar rzeczywistego TEXA ani stanu GS w PCSX2. Pierwszy pass używał
`AEM=0`, a ten `AEM=1`; wspólny pixel-exact wynik nie oznacza jednego
(globalnego) ustawienia dla wszystkich tekstur. Nie zmieniono domyślnego
`AEM=0` w decoderze i nie wykonano upscalingu ani podmiany.

## Dlaczego `AEM=1`

Dla T16/PSMT4 domyślny `AEM=0`, `TA0=TA1=128` dawał alpha 128 również dla
wpisu CLUT `0000`. Referencyjne PNG-i miały dla tego wpisu alpha 0, a RGB
było już zgodne dla kilku kandydatów. Wariant `AEM=1` daje alpha 0 dla
zerowego wpisu, alpha `TA0` dla niezerowego wpisu bez bitu 15 i alpha `TA1`
dla wpisu z bitem 15. Dla tych referencji `TA0=TA1=128` odtwarza zarówno
CLUT hash z nazwy, jak i piksele.

To wyjaśnia wynik diagnostyczny; nie ustala, czy gra lub emulator używał
tego samego TEXA w runtime.

## Nowe pixel-exact joiny

Wszystkie osiem porównań dotyczy dwóch obrazów `KvMData/raw`, PSMT4,
256×256, z 16-wpisową paletą T16 i `permutation=none`. Offsety są wewnątrz
`KvMData.bin` / widoku `raw`.
Dla wszystkich wierszy `CLUT hash = exact` i `RGBA = exact`.

| Referencyjny PNG | Obraz: TIM2 / picture / image | CLUT: picture / unit | CLUT hash |
|---|---|---|---|
| `88313c84eb18177d-62d8c7604feab490-00006214.png` | `0x8240` / 0 / `0x8280` | `0x8240` / 0 | `62d8c7604feab490` |
| `88313c84eb18177d-fc5f08c7f1f4cca3-00006214.png` | `0x8240` / 0 / `0x8280` | `0x8240` / 2 | `fc5f08c7f1f4cca3` |
| `88313c84eb18177d-7e5b7b425e8a6ec4-00006214.png` | `0x8240` / 0 / `0x8280` | `0x8240` / 4 | `7e5b7b425e8a6ec4` |
| `88313c84eb18177d-d4d26118ea823a5d-00006214.png` | `0x8240` / 0 / `0x8280` | `0x8240` / 5 | `d4d26118ea823a5d` |
| `88313c84eb18177d-4381e998df3c68f-00006214.png` | `0x8240` / 0 / `0x8280` | `0x8240` / 7 | `4381e998df3c68f` |
| `88313c84eb18177d-66889ca5cec5248c-00006214.png` | `0x8240` / 0 / `0x8280` | `0x10480` / 7 | `66889ca5cec5248c` |
| `88313c84eb18177d-71c870d5b4ccd0c6-00006214.png` | `0x8240` / 0 / `0x8280` | `0x186c0` / 15 | `71c870d5b4ccd0c6` |
| `f8c14062ef64c250-41b49e00c1d57b7d-00006214.png` | `0x28b40` / 0 / `0x28b80` | `0x28b40` / 2 | `41b49e00c1d57b7d` |

Dwa warianty `88313c…` (`66889ca5…` i `71c870d5…`) wymagały jawnie
wskazanej palety z innego picture’a; nie wolno zastępować ich własną
domyślną paletą obrazu. Wszystkie
nazwy mają sufiks `00006214`, czyli wariant `unused0=1` dla PSMT4 256×256.
Dla formatów indeksowanych TEXA nie jest dodawane do pola bits nazwy, ale
wpływa na CLUT hash i piksele.

## Kontrola i zakres

- `alpha_resolution_probe.json`: 128 porównań dla dwóch obrazów; sześć
  dodatkowych exact joinów z własnymi jednostkami CLUT.
- `alpha_cross_join.json`: 177 kandydackich hashy CLUT z `KvMData/raw`;
  dwa dopasowania dla pozostałych wariantów `88313c…`, oba RGBA-exact.
- `independent_alpha_validation.json`: niezależny dekoder nibble/CLUT,
  osiem nowych joinów; wszystkie CLUT hash i RGBA exact.
- Poprzedni niezależny wynik: dziewięć wybranych joinów dla ośmiu innych
  referencji. Łącznie: 17 wybranych joinów, 16 unikatowych referencji, zero
  różnych pikseli RGBA we wszystkich porównaniach.

Pliki diagnostyczne są ignorowane przez Git w
`local/real-pcsx-review-2026-12-28/`. Nie utworzono nowego zestawu kandydackich
obrazów do wizualnej oceny i nie wgrywano nowych PNG-ów na Drive.

## Granice przed dalszą pracą

Nie wolno na podstawie tego passu zmieniać globalnego TEXA, twierdzić o
runtime CLUT/CSM ani rozpoczynać upscalingu. Potrzebny jest rzeczywisty stan
GS/PCSX2 albo jawna decyzja właściciela, która potwierdzi `AEM=1`, właściwe
skojarzenia CLUT i wariant bitów nazwy dla docelowej wersji PCSX2.
