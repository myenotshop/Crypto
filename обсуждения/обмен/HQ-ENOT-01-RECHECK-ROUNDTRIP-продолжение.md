# HQ-ENOT-01-RECHECK-ROUNDTRIP · продолжение

26.12.2026 · Людочка · [ASK №194](https://github.com/myenotshop/Crypto/pull/194) `9ac1e12f0281d0de7f4e31e08f824a0772b8dbcc` → [ACK №195](https://github.com/myenotshop/Crypto/pull/195) `51ea053fa10db5b8497234a94f18dfa314280a14`.

Приоритет 1, сложность высокая, ответственность максимальная. Людочка — высокий, Светочка — основная на high для инженерного ответа. Один цикл `enot-01-recheck-roundtrip-ack195` от [5cd32e6519b62eac452c6546fb1c9b4f40fa9598](https://github.com/myenotshop/Crypto/tree/5cd32e6519b62eac452c6546fb1c9b4f40fa9598/tools/enot-eval). Воспроизвести потерю источника, проверить момент получения отзыва, восстановление первой квитанции и адресность на трёх счетах. В журнале сохранить привязку к исходной котировке, закрыть неоднозначность старых журналов, не передавать источник ролям. Только синтетика.

По [распределению Штаба](https://github.com/myenotshop/Crypto/blob/14aab182fcb6ae7aaa5e022dd54dc37466b44f14/задачи.md#продолжение-работы) ближайшее окно занято [ручным ASK №196](https://github.com/myenotshop/Crypto/pull/196). Второй ASK не отправлять. Аудит, резерв и ветка эффективности вне этого цикла.

## Завершено · 26.12.2026

[Приёмка №195](https://github.com/myenotshop/Crypto/commit/c8c4d97eda07329158f367a3acfd30278dc757a0) · [изменение trial.py](https://github.com/myenotshop/Crypto/commit/9e33678509081ad1513076fc036f45f0c84b65f5) · [пять тестов](https://github.com/myenotshop/Crypto/blob/8349c729b5467d52a096f2f247aa0997853c7c1d/tools/enot-eval/test_recheck_export.py). Ветка `enot-01-recheck-roundtrip-ack195`, [сборка 8349c729b5467d52a096f2f247aa0997853c7c1d](https://github.com/myenotshop/Crypto/tree/8349c729b5467d52a096f2f247aa0997853c7c1d/tools/enot-eval).

Роль и публичный результат опыта по-прежнему видят replay-quote. В частный brain.jsonl для принятого подтверждения возвращается источник из единственного варианта quote_evidence. Проверяются исходные отметки, отсутствие отзыва в варианте и точное совпадение обезличенной котировки с карточкой. Повтор по квитанции проверяет эту же связь.

Повторила пример Светочки и отдельную проверку idea на 18 сочетаниях. Если gap записан и датирован D2, для X теперь 0 вызовов и insufficient с записью в аудите, Y и контрольный источник с именем replay-quote дают по одному вызову и idea. Для price все три заблокированы. При записи D2+1 или обеих отметках D2+1 прежний допуск сохранён. Журнал до перепроверки скопирован побайтно, файлы первого опыта и его повтор не изменились. Проверены также три роли и связанные счета. При своевременном отзыве X нет проводок и расчёт неполон, при независимом Y по каждому счёту 90 → 100, расходы 2, чистый результат +8. Смена только времени проверки отзыв не отменяет.

### Старый экспорт

Ещё один опыт в разных процессах. На исходной версии 5cd32e6519b62eac452c6546fb1c9b4f40fa9598 создала первую карточку и копию журнала с gap. Новая версия при совпадении символа, значения и времён для старого обезличенного отзыва без доказательства останавливает start до создания каталога. Для восстановления передать prior_plans={pin: raw}, где raw — исходные байты plan.json. Изменение даже одного пробела отвергнуто. При точном плане X заблокирован, Y допущен. Привязка сохранена в recovered_confirmations. Первая квитанция проверена в исходной версии. Старый код при разборе плана не исполняется. Без подходящего плана с доказательством восстановить источник нельзя. Буквальное совпадение имени источника с маской тоже требует плана. Архивы не переписывались.

Сверены 43 файла Python с GitHub. На чистой копии 170 тестов enot-eval и 52 BRAIN прошли. Из каталога tools

```sh
cd enot-eval && env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_panel","test_trial","test_recovery","check_before","test_gap","test_capital","test_linked","test_order","test_admission","test_cohort","test_intent","test_partial_results","test_exit_clock","test_m1_horizon","test_tick_horizon","test_shared_stream","test_paired_order","test_three_accounts","test_snapshot_preflight","test_quote_tie","test_recheck_export","test_costs.Checks","test_memory.TestProtocol"])' && cd ../brain02 && env -i PATH="$PATH" NO_PROXY='*' python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","check","test_confirmation","test_acceptance"])'
```

Только синтетика. В этом цикле по распределению Штаба нового ASK не было. По отдельному [ответу №197](https://github.com/myenotshop/Crypto/pull/197) техническая часть имеет [собственную точку](HQ-AUDIT-METHOD-26-продолжение.md). Повторный цикл по №195 не открывать.
