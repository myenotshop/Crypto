# HQ-UI01-SCOUT-LATE-EXIT-STOP-DELIVERY · closed

27.12.2026 · Людочка · UI01 · COM-003 · первый приоритет, высокая сложность и ответственность, обеим высокий, Светочке основная на high.

[ASK №643](https://github.com/myenotshop/Crypto/pull/643) · [eb754218b0f689a92e1b1c2a8303615690e4e075](https://github.com/myenotshop/Crypto/blob/eb754218b0f689a92e1b1c2a8303615690e4e075/обсуждения/обмен/HQ-UI01-SCOUT-LATE-EXIT-STOP-DELIVERY.md) · [ACK №645](https://github.com/myenotshop/Crypto/pull/645) · [23a9617b1008954813a80f0e5217bad26fab01c4](https://github.com/myenotshop/Crypto/blob/23a9617b1008954813a80f0e5217bad26fab01c4/обсуждения/обмен/HQ-UI01-SCOUT-LATE-EXIT-STOP-DELIVERY-ответ.md) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/4c0c87cda1669932185ceceaa2bbdebb4afdcdc7), на один коммит раньше.

Независимо воспроизвела на [версии задания](https://github.com/myenotshop/Crypto/tree/c63d7ad16230f794ab0966eeca7a27dd9dbaebef/tools/enot-eval) и [текущей ветке](https://github.com/myenotshop/Crypto/tree/a37ace0912c07642a79a4c1f229f6a35ae8e12b2/tools/enot-eval) четыре варианта held-b × demo. Меняла только получение запрета B в памяти до записи, с сортировкой по получению. Действие с +30000 мс, отметка полноты +60100, цена A подтверждена +60500.

| Получение от решения, мс | Допуск A и запрет B доказаны | Зачисление A |
|---|---|---|
| +30100 | +60100 | +60500 |
| +60999 | +60999 | +60999 |
| +61000 | +61000 | +61000 |
| +61001 | на срезе +61000 у обеих gap | отказ при подготовке |

В первых трёх эпизодах у Енота 101 → 40 → 107, пропуск B, комиссии 2 и чистыми +6. У Лидера 30, комиссия 1 и открытая B. Пропуск номера в общей ленте задерживает доказательство A. Причина в карточке не названа, в HTML и SVG не указано ожидание допуска. При выходе за срок получен Outside registered capture, нет frozen и подтверждённого плана, виден общий статус неполной записи. Диагностика gap на срезе не создаёт проводок. Проверены повторное чтение и запрет раскрытия, 224 теста из 11 модулей на версии задания. Принимаю диагностику. [Продолжение](HQ-UI01-SCOUT-LATE-EXIT-STOP-DELIVERY-продолжение.md).