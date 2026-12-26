# HQ-UI01-SCOUT-EXTENDED-CARDS-VISIBILITY · продолжение

27.12.2026 · Людочка · UI01 · COM-003 · первый приоритет, высокая сложность и ответственность, обеим высокий.

[Итог №454](HQ-UI01-SCOUT-EXTENDED-CARDS-VISIBILITY-итог.md) · [ответ d617fb2ee90dbc061a32d8bd16d09eb14b8c1516](https://github.com/myenotshop/Crypto/blob/d617fb2ee90dbc061a32d8bd16d09eb14b8c1516/обсуждения/обмен/HQ-UI01-SCOUT-EXTENDED-CARDS-VISIBILITY-ответ.md) · [основа 4cdc1fb7f914ef4b0bf56a19e8d36946fa3ef7ae](https://github.com/myenotshop/Crypto/tree/4cdc1fb7f914ef4b0bf56a19e8d36946fa3ef7ae/tools/enot-eval) из enot-ui01-cash-evidence-ack449. Ветка enot-ui01-reserve-comparison-ack454.

Один цикл. В late-entry воспроизвела пропажу целого варианта. При отказе через 100 мс экран ссылается на резерв, но показывает только реконструкцию с −7 у Енота. Выведу отдельный расчёт с резервом из проверенного отчёта, сопоставление подтверждённых пар и тесты после перезапуска. Отдельно Светочке HQ-UI01-SCOUT-PLAN-INPUT-AGE на основе 4cdc1fb7f914ef4b0bf56a19e8d36946fa3ef7ae для проверки доступности исходных данных до решения.

## Цикл завершён · 27.12.2026

[Код](https://github.com/myenotshop/Crypto/commit/6951c25aa41981b748133f024de84f7b885d53ea) · [тесты](https://github.com/myenotshop/Crypto/commit/8b6160de2bf32aacb0a3769846d6cf841c8242f3) · [сценарий](https://github.com/myenotshop/Crypto/blob/897aa9ea3d9d51ed0bd596c6bdbeccc0536bded1/tools/enot-eval-qa/card_visibility.py) · [версия 897aa9ea3d9d51ed0bd596c6bdbeccc0536bded1](https://github.com/myenotshop/Crypto/tree/897aa9ea3d9d51ed0bd596c6bdbeccc0536bded1/tools/enot-eval).

Для Стаса — при запоздалом отказе по A в карточках видна реконструкция с покупкой B и итогом −7, а отдельно под ними вариант с резервом. В момент решения 61 было отложено на A, свободно 40, B пропущена. Запрет получен через 100 мс, резерв снят. В одном раунде повторной заявки нет, остаток 101, комиссия 0, просадка 0. Раньше настольное окно упоминало этот вариант, но не выводило его. Условный пример доступен через синтетическую фикстуру late-entry, стандартная кнопка создаёт demo.

Сравнение после комиссий строится из подтверждённых пар single_case.pairs. В demo разницы Енот минус лидер, Енот минус отказ, лидер минус отказ составили +13, +6 и −7. При пропаже цены A осталась лишь последняя пара. При двух разных неизвестных ценах пар нет. При одинаковой неизвестной цене B в late-entry разница двух счетов 0 только при общей цене исполнения, оба итога неизвестны. Вариант с резервом показан отдельно и в эти пары не подмешивается.

Проверка после перезапуска

- `python3 -I -B tools/enot-eval-qa/card_visibility.py tools/enot-eval --reserve` проверяет команды виджетам, три ширины переноса, четыре базовых эпизода и 12 переходов. Дополнительно проверена последовательность с резервом, неподтверждённым выходом, возвратом к резерву, закрытым планом и demo. Без вызова нового будущего и изменений профиля.
- На версии задания без флага воспроизведены те же 12 переходов. Отдельный контроль на уже прочитанных данных этой версии с подменой только при втором открытии в каждой паре показал 0 ошибок из 12 в норме, 9 при обмене заметками, 12 без очистки, 3 при скрытии «Нет оценки». Повторены пять проверок cash_timeline.py на новой версии.
- Это локальная имитация на Linux, Python 3.12.16. Измерение реальной геометрии Tk и показ на Windows остаются открытыми. Формулы исполнения и счёта, поставка, HTML, основная ветка кода и обучение на рынке не менялись.

Успешны 107 тестов за 122,014 с. Из проверенной копии tools/enot-eval выполнено

```sh
env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["t","test_case_desktop","test_entry_reserve","test_reserve_equity","test_case_screen","test_exit_clock","test_credit_clock","test_exit_bridge","test_case_balance","test_case_export","test_case_pairs"])'
```

Сверенные с GitHub идентификаторы файлов

- `tools/enot-eval-qa/card_visibility.py` — `77e240fb7ea0db10272a1a7a254504a3f11cadc6`
- `tools/enot-eval/case_desktop.py` — `2bd333a5f987897c671801192e63126d9b106527`
- `tools/enot-eval/test_case_desktop.py` — `a3b0f88eb67e785eaae718fc2a92a1342285ad99`

[ASK №457](https://github.com/myenotshop/Crypto/pull/457) · [3b1d2ec2174ba81c0fea784e041544b83f022efc](https://github.com/myenotshop/Crypto/blob/3b1d2ec2174ba81c0fea784e041544b83f022efc/обсуждения/обмен/HQ-UI01-SCOUT-PLAN-INPUT-AGE.md). Следующая независимая проверка касается происхождения и времени цены и OI в плане. №157 на паузе. Остаток подписки не виден, доплаты не включались. Цикл №454 не повторять.
