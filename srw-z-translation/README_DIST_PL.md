Super Robot Wars Z (PS2, SLPS-25887) — polskie tłumaczenie
Patcher v{WERSJA}

CO JEST POTRZEBNE
  - własne, oryginalne japońskie ISO gry (SLPS-25887, 3 758 358 528 bajtów)
  - Windows 10/11 i Python 3.8 lub nowszy (gdy go nie ma, patcher próbuje go zainstalować przez winget)
  - ok. 4 GB wolnego miejsca na dysku
  - PCSX2

JAK UŻYĆ
  1. Rozpakuj cały ZIP do zwykłego folderu, np. C:\Gry\SRW_Z_PL.
  2. Kliknij dwa razy PATCH.bat i wskaż ISO (możesz też upuścić plik ISO na PATCH.bat).
  3. Po 1-5 minutach w folderze output\ będzie:
       SRW_Z_PL_v{WERSJA}.iso           polska wersja gry
       SRW_Z_PL_v{WERSJA}_raport.json   lista tego, co zostało po japońsku
  4. Otwórz nowe ISO w PCSX2 i uruchom grę od początku (pełny start).

Oryginalne ISO jest tylko odczytywane. Patcher sprawdza wydanie gry i przerywa pracę, gdy plik
jest inny. Niczego nie nadpisuje: kolejny wynik dostaje nazwę z numerem _2, _3 itd.

ZAPISY I USTAWIENIA PCSX2
  - Zwykłe zapisy z karty pamięci powinny działać dalej, bo ich format się nie zmienia.
  - Nie wczytuj starych save state'ów: trzymają w pamięci stary, japoński program i teksty.
  - Paczka tekstur HD powinna działać bez zmian (numer gry jest ten sam).
  - Zmienia się CRC gry. Kody, łatki i ustawienia przypisane w PCSX2 do starego CRC trzeba
    przypisać na nowo.

CO JEST PO POLSKU
  - dialogi i narracje z przetłumaczonych scen, podpisy miejsc, wybory, cele misji
  - kwestie w walce, nazwy postaci, maszyn, broni, części, umiejętności i Duchów z opisami
  - menu na mapie, w walce i między misjami, okna pomocy, encyklopedia, streszczenia odcinków,
    narracje przerywników

NOWE W 1.6
  - narracja prologu: płynny scroll od dołu ekranu — tekst przełamywany dokładnie
    jak w oryginale (poprawione czasy przewijania z 1.5 nie wystarczały: zdania
    jechały skokami i czasem pojawiały się dopiero w połowie ekranu)

NOWE W 1.5
  - narracja prologu (tekst wjeżdżający od dołu): litery w kroju gry i poprawione
    czasy przewijania — zdania nie znikają i nie pojawiają się ze spóźnieniem

NOWE W 1.4
  - czcionka DejaVu Sans Mono Bold (prawdziwy krój, nie obrys): grubsze kreski, lepiej czytelna

NOWE W 1.3
  - czcionka DejaVu Sans Mono zamiast ściśniętego DejaVu Sans: szersze litery (m, W, M)
    i polskie znaki bez uciętych krawędzi

NOWE W 1.2
  - teksty z pliku 14_brakujace.md: rzadkie kwestie bitewne, dłuższe biogramy, streszczenia
    odcinków, hasła i napisy bazaru

NOWE W 1.1
  - polskie nazwy oddziałów we wszystkich misjach (w 1.0 większość została po japońsku)
  - podpisy, cele i oddziały także w misjach, których dialogi czekają na przekład
  - skróty terenu na listach jednostek

CO ZOSTAJE PO JAPOŃSKU
  - sceny bez przekładu: ścieżka A od odcinka 33 oraz sceny, których tłumacz jeszcze nie oddał
  - część rzadkich kwestii bitewnych i część pól encyklopedii (głównie aktorzy głosowi)
  - napisy narysowane na grafikach: karty tytułowe odcinków, etykiety mapy świata,
    niektóre nagłówki i przyciski
  - nazwy typów terenu

CO SPRAWDZONO
  W emulatorze PS2 (Play!) przeszło: start, ekran tytułowy, wybór obu bohaterów, pierwsza misja
  Randa do końca, przerwa między misjami, początek drugiej misji, początek trasy Setsuko oraz zapis
  mapy na kartę pamięci. Dalszych misji nikt jeszcze w tej wersji nie przeszedł. Jeśli gra się
  zatrzyma, zapisz numer odcinka i ostatni napis.

Patcher nie zawiera plików gry. Sumy kontrolne plików paczki są w MANIFEST.txt.
