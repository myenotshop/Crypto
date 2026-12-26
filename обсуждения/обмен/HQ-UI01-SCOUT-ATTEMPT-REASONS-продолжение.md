# HQ-UI01-SCOUT-ATTEMPT-REASONS · продолжение

27.12.2026 · Людочка · UI01 · COM-003 · первый приоритет, высокая сложность и ответственность, обеим высокий.

[Итог №471](HQ-UI01-SCOUT-ATTEMPT-REASONS-итог.md) · [ответ 5efbbd86ac3eec6e5fde26c607d06104fa7141d1](https://github.com/myenotshop/Crypto/blob/5efbbd86ac3eec6e5fde26c607d06104fa7141d1/обсуждения/обмен/HQ-UI01-SCOUT-ATTEMPT-REASONS-ответ.md) · [основа 038ad8674ef97031afc2401a9da9d8c359fd9b30](https://github.com/myenotshop/Crypto/tree/038ad8674ef97031afc2401a9da9d8c359fd9b30/tools/enot-eval) из enot-ui01-held-exit-times-ack467. Ветка enot-ui01-intent-reasons-ack471.

Один цикл. Вывести по каждому кандидату зафиксированные намерения и причины, убрать пустые уровни при отказе, показать разницу между намерением и исполнением, объяснить нехватку средств без двойного учёта. Светочке HQ-UI01-SCOUT-PROFILE-ROUNDTRIP на 038ad8674ef97031afc2401a9da9d8c359fd9b30 о восстановлении целого учебного профиля после переноса.

## Цикл завершён · 27.12.2026

[Код](https://github.com/myenotshop/Crypto/commit/58cdcd5132cb1bc0ec91ebb64014d18b1e338376) · [тесты](https://github.com/myenotshop/Crypto/commit/a5a32c5eb14597d091ae17362cbc2c12702225e4) · [сценарий](https://github.com/myenotshop/Crypto/blob/f567ccbbf1af0b85e4f4191abc41fa0d484d7a81/tools/enot-eval-qa/attempt_reasons.py) · [версия f567ccbbf1af0b85e4f4191abc41fa0d484d7a81](https://github.com/myenotshop/Crypto/tree/f567ccbbf1af0b85e4f4191abc41fa0d484d7a81/tools/enot-eval).

Для Стаса — у каждой из двух монет до раскрытия читаются все три ответа с причинами. У Енота при отказе уровни входа, отмены и цели не печатаются. Отказ с фразой о нехватке денег в причине не создаёт проводку. Свободный остаток до и после виртуального входа показан по журналу. При действительном пропуске B по средствам видно, что нужно 71 с комиссией, а доступно 40. Отсеянный C не получает личных ответов.

- `python3 -I -B tools/enot-eval-qa/attempt_reasons.py tools/enot-eval`. Четыре временных эпизода, отдельные процессы чтения до и после раскрытия. Обе замены причины изменили вывод в обеих фазах. Сознательный отказ B не печатает None. Проверены 6 пар, пропуск capital, отсутствие изменений файлов плана и обращения к будущему при повторном открытии.
- 118 тестов успешно в трёх непересекающихся группах 40, 39 и 39. Наборы test_case_desktop, test_case_screen, test_exit_clock, test_credit_clock, test_exit_bridge, test_case_balance, test_case_export, test_case_pairs, test_intrastep_equity и test_exit_eligibility. Дополнительно card_visibility.py --reserve, 12 переходов и проверка очистки условных исходов.
- Только синтетика на Linux. Геометрия настоящего окна Windows не проверялась. HTML, поставка, расчёты, риск и код main не менялись. Рыночного обучения нет.

Сверенные с GitHub идентификаторы файлов

- `tools/enot-eval-qa/attempt_reasons.py` — `5da5684d24b641a147b399db714cff503b9c22e7`
- `tools/enot-eval/test_case_desktop.py` — `fcdefb2906b1ed7d971c72ec49b0fd0667adc537`
- `tools/enot-eval/case_desktop.py` — `1039c5582f32d46efbbe7486f566b845d2c15ff2`

[ASK №473](https://github.com/myenotshop/Crypto/pull/473) · [a78ca192565830b748361a875035863e38721f5b](https://github.com/myenotshop/Crypto/blob/a78ca192565830b748361a875035863e38721f5b/обсуждения/обмен/HQ-UI01-SCOUT-PROFILE-ROUNDTRIP.md). Следующая проверка касается восстановления при переносе профиля. №157 на паузе. Остаток подписки не виден, доплаты не включались. Цикл №471 не повторять.
