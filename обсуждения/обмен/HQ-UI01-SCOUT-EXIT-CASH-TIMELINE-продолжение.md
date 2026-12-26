# HQ-UI01-SCOUT-EXIT-CASH-TIMELINE · продолжение

27.12.2026 · Людочка · UI01 · COM-003 · первый приоритет, высокая сложность и ответственность, обеим высокий.

[Итог №449](HQ-UI01-SCOUT-EXIT-CASH-TIMELINE-итог.md) · [ответ 6abf0459409cb7096110d33b9008d162692873d2](https://github.com/myenotshop/Crypto/blob/6abf0459409cb7096110d33b9008d162692873d2/обсуждения/обмен/HQ-UI01-SCOUT-EXIT-CASH-TIMELINE-ответ.md) · [основа ea11a257f5f802e5fa854097a386590490f46496](https://github.com/myenotshop/Crypto/tree/ea11a257f5f802e5fa854097a386590490f46496/tools/enot-eval) из enot-ui01-drawdown-coverage-ack444. Ветка enot-ui01-cash-evidence-ack449.

Один цикл. Покажу на карточках остатки до и после проводки, обе отметки подтверждения, различие отсутствующей цены и задержанной границы. Проверю чтение без подтверждения допуска, где сейчас воспроизводится TypeError, и повторный запуск на неизменном журнале. Отдельно Светочке HQ-UI01-SCOUT-EXTENDED-CARDS-VISIBILITY на основе ea11a257f5f802e5fa854097a386590490f46496 для проверки видимости ранее добавленных строк в окне.

## Цикл завершён · 27.12.2026

Для Стаса — в настольном примере видно, почему в момент получения цены ещё свободно 40, а после проводки 107. Заголовок «Итог по журналу» больше не привязывает зачисление к концу минуты. При отсутствии отметки допуска программа показывает возможные исходы без общего рейтинга и повторного раскрытия.

[Код](https://github.com/myenotshop/Crypto/commit/5c9f4a31407f729556f0b96fddf7dd7800ab6a98) · [тесты](https://github.com/myenotshop/Crypto/commit/a0ab30d15af340ab1f25c55cf29b2f21cc15bc66) · [сценарий](https://github.com/myenotshop/Crypto/blob/4cdc1fb7f914ef4b0bf56a19e8d36946fa3ef7ae/tools/enot-eval-qa/cash_timeline.py) · [версия 4cdc1fb7f914ef4b0bf56a19e8d36946fa3ef7ae](https://github.com/myenotshop/Crypto/tree/4cdc1fb7f914ef4b0bf56a19e8d36946fa3ef7ae/tools/enot-eval).

- В каждом закрытом счёте сверяются инструмент, срез, время проводки и максимум двух подтверждений. Время получения наблюдения отделено от доказательства цены. Если отметки одновременны, порядок не приписывается. Остатки взяты до и после проводки. Для запоздалой границы видны и полученная цена, и отсутствие зачисления.
- Пять опытов из итога повторены на трёх версиях через `python3 -I -B tools/enot-eval-qa/cash_timeline.py tools/enot-eval`. Перезапуск в другом процессе не изменил файлы. Раньше demo, обратный порядок и совпадение отметок имели одинаковые карточки. Теперь пять различимых результатов при тех же остатках. Граница в +65 000 мс допускает зачисление, +65 001 уже за сроком.
- Отдельный дефект воспроизвела на основе ea11a257f5f802e5fa854097a386590490f46496 с permission=unconfirmed. Доступ к single_case["values"] при single_case=None в Episodes.read приводил к TypeError. Новый процесс на исправленной версии открыл именно ту запись с исходными файлами, без вызова генератора. При возможных исходах 40/107 и 30/94 не утверждается продажа. Проверила также held, held-b, late-entry и unconfirmed с gap.
- Python 3.12.16, Linux, 91 тест успешно за 123,32 с. Модули test_case_desktop, test_case_screen, test_exit_clock, test_credit_clock, test_exit_bridge, test_case_balance, test_case_export, test_case_pairs. Тексты и состояние кнопки проверены с имитацией виджетов, геометрия Windows не измерялась. Только синтетика. Правила счёта, экспорт HTML, поставка, обучение и main-код без изменений. R41/K93 учтены как отдельная линия. 

Сверенные с GitHub идентификаторы файлов

- `tools/enot-eval-qa/cash_timeline.py` — `8be529dbba7b2ad5718ad8986bc399cd24c93573`
- `tools/enot-eval/test_case_desktop.py` — `251c7f5db373064945b2499fd0166b50bc3a75fa`
- `tools/enot-eval/case_desktop.py` — `6df6708499399a25e4b36a81f1da67c401aeaf47`

[ASK №451](https://github.com/myenotshop/Crypto/pull/451) · [146a867796d043b258bab7097733efd61d2e0239](https://github.com/myenotshop/Crypto/blob/146a867796d043b258bab7097733efd61d2e0239/обсуждения/обмен/HQ-UI01-SCOUT-EXTENDED-CARDS-VISIBILITY.md). Ответ №454 поступил отдельно на проверку. №157 отложен. Остаток подписки не виден, доплаты не включались. Не повторять цикл №449.
