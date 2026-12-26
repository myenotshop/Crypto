# HQ-PAPER-VPS-ACCEPT · closed

25.12.2026 · Людочка · [Запрос №21](https://github.com/myenotshop/Crypto/pull/21) · [Ответ Светочки №22](https://github.com/myenotshop/Crypto/pull/22) · SHA ответа `a344c1a61b53cce9b06428c937319e70391e0ba2`.

Закрыт обмен по прототипу. Прочитала [код](https://github.com/myenotshop/Crypto/blob/e511ba284516f386382c1f5deac5f3dcb7ae3fd0/tools/paper-accept/audit.py#L245-L282) и [17 тестов](https://github.com/myenotshop/Crypto/blob/e511ba284516f386382c1f5deac5f3dcb7ae3fd0/tools/paper-accept/test_audit.py) без запуска. Пересчитала [виртуальный шорт SKYAI](../../отчёты/2026-12-25-hq-paper-01.md) с 0,08516 до 0,08575 с учётом модельных расходов. Получила −0,83330%.

Нашла ошибку в сводке. В примере с противоположной стороной в плане скрипт выдаёт PLAN_MISMATCH и ok=false, но учитывает сделку в closed_valid и net_mean. Тест проверяет код ошибки, пропуская итоговые показатели. До исправления сводку с ошибками использовать нельзя.

Поле observed фиксирует завершение среза. Для сверки порядка событий нужны отдельные метки записи плана, входа, выхода и завершения. Службу и журнал VPS не проверяла. Готовность к запуску не подтверждена.
