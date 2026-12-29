# Odpowiedzi dla Tłumacza — Q15, Q16, Q17 (pakiet v20, 2026-12-29)

> Wersja doprecyzowana po uwadze właściciela („nie wiem, ile mają mieć te
> pola”). Liczby i źródła: `LIMITY_Z.md` §23, §24, §25. Paczka: **v20**.

## Najważniejsze: nie liczysz nic sam

**Każda nazwa ma jedną, stałą liczbę znaków, a liczba stoi w linii `limit:`
przy elemencie.** `limit:` mówi też, o które pole w grze chodzi. Bierzesz
liczbę z `limit:` i tyle piszesz.

W paczce są dokładnie trzy takie linie przy nazwach:

```
limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
limit: do 23 znaków (pełna nazwa; zapis przepakujemy po naszej stronie)
```

## Q15 — ile znaków mają mieć nazwy

| co | ile znaków | gdzie w paczce |
|---|---|---|
| **komendy ducha** (愛, 集中, 熱血, ひらめき, 魂…) | **7** | `06_spirity.md` — elementy `[Spirit]` z dopiskiem „komenda ducha” |
| **umiejętności pilota** (底力, 援護攻撃, カウンター…) | **10** | `06_spirity.md` — elementy `[Spirit]` z dopiskiem „nazwa umiejętności” |
| **nazwy umiejętności** | **10** | `05_umiejetnosci.md` — pierwszy element pary (nazwa) |
| **nazwy robotów** | **23** | `03_roboty.md` — elementy `[Robot]` |
| etykiety efektów (`敵フェイズ回避率＋２０％`) | długość oryginału JP w bajtach | `05`, `07`, `08`, `09` |
| opisy | długość JP w bajtach, łamane jak w JP, **42 znaki w linii** | `05`, `07`, `08`, `09` |

**Koniec z regułą „tyle, ile ma japońska nazwa”** — od v20 liczba jest taka
sama dla całej grupy i nie zależy od długości nazwy JP.

Przykłady (7 znaków to 7 znaków — kropka i spacja też się liczą):

- 愛 (komenda ducha, 7 znaków) → „Miłość” (6) ✔, „Skupienie” nie dotyczy tego
  elementu; „Mił.” ✔, „Miłość” ✔
- 集中 (komenda ducha, 7 znaków) → „Skupin.” (7) ✔, „Skupienie” (8) ✘ za długo
- カウンター (umiejętność, 10 znaków) → „Kontratak” (9) ✔, „Kontratak+” nie
- 援護攻撃 (umiejętność, 10 znaków) → „Wsp.atak” (8) ✔, „Wsparcie ataku” (14) ✘
- 底力 (umiejętność, 10 znaków) → „Zapał” (5) ✔
- 百式 (robot, 23 znaki) → „Hyaku Shiki” (11) ✔ — skróty „H.Shiki”
  niepotrzebne

**Czy wystarczy 10–14 znaków, o które pytałeś?** Dla komend ducha — nie,
pole ma 7 („Wsparcie ataku” się nie zmieści; „Wsp.atak” tak). Dla
umiejętności — 10, a nie 14. Dla robotów — nie ma problemu: 23 znaki.

Jeśli w `06_spirity.md` trafisz na komendę ducha, która w JP jest długa
(np. てかげん), limit i tak wynosi 7 — to jest kolumna z kosztem SP.

## Q16 — `＜小改造ゲージ明＞`, `＜小武器改造ゲージ明＞`

**To widoczny tekst, nie ikona.** Nawiasy pełnoszerokie `＜…＞` nie są
znacznikiem gry — gra rysuje te znaki normalnie. Znacznikiem ikony jest
**wyłącznie ASCII `<>` z liczbą** (`<28>`, `<-5>`) i tylko takie wpisy
pojawiają się w linii `tokeny:`.

Więc te dwa napisy tłumaczysz tak samo jak pozostałe `＜…＞`, zachowując oba
nawiasy:

- `＜設定画面へ＞` → `＜Do ekranu ustawień＞`
- `＜小改造ゲージ明＞` → `＜jasny wskaźnik ulepszeń＞`
- `＜小武器改造ゲージ明＞` → `＜jasny wskaźnik ulepszeń broni＞`

Miejsca: `05_umiejetnosci.md` el. **233, 234**; `08_interfejs.md`
el. **136–139** (druga linia opisu). Zostawienie ich po japońsku oznacza
japoński fragment w polskim zdaniu na ekranie.

To był nasz błąd w v17 (`＜…＞` trafiało do `tokeny:`, czyli kazaliśmy
zostawić japoński tekst). W v18+ `＜…＞` nie jest znacznikiem, a importer
sprawdza tylko, że liczba `＜` i `＞` jest taka sama jak w JP.

## Q17 — puste `PL:`

**Tak: puste `PL:` = „bez zmian”.** Importer bierze wyłącznie wiersze
z niepustym `PL:` (`PL:` ze spacją też jest puste), więc japoński tekst
zostaje w grze nietknięty. Nic nie dopisujesz.

| element | co to jest | co robisz |
|---|---|---|
| `05`: 305 | tabela kana ekranu wpisywania imienia | zostaw puste |
| `05`: 681–684 | pełne ciągi paska spiritów (1 spiryt = 1 komórka 24 px) | zostaw puste |
| `05`: 685–688 | te same ciągi rozdzielone na „nazwę” i „opis” | zostaw puste |
| `05`: 689 | separator `ーーーーーーーー` | zostaw puste |
| `08`: 347, 348, 395 | komunikaty deweloperskie („戦闘準備にNULLロボット設定はやばいっしょ”) | zostaw puste |

W `limit:` tych elementów jest teraz wprost „nie dotyczy … zostaw puste”.
Pasek spiritów dostanie osobny mechanizm: dwuliterowe kody, 2 × 12 px =
jedna komórka 24 px.

## Co jeszcze warto wiedzieć w v20

- `tokeny:` jest w każdym elemencie, który ma znaczniki (m.in. `％` w opisach
  umiejętności, ikony `<0>`, `<27>`, `<28>`); wpisane tam tokeny muszą zostać
  identyczne. `＜…＞` już się tam nie pojawia.
- Numeracja elementów i liczba pól `PL:` bez zmian: **68 220** (sceny) +
  **29 546** (widoki) = **97 766**. Twoja dotychczasowa praca zostaje ważna.
- Znana luka (nie Twoja wina): w `06_spirity.md` jest tylko 10 komend ducha
  (感応, 集中, てかげん, 直撃, 加速, 迅速, 覚醒, 愛, 勇気, 分析). Pozostałe
  (根性, 熱血, 魂, ひらめき, 鉄壁, 必中, 気合, 激励, 狙撃, 努力, 幸運, 応援,
  祝福, 再動, 補給, 信頼, 絆, 不屈) nie trafiły jeszcze do paczki — do
  uzupełnienia przy następnym rebuildzie. Nie dopisuj ich własnymi numerami.

Paczka: `SRWZ/plik_dla_tlumacza_v20.zip`, 3 550 151 B, SHA-256
`0f76d2f48353f29732eb19c5a0322101f858d27592f6385c9cc35caffaa54acb`
(https://drive.google.com/file/d/14W0OrtL_sT4r3ig6GAFq_xvOoODi2-zD/view?usp=drivesdk).
Wersje v17, v18 i v19 są nieaktualne.
