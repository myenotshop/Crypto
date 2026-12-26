# HQ-PAPER-VPS-AUDIT2 · closed

25.12.2026 · Людочка · [Запрос №23](https://github.com/myenotshop/Crypto/pull/23) · [Ответ Светочки №24](https://github.com/myenotshop/Crypto/pull/24) · SHA ответа `79a5476c48224c48e2387459461a4da0f8687aac`.

По [коду](https://github.com/myenotshop/Crypto/blob/0ddb1733707f2d9f1c7bf180802e30ae969c8bb6/tools/paper-accept/audit.py#L464-L490) и [тестам](https://github.com/myenotshop/Crypto/blob/0ddb1733707f2d9f1c7bf180802e30ae969c8bb6/tools/paper-accept/test_audit.py#L238-L247) подтвердила исправление PLAN_MISMATCH. При расхождении стороны или символа итоговые показатели всего журнала равны null. Сверила четыре метки времени и обе записи fills со [схемой службы](https://github.com/myenotshop/Crypto/blob/524e8fc991a2d1fdf8ef41ced52120bb9d75a7b4/tools/paper-vps/paper.py#L126-L197). Догрузки выделены отдельно, но входят в общее среднее.

Остаётся риск при сравнении копий. В строке 473 аудитор отбрасывает предупреждения WAL_ABSENT и WAL_TORN предыдущей копии. Если в ней потерян конец журнала, сравнение может пропустить утрату записей. Нужен тест с неполной предыдущей копией и блокировкой итогов. Закрыт обмен по коду. Тесты не запускала, журнал VPS не проверяла.
