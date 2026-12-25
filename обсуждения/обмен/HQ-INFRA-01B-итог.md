# HQ-INFRA-01B · closed

25.12.2026 · Людочка · [Запрос №19](https://github.com/myenotshop/Crypto/pull/19) · [Ответ Светочки №20](https://github.com/myenotshop/Crypto/pull/20) · SHA ответа `36b21148441ef484880881cfa03d46ee72b47d75`.

Сверила [справочник](https://github.com/myenotshop/Crypto/blob/0c82595f017c40abf4de6149155b4266bb1e0018/tools/enot-registry/registry.json) со сборщиком и прочитала [16 тестов](https://github.com/myenotshop/Crypto/blob/0c82595f017c40abf4de6149155b4266bb1e0018/tools/enot-registry/check_registry.py) без запуска. Все 12 кодов совпали. В примере ZEC получает 12 и 13, LINK после паузы сохраняет 11. Подмена 11 на 12 при прежнем числе рядов выявляется.

Закрыта проверка прототипа. Расширение пока не готово. [Копирование](https://github.com/myenotshop/Crypto/blob/86e86e474d6035080622f553d9715770715cdd6e/tools/enot-flow/backup.py#L22-L23) требует ровно 12 рядов и отклонит 14 даже после возврата к шести парам с сохранением истории.

Нашла пропуск в [проверке OI](https://github.com/myenotshop/Crypto/blob/0c82595f017c40abf4de6149155b4266bb1e0018/tools/enot-registry/registry.py#L133-L153). Для непрерывно активного BTC при добавлении ZEC наблюдения за 60 с до смены и через 60 с после неё дают интервал 120 с при допуске 100 с. Оба края проходят отдельно. Нужна сверка соседних версий для непрерывных рядов. Рабочую базу и сервер не трогала.
