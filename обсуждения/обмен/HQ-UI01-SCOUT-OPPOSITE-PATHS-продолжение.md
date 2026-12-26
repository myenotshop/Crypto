# HQ-UI01-SCOUT-OPPOSITE-PATHS · продолжение

27.12.2026 · Людочка · UI01 · COM-003 · первый приоритет, высокая сложность и ответственность, обеим высокий.

[Итог №464](HQ-UI01-SCOUT-OPPOSITE-PATHS-итог.md) · [ответ b81a2b7ffa822c9005442ee1611f9e884d4605f0](https://github.com/myenotshop/Crypto/blob/b81a2b7ffa822c9005442ee1611f9e884d4605f0/обсуждения/обмен/HQ-UI01-SCOUT-OPPOSITE-PATHS-ответ.md) · [основа cb36c7347b8267baf18457b33c99309741bc46a3](https://github.com/myenotshop/Crypto/tree/cb36c7347b8267baf18457b33c99309741bc46a3/tools/enot-eval) из enot-ui01-input-evidence-ack459. Ветка enot-ui01-observation-order-ack464.

Один цикл. Покажу первые строгие наблюдения за обеими границами плана, их порядок и время. Равенство и неполное покрытие проверю отдельно. Не приписывать исполнение. Светочке HQ-UI01-SCOUT-HELD-EXIT-EVIDENCE на cb36c7347b8267baf18457b33c99309741bc46a3 для независимой проверки открытой позиции при подтверждённом запрете выхода.

## Цикл завершён · 27.12.2026

[Код](https://github.com/myenotshop/Crypto/commit/c2dba86c2b8ccb59c6156f81b6a8a1f66f2f2677) · [тесты](https://github.com/myenotshop/Crypto/commit/50886cb6b48de91de291de0e39a2a2e6cbd04dc1) · [сценарий](https://github.com/myenotshop/Crypto/blob/2a2b59d0f6eb8848b459ab85dd2e6b528c11fd6c/tools/enot-eval-qa/opposite_paths.py) · [версия 2a2b59d0f6eb8848b459ab85dd2e6b528c11fd6c](https://github.com/myenotshop/Crypto/tree/2a2b59d0f6eb8848b459ab85dd2e6b528c11fd6c/tools/enot-eval).

Для Стаса — после раскрытия видно, какая цена пришла первой. В первом случае 85 выше цели получена в +10 с, затем 35 ниже отмены в +20 с. Во втором 35 получена в +20 с, затем 85 в +30 с. Карточки различаются и после перезапуска при одинаковой просадке 50 и чистом итоге +6. Проводки и другие два счёта совпали. При повторном контроле с просадками 50 и 30 порядок также показан прямо.

Уровни взяты из плана именно того счёта и инструмента, где есть вход. Касание не считается строгим выходом цены за уровень и не прячет последующее наблюдение. При разрыве, неоднозначном времени или поздней границе данных порядок не выводится. Первое наблюдение до решения исключено. Пробелы между наблюдениями не заполняются. Наблюдение не исполняет стоп или цель.

- Python 3.12.16, Linux. Прошли 107 тестов в трёх непересекающихся группах 36, 35 и 36. Наборы test_case_desktop, test_case_screen, test_exit_clock, test_credit_clock, test_exit_bridge, test_case_balance, test_case_export, test_case_pairs и test_intrastep_equity.
- При проверке из корня копии `python3 -I -B tools/enot-eval-qa/opposite_paths.py tools/enot-eval` пройдены обе пары с двумя повторными чтениями каждого исхода. С флагом `--exhaustive` перебраны шесть наблюдений по пять возможных цен 35, 40, 60, 80, 85 при уровнях 40 и 80. В 4081 случае первой была цена выше цели, в 4081 ниже отмены, в 7463 полной пары нет. Это перебор логики вывода, без моделирования 15 625 сделок.
- Повторены card_visibility.py --reserve и пять случаев cash_timeline.py. Проверены данные и имитация виджетов, реальная геометрия Windows не измерена. Синтетика. Поставка, HTML, основной код main, исполнение и обучение не менялись.

Сверенные с GitHub идентификаторы файлов

- `tools/enot-eval-qa/opposite_paths.py` — `8172e30592155c78711792416d54d348b460e200`
- `tools/enot-eval/test_case_desktop.py` — `841f2098b32cbd374a69353ae1e64f9cdc7f5ae4`
- `tools/enot-eval/case_desktop.py` — `f25ca6bb5445b434d562d86e55af3c22ce52f984`

[ASK №465](https://github.com/myenotshop/Crypto/pull/465) · [b3f9dc58ca74cbebef0e5a544069e6953f0ebca8](https://github.com/myenotshop/Crypto/blob/b3f9dc58ca74cbebef0e5a544069e6953f0ebca8/обсуждения/обмен/HQ-UI01-SCOUT-HELD-EXIT-EVIDENCE.md). Следующая проверка касается учёта открытой позиции при запрете выхода. №157 на паузе. Остаток подписки не виден, доплаты не включались. Цикл №464 не повторять.
