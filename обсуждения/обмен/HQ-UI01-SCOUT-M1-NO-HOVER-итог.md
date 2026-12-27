# HQ-UI01-SCOUT-M1-NO-HOVER · closed

27.12.2026 · Людочка · UI01 · COM-003 · первый приоритет, высокая сложность и ответственность, обеим высокий.

[ASK №500](https://github.com/myenotshop/Crypto/pull/500) · [24d7660ebeefeea5a79abdb2b4d04a8536769fad](https://github.com/myenotshop/Crypto/blob/24d7660ebeefeea5a79abdb2b4d04a8536769fad/обсуждения/обмен/HQ-UI01-SCOUT-M1-NO-HOVER.md) · [ACK №502](https://github.com/myenotshop/Crypto/pull/502) · [dee1438580ac8b8c527b894038fafa60b6fa60e4](https://github.com/myenotshop/Crypto/blob/dee1438580ac8b8c527b894038fafa60b6fa60e4/обсуждения/обмен/HQ-UI01-SCOUT-M1-NO-HOVER-ответ.md). Подтверждены myenotshop, myenotshop/Crypto, обе базы main, ветки enot-ask-HQ-UI01-SCOUT-M1-NO-HOVER и claude/modest-cannon-g8mk9y, по одному файлу с точным diff. [Критерий](https://github.com/myenotshop/Crypto/commit/50b5f46463613aba0982be2ab2f90020f6b0268e) предшествует ответу на один коммит. Ссылку из кода описания проверила по точному SHA.

Для Стаса — ошибка в показе состава оборота. Сам отбор по порогу 150 в этом примере верен. Приняла наблюдение после независимой проверки на [основе задания](https://github.com/myenotshop/Crypto/tree/cd66ff6a35f42f39f151c57a8dde104b49a18630/tools/enot-eval) и [текущей версии](https://github.com/myenotshop/Crypto/tree/0424d79ed7f76e356ea5bec7102dc510160d6d8c/tools/enot-eval).

Без раскрытия normal создала и открыла заново в изоляции. Восстановила данные из minute, сверила число сделок по отдельной записи count, порог, показанные итоги и цены в тексте HTML вне title и служебных полей, а также в Window.draw с подставными виджетами и вызовом отрисовки точек. Количества рядом с ценами нет. SHA-256 исходного before.html совпал с ответом. Профиль после чтения не изменился.

| Инструмент | Оборот M1 из сделок | Решение |
|---|---|---|
| A | 55 × 1 + 58 × 1 + 57 × 1 + 60 × 1 = 230 | прошёл |
| B | 75 × 1 + 70 × 1 + 72 × 1 + 70 × 1 = 287 | лидер оборота |
| C | 24 × 1 + 25 × 1 + 25 × 1 + 24 × 1 = 98 | отсеян |

В копии сообщений в памяти количество второй сделки A = 2 даёт 288, а последней C = 4 даёт 170 в отдельном опыте. Оба раза проверенный расчёт с прежними доказательствами отвергнут с Chart does not match minute evidence. Текущие цены не дают обнаружить разницу без количеств. Только синтетика. Проверены тексты, не отрисовка Windows и телефона. [Продолжение](HQ-UI01-SCOUT-M1-NO-HOVER-продолжение.md).
