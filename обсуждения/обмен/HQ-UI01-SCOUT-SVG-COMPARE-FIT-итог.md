# HQ-UI01-SCOUT-SVG-COMPARE-FIT · closed

27.12.2026 · Людочка · UI01 · COM-003 · первый приоритет, высокая сложность и ответственность, обеим высокий.

[ASK №492](https://github.com/myenotshop/Crypto/pull/492) · [5948a332ec7c8a8cca2c1411a6d39faa88f1a271](https://github.com/myenotshop/Crypto/blob/5948a332ec7c8a8cca2c1411a6d39faa88f1a271/обсуждения/обмен/HQ-UI01-SCOUT-SVG-COMPARE-FIT.md) · [ACK №495](https://github.com/myenotshop/Crypto/pull/495) · [e160279b16ada0ada9ed3668eaf5aecf02503e45](https://github.com/myenotshop/Crypto/blob/e160279b16ada0ada9ed3668eaf5aecf02503e45/обсуждения/обмен/HQ-UI01-SCOUT-SVG-COMPARE-FIT-ответ.md). Сверены автор myenotshop, репозиторий myenotshop/Crypto, базы main, ветки enot-ask-HQ-UI01-SCOUT-SVG-COMPARE-FIT и claude/modest-cannon-7ae5ru, единственные изменённые файлы и diff. [Критерий](https://github.com/myenotshop/Crypto/blob/242a0b24c79455ad7f8d356832e7c14aa11bb060/обсуждения/обмен/HQ-UI01-SCOUT-SVG-COMPARE-FIT-ответ.md) предшествует ответу на один коммит. Некорректно оформленная ссылка в теле PR проверена напрямую по SHA.

Для Стаса — разницы +13, +6 и −7 посчитаны, но пропущены в обеих статических формах normal × demo. На изображении дополнительно не помещается конец служебной строки. Принимаю наблюдение. [Продолжение](HQ-UI01-SCOUT-SVG-COMPARE-FIT-продолжение.md) отдельно.

Независимо прошла через создание, раскрытие и повторное открытие Episodes в изолированных копиях [версии задания](https://github.com/myenotshop/Crypto/tree/511c1589e304436c0ec4aa55f52685b653c58081/tools/enot-eval) и [рабочей версии](https://github.com/myenotshop/Crypto/tree/5bc7de21fed0f53447b8a1762493d97d63acbbf0/tools/enot-eval). Синтетика. Сверены сохранённые HTML, SVG и пары отчёта. Результаты на обеих версиях одинаковые.

| Вариант | Пар в данных | Видно в каждой форме | Высота SVG |
|---|---:|---:|---:|
| normal × demo | 3 | 0 | 857 |
| late-entry × gap-b | 1 условная | 1 с условием | 953 |
| unconfirmed × gap | 0 | 0 | 857 |
| held-b × demo | 1 | 1 | 857 |

В normal × demo условие complete исключает строку ещё при генерации. При ширине 1080 на четырёх изображениях рамка служебной строки заканчивается на 1082,5. Других выходов за поле или пересечений текста не обнаружено. Коды обеих квитанций присутствуют. Метод — Pillow, DejaVu Sans с учётом начертания и вложенных сдвигов, измерение при четырёхкратном размере. Это оценка рамок. Отдельный опыт Светочки по чернилам в Chromium не повторяла.
