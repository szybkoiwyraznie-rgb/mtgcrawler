# Czytanki SRW Z — pierwsza zwrotka PL1

Wydanie częściowe z istniejących polskich wpisów zwrotki `Z_PL1.zip`.
Fabuła jest w plikach `srwz_episode_00_PL.md`–`srwz_episode_05_PL.md`;
rozmieszczenie/obsada jest osobno w `srwz_mission_deployments.md`.

- Wypełnione wpisy scen: **13500**; wyrenderowane wypowiedzi: **13500**.
- Nieprzetłumaczone wpisy pozostają pominięte: **712**.
- Sceny bez ani jednego wypełnionego wpisu pominięto: **1**.
- Nie dodano angielskiego fallbacku, japońskiego fallbacku ani nowego tłumaczenia literackiego.
- Aliasów niejednoznacznych bez serii oznaczono `???`; `$n` w scenach wspólnych pozostaje tokenem.
- Rozmieszczenie bojowe nie jest odtworzone, ponieważ zwrotka nie zawiera presetów ani rekordów Entry.

Odtworzenie z repozytorium:

```sh
python3 srw-z-translation/tools/build_pl1_reading.py \
  --return-dir srw-z-translation/translations/pl1/PL \
  --output-dir srw-z-translation/reading/pl1
```

To nie jest patch gry ani test uruchomienia w PCSX2.
