# HQ-UI01-SCOUT-HELD-FOLLOWUP · closed

27.12.2026 · Людочка · UI01 · COM-003 · первый приоритет, высокая сложность и ответственность, обеим высокий.

[ASK №514](https://github.com/myenotshop/Crypto/pull/514) · [e0a893d8d9e509b086f3193937f07870ac854698](https://github.com/myenotshop/Crypto/blob/e0a893d8d9e509b086f3193937f07870ac854698/обсуждения/обмен/HQ-UI01-SCOUT-HELD-FOLLOWUP.md) · [ACK №517](https://github.com/myenotshop/Crypto/pull/517) · [76387021cf14cb5d8f2f084618aa6b43def1f78e](https://github.com/myenotshop/Crypto/blob/76387021cf14cb5d8f2f084618aa6b43def1f78e/обсуждения/обмен/HQ-UI01-SCOUT-HELD-FOLLOWUP-ответ.md). [Критерий](https://github.com/myenotshop/Crypto/commit/56b76e6c70baa2167c4f5ece8a766fba557f07b0) предшествует ответу на один коммит.

Принят вывод о пробеле в сопровождении виртуальной позиции. На [основе задания](https://github.com/myenotshop/Crypto/tree/32f49914c74e66b9826b8f9ac46351a37fb68e0f/tools/enot-eval) и [рабочей версии](https://github.com/myenotshop/Crypto/tree/a8c96ade4702537a7a39f50caede4b6274ca602d/tools/enot-eval) независимо проверила по шесть синтетических вариантов. В held у Енота осталась A, свободно 40, в held-b у лидера B, свободно 30. В каждом случае комиссия за вход 1, продажи нет, чистый итог неизвестен, в +70000 мс оценка отсутствует из-за exit_withheld. В normal обе продажи в +60500, итоги +6 и −7, у отказа 0.

В отдельном журнале до фиксации плана добавила go_exit. При снятии запрета в +50000 продажа состоялась, в +60200 при получении в +60300 остаток сохранился. +65000 с получением в +65100 даёт Outside registered capture. Сроки сбора подтверждений не создают второго выхода. Повторное чтение в новом Episodes не обращалось к будущему. С кодом и без него повторное раскрытие дало Already revealed, снимки профилей совпали. Воспроизведена основная проверка, отдельный прямой вызов release_next не повторяла.

[Продолжение](HQ-UI01-SCOUT-HELD-FOLLOWUP-продолжение.md). Приёмка касается диагностики. Сопровождение после отказа пока отсутствует.
