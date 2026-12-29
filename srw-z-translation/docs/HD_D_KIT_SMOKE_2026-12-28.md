# SRW Z — finalny offline kit D i smoke test (2026-12-28)

## Tożsamość artefaktu

- Kod instalatora: commit `e33fd506d9ce858d2d9aa8f8dccf5aff9d35767c`.
- Lokalny, ignorowany ZIP: `local/dist-d/SRW_Z_HD_INSTALLER_D.zip`.
- Rozmiar: **194 942 985 B**, **69 członków**.
- SHA-256 ZIP: `790a2a6c996cf233614559a5b98997535a74694e7ea662fd30ce291727f96dc2`.
- Model D: `model/RealESRGAN_ANIME_6B_512x512.onnx`, **8 970 877 B**, SHA-256
  `497d31b68ab348dc64e2319791f87d06f1d7548c61d7058b51aaafa4950818a7`.
- `ZipFile.testzip()` oraz read-back wszystkich członków przeszły. Osobny
  audyt sprawdził wszystkie hashe payload z `manifest.json`, model, 28 wheel-i,
  CRLF BAT i brak `pcsx2_names.txt` oraz filtrów `validated-names` /
  `require-validated-names`.
- Stary `local/dist/SRW_Z_HD_INSTALLER.zip` jest historycznym pakietem xBRZ;
  nie jest podstawą tego wyniku.

## Testy kodu i rzeczywistego modelu

Syntetyczny suite: **65/65 OK** (`python -m unittest discover -s
srw-z-translation/tests -v`, około 7,1 s). Testy nie wymagają plików gry.

Rzeczywisty model ONNX, CPU z jednym wątkiem i wyłączoną arena pamięci ORT:

1. Referencyjne 512×512 → 2048×2048 RGBA: **0 różnych wartości pikseli** wobec
   zatwierdzonego lokalnego odniesienia D. To sprawdza zachowanie ścieżki
   512×512 po zmianie ustawień pamięci; nie jest testem pełnego pakietu.
2. Syntetyczne 513×513 → 3840×3840: cztery kafelki 384 px z kontekstem 64 px,
   poprawny wymiar i alfa Lanczos bezpośrednio z oryginału. Czas 121,195 s;
   maksymalny RSS procesu **2 298 232 KiB**. SHA-256 surowych RGBA wyniku:
   `52ba8e2e3fe566e812a96995cf02196c5fd00dce94df9d28be438ca97cd61bbc`.
   Wejście było syntetyczne, nie obrazem gry.
3. Rozpakowany kit, syntetyczny direct-color 4×4: oryginał 4×4, HD
   **3840×3840** (nie canvas 3840×2160), alfa zgodna z bezpośrednim Lanczos,
   replacement zapisany mimo braku listy nazw, brak contact sheet. Hash
   syntetycznego wejścia pozostał `51819950dd82523d9fd67e4892fc233f81157ac2238f3cd2b76b438b4601637b`.

## Test rozpakowanego ISO i offline zależności

Na syntetycznym ISO z jednym TIM2:

- dry-run: `pictures_processed=0`, zero obrazów w `originals/` i `hd/`;
- pełne wywołanie rozpakowanego `tools/srwz_final.py`: jeden decoded picture,
  oryginał 4×4 i HD 3840×3840;
- SHA-256 syntetycznego ISO przed i po obu uruchomieniach:
  `c30fec1abcc04e7c88991a6e668d44dcca2dce8b41b5ddda876751028bd4287f` —
  plik nie został zmieniony.

Offline’owe rozdzielanie zależności dla target `win_amd64` przez `pip download
--no-index` z lokalnymi wheel-ami: CPython 3.10 — **PASS** (12 wheel-i,
w tym `coloredlogs`, `humanfriendly`, `pyreadline3`, `sympy`, `mpmath`);
CPython 3.11, 3.12, 3.13 i 3.14 — **PASS** po 7 wheel-i dla każdego targetu.
Nie jest to wykonanie instalacji Windows ani test BAT.

## Dostarczenie Drive — dwie części

Pełny jednoplikowy ZIP nie został wgrany przez connector ze względu na limit
100 MB; pozostaje lokalnie jako `local/dist-d/SRW_Z_HD_INSTALLER_D.zip`.
Ten sam zestaw udostępniono jako dwa osobne, poprawne archiwa ZIP:

| Część | Rozmiar | SHA-256 | Drive ID |
|---|---:|---|---|
| `SRW_Z_HD_INSTALLER_D.part1.zip` | 96 041 898 B | `2a50ed2c445bdf408de6fca9f5ab9f077c83b59b4a5debe37ea2a1dba3ebfca3` | `1sY6CXfK3jQhntYIGNU7JJ0KC9vupT6Wd` |
| `SRW_Z_HD_INSTALLER_D.part2.zip` | 98 901 109 B | `f35805da38e661ddc35808993cce03acb37e3a583aa7e306b181c2c4af6091c5` | `1pZLfS7yMCDHyM-imMqVPk7Qb3UPcBp8M` |

Należy pobrać **obie** części i rozpakować je do tego samego pustego katalogu;
wspólny wynik to kompletny folder `SRW_Z_HD_INSTALLER_D` z 69 plikami.
Każde archiwum przeszło CRC, a łączne rozpakowanie obu części było bajtowo
identyczne z pełnym ZIP-em i stagingiem. Lista Drive potwierdziła rozmiary
obu plików; dużych części nie pobierano z powrotem do kontekstu. Instrukcja:
`SRW_Z_HD_INSTALLER_D_DELIVERY.txt`, Drive ID `1G_rQ4P0OpBcfHZ3IQ_mM_Tq3JVaRjPa0`.

## Granice wyniku

- Nie uruchomiono `cmd.exe`, Windows BAT ani okna wyboru ISO; nie wykonano
  instalacji Windows wheels na komputerze właściciela.
- Nie otwierano, nie pobierano ani nie modyfikowano rzeczywistego ISO
  właściciela. Syntetyczny ISO jest tylko próbką testową read-only.
- Nie wykonano pełnego katalogu wszystkich tekstur, pełnego dekodowania ani
  niezależnej walidacji runtime/PCSX2. `complete=false` i
  `runtime_validated=false` pozostają zachowane.
- Raport właściciela o wcześniejszym teście w grze nie jest zastępowany ani
  przedstawiany jako niezależny test tego checkpointu.
- Nie generowano nowych pakietów kandydackich ani arkusza kontaktowego.

Lokalny receipt smoke: `local/dist-d/smoke-e33fd50/receipt.json` (ignorowany).
