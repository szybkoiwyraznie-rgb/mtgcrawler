# SRW Z — Rand AI x4: wizualny review (2026-12-28)

## Status i granica wniosków

Właściciel zgłosił, że istniejący Rand x4 wyświetla się poprawnie, ale
nadal wygląda jak powiększona pikselacja, a nie przekonujący obraz 4K.
Wykonano lokalne eksperymenty super-resolution. To jest **nowy, osobny
kandydat do wizualnej oceny**, nie zatwierdzenie dopowiedzianych szczegółów
AI, pakiet replacements ani wynik runtime.

Nie używano i nie modyfikowano ISO. Nie uruchomiono PCSX2, GS/TEXA ani testu
wczytania. `runtime_validated=false`, `replacement_validated=false`,
`load_tested=false`, `complete=false`. Właściciel nie ocenił jeszcze nowego
kandydata: `owner_visual_verdict=pending`.

## Nie zmieniony punkt odniesienia

- Źródło: Rand, `KvMData.bin`, raw picture 0, offset `0x5a2b0`, PSMT8,
  512×512, CLUT unit 0/`tested-256`.
- Original PNG SHA-256:
  `491c5b4dc4387e9a36c026ee3224649a679716b728aefabe9297dae711a2aaf2`.
- Istniejący prawdziwy xBRZ x4 pozostaje bez zmian: 2048×2048 RGBA,
  SHA-256 `c780380b4a28dfdd8263f52e686466d135340863ba03b15bfd0e55c2ec54fdca`.
- Wcześniejsze nearest/Lanczos/bicubic porównanie jest w
  `local/rand-upscaling-review-2026-12-28/`; klasyczne filtry nie spełniły
  wymagania właściciela. Nie nadpisano tamtego review ani istniejącego ZIP-a
  x4.

## Sprawdzone drogi AI

Wszystkie wyniki są lokalne i eksperymentalne. Model nie jest dołączony do
repozytorium ani do review ZIP-a; zapisano tylko wygenerowane PNG-i i metadane.

| Droga | Model / źródło | Wynik i obserwacja |
|---|---|---|
| Real-ESRGAN Anime 6B ONNX | `muhammad-ahmed-ghani/RealESRGAN_ONNX`, commit `46bbe9ae4188701a304b3dc50c5ee0f9f55f61b2`, model SHA-256 `497d31b68ab348dc64e2319791f87d06f1d7548c61d7058b51aaafa4950818a7` | 512→2048 na CPU. W zbliżeniach zmienia kontury i dodaje detale; nie uznano go za lepszy tylko dlatego, że jest ostrzejszy. |
| Real-ESRGAN AnimeVideo v3 x4 ONNX | `machinetranslationgeek/RealESRGAN-AnimeVideo-v3-x4-ONNX`, commit `a6e81ae81892b9cb888f2744c289657063f28b4f`, model SHA-256 `00ece3ac21c43ee31459216b5174b2cea0c5325044c5142aeb840f4890e175ff` | 512→2048 na CPU, szybszy wariant. Nadal zmienia część szczegółów; nie wybrano go. |
| Real-CUGAN conservative x4 | `Hoshino-Yumetsuki/realcugan-onnx-web`, commit `2491c6fad440a676524df3dd6738c34974e4e897`, model SHA-256 `1e79465f6556aa2893c8af3f35d19781341c529fcd7a949b54bb282a8a58b5f7` | 512→2048 na CPU. Najbliższy oryginałowi spośród testowanych wariantów AI; wybrany do osobnego review. |
| Real-CUGAN no-denoise x4 | ten sam repo/commit, model SHA-256 `ca5350ea496e6a00998eebc06a2902040f8806358682d8f8d8cdd0263e577441` | 512→2048; więcej szumu/artefaktów niż conservative, nie wybrano. |
| Real-CUGAN x2→x2 conservative | model x2 SHA-256 `c427e11a4a546b28052785406111f4c18d1ad4c422589ff44910eae46609b96d` | Pełny drugi krok został zabity przez pamięć; powtórzono z nakładającymi się kafelkami i osobnymi procesami. Wynik nie dał jasnej przewagi nad direct x4 i wymaga dodatkowej kontroli szwów. |
| Hybrydy xBRZ + CUGAN 25/50/75% | lokalne mieszanie RGB | Zachowują część struktury xBRZ, ale nie dały wyraźnej przewagi wizualnej nad direct conservative; nie wybrano. |

Arkusze i surowe metryki są w:

- `local/rand-realesrgan-review-2026-12-28/`
- `local/rand-realcugan-review-2026-12-28/`

Dla kontroli zgodności po skomponowaniu na białym i zmniejszeniu do 512×512
średnia bezwzględna różnica RGB względem oryginału wyniosła kolejno:
xBRZ `0.200242`, CUGAN conservative `0.458145`, Real-ESRGAN 6B `0.602267`,
AnimeVideo v3 `0.602004`, CUGAN no-denoise `0.604092`. To jest metryka
bliskości, nie dowód jakości ani pixel-exact; AI nadal może dopowiedzieć
detale. Szczegóły: `metrics_white_composite.json` w katalogu CUGAN.

## Główny kandydat do review

Plik: `local/rand-realcugan-review-2026-12-28/rand_realcugan_conservative_x4_xbrz_alpha.png`.

- 2048×2048 RGBA, x4 od źródła 512×512. **To nie jest 3840×2160** i nie
  stanowi twierdzenia o literalnej rozdzielczości 4K.
- SHA-256 `19e267ce3ada0a3d2d73b2f0116e8512df7281ef03d539a1cc2a7e3d8e6e910a`.
- RGB pochodzi z Real-CUGAN conservative x4; kanał alfa jest bajtowo
  identyczny z kanałem alfa istniejącego xBRZ x4. Sprawdzono oba warunki
  porównaniem tablic NumPy.
- Model AI może dopowiedzieć szczegóły nieobecne w 512×512. Plik nie jest
  pixel-exact ani dowodem prawdziwej 4K.
- Alternatywne podglądy z alfą nearest i Lanczos pozostają tylko w katalogu
  review; nie są dodanymi plikami replacements.

## Lokalny pakiet review i kontrola integralności

Lokalny katalog: `local/rand-ai-x4-review-2026-12-28/Rand_ai_x4_review/`.
ZIP: `local/SRWZ_rand_ai_x4_REVIEW_ONLY_NOT_RUNTIME_2026-12-28.zip`.

- **2 131 090 B, 7 członków**, SHA-256
  `7f638b90366ae1f40aaff2d16c9b2563ddd5cbba05309023bd0fd9ac09fefb56`.
- `ZipFile.testzip()=None`; bajtowy read-back wszystkich członków przeszedł.
- Po rozpakowaniu wszystkie **6/6** wpisów `SHA256SUMS.txt` przeszło.
- Kandydacki PNG ma 2048×2048 RGBA i powyższy hash.
- ZIP zawiera jeden pełny kandydacki PNG x4, README, manifest, trzy arkusze
  porównawcze i sumy. Nie zawiera ISO, BIN-ów ani IMG; nie zawiera osobnego
  oryginału 512, Setsuko ani wariantu legacy.
- Receipt lokalny: `local/rand-ai-x4-review-2026-12-28/receipt.json`.

## Drive — rzeczywisty stan

Folder: `1yW95qgqROFWB2egr42KigAy2MQ_WYRUr`.

- `SRWZ_rand_ai_x4_REVIEW_PL.txt`: ID
  `1UJIkgUBje_9A0orgAcVOSFnj0PdOuyEq`, 2506 B; odczyt tekstowy download-back
  przeszedł bez obcięcia.
- `SRWZ_rand_ai_x4_review_sheet_2026-12-28.png`: ID
  `15aA6GiasaG_K997sN0Fvi80GPvVDk8UP`, lista Drive potwierdziła 288 035 B.
- Upload samego ZIP-a zwrócił `file_transfer_failed`: Arena zgłosiła limit
  transferu i **nie wysłała pliku**. Nie ma przypisanego ID ZIP-a i nie wolno
  opisywać go jako wgranego. Ponowienie wymaga późniejszej próby po co
  najmniej 15 sekundach; w tej odpowiedzi nie wykonano kolejnego uploadu.
- Receipt nie został wgrany z powodu tego samego limitu. Lokalny receipt
  zachowuje dokładny stan nieudanej/oczekującej operacji.

## Wymagany kolejny krok właściciela — tylko wizualny

1. Otworzyć arkusz `SRWZ_rand_ai_x4_review_sheet_2026-12-28.png` i porównać
   oryginał, istniejący xBRZ oraz REVIEW A/B przy równym powiększeniu.
2. W lokalnym ZIP-ie otworzyć `comparison_black.png` i
   `detail_comparison_white.png`, aby ocenić ciemne tło i krawędzie.
3. Napisać, czy wariant A wygląda lepiej, czy nadal widać pikselację i czy
   zmienione detale są akceptowalne. To będzie osobny werdykt wizualny;
   nie należy na jego podstawie automatycznie twierdzić o runtime.

Nie ma w tym kroku instrukcji kopiowania do `replacements`, uruchamiania
PCSX2 ani wysyłania ISO.

## Syntetyczna kontrola projektu

`/tmp/srwz-visual-venv/bin/python -m unittest discover -s srw-z-translation/tests -v`:
**56/56 OK w 7,794 s**. `git diff --check`: bez błędów. Testy są syntetyczne;
nie są dowodem Windows, ISO, PCSX2, GS/TEXA ani complete replacement.
