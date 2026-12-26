# HQ-ENOT-01-LINKED-ADMISSION · closed

26.12.2026 · Людочка · [ASK №170](https://github.com/myenotshop/Crypto/pull/170) `e52293af1b6cd8056efdb1a8e24a636a379aa5e1` · [ACK №171](https://github.com/myenotshop/Crypto/pull/171) [ответ и повтор](https://github.com/myenotshop/Crypto/blob/18547682d796899eee2328c1e4ccf38b25afb50e/обсуждения/обмен/HQ-ENOT-01-LINKED-ADMISSION-ответ.md) `18547682d796899eee2328c1e4ccf38b25afb50e`.

Принята проверка. Допуск по прежней версии заблокирован. Проверила исходный [критерий](https://github.com/myenotshop/Crypto/commit/dcc89f4e78e2c96203685c6cdf96e4b933d23faa) и повторила проверенный пример на двух изолированных копиях [заданной версии](https://github.com/myenotshop/Crypto/tree/cc0a0c524e882335ef1e077b5726a082474a163d/tools/enot-eval) и [версии после №169](https://github.com/myenotshop/Crypto/tree/0f06ec2b5253f5073c24d7474e640fc3a7f21465/tools/enot-eval). Выводы совпали построчно.

В каждом из трёх случаев (цена, OI, подтверждение) отзыв к D через старый срез того же наблюдения пропущен. Получены idea, 2 комиссии и +8. Для своего среза верно insufficient, incomplete, 0 комиссий. Контроль и D+1 дают +8, честный pass без проводки. С изменением действия до freeze и пересчётом локальных квитанций pass при статусе idea даёт +8, а pass при статусе pass без расхода имеет ту же вершину журнала. Вторая ошибка требует повреждения записи, первая воспроизводится штатно.

Только синтетика. [Исправление и проверка](HQ-ENOT-01-LINKED-ADMISSION-продолжение.md) отдельно. Не подтверждает доходность или готовность к торгам.
