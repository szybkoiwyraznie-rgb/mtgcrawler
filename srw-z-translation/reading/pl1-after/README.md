# Czytanki SRW Z — pierwsza zwrotka PL1

Wydanie częściowe z istniejących polskich wpisów zwrotki `Z_PL1.zip`.
Fabuła jest w plikach `srwz_episode_00_PL.md`–`srwz_episode_05_PL.md`;
rozmieszczenie/obsada jest osobno w `srwz_mission_deployments.md`.

- Wypełnione wpisy scen: **13500**; dziedziczone powtórzenia: **201**.
- Planowane i wyrenderowane wypowiedzi (prowizorycznie): **13700**.
- Nieprzetłumaczone wpisy pozostają pominięte: **511**; odrzucone walidacją: **1**.
- Sceny bez wypełnionego wpisu PL pominięto: **0**.
- Nie dodano angielskiego fallbacku, japońskiego fallbacku ani nowego tłumaczenia literackiego.
- Identyfikatory mówców pochodzą z rzeczywistych adresów `(rec, off)` i łańcucha STAGE → COMPDATA → ZKN.
  Nierozstrzygnięte etykiety pozostają `???`; konfliktowy token `$n` nie jest zgadywany.
- Rozmieszczenie bojowe nie jest odtworzone, ponieważ zwrotka nie zawiera presetów ani rekordów Entry.

Odtworzenie z repozytorium (pliki gry pozostają po stronie właściciela):

```sh
python3 srw-z-translation/tools/build_pl1_reading.py \
  --return-dir srw-z-translation/translations/pl1/PL \
  --output-dir srw-z-translation/local/reading/pl1 \
  --stage /sciezka/do/stage.bin --compdata /sciezka/do/compdata.bn \
  --zkn-char /sciezka/do/MtVZknPt.bin \
  --plan srw-z-translation/translations/pl1/patch-plan.json
```

To nie jest patch gry ani test uruchomienia w PCSX2. Artefakt jest prowizoryczny
i nie stanowi akceptacji tłumaczenia. Zrzut pochodzi z diagnostyki przed końcowym
zabezpieczeniem fail-closed resolvera; nie odzwierciedla obecnych etykiet mówców.
