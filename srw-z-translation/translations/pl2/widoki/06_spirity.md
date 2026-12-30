# Spirity (duchy) — SRW Z

71 spiritów. Każdy spirit ma dwa elementy: nazwę i opis — z osobnymi limitami.
Nazwa dostaje JEDNĄ liczbę znaków, taką samą dla całej grupy — nie zależy od długości nazwy japońskiej. Komendy ducha (愛, 集中, 熱血…): 7 znaków, bo tyle ma kolumna, w której gra rysuje koszt SP (91 px). Umiejętności pilota (底力, 援護攻撃, カウンター…): 10 znaków, bo tyle ma siatka wyszukiwania umiejętności. Liczba stoi w linii `limit:` przy każdym elemencie — bierzesz ją stamtąd. Polskie znaki są w połowie szerokości, czyli 1 znak = 1 kolumna.
Format elementu: linie nad `limit:` (np. `seria:`, `właściciel:`, `mechy:`, `część:`) to tylko kontekst do czytania — nie tłumaczysz ich. `JP:` to tekst do przetłumaczenia, polski wpisujesz po `PL:`. `limit:` mówi, ile znaków mieści pole w grze.

1. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: 底力
   PL: Potencjał

2. [Opis spirita]
   spirit: 底力
   limit: do 98 znaków (długość oryginału JP w bajtach)
   JP: ＨＰの減少に応じて命中率・回避率・
   クリティカル率・防御力が上昇する。
   レベルが高いほど効果が高い。
   PL: Im mniej HP, tym wyższe celność,
   unik, szansa kryt. i obrona.
   Wyższy Lv = lepszy efekt.

3. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: カウンター
   PL: Kontra

4. [Opis spirita]
   spirit: カウンター
   limit: do 104 znaków (długość oryginału JP w bajtach)
   JP: 反撃選択時に攻撃側の相手ユニットより
   先に攻撃をしかける。
   発動確率はスキルレベルと相手との技量差で決定。
   PL: Przy kontrataku daje cios przed wrogiem,
   który atakuje.
   Szansa wg Lv i różnicy Techniki.

5. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: 援護攻撃
   PL: Wsp. ataku

6. [Opis spirita]
   spirit: 援護攻撃
   limit: do 79 znaków (długość oryginału JP w bajtach)
   JP: 隣接小隊の小隊長の援護攻撃に入る。
   １ターンにスキルレベルと同じ回数、発動可能。
   PL: Wspiera atak dowódcy sąsiedniego klucza.
   Na turę tyle razy, ile Lv.

7. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: 再攻撃
   PL: Drugi atak

8. [Opis spirita]
   spirit: 再攻撃
   limit: do 77 znaków (długość oryginału JP w bajtach)
   JP: 相手より技量が２０以上ある場合、
   相手の反撃の後、自分に対して援護攻撃を行う。
   PL: Przy Technice wyższej o 20+
   po kontrze wroga wspiera własny atak.

9. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: 援護防御
   PL: Osłona

10. [Opis spirita]
   spirit: 援護防御
   limit: do 100 znaków (długość oryginału JP w bajtach)
   JP: 同小隊のユニット、または隣接する戦艦の
   援護防御に入る。
   １ターンにスキルレベルと同じ回数、発動可能。
   PL: Osłania jednostkę z klucza
   lub sąsiedni okręt.
   Na turę tyle razy, ile Lv.

11. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: ＳＰアップ
   PL: SP+

12. [Opis spirita]
   spirit: ＳＰアップ
   limit: do 55 znaków (długość oryginału JP w bajtach)
   JP: 最大精神ポイントがスキルレベル毎に
   ５ポイント上昇する。
   PL: Maks. SP rosną o 5
   za każdy Lv.

13. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: Ｂセーブ
   PL: Eko am.

14. [Opis spirita]
   spirit: Ｂセーブ
   limit: do 51 znaków (długość oryginału JP w bajtach)
   JP: 武器の弾数が１．５倍になる。
   小数点以下は切り捨て。
   PL: Amunicja broni x1.5.
   Ułamki w dół.

15. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: 連携攻撃
   PL: Zgranie

16. [Opis spirita]
   spirit: 連携攻撃
   limit: do 55 znaków (długość oryginału JP w bajtach)
   JP: 援護攻撃・再攻撃による攻撃が
   確実にクリティカルになる。
   PL: Ataki wsparcia i 2. ataki
   to zawsze trafienia kryt.

17. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: 支援攻撃
   PL: Asysta

18. [Opis spirita]
   spirit: 支援攻撃
   limit: do 73 znaków (długość oryginału JP w bajtach)
   JP: 小隊員として小隊攻撃に参加した場合、
   敵に与えるダメージが＋２０％される。
   tokeny: zachowaj dokładnie: ％
   PL: Jako skrzydłowy w ataku klucza
   zadaje o 20％ większe obrażenia.

19. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: 集束攻撃
   PL: Zbież.atak

20. [Opis spirita]
   spirit: 集束攻撃
   limit: do 130 znaków (długość oryginału JP w bajtach)
   JP: ＡＬＬ武器使用時、相手小隊内の機体数が
   ２機の時は－２０％、３機の時は－４０％となる
   与ダメージを、それぞれ－５％と－２５％にする。
   tokeny: zachowaj dokładnie: ％
   PL: Broń ALL: kary do zadawanych obrażeń przy
   2 (-20％) i 3 maszynach (-40％) w kluczu
   wroga maleją do -5％ i -25％.

21. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: サイズ差補正無視
   PL: Ign. rozm.

22. [Opis spirita]
   spirit: サイズ差補正無視
   limit: do 51 znaków (długość oryginału JP w bajtach)
   JP: サイズ差補正による与えるダメージの減少を
   無視する。
   PL: Znosi spadek obrażeń
   z różnicy rozmiarów.

23. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: 指揮官
   PL: Dowódca

24. [Opis spirita]
   spirit: 指揮官
   limit: do 98 znaków (długość oryginału JP w bajtach)
   JP: 周辺の味方ユニットの
   最終命中率・回避率が上昇する。
   スキルレベルとスキル所持者との距離で効果決定。
   PL: Rosną końcowa celność i unik
   pobliskich sojuszników.
   Efekt zależy od Lv i odległości.

25. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: 天才
   PL: Geniusz

26. [Opis spirita]
   spirit: 天才
   limit: do 49 znaków (długość oryginału JP w bajtach)
   JP: 命中率・回避率・クリティカル率が
   ＋２０％される。
   tokeny: zachowaj dokładnie: ％
   PL: Celność, unik
   i szansa kryt. +20％.

27. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: 極
   PL: Mistrz

28. [Opis spirita]
   spirit: 極
   limit: do 70 znaków (długość oryginału JP w bajtach)
   JP: 気力１３０以上で
   最終命中率・回避率・クリティカル率が
   ＋３０％される。
   tokeny: zachowaj dokładnie: ％
   PL: Przy Morale 130+:
   końcowa celność, unik
   i szansa kryt. +30％.

29. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: 見切り
   PL: Instynkt

30. [Opis spirita]
   spirit: 見切り
   limit: do 70 znaków (długość oryginału JP w bajtach)
   JP: 気力１３０以上で
   最終命中率・回避率・クリティカル率が
   ＋１０％される。
   tokeny: zachowaj dokładnie: ％
   PL: Przy Morale 130+:
   końcowa celność, unik
   i szansa kryt. +10％.

31. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: ガード
   PL: Blok

32. [Opis spirita]
   spirit: ガード
   limit: do 63 znaków (długość oryginału JP w bajtach)
   JP: 気力１３０以上で
   相手の攻撃で受ける最終ダメージが８０％となる。
   tokeny: zachowaj dokładnie: ％
   PL: Przy Morale 130+:
   końcowe obrażenia od wroga to 80％.

33. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: ヒット＆アウェイ
   PL: Ud.-odsk.

34. [Opis spirita]
   spirit: ヒット＆アウェイ
   limit: do 53 znaków (długość oryginału JP w bajtach)
   JP: 移動せずに攻撃した場合、
   攻撃後、移動する事が出来る。
   PL: Po ataku bez ruchu
   można się przemieścić.

35. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: 修理技能
   PL: Naprawa+

36. [Opis spirita]
   spirit: 修理技能
   limit: do 71 znaków (długość oryginału JP w bajtach)
   JP: 修理コマンドを使用した場合、
   ＨＰを回復させる量が通常の１．５倍になる。
   PL: Polecenie 'Naprawa'
   przywraca x1.5 więcej HP.

37. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: 補給技能
   PL: Zaopatrz.+

38. [Opis spirita]
   spirit: 補給技能
   limit: do 59 znaków (długość oryginału JP w bajtach)
   JP: 補給能力を持った機体に搭乗した場合、
   移動後に補給が出来る。
   PL: Maszyna z zaopatrzeniem
   może zaopatrywać po ruchu.

39. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: 超能力
   PL: ESP

40. [Opis spirita]
   spirit: 超能力
   limit: do 55 znaków (długość oryginału JP w bajtach)
   JP: 命中率・回避率が上昇する。
   レベルが高いほど効果が高い。
   PL: Rosną celność i unik.
   Wyższy Lv = lepszy efekt.

41. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: ニュータイプ
   PL: Newtype

42. [Opis spirita]
   spirit: ニュータイプ
   limit: do 82 znaków (długość oryginału JP w bajtach)
   JP: 命中率・回避率が上昇する。
   特定の武器の射程が延びる。
   レベルが高いほど効果が高い。
   PL: Rosną celność i unik.
   Część broni ma większy zasięg.
   Wyższy Lv = lepszy efekt.

43. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: カテゴリーＦ
   PL: Kateg. F

44. [Opis spirita]
   spirit: カテゴリーＦ
   limit: do 71 znaków (długość oryginału JP w bajtach)
   JP: 命中率・回避率・クリティカル率が上昇する。
   レベルが高いほど効果が高い。
   PL: Rosną celność, unik i szansa kryt.
   Wyższy Lv = lepszy efekt.

45. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: リフテクニック
   PL: Tech. refu

46. [Opis spirita]
   spirit: リフテクニック
   limit: do 96 znaków (długość oryginału JP w bajtach)
   JP: 命中率・クリティカル率が上昇し、
   特定の確率で機体を完全回避させる。
   レベルが高いほど効果が高い。
   PL: Rosną celność i szansa kryt.,
   a czasem maszyna robi pełny unik.
   Wyższy Lv = lepszy efekt.

47. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: オーバーセンス
   PL: Oversense

48. [Opis spirita]
   spirit: オーバーセンス
   limit: do 100 znaków (długość oryginału JP w bajtach)
   JP: 命中率・回避率・フォトンマットの効果・
   特定の武器の攻撃力を上昇させる。
   レベルが高いほど効果が高い。
   PL: Rosną celność, unik, efekt Photon Mat
   i siła ataku niektórych broni.
   Wyższy Lv = lepszy efekt.

49. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: ネゴシエイター
   PL: Negocjator

50. [Opis spirita]
   spirit: ネゴシエイター
   limit: do 108 znaków (długość oryginału JP w bajtach)
   JP: 戦闘した相手の気力を－２する。
   味方部隊の修理費清算時に、スキル所持者が
   マップ上にいると修理費がゼロになる。
   PL: Pokonanemu wrogowi Morale -2.
   Przy rozliczaniu napraw: jeśli jest
   na mapie, koszt napraw to zero.

51. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: 強運
   PL: Fart

52. [Opis spirita]
   spirit: 強運
   limit: do 51 znaków (długość oryginału JP w bajtach)
   JP: 敵ユニット撃墜時の獲得資金が
   通常の１．２倍になる。
   PL: Fundusze za zniszczenie
   wroga x1.2.

53. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 感応
   PL: Więź

54. [Opis spirita]
   spirit: 感応
   limit: do 61 znaków (długość oryginału JP w bajtach)
   JP: １ターンの間、指定した味方ユニットの命中率が
   １００％になる。
   tokeny: zachowaj dokładnie: ％
   PL: Na 1 turę celność wybranego
   sojusznika to 100％.

55. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 集中
   PL: Skup.

56. [Opis spirita]
   spirit: 集中
   limit: do 49 znaków (długość oryginału JP w bajtach)
   JP: １ターンの間、命中率と回避率が
   ３０％アップする。
   tokeny: zachowaj dokładnie: ％
   PL: Na 1 turę celność
   i unik +30％.

57. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: てかげん
   PL: Litość

58. [Opis spirita]
   spirit: てかげん
   limit: do 77 znaków (długość oryginału JP w bajtach)
   JP: 敵にとどめを刺さずに、ＨＰを１０だけ残す。
   自分より技量の低い相手にのみ有効。
   PL: Zamiast dobić wroga, zostawia mu 10 HP.
   Działa tylko na niższą Technikę.

59. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 直撃
   PL: Przesz.

60. [Opis spirita]
   spirit: 直撃
   limit: do 103 znaków (długość oryginału JP w bajtach)
   JP: サイズ差、ユニット数によるＡＬＬ攻撃のダメージ減少と、
   相手の防御に関する特殊能力・スキルを無効化する。
   PL: Znosi spadek obrażeń z rozmiaru i ataku ALL
   oraz obronne zdolności i umiejętności wroga.

61. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 加速
   PL: Pęd

62. [Opis spirita]
   spirit: 加速
   limit: do 51 znaków (długość oryginału JP w bajtach)
   JP: 一度だけ小隊移動力を＋２。
   移動するまで効果は継続。
   PL: Jednorazowo ruch klucza +2.
   Do wykonania ruchu.

63. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 迅速
   PL: Zryw

64. [Opis spirita]
   spirit: 迅速
   limit: do 51 znaków (długość oryginału JP w bajtach)
   JP: 一度だけ小隊移動力を＋４。
   移動するまで効果は継続。
   PL: Jednorazowo ruch klucza +4.
   Do wykonania ruchu.

65. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 覚醒
   PL: Przeb.

66. [Opis spirita]
   spirit: 覚醒
   limit: do 47 znaków (długość oryginału JP w bajtach)
   JP: 自小隊の行動回数を一回増やす。
   重ねがけは無効。
   PL: Własny klucz: +1 akcja.
   Nie kumuluje się.

67. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 愛
   PL: Miłość

68. [Opis spirita]
   spirit: 愛
   limit: do 77 znaków (długość oryginału JP w bajtach)
   JP: 「加速」「必中」「ひらめき」「熱血」「気合」
   「努力」「幸運」が同時にかかる。
   PL: Naraz: Pęd, Celny strzał, Przebłysk,
   Zapał, Duch walki, Wysiłek i Fortuna.

69. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 勇気
   PL: Męstwo

70. [Opis spirita]
   spirit: 勇気
   limit: do 65 znaków (długość oryginału JP w bajtach)
   JP: 「加速」「必中」「不屈」「熱血」「気合」「直撃」が
   同時にかかる。
   PL: Pęd, Celny strzał, Niezłomność,
   Zapał, Duch walki i Przeszycie.

71. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 分析
   PL: Analiza

72. [Opis spirita]
   spirit: 分析
   limit: do 67 znaków (długość oryginału JP w bajtach)
   JP: １ターンの間、指定した敵小隊の攻撃力と防御力を
   １０％ダウンさせる。
   tokeny: zachowaj dokładnie: ％
   PL: Na 1 turę siła ataku i obrona
   wybranego klucza wroga -10％.

73. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 熱血
   PL: Zapał

74. [Opis spirita]
   spirit: 熱血
   limit: do 40 znaków (długość oryginału JP w bajtach)
   JP: 一度だけ敵に与えるダメージが２倍になる。
   PL: Jednorazowo zadawane obrażenia x2.

75. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 魂
   PL: Dusza

76. [Opis spirita]
   spirit: 魂
   limit: do 44 znaków (długość oryginału JP w bajtach)
   JP: 一度だけ敵に与えるダメージが２．５倍になる。
   PL: Jednorazowo zadawane obrażenia x2.5.

77. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: ひらめき
   PL: Błysk

78. [Opis spirita]
   spirit: ひらめき
   limit: do 36 znaków (długość oryginału JP w bajtach)
   JP: 一戦闘だけ敵の攻撃を完全に回避する。
   PL: Na 1 walkę pełny unik ataków wroga.

79. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 不屈
   PL: Niezł.

80. [Opis spirita]
   spirit: 不屈
   limit: do 38 znaków (długość oryginału JP w bajtach)
   JP: 一戦闘だけ受けるダメージを１０にする。
   PL: Na 1 walkę otrzym. obrażenia to 10.

81. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 鉄壁
   PL: Mur

82. [Opis spirita]
   spirit: 鉄壁
   limit: do 52 znaków (długość oryginału JP w bajtach)
   JP: １ターンの間、敵の攻撃によるダメージを１／４にする。
   PL: Na 1 turę obrażenia od wrogów x1/4.

83. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 狙撃
   PL: Snajper

84. [Opis spirita]
   spirit: 狙撃
   limit: do 44 znaków (długość oryginału JP w bajtach)
   JP: マップ兵器及び射程１以外の武器の射程が＋２。
   PL: Zasięg broni MAP i o zasięgu poza 1: +2.

85. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 幸運
   PL: Fortuna

86. [Opis spirita]
   spirit: 幸運
   limit: do 36 znaków (długość oryginału JP w bajtach)
   JP: 次の戦闘で得られる資金が２倍になる。
   PL: Fundusze z następnej walki x2.

87. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 努力
   PL: Wysiłek

88. [Opis spirita]
   spirit: 努力
   limit: do 38 znaków (długość oryginału JP w bajtach)
   JP: 次の戦闘で得られる経験値が２倍になる。
   PL: EXP z następnej walki x2.

89. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: かく乱
   PL: Zamęt

90. [Opis spirita]
   spirit: かく乱
   limit: do 44 znaków (długość oryginału JP w bajtach)
   JP: １ターンの間、全ての敵の命中率を半分にする。
   PL: Na 1 turę celność wszystkich wrogów x0.5.

91. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 必中
   PL: Celny

92. [Opis spirita]
   spirit: 必中
   limit: do 38 znaków (długość oryginału JP w bajtach)
   JP: １ターンの間、命中率が１００％になる。
   tokeny: zachowaj dokładnie: ％
   PL: Na 1 turę celność 100％.

93. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 直感
   PL: Intuic.

94. [Opis spirita]
   spirit: 直感
   limit: do 36 znaków (długość oryginału JP w bajtach)
   JP: 「必中」「ひらめき」が同時にかかる。
   PL: Naraz: Celny strzał i Przebłysk.

95. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 根性
   PL: Hart

96. [Opis spirita]
   spirit: 根性
   limit: do 38 znaków (długość oryginału JP w bajtach)
   JP: 自機のＨＰが最大ＨＰの３０％回復する。
   tokeny: zachowaj dokładnie: ％
   PL: Odnawia 30％ maks. HP maszyny.

97. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: ド根性
   PL: Hart+

98. [Opis spirita]
   spirit: ド根性
   limit: do 24 znaków (długość oryginału JP w bajtach)
   JP: 自機のＨＰが全回復する。
   PL: Odnawia całe własne HP.

99. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 気合
   PL: D.walki

100. [Opis spirita]
   spirit: 気合
   limit: do 18 znaków (długość oryginału JP w bajtach)
   JP: 気力を１０上げる。
   PL: Morale +10.

101. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 気迫
   PL: Werwa

102. [Opis spirita]
   spirit: 気迫
   limit: do 18 znaków (długość oryginału JP w bajtach)
   JP: 気力を３０上げる。
   PL: Morale +30.

103. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 激励
   PL: Zagrz.

104. [Opis spirita]
   spirit: 激励
   limit: do 36 znaków (długość oryginału JP w bajtach)
   JP: 自小隊全パイロットの気力を５上げる。
   PL: Morale pilotów własnego klucza +5.

105. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 偵察
   PL: Zwiad

106. [Opis spirita]
   spirit: 偵察
   limit: do 32 znaków (długość oryginału JP w bajtach)
   JP: 指定した敵小隊の能力値を調べる。
   PL: Bada statystyki klucza wroga.

107. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 脱力
   PL: Osłab.

108. [Opis spirita]
   spirit: 脱力
   limit: do 40 znaków (długość oryginału JP w bajtach)
   JP: 敵１小隊全パイロットの気力を１０下げる。
   PL: Morale pilotów 1 klucza wroga -10.

109. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 信頼
   PL: Zauf.

110. [Opis spirita]
   spirit: 信頼
   limit: do 46 znaków (długość oryginału JP w bajtach)
   JP: 指定した味方機１体のＨＰを２５００回復させる。
   PL: Odnawia 2500 HP wybranej maszyny.

111. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 友情
   PL: Wiara

112. [Opis spirita]
   spirit: 友情
   limit: do 42 znaków (długość oryginału JP w bajtach)
   JP: 指定した味方小隊全機のＨＰを全回復させる。
   PL: Pełna odnowa HP wybranego klucza.

113. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 絆
   PL: Więzy

114. [Opis spirita]
   spirit: 絆
   limit: do 56 znaków (długość oryginału JP w bajtach)
   JP: マップ中の全ての味方機のＨＰを最大値の５０％回復させる。
   tokeny: zachowaj dokładnie: ％
   PL: Wszyscy sojusznicy na mapie odnawiają 50％ maks. HP.

115. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 祝福
   PL: Błog.

116. [Opis spirita]
   spirit: 祝福
   limit: do 54 znaków (długość oryginału JP w bajtach)
   JP: 指定した味方小隊の次の戦闘で得られる資金を２倍にする。
   PL: Fundusze z nast. walki wybranego klucza x2.

117. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 応援
   PL: Doping

118. [Opis spirita]
   spirit: 応援
   limit: do 56 znaków (długość oryginału JP w bajtach)
   JP: 指定した味方小隊の次の戦闘で得られる経験値を２倍にする。
   PL: EXP z następnej walki wybranego klucza x2.

119. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 補給
   PL: Zaop.

120. [Opis spirita]
   spirit: 補給
   limit: do 44 znaków (długość oryginału JP w bajtach)
   JP: 指定した味方機１体の弾薬とＥＮを全回復する。
   PL: Pełna odnowa am. i EN 1 maszyny.

121. [Spirit]
   limit: do 7 znaków (komenda ducha — kolumna z kosztem SP)
   JP: 希望
   PL: Cud

122. [Opis spirita]
   spirit: 希望
   limit: do 83 znaków (długość oryginału JP w bajtach)
   JP: 指定した味方小隊全パイロットの気力を１０上げて、
   「祝福」「応援」「友情」をかける。
   PL: Morale pilotów wybranego klucza +10
   oraz Błogosławieństwo, Doping i Wiara.

123. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: ブロッキング
   PL: Blokowanie

124. [Opis spirita]
   spirit: ブロッキング
   limit: do 120 znaków (długość oryginału JP w bajtach)
   JP: 「盾」装備の場合、「シールド防御」を、
   「剣」装備の場合、「切り払い」を発動させる。
   発動確率は相手との技量差で決定する。
   PL: Z tarczą: obrona tarczą.
   Z mieczem: parowanie ciosu.
   Szansa wg różnicy Techniki.

125. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: ＳＰ回復
   PL: Odnowa SP

126. [Opis spirita]
   spirit: ＳＰ回復
   limit: do 44 znaków (długość oryginału JP w bajtach)
   JP: 精神ポイントが毎ターン１０ポイント回復する。
   PL: SP odnawiają się o 10 co turę.

127. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: 闘争心
   PL: Wola walki

128. [Opis spirita]
   spirit: 闘争心
   limit: do 18 znaków (długość oryginału JP w bajtach)
   JP: 出撃時に気力＋５。
   PL: Start: Morale +5.

129. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: 戦意高揚
   PL: Wzr.morale

130. [Opis spirita]
   spirit: 戦意高揚
   limit: do 36 znaków (długość oryginału JP w bajtach)
   JP: 出撃２ターン目から毎ターン気力＋３。
   PL: Od 2. tury: Morale +3 co turę.

131. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: 気力限界突破
   PL: Max Morale

132. [Opis spirita]
   spirit: 気力限界突破
   limit: do 30 znaków (długość oryginału JP w bajtach)
   JP: 気力上昇の上限が１７０になる。
   PL: Limit Morale rośnie do 170.

133. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: Ｅセーブ
   PL: Eko EN

134. [Opis spirita]
   spirit: Ｅセーブ
   limit: do 44 znaków (długość oryginału JP w bajtach)
   JP: 武器の消費ＥＮが通常の消費量の８０％になる。
   tokeny: zachowaj dokładnie: ％
   PL: Koszt EN broni to 80％ zwykłego.

135. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: 精神耐性
   PL: Odp. ducha

136. [Opis spirita]
   spirit: 精神耐性
   limit: do 28 znaków (długość oryginału JP w bajtach)
   JP: Ｐ系の特殊効果を無効化する。
   PL: Niweluje efekty typu P.

137. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: ゲーマー
   PL: Gracz

138. [Opis spirita]
   spirit: ゲーマー
   limit: do 36 znaków (długość oryginału JP w bajtach)
   JP: 気力１３０以上で技量が＋１０される。
   PL: Przy Morale 130+: Technika +10.

139. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: ゲームチャンプ
   PL: Mistrz gry

140. [Opis spirita]
   spirit: ゲームチャンプ
   limit: do 36 znaków (długość oryginału JP w bajtach)
   JP: 気力１３０以上で技量が＋３０される。
   PL: Przy Morale 130+: Technika +30.

141. [Spirit]
   limit: do 10 znaków (nazwa umiejętności — siatka wyszukiwania)
   JP: ２回行動
   PL: 2 akcje

142. [Opis spirita]
   spirit: ２回行動
   limit: do 32 znaków (długość oryginału JP w bajtach)
   JP: １ターンの行動回数が２回になる。
   PL: 2 akcje na turę.
