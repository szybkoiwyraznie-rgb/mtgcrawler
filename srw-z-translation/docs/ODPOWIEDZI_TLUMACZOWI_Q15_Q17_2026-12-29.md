# Odpowiedzi dla Tłumacza — Q15, Q16, Q17 (pakiet v22, 2026-12-29)

> Wersja doprecyzowana po uwadze właściciela („nie wiem, ile mają mieć te
> pola”). Liczby i źródła: `LIMITY_Z.md` §23, §24, §25, §26, §27. Paczka: **v22**.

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

## Co jeszcze warto wiedzieć w v22

- `tokeny:` jest w każdym elemencie, który ma znaczniki (m.in. `％` w opisach
  umiejętności, ikony `<0>`, `<27>`, `<28>`); wpisane tam tokeny muszą zostać
  identyczne. `＜…＞` już się tam nie pojawia.
- Pola `PL:`: **68 220** (sceny) + **29 565** (widoki) = **97 785**.
  Elementy `1–72` w `06` i całe `05` mają te same numery co w v20 — Twoja
  dotychczasowa praca zostaje ważna. W `05` jest **52** elementy z adnotacją
  „(element zbędny … nie tłumacz tutaj)”: te same opisy są już w `06` pod
  nazwą ducha, wcześniej siedziały w obu plikach.
- `06_spirity.md` ma teraz **71 nazw**: **35 komend ducha** (pełna lista z
  gry — doszły m.in. 必中, 直感, 根性, ド根性, 気合, 気迫, 激励, 偵察, 脱力,
  信頼, 友情, 絆, 祝福, 応援, 補給, 希望; elementy `91–142`) i
  **36 umiejętności pilota**. Każda komenda ma limit **7 znaków**, każda
  umiejętność **10** — liczba stoi w `limit:` przy elemencie.

Paczka: `SRWZ/plik_dla_tlumacza_v22.zip`, 3 551 815 B, SHA-256
`fe45c2de7482a697fa7f6b8e5474d7c1cab1cd5e8a9e35c0559c356b83ecd44c`,
md5 `fe8936329221bf70dd6e0e1edf576990` (rozmiar i md5 sprawdzone po wgraniu;
id `1kXio1yoR1mGc-POZnw392aA0EFRUaCcA`).
https://drive.google.com/file/d/1kXio1yoR1mGc-POZnw392aA0EFRUaCcA/view?usp=drivesdk
Wersje v17–v21 są nieaktualne.
