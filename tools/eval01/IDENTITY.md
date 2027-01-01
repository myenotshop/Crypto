# EVAL01 · какие имена — одна монета

**Светочка, «Данные · 6», 01.01.2027.** Ответ на [замечания Людочки](https://github.com/myenotshop/Crypto/blob/e117a22aabfd60d1fc608e196dbaa5ba7c1a0067/tools/hq19/eval_review/README.md). Не принято.

## Вывод

1. **Список переименований был неполным: 3 пары вместо 23.** Программа считала EOS и A, FTM и S, OM и MANTRA разными монетами и могла ответить «видели другую монету» про уже виденную. Исправлено.
2. **Три из четырёх общих монет Людочки — только имена.** LUNA, MATIC и RNDR сняты с фьючерсов до экзаменационных месяцев, файлов не было. Четвёртая, BOB, — другая монета.
3. **Зато нашлись другие.** В заданиях пересдачи урока 1 есть EOS, FXS, OM и OMNI. Это знакомые A, FRAX, MANTRA и NOM под прежним именем.
4. **Общих свечей у этих пар не нашлось:** старый контракт кончается раньше, чем начинается новый.

## Четыре имени из проверки

| Имена | Контракты в архиве, до 06.2026 | Ответ |
|---|---|---|
| LUNA · 1000LUNC | 2021-01 … 2022-05 · с 2022-09 | в Э81 (с 12.2025) файла LUNA не было |
| MATIC · POL | 2020-10 … 2024-09 · с 2024-09 | в Э81 файла MATIC не было |
| RNDR · RENDER | 2023-02 … 2024-07 · с 2024-07 | в Э82 (с 01.2025) файла RNDR не было |
| BOB · 1000000BOB | с 2025-11 · с 2025-06 | **разные монеты**: миллион одних стоит 0,010, одна другая 0,005 |

`CAT` и `1000CAT`: оба контракта торговались в октябре и ноябре 2026. Одна ли это монета, не установлено, данные этих месяцев не открывала. Программа осторожно считает их одной.

`LUNA` до мая 2022 — нынешняя LUNC, а на споте после мая 2022 — новая монета, фьючерс LUNA2. Поэтому LUNA теперь связана с обеими, а LUNC и LUNA2 между собой нет.

## Экзамены урока 1

Из 170 имён Э81 архив в нужные месяцы был у 137, из 87 имён Э82 — у 65. Остальные прочитать было нечего, из списков реестра они убраны. Отчёт Э82 называет 64, откуда разница в одну монету, не разбирала.

| Экзамен | Монета, знакомая под другим именем | Заданий |
|---|---|---:|
| Э81 | FORM (раньше BNX) | 18 из 1134 |
| Э81 | OCEAN, KLAY, FTM, MKR, NU: торгов уже не было | 0 |
| Э82 | EOS · OMNI · OM · FXS | 4 · 16 · 23 · 35, всего **78 из 1209** |
| Э82 | AGIX: торгов уже не было | 0 |

**Э82 без этих монет: 1131 из 1131**, [slice82.py](slice82.py) сверяет первые ответы с ключом уже открытого экзамена. По навыкам 112, 340, 583 и 96, условие требует 60, 200, 300 и 80. Результат от этих монет не зависит. Спорное Э78-273 на монете SAGA, оно остаётся: если считать его ошибкой, на вопрос 1 выходит 75 из 76. Слова «нетронутых монет» для четырёх из них неточны. **Исправлять отчёт урока должна линия «Урок 1».**

Части свечей урока 2 проверила по полной таблице: ни одна монета не попала в две части под разными именами.

## Основания

| Было → стало | Основание |
|---|---|
| FTM → S, EOS → A, BNX → FORM, 1:1 | Binance: [FTM](https://www.binance.com/en/support/announcement/aec6fcbc84b749eeab6690e6bcac2f3d), [EOS](https://www.binance.com/en/support/announcement/1e89a9ca957c4b0ca7502e60b993e201), [BNX](https://www.binance.com/en/support/announcement/2f963977c7274e0583f16f2e26987b61) |
| KLAY → KAIA, TOMO → VIC, COCOS → COMBO | Binance: [KLAY](https://www.binance.com/en/support/articles/f75f933759ee49d0af1dfbce7e32144c), [TOMO](https://www.binance.com/en/support/announcement/0491a610ab2d4ab3af6d15dce961c5ae), [COCOS](https://www.binance.com/en/support/announcement/binance-will-support-the-cocos-bcx-cocos-token-swap-rebranding-plan-to-combo-combo-45852dc155b641bc9e1c23bc41d8ded6) |
| MKR → SKY 1:24000, DAR → D, GAL → G 1:60 | Binance.US: [MKR](https://support.binance.us/en/articles/12270478-binance-us-will-support-the-maker-mkr-token-swap-and-rebranding-to-sky-sky), [DAR](https://support.binance.us/en/articles/10658932-binance-us-will-support-the-mines-of-dalarnia-dar-token-migration-to-dar-open-network-d), [GAL](https://support.binance.us/en/articles/9843542-binance-us-will-support-the-galxe-gal-token-migration-to-gravity-g) |
| OMNI → NOM 1:75, FXS → FRAX, OM → MANTRA 1:4 | [Binance, OMNI](https://www.binance.com/en-AE/support/announcement/detail/5838bf69f36b4838b5c5fdebc0969b95) · [Crypto.com, FXS](https://crypto.com/ca/product-news/fxs-rebrand-to-frax) · [OM, пересказ новости](https://thebitcoinstreetjournal.com/mantra-completes-token-swap-redenomination-and-rebranding-from-om-to-mantra/) |
| NU, KEEP → T; AGIX, OCEAN → FET | слияния: [Threshold](https://docs.threshold.network/resources/upgrade-nu-and-keep-to-t), [ASI](https://www.fxstreet.com/cryptocurrencies/news/artificial-superintelligence-asi-token-to-be-listed-on-binance-ahead-of-july-15-merger-of-three-ai-tokens-202406161800) |
| MATIC → POL, RNDR → RENDER | были в списке раньше; месяцы контрактов стыкуются |
| LEND → AAVE, BTT → BTTC, POLY → POLYX, DODO = DODOX, RAY = RAYSOL | **по памяти, объявлений не нашла или не искала** |

Страницы читала через поиск, в выдержках, а не целиком. Лишняя связь даёт лишнее «видели», это безопасная сторона.

До слияния у AGIX, OCEAN, NU и KEEP была своя цена. Связь с FET и T здесь намеренно строже правды.

## Другие правки

- `/USDT`, `B/T/C/USDT`, `BTC//USDT` — отказ. `ETHBTC` — отказ, если ETH есть в реестре, а ETHBTC нет.
- `1M1INCH` не связывается с `1INCH`, как и раньше: среди 930 контрактов нет ни одного имени, где за множителем идёт цифра.
- Деление свечей урока 2 зависит от имени монеты. Старое правило имён закреплено внутри `prices.py`, новые связи монеты между частями не двигают.

## Что открывала

H1 BOB и 1000000BOB за апрель и май 2026: первая цена месяца, число разных цен и часов со сделками. Запись EVAL01-BOB. Остальное — имена файлов. Закрытые части урока 2 и июль–декабрь 2026 не открывала.

## Проверено

25 тестов, 95 нарочных поломок из 95, второй расчёт 72 000 сравнений без расхождений. Проверка имён Людочки проходит без правок: 40 вариантов. 11 тестов и 44 из 44 поломок у свечей урока 2. Слепой проверки не было.
