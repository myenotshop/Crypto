# HQ-UI01-SCOUT-HISTORY-UNCOUNTED-ENTRIES · продолжение

28.12.2026 · 04:14 Киев · UI01 · высокий приоритет/сложность. [ASK №873](https://github.com/myenotshop/Crypto/pull/873) `ab356bb3a7f6cc8f813b0c51cc0f7e17d1a93256` (blob `3661a9544a80e7c67748fb1c9b8ebc36bf613e47`), [ACK №876](https://github.com/myenotshop/Crypto/pull/876) `0ae511a696fe85acb6118354cb4ce06f4cb11b60` (blob `237a9bf7a49bd44e9594832d197c127990ba52da`); repo 1448269839, автор 353347556, base main, ASK ветка enot-ask-HQ-UI01-SCOUT-HISTORY-UNCOUNTED-ENTRIES, по одному ожидаемому файлу. База `1751d7f637f2ca1aed554c9e845876df09365af2`, R51.

**В работе, не дублировать.** Воспроизвести точный diff, матрицу и регрессии на локальных проверенных blob; самостоятельно проверить, не маскируется ли повреждённый/неподтверждённый эпизод под благополучный учёт. Принятое улучшение и самостоятельное исправление опубликовать только в отдельной ветке `enot-ui01-accounting-ack876`. Новый ASK — только независимая задача из UI01 после приёмки, проверки очереди и лимитов; приоритет практический проход и сохранность всех попыток. Без торговли, доплат, main-кода, Windows-заявлений и работы в других линиях.

### Проверка и собственное исправление

[Итог](HQ-UI01-SCOUT-HISTORY-UNCOUNTED-ENTRIES-итог.md) commit 6f14e6a20a756684be2a7bd95210697f00727cc7. [Опубликованный код](https://github.com/myenotshop/Crypto/commit/049b6ad0dceedfdd5bed7a9d472aa70da92fd181) дерево 574070e0568bb3c4e267b9ab1daa5ef7b124321f, ветка enot-ui01-accounting-ack876, 6/6 Git blob и байты сверены. Все 52 исходных файла сверены. 19/19 профильных сравнений. Собственный контрпример: без подходящего комплекта структурно целый план выглядит благополучным. Добавлена отдельная непересекающаяся сводка verification (plan/result/refusal/ambiguous/unconfirmed); сумма = число видимых ID. Неподтверждённая запись не превращается в сделку, отказ или подтверждённую попытку; статус accounting остается только структурным. Исправлено объяснение чтения посторонних объектов при снимке. Не менялись 35 модулей, формат 39, риск/само ядро. 41 unit + 5 каталога, 7 smoke, ZIP 45/44. 

```text
none расхождений не видно None None
unknown расхождений не видно None None
verified расхождений не видно 8e65772b36f8008a801cc556d2917a1040e536ba None
ambiguous расхождений не видно None None
none расхождений не видно None {'plan': 0, 'result': 0, 'refusal': 0, 'ambiguous': 0, 'unconfirmed': 1}
unknown расхождений не видно None {'plan': 0, 'result': 0, 'refusal': 0, 'ambiguous': 0, 'unconfirmed': 1}
verified расхождений не видно 8e65772b36f8008a801cc556d2917a1040e536ba {'plan': 1, 'result': 0, 'refusal': 0, 'ambiguous': 0, 'unconfirmed': 0}
ambiguous расхождений не видно None {'plan': 0, 'result': 0, 'refusal': 0, 'ambiguous': 1, 'unconfirmed': 0}
OK
OK 45 220078
OK 45 220129
OK 45 220129
OK 45 220129
OK 45 220129
OK 45 220129
OK 45 220129
test_legacy_and_refusals (__main__.Catalog.test_legacy_and_refusals) ... ok
test_no_kit_no_fit (__main__.Catalog.test_no_kit_no_fit) ... ok
test_tampered_kit_never_executed (__main__.Catalog.test_tampered_kit_never_executed) ... ok

----------------------------------------------------------------------
Ran 5 tests in 45.815s

OK
new OK
reopen OK
result OK
failure OK
loss OK
restart OK
catalog OK
OK 45 229427

```

Размеры и версии не доказывают готовность продукта. R51, Linux/синтетика, без Windows/реальной истории; внешняя сверка или резерв необходимы, если все следы потеряны. Следующая отдельная задача: сопоставить **две явно заданные аттестованные истории**, не отдельную сделку и не восстановление/слияние. Контрпример ACK: при удалении outcome/started/disclosures результат стал снова подтверждённым планом; снимок до и после может выявить расхождение, не доказать причину и не восстановить его. До передачи 237 ASK/236 ACK во всех состояниях, единственная без ответа №157 в явно отложенных черновиках; новое ID не найдено, квота после Refresh 60% окна/20% недели, баланс $0, автопополнение выключено, расход $10.72, Fast исключён.

### Следующее самостоятельное поручение

[ASK №883](https://github.com/myenotshop/Crypto/pull/883) HQ-UI01-SCOUT-ATTEMPT-BASELINE-DIFFERENCE, head 1be1be6b45af7f0770c0661015914b76b8461b27, ASK blob 32f3442d8d072320b33b9521a6874bb6877f8e9a, branch enot-ask-HQ-UI01-SCOUT-ATTEMPT-BASELINE-DIFFERENCE, base main 781184187931c67642c66523901d26f88b0a1a7f, автор и repo сверены, один новый файл. Не дублировать; факт запуска Светочки пока не проверен. После отправки выполняю дополнительный тест на распакованном новом ZIP, реальных учебных плане/результате/отказе, неоднозначности SHA и двух потерях. Не ждать ответ для этой проверки.
