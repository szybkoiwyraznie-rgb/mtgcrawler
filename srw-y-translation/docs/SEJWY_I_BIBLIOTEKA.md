# Sejwy i Library (PC, gra 1.4.0)

Stan na 2026-12-22. Narzędzie: [`tools/save_y.py`](../tools/save_y.py), testy:
[`tests/test_save_y.py`](../tests/test_save_y.py). Sejwy gracza to pliki
prywatne — trzymamy je w `local/`, nigdy w Git.

## Gdzie leżą

`%LOCALAPPDATA%\Bandai Namco Entertainment\SUPER ROBOT WARS Y\Saved\SaveGames\<numer>\`

| Plik | Zawartość |
| --- | --- |
| `SystemData.save` | dane wspólne dla wszystkich slotów, w tym **Library** |
| `BgmData.save` | muzyka |
| `Autosave\`, `s<data><godzina>\` | sloty: `savedata.info` (jawny tekst) i `savedata.save` |

## Format `.save`

MemoryPack → Brotli (quality 1, okno 22) → AES-256-CBC z dopełnieniem PKCS7.
Klucz i IV to dwie listy bajtów wypełniane w konstruktorze `SaveLoadManager`
(RVA `0x77bdb0` w `GameAssembly.dll` 1.4.0), używane przez `Encrypt`
(`0x7786b0`) i `Decrypt` (`0x777b50`); wartości są w `tools/save_y.py`.
Sprawdzone na 9 plikach jednego gracza: ponowne spakowanie daje plik **bajt w
bajt identyczny**.

Ślepe tropy, nie powtarzać: `FileOperations.StrKey` to nie jest droga plików
`.save`; hasła i KDF-y w stylu szyfru bundli nie pasują.

## Tabela Library (`DictEntryTable`)

Zapis „version tolerant”: bajt `121`, 121 długości (varint MemoryPack), potem
dane pól. Pola mają numery 10, 20, … 120, pozostałe długości są zerowe.

| Pole | Treść |
| --- | --- |
| `ControlFlags` | lista int |
| `ControlStatus` | lista napisów |
| `robotDict`, `pilotDict`, `wordDict`, `productDict` | ID robotów, pilotów, haseł, serii |
| `messageDict`, `playedMessageDict` | skity „Suspend Skit” (`EMESS_n`): lista i obejrzane |
| `BGMDict`, `MovieDict`, `TutorialDict` | ID |
| `Dicts` | 9 list: druga kopia pól `robotDict` … `TutorialDict` |

Napis: `int32 ~liczba_bajtów_utf8`, `int32 liczba_znaków`, bajty. Lista: `int32`
z liczbą elementów.

W `SystemData.save` tabela jest ostatnim z 12 pól `SystemSaveData` (wśród pól
nie ma sumy kontrolnej). Sloty też mają takie tabele, ale puste, więc
wczytanie sejwa nie przywraca usuniętych wpisów ze scalania.

## Skąd biorą się wpisy

`LibraryEntryManager::SetEntry` wołają m.in. `Pilot::SetBase`, `Robot::SetBase`,
odtwarzacze filmów i muzyki, `EndMessageManager` oraz `SDemoExerByLuaFile`
(`UpdateText`, `RegistKeywordEncyclopedia`) — a skity po „Suspend” to właśnie
sceny SDemo. Skit „Suspend” potrafi więc wpisać do Library postacie i serie,
których w fabule jeszcze nie było.

Pomiar z 2026-12-22 (postęp: misje 1–7): dwa obejrzane skity dały 5 pilotów i
2 serie spoza fabuły.

| Skit | Seria | Mówią |
| --- | --- | --- |
| `EMESS_84` | `MCRSDLPW` (Macross Delta) | `KANAME`, `MIKUMO`, `FREIA` |
| `EMESS_49` | `GNWOM` (Witch from Mercury) | `SABINA`, `SYADIK` |

Żadna z pięciu postaci nie mówi w skryptach misji 0000–0007, a w Library nie ma
ani robota, ani hasła z tych dwóch serii. Teksty skitów podstawki:
`data/s6-full/scenario.jsonl`, plik `cse20_0900_0000000a_dlgev.lua`, pole
`table` = numer `n` z `EMESS_n`.

## Usuwanie wpisów

Gra musi być wyłączona; oryginał zostaw jako kopię; przy Steam Cloud wyłącz go
dla gry przed podmianą.

```
pip install brotli pycryptodome
python tools/save_y.py list  SystemData.save
python tools/save_y.py remove SystemData.save --out nowy\SystemData.save ^
    --pilot KANAME --pilot MIKUMO --pilot FREIA --pilot SABINA --pilot SYADIK ^
    --series MCRSDLPW --series GNWOM
```

`list` wypisuje też, kto mówi w obejrzanych skitach (tylko podstawka). Narzędzie
usuwa wpis z listy i z jej kopii w `Dicts`, odmawia pracy, gdy nie umie
odtworzyć tabeli bajt w bajt, i nigdy nie nadpisuje pliku wejściowego.

**Potwierdzone w grze** (właściciel, 2026-12-22): po podmianie na zmieniony
`SystemData.save` „działa”. **Niesprawdzone:** obejrzenie skitu jeszcze raz
(także z Library) — najpewniej wpisze jego postacie z powrotem.
