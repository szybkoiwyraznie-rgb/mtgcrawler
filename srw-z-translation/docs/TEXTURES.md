# SRW Z — HD texture pack / PCSX2

> **Dokument historyczny dla wcześniejszego skanu xBRZ.** Aktualny, wiążący
> stan i zakres to [`HD_ROADMAP.md`](HD_ROADMAP.md): wybrany wariant **D =
> Real-ESRGAN Anime 6B ONNX x4**, bez generowania kolejnych kandydatów. Poniższe
> opisy kandydatów i limity skanu nie są aktualną roadmapą ani dowodem runtime.

## Zakres historycznego skanu xBRZ (decyzja właściciela, 2026-12-28)

Wznowienie SRW Z dotyczy wyłącznie tekstur: wyodrębnienie bitmap z plików
gry, dekodowanie i przygotowanie lokalnego pipeline'u skalowania xBRZ do 4K
oraz podmian dla PCSX2. Nie jest to kontynuacja produkcji tłumaczenia ani
praca nad SRW Y.

## Zasady

- Obraz ISO pozostaje u właściciela i nie jest pobierany do sandboxa.
- Pracujemy na pojedynczych plikach pobranych z Drive do ignorowanego
  `local/inputs/data/`; przed przetworzeniem zapisujemy identyfikator Drive,
  rozmiar i SHA-256.
- Dane gry, zrzuty i wygenerowane pakiety tekstur nie trafiają do GitHub.
  Kod, testy i dokumentację techniczną trzymamy w tym projekcie.
- Nie zakładamy działania w PCSX2 bez dowodu od właściciela.
- Każdy nowy zestaw kandydatów dostaje arkusz kontaktowy i manifest; wgrywamy
  go na Drive do wizualnej oceny właściciela. Wnioski wizualne i techniczne
  zapisujemy osobno w [`TEXTURE_EXPERIMENTS.md`](TEXTURE_EXPERIMENTS.md) oraz
  [`EXPERIMENT_LOG.md`](EXPERIMENT_LOG.md), łącznie z negatywnymi wynikami.

## Historyczny stan skanu xBRZ (2026-12-28)

Dodano lokalny, testowany pipeline `tools/srwz_pipeline.py`, moduł
`tools/srwz_texture.py` i prawdziwy wrapper xBRZ. Testy syntetyczne przechodzą
**18/18** i obejmują m.in. swizzle 16/32-bitowy, high-format indeksy,
kolory bezpośrednie, małe bloki, jawne TEXA i niezależne expanded hashe. W poprzednim checkpointie
kontrolny probe odtworzył 80/80 exact porównań dla 11 wybranych PNG-ów;
ty wynik nie został ponowniony w tej rewizji, ponieważ ignorowane `local/`
z danymi gry i kontrolnymi PNG nie jest dostępne w obecnym środowisku. Katalog strukturalny z poprzedniego
checkpointu ma 9 246 rekordów i zero błędów. Są to wyniki sandboxowe dla
określonych kandydatów, nie dowód runtime ani pełnej kolekcji.

Szczegóły, komendy, hashe, audyt źródeł skanów i receipt paczki Drive są w
[`TEXTURE_PIPELINE.md`](TEXTURE_PIPELINE.md). Stare instrukcje
`SRW_Z_TEXTURE_EXTRACT_INSTRUCTIONS.md` są historyczne: ich twierdzenia o
„53 teksturach” i NEAREST nie są zatwierdzoną specyfikacją.

Nowy zestaw wizualnej weryfikacji **V02–V07** z sześciu różnych BIN-ów został
wgrany do Drive `SRWZ`: 11 kandydackich PNG-ów, arkusz kontaktowy, manifest,
README i ZIP. Właściciel ocenił wizualnie **V02/V03/V05** jako tekstury,
**V06** jako wyraźne elementy UI z zastrzeżeniem koloru, a **V04/V07** jako
negatywne. To nie jest
walidacja PCSX2. Pełne offsety, hashe, Drive IDs, werdykt i wynik negatywny są
w [`VISUAL_REVIEW_2026-12-28.md`](VISUAL_REVIEW_2026-12-28.md).

Osobny test diagnostyczny **GS block-stream W02–W07** został wgrany do Drive
jako arkusz, manifest, README, ZIP i receipt. Wstępnie pogarsza kontrole
V02/V03/V05 i nie jest przyjmowany jako ogólny dekoder; właściciel ma
potwierdzić werdykt. Szczegóły: [`GS_BLOCK_REVIEW_2026-12-28.md`](GS_BLOCK_REVIEW_2026-12-28.md).

## Historyczne kroki skanu xBRZ — nieaktualna roadmapa

Aktualny następny etap jest wyłącznie w [`HD_ROADMAP.md`](HD_ROADMAP.md).
Poniższa lista zachowuje historię eksperymentów xBRZ; nie generuje nowych
kandydatów.

1. Syntetyczne testy obejmują PSMT4HL/PSMT4HH (w tym PSM 36), PSMT8H,
   kolory bezpośrednie i częściowe bloki. Nie jest to walidacja rzeczywistych
   plików ani runtime; regiony, 1024×512, mipmapy i nieobsługiwane warianty
   nadal wymagają osobnej weryfikacji zamiast zgadywania. Dekodowanie przyjmuje
   tylko bazowy obraz (`mip == 1`) z dokładnie spakowanym payloadem.
2. Ustal runtime TEXA i rzeczywiste skojarzenia CLUT/CSM dla kandydatów;
   duplicate palet i zbieżne piksele nie wystarczają.
3. Oddzielić generowanie obrazów od nazewnictwa podmian PCSX2; hashe GS,
   wariant bit 14 i poprawne zamieszczenie wymagają osobnej walidacji.
4. Przygotować decyzję o prawdziwym pakiecie 4K dopiero po walidacji skal i
   canvasów; obecne przezroczyste dopełnienie nie jest pełnym pakietem 4K.
5. Uzyskać dowód właściciela z PCSX2 2.9.144 przed jakimkolwiek twierdzeniem
   o działaniu podmian.
