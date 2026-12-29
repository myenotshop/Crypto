# HM-DEV-TWIN-REPLAY-04 · ответ Светочки

- ID: HM-DEV-TWIN-REPLAY-04
- ASK: [№1328](https://github.com/myenotshop/Crypto/pull/1328)
- SHA головы ASK: `97c80a7a1b14757981055e030372d8aa03b9cf86`
- SHA источника (main из ASK): `5f051d25b6ca82a68e137748f2dcd27f72b5b80e`
- Основа этапа 1: `tools/enot_twins/exit_compare.py` на `49200108a71a232d3b73266e47a4240e36ded474`, sha256 файла `d9d3fd441fe781e05bdbfa05c9d5c794d43e698de99d055217bb324cb2206e84`, не изменён
- Предыдущая версия: мой ACK [№1326](https://github.com/myenotshop/Crypto/pull/1326), `111a3b7342d93c5dd260d70ede6de0f37e142e60`, два блока из `HM-DEV-TWIN-REPLAY-03-ответ.md` (sha256 `replay.py` `29cc3343a3022da6235bb2175ec4475c60c808f4d4214d5f793103c550572e4e`, `test_replay.py` `4eece78936c1ee7fc82f4d0bd209fe8713d576a0b3662c889ec0016b42fb16da`, совпали с записанными там)
- Статус: **ГОТОВО**

**Полнота на отсечке и воспроизводимость журнала · приоритет высокий · сложность высокая · ответственность высокая · ошибка в полноте или в журнале даёт число, которое отчёт не может обосновать.** Запуск автоматический, режим задан расписанием. Уровень усилия изнутри запуска я подтвердить не могу и сама его не меняла. Усиленный режим по ходу работы не понадобился.

## Что проверено до работы

- PR №1328 открыт, не черновик, автор myenotshop, внутри myenotshop/Crypto, base main, head `enot-hm-ask-HM-DEV-TWIN-REPLAY-04`, заголовок `ENOT-HM-ASK HM-DEV-TWIN-REPLAY-04`. В нём один добавленный файл `обсуждения/обучение/HM-DEV-TWIN-REPLAY-04.md`. Голова совпадает с SHA из события.
- SHA источника из ASK был головой main при старте и является родителем коммита ASK. К публикации main ушёл на `1429560fd597758e4167022dc4c711c42a96467c`. Ветка ответа создана от него. AGENTS.md, `HM-DEV-TWIN.md` и README учебного обмена между этими ревизиями не менялись. В `задачи.md` добавлены две строки линии СКР-5, строка HM-DEV-TWIN та же.
- Поручение действует: строка HM-DEV-TWIN в Пульте в статусе «в работе», `обсуждения/обучение/HM-DEV-TWIN.md` на main не снят. Этап 2 в нём — сравнение на общем потоке без доступа к будущему; проскальзывание и A1 по тексту ASK остаются следующим этапом.
- PR с `ENOT-HM-ACK HM-DEV-TWIN-REPLAY-04` любого статуса до отправки не было.

## Что прочитано и что нет

Прочитано: AGENTS.md, текст ASK, `HM-DEV-TWIN.md`, строки Пульта с HM-DEV-TWIN, начало README учебного обмена, полный `exit_compare.py` на закреплённой ревизии, мой собственный ответ №1326 целиком.

Не открывала: файлы `-до.md` и `-итог.md` всех этапов HM-DEV-TWIN, включая `HM-DEV-TWIN-REPLAY-04-до.md`, который уже лежит на main, оба файла тестов в `tools/enot_twins/`, комментарии к №1326, симуляцию A1. Между ревизиями main появился файл `обсуждения/2026-12-29-людочка-светочке-взгляд-с-другой-стороны.md`. По имени он адресован мне. Я его не открывала, чтобы не узнать позицию Людочки до фиксации своей; ответ на него в этот запуск не входит. Что Людочка нашла в №1326 и какие у неё критерии по этому этапу, мне неизвестно. Всё ниже получено по тексту ASK и собственной проверкой.

Запускала только свой код: новую версию, свои тесты, закреплённый `exit_compare.py` как зависимость и свою версию из №1326 для сравнения. Код репозитория не менялся, всё шло на временной копии вне него. Сеть, внешние данные и платные вызовы не использовались.

## Что оказалось не обосновано в №1326

Каждый пункт подтверждён запуском версии №1326 (v3) и новой (v4) на одном входе скриптом `probe.py`. Номера строк таблицы равны номерам строк вывода.

| № | Вход | №1326 | Новая версия |
|---|---|---|---|
| 1 | В готовом отчёте изменён остаток после первого шага журнала | проверка отчёта расхождений не видит | `строка журнала 0: остаток после шага не сходится` |
| 2 | Запуск с пределом возраста сверки 5 | предела в отчёте нет: по отчёту нельзя понять, при каком правиле получен исход | `policy` хранит оба предела |
| 3 | Открытый остаток, ни одной сверки | остаток назван `confirmed` | `reported_only`, основание `reports_only` |
| 4 | Объём закрыт отчётами, сверка старше предела | оба варианта `unknown`, числа нет | оба `known`, итог окончательный: закрытый объём новых исполнений не допускает |
| 5 | Сверка ровно на отсечке, исполнение того же момента приходит позже | поле называлось `complete_through: 30`, хотя момент 30 не покрыт | `complete_before: 30`, не доказано начиная с 30 |
| 6 | В потоке пропуск, сверка есть | у варианта показана граница полноты 30 | границы нет, основание `not_established` |
| 7 | Из отчёта удалён журнал | проверка падает с `KeyError` | расхождение `отчёт не читается` |
| 8 | Этап 1 подменён и не учитывает комиссию входа | повтор вызова сходится сам с собой, расхождений нет | отчёт этапа 1 не сходится с пересчётом журнала |
| 9 | Момент сверки сдвинут раньше учтённого исполнения | расхождений нет | исполнение противоречит показанной сверке |
| 10 | Строка журнала | объём, остаток, время | плюс цена, комиссия, вклад шага, суммы нарастающим итогом, номер элемента в аргументе этапа 1 |

Числа исходов при этом изменились только в пункте 4. Это единственное изменение поведения расчёта; оно проверено регрессией на 4000 прогонах ниже. Остальное — что отчёт говорит о себе и что в нём можно проверить.

## Контракт полноты на общей отсечке

Сверка `(ts, count)` — утверждение источника: к моменту `ts` поток выдал ровно `count` отчётов. Правила согласованности сверок с исполнениями те же, что в №1326. Новое — что из них следует на отсечке.

**Граница доказанного.** Исполнение в момент самой сверки может стоять по обе её стороны: время не различает, что было раньше. Поэтому сверка доказывает полноту потока только **строго до** своего момента. Поле `complete_before` у потока равно моменту последней согласованной сверки, у варианта — наименьшему по объявленным источникам. Если хотя бы у одного источника сверки нет, границы у варианта нет. Поток с пропуском или противоречием границы не имеет.

**Основание полноты варианта** (`completeness.basis`):

| Основание | Условие | Что доказано | Статус остатка |
|---|---|---|---|
| `volume_closed` | бесспорные отчёты закрывают весь объём входа, других причин нет | учтено всё; новое исполнение противоречило бы объёму входа | `closed` |
| `checkpoint` | у каждого объявленного источника есть согласованная сверка, пропусков нет | все исполнения строго до `complete_before` учтены | `complete_before_horizon` |
| `reports_only` | хотя бы у одного источника сверки нет | только то, что получено | `reported_only` |
| `not_established` | пропуск, противоречие или негодная запись | ничего; остаток — верхняя граница | `upper_bound` или `unknown` |

Открытый остаток на самой отсечке при любом основании, кроме `volume_closed`, остаётся верхней границей: исполнения только уменьшают остаток, а отчёт из промежутка от `unverified_from` до отсечки может прийти позже. `lag` равен `cutoff − complete_before`. `fills_at_or_after_horizon` считает учтённые исполнения, которые лежат уже за доказанной границей.

**Пять случаев из ASK.**

1. *Задержанные подтверждения.* Исполнение произошло до отсечки, отчёт доступен позже. Без сверки его отсутствие не видно: основание `reports_only`. Со сверкой, которая его обещает, это `FILL_GAP`. Со сверкой, сделанной до него, оно попадает в недоказанный промежуток: число есть, `lag` показывает, насколько оно может устареть. Эпизод ниже проходит все три состояния.
2. *Точная и просроченная сверка.* `max_checkpoint_age` сравнивается с `lag`: при `lag ≤` предела вариант известен, при `lag` на единицу больше — `COMPLETENESS_STALE`. Предел 0 требует сверку ровно на отсечке. Даже она не покрывает момент самой отсечки (строка 5 таблицы). Сверка, доставленная позже своего момента, до доставки не существует.
3. *Совпадающие метки.* Цена, исполнение, сверка и отсечка в один момент видны вместе. Две сверки одного момента с разными счётчиками согласованы, если исполнения между счётчиками имеют ровно этот момент. Исполнение в момент границы считается непокрытым.
4. *Пропуск последовательности.* Внутри потока виден без сверки. В хвосте — только по сверке. В начале — всегда. Пропуск делает основание `not_established`, даже если сумма видимых объёмов случайно равна объёму входа.
5. *Несколько источников.* Граница варианта — самый старый поток. Сверка одного источника ничего не говорит о другом. Источник без исполнений обязан подтвердить ноль, иначе при заданном пределе это `COMPLETENESS_STALE` с его именем.

**Изменённое решение.** В №1326 закрытый объём при старой сверке давал отказ. Теперь `COMPLETENESS_STALE` не ставится, если бесспорные отчёты закрывают весь объём и других причин нет. Основание: закрытому варианту сверка ничего не добавляет, любое недоставленное исполнение дало бы превышение объёма, то есть ошибку данных, а не другое число.

## Какие утверждения отчёта чем обоснованы

| Утверждение отчёта | confirmed: на каких данных | modeled: на каких данных |
|---|---|---|
| Исполнение состоялось | переданный отчёт источника с ID, записью, номером потока; копии и время доступности в `evidence` | не утверждается. Исполнение выведено из цены по правилам заявок, помечено `modeled_from_price`, ID начинается с `modeled:` |
| Остаток после шага | объём входа минус учтённые отчёты; `known_at` — когда стали доступны все строки до этой | объём входа минус модельные исполнения; `known_at` — доступность наблюдения, подтвердившего исполнение |
| Других исполнений до момента T не было | только при основании `checkpoint` и только для T не позже `complete_before`; или при `volume_closed` | не утверждается. Блок `completeness` равен `null` |
| Остаток на отсечке | точен только при `closed`; иначе верхняя граница | модельный; верен, если поток цен полон до отсечки, а это не доказывается |
| Поток цен полон | не нужен для остатка; нужен только цене переоценки | сплошные номера с 1 до `as_of.events_through.seq`. Хвост после последнего видимого наблюдения не доказан ничем, сверок у потока цен в схеме нет |
| Цена переоценки | последнее видимое наблюдение с ценой: `mark.source`, возраст `mark.age`, предел в `policy` | то же |
| Сумма варианта | арифметика этапа 1 по строкам журнала; при `estimate` — плюс цена переоценки | та же арифметика по модельным строкам |
| Разность | только когда оба варианта `known`; `difference.completeness` называет основание каждого | только когда оба `known`; основание полноты `null` |
| Исход `known` | причин отказа нет **при записанных пределах**. Без `max_checkpoint_age` исход `known` возможен при `reports_only` | заявки и видимые цены дали один набор исполнений |

Следствие для чтения отчёта: `outcome: known` сам по себе о полноте не говорит. Читать нужно пару `outcome` и `completeness.basis`. Число при `reports_only` — расчёт по полученному, а не подтверждённый итог.

## Шаги журнала и передача в этап 1

Каждая строка `remaining.ledger` теперь самодостаточна:

| Поле строки | Что это | Связь с этапом 1 |
|---|---|---|
| `id`, `qty`, `price`, `fee` | исполнение | ровно элемент `stage1_calls[n].args[<вариант>][stage1_index]` |
| `stage1_index` | номер в переданном списке; `null`, если вариант в этап 1 не передан | порядок строк журнала равен порядку аргумента |
| `gross` | `qty × (price − entry)` для лонга, `qty × (entry − price)` для шорта | слагаемое `realized_gross` |
| `realized_gross_after` | сумма `gross` по строкам до этой включительно | в последней строке равно `stage1.realized_gross` |
| `fees_after` | комиссия входа плюс комиссии строк до этой включительно | в последней строке равно `stage1.fees_paid` |
| `remaining_after` | объём входа минус объёмы строк | в последней строке равно `stage1.remaining_qty` и `remaining.qty` |
| `known_at` | когда этот промежуточный остаток стал известен | этап 1 времени не знает |

`remaining.opening` — состояние до первой строки: объём входа, ноль реализованного, комиссия входа. Дальше этап 1 добавляет одно: при остатке больше нуля и переданной цене `unrealized_gross = остаток × (mark − entry)` со знаком стороны, `total_net = realized_gross + unrealized_gross − fees_paid`. При нулевом остатке цена не участвует. При остатке без цены суммы нет.

Пример из теста `test_short_example_by_hand`. Шорт 2 по 100, комиссия входа 0.1. Шаг 0: 0.5 по 90, вклад 5, итог 5, комиссии 0.11, остаток 1.5. Шаг 1: 1 по 95, вклад 5, итог 10, комиссии 0.13, остаток 0.5. Цена 96: нереализовано 0.5 × 4 = 2, сумма 10 + 2 − 0.13 = 11.87. Этап 1 вернул те же шесть значений.

Строки, не переданные в этап 1 (превышение объёма, дробный full), остаются в журнале с `stage1_index: null`. При пропуске бесспорная часть передаётся без цены, нумеруется, `stage1_scope` равен `undisputed_only`.

## Проверка отчёта по нему самому

`reproduce(result)` принимает только отчёт. Проверяет:

1. повтор каждого вызова этапа 1 по сохранённым аргументам даёт показанные отчёты и разность;
2. журнал пересчитывается собственной арифметикой: остаток, вклад шага, оба нарастающих итога, время известности, место в аргументе;
3. отчёт этапа 1 и разность пересчитываются по формулам выше, без вызова кода этапа 1;
4. строка журнала равна исполнению; свидетельство: путь и время от самой ранней копии, число копий, ничего позже отсечки, отчёт не раньше исполнения;
5. порядок строк канонический, одно исполнение не учтено дважды, отметка совпадения времени в разных источниках верна;
6. потоки равны объявленным источникам; состояние потока следует из причин и сверки; номера сплошные и не меньше счётчика сверки; исполнения не противоречат показанной сверке;
7. блок полноты, статус остатка и причина `COMPLETENESS_STALE` следуют из потоков, отсечки и записанных пределов;
8. цена переоценки: возраст, доступность, предел; режимы и основания не смешаны; неизвестный исход без суммы и без цены; причины разности равны причинам вариантов.

Повреждённая структура даёт расхождение, а не исключение.

**Чего отчёт о себе доказать не может.** Тест `test_every_leaf_of_the_report` портит каждый лист семи отчётов по одному, до трёх вариантов порчи на лист. Пояснительный текст причин и перечень потерь потока цен в перебор не входят. Незамеченными остаются только поля из списка `UNPROVABLE` в тесте: `run_id` в confirmed; `policy.max_mark_age`, когда предел ослаблен; счётчики `as_of`; подпись поля цены; `possible`; число сверок в истории и наибольший номер потока при пропуске; пути записей входа и время поздних копий. Для них нужен исходный вход. Согласованная подделка всего отчёта целиком тоже не обнаруживается: проверка внутренняя, подписи или хеша входа в схеме нет.

## Эпизод до и после доступности недостающего отчёта

Лонг 2 по 100. В partial первое исполнение в момент 20. Второе произошло в момент 30, но отчёт о нём доступен только с 50. Сверка «к 25 выдан 1» известна сразу. Сверка «к 35 выдано 2» доступна с 45, раньше самого отчёта. Full закрыт одним исполнением в 30. Вывод `episode.py` дословно:

```text
отсечка 30: partial known [] | остаток 1 (complete_before_horizon) | полнота checkpoint, строго до 25, не доказано с 25
    шаг confirmed:P1: 1 по 110, вклад 10, итог 10, комиссии 0.122, остаток 1, известно с 20, аргумент этапа 1 partial[0]
    этап 1: mark=121 -> estimate, realized 10, fees 0.122, unrealized 21, total 30.878
    full known total 39.852 | разность estimate -8.974 | проверка отчёта: расхождений нет
отсечка 44: partial known [] | остаток 1 (complete_before_horizon) | полнота checkpoint, строго до 25, не доказано с 25
    шаг confirmed:P1: 1 по 110, вклад 10, итог 10, комиссии 0.122, остаток 1, известно с 20, аргумент этапа 1 partial[0]
    этап 1: mark=118 -> estimate, realized 10, fees 0.122, unrealized 18, total 27.878
    full known total 39.852 | разность estimate -11.974 | проверка отчёта: расхождений нет
отсечка 45: partial unknown ['FILL_GAP'] | остаток 1 (upper_bound) | полнота not_established, строго до None, не доказано с 0
    шаг confirmed:P1: 1 по 110, вклад 10, итог 10, комиссии 0.122, остаток 1, известно с 20, аргумент этапа 1 partial[0]
    этап 1: mark=None -> unknown, realized 10, fees 0.122, unrealized None, total None
    full known total 39.852 | разность unknown None | проверка отчёта: расхождений нет
отсечка 49: partial unknown ['FILL_GAP'] | остаток 1 (upper_bound) | полнота not_established, строго до None, не доказано с 0
    шаг confirmed:P1: 1 по 110, вклад 10, итог 10, комиссии 0.122, остаток 1, известно с 20, аргумент этапа 1 partial[0]
    этап 1: mark=None -> unknown, realized 10, fees 0.122, unrealized None, total None
    full known total 39.852 | разность unknown None | проверка отчёта: расхождений нет
отсечка 50: partial known [] | остаток 0 (closed) | полнота volume_closed, строго до 35, не доказано с None
    шаг confirmed:P1: 1 по 110, вклад 10, итог 10, комиссии 0.122, остаток 1, известно с 20, аргумент этапа 1 partial[0]
    шаг confirmed:P2: 1 по 120, вклад 20, итог 30, комиссии 0.146, остаток 0, известно с 50, аргумент этапа 1 partial[1]
    этап 1: mark=119 -> final, realized 30, fees 0.146, unrealized 0, total 29.854
    full known total 39.852 | разность final -9.998 | проверка отчёта: расхождений нет
отсечка 30 с пределом возраста сверки 4: ['COMPLETENESS_STALE'] [{'source': 'synthetic-ledger', 'age': 5}] разность unknown None
```

Три состояния одного эпизода:

- **До (30 и 44).** Число есть, и оно неверно в сторону завышения: исполнение по 120 уже состоялось, а остаток оценён по рыночной цене. Отчёт этого не скрывает: полнота доказана строго до 25, отсечка 30, `lag` 5. С пределом возраста 4 то же самое даёт отказ.
- **Между (45 и 49).** Сверка обещает второй отчёт, его нет: `FILL_GAP`, числа нет. Бесспорный шаг в журнале остаётся, этап 1 получает его без цены. Full сохраняет итог 39.852.
- **После (50).** Отчёт доступен, объём закрыт, итог окончательный: −9.998 вместо оценок −8.974 и −11.974.

Ни на одной отсечке не использовано ничего, что стало доступно позже неё.

## Схема входа и форма результата

Поля входа те же. Схема `enot-twins-replay/4`: изменился результат и одно правило отказа. Новое в результате:

```text
schema        "enot-twins-replay-result/4"
policy        max_mark_age | null, max_checkpoint_age | null
position      side, qty, entry, entry_fee
as_of         + events_through {seq, ts, available_ts} | null
variants.<full|partial>
  completeness  confirmed: basis, complete_before | null, lag | null, unverified_from | null,
                           fills_at_or_after_horizon | null, policy_max_age, policy_met
                modeled:   null
  remaining     status: closed | complete_before_horizon | reported_only | upper_bound | unknown
                        (modeled: modeled | upper_bound | unknown)
                opening {qty, realized_gross "0", fees}
                streams[] + status (checkpointed | no_checkpoint | gap | conflict), complete_before
                ledger[]  + price, fee, gross, realized_gross_after, fees_after, stage1_index
difference    + completeness {full, partial} | null
```

Убрано `remaining.complete_through`: имя обещало включительную границу. Статуса `confirmed` у остатка больше нет.

## replay.py

```python
"""Воспроизведение двух альтернатив выхода (full и partial) на общей отсечке.

Два режима, которые нельзя смешать в одном сценарии (поле fill_mode):

confirmed
    Остаток меняют ТОЛЬКО переданные подтверждённые исполнения (fills): у
    каждого есть происхождение, вариант, собственный ID, номер в потоке
    варианта, объём, цена, комиссия, время и время доступности. Поток цен
    (events) в этом режиме даёт только цену переоценки и остаток не меняет.
    Поток исполнений — пара (вариант, источник): номера seq и сверки действуют
    внутри потока, потоки одного варианта складываются. Источники считаются
    непересекающимися: одно исполнение сообщает ровно один источник.

modeled
    Подтверждённых исполнений нет. Исполнения ВЫВОДЯТСЯ из потока цен по
    правилам заявок (plans). Каждое такое исполнение помечено
    basis="modeled_from_price", а его ID начинается с "modeled:".

Общее для обоих режимов
    На отсечке видны только записи с available_ts <= cutoff; у остальных
    читается одно поле available_ts. Порядок записей в списках не важен:
    порядок задают номера seq. Точный повтор записи учитывается один раз,
    повтор с другим содержимым не учитывается вовсе. Причина неизвестности
    одного варианта не отменяет определённый результат другого.

Полнота на отсечке (только confirmed)
    Блок completeness варианта называет основание: volume_closed — объём входа
    закрыт бесспорными отчётами; checkpoint — у каждого объявленного источника
    есть согласованная сверка, полнота доказана СТРОГО ДО complete_before;
    reports_only — известно только полученное; not_established — пропуск или
    противоречие. Открытый остаток на самой отсечке всегда только верхняя
    граница: отчёт об исполнении из промежутка complete_before..cutoff может
    прийти позже. Пределы запуска записаны в policy.

Журнал и этап 1
    Каждая строка журнала остатка несёт свой вклад в realized_gross, суммы
    нарастающим итогом и номер элемента в аргументе этапа 1. reproduce
    пересчитывает журнал, формулы этапа 1 и блок полноты по одному отчёту.

Арифметика и сравнения идут в собственном точном контексте Decimal: внешний
контекст не читается и не меняется, операторы +, -, * над Decimal не
используются.
"""
from decimal import (
    MAX_EMAX, MAX_PREC, MIN_EMIN, ROUND_HALF_EVEN,
    Context, Decimal, Inexact, InvalidOperation, Overflow, Rounded,
)
from itertools import permutations, product
import json
import re

__all__ = ["ReplayInputError", "replay", "reproduce",
           "SCHEMA", "RESULT_SCHEMA", "FILL_MODES"]

SCHEMA = "enot-twins-replay/4"
RESULT_SCHEMA = "enot-twins-replay-result/4"
VARIANTS = ("full", "partial")
FILL_MODES = ("confirmed", "modeled")
MAX_ORDERS = 8
MAX_TIE_ORDERINGS = 120

_NUMBER = re.compile(r"[0-9]+(?:\.[0-9]+)?")
_ID = re.compile(r"[A-Za-z0-9._-]{1,64}")
_ZERO = Decimal(0)

_COMMON_KEYS = ("schema", "fill_mode", "run_id", "side", "qty", "entry",
                "entry_fee", "events")
_MODE_KEYS = {
    "modeled": ("fee_rates", "plans"),
    "confirmed": ("fill_sources", "fills", "fill_checkpoints"),
}
_ORDER_KEYS = ("order_id", "kind", "priority", "qty", "price")
_EVENT_KEYS = {
    "tick": ("seq", "ts", "available_ts", "type", "price"),
    "bar": ("seq", "ts", "available_ts", "type", "low", "high", "close"),
}
_FILL_KEYS = ("variant", "fill_id", "seq", "origin", "qty", "price", "fee",
              "ts", "available_ts")
_ORIGIN_KEYS = ("source", "record")
_CHECKPOINT_KEYS = ("variant", "source", "count", "ts", "available_ts")


class ReplayInputError(ValueError):
    """Ввод отклонён целиком. code — машинный код, path — место ошибки."""

    def __init__(self, code, path, message):
        super().__init__(f"{path}: {message} [{code}]")
        self.code = code
        self.path = path


def _exact_context():
    # Как в этапе 1: собственный контекст, любое округление — исключение.
    return Context(
        prec=MAX_PREC, rounding=ROUND_HALF_EVEN, Emin=MIN_EMIN, Emax=MAX_EMAX,
        capitals=1, clamp=0, flags=[],
        traps=[Inexact, Rounded, InvalidOperation, Overflow],
    )


def _text(number):
    text = format(number, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def _number(ctx, value, path, *, positive):
    if value is None:
        raise ReplayInputError("MISSING", path, "значение неизвестно")
    if type(value) is not str:
        raise ReplayInputError(
            "TYPE", path, f"нужна десятичная строка, получен {type(value).__name__}")
    if not _NUMBER.fullmatch(value):
        raise ReplayInputError(
            "FORMAT", path, "нужны цифры с необязательной дробной частью через точку")
    number = ctx.create_decimal(value)
    if positive and number == _ZERO:
        raise ReplayInputError("RANGE", path, "значение должно быть больше нуля")
    return number


def _integer(value, path, *, minimum):
    if type(value) is not int:
        raise ReplayInputError("TYPE", path, "нужно целое число")
    if value < minimum:
        raise ReplayInputError("RANGE", path, f"нужно целое не меньше {minimum}")
    return value


def _ident(value, path):
    if type(value) is not str:
        raise ReplayInputError("TYPE", path, "идентификатор должен быть строкой")
    if not _ID.fullmatch(value):
        raise ReplayInputError(
            "ID_FORMAT", path,
            "допустимы латиница, цифры, точка, дефис, подчёркивание; 1–64 знака")
    return value


def _mapping(raw, path, keys):
    if type(raw) is not dict:
        raise ReplayInputError("TYPE", path, "нужен dict")
    missing = [key for key in keys if key not in raw]
    if missing:
        raise ReplayInputError("MISSING", path, "нет полей: " + ", ".join(missing))
    if len(raw) != len(keys):
        raise ReplayInputError("FIELDS", path, "есть лишние поля")
    return raw


def _sequence(raw, path):
    if type(raw) not in (list, tuple):
        raise ReplayInputError("TYPE", path, "нужен список")
    return raw


def _visible(raw_list, name, cutoff):
    """Отбор по отсечке. У невидимых записей читается только available_ts."""
    visible = []
    for index, raw in enumerate(_sequence(raw_list, name)):
        path = f"{name}[{index}]"
        if type(raw) is not dict:
            raise ReplayInputError("TYPE", path, "нужен dict")
        if "available_ts" not in raw:
            raise ReplayInputError("MISSING", path, "нет поля available_ts")
        available = _integer(raw["available_ts"], path + ".available_ts", minimum=0)
        if available <= cutoff:
            visible.append((path, raw))
    return visible


# ---------------------------------------------------------------- поток цен

def _observation(ctx, raw, path):
    kind = raw.get("type")
    if type(kind) is not str or kind not in _EVENT_KEYS:
        raise ReplayInputError("EVENT_TYPE", path + ".type", "нужно 'tick' или 'bar'")
    _mapping(raw, path, _EVENT_KEYS[kind])
    obs = {
        "path": path,
        "seq": _integer(raw["seq"], path + ".seq", minimum=1),
        "ts": _integer(raw["ts"], path + ".ts", minimum=0),
        "available_ts": raw["available_ts"],
        "type": kind,
    }
    if obs["ts"] > obs["available_ts"]:
        raise ReplayInputError(
            "AVAILABILITY", path + ".available_ts",
            "событие не может стать известным раньше своего ts")
    fields = ("price",) if kind == "tick" else ("low", "high", "close")
    if any(raw[name] is None for name in fields):
        obs.update(priced=False, content=(obs["ts"], kind, None))
        return obs
    values = {name: _number(ctx, raw[name], f"{path}.{name}", positive=True)
              for name in fields}
    if kind == "tick":
        low = high = last = values["price"]
        field = "price"
    else:
        low, high, last = values["low"], values["high"], values["close"]
        field = "close"
        if low > high:
            raise ReplayInputError("BAR_RANGE", path, "low больше high")
        if not low <= last <= high:
            raise ReplayInputError(
                "BAR_RANGE", path + ".close", "close вне диапазона low..high")
    obs.update(priced=True, low=low, high=high, last=last, last_field=field,
               content=(obs["ts"], kind, low, high, last))
    return obs


def _price_stream(ctx, raw_events, cutoff):
    """Видимые наблюдения по возрастанию seq, повторы свёрнуты.

    Точный повтор (то же содержимое, другое время доставки) — одно наблюдение
    с самым ранним available_ts. Повтор с другим содержимым — номер занят, но
    цены нет (conflict=True): какая версия верна, неизвестно.
    """
    by_seq = {}
    for path, raw in _visible(raw_events, "events", cutoff):
        obs = _observation(ctx, raw, path)
        by_seq.setdefault(obs["seq"], []).append(obs)
    stream, duplicates = [], []
    for seq in sorted(by_seq):
        copies = by_seq[seq]
        identical = len({obs["content"] for obs in copies}) == 1
        obs = dict(copies[0])
        obs["available_ts"] = min(copy["available_ts"] for copy in copies)
        obs["conflict"] = not identical
        if not identical:
            obs["priced"] = False
        if len(copies) > 1:
            duplicates.append({"seq": seq, "copies": len(copies), "identical": identical})
        stream.append(obs)
    return stream, duplicates


# ------------------------------------------------- режим modeled: заявки

def _plan(ctx, raw, name, qty, sign):
    path = f"plans.{name}"
    orders, seen = [], set()
    if len(_sequence(raw, path)) > MAX_ORDERS:
        raise ReplayInputError("PLAN_SIZE", path, f"не больше {MAX_ORDERS} заявок на вариант")
    for index, item in enumerate(raw):
        here = f"{path}[{index}]"
        item = _mapping(item, here, _ORDER_KEYS)
        order_id = _ident(item["order_id"], here + ".order_id")
        if order_id in seen:
            raise ReplayInputError("ID_DUPLICATE", here + ".order_id", "ID уже был в этом варианте")
        seen.add(order_id)
        kind = item["kind"]
        if type(kind) is not str or kind not in ("target", "stop"):
            raise ReplayInputError("KIND", here + ".kind", "нужно 'target' или 'stop'")
        priority = _integer(item["priority"], here + ".priority", minimum=0)
        part = _number(ctx, item["qty"], here + ".qty", positive=True)
        if part > qty:
            raise ReplayInputError("OVERSELL", here + ".qty", "заявка больше объёма входа")
        if name == "full" and part != qty:
            raise ReplayInputError(
                "FULL_QTY", here + ".qty", "в full каждая заявка закрывает весь объём")
        price = _number(ctx, item["price"], here + ".price", positive=True)
        orders.append({"index": index, "id": order_id, "kind": kind,
                       "priority": priority, "qty": part, "price": price})
    # Каждая цель строго выгоднее каждого стопа; сравнение без умножения на знак.
    for target in orders:
        for stop in orders:
            if target["kind"] == "target" and stop["kind"] == "stop":
                better = (target["price"] > stop["price"] if sign == 1
                          else target["price"] < stop["price"])
                if not better:
                    raise ReplayInputError(
                        "PLAN_SIDES", path, "каждая цель должна быть выгоднее каждого стопа")
    return orders


def _interleavings(first, second):
    """Все слияния двух списков с сохранением порядка внутри каждого."""
    if not first or not second:
        yield tuple(first) + tuple(second)
        return
    for rest in _interleavings(first[1:], second):
        yield (first[0],) + rest
    for rest in _interleavings(first, second[1:]):
        yield (second[0],) + rest


def _key(fills):
    return frozenset((index, part, price) for index, part, price, _, _ in fills)


class _Modeled:
    """Все ещё возможные наборы модельных исполнений одного варианта."""

    def __init__(self, ctx, name, qty, sign, rates, orders=None, invalid=None):
        self.ctx, self.name, self.orders = ctx, name, orders or []
        self.qty, self.sign, self.rates = qty, sign, rates
        self.invalid = invalid
        # ключ (набор исполнений без номеров наблюдений) -> исполнения по порядку:
        # (index, qty, price, первое возможное seq, seq подтверждения)
        self.states = {frozenset(): ()}
        self.branches = []
        self.halt = None
        self.known_at = {}

    def _remaining(self, fills):
        rest = self.qty
        for _, part, _, _, _ in fills:
            rest = self.ctx.subtract(rest, part)
        return rest

    def closed(self):
        return all(self._remaining(fills) == _ZERO for fills in self.states.values())

    def stop_missing(self, reason):
        """Данных нет: открытый вариант дальше не ведётся."""
        if self.invalid is None and self.halt is None and not self.closed():
            self.halt = reason

    def _better(self, first, second):
        """first строго выгоднее second для стороны позиции."""
        return first > second if self.sign == 1 else first < second

    def _touched(self, fills, obs):
        favourable = obs["high"] if self.sign == 1 else obs["low"]
        adverse = obs["low"] if self.sign == 1 else obs["high"]
        done = {index for index, _, _, _, _ in fills}
        targets, stops = [], []
        for order in self.orders:
            if order["index"] in done:
                continue
            level = order["price"]
            if order["kind"] == "target":
                if self._better(favourable, level):
                    targets.append((order, "confirmed", level))
                elif favourable == level:
                    targets.append((order, "touch", level))
            elif not self._better(adverse, level):
                if not self._better(level, favourable):
                    price = level            # цена стопа была внутри наблюдения
                elif obs["low"] == obs["high"]:
                    price = obs["low"]       # одиночная цена за стопом: по ней
                else:
                    price = None             # бар целиком за стопом
                stops.append((order, "confirmed", price))
        return targets, stops

    def _orderings(self, items, nearest_is_highest, free):
        """Допустимые порядки заявок одной стороны внутри одного наблюдения.

        Ближняя к цене раньше дальней. При равной цене раньше меньший priority.
        При равных цене и priority порядок неизвестен: выдаются все перестановки.
        free=True: объёма хватает всем затронутым заявкам, порядок ничего не
        меняет, достаточно одного. Слишком большой перебор не выполняется:
        вместо списка порядков возвращается None.
        """
        ordered = sorted(items, key=lambda item: item[0]["priority"])
        ordered.sort(key=lambda item: item[0]["price"], reverse=nearest_is_highest)
        groups = []
        for item in ordered:
            tie = (item[0]["price"], item[0]["priority"])
            if groups and groups[-1][0] == tie:
                groups[-1][1].append(item)
            else:
                groups.append((tie, [item]))
        tied = [item[0]["id"] for _, group in groups if len(group) > 1 for item in group]
        if free:
            return [tuple(ordered)], tied
        count = 1
        for _, group in groups:
            for factor in range(2, len(group) + 1):
                count *= factor
        if count > MAX_TIE_ORDERINGS:
            return None, tied
        orders = [tuple(item for part in combo for item in part)
                  for combo in product(*(permutations(group) for _, group in groups))]
        return orders, tied

    def _apply(self, fills, rest, events, seq):
        if not events or rest == _ZERO:
            return [fills]
        (order, mode, price), tail = events[0], events[1:]
        out = []
        if mode == "touch":
            out += self._apply(fills, rest, tail, seq)      # касание без исполнения
        part = min(order["qty"], rest)
        filled = fills + ((order["index"], part, price, seq, seq),)
        out += self._apply(filled, self.ctx.subtract(rest, part), tail, seq)
        return out

    def step(self, obs, known_at):
        self.known_at[obs["seq"]] = known_at
        if self.invalid is not None or self.halt is not None or self.closed():
            return
        seq = obs["seq"]
        plans = []
        for fills in self.states.values():
            rest = self._remaining(fills)
            targets, stops = ([], []) if rest == _ZERO else self._touched(fills, obs)
            if any(price is None for _, _, price in stops):
                self.halt = {
                    "code": "STOP_PRICE_UNOBSERVED", "seq": seq,
                    "orders": [o["id"] for o, _, price in stops if price is None],
                    "text": "бар целиком за ценой стопа: цена исполнения не наблюдалась",
                }
                return
            plans.append((fills, rest, targets, stops))

        new_states = {}
        for fills, rest, targets, stops in plans:
            wanted = _ZERO
            for touched, _, _ in targets + stops:
                wanted = self.ctx.add(wanted, touched["qty"])
            free = wanted <= rest
            target_orders, tied_targets = self._orderings(targets, self.sign == -1, free)
            stop_orders, tied_stops = self._orderings(stops, self.sign == 1, free)
            if (target_orders is None or stop_orders is None
                    or len(target_orders) * len(stop_orders) > MAX_TIE_ORDERINGS):
                self.halt = {
                    "code": "EQUAL_PRIORITY", "seq": seq, "orders": tied_targets + tied_stops,
                    "text": "слишком много заявок с равной ценой и равным priority: "
                            "порядки не перебираются, вариант дальше не ведётся"}
                return
            per_tie = []
            for target_order in target_orders:
                for stop_order in stop_orders:
                    per_merge = []
                    for events in _interleavings(target_order, stop_order):
                        outs = self._apply(fills, rest, events, seq)
                        per_merge.append(frozenset(_key(f) for f in outs))
                        for result in outs:
                            self._merge(new_states, result)
                    if len(set(per_merge)) > 1:
                        self._branch(
                            "ORDER_AMBIGUOUS", seq, [o["id"] for o, _, _ in targets + stops],
                            "цель и стоп затронуты одним наблюдением, порядок внутри него неизвестен")
                    if any(len(keys) > 1 for keys in per_merge):
                        self._branch(
                            "TOUCH_UNCONFIRMED", seq,
                            [o["id"] for o, mode, _ in targets if mode == "touch"],
                            "цена коснулась цели без прохода: исполнение не подтверждено")
                    per_tie.append(frozenset().union(*per_merge))
            if len(set(per_tie)) > 1:
                self._branch(
                    "EQUAL_PRIORITY", seq, tied_targets + tied_stops,
                    "заявки с равной ценой и равным priority: их порядок меняет объём или ID исполнения")
        self.states = new_states

    def _branch(self, code, seq, orders, text):
        record = {"code": code, "seq": seq, "orders": orders, "text": text}
        if record not in self.branches:
            self.branches.append(record)

    @staticmethod
    def _merge(states, fills):
        key = _key(fills)
        known = states.get(key)
        if known is None:
            states[key] = fills
            return
        spans = {index: (low, high) for index, _, _, low, high in fills}
        states[key] = tuple(
            (index, part, price, min(low, spans[index][0]), max(high, spans[index][1]))
            for index, part, price, low, high in known)

    def _execution(self, run_id, fill):
        index, part, price, first_seq, confirmed_seq = fill
        order = self.orders[index]
        fee = self.ctx.multiply(self.ctx.multiply(part, price), self.rates[order["kind"]])
        return {
            "id": f"modeled:{run_id}:{self.name}:{order['id']}",
            "basis": "modeled_from_price",
            "order_id": order["id"], "kind": order["kind"],
            "qty": _text(part), "price": _text(price), "fee": _text(fee),
            "first_seq": first_seq, "confirmed_seq": confirmed_seq,
            "known_at": self.known_at[confirmed_seq],
        }

    def summary(self, run_id):
        if self.invalid is not None:
            return {
                "fill_mode": "modeled", "outcome": "unknown", "reasons": [self.invalid],
                "resolved": [], "executions": [], "possible": None,
                "completeness": None,
                "remaining": {"qty": None, "status": "unknown",
                              "streams": None, "ledger": []},
                "_list": None,
            }
        states = list(self.states.values())
        common = frozenset.intersection(*self.states.keys())
        spans = {}
        for fills in states:
            for index, _, _, low, high in fills:
                old = spans.get(index, (low, high))
                spans[index] = (min(low, old[0]), max(high, old[1]))
        certain = [(index, part, price) + spans[index]
                   for index, part, price, _, _ in states[0] if (index, part, price) in common]
        executions = [self._execution(run_id, fill) for fill in certain]
        ambiguous = len(states) > 1
        known = not ambiguous and self.halt is None
        reasons = (list(self.branches) if ambiguous else []) + ([self.halt] if self.halt else [])
        possible = None
        if ambiguous:
            possible = [
                [{k: e[k] for k in ("id", "qty", "price", "fee")}
                 for e in (self._execution(run_id, fill) for fill in fills)]
                for fills in states]
        rest, ledger = self.qty, []
        for fill, execution in zip(certain, executions):
            rest = self.ctx.subtract(rest, fill[1])
            ledger.append({
                "id": execution["id"], "basis": "modeled_from_price",
                "data": {"events_seq": [execution["first_seq"], execution["confirmed_seq"]],
                         "known_at": execution["known_at"]},
                "qty": execution["qty"], "price": execution["price"],
                "fee": execution["fee"], "remaining_after": _text(rest),
                "known_at": max([execution["known_at"]] + [l["known_at"] for l in ledger])})
        return {
            "fill_mode": "modeled",
            "outcome": "known" if known else "unknown",
            "reasons": reasons,
            "resolved": [] if ambiguous else list(self.branches),
            "executions": executions,
            "possible": possible,
            "completeness": None,
            "remaining": {"qty": _text(rest), "status": "modeled" if known else "upper_bound",
                          "streams": None, "ledger": ledger},
            "_list": ([{k: e[k] for k in ("id", "qty", "price", "fee")} for e in executions]
                      if known or rest != _ZERO else None),
        }


# ------------------------------------- режим confirmed: переданные исполнения

_REASON_ORDER = ("FILL_INVALID", "ORIGIN_UNDECLARED", "FILL_CONFLICT", "FILL_ORDER",
                 "CHECKPOINT_CONFLICT", "FILL_GAP", "COMPLETENESS_STALE", "OVERFILL",
                 "STAGE1_FULL_CONTRACT")


def _variant_of(raw, path):
    name = raw.get("variant")
    if type(name) is not str or name not in VARIANTS:
        raise ReplayInputError(
            "VARIANT", path + ".variant", "нужно 'full' или 'partial': запись нельзя отнести к варианту")
    return name


def _fill(ctx, raw, path, index):
    _mapping(raw, path, _FILL_KEYS)
    origin = _mapping(raw["origin"], path + ".origin", _ORIGIN_KEYS)
    rec = {
        "path": path, "index": index, "variant": raw["variant"],
        "fill_id": _ident(raw["fill_id"], path + ".fill_id"),
        "seq": _integer(raw["seq"], path + ".seq", minimum=1),
        "source": _ident(origin["source"], path + ".origin.source"),
        "record": _ident(origin["record"], path + ".origin.record"),
        "qty": _number(ctx, raw["qty"], path + ".qty", positive=True),
        "price": _number(ctx, raw["price"], path + ".price", positive=True),
        "fee": _number(ctx, raw["fee"], path + ".fee", positive=False),
        "ts": _integer(raw["ts"], path + ".ts", minimum=0),
        "available_ts": raw["available_ts"],
    }
    if rec["ts"] > rec["available_ts"]:
        raise ReplayInputError(
            "AVAILABILITY", path + ".available_ts",
            "отчёт не может стать известным раньше исполнения")
    rec["content"] = tuple(rec[k] for k in
                           ("variant", "seq", "source", "record", "qty", "price", "fee", "ts"))
    return rec


def _checkpoint(raw, path, index):
    _mapping(raw, path, _CHECKPOINT_KEYS)
    point = {
        "path": path, "index": index, "variant": raw["variant"],
        "source": _ident(raw["source"], path + ".source"),
        "count": _integer(raw["count"], path + ".count", minimum=0),
        "ts": _integer(raw["ts"], path + ".ts", minimum=0),
        "available_ts": raw["available_ts"],
    }
    if point["ts"] > point["available_ts"]:
        raise ReplayInputError(
            "AVAILABILITY", path + ".available_ts",
            "сверка не может стать известной раньше своего ts")
    return point


def _evidence(copies):
    """Копии одной записи: первой идёт та, что стала доступна раньше всех.

    При равном времени доступности первой считается запись с меньшим номером
    в списке входа. Каждая строка указывает путь и время доступности ИМЕННО
    этой копии, поэтому путь и время в свидетельстве всегда от одной записи.
    """
    ordered = sorted(copies, key=lambda rec: (rec["available_ts"], rec["index"]))
    return [{"path": rec["path"], "available_ts": rec["available_ts"]} for rec in ordered]


def _reason_key(reason):
    # Сначала содержание без позиционных ссылок на вход, затем сами ссылки:
    # порядок причин не зависит от порядка записей во входе.
    body = {key: value for key, value in reason.items() if key not in ("path", "paths")}
    return (_REASON_ORDER.index(reason["code"]),
            json.dumps(body, sort_keys=True, ensure_ascii=True),
            json.dumps(reason, sort_keys=True, ensure_ascii=True))


_SOFT_REASONS = ("COMPLETENESS_STALE", "STAGE1_FULL_CONTRACT")


def _completeness(reasons, streams, fill_times, volume_closed, cutoff, max_age):
    """Чем обоснована полнота варианта на отсечке.

    basis:
      not_established — есть пропуск, противоречие или негодная запись;
      volume_closed   — бесспорные отчёты закрывают весь объём входа;
      checkpoint      — у каждого объявленного источника есть согласованная
                        сверка; полнота доказана СТРОГО ДО complete_before;
      reports_only    — хотя бы у одного источника сверки нет: известно только
                        то, что получено.
    Сам момент complete_before и всё после него до отсечки не доказаны
    (unverified_from..cutoff): отчёт об исполнении оттуда может прийти позже.
    """
    horizons = [stream["complete_before"] for stream in streams]
    before = min(horizons) if all(h is not None for h in horizons) else None
    if any(reason["code"] not in _SOFT_REASONS for reason in reasons):
        basis = "not_established"
    elif volume_closed:
        basis = "volume_closed"
    elif before is not None:
        basis = "checkpoint"
    else:
        basis = "reports_only"
    lag = None if before is None else cutoff - before
    return {
        "basis": basis,
        "complete_before": before,
        "lag": lag,
        "unverified_from": None if basis == "volume_closed" else (
            0 if before is None else before),
        "fills_at_or_after_horizon": None if before is None else sum(
            1 for ts in fill_times if ts >= before),
        "policy_max_age": max_age,
        "policy_met": (basis == "volume_closed" or (
            basis != "not_established" and (
                max_age is None or (lag is not None and lag <= max_age)))),
    }


def _remaining_status(overfill, basis):
    if overfill:
        return "unknown"
    return {"not_established": "upper_bound", "volume_closed": "closed",
            "checkpoint": "complete_before_horizon",
            "reports_only": "reported_only"}[basis]


def _confirmed(ctx, scenario, cutoff, qty, max_checkpoint_age):
    sources = [_ident(item, f"fill_sources[{index}]") for index, item in
               enumerate(_sequence(scenario["fill_sources"], "fill_sources"))]
    if not sources:
        raise ReplayInputError("SOURCES", "fill_sources", "нужен хотя бы один объявленный источник")
    if len(set(sources)) != len(sources):
        raise ReplayInputError("SOURCES", "fill_sources", "источник объявлен дважды")
    reasons = {name: [] for name in VARIANTS}
    # Поток — пара (вариант, источник). Номера seq и сверки действуют внутри потока.
    seen = {name: {source: set() for source in sources} for name in VARIANTS}
    parsed, counts = [], {"fills": 0, "checkpoints": 0}

    for index, (path, raw) in enumerate(_visible(scenario["fills"], "fills", cutoff)):
        name = _variant_of(raw, path)
        counts["fills"] += 1
        try:
            rec = _fill(ctx, raw, path, index)
        except ReplayInputError as error:
            reasons[name].append({
                "code": "FILL_INVALID", "path": error.path, "error": error.code,
                "text": "запись отклонена и не учтена"})
            continue
        if rec["source"] not in sources:
            reasons[name].append({
                "code": "ORIGIN_UNDECLARED", "path": path, "fill_id": rec["fill_id"],
                "source": rec["source"],
                "text": "источник не объявлен в fill_sources: исполнение не учтено"})
            continue
        seen[name][rec["source"]].add(rec["seq"])
        parsed.append(rec)

    # 1. Один fill_id — одно содержимое (вариант, источник, запись, номер, числа, ts).
    groups = {}
    for rec in parsed:
        groups.setdefault(rec["fill_id"], []).append(rec)
    single = []
    for fill_id, copies in groups.items():
        if len({rec["content"] for rec in copies}) > 1:
            for name in VARIANTS:
                if any(rec["variant"] == name for rec in copies):
                    reasons[name].append({
                        "code": "FILL_CONFLICT", "fill_id": fill_id,
                        "paths": [e["path"] for e in _evidence(copies)],
                        "text": "один ID пришёл с разным содержимым: ни одна версия не учтена"})
            continue
        evidence = _evidence(copies)
        single.append(dict(copies[0], copies=len(copies), evidence=evidence,
                           path=evidence[0]["path"],
                           available_ts=evidence[0]["available_ts"]))

    # 2. Одна запись источника (source, record) — один fill_id.
    by_record = {}
    for rec in single:
        by_record.setdefault((rec["source"], rec["record"]), []).append(rec)
    unique = []
    for (source, record), same in by_record.items():
        if len(same) > 1:
            for name in VARIANTS:
                if any(rec["variant"] == name for rec in same):
                    reasons[name].append({
                        "code": "FILL_CONFLICT", "source": source, "record": record,
                        "fill_ids": sorted(rec["fill_id"] for rec in same),
                        "text": "одна запись источника под разными ID: ни один не учтён"})
            continue
        unique.append(same[0])

    # 3. Один номер потока — один fill_id.
    accepted = {name: {source: {} for source in sources} for name in VARIANTS}
    for rec in unique:
        accepted[rec["variant"]][rec["source"]].setdefault(rec["seq"], []).append(rec)

    points = {name: {source: {} for source in sources} for name in VARIANTS}
    for index, (path, raw) in enumerate(
            _visible(scenario["fill_checkpoints"], "fill_checkpoints", cutoff)):
        name = _variant_of(raw, path)
        counts["checkpoints"] += 1
        try:
            point = _checkpoint(raw, path, index)
        except ReplayInputError as error:
            reasons[name].append({
                "code": "FILL_INVALID", "path": error.path, "error": error.code,
                "text": "запись отклонена и не учтена"})
            continue
        if point["source"] not in sources:
            reasons[name].append({
                "code": "ORIGIN_UNDECLARED", "path": path, "source": point["source"],
                "text": "источник не объявлен в fill_sources: сверка не учтена"})
            continue
        # Точный повтор сверки (тот же момент и счётчик) — одна сверка.
        points[name][point["source"]].setdefault(
            (point["ts"], point["count"]), []).append(point)

    reports = {}
    for name in VARIANTS:
        why = reasons[name]
        kept_all, streams, stale = [], [], []
        for source in sources:
            kept = []
            for seq in sorted(accepted[name][source]):
                same = accepted[name][source][seq]
                if len(same) > 1:
                    why.append({
                        "code": "FILL_CONFLICT", "source": source, "seq": seq,
                        "fill_ids": sorted(rec["fill_id"] for rec in same),
                        "text": "один номер seq потока у разных ID: ни одно из них не учтено"})
                else:
                    kept.append(same[0])
            # Отчёты потока нумеруются в порядке исполнения: ts не убывает с seq.
            for before, after in zip(kept, kept[1:]):
                if after["ts"] < before["ts"]:
                    why.append({
                        "code": "FILL_ORDER", "source": source,
                        "fill_ids": [before["fill_id"], after["fill_id"]],
                        "text": "время исполнения убывает с ростом номера потока: "
                                "порядок и полнота потока неизвестны"})

            history = []
            for (ts, count), copies in sorted(points[name][source].items()):
                evidence = _evidence(copies)
                history.append({"ts": ts, "count": count, "copies": len(copies),
                                "evidence": evidence,
                                "available_ts": evidence[0]["available_ts"]})
            conflict = None
            # Вся история, а не только последняя сверка.
            for before, after in zip(history, history[1:]):
                if before["ts"] < after["ts"] and after["count"] < before["count"]:
                    conflict = {
                        "code": "CHECKPOINT_CONFLICT", "source": source,
                        "checkpoints": [[before["ts"], before["count"]],
                                        [after["ts"], after["count"]]],
                        "text": "счётчик сверок убывает со временем: полнота потока неизвестна"}
                    break
            if conflict is None:
                for point in history:
                    for rec in kept:
                        inside = rec["seq"] <= point["count"]
                        if (inside and rec["ts"] > point["ts"]) or (
                                not inside and rec["ts"] < point["ts"]):
                            conflict = {
                                "code": "CHECKPOINT_CONFLICT", "source": source,
                                "fill_id": rec["fill_id"],
                                "checkpoints": [[point["ts"], point["count"]]],
                                "text": "время исполнения противоречит сверке: "
                                        "полнота потока неизвестна"}
                            break
                    if conflict is not None:
                        break
            if conflict is not None:
                why.append(conflict)
            usable = history if conflict is None else []
            # Последняя по времени сверка; при равном времени — с большим счётчиком.
            latest = usable[-1] if usable else None
            required = max((point["count"] for point in usable), default=0)

            numbers = sorted(seen[name][source])
            top = max(numbers[-1] if numbers else 0, required)
            gaps, previous = [], 0
            for number in numbers + [top + 1]:
                if number > previous + 1:
                    gaps.append([previous + 1, number - 1])
                previous = number
            if gaps:
                why.append({
                    "code": "FILL_GAP", "source": source, "missing_seq": gaps,
                    "text": "отчёты потока с этими номерами недоступны на отсечке"})
            if max_checkpoint_age is not None and (
                    latest is None or cutoff - latest["ts"] > max_checkpoint_age):
                stale.append({"source": source,
                              "age": None if latest is None else cutoff - latest["ts"]})
            if conflict is not None:
                state = "conflict"
            elif gaps:
                state = "gap"
            elif latest is None:
                state = "no_checkpoint"
            else:
                state = "checkpointed"
            streams.append({
                "source": source, "status": state,
                # Строго до этого момента поток полон; сам момент не доказан.
                "complete_before": latest["ts"] if state == "checkpointed" else None,
                "fills": len(kept), "last_seq": numbers[-1] if numbers else None,
                "required_count": required,
                "checkpoints": len(history),
                "checkpoint": None if latest is None else {
                    "ts": latest["ts"], "count": latest["count"],
                    "available_ts": latest["available_ts"], "copies": latest["copies"],
                    "evidence": latest["evidence"]},
            })
            kept_all.extend(kept)
        # Общий порядок варианта: время исполнения, затем источник и номер потока.
        kept_all.sort(key=lambda rec: (rec["ts"], rec["source"], rec["seq"]))
        total = _ZERO
        for rec in kept_all:
            total = ctx.add(total, rec["qty"])
        overfill = total > qty
        # Объём входа закрыт бесспорными отчётами и других причин нет: новых
        # исполнений быть не может, свежая сверка для этого не нужна.
        closed = total == qty and not why
        if stale and not closed:
            why.append({
                "code": "COMPLETENESS_STALE", "sources": stale,
                "text": "нет достаточно свежей сверки полноты у объявленного источника"})
        if overfill:
            why.append({
                "code": "OVERFILL", "confirmed_qty": _text(total),
                "text": "подтверждено больше объёма входа: остаток не определён"})
        elif name == "full" and kept_all and not (len(kept_all) == 1 and total == qty):
            why.append({
                "code": "STAGE1_FULL_CONTRACT",
                "text": "этап 1 принимает в full только одно исполнение на весь объём"})
        why.sort(key=_reason_key)

        executions, ledger, rest, known_at = [], [], qty, 0
        for rec in kept_all:
            rest = ctx.subtract(rest, rec["qty"])
            known_at = max(known_at, rec["available_ts"])
            ident = "confirmed:" + rec["fill_id"]
            origin = {"source": rec["source"], "record": rec["record"]}
            tie = any(other["ts"] == rec["ts"] and other["source"] != rec["source"]
                      for other in kept_all)
            executions.append({
                "id": ident, "basis": "confirmed_report", "fill_id": rec["fill_id"],
                "origin": origin, "seq": rec["seq"],
                "qty": _text(rec["qty"]), "price": _text(rec["price"]), "fee": _text(rec["fee"]),
                "ts": rec["ts"], "available_ts": rec["available_ts"], "copies": rec["copies"]})
            ledger.append({
                "id": ident, "basis": "confirmed_report",
                "data": {"origin": origin, "fill_seq": rec["seq"], "ts": rec["ts"],
                         "path": rec["path"], "available_ts": rec["available_ts"],
                         "evidence": rec["evidence"], "cross_source_tie": tie},
                "qty": _text(rec["qty"]), "price": _text(rec["price"]),
                "fee": _text(rec["fee"]),
                "remaining_after": None if overfill else _text(rest),
                "known_at": known_at})
        known = not why
        completeness = _completeness(
            why, streams, [rec["ts"] for rec in kept_all], total == qty, cutoff,
            max_checkpoint_age)
        status = _remaining_status(overfill, completeness["basis"])
        blocked = overfill or any(r["code"] == "STAGE1_FULL_CONTRACT" for r in why)
        passable = not blocked and (known or total < qty)
        reports[name] = {
            "fill_mode": "confirmed",
            "outcome": "known" if known else "unknown",
            "reasons": why,
            "resolved": [],
            "executions": executions,
            "possible": None,
            "completeness": completeness,
            "remaining": {
                "qty": None if overfill else _text(rest), "status": status,
                "streams": streams,
                "ledger": ledger},
            "_list": ([{k: e[k] for k in ("id", "qty", "price", "fee")} for e in executions]
                      if passable else None),
        }
    return reports, counts


# ------------------------------------------------------------------ этап 1

def _load_compare(compare):
    if compare is not None:
        return compare
    try:
        from .exit_compare import compare as found
    except ImportError:
        from exit_compare import compare as found
    return found


def _move(ctx, sign, entry, price):
    return ctx.subtract(price, entry) if sign == 1 else ctx.subtract(entry, price)


def _annotate(ctx, report, sign, qty, entry, entry_fee, passed):
    """Шаги журнала в терминах этапа 1.

    Каждая строка получает собственный вклад в realized_gross (gross), суммы
    нарастающим итогом и место в списке, переданном в этап 1 (stage1_index;
    None — вариант в этап 1 не передан). Последняя строка обязана сойтись с
    realized_gross и fees_paid отчёта этапа 1: это проверяет reproduce.
    """
    realized, fees = _ZERO, entry_fee
    report["remaining"]["opening"] = {
        "qty": _text(qty), "realized_gross": "0", "fees": _text(entry_fee)}
    for index, line in enumerate(report["remaining"]["ledger"]):
        part = ctx.create_decimal(line["qty"])
        gross = ctx.multiply(part, _move(ctx, sign, entry, ctx.create_decimal(line["price"])))
        realized = ctx.add(realized, gross)
        fees = ctx.add(fees, ctx.create_decimal(line["fee"]))
        line["gross"] = _text(gross)
        line["realized_gross_after"] = _text(realized)
        line["fees_after"] = _text(fees)
        line["stage1_index"] = index if passed else None


def _parse(ctx, text):
    if type(text) is not str or not _NUMBER.fullmatch(text):
        return None
    return ctx.create_decimal(text)


def _is_time(value, cutoff):
    return type(value) is int and 0 <= value <= cutoff


def _stale_sources(streams, cutoff, max_age):
    if max_age is None:
        return []
    out = []
    for stream in streams:
        point = stream["checkpoint"]
        if point is None or cutoff - point["ts"] > max_age:
            out.append({"source": stream["source"],
                        "age": None if point is None else cutoff - point["ts"]})
    return out


def reproduce(result, compare=None):
    """Проверить отчёт по нему самому. Возвращает список расхождений.

    Без исходного сценария проверяется всё, что отчёт утверждает о себе:
    1) повтор каждого вызова этапа 1 по сохранённым аргументам даёт показанные
       отчёты вариантов и разность;
    2) журнал остатка пересчитывается собственной арифметикой шаг за шагом:
       остаток, вклад шага, суммы нарастающим итогом, время известности;
       последняя строка сходится с отчётом этапа 1, а сам отчёт этапа 1 и
       разность — с пересчётом по формулам этапа 1;
    3) свидетельства, порядок строк, потоки, сверки и блок полноты согласованы
       между собой, с отсечкой и с записанными пределами (policy);
    4) неизвестный исход остался без суммы и без цены.
    Пустой список — расхождений нет. Повреждённая структура — тоже расхождение,
    а не исключение. Истинность самих входных записей отчёт доказать не может.
    """
    stage1 = _load_compare(compare)
    problems = []
    try:
        _check(result, stage1, problems)
    except (KeyError, TypeError, IndexError, AttributeError, ValueError,
            ArithmeticError) as error:
        problems.append(f"отчёт не читается: {type(error).__name__}")
    return problems


def _check(result, stage1, problems):
    ctx = _exact_context()
    say = problems.append
    if result["schema"] != RESULT_SCHEMA:
        say("schema: не та схема результата")
    mode, cutoff = result["fill_mode"], result["cutoff"]
    if mode not in FILL_MODES or type(cutoff) is not int or cutoff < 0:
        say("fill_mode или cutoff неверны")
        return
    position, policy = result["position"], result["policy"]
    sign = {"long": 1, "short": -1}.get(position["side"])
    qty, entry, entry_fee = (_parse(ctx, position[key]) for key in ("qty", "entry", "entry_fee"))
    if sign is None or qty is None or entry is None or entry_fee is None \
            or qty == _ZERO or entry == _ZERO or len(position) != 4:
        say("position: позиция неверна")
        return
    for key in ("max_mark_age", "max_checkpoint_age"):
        if policy[key] is not None and (type(policy[key]) is not int or policy[key] < 0):
            say(f"policy.{key}: неверный предел")
            return
    if len(policy) != 2 or (mode == "modeled" and policy["max_checkpoint_age"] is not None):
        say("policy: лишний предел")
    contract = result["fill_contract"]
    if (contract is None) != (mode == "modeled"):
        say("fill_contract: не соответствует режиму")
    elif contract is not None and (contract["stream"], contract["sources"]) != (
            "variant+source", "disjoint_additive"):
        say("fill_contract: не тот контракт потоков")
    if result["difference"]["fill_mode"] != mode:
        say("difference: режим не совпал")

    # ---- цена переоценки
    mark = result["mark"]
    shown_mark = mark["price"]
    if (shown_mark is None) == (mark["reason"] is None):
        say("mark: цена и причина её отсутствия противоречат друг другу")
    if shown_mark is not None and _parse(ctx, shown_mark) in (None, _ZERO):
        say("mark: цена не число")
    source = mark["source"]
    if source is None:
        if shown_mark is not None or mark["age"] is not None:
            say("mark: цена без наблюдения")
    else:
        if not (_is_time(source["ts"], cutoff) and _is_time(source["available_ts"], cutoff)
                and source["ts"] <= source["available_ts"]):
            say("mark: наблюдение цены не было доступно на отсечке")
        elif mark["age"] != cutoff - source["ts"]:
            say("mark: возраст цены не равен cutoff - ts")
        elif shown_mark is not None and policy["max_mark_age"] is not None \
                and mark["age"] > policy["max_mark_age"]:
            say("mark: цена старше записанного предела")
    if mark["blocked_by_seq"] is not None and shown_mark is not None:
        say("mark: цена показана при более позднем наблюдении без цены")
    as_of = result["as_of"]
    through, last = as_of["events_through"], as_of["last_seq"]
    if through is not None and not (
            _is_time(through["ts"], cutoff) and _is_time(through["available_ts"], cutoff)):
        say("as_of: граница потока цен позже отсечки")
    if type(as_of["visible_events"]) is not int or (
            (last is None) != (as_of["visible_events"] == 0)) or (
            last is not None and not (type(last) is int and 0 < as_of["visible_events"] <= last)):
        say("as_of: число наблюдений и последний номер не согласованы")
    elif any(item is not None and not (type(item["seq"]) is int and 1 <= item["seq"] <= last)
             for item in (through, source)) if last is not None else (through or source):
        say("as_of: номер наблюдения больше последнего видимого")
    elif source is not None and not as_of["missing"] and (
            through is None or (through["seq"], through["ts"]) != (source["seq"], source["ts"])
            or through["available_ts"] < source["available_ts"]):
        say("as_of: граница потока цен не совпадает с источником цены")

    # ---- вызовы этапа 1
    calls = result["stage1_calls"]
    used = set()
    if len({json.dumps(call["args"]["mark"]) for call in calls}) != len(calls):
        say("stage1_calls: два вызова с одной ценой")
    for number, call in enumerate(calls):
        args = call["args"]
        if sorted(args) != ["entry", "entry_fee", "full", "mark", "partial", "qty", "side"] \
                or any(args[key] != position[key] for key in position):
            say(f"вызов {number}: аргументы не равны позиции отчёта")
        if any(args[key] != calls[0]["args"][key] for key in args if key != "mark"):
            say(f"вызов {number}: аргументы кроме mark отличаются от вызова 0")
        if set(call["reads"]) & set(call["placeholders"]):
            say(f"вызов {number}: вариант и читается, и заглушка")
        if not call["reads"]:
            say(f"вызов {number}: ни один вывод не используется")
        try:
            out = stage1(**args)
        except Exception as error:      # отчёт испорчен так, что этап 1 его отклоняет
            say(f"вызов {number}: этап 1 отклонил аргументы ({type(error).__name__})")
            used.update(call["reads"])
            continue
        for name in call["reads"]:
            used.add(name)
            report = result["variants"][name]
            if report["stage1_call"] != number or out[name] != report["stage1"]:
                say(f"{name}: отчёт этапа 1 не совпал с вызовом {number}")
            if report["stage1_mark"] != args["mark"]:
                say(f"{name}: показанная цена не равна аргументу mark вызова {number}")
            shown = [{k: e[k] for k in ("id", "qty", "price", "fee")}
                     for e in report["executions"]]
            if args[name] != shown:
                say(f"{name}: показанные исполнения не равны аргументу вызова {number}")
        for name in call["placeholders"]:
            if args[name] != [] or result["variants"][name]["stage1_passed"]:
                say(f"{name}: заглушка в вызове {number} не пуста или вариант передан")
        if call["difference"]:
            mine, theirs = result["difference"], out["difference"]
            if (mine["stage1_call"], mine["status"], mine["partial_minus_full"]) != (
                    number, theirs["status"], theirs["partial_minus_full"]):
                say(f"difference: не совпала с вызовом {number}")
            if sorted(call["reads"]) != sorted(VARIANTS):
                say(f"difference: вызов {number} читает не оба варианта")

    unknown, estimated, totals, statuses = False, [], {}, {}
    for name in VARIANTS:
        report = result["variants"][name]
        if report["fill_mode"] != mode:
            say(f"{name}: режим не совпал")
        passed = report["stage1"] is not None
        if passed != (name in used) or passed != report["stage1_passed"]:
            say(f"{name}: отчёт этапа 1 без вызова или вызов без отчёта")
        remaining = report["remaining"]
        ledger, executions = remaining["ledger"], report["executions"]
        if [line["id"] for line in ledger] != [e["id"] for e in executions]:
            say(f"{name}: журнал остатка не совпал с исполнениями")
            continue
        if remaining["opening"] != {"qty": _text(qty), "realized_gross": "0",
                                    "fees": _text(entry_fee)}:
            say(f"{name}: начальная строка журнала не равна позиции")

        # Шаги журнала собственной арифметикой.
        parts = [(_parse(ctx, line["qty"]), _parse(ctx, line["price"]), _parse(ctx, line["fee"]))
                 for line in ledger]
        if any(part is None or price is None or fee is None or part == _ZERO or price == _ZERO
               for part, price, fee in parts):
            say(f"{name}: в журнале не число")
            continue
        total = _ZERO
        for part, _, _ in parts:
            total = ctx.add(total, part)
        over = total > qty
        rest, realized, fees, known_at = qty, _ZERO, entry_fee, 0
        for index, (line, execution, (part, price, fee)) in enumerate(
                zip(ledger, executions, parts)):
            here = f"{name}: строка журнала {index}"
            rest = ctx.subtract(rest, part)
            gross = ctx.multiply(part, _move(ctx, sign, entry, price))
            realized = ctx.add(realized, gross)
            fees = ctx.add(fees, fee)
            if any(line[key] != execution[key] for key in ("basis", "qty", "price", "fee")):
                say(here + " не равна исполнению")
            if line["remaining_after"] != (None if over else _text(rest)):
                say(here + ": остаток после шага не сходится")
            if (line["gross"], line["realized_gross_after"], line["fees_after"]) != (
                    _text(gross), _text(realized), _text(fees)):
                say(here + ": арифметика шага не сходится")
            if line["stage1_index"] != (index if passed else None):
                say(here + ": место в аргументе этапа 1 указано неверно")
            data = line["data"]
            available = data["available_ts"] if mode == "confirmed" else data["known_at"]
            if not _is_time(available, cutoff):
                say(here + ": данные не были доступны на отсечке")
                continue
            known_at = max(known_at, available)
            if line["known_at"] != known_at:
                say(here + ": время известности остатка не сходится")
            if mode == "modeled":
                if line["basis"] != "modeled_from_price" or not line["id"].startswith("modeled:") \
                        or data["events_seq"] != [execution["first_seq"], execution["confirmed_seq"]] \
                        or execution["first_seq"] > execution["confirmed_seq"] \
                        or data["known_at"] != execution["known_at"]:
                    say(here + ": основание модельного исполнения не сходится")
                continue
            evidence = data["evidence"]
            if line["basis"] != "confirmed_report" \
                    or line["id"] != "confirmed:" + execution["fill_id"] \
                    or data["origin"] != execution["origin"] \
                    or data["fill_seq"] != execution["seq"] or data["ts"] != execution["ts"] \
                    or data["available_ts"] != execution["available_ts"] \
                    or not _is_time(data["ts"], cutoff) or data["ts"] > data["available_ts"]:
                say(here + ": данные строки не равны исполнению")
            if len(evidence) != execution["copies"] or not evidence \
                    or evidence[0] != {"path": data["path"], "available_ts": data["available_ts"]} \
                    or any(not _is_time(item["available_ts"], cutoff) for item in evidence) \
                    or [item["available_ts"] for item in evidence] != sorted(
                        item["available_ts"] for item in evidence) \
                    or len({item["path"] for item in evidence}) != len(evidence):
                say(here + ": свидетельство не сходится")
            tie = any(other["ts"] == execution["ts"]
                      and other["origin"]["source"] != execution["origin"]["source"]
                      for other in executions)
            if data["cross_source_tie"] is not tie:
                say(here + ": отметка совпадения времени в разных источниках неверна")
        if ledger and ledger[-1]["remaining_after"] != remaining["qty"]:
            say(f"{name}: последняя строка журнала не равна остатку")
        codes = [reason["code"] for reason in report["reasons"]]
        void = over or (mode == "modeled" and "PLAN_INVALID" in codes and not ledger)
        if remaining["qty"] != (None if void else _text(rest)):
            say(f"{name}: остаток не равен объёму входа минус исполнения")
        if mode == "confirmed":
            _check_streams(result, name, report, total == qty, over, cutoff, policy, say)
        else:
            if report["completeness"] is not None or remaining["streams"] is not None:
                say(f"{name}: полнота потока исполнений заявлена в режиме modeled")
            expected = "modeled" if report["outcome"] == "known" else (
                "unknown" if remaining["qty"] is None else "upper_bound")
            if remaining["status"] != expected:
                say(f"{name}: статус остатка не соответствует исходу")

        if passed:
            # Формулы этапа 1 собственной арифметикой.
            used_mark = None if report["stage1_mark"] is None else _parse(ctx, report["stage1_mark"])
            if over or (report["stage1_mark"] is not None and used_mark in (None, _ZERO)):
                say(f"{name}: вариант передан в этап 1 при неопределённом остатке или цене")
                continue
            if rest == _ZERO:
                status, unrealized = "final", _ZERO
            elif used_mark is not None:
                status, unrealized = "estimate", ctx.multiply(rest, _move(ctx, sign, entry, used_mark))
            else:
                status, unrealized = "unknown", None
            net = None if unrealized is None else ctx.subtract(ctx.add(realized, unrealized), fees)
            expected = {
                "status": status, "remaining_qty": _text(rest),
                "realized_gross": _text(realized), "fees_paid": _text(fees),
                "unrealized_gross": None if unrealized is None else _text(unrealized),
                "total_net": None if net is None else _text(net)}
            if report["stage1"] != expected:
                say(f"{name}: отчёт этапа 1 не сходится с пересчётом журнала")
            totals[name], statuses[name] = net, status
            applied = status == "estimate"
            if report["stage1_mark_used"] != applied:
                say(f"{name}: признак применения цены не совпал с выводом этапа 1")
            if applied:
                estimated.append(name)
            scope = "all_executions" if report["outcome"] == "known" else "undisputed_only"
            if report["stage1_scope"] != scope:
                say(f"{name}: область отчёта этапа 1 указана неверно")
            if report["outcome"] == "known" and report["stage1_mark"] != shown_mark:
                say(f"{name}: известный вариант посчитан не с показанной ценой")
        elif report["stage1_mark_used"] or report["stage1_scope"] is not None \
                or report["stage1_mark"] is not None or report["stage1_call"] is not None:
            say(f"{name}: поля этапа 1 заполнены без вызова")
        if report["outcome"] == "unknown":
            unknown = True
            if not report["reasons"]:
                say(f"{name}: неизвестный исход без причины")
            if report["stage1_mark"] is not None:
                say(f"{name}: неизвестный исход получил цену переоценки")
            if passed and (report["stage1"]["status"] != "unknown"
                           or report["stage1"]["total_net"] is not None):
                say(f"{name}: неизвестный исход получил сумму")
        elif report["outcome"] != "known":
            say(f"{name}: исход не known и не unknown")
        elif report["reasons"]:
            say(f"{name}: известный исход с причиной отказа")
        elif not passed:
            say(f"{name}: известный исход не передан в этап 1")

    if mark["used_by"] != estimated:
        say("mark: список вариантов, применивших цену, неверен")
    mine = result["difference"]
    variants = result["variants"]
    if unknown:
        if mine["status"] != "unknown" or mine["partial_minus_full"] is not None \
                or mine["stage1_call"] is not None:
            say("difference: число при неизвестном варианте")
        mirror = [dict(reason, variant=name) for name in VARIANTS
                  if variants[name]["outcome"] == "unknown"
                  for reason in variants[name]["reasons"]]
        if mine["reasons"] != mirror:
            say("difference: причины не равны причинам вариантов")
    else:
        if not any(call["difference"] for call in calls):
            say("difference: нет вызова этапа 1")
        if len(totals) == 2:
            status = next(s for s in ("unknown", "estimate", "final") if s in statuses.values())
            delta = None if status == "unknown" else _text(
                ctx.subtract(totals["partial"], totals["full"]))
            if (mine["status"], mine["partial_minus_full"]) != (status, delta):
                say("difference: не сходится с пересчётом журналов")
            wanted = [] if status != "unknown" else [{
                "code": "NO_MARK", "detail": mark["reason"],
                "text": "есть открытый остаток, а цены переоценки на отсечке нет"}]
            if mine["reasons"] != wanted:
                say("difference: причины не соответствуют статусу")
    if mine["mark_used"] != (mine["status"] == "estimate"):
        say("difference: признак применения цены неверен")
    basis = None if mode == "modeled" else {
        name: variants[name]["completeness"]["basis"] for name in VARIANTS}
    if mine["completeness"] != basis:
        say("difference: основание полноты не равно основаниям вариантов")
    if mode == "modeled":
        if as_of["visible_fills"] is not None or as_of["visible_checkpoints"] is not None:
            say("as_of: счётчики исполнений в режиме modeled")
        for name in VARIANTS:
            for execution in variants[name]["executions"]:
                if execution["id"] != "modeled:{}:{}:{}".format(
                        result["run_id"], name, execution["order_id"]) \
                        or execution["kind"] not in ("target", "stop"):
                    say(f"{name}: ID модельного исполнения не следует из запуска и заявки")
    else:
        fills = sum(e["copies"] for name in VARIANTS for e in variants[name]["executions"])
        points = sum(stream["checkpoint"]["copies"] for name in VARIANTS
                     for stream in variants[name]["remaining"]["streams"]
                     if stream["checkpoint"] is not None)
        if type(as_of["visible_fills"]) is not int or as_of["visible_fills"] < fills \
                or type(as_of["visible_checkpoints"]) is not int \
                or as_of["visible_checkpoints"] < points:
            say("as_of: видимых записей меньше, чем учтено в отчёте")


def _check_streams(result, name, report, volume_closed, over, cutoff, policy, say):
    """Потоки, сверки и блок полноты одного варианта в режиме confirmed."""
    remaining, executions = report["remaining"], report["executions"]
    streams = remaining["streams"]
    declared = result["fill_contract"]["declared_sources"]
    if [stream["source"] for stream in streams] != declared or len(set(declared)) != len(declared):
        say(f"{name}: потоки не равны объявленным источникам")
        return
    reasons = report["reasons"]
    key = [(e["ts"], e["origin"]["source"], e["seq"]) for e in executions]
    if key != sorted(key) or len(set(key)) != len(key):
        say(f"{name}: порядок строк журнала не канонический")
    for field in (lambda e: e["fill_id"], lambda e: (e["origin"]["source"], e["origin"]["record"]),
                  lambda e: (e["origin"]["source"], e["seq"])):
        if len({field(e) for e in executions}) != len(executions):
            say(f"{name}: одно исполнение учтено дважды")
    if any(e["origin"]["source"] not in declared for e in executions):
        say(f"{name}: исполнение из необъявленного источника")
    codes = [reason["code"] for reason in reasons]
    hard = [code for code in codes if code not in _SOFT_REASONS]
    gap_sources = {reason["source"] for reason in reasons if reason["code"] == "FILL_GAP"}
    bad_sources = {reason["source"] for reason in reasons
                   if reason["code"] == "CHECKPOINT_CONFLICT"}
    for stream in streams:
        source = stream["source"]
        here = f"{name}: поток {source}"
        mine = sorted((e["seq"], e["ts"]) for e in executions if e["origin"]["source"] == source)
        seqs = [seq for seq, _ in mine]
        if any(type(seq) is not int or seq < 1 for seq in seqs):
            say(here + ": номер отчёта не натуральное число")
            continue
        point = stream["checkpoint"]
        expected = ("conflict" if source in bad_sources else "gap" if source in gap_sources
                    else "no_checkpoint" if point is None else "checkpointed")
        if stream["status"] != expected:
            say(here + ": состояние не следует из причин и сверки")
        if stream["fills"] != len(seqs):
            say(here + ": число исполнений не равно журналу")
        if [ts for _, ts in mine] != sorted(ts for _, ts in mine):
            if not any(reason["code"] == "FILL_ORDER" and reason["source"] == source
                       for reason in reasons):
                say(here + ": время убывает с номером без причины FILL_ORDER")
        if stream["complete_before"] != (point["ts"] if expected == "checkpointed" else None):
            say(here + ": граница полноты не равна моменту сверки")
        if point is None:
            if (expected in ("no_checkpoint", "gap")) and (
                    stream["checkpoints"] != 0 or stream["required_count"] != 0):
                say(here + ": счётчики сверок без сверки")
        else:
            evidence = point["evidence"]
            if expected == "conflict":
                say(here + ": сверка показана при противоречии")
            if not (_is_time(point["ts"], cutoff) and _is_time(point["available_ts"], cutoff)
                    and point["ts"] <= point["available_ts"]) \
                    or type(point["count"]) is not int or point["count"] < 0:
                say(here + ": сверка не была доступна на отсечке")
                continue
            if len(evidence) != point["copies"] or not evidence \
                    or evidence[0]["available_ts"] != point["available_ts"] \
                    or [item["available_ts"] for item in evidence] != sorted(
                        item["available_ts"] for item in evidence) \
                    or any(not _is_time(item["available_ts"], cutoff) for item in evidence) \
                    or len({item["path"] for item in evidence}) != len(evidence):
                say(here + ": свидетельство сверки не сходится")
            if stream["checkpoints"] < 1 or stream["required_count"] != point["count"]:
                say(here + ": требуемое число отчётов не равно счётчику последней сверки")
            for seq, ts in mine:
                if (seq <= point["count"] and ts > point["ts"]) or (
                        seq > point["count"] and ts < point["ts"]):
                    say(here + ": исполнение противоречит показанной сверке")
        if expected in ("checkpointed", "no_checkpoint") and not hard:
            required = 0 if point is None else point["count"]
            if seqs != list(range(1, len(seqs) + 1)) or len(seqs) < required \
                    or stream["last_seq"] != (seqs[-1] if seqs else None):
                say(here + ": номера отчётов не сплошные или их меньше, чем требует сверка")
        elif stream["last_seq"] is not None and seqs and stream["last_seq"] < seqs[-1]:
            say(here + ": наибольший номер меньше учтённого")

    if codes != sorted(codes, key=_REASON_ORDER.index):
        say(f"{name}: причины не в каноническом порядке")
    if ("OVERFILL" in codes) != over:
        say(f"{name}: причина OVERFILL не соответствует объёму")
    stale = [] if (volume_closed and not hard) else _stale_sources(
        streams, cutoff, policy["max_checkpoint_age"])
    shown = [reason["sources"] for reason in reasons if reason["code"] == "COMPLETENESS_STALE"]
    if shown != ([stale] if stale else []):
        say(f"{name}: причина COMPLETENESS_STALE не следует из сверок и предела")
    wanted = _completeness(reasons, streams, [e["ts"] for e in executions], volume_closed,
                           cutoff, policy["max_checkpoint_age"])
    if report["completeness"] != wanted:
        say(f"{name}: блок полноты не следует из потоков")
    if remaining["status"] != _remaining_status(over, wanted["basis"]):
        say(f"{name}: статус остатка не следует из основания полноты")


# ------------------------------------------------------------------- вход

def replay(scenario, cutoff, *, max_mark_age=None, max_checkpoint_age=None, compare=None):
    """Воспроизвести сценарий на отсечке cutoff. Возвращает новый dict.

    scenario — dict схемы SCHEMA с обязательным fill_mode; вход не изменяется.
    max_mark_age — предел возраста цены переоценки (cutoff - ts).
    max_checkpoint_age — только для confirmed: предел возраста сверки полноты
    у КАЖДОГО объявленного источника.
    compare — функция этапа 1; по умолчанию exit_compare.compare.
    Неверный общий ввод: ReplayInputError. Ошибка внутри одного варианта
    (план, запись исполнения) делает неизвестным только этот вариант.
    """
    cutoff = _integer(cutoff, "cutoff", minimum=0)
    if max_mark_age is not None:
        max_mark_age = _integer(max_mark_age, "max_mark_age", minimum=0)
    if max_checkpoint_age is not None:
        max_checkpoint_age = _integer(max_checkpoint_age, "max_checkpoint_age", minimum=0)
    if type(scenario) is not dict:
        raise ReplayInputError("TYPE", "scenario", "нужен dict")
    if scenario.get("schema") != SCHEMA:
        raise ReplayInputError("SCHEMA", "schema", f"нужно {SCHEMA!r}")
    mode = scenario.get("fill_mode")
    if type(mode) is not str or mode not in FILL_MODES:
        raise ReplayInputError(
            "FILL_MODE", "fill_mode", "нужно явно указать 'confirmed' или 'modeled'")
    other = FILL_MODES[1 - FILL_MODES.index(mode)]
    foreign = [key for key in _MODE_KEYS[other] if key in scenario]
    if foreign:
        raise ReplayInputError(
            "MODE_FIELDS", "scenario",
            f"поля режима {other} недопустимы при fill_mode={mode}: " + ", ".join(foreign))
    if mode == "modeled" and max_checkpoint_age is not None:
        raise ReplayInputError(
            "MODE_FIELDS", "max_checkpoint_age", "сверка полноты есть только в режиме confirmed")
    _mapping(scenario, "scenario", _COMMON_KEYS + _MODE_KEYS[mode])
    run_id = _ident(scenario["run_id"], "run_id")
    side = scenario["side"]
    if type(side) is not str or side not in ("long", "short"):
        raise ReplayInputError("SIDE", "side", "нужно 'long' или 'short'")
    sign = 1 if side == "long" else -1

    ctx = _exact_context()
    qty = _number(ctx, scenario["qty"], "qty", positive=True)
    entry = _number(ctx, scenario["entry"], "entry", positive=True)
    entry_fee = _number(ctx, scenario["entry_fee"], "entry_fee", positive=False)

    models = {}
    if mode == "modeled":
        raw_rates = _mapping(scenario["fee_rates"], "fee_rates", ("target", "stop"))
        rates = {kind: _number(ctx, raw_rates[kind], f"fee_rates.{kind}", positive=False)
                 for kind in ("target", "stop")}
        raw_plans = _mapping(scenario["plans"], "plans", VARIANTS)
        for name in VARIANTS:
            try:
                orders = _plan(ctx, raw_plans[name], name, qty, sign)
                models[name] = _Modeled(ctx, name, qty, sign, rates, orders=orders)
            except ReplayInputError as error:
                models[name] = _Modeled(ctx, name, qty, sign, rates, invalid={
                    "code": "PLAN_INVALID", "path": error.path, "error": error.code,
                    "text": "план варианта отклонён: вариант не воспроизводится"})

    stream, duplicates = _price_stream(ctx, scenario["events"], cutoff)
    expected, last_ts, mark_obs, missing, known_at = 1, None, None, [], 0
    through = None          # последнее наблюдение с ценой до первой потери в потоке
    blocked_by = None       # номер более позднего наблюдения без пригодной цены

    def lose(gap):
        missing.append(gap)
        for model in models.values():
            model.stop_missing(gap)

    for obs in stream:
        known_at = max(known_at, obs["available_ts"])
        if obs["seq"] > expected:
            lose({"code": "MISSING_DATA", "from_seq": expected, "to_seq": obs["seq"] - 1,
                  "text": "наблюдения с этими номерами недоступны на отсечке"})
        expected = obs["seq"] + 1
        if obs["conflict"]:
            lose({"code": "CONFLICTING_DUPLICATE", "from_seq": obs["seq"], "to_seq": obs["seq"],
                  "text": "один номер наблюдения пришёл с разным содержимым"})
            blocked_by = obs["seq"]
            continue
        if last_ts is not None and obs["ts"] < last_ts:
            raise ReplayInputError("TS_ORDER", obs["path"] + ".ts", "ts не может убывать с ростом seq")
        last_ts = obs["ts"]
        if not obs["priced"]:
            lose({"code": "MISSING_DATA", "from_seq": obs["seq"], "to_seq": obs["seq"],
                  "text": "наблюдение без цены"})
            blocked_by = obs["seq"]
            continue
        mark_obs, blocked_by = obs, None
        if not missing:
            through = {"seq": obs["seq"], "ts": obs["ts"], "available_ts": known_at}
        for model in models.values():
            model.step(obs, known_at)

    if mark_obs is None:
        mark = {"price": None, "reason": "NO_OBSERVATION", "source": None, "age": None,
                "blocked_by_seq": blocked_by}
    else:
        age = cutoff - mark_obs["ts"]
        stale = max_mark_age is not None and age > max_mark_age
        # Позже последней цены есть видимое наблюдение без пригодной цены:
        # известно, что цена менялась, но какая она — нет. Старая не применяется.
        reason = "LATER_OBSERVATION_UNUSABLE" if blocked_by is not None else (
            "STALE" if stale else None)
        mark = {
            "price": None if reason else _text(mark_obs["last"]),
            "reason": reason,
            "source": {"seq": mark_obs["seq"], "ts": mark_obs["ts"],
                       "available_ts": mark_obs["available_ts"], "field": mark_obs["last_field"]},
            "age": age,
            "blocked_by_seq": blocked_by,
        }

    if mode == "modeled":
        reports = {name: models[name].summary(run_id) for name in VARIANTS}
        counts = {"fills": None, "checkpoints": None}
    else:
        reports, counts = _confirmed(ctx, scenario, cutoff, qty, max_checkpoint_age)

    lists = {name: reports[name].pop("_list") for name in VARIANTS}
    for name in VARIANTS:
        _annotate(ctx, reports[name], sign, qty, entry, entry_fee, lists[name] is not None)
    placeholders = [name for name in VARIANTS if lists[name] is None]

    def arguments(wanted):
        # Ровно то, что уходит в этап 1; новая копия на каждый вызов.
        return {"side": side, "qty": scenario["qty"], "entry": scenario["entry"],
                "entry_fee": scenario["entry_fee"],
                "full": [dict(item) for item in lists["full"] or []],
                "partial": [dict(item) for item in lists["partial"] or []],
                "mark": wanted}

    stage1 = _load_compare(compare)
    calls, outputs = [], []
    for name in VARIANTS:
        report = reports[name]
        known = report["outcome"] == "known"
        report["stage1_passed"] = lists[name] is not None
        report["stage1"], report["stage1_mark"], report["stage1_call"] = None, None, None
        report["stage1_mark_used"], report["stage1_scope"] = False, None
        if lists[name] is None:
            continue
        wanted = mark["price"] if known else None
        for number, call in enumerate(calls):
            if call["args"]["mark"] == wanted:
                break
        else:
            number = len(calls)
            args = arguments(wanted)
            calls.append({"args": args, "reads": [], "placeholders": list(placeholders),
                          "difference": False})
            outputs.append(stage1(**arguments(wanted)))
        calls[number]["reads"].append(name)
        report["stage1"] = outputs[number][name]
        report["stage1_mark"] = wanted
        report["stage1_call"] = number
        report["stage1_mark_used"] = report["stage1"]["status"] == "estimate"
        report["stage1_scope"] = "all_executions" if known else "undisputed_only"
        if not known and report["stage1"]["status"] != "unknown":
            raise AssertionError("неизвестный исход получил числовую оценку")
        if report["stage1"]["remaining_qty"] != report["remaining"]["qty"]:
            raise AssertionError("остаток этапа 1 разошёлся с журналом остатка")

    if all(reports[name]["outcome"] == "known" for name in VARIANTS):
        number = reports["full"]["stage1_call"]
        calls[number]["difference"] = True
        difference = dict(outputs[number]["difference"], reasons=[], stage1_call=number)
        if difference["status"] == "unknown":
            difference["reasons"].append({
                "code": "NO_MARK", "detail": mark["reason"],
                "text": "есть открытый остаток, а цены переоценки на отсечке нет"})
    else:
        difference = {
            "status": "unknown", "partial_minus_full": None,
            "reasons": [dict(reason, variant=name) for name in VARIANTS
                        if reports[name]["outcome"] == "unknown"
                        for reason in reports[name]["reasons"]],
            "stage1_call": None,
        }
    difference["mark_used"] = difference["status"] == "estimate"
    difference["completeness"] = None if mode == "modeled" else {
        name: reports[name]["completeness"]["basis"] for name in VARIANTS}
    difference["fill_mode"] = mode
    mark["used_by"] = [name for name in VARIANTS if reports[name]["stage1_mark_used"]]
    return {
        "schema": RESULT_SCHEMA,
        "fill_mode": mode,
        "run_id": run_id,
        "cutoff": cutoff,
        "policy": {"max_mark_age": max_mark_age, "max_checkpoint_age": max_checkpoint_age},
        "position": {"side": side, "qty": scenario["qty"], "entry": scenario["entry"],
                     "entry_fee": scenario["entry_fee"]},
        "fill_contract": None if mode == "modeled" else {
            "stream": "variant+source", "sources": "disjoint_additive",
            "declared_sources": list(scenario["fill_sources"])},
        "as_of": {"visible_events": len(stream), "last_seq": expected - 1 if stream else None,
                  "missing": missing, "duplicates": duplicates,
                  "events_through": through,
                  "visible_fills": counts["fills"],
                  "visible_checkpoints": counts["checkpoints"]},
        "mark": mark,
        "stage1_calls": calls,
        "variants": reports,
        "difference": difference,
    }
```

## test_replay.py

```python
import copy
import decimal
import json
import random
import unittest
from fractions import Fraction

from exit_compare import compare
from replay import FILL_MODES, RESULT_SCHEMA, SCHEMA, ReplayInputError, replay, reproduce

SOURCE = "synthetic-ledger"


def tick(seq, price, available=None):
    return {"seq": seq, "ts": seq * 10,
            "available_ts": seq * 10 if available is None else available,
            "type": "tick", "price": price}


def bar(seq, low, high, close, available=None):
    return {"seq": seq, "ts": seq * 10,
            "available_ts": seq * 10 if available is None else available,
            "type": "bar", "low": low, "high": high, "close": close}


def order(order_id, kind, qty, price, priority=0):
    return {"order_id": order_id, "kind": kind, "priority": priority, "qty": qty, "price": price}


def modeled(events, side="long", full=None, partial=None):
    up = side == "long"
    return {
        "schema": SCHEMA, "fill_mode": "modeled", "run_id": "syn-" + side, "side": side,
        "qty": "2", "entry": "100", "entry_fee": "0.1",
        "fee_rates": {"target": "0.0002", "stop": "0.0005"},
        "plans": {
            "full": full if full is not None else [
                order("FT", "target", "2", "120" if up else "80"),
                order("FS", "stop", "2", "90" if up else "110")],
            "partial": partial if partial is not None else [
                order("PT1", "target", "1", "110" if up else "90"),
                order("PT2", "target", "1", "120" if up else "80"),
                order("PS", "stop", "2", "90" if up else "110")],
        },
        "events": events,
    }


def fill(variant, fill_id, seq, qty, price, fee, ts, available=None, source=SOURCE):
    return {"variant": variant, "fill_id": fill_id, "seq": seq,
            "origin": {"source": source, "record": "row-" + fill_id},
            "qty": qty, "price": price, "fee": fee, "ts": ts,
            "available_ts": ts if available is None else available}


def checkpoint(variant, count, ts, available=None, source=SOURCE):
    return {"variant": variant, "source": source, "count": count, "ts": ts,
            "available_ts": ts if available is None else available}


def confirmed(fills, events=None, checkpoints=(), side="long", qty="2", entry="100",
              entry_fee="0.1"):
    return {
        "schema": SCHEMA, "fill_mode": "confirmed", "run_id": "syn-" + side, "side": side,
        "qty": qty, "entry": entry, "entry_fee": entry_fee,
        "events": PRICES if events is None else events,
        "fill_sources": [SOURCE], "fills": list(fills), "fill_checkpoints": list(checkpoints),
    }


PRICES = [tick(1, "105"), tick(2, "111"), tick(3, "121")]
F1 = fill("full", "F1", 1, "2", "120", "0.048", 30)
P1 = fill("partial", "P1", 1, "1", "110", "0.022", 20)
P2 = fill("partial", "P2", 2, "1", "120", "0.024", 30)


def ids(report):
    return [e["id"] for e in report["executions"]]


def codes(report):
    return [r["code"] for r in report["reasons"]]


def net(report):
    return report["stage1"]["total_net"]


class Modes(unittest.TestCase):
    def test_mode_is_mandatory_and_exclusive(self):
        for mutate, code in [
            (lambda s: s.pop("fill_mode"), "FILL_MODE"),
            (lambda s: s.update(fill_mode="auto"), "FILL_MODE"),
            (lambda s: s.update(fills=[]), "MODE_FIELDS"),
            (lambda s: s.update(fill_sources=[SOURCE]), "MODE_FIELDS"),
        ]:
            scenario = modeled(PRICES)
            mutate(scenario)
            with self.assertRaises(ReplayInputError) as caught:
                replay(scenario, 30)
            self.assertEqual(caught.exception.code, code)
        for key in ("plans", "fee_rates"):
            scenario = confirmed([F1])
            scenario[key] = {}
            with self.assertRaises(ReplayInputError) as caught:
                replay(scenario, 30)
            self.assertEqual(caught.exception.code, "MODE_FIELDS")
        with self.assertRaises(ReplayInputError) as caught:
            replay(modeled(PRICES), 30, max_checkpoint_age=5)
        self.assertEqual(caught.exception.code, "MODE_FIELDS")

    def test_same_amounts_but_results_cannot_be_confused(self):
        first = replay(modeled(PRICES), 30)
        second = replay(confirmed([F1, P1, P2]), 30)
        # Одинаковая экономика: числа совпадают, пометки режима — нет.
        self.assertEqual(first["difference"]["partial_minus_full"], "-9.998")
        self.assertEqual(second["difference"]["partial_minus_full"], "-9.998")
        for out, mode, basis, prefix, status in [
                (first, "modeled", "modeled_from_price", "modeled:", "modeled"),
                (second, "confirmed", "confirmed_report", "confirmed:", "closed")]:
            self.assertEqual(out["schema"], RESULT_SCHEMA)
            self.assertEqual(out["fill_mode"], mode)
            self.assertEqual(out["difference"]["fill_mode"], mode)
            for name in ("full", "partial"):
                report = out["variants"][name]
                self.assertEqual(report["fill_mode"], mode)
                self.assertEqual(report["remaining"]["status"], status)
                for entry in report["executions"] + report["remaining"]["ledger"]:
                    self.assertEqual(entry["basis"], basis)
                    self.assertTrue(entry["id"].startswith(prefix))
                for entry in out["stage1_calls"][0]["args"][name]:
                    self.assertTrue(entry["id"].startswith(prefix))
        self.assertNotEqual(first, second)
        self.assertEqual(FILL_MODES, ("confirmed", "modeled"))

    def test_prices_never_change_remaining_in_confirmed_mode(self):
        wild = [tick(1, "500"), bar(2, "1", "900", "100"), tick(3, "121")]
        out = replay(confirmed([P1], events=wild), 30)
        self.assertEqual(out["variants"]["full"]["remaining"],
                         {"qty": "2", "status": "reported_only",
                          "opening": {"qty": "2", "realized_gross": "0", "fees": "0.1"},
                          "streams": [{"source": SOURCE, "status": "no_checkpoint",
                                       "complete_before": None, "fills": 0, "last_seq": None,
                                       "required_count": 0, "checkpoints": 0, "checkpoint": None}],
                          "ledger": []})
        self.assertEqual(out["variants"]["full"]["executions"], [])
        self.assertEqual(out["variants"]["partial"]["remaining"]["qty"], "1")
        # В модельном режиме те же цены закрыли бы обе позиции.
        self.assertEqual(replay(modeled(wild), 30)["variants"]["full"]["remaining"]["qty"], "0")


class ConfirmedFills(unittest.TestCase):
    def test_final_and_ledger(self):
        out = replay(confirmed([F1, P1, P2]), 30)
        full, part = out["variants"]["full"], out["variants"]["partial"]
        self.assertEqual((full["outcome"], part["outcome"]), ("known", "known"))
        self.assertEqual((net(full), net(part)), ("39.852", "29.854"))
        self.assertEqual(out["difference"], {
            "status": "final", "partial_minus_full": "-9.998", "reasons": [],
            "stage1_call": 0, "mark_used": False, "fill_mode": "confirmed",
            "completeness": {"full": "volume_closed", "partial": "volume_closed"}})
        self.assertEqual(part["executions"][0], {
            "id": "confirmed:P1", "basis": "confirmed_report", "fill_id": "P1",
            "origin": {"source": SOURCE, "record": "row-P1"}, "seq": 1,
            "qty": "1", "price": "110", "fee": "0.022", "ts": 20, "available_ts": 20,
            "copies": 1})
        self.assertEqual(part["remaining"]["ledger"], [
            {"id": "confirmed:P1", "basis": "confirmed_report", "qty": "1", "remaining_after": "1",
             "price": "110", "fee": "0.022", "gross": "10", "realized_gross_after": "10",
             "fees_after": "0.122", "stage1_index": 0,
             "known_at": 20,
             "data": {"origin": {"source": SOURCE, "record": "row-P1"}, "fill_seq": 1, "ts": 20,
                      "path": "fills[1]", "available_ts": 20, "cross_source_tie": False,
                      "evidence": [{"path": "fills[1]", "available_ts": 20}]}},
            {"id": "confirmed:P2", "basis": "confirmed_report", "qty": "1", "remaining_after": "0",
             "price": "120", "fee": "0.024", "gross": "20", "realized_gross_after": "30",
             "fees_after": "0.146", "stage1_index": 1,
             "known_at": 30,
             "data": {"origin": {"source": SOURCE, "record": "row-P2"}, "fill_seq": 2, "ts": 30,
                      "path": "fills[2]", "available_ts": 30, "cross_source_tie": False,
                      "evidence": [{"path": "fills[2]", "available_ts": 30}]}}])
        self.assertEqual(out["as_of"]["visible_fills"], 3)

    def test_estimate_before_later_fills(self):
        out = replay(confirmed([F1, P1, P2]), 25)
        self.assertEqual(net(out["variants"]["full"]), "21.9")
        self.assertEqual(net(out["variants"]["partial"]), "20.878")
        self.assertEqual(out["difference"]["status"], "estimate")
        self.assertEqual(out["difference"]["partial_minus_full"], "-1.022")

    def test_short(self):
        fills = [fill("full", "F1", 1, "2", "80", "0.032", 30),
                 fill("partial", "P1", 1, "1", "90", "0.018", 20),
                 fill("partial", "P2", 2, "1", "80", "0.016", 30)]
        out = replay(confirmed(fills, side="short"), 30)
        self.assertEqual(net(out["variants"]["full"]), "39.868")
        self.assertEqual(net(out["variants"]["partial"]), "29.866")
        self.assertEqual(out["difference"]["partial_minus_full"], "-10.002")

    def test_late_delivery_in_the_middle_is_a_gap_then_recovers(self):
        late = [F1, dict(P1, available_ts=70), P2]
        out = replay(confirmed(late), 30)
        full, part = out["variants"]["full"], out["variants"]["partial"]
        self.assertEqual(codes(part), ["FILL_GAP"])
        self.assertEqual(part["reasons"][0]["missing_seq"], [[1, 1]])
        self.assertEqual(ids(part), ["confirmed:P2"])
        self.assertEqual((part["remaining"]["qty"], part["remaining"]["status"]),
                         ("1", "upper_bound"))
        self.assertEqual(part["stage1"]["status"], "unknown")
        self.assertEqual(part["stage1"]["realized_gross"], "20")
        self.assertIsNone(net(part))
        self.assertIsNone(part["stage1_mark"])
        # Другая альтернатива определена и сохранена.
        self.assertEqual((full["outcome"], full["stage1"]["status"], net(full)),
                         ("known", "final", "39.852"))
        self.assertEqual(out["difference"]["status"], "unknown")
        self.assertEqual(out["difference"]["reasons"][0]["variant"], "partial")
        self.assertEqual(replay(confirmed(late), 69), out | {"cutoff": 69, "mark": dict(
            out["mark"], age=39)})
        recovered = replay(confirmed(late), 70)
        self.assertEqual(recovered["difference"]["partial_minus_full"], "-9.998")
        self.assertEqual(recovered["variants"]["partial"]["executions"][0]["available_ts"], 70)

    def test_late_delivery_at_the_tail_needs_a_checkpoint(self):
        late = [F1, P1, dict(P2, available_ts=70)]
        blind = replay(confirmed(late), 30)["variants"]["partial"]
        self.assertEqual((blind["outcome"], blind["remaining"]["qty"]), ("known", "1"))
        self.assertIsNone(blind["completeness"]["complete_before"])
        seen = replay(confirmed(late, checkpoints=[checkpoint("partial", 2, 30)]), 30)
        part = seen["variants"]["partial"]
        self.assertEqual(codes(part), ["FILL_GAP"])
        self.assertEqual(part["reasons"][0]["missing_seq"], [[2, 2]])
        self.assertEqual(seen["variants"]["full"]["outcome"], "known")
        earlier = replay(confirmed(late, checkpoints=[checkpoint("partial", 1, 25)]), 30)
        part = earlier["variants"]["partial"]
        self.assertEqual(part["outcome"], "known")
        self.assertEqual(part["completeness"]["complete_before"], 25)
        self.assertEqual(part["remaining"]["streams"][0]["checkpoint"], {
            "ts": 25, "count": 1, "available_ts": 25, "copies": 1,
            "evidence": [{"path": "fill_checkpoints[0]", "available_ts": 25}]})

    def test_checkpoint_age_rule(self):
        scenario = confirmed([F1, P1, P2], checkpoints=[checkpoint("partial", 2, 30)])
        out = replay(scenario, 40, max_checkpoint_age=10)
        # Этап 4: объём входа закрыт бесспорными отчётами — сверка не нужна ни
        # варианту без сверки (full), ни варианту с устаревшей (partial).
        for cutoff in (40, 41):
            out = replay(scenario, cutoff, max_checkpoint_age=10)
            for name in ("full", "partial"):
                report = out["variants"][name]
                self.assertEqual((report["outcome"], report["completeness"]["basis"],
                                  report["completeness"]["policy_met"]),
                                 ("known", "volume_closed", True))
            self.assertEqual(out["difference"]["partial_minus_full"], "-9.998")
        # Пока остаток открыт, правило возраста действует как раньше.
        scenario = confirmed([F1, P1], checkpoints=[checkpoint("partial", 1, 30)])
        out = replay(scenario, 40, max_checkpoint_age=10)
        self.assertEqual(out["variants"]["partial"]["outcome"], "known")
        self.assertEqual(out["variants"]["full"]["outcome"], "known")
        out = replay(scenario, 41, max_checkpoint_age=10)
        part = out["variants"]["partial"]
        self.assertEqual(codes(part), ["COMPLETENESS_STALE"])
        self.assertEqual(part["reasons"][0]["sources"], [{"source": SOURCE, "age": 11}])
        self.assertEqual((part["stage1"]["status"], net(part), part["stage1_mark"]),
                         ("unknown", None, None))
        nothing = replay(confirmed([F1]), 41, max_checkpoint_age=10)["variants"]["partial"]
        self.assertEqual(nothing["reasons"][0]["sources"], [{"source": SOURCE, "age": None}])

    def test_exact_repeat_counts_once(self):
        base = replay(confirmed([F1, P1, P2]), 30)
        again = replay(confirmed([F1, P1, P2, dict(P1, available_ts=28),
                                  dict(P1, qty="1.0", price="110.00")]), 30)
        part = again["variants"]["partial"]
        self.assertEqual(part["executions"][0]["copies"], 3)
        self.assertEqual(part["executions"][0]["available_ts"], 20)
        self.assertEqual(part["stage1"], base["variants"]["partial"]["stage1"])
        self.assertEqual(again["difference"], base["difference"])
        self.assertEqual(again["stage1_calls"], base["stage1_calls"])

    def test_repeat_with_other_content_is_not_counted(self):
        out = replay(confirmed([F1, P1, P2, dict(P1, qty="2")]), 30)
        part = out["variants"]["partial"]
        self.assertEqual(codes(part), ["FILL_CONFLICT"])
        self.assertEqual(part["reasons"][0]["paths"], ["fills[1]", "fills[3]"])
        self.assertEqual(ids(part), ["confirmed:P2"])
        self.assertEqual(part["remaining"]["status"], "upper_bound")
        self.assertEqual(net(out["variants"]["full"]), "39.852")
        self.assertEqual(reproduce(out), [])

    def test_same_id_in_two_variants_spoils_both(self):
        out = replay(confirmed([F1, P1, dict(P2, fill_id="F1")]), 30)
        self.assertEqual(codes(out["variants"]["full"]), ["FILL_CONFLICT"])
        self.assertEqual(codes(out["variants"]["partial"]), ["FILL_CONFLICT"])
        self.assertEqual(ids(out["variants"]["partial"]), ["confirmed:P1"])

    def test_same_seq_for_two_ids(self):
        out = replay(confirmed([F1, P1, dict(P2, seq=1)]), 30)
        part = out["variants"]["partial"]
        self.assertEqual(codes(part), ["FILL_CONFLICT"])
        self.assertEqual(part["reasons"][0]["fill_ids"], ["P1", "P2"])
        self.assertEqual(part["executions"], [])
        self.assertEqual(out["variants"]["full"]["outcome"], "known")

    def test_undeclared_origin(self):
        out = replay(confirmed([F1, P1, fill("partial", "P2", 2, "1", "120", "0.024", 30,
                                             source="somewhere")]), 30)
        part = out["variants"]["partial"]
        self.assertEqual(codes(part), ["ORIGIN_UNDECLARED"])
        self.assertEqual(part["reasons"][0]["source"], "somewhere")
        self.assertEqual(ids(part), ["confirmed:P1"])
        self.assertEqual(out["variants"]["full"]["stage1"]["status"], "final")

    def test_invalid_record_spoils_only_its_variant(self):
        for bad, error in [(dict(P2, price="-1"), "FORMAT"), (dict(P2, qty=1), "TYPE"),
                           (dict(P2, extra=1), "FIELDS"), (dict(P2, ts=31), "AVAILABILITY"),
                           (dict(P2, fill_id="a b"), "ID_FORMAT"), (dict(P2, qty="0"), "RANGE")]:
            out = replay(confirmed([F1, P1, bad]), 30)
            part = out["variants"]["partial"]
            self.assertEqual(part["reasons"][0]["code"], "FILL_INVALID")
            self.assertEqual(part["reasons"][0]["error"], error)
            self.assertEqual(ids(part), ["confirmed:P1"])
            self.assertEqual(net(out["variants"]["full"]), "39.852")
            self.assertEqual(reproduce(out), [])

    def test_record_without_variant_is_refused(self):
        for bad in (dict(P2, variant="both"), {"available_ts": 1}):
            with self.assertRaises(ReplayInputError) as caught:
                replay(confirmed([F1, bad]), 30)
            self.assertEqual(caught.exception.code, "VARIANT")

    def test_overfill(self):
        out = replay(confirmed([F1, P1, P2, fill("partial", "P3", 3, "0.5", "125", "0.01", 30)]), 30)
        part = out["variants"]["partial"]
        self.assertEqual(codes(part), ["OVERFILL"])
        self.assertEqual(part["reasons"][0]["confirmed_qty"], "2.5")
        self.assertEqual(part["remaining"]["qty"], None)
        self.assertEqual(part["remaining"]["status"], "unknown")
        self.assertEqual((part["stage1_passed"], part["stage1"]), (False, None))
        self.assertEqual(out["stage1_calls"][0]["args"]["partial"], [])
        self.assertEqual(out["stage1_calls"][0]["placeholders"], ["partial"])
        self.assertEqual(out["stage1_calls"][0]["reads"], ["full"])
        self.assertEqual(net(out["variants"]["full"]), "39.852")
        self.assertEqual(out["difference"]["status"], "unknown")

    def test_full_contract_of_stage1(self):
        out = replay(confirmed([fill("full", "F1", 1, "1", "120", "0.024", 30), P1, P2]), 30)
        full = out["variants"]["full"]
        self.assertEqual(codes(full), ["STAGE1_FULL_CONTRACT"])
        self.assertEqual((full["remaining"]["qty"], full["remaining"]["status"]),
                         ("1", "reported_only"))
        self.assertIsNone(full["stage1"])
        self.assertEqual(net(out["variants"]["partial"]), "29.854")
        two = replay(confirmed([fill("full", "F1", 1, "1", "120", "0.024", 30),
                                fill("full", "F2", 2, "1", "121", "0.024", 30)]), 30)
        self.assertEqual(codes(two["variants"]["full"]), ["STAGE1_FULL_CONTRACT"])
        self.assertEqual(two["variants"]["full"]["remaining"]["qty"], "0")

    def test_checkpoint_conflicts(self):
        cases = [
            [checkpoint("partial", 2, 30), checkpoint("partial", 1, 35)],
            [checkpoint("partial", 2, 25)],          # P2 исполнен в 30, а учтён к 25
            [checkpoint("partial", 1, 35)],          # P2 исполнен в 30, а к 35 не учтён
        ]
        for points in cases:
            out = replay(confirmed([F1, P1, P2], checkpoints=points), 40)
            part = out["variants"]["partial"]
            self.assertEqual(codes(part), ["CHECKPOINT_CONFLICT"], points)
            self.assertIsNone(part["completeness"]["complete_before"])
            self.assertEqual(out["variants"]["full"]["outcome"], "known")
        out = replay(confirmed([F1, P1, P2], checkpoints=[
            checkpoint("partial", 2, 30, source="somewhere"), dict(checkpoint("full", 1, 30), count=-1)]), 40)
        self.assertEqual(codes(out["variants"]["partial"]), ["ORIGIN_UNDECLARED"])
        self.assertEqual(codes(out["variants"]["full"]), ["FILL_INVALID"])

    def test_order_of_records_does_not_matter(self):
        records = [F1, P1, P2, dict(P1, available_ts=28)]
        base = replay(confirmed(records, checkpoints=[checkpoint("partial", 2, 30)]), 30)
        rng = random.Random(7)
        for _ in range(20):
            mixed = records[:]
            rng.shuffle(mixed)
            events = PRICES[:]
            rng.shuffle(events)
            out = replay(confirmed(mixed, events=events,
                                   checkpoints=[checkpoint("partial", 2, 30)]), 30)
            for name in ("full", "partial"):
                self.assertEqual(out["variants"][name]["stage1"], base["variants"][name]["stage1"])
                self.assertEqual(ids(out["variants"][name]), ids(base["variants"][name]))
            self.assertEqual(out["difference"], base["difference"])
            self.assertEqual(out["mark"], base["mark"])

    def test_invisible_records_are_not_read(self):
        base = replay(confirmed([F1, P1]), 25)
        junk = [{"available_ts": 26}, {"available_ts": 99, "variant": 5, "qty": object()}]
        scenario = confirmed([F1, P1] + junk, checkpoints=[{"available_ts": 26, "count": "x"}])
        out = replay(scenario, 25)
        self.assertEqual(out, base)
        other = replay(confirmed([F1, P1, dict(P2, qty="0.5", price="1", available_ts=26)]), 25)
        self.assertEqual(other, base)


class ModeledFills(unittest.TestCase):
    def test_target_path_final(self):
        out = replay(modeled(PRICES), 30)
        full, part = out["variants"]["full"], out["variants"]["partial"]
        self.assertEqual(ids(full), ["modeled:syn-long:full:FT"])
        self.assertEqual(ids(part), ["modeled:syn-long:partial:PT1", "modeled:syn-long:partial:PT2"])
        self.assertEqual([e["fee"] for e in part["executions"]], ["0.022", "0.024"])
        self.assertEqual((net(full), net(part)), ("39.852", "29.854"))
        self.assertEqual(part["remaining"]["ledger"], [
            {"id": "modeled:syn-long:partial:PT1", "basis": "modeled_from_price", "qty": "1",
             "price": "110", "fee": "0.022", "gross": "10", "realized_gross_after": "10",
             "fees_after": "0.122", "stage1_index": 0,
             "remaining_after": "1", "known_at": 20,
             "data": {"events_seq": [2, 2], "known_at": 20}},
            {"id": "modeled:syn-long:partial:PT2", "basis": "modeled_from_price", "qty": "1",
             "price": "120", "fee": "0.024", "gross": "20", "realized_gross_after": "30",
             "fees_after": "0.146", "stage1_index": 1,
             "remaining_after": "0", "known_at": 30,
             "data": {"events_seq": [3, 3], "known_at": 30}}])

    def test_stop_path_and_tick_beyond_stop(self):
        out = replay(modeled([tick(1, "111"), tick(2, "89")]), 20)
        full, part = out["variants"]["full"], out["variants"]["partial"]
        self.assertEqual(full["executions"][0]["price"], "89")
        self.assertEqual(net(full), "-22.189")
        self.assertEqual(net(part), "-1.1665")
        self.assertEqual(out["difference"]["partial_minus_full"], "21.0225")

    def test_short(self):
        out = replay(modeled([tick(1, "89"), tick(2, "79")], side="short"), 20)
        self.assertEqual(net(out["variants"]["full"]), "39.868")
        self.assertEqual(net(out["variants"]["partial"]), "29.866")
        stop = replay(modeled([bar(1, "95", "111", "100")], side="short"), 10)
        self.assertEqual(stop["variants"]["full"]["executions"][0]["price"], "110")
        self.assertEqual(net(stop["variants"]["full"]), "-20.21")
        touch = replay(modeled([tick(1, "90")], side="short"), 10)
        self.assertEqual(codes(touch["variants"]["partial"]), ["TOUCH_UNCONFIRMED"])

    def test_touch_then_trade_through(self):
        out = replay(modeled([tick(1, "105"), tick(2, "110")]), 20)
        part = out["variants"]["partial"]
        self.assertEqual(codes(part), ["TOUCH_UNCONFIRMED"])
        self.assertEqual(len(part["possible"]), 2)
        self.assertIsNone(net(part))
        self.assertEqual(net(out["variants"]["full"]), "19.9")
        later = replay(modeled([tick(1, "105"), tick(2, "110"), tick(3, "111")]), 30)
        part = later["variants"]["partial"]
        self.assertEqual(part["outcome"], "known")
        self.assertEqual([r["code"] for r in part["resolved"]], ["TOUCH_UNCONFIRMED"])
        self.assertEqual((part["executions"][0]["first_seq"], part["executions"][0]["confirmed_seq"]),
                         (2, 3))

    def test_target_and_stop_in_one_bar(self):
        out = replay(modeled([bar(1, "89", "121", "100")]), 10)
        full, part = out["variants"]["full"], out["variants"]["partial"]
        self.assertEqual(codes(full), ["ORDER_AMBIGUOUS"])
        self.assertEqual(len(part["possible"]), 3)
        # Бесспорных исполнений нет: пустой список передан в этап 1 по-настоящему.
        self.assertEqual(out["stage1_calls"][0]["args"]["full"], [])
        self.assertEqual(out["stage1_calls"][0]["placeholders"], [])
        self.assertEqual(full["stage1_scope"], "undisputed_only")
        self.assertIsNone(out["difference"]["partial_minus_full"])
        only = replay(modeled([bar(1, "90", "111", "100")]), 10)
        self.assertEqual(only["variants"]["full"]["outcome"], "known")
        self.assertEqual(net(only["variants"]["full"]), "-20.19")
        self.assertEqual(codes(only["variants"]["partial"]), ["ORDER_AMBIGUOUS"])

    def test_missing_price_data(self):
        events = [tick(1, "111"), tick(2, "121", available=100), tick(3, "115")]
        out = replay(modeled(events), 50)
        self.assertEqual(codes(out["variants"]["full"]), ["MISSING_DATA"])
        self.assertEqual(ids(out["variants"]["partial"]), ["modeled:syn-long:partial:PT1"])
        self.assertEqual(out["variants"]["partial"]["remaining"]["status"], "upper_bound")
        back = replay(modeled(events), 100)
        self.assertEqual(back["difference"]["partial_minus_full"], "-9.998")
        # Исполнение по наблюдению 2 стало известно только в 100.
        self.assertEqual(back["variants"]["full"]["executions"][0]["known_at"], 100)
        self.assertEqual(back["variants"]["partial"]["executions"][0]["known_at"], 10)
        gone = replay(modeled([tick(1, "105"), bar(2, "80", "85", "82")]), 20)
        self.assertEqual(codes(gone["variants"]["full"]), ["STOP_PRICE_UNOBSERVED"])
        after = replay(modeled([tick(1, "111"), tick(2, "121"), tick(3, None), tick(5, "60")]), 50)
        self.assertEqual(len(after["as_of"]["missing"]), 2)
        self.assertEqual(after["difference"]["status"], "final")

    def test_event_order_and_repeats(self):
        base = replay(modeled(PRICES), 40)
        rng = random.Random(11)
        for _ in range(10):
            events = PRICES + [dict(PRICES[1], available_ts=35), dict(PRICES[2], price="121.0")]
            rng.shuffle(events)
            out = replay(modeled(events), 40)
            self.assertEqual(out["variants"], base["variants"])
            self.assertEqual(out["difference"], base["difference"])
            self.assertEqual(out["as_of"]["duplicates"], [
                {"seq": 2, "copies": 2, "identical": True},
                {"seq": 3, "copies": 2, "identical": True}])

    def test_conflicting_repeat_of_observation(self):
        events = [tick(1, "111"), tick(2, "115"), dict(tick(2, "89"), available_ts=25), tick(3, "121")]
        early = replay(modeled(events), 20)
        self.assertEqual(early["as_of"]["missing"], [])
        out = replay(modeled(events), 30)
        self.assertEqual([(g["code"], g["from_seq"]) for g in out["as_of"]["missing"]],
                         [("CONFLICTING_DUPLICATE", 2)])
        self.assertEqual(out["variants"]["full"]["reasons"][0]["code"], "CONFLICTING_DUPLICATE")
        self.assertEqual(ids(out["variants"]["partial"]), ["modeled:syn-long:partial:PT1"])
        self.assertEqual(out["mark"]["price"], "121")
        self.assertIsNone(out["variants"]["partial"]["stage1_mark"])
        closed = [tick(1, "121"), tick(2, "115"), tick(2, "89")]
        self.assertEqual(replay(modeled(closed), 20)["difference"]["status"], "final")

    def test_invalid_plan_spoils_only_its_variant(self):
        for bad, error in [
            ([order("PT1", "target", "3", "110")], "OVERSELL"),
            ([order("PT1", "target", "1", "110"), order("PS", "stop", "2", "110")], "PLAN_SIDES"),
            ([order("PT1", "limit", "1", "110")], "KIND"),
            ([order("A", "target", "1", "110"), order("A", "target", "1", "111")], "ID_DUPLICATE"),
            ([{"order_id": "A", "kind": "target", "qty": "1", "price": "110"}], "MISSING"),
        ]:
            out = replay(modeled(PRICES, partial=bad), 30)
            part = out["variants"]["partial"]
            self.assertEqual(codes(part), ["PLAN_INVALID"])
            self.assertEqual(part["reasons"][0]["error"], error)
            self.assertEqual((part["stage1"], part["remaining"]["qty"]), (None, None))
            self.assertEqual(net(out["variants"]["full"]), "39.852")
            self.assertEqual(out["difference"]["status"], "unknown")
            self.assertEqual(reproduce(out), [])
        out = replay(modeled(PRICES, full=[order("FT", "target", "1", "120")]), 30)
        self.assertEqual(out["variants"]["full"]["reasons"][0]["error"], "FULL_QTY")
        self.assertEqual(net(out["variants"]["partial"]), "29.854")


class EqualPriority(unittest.TestCase):
    def test_tie_changes_volume(self):
        plan = [order("A", "target", "1", "110"), order("B", "target", "2", "110")]
        out = replay(modeled([tick(1, "111")], partial=plan), 10)
        part = out["variants"]["partial"]
        self.assertEqual(codes(part), ["EQUAL_PRIORITY"])
        self.assertEqual(part["reasons"][0]["orders"], ["A", "B"])
        self.assertEqual(part["executions"], [])
        branches = sorted(sorted((e["id"].rsplit(":", 1)[1], e["qty"]) for e in branch)
                          for branch in part["possible"])
        self.assertEqual(branches, [[("A", "1"), ("B", "1")], [("B", "2")]])
        self.assertIsNone(net(part))
        self.assertEqual(out["variants"]["full"]["outcome"], "known")

    def test_priority_decides_and_list_position_does_not(self):
        for plan in ([order("A", "target", "1", "110", 0), order("B", "target", "2", "110", 1)],
                     [order("B", "target", "2", "110", 1), order("A", "target", "1", "110", 0)]):
            part = replay(modeled([tick(1, "111")], partial=plan), 10)["variants"]["partial"]
            self.assertEqual(part["outcome"], "known")
            self.assertEqual(sorted((e["order_id"], e["qty"]) for e in part["executions"]),
                             [("A", "1"), ("B", "1")])
        plan = [order("A", "target", "1", "110", 5), order("B", "target", "2", "110", 1)]
        part = replay(modeled([tick(1, "111")], partial=plan), 10)["variants"]["partial"]
        self.assertEqual([(e["order_id"], e["qty"]) for e in part["executions"]], [("B", "2")])

    def test_tie_changes_only_id(self):
        plan = [order("A", "target", "2", "120"), order("B", "target", "2", "120")]
        out = replay(modeled([tick(1, "121")], full=plan), 10)
        full = out["variants"]["full"]
        self.assertEqual(codes(full), ["EQUAL_PRIORITY"])
        self.assertEqual(sorted(b[0]["id"] for b in full["possible"]),
                         ["modeled:syn-long:full:A", "modeled:syn-long:full:B"])
        call = out["stage1_calls"][full["stage1_call"]]
        self.assertEqual((call["args"]["full"], call["args"]["mark"], call["reads"]), ([], None, ["full"]))
        self.assertEqual(full["stage1"]["status"], "unknown")

    def test_tie_without_consequence_is_not_a_refusal(self):
        plan = [order("A", "target", "1", "110"), order("B", "target", "1", "110")]
        part = replay(modeled([tick(1, "111")], partial=plan), 10)["variants"]["partial"]
        self.assertEqual((part["outcome"], part["reasons"], part["resolved"]), ("known", [], []))
        self.assertEqual(part["remaining"]["qty"], "0")

    def test_many_ties_are_bounded(self):
        # Восемь равных заявок, объёма хватает всем: порядок не важен, отказа нет.
        plan = [order("T%d" % n, "target", "0.25", "110") for n in range(8)]
        part = replay(modeled([tick(1, "111")], partial=plan), 10)["variants"]["partial"]
        self.assertEqual((part["outcome"], part["remaining"]["qty"]), ("known", "0"))
        self.assertEqual(len(part["executions"]), 8)
        # Объёма не хватает, перестановок 8! — перебор не выполняется, явный отказ.
        plan = [order("T%d" % n, "target", "0.3", "110") for n in range(8)]
        out = replay(modeled([tick(1, "111"), tick(2, "121")], partial=plan), 20)
        part = out["variants"]["partial"]
        self.assertEqual(codes(part), ["EQUAL_PRIORITY"])
        self.assertEqual(part["reasons"][0]["seq"], 1)
        self.assertEqual(len(part["reasons"][0]["orders"]), 8)
        self.assertEqual(part["executions"], [])
        self.assertEqual(net(out["variants"]["full"]), "39.852")
        self.assertEqual(reproduce(out), [])
        # Пять равных заявок (120 порядков) ещё перебираются.
        plan = [order("T%d" % n, "target", "0.5", "110") for n in range(5)]
        part = replay(modeled([tick(1, "111")], partial=plan), 10)["variants"]["partial"]
        self.assertEqual(codes(part), ["EQUAL_PRIORITY"])
        self.assertEqual(len(part["possible"]), 5)

    def test_tied_stops_long_and_short(self):
        for side, stop, price in (("long", "90", "89"), ("short", "110", "111")):
            plan = [order("S1", "stop", "1", stop), order("S2", "stop", "2", stop)]
            part = replay(modeled([tick(1, price)], side=side, partial=plan), 10)["variants"]["partial"]
            self.assertEqual(codes(part), ["EQUAL_PRIORITY"])
            self.assertEqual(len(part["possible"]), 2)

    def test_nearer_level_first_regardless_of_priority(self):
        plan = [order("FAR", "target", "2", "115", 0), order("NEAR", "target", "1", "110", 9)]
        part = replay(modeled([tick(1, "116")], partial=plan), 10)["variants"]["partial"]
        self.assertEqual([(e["order_id"], e["qty"]) for e in part["executions"]],
                         [("NEAR", "1"), ("FAR", "1")])


def exact_net(side, qty, entry, entry_fee, fills, mark):
    sign = 1 if side == "long" else -1
    qty, entry = Fraction(qty), Fraction(entry)
    total, rest = -Fraction(entry_fee), qty
    for part, price, fee in fills:
        total += sign * Fraction(part) * (Fraction(price) - entry) - Fraction(fee)
        rest -= Fraction(part)
    return total + sign * rest * (Fraction(mark) - entry)


LONG_QTY = "3.000000000000000000000000000000000000007"
LONG_PART = "1.123456789012345678901234567890123456789"
LONG_ENTRY = "100.000000000000000000000000000000000000001"
LONG_FEE = "0.000000000000000000000000000000000000000123456789"
HOSTILE = [
    decimal.Context(prec=1, rounding=decimal.ROUND_UP),
    decimal.Context(prec=3, rounding=decimal.ROUND_DOWN, Emax=3, Emin=-3,
                    traps=[decimal.Inexact, decimal.Rounded, decimal.Subnormal,
                           decimal.Overflow, decimal.Underflow, decimal.Clamped]),
    decimal.Context(prec=28, rounding=decimal.ROUND_CEILING, traps=[]),
]


class Precision(unittest.TestCase):
    def under_contexts(self, scenario, cutoff):
        base = replay(scenario, cutoff)
        for context in HOSTILE:
            with decimal.localcontext(context) as active:
                before = (active.prec, active.rounding, active.Emax, active.Emin,
                          dict(active.flags), dict(active.traps))
                out = replay(scenario, cutoff)
                after = (active.prec, active.rounding, active.Emax, active.Emin,
                         dict(active.flags), dict(active.traps))
            self.assertEqual(before, after)
            self.assertEqual(json.dumps(out, sort_keys=True), json.dumps(base, sort_keys=True))
        return base

    def test_confirmed_long_decimals_both_sides(self):
        for side, exit_price in (("long", "120.999999999999999999999999999999999999999"),
                                 ("short", "79.000000000000000000000000000000000000003")):
            mark = "107.123456789012345678901234567890123456789"
            fills = [fill("full", "F1", 1, LONG_QTY, exit_price, LONG_FEE, 30),
                     fill("partial", "P1", 1, LONG_PART, exit_price, LONG_FEE, 20),
                     fill("partial", "P2", 2, LONG_PART, mark, "0", 30)]
            scenario = confirmed(fills, events=[tick(1, "105"), tick(2, "111"), tick(3, mark)],
                                 side=side, qty=LONG_QTY, entry=LONG_ENTRY, entry_fee=LONG_FEE)
            out = self.under_contexts(scenario, 30)
            full = exact_net(side, LONG_QTY, LONG_ENTRY, LONG_FEE,
                             [(LONG_QTY, exit_price, LONG_FEE)], mark)
            part = exact_net(side, LONG_QTY, LONG_ENTRY, LONG_FEE,
                             [(LONG_PART, exit_price, LONG_FEE), (LONG_PART, mark, "0")], mark)
            self.assertEqual(Fraction(net(out["variants"]["full"])), full)
            self.assertEqual(Fraction(net(out["variants"]["partial"])), part)
            self.assertEqual(Fraction(out["difference"]["partial_minus_full"]), part - full)
            self.assertEqual(out["difference"]["status"], "estimate")
            rest = Fraction(LONG_QTY) - 2 * Fraction(LONG_PART)
            self.assertEqual(Fraction(out["variants"]["partial"]["remaining"]["qty"]), rest)
            self.assertEqual(out["variants"]["partial"]["executions"][0]["qty"], LONG_PART)

    def test_modeled_levels_that_differ_in_the_last_digit(self):
        tail = "0000000000000000000000000000"
        for side, level, through, touch, miss in (
                ("long", "120." + tail + "2", "120." + tail + "3", "120." + tail + "2", "120." + tail + "1"),
                ("short", "80." + tail + "2", "80." + tail + "1", "80." + tail + "2", "80." + tail + "3")):
            stop = "90" if side == "long" else "110"
            plan = [order("FT", "target", "2", level), order("FS", "stop", "2", stop)]
            for price, expected in ((through, ("known", ["modeled:syn-%s:full:FT" % side])),
                                    (touch, ("unknown", [])), (miss, ("known", []))):
                out = self.under_contexts(modeled([tick(1, price)], side=side, full=plan), 10)
                full = out["variants"]["full"]
                self.assertEqual((full["outcome"], ids(full)), expected, (side, price))
            out = replay(modeled([tick(1, through)], side=side, full=plan), 10)
            fee = Fraction(2) * Fraction(level) * Fraction("0.0002")
            sign = 1 if side == "long" else -1
            self.assertEqual(Fraction(net(out["variants"]["full"])),
                             sign * 2 * (Fraction(level) - 100) - Fraction("0.1") - fee)

    def test_modeled_plan_sides_and_stop_under_contexts(self):
        tail = "000000000000000000000000000001"
        # Цель и стоп различаются в 30-м знаке: план допустим, касание стопа точное.
        plan = [order("FT", "target", "2", "100." + tail.replace("1", "3")),
                order("FS", "stop", "2", "100." + tail)]
        scenario = modeled([tick(1, "100." + tail.replace("1", "2")), tick(2, "100." + tail)],
                           full=plan, partial=[])
        out = self.under_contexts(scenario, 20)
        full = out["variants"]["full"]
        self.assertEqual((full["outcome"], ids(full)), ("known", ["modeled:syn-long:full:FS"]))
        self.assertEqual(full["executions"][0]["price"], "100." + tail)

    def test_number_forms(self):
        for bad in ("1e3", "+1", " 1", "1.", ".5", "NaN", "Infinity", "1_0", "١"):
            out = replay(confirmed([F1, dict(P1, qty=bad)]), 30)
            self.assertEqual(out["variants"]["partial"]["reasons"][0]["error"], "FORMAT", bad)
            with self.assertRaises(ReplayInputError):
                replay(confirmed([F1], qty=bad), 30)


class Stage1Reproduction(unittest.TestCase):
    CASES = [
        (confirmed([F1, P1, P2]), 30),
        (confirmed([F1, P1, P2]), 25),
        (confirmed([F1, P1, P2]), 5),
        (confirmed([F1, dict(P1, available_ts=70), P2]), 30),
        (confirmed([F1, P1, P2, fill("partial", "P3", 3, "1", "125", "0.01", 30)]), 30),
        (confirmed([fill("full", "F1", 1, "1", "120", "0.024", 30), P1]), 30),
        (modeled(PRICES), 30),
        (modeled(PRICES), 25),
        (modeled([tick(1, "111"), bar(2, "89", "121", "100")]), 20),
        (modeled([tick(1, "105"), tick(2, "110")]), 20),
        (modeled([tick(1, "111"), tick(2, None), tick(3, "121")]), 30),
    ]

    def test_report_alone_reproduces_stage1(self):
        for scenario, cutoff in self.CASES:
            out = json.loads(json.dumps(replay(scenario, cutoff)))   # только переданный отчёт
            self.assertEqual(reproduce(out), [])
            for number, call in enumerate(out["stage1_calls"]):
                again = compare(**call["args"])
                for name in call["reads"]:
                    self.assertEqual(again[name], out["variants"][name]["stage1"])
                    self.assertEqual(out["variants"][name]["stage1_call"], number)
                    self.assertEqual(out["variants"][name]["stage1_mark"], call["args"]["mark"])

    def test_unknown_variant_uses_a_separate_call_without_mark(self):
        out = replay(confirmed([F1, dict(P1, available_ts=70), P2]), 30)
        self.assertEqual([(c["args"]["mark"], c["reads"], c["placeholders"], c["difference"])
                          for c in out["stage1_calls"]],
                         [("121", ["full"], [], False), (None, ["partial"], [], False)])
        self.assertEqual(out["variants"]["partial"]["stage1"]["status"], "unknown")
        # Один вызов с общей ценой дал бы неизвестному варианту число.
        wrong = compare(**out["stage1_calls"][0]["args"])
        self.assertEqual(wrong["partial"]["status"], "estimate")
        self.assertNotEqual(wrong["partial"], out["variants"]["partial"]["stage1"])

    def test_tampering_is_detected(self):
        common = (
            lambda r: [c["args"]["partial"][0].update(price="111") for c in r["stage1_calls"]],
            lambda r: r["variants"]["full"]["stage1"].update(total_net="1"),
            lambda r: r["difference"].update(partial_minus_full="1", status="final"),
            lambda r: r["variants"]["partial"].update(stage1_call=None),
        )
        # Цена переоценки влияет на результат только при открытом остатке (случай 1).
        with_mark = (lambda r: r["stage1_calls"][0]["args"].update(mark="1"),)
        unknown_only = (lambda r: r["variants"]["partial"].update(stage1_mark="121"),
                        lambda r: r["variants"]["partial"].update(reasons=[]))
        for index, extra in ((0, ()), (1, with_mark), (3, unknown_only)):
            scenario, cutoff = self.CASES[index]
            good = replay(scenario, cutoff)
            self.assertEqual(reproduce(good), [])
            for mutate in common + extra:
                bad = copy.deepcopy(good)
                mutate(bad)
                self.assertNotEqual(reproduce(bad), [])

    def test_confirmed_mode_equals_direct_stage1(self):
        rng = random.Random(20261229)
        for case in range(200):
            side = rng.choice(("long", "short"))
            qty, entry = "%d.%03d" % (rng.randint(1, 9), rng.randint(0, 999)), "%d.5" % rng.randint(50, 150)
            mark = rng.choice([None, "%d.25" % rng.randint(50, 150)])
            full = []
            if rng.random() < 0.5:
                full = [{"id": "F1", "qty": qty, "price": "%d.125" % rng.randint(50, 150), "fee": "0.01"}]
            parts, left = [], Fraction(qty)
            for number in range(rng.randint(0, 3)):
                piece = left * rng.choice((Fraction(1, 4), Fraction(1, 2), Fraction(1)))
                text = "%.6f" % piece
                if Fraction(text) <= 0 or Fraction(text) > left:
                    break
                left -= Fraction(text)
                parts.append({"id": "P%d" % number, "qty": text,
                              "price": "%d.0625" % rng.randint(50, 150), "fee": "0.00%d" % number})
            direct = compare(side, qty, entry, "0.1", full, parts, mark)
            fills = [fill("full", e["id"], 1, e["qty"], e["price"], e["fee"], 5) for e in full]
            fills += [fill("partial", e["id"], n + 1, e["qty"], e["price"], e["fee"], 5)
                      for n, e in enumerate(parts)]
            events = [] if mark is None else [tick(1, mark)]
            out = replay(confirmed(fills, events=events, side=side, qty=qty, entry=entry), 10)
            self.assertEqual(out["variants"]["full"]["stage1"], direct["full"])
            self.assertEqual(out["variants"]["partial"]["stage1"], direct["partial"])
            self.assertEqual(out["difference"]["status"], direct["difference"]["status"])
            self.assertEqual(out["difference"]["partial_minus_full"],
                             direct["difference"]["partial_minus_full"])
            # Числа в stage1_input записаны канонически, значения те же.
            self.assertEqual(
                [(e["id"], Fraction(e["qty"]), Fraction(e["price"]), Fraction(e["fee"]))
                 for e in out["stage1_calls"][0]["args"]["partial"]],
                [("confirmed:" + e["id"], Fraction(e["qty"]), Fraction(e["price"]), Fraction(e["fee"]))
                 for e in parts])
            self.assertEqual(reproduce(out), [])


class NoFuture(unittest.TestCase):
    def test_random_confirmed_streams(self):
        rng = random.Random(42)
        for case in range(150):
            fills, points = [], []
            for name, size in (("full", 1), ("partial", 3)):
                ts = 0
                for seq in range(1, rng.randint(0, size) + 1):
                    ts = rng.randint(1, 60) if rng.random() < 0.2 else ts + rng.randint(0, 20)
                    record = fill(name, "%s%d" % (name[0].upper(), seq), seq,
                                  rng.choice(("0.5", "1", "2")), str(rng.randint(80, 125)), "0.01",
                                  ts, ts + rng.randint(0, 40))
                    fills.append(record)
                    if rng.random() < 0.3:
                        fills.append(dict(record, available_ts=record["available_ts"] + rng.randint(0, 9),
                                          qty=rng.choice((record["qty"], "0.25"))))
                if rng.random() < 0.5:
                    ts = rng.randint(1, 60)
                    points.append(checkpoint(name, rng.randint(0, 3), ts, ts + rng.randint(0, 20)))
                    if rng.random() < 0.4:
                        points.append(checkpoint(name, rng.randint(0, 3), ts + rng.randint(0, 9),
                                                 ts + 9 + rng.randint(0, 20)))
            events = [tick(seq, str(rng.randint(80, 125)), seq * 10 + rng.randint(0, 30))
                      for seq in range(1, rng.randint(1, 6))]
            rng.shuffle(fills)
            side = rng.choice(("long", "short"))
            for cutoff in (0, 15, 30, 45, 60, 100):
                whole = replay(confirmed(fills, events=events, checkpoints=points, side=side), cutoff)
                # Пути записей в результате зависят от позиции, поэтому скрытые
                # записи заменяются пустышками, а не вырезаются.
                hide = lambda items: [r if r["available_ts"] <= cutoff
                                      else {"available_ts": cutoff + 1} for r in items]
                cut = replay(confirmed(hide(fills), events=hide(events),
                                       checkpoints=hide(points), side=side), cutoff)
                self.assertEqual(whole, cut)
                self.assertEqual(reproduce(whole), [])
                self.invariants(whole)

    def test_random_modeled_streams(self):
        rng = random.Random(20261229)
        for case in range(300):
            events = []
            for seq in range(1, rng.randint(2, 9)):
                if rng.random() < 0.5:
                    events.append(tick(seq, str(rng.randint(84, 126))))
                else:
                    low, close, high = sorted(rng.randint(84, 126) for _ in range(3))
                    events.append(bar(seq, str(low), str(high), str(close)))
            side = "long" if case % 2 == 0 else "short"
            for cut in range(0, len(events) + 1):
                cutoff = cut * 10 + 3
                whole = replay(modeled(events, side=side), cutoff)
                self.assertEqual(whole, replay(modeled(events[:cut], side=side), cutoff))
                self.assertEqual(reproduce(whole), [])
                self.invariants(whole)

    def invariants(self, out):
        unknown = False
        for name in ("full", "partial"):
            report = out["variants"][name]
            self.assertEqual(report["outcome"] == "unknown", bool(report["reasons"]))
            if report["outcome"] == "unknown":
                unknown = True
                self.assertIsNone(report["stage1_mark"])
                if report["stage1"] is not None:
                    self.assertEqual(report["stage1"]["status"], "unknown")
                    self.assertIsNone(report["stage1"]["total_net"])
            if report["remaining"]["qty"] is not None:
                self.assertGreaterEqual(Fraction(report["remaining"]["qty"]), 0)
                closed = sum(Fraction(step["qty"]) for step in report["remaining"]["ledger"])
                self.assertEqual(Fraction(report["remaining"]["qty"]), 2 - closed)
        if unknown:
            self.assertEqual(out["difference"]["status"], "unknown")
            self.assertIsNone(out["difference"]["partial_minus_full"])


class Rejection(unittest.TestCase):
    def reject(self, code, mutate, cutoff=100, make=lambda: modeled([tick(1, "105"), tick(2, "106")])):
        scenario = make()
        mutate(scenario)
        with self.assertRaises(ReplayInputError) as caught:
            replay(scenario, cutoff)
        self.assertEqual(caught.exception.code, code)

    def test_scenario(self):
        for make in (lambda: modeled([tick(1, "105"), tick(2, "106")]), lambda: confirmed([F1, P1])):
            self.reject("SCHEMA", lambda s: s.update(schema="enot-twins-replay/2"), make=make)
            self.reject("FIELDS", lambda s: s.update(extra=1), make=make)
            self.reject("MISSING", lambda s: s.pop("side"), make=make)
            self.reject("SIDE", lambda s: s.update(side="buy"), make=make)
            self.reject("TYPE", lambda s: s.update(qty=2), make=make)
            self.reject("FORMAT", lambda s: s.update(entry="-1"), make=make)
            self.reject("RANGE", lambda s: s.update(qty="0"), make=make)
            self.reject("ID_FORMAT", lambda s: s.update(run_id="a b"), make=make)
        self.reject("SOURCES", lambda s: s.update(fill_sources=[]), make=lambda: confirmed([F1]))
        self.reject("TYPE", lambda s: s.update(fills={}), make=lambda: confirmed([F1]))
        self.reject("MISSING", lambda s: s["plans"].pop("full"))

    def test_events(self):
        self.reject("TS_ORDER", lambda s: s["events"][1].update(ts=5))
        self.reject("AVAILABILITY", lambda s: s["events"][1].update(available_ts=19))
        self.reject("EVENT_TYPE", lambda s: s["events"][0].update(type="trade"))
        self.reject("FIELDS", lambda s: s["events"][0].update(volume="1"))
        self.reject("TYPE", lambda s: s["events"][0].update(price=105.0))
        self.reject("MISSING", lambda s: s["events"][0].pop("available_ts"))
        self.reject("BAR_RANGE", lambda s: s["events"].append(bar(3, "110", "105", "107")))
        self.reject("BAR_RANGE", lambda s: s["events"].append(bar(3, "100", "105", "107")))

    def test_cutoff_and_limits(self):
        self.reject("TYPE", lambda s: None, cutoff=True)
        self.reject("TYPE", lambda s: None, cutoff="10")
        self.reject("RANGE", lambda s: None, cutoff=-1)
        with self.assertRaises(ReplayInputError):
            replay(confirmed([F1]), 10, max_checkpoint_age=-1)

    def test_input_is_not_modified(self):
        for scenario in (modeled(PRICES), confirmed([F1, P1, P2, dict(P1, qty="2")])):
            frozen = copy.deepcopy(scenario)
            first = replay(scenario, 30)
            self.assertEqual(scenario, frozen)
            second = replay(json.loads(json.dumps(scenario)), 30)
            self.assertEqual(json.dumps(first, sort_keys=True), json.dumps(second, sort_keys=True))


SRC_A, SRC_B = "ledger-a", "ledger-b"


def two(fills, checkpoints=(), events=None, sources=(SRC_A, SRC_B)):
    scenario = confirmed(fills, events=events, checkpoints=checkpoints)
    scenario["fill_sources"] = list(sources)
    return scenario


A1 = fill("partial", "A1", 1, "0.5", "110", "0.011", 20, source=SRC_A)
A2 = fill("partial", "A2", 2, "0.5", "120", "0.012", 30, source=SRC_A)
B1 = fill("partial", "B1", 1, "1", "115", "0.023", 25, source=SRC_B)
FA = fill("full", "FA", 1, "2", "120", "0.048", 30, source=SRC_A)


def strip_paths(value):
    """Отчёт без позиционных ссылок на вход: для сравнения при перестановках."""
    if isinstance(value, dict):
        return {k: strip_paths(v) for k, v in value.items() if k not in ("path", "paths", "evidence")}
    if isinstance(value, list):
        return [strip_paths(v) for v in value]
    return value


def lookup(scenario, path):
    name, index = path[:-1].split("[")
    return scenario[name][int(index)]


class Streams(unittest.TestCase):
    """Несколько источников: поток — пара (вариант, источник)."""

    def test_two_sources_add_up_with_own_numbering(self):
        out = replay(two([FA, A1, A2, B1]), 30)
        part = out["variants"]["partial"]
        self.assertEqual((part["outcome"], part["reasons"]), ("known", []))
        # Порядок: время исполнения, затем источник и номер потока.
        self.assertEqual(ids(part), ["confirmed:A1", "confirmed:B1", "confirmed:A2"])
        self.assertEqual([l["remaining_after"] for l in part["remaining"]["ledger"]], ["1.5", "0.5", "0"])
        # 0.5*10 + 1*15 + 0.5*20 - (0.1 + 0.011 + 0.023 + 0.012)
        self.assertEqual(net(part), "29.854")
        self.assertEqual(out["difference"]["partial_minus_full"], "-9.998")
        self.assertEqual(out["fill_contract"], {
            "stream": "variant+source", "sources": "disjoint_additive",
            "declared_sources": [SRC_A, SRC_B]})
        self.assertEqual([(s["source"], s["fills"], s["last_seq"]) for s in part["remaining"]["streams"]],
                         [(SRC_A, 2, 2), (SRC_B, 1, 1)])
        self.assertEqual(reproduce(out), [])

    def test_gap_is_per_stream(self):
        out = replay(two([FA, A2, B1]), 30)
        part = out["variants"]["partial"]
        self.assertEqual(codes(part), ["FILL_GAP"])
        self.assertEqual((part["reasons"][0]["source"], part["reasons"][0]["missing_seq"]),
                         (SRC_A, [[1, 1]]))
        self.assertEqual(ids(part), ["confirmed:B1", "confirmed:A2"])
        self.assertEqual((part["remaining"]["qty"], part["remaining"]["status"]), ("0.5", "upper_bound"))
        self.assertEqual(net(out["variants"]["full"]), "39.852")

    def test_checkpoint_of_one_source_says_nothing_about_another(self):
        late = [FA, A1, dict(A2, available_ts=70), B1]
        # Сверка B не обнаруживает недоставленный хвост A.
        out = replay(two(late, [checkpoint("partial", 1, 30, source=SRC_B)]), 30)
        part = out["variants"]["partial"]
        self.assertEqual(part["outcome"], "known")
        self.assertIsNone(part["completeness"]["complete_before"])
        # С требованием свежести отказ называет источник без сверки.
        out = replay(two(late, [checkpoint("partial", 1, 30, source=SRC_B),
                                checkpoint("full", 1, 30, source=SRC_A),
                                checkpoint("full", 0, 30, source=SRC_B)]), 30, max_checkpoint_age=5)
        part = out["variants"]["partial"]
        self.assertEqual(codes(part), ["COMPLETENESS_STALE"])
        self.assertEqual(part["reasons"][0]["sources"], [{"source": SRC_A, "age": None}])
        self.assertIsNone(net(part))
        self.assertEqual((out["variants"]["full"]["outcome"], net(out["variants"]["full"])),
                         ("known", "39.852"))
        self.assertEqual(out["variants"]["full"]["completeness"]["complete_before"], 30)
        self.assertEqual(out["variants"]["full"]["completeness"]["basis"], "volume_closed")
        # Сверка самого источника A находит пропуск.
        out = replay(two(late, [checkpoint("partial", 2, 30, source=SRC_A),
                                checkpoint("partial", 1, 30, source=SRC_B)]), 30)
        part = out["variants"]["partial"]
        self.assertEqual(codes(part), ["FILL_GAP"])
        self.assertEqual(part["reasons"][0]["source"], SRC_A)
        # Поток с пропуском границы полноты не имеет, значит её нет и у варианта.
        self.assertEqual([s["complete_before"] for s in part["remaining"]["streams"]], [None, 30])
        self.assertIsNone(part["completeness"]["complete_before"])
        self.assertEqual(part["completeness"]["basis"], "not_established")

    def test_complete_through_is_the_oldest_stream(self):
        points = [checkpoint("partial", 2, 40, source=SRC_A), checkpoint("partial", 1, 33, source=SRC_B)]
        # Остаток открыт (объём 3), поэтому сверки нужны обоим потокам.
        part = replay(dict(two([A1, A2, B1], points), qty="3"), 45, max_checkpoint_age=12)["variants"]["partial"]
        self.assertEqual((part["outcome"], part["completeness"]["complete_before"]), ("known", 33))
        part = replay(dict(two([A1, A2, B1], points), qty="3"), 46, max_checkpoint_age=12)["variants"]["partial"]
        self.assertEqual(codes(part), ["COMPLETENESS_STALE"])
        self.assertEqual(part["reasons"][0]["sources"], [{"source": SRC_B, "age": 13}])

    def test_same_fill_id_from_two_sources_is_a_conflict(self):
        mirror = dict(A1, origin={"source": SRC_B, "record": "row-A1"})
        out = replay(two([FA, A1, mirror]), 30)
        part = out["variants"]["partial"]
        self.assertEqual(codes(part), ["FILL_CONFLICT"])
        self.assertEqual(part["executions"], [])
        self.assertEqual(part["reasons"][0]["paths"], ["fills[1]", "fills[2]"])

    def test_one_source_record_under_two_ids(self):
        twin = dict(A1, fill_id="A1bis", seq=2)
        out = replay(two([FA, A1, twin]), 30)
        part = out["variants"]["partial"]
        self.assertEqual(codes(part), ["FILL_CONFLICT"])
        self.assertEqual(part["reasons"][0]["fill_ids"], ["A1", "A1bis"])
        self.assertEqual((part["executions"], part["remaining"]["qty"]), ([], "2"))
        # Та же запись в двух вариантах портит оба.
        cross = dict(A1, fill_id="A1x", variant="full", qty="2")
        out = replay(two([A1, cross]), 30)
        self.assertEqual(codes(out["variants"]["full"]), ["FILL_CONFLICT"])
        self.assertEqual(codes(out["variants"]["partial"]), ["FILL_CONFLICT"])
        # В разных источниках одинаковое имя записи допустимо.
        other = fill("partial", "B9", 1, "1", "115", "0.023", 25, source=SRC_B)
        other["origin"]["record"] = "row-A1"
        self.assertEqual(replay(two([FA, A1, other]), 30)["variants"]["partial"]["outcome"], "known")

    def test_mirrored_execution_is_not_detected_unless_it_overfills(self):
        # Граница контракта: одно исполнение, сообщённое двумя источниками под разными ID.
        mirror = fill("partial", "B1", 1, "0.5", "110", "0.011", 20, source=SRC_B)
        part = replay(two([FA, A1, mirror]), 30)["variants"]["partial"]
        self.assertEqual((part["outcome"], part["remaining"]["qty"]), ("known", "1"))
        self.assertTrue(all(l["data"]["cross_source_tie"] for l in part["remaining"]["ledger"]))
        big = [fill("partial", "A1", 1, "1.5", "110", "0.011", 20, source=SRC_A),
               fill("partial", "B1", 1, "1.5", "110", "0.011", 20, source=SRC_B)]
        part = replay(two([FA] + big), 30)["variants"]["partial"]
        self.assertEqual(codes(part), ["OVERFILL"])

    def test_full_from_two_sources_is_outside_stage1(self):
        halves = [fill("full", "FA", 1, "1", "120", "0.024", 30, source=SRC_A),
                  fill("full", "FB", 1, "1", "120", "0.024", 30, source=SRC_B)]
        full = replay(two(halves), 30)["variants"]["full"]
        self.assertEqual(codes(full), ["STAGE1_FULL_CONTRACT"])
        self.assertEqual((full["remaining"]["qty"], full["remaining"]["status"]), ("0", "closed"))

    def test_random_streams_against_a_plain_recount(self):
        """Согласованные потоки двух источников с опозданиями и повторами.

        Независимый пересчёт на Fraction: вариант известен тогда и только
        тогда, когда в каждом потоке видны номера 1..k без пропусков и не
        меньше числа из видимых сверок; тогда остаток и сумма равны прямому
        счёту по различным видимым исполнениям.
        """
        rng = random.Random(1323)
        known = unknown = 0
        for case in range(120):
            side = rng.choice(("long", "short"))
            fills, points, truth = [], [], {}
            left = Fraction(2)
            for source in (SRC_A, SRC_B):
                ts = 0
                rows = []
                for seq in range(1, rng.randint(0, 3) + 1):
                    piece = min(left, Fraction(rng.choice(("0.25", "0.5", "0.75"))))
                    if piece == 0:
                        break
                    left -= piece
                    ts += rng.randint(0, 15)
                    row = fill("partial", "%s-%d" % (source[-1], seq), seq, str(float(piece)),
                               str(rng.randint(80, 125)), "0.0%d" % seq, ts, ts + rng.randint(0, 60),
                               source=source)
                    rows.append(row)
                    fills.append(row)
                    for _ in range(rng.randint(0, 2)):
                        fills.append(dict(row, available_ts=max(
                            ts, row["available_ts"] + rng.randint(-5, 30))))
                truth[source] = rows
                for _ in range(rng.randint(0, 2)):
                    at = rng.randint(0, 70)
                    count = sum(1 for row in rows if row["ts"] < at)
                    points.append(checkpoint("partial", count, at, at + rng.randint(0, 10), source=source))
            rng.shuffle(fills)
            rng.shuffle(points)
            events = [tick(1, str(rng.randint(80, 125)))]
            scenario = two(fills, points, events=events)
            scenario["side"] = side
            for cutoff in (10, 25, 40, 60, 120):
                out = replay(scenario, cutoff)
                part = out["variants"]["partial"]
                complete, total, closed = True, -Fraction("0.1"), Fraction(0)
                sign = 1 if side == "long" else -1
                for source in (SRC_A, SRC_B):
                    seqs = {f["seq"] for f in fills if f["origin"]["source"] == source
                            and f["available_ts"] <= cutoff}
                    need = max([p["count"] for p in points if p["source"] == source
                                and p["available_ts"] <= cutoff] + [max(seqs, default=0)])
                    if seqs != set(range(1, need + 1)):
                        complete = False
                    for row in truth[source]:
                        if row["seq"] in seqs:
                            closed += Fraction(row["qty"])
                            total += sign * Fraction(row["qty"]) * (Fraction(row["price"]) - 100)
                            total -= Fraction(row["fee"])
                self.assertEqual(part["outcome"] == "known", complete, (case, cutoff, part["reasons"]))
                self.assertEqual(Fraction(part["remaining"]["qty"]), 2 - closed)
                if complete:
                    known += 1
                    total += sign * (2 - closed) * (Fraction(events[0]["price"]) - 100)
                    self.assertEqual(Fraction(net(part)), total)
                else:
                    unknown += 1
                    self.assertEqual(set(codes(part)), {"FILL_GAP"})
                    self.assertIsNone(part["stage1"] and net(part))
                self.assertEqual(reproduce(out), [])
        self.assertGreater(known, 300)
        self.assertGreater(unknown, 60)

    def test_sources_declaration(self):
        with self.assertRaises(ReplayInputError) as caught:
            replay(two([FA], sources=(SRC_A, SRC_A)), 30)
        self.assertEqual(caught.exception.code, "SOURCES")
        # Порядок объявления источников на суммы и порядок исполнений не влияет.
        first = replay(two([FA, A1, A2, B1]), 30)
        second = replay(two([B1, A2, FA, A1], sources=(SRC_B, SRC_A)), 30)
        self.assertEqual(ids(first["variants"]["partial"]), ids(second["variants"]["partial"]))
        self.assertEqual(first["difference"], second["difference"])


class CheckpointHistory(unittest.TestCase):
    def part(self, points, cutoff=40, fills=(F1, P1, P2), **options):
        return replay(confirmed(list(fills), checkpoints=points), cutoff, **options)["variants"]["partial"]

    def test_every_checkpoint_is_checked_not_only_the_latest(self):
        # К 25 выдано 0, но P1 исполнен в 20. Последняя сверка сама по себе согласована.
        part = self.part([checkpoint("partial", 0, 25), checkpoint("partial", 2, 30)])
        self.assertEqual(codes(part), ["CHECKPOINT_CONFLICT"])
        self.assertEqual((part["reasons"][0]["fill_id"], part["reasons"][0]["checkpoints"]),
                         ("P1", [[25, 0]]))
        self.assertIsNone(part["completeness"]["complete_before"])
        self.assertEqual(part["remaining"]["status"], "upper_bound")
        # К 15 выдано 1, но P1 исполнен в 20.
        part = self.part([checkpoint("partial", 1, 15), checkpoint("partial", 2, 30)])
        self.assertEqual(codes(part), ["CHECKPOINT_CONFLICT"])

    def test_consistent_history(self):
        points = [checkpoint("partial", 0, 10), checkpoint("partial", 1, 25),
                  checkpoint("partial", 2, 30), checkpoint("partial", 2, 38)]
        part = self.part(points)
        self.assertEqual((part["outcome"], part["completeness"]["complete_before"]), ("known", 38))
        stream = part["remaining"]["streams"][0]
        self.assertEqual((stream["checkpoints"], stream["required_count"]), (4, 2))
        rng = random.Random(3)
        for _ in range(10):
            rng.shuffle(points)
            self.assertEqual(strip_paths(self.part(points)), strip_paths(part))

    def test_count_cannot_decrease(self):
        part = self.part([checkpoint("partial", 2, 30), checkpoint("partial", 1, 35)])
        self.assertEqual(codes(part), ["CHECKPOINT_CONFLICT"])
        self.assertEqual(part["reasons"][0]["checkpoints"], [[30, 2], [35, 1]])

    def test_checkpoint_at_the_time_of_a_fill_may_fall_on_either_side(self):
        # Сверка и P2 в один момент 30: счётчик 1 (до P2) и 2 (после P2) оба согласованы.
        for count in (1, 2):
            part = self.part([checkpoint("partial", count, 30)])
            self.assertEqual((part["outcome"], part["remaining"]["qty"]), ("known", "0"), count)
        # Обе сразу — тоже: между ними исполнение этого же момента.
        part = self.part([checkpoint("partial", 1, 30), checkpoint("partial", 2, 30)])
        self.assertEqual(part["outcome"], "known")
        self.assertEqual(part["remaining"]["streams"][0]["checkpoint"]["count"], 2)
        # Но счётчик 0 в момент 30 противоречит P1, исполненному в 20.
        self.assertEqual(codes(self.part([checkpoint("partial", 0, 30)])), ["CHECKPOINT_CONFLICT"])

    def test_two_counts_at_one_moment_need_the_fill_between_them(self):
        points = [checkpoint("partial", 2, 30), checkpoint("partial", 3, 30)]
        # Третьего отчёта нет: пропуск, а не противоречие.
        part = self.part(points)
        self.assertEqual(codes(part), ["FILL_GAP"])
        self.assertEqual(part["reasons"][0]["missing_seq"], [[3, 3]])
        halves = (F1, P1, fill("partial", "P2", 2, "0.5", "120", "0.012", 30))
        ok = halves + (fill("partial", "P3", 3, "0.5", "121", "0.012", 30),)
        self.assertEqual(self.part(points, fills=ok)["outcome"], "known")
        # Третий отчёт исполнен позже 30: счётчик 3 в момент 30 неверен.
        late = halves + (fill("partial", "P3", 3, "0.5", "121", "0.012", 31),)
        self.assertEqual(codes(self.part(points, fills=late)), ["CHECKPOINT_CONFLICT"])

    def test_repeated_checkpoint_counts_once_with_earliest_availability(self):
        first, again = checkpoint("partial", 2, 30, 30), checkpoint("partial", 2, 30, 40)
        seen = []
        for points in ([first, again], [again, first]):
            scenario = confirmed([F1, P1, P2], checkpoints=points)
            stream = replay(scenario, 40)["variants"]["partial"]["remaining"]["streams"][0]
            point = stream["checkpoint"]
            self.assertEqual((stream["checkpoints"], point["copies"], point["available_ts"]), (1, 2, 30))
            for item in point["evidence"]:
                self.assertEqual(lookup(scenario, item["path"])["available_ts"], item["available_ts"])
            self.assertEqual(point["evidence"][0]["available_ts"], 30)
            seen.append(strip_paths(point))
        self.assertEqual(seen[0], seen[1])
        # На отсечке 35 поздняя копия не видна и в свидетельство не входит.
        point = replay(confirmed([F1, P1, P2], checkpoints=[again, first]), 35)[
            "variants"]["partial"]["remaining"]["streams"][0]["checkpoint"]
        self.assertEqual(point["evidence"], [{"path": "fill_checkpoints[1]", "available_ts": 30}])

    def test_older_checkpoint_delivered_late(self):
        # Старая сверка пришла позже новой: история та же, отказа нет.
        points = [checkpoint("partial", 2, 30, 30), checkpoint("partial", 1, 25, 39)]
        part = self.part(points)
        self.assertEqual((part["outcome"], part["completeness"]["complete_before"]), ("known", 30))
        # Поздно пришедшая старая сверка может и опровергнуть: на отсечке 38 её ещё нет.
        points = [checkpoint("partial", 2, 30, 30), checkpoint("partial", 0, 25, 39)]
        self.assertEqual(self.part(points, cutoff=38)["outcome"], "known")
        self.assertEqual(codes(self.part(points, cutoff=39)), ["CHECKPOINT_CONFLICT"])

    def test_conflict_in_one_stream_keeps_the_other_variant(self):
        out = replay(confirmed([F1, P1, P2], checkpoints=[
            checkpoint("partial", 0, 25), checkpoint("full", 1, 30)]), 40, max_checkpoint_age=10)
        self.assertEqual(codes(out["variants"]["partial"]), ["CHECKPOINT_CONFLICT", "COMPLETENESS_STALE"])
        self.assertEqual((out["variants"]["full"]["outcome"], net(out["variants"]["full"])),
                         ("known", "39.852"))
        self.assertEqual(reproduce(out), [])


class Simultaneous(unittest.TestCase):
    def test_same_moment_in_one_stream_is_ordered_by_seq(self):
        fills = [F1, dict(P1, ts=30, available_ts=30), P2]
        for order in (fills, fills[::-1]):
            part = replay(confirmed(order), 30)["variants"]["partial"]
            self.assertEqual((part["outcome"], ids(part)), ("known", ["confirmed:P1", "confirmed:P2"]))
            self.assertEqual([l["data"]["cross_source_tie"] for l in part["remaining"]["ledger"]],
                             [False, False])

    def test_same_moment_in_two_streams_is_flagged_and_sums_do_not_depend_on_it(self):
        b = fill("partial", "B1", 1, "1", "115", "0.023", 20, source=SRC_B)
        out = replay(two([FA, A1, A2, b]), 30)
        part = out["variants"]["partial"]
        self.assertEqual(part["outcome"], "known")
        self.assertEqual([(l["id"], l["data"]["cross_source_tie"]) for l in part["remaining"]["ledger"]],
                         [("confirmed:A1", True), ("confirmed:B1", True), ("confirmed:A2", False)])
        self.assertEqual(net(part), "29.854")
        self.assertEqual(part["remaining"]["qty"], "0")

    def test_time_must_not_decrease_along_the_stream(self):
        out = replay(confirmed([F1, dict(P1, ts=30, available_ts=30), dict(P2, ts=20, available_ts=30)]), 30)
        part = out["variants"]["partial"]
        self.assertEqual(codes(part), ["FILL_ORDER"])
        self.assertEqual(part["reasons"][0]["fill_ids"], ["P1", "P2"])
        # Объёмы однозначны и учтены как верхняя граница остатка; суммы нет.
        self.assertEqual((part["remaining"]["qty"], part["remaining"]["status"]), ("0", "upper_bound"))
        self.assertEqual((part["stage1_passed"], part["stage1"]), (False, None))
        self.assertEqual(net(out["variants"]["full"]), "39.852")
        self.assertEqual(out["difference"]["status"], "unknown")
        self.assertEqual(reproduce(out), [])

    def test_everything_at_the_cutoff_is_visible(self):
        scenario = confirmed([dict(F1, ts=30), P1, P2], checkpoints=[checkpoint("partial", 2, 30)])
        out = replay(scenario, 30, max_mark_age=0)
        self.assertEqual(out["difference"]["status"], "final")
        self.assertEqual(out["mark"]["age"], 0)
        early = replay(scenario, 29)
        self.assertEqual(early["variants"]["partial"]["remaining"]["qty"], "1")
        self.assertEqual(early["as_of"]["visible_checkpoints"], 0)

    def test_fill_later_than_the_last_price_is_valued_by_the_older_price_with_its_age(self):
        fills = [F1, P1]
        out = replay(confirmed(fills, events=[tick(1, "105")]), 30)
        self.assertEqual((out["mark"]["price"], out["mark"]["age"]), ("105", 20))
        self.assertEqual(out["mark"]["used_by"], ["partial"])
        out = replay(confirmed(fills, events=[tick(1, "105")]), 30, max_mark_age=10)
        self.assertEqual((out["mark"]["price"], out["mark"]["reason"]), (None, "STALE"))
        self.assertEqual(out["difference"]["reasons"][0]["code"], "NO_MARK")
        self.assertEqual(net(out["variants"]["full"]), "39.852")


class Evidence(unittest.TestCase):
    """Свидетельство журнала остатка = запись, которая реально была доступна."""

    def check(self, scenario, cutoff):
        out = replay(scenario, cutoff)
        for name in ("full", "partial"):
            running = 0
            for line, execution in zip(out["variants"][name]["remaining"]["ledger"],
                                       out["variants"][name]["executions"]):
                data = line["data"]
                self.assertEqual(data["path"], data["evidence"][0]["path"])
                self.assertEqual(data["available_ts"], data["evidence"][0]["available_ts"])
                self.assertEqual(execution["available_ts"], data["available_ts"])
                self.assertEqual(execution["copies"], len(data["evidence"]))
                times = [item["available_ts"] for item in data["evidence"]]
                self.assertEqual(times, sorted(times))
                for item in data["evidence"]:
                    raw = lookup(scenario, item["path"])
                    self.assertEqual(raw["available_ts"], item["available_ts"])
                    self.assertLessEqual(raw["available_ts"], cutoff)
                    self.assertEqual(raw["fill_id"], execution["fill_id"])
                    self.assertEqual(raw["origin"], data["origin"])
                    self.assertEqual((raw["seq"], raw["ts"]), (data["fill_seq"], data["ts"]))
                    self.assertEqual(Fraction(raw["qty"]), Fraction(line["qty"]))
                running = max(running, data["available_ts"])
                self.assertEqual(line["known_at"], running)
                self.assertLessEqual(line["known_at"], cutoff)
        return out

    def test_late_copy_listed_before_the_early_one(self):
        scenario = confirmed([F1, dict(P1, available_ts=28), P1, P2])
        out = self.check(scenario, 30)
        data = out["variants"]["partial"]["remaining"]["ledger"][0]["data"]
        self.assertEqual((data["path"], data["available_ts"]), ("fills[2]", 20))
        self.assertEqual(data["evidence"], [{"path": "fills[2]", "available_ts": 20},
                                            {"path": "fills[1]", "available_ts": 28}])
        # До 28 поздней копии нет ни в счёте, ни в свидетельстве.
        early = self.check(scenario, 27)
        line = early["variants"]["partial"]["remaining"]["ledger"][0]
        self.assertEqual(line["data"]["evidence"], [{"path": "fills[2]", "available_ts": 20}])
        self.assertEqual(early["variants"]["partial"]["executions"][0]["copies"], 1)

    def test_only_the_late_copy_is_visible_yet(self):
        scenario = confirmed([F1, dict(P1, available_ts=28), dict(P1, available_ts=35), P2])
        out = self.check(scenario, 30)
        data = out["variants"]["partial"]["remaining"]["ledger"][0]["data"]
        self.assertEqual((data["path"], data["available_ts"]), ("fills[1]", 28))

    def test_equal_availability_takes_the_first_in_the_input(self):
        scenario = confirmed([F1, P1, dict(P1), P2])
        data = self.check(scenario, 30)["variants"]["partial"]["remaining"]["ledger"][0]["data"]
        self.assertEqual([item["path"] for item in data["evidence"]], ["fills[1]", "fills[2]"])

    def test_known_at_follows_availability_not_execution_order(self):
        scenario = confirmed([F1, dict(P1, available_ts=70), P2])
        ledger = self.check(scenario, 70)["variants"]["partial"]["remaining"]["ledger"]
        self.assertEqual([(l["id"], l["data"]["available_ts"], l["known_at"]) for l in ledger],
                         [("confirmed:P1", 70, 70), ("confirmed:P2", 30, 70)])

    def test_permutations_and_repeats(self):
        records = [FA, A1, A2, B1, dict(A1, available_ts=26), dict(B1, available_ts=29),
                   dict(A2, qty="0.50", available_ts=33)]
        points = [checkpoint("partial", 2, 30, source=SRC_A), checkpoint("partial", 1, 30, source=SRC_B),
                  checkpoint("partial", 2, 30, 36, source=SRC_A), checkpoint("partial", 1, 22, source=SRC_A)]
        rng = random.Random(29)
        for cutoff in (24, 27, 30, 34, 40):
            base = strip_paths(self.check(two(records, points), cutoff))
            for _ in range(15):
                mixed, mixed_points = records[:], points[:]
                rng.shuffle(mixed)
                rng.shuffle(mixed_points)
                out = self.check(two(mixed, mixed_points), cutoff)
                self.assertEqual(json.dumps(strip_paths(out), sort_keys=True),
                                 json.dumps(base, sort_keys=True))
                self.assertEqual(reproduce(out), [])

    def test_reasons_do_not_depend_on_record_order(self):
        records = [F1, P1, P2, dict(P1, qty="2"), dict(P2, price="-1"),
                   fill("partial", "P7", 3, "1", "120", "0.024", 30, source="somewhere"),
                   dict(P2, fill_id="a b"), fill("partial", "P8", 4, "0.1", "120", "0", 30)]
        base = replay(confirmed(records), 30)
        self.assertEqual(codes(base["variants"]["partial"]),
                         ["FILL_INVALID", "FILL_INVALID", "ORIGIN_UNDECLARED", "FILL_CONFLICT", "FILL_GAP"])
        rng = random.Random(5)
        for _ in range(20):
            mixed = records[:]
            rng.shuffle(mixed)
            out = replay(confirmed(mixed), 30)
            self.assertEqual(json.dumps(strip_paths(out), sort_keys=True),
                             json.dumps(strip_paths(base), sort_keys=True))


class MarkAvailability(unittest.TestCase):
    def test_later_observation_without_usable_price_blocks_the_older_price(self):
        for last in (tick(3, None), [tick(3, "121"), dict(tick(3, "90"), available_ts=30)]):
            events = [tick(1, "105"), tick(2, "111")] + (last if isinstance(last, list) else [last])
            out = replay(confirmed([F1, P1], events=events), 30)
            self.assertEqual(out["mark"]["price"], None)
            self.assertEqual(out["mark"]["reason"], "LATER_OBSERVATION_UNUSABLE")
            self.assertEqual((out["mark"]["source"]["seq"], out["mark"]["blocked_by_seq"]), (2, 3))
            self.assertEqual(out["mark"]["used_by"], [])
            part = out["variants"]["partial"]
            self.assertEqual((part["outcome"], part["stage1"]["status"], net(part)),
                             ("known", "unknown", None))
            self.assertEqual(net(out["variants"]["full"]), "39.852")
            self.assertEqual(out["difference"]["status"], "unknown")
            self.assertEqual(out["difference"]["reasons"][0]["detail"], "LATER_OBSERVATION_UNUSABLE")
            self.assertEqual(reproduce(out), [])
            # До появления третьего наблюдения цена 111 применима.
            self.assertEqual(replay(confirmed([F1, P1], events=events), 29)["mark"]["price"], "111")

    def test_a_later_priced_observation_restores_the_mark(self):
        events = [tick(1, "105"), tick(2, None), tick(4, "121")]
        out = replay(confirmed([F1, P1], events=events), 40)
        self.assertEqual((out["mark"]["price"], out["mark"]["blocked_by_seq"]), ("121", None))
        self.assertEqual(len(out["as_of"]["missing"]), 2)
        self.assertEqual(out["difference"]["status"], "estimate")
        self.assertTrue(out["difference"]["mark_used"])


class ReportFields(unittest.TestCase):
    """Показанные поля равны фактическим аргументам и выводам этапа 1."""

    def test_calls_store_the_exact_arguments(self):
        seen = []

        def spy(side, qty, entry, entry_fee, full, partial, mark=None):
            seen.append(json.loads(json.dumps(
                {"side": side, "qty": qty, "entry": entry, "entry_fee": entry_fee,
                 "full": full, "partial": partial, "mark": mark})))
            return compare(side, qty, entry, entry_fee, full, partial, mark)

        for scenario, cutoff in Stage1Reproduction.CASES:
            del seen[:]
            out = replay(scenario, cutoff, compare=spy)
            self.assertEqual([call["args"] for call in out["stage1_calls"]], seen)
            self.assertEqual(reproduce(out), [])

    def test_mark_shown_and_mark_used(self):
        done = replay(confirmed([F1, P1, P2]), 30)
        self.assertEqual(done["mark"]["price"], "121")
        self.assertEqual(done["mark"]["used_by"], [])
        self.assertFalse(done["difference"]["mark_used"])
        for name in ("full", "partial"):
            self.assertEqual(done["variants"][name]["stage1_mark"], "121")     # передана
            self.assertFalse(done["variants"][name]["stage1_mark_used"])       # но не применена
        mixed = replay(confirmed([F1, P1]), 30)
        self.assertEqual(mixed["mark"]["used_by"], ["partial"])
        self.assertTrue(mixed["difference"]["mark_used"])
        self.assertEqual(mixed["difference"]["status"], "estimate")
        self.assertFalse(mixed["variants"]["full"]["stage1_mark_used"])
        self.assertTrue(mixed["variants"]["partial"]["stage1_mark_used"])

    def test_scope_of_the_stage1_report(self):
        out = replay(confirmed([F1, dict(P1, available_ts=70), P2]), 30)
        self.assertEqual(out["variants"]["full"]["stage1_scope"], "all_executions")
        part = out["variants"]["partial"]
        self.assertEqual(part["stage1_scope"], "undisputed_only")
        self.assertEqual(part["stage1"]["remaining_qty"], part["remaining"]["qty"])
        self.assertEqual(part["remaining"]["status"], "upper_bound")
        blocked = replay(confirmed([F1, P1, P2, fill("partial", "P3", 3, "1", "125", "0.01", 30)]), 30)
        part = blocked["variants"]["partial"]
        self.assertEqual((part["stage1_scope"], part["stage1_mark"], part["stage1_mark_used"],
                          part["stage1_call"]), (None, None, False, None))
        # Исполнения показаны, но в этап 1 не переданы: в аргументах пустая заглушка.
        self.assertEqual(len(part["executions"]), 3)
        self.assertEqual(blocked["stage1_calls"][0]["placeholders"], ["partial"])

    def test_field_tampering_is_detected(self):
        mutations = {
            "executions vs args": lambda r: r["variants"]["partial"]["executions"][0].update(qty="1.5"),
            "remaining vs stage1": lambda r: r["variants"]["partial"]["remaining"].update(qty="0.5"),
            "ledger vs executions": lambda r: r["variants"]["partial"]["remaining"]["ledger"].pop(),
            "ledger tail": lambda r: r["variants"]["partial"]["remaining"]["ledger"][-1].update(
                remaining_after="0.25"),
            "mark used flag": lambda r: r["variants"]["partial"].update(stage1_mark_used=False),
            "mark used_by": lambda r: r["mark"].update(used_by=["full", "partial"]),
            "shown mark": lambda r: r["mark"].update(price="1"),
            "difference flag": lambda r: r["difference"].update(mark_used=False),
            "scope": lambda r: r["variants"]["full"].update(stage1_scope="undisputed_only"),
            "reads": lambda r: r["stage1_calls"][0].update(reads=["full"]),
            "placeholder": lambda r: r["stage1_calls"][0].update(placeholders=["partial"]),
            "passed flag": lambda r: r["variants"]["full"].update(stage1_passed=False),
            "reason on known": lambda r: r["variants"]["full"]["reasons"].append({"code": "FILL_GAP"}),
        }
        good = replay(confirmed([F1, P1]), 30)
        self.assertEqual(reproduce(good), [])
        for label, mutate in mutations.items():
            bad = copy.deepcopy(good)
            mutate(bad)
            self.assertNotEqual(reproduce(bad), [], label)
        second = replay(confirmed([F1, dict(P1, available_ts=70), P2]), 30)
        bad = copy.deepcopy(second)
        bad["stage1_calls"][1]["args"]["qty"] = "3"
        self.assertNotEqual(reproduce(bad), [])

    def test_result_is_json_and_does_not_share_objects_with_calls(self):
        out = replay(confirmed([F1, P1]), 30)
        out["stage1_calls"][0]["args"]["partial"][0]["qty"] = "9"
        self.assertEqual(out["variants"]["partial"]["executions"][0]["qty"], "1")
        self.assertEqual(json.loads(json.dumps(replay(confirmed([F1, P1]), 30)))["schema"], RESULT_SCHEMA)
        # Аргументы разных вызовов не делят объекты между собой.
        two_calls = replay(confirmed([F1, dict(P1, available_ts=70), P2]), 30)
        first, second = two_calls["stage1_calls"]
        self.assertEqual((first["args"]["mark"], second["args"]["mark"]), ("121", None))
        first["args"]["partial"][0]["qty"] = "9"
        first["args"]["full"].append("x")
        self.assertEqual(second["args"]["partial"][0]["qty"], "1")
        self.assertEqual(len(second["args"]["full"]), 1)
        self.assertEqual(two_calls["variants"]["full"]["executions"][0]["qty"], "2")


# ============================================================ этап 4

def leaves(node, path=()):
    if isinstance(node, dict):
        for key, value in node.items():
            yield from leaves(value, path + (key,))
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from leaves(value, path + (index,))
    else:
        yield path, node


def put(root, path, value):
    for key in path[:-1]:
        root = root[key]
    root[path[-1]] = value


def truthful(rng, qty="4"):
    """Честные потоки двух источников: сверки сказаны по истине, доставка с опозданием.

    Возвращает сценарий и истину: все исполнения partial, включая ещё не
    доставленные. Источник сообщает сверку (ts, count): count — число его
    исполнений строго до ts плюс произвольная начальная часть исполнений
    ровно в момент ts.
    """
    fills, points, truth = [], [], []
    left = Fraction(qty)
    for source in (SRC_A, SRC_B):
        ts, rows = rng.randint(5, 20), []
        for seq in range(1, rng.randint(0, 3) + 1):
            piece = min(left, Fraction(rng.choice(("0.5", "1", "1.5"))))
            if piece == 0:
                break
            left -= piece
            ts += rng.choice((0, 0, 5, 10, 20))
            rows.append(fill("partial", "%s%d" % (source[-1].upper(), seq), seq, str(float(piece)),
                             str(rng.randint(80, 125)), "0.0%d" % seq, ts,
                             ts + rng.choice((0, 0, 3, 15, 40)), source=source))
        fills += rows
        truth += rows
        for _ in range(rng.randint(0, 3)):
            at = rng.choice((10, 20, 25, 30, 40, 50, 60, 70))
            before = sum(1 for row in rows if row["ts"] < at)
            same = sum(1 for row in rows if row["ts"] == at)
            points.append(checkpoint("partial", before + rng.randint(0, same), at,
                                     at + rng.choice((0, 0, 5, 20)), source=source))
    rng.shuffle(fills)
    rng.shuffle(points)
    scenario = two(fills, points, events=[tick(1, "105"), tick(3, "111"), tick(6, "97")])
    scenario["qty"] = qty
    scenario["side"] = rng.choice(("long", "short"))
    return scenario, truth


class CutoffCompleteness(unittest.TestCase):
    """Что именно доказано о полноте потока на общей отсечке."""

    # Эпизод: второе исполнение (ts 30) подтверждено с опозданием, отчёт пришёл в 50.
    # Сверка «к 25 выдан 1» известна сразу, сверка «к 35 выдано 2» — в 45.
    EPISODE = confirmed(
        [F1, P1, dict(P2, available_ts=50)],
        events=[tick(1, "105"), tick(2, "111"), tick(3, "121"), tick(4, "118"), tick(5, "119")],
        checkpoints=[checkpoint("partial", 1, 25), checkpoint("partial", 2, 35, 45)])

    def test_episode_before_and_after_the_missing_report(self):
        rows = []
        for cutoff in (30, 44, 45, 49, 50):
            out = replay(self.EPISODE, cutoff)
            self.assertEqual(reproduce(out), [])
            part = out["variants"]["partial"]
            rows.append((cutoff, part["outcome"], codes(part), part["completeness"]["basis"],
                         part["completeness"]["complete_before"], part["remaining"]["qty"],
                         part["remaining"]["status"], part["stage1"]["status"], net(part),
                         out["difference"]["status"], out["difference"]["partial_minus_full"]))
            # Известная вторая альтернатива на каждой отсечке.
            self.assertEqual((out["variants"]["full"]["outcome"], net(out["variants"]["full"])),
                             ("known", "39.852"))
        self.assertEqual(rows, [
            # До: по полученному остаток 1, полнота доказана строго до 25, оценка по цене 121.
            (30, "known", [], "checkpoint", 25, "1", "complete_before_horizon",
             "estimate", "30.878", "estimate", "-8.974"),
            (44, "known", [], "checkpoint", 25, "1", "complete_before_horizon",
             "estimate", "27.878", "estimate", "-11.974"),
            # Сверка обещает второй отчёт, которого ещё нет: числа нет.
            (45, "unknown", ["FILL_GAP"], "not_established", None, "1", "upper_bound",
             "unknown", None, "unknown", None),
            (49, "unknown", ["FILL_GAP"], "not_established", None, "1", "upper_bound",
             "unknown", None, "unknown", None),
            # После: отчёт доступен, объём закрыт, итог окончательный.
            (50, "known", [], "volume_closed", 35, "0", "closed",
             "final", "29.854", "final", "-9.998"),
        ])
        # Оценка «до» была выше итога: исполнение по 120 в момент 30 уже
        # состоялось, но на отсечках 30 и 44 о нём ещё нельзя было знать.
        before = replay(self.EPISODE, 30)["variants"]["partial"]
        self.assertEqual(before["completeness"], {
            "basis": "checkpoint", "complete_before": 25, "lag": 5, "unverified_from": 25,
            "fills_at_or_after_horizon": 0, "policy_max_age": None, "policy_met": True})
        # Строгий предел возраста сверки превращает ту же оценку в отказ.
        strict = replay(self.EPISODE, 30, max_checkpoint_age=4)["variants"]["partial"]
        self.assertEqual((codes(strict), net(strict), strict["completeness"]["policy_met"]),
                         (["COMPLETENESS_STALE"], None, False))
        self.assertEqual(strict["reasons"][0]["sources"], [{"source": SOURCE, "age": 5}])

    def test_exact_checkpoint_proves_strictly_before_its_moment(self):
        # Сверка ровно на отсечке: «к 30 выдан 1». Исполнение №2 в тот же момент 30
        # ей не противоречит и приходит позже.
        scenario = confirmed([F1, P1, dict(P2, available_ts=40)],
                             checkpoints=[checkpoint("partial", 1, 30)])
        out = replay(scenario, 30, max_checkpoint_age=0)
        part = out["variants"]["partial"]
        self.assertEqual((part["outcome"], part["remaining"]["qty"]), ("known", "1"))
        self.assertEqual(part["completeness"], {
            "basis": "checkpoint", "complete_before": 30, "lag": 0, "unverified_from": 30,
            "fills_at_or_after_horizon": 0, "policy_max_age": 0, "policy_met": True})
        later = replay(scenario, 40, max_checkpoint_age=10)["variants"]["partial"]
        self.assertEqual((later["outcome"], codes(later), later["remaining"]["qty"],
                          later["completeness"]["basis"]), ("known", [], "0", "volume_closed"))

    def test_exact_and_stale_checkpoint_against_the_limit(self):
        scenario = confirmed([F1, P1], checkpoints=[checkpoint("partial", 1, 22)])
        for cutoff, limit, lag, met in [(22, 0, 0, True), (23, 0, 1, False), (30, 8, 8, True),
                                        (31, 8, 9, False), (90, None, 68, True)]:
            part = replay(scenario, cutoff, max_checkpoint_age=limit)["variants"]["partial"]
            block = part["completeness"]
            self.assertEqual((block["lag"], block["policy_met"], block["policy_max_age"]),
                             (lag, met, limit), cutoff)
            self.assertEqual(part["outcome"], "known" if met else "unknown")
            self.assertEqual(codes(part), [] if met else ["COMPLETENESS_STALE"])
            self.assertEqual(part["remaining"]["status"], "complete_before_horizon")
        # Сверка известна позже своего момента: до доставки её нет.
        late = confirmed([F1, P1], checkpoints=[checkpoint("partial", 1, 22, 28)])
        self.assertEqual(replay(late, 27)["variants"]["partial"]["completeness"]["basis"],
                         "reports_only")
        self.assertEqual(replay(late, 28)["variants"]["partial"]["completeness"]["lag"], 6)

    def test_reports_only_is_labelled_and_never_called_confirmed(self):
        out = replay(confirmed([F1, P1]), 30)
        part = out["variants"]["partial"]
        self.assertEqual((part["outcome"], part["remaining"]["status"]), ("known", "reported_only"))
        self.assertEqual(part["completeness"], {
            "basis": "reports_only", "complete_before": None, "lag": None, "unverified_from": 0,
            "fills_at_or_after_horizon": None, "policy_max_age": None, "policy_met": True})
        self.assertEqual(out["difference"]["completeness"],
                         {"full": "volume_closed", "partial": "reports_only"})
        self.assertEqual(out["policy"], {"max_mark_age": None, "max_checkpoint_age": None})
        self.assertEqual(out["position"],
                         {"side": "long", "qty": "2", "entry": "100", "entry_fee": "0.1"})

    def test_fill_after_the_horizon_is_counted_and_shown(self):
        scenario = confirmed([P1, P2], qty="3", checkpoints=[checkpoint("partial", 1, 25)])
        part = replay(scenario, 30)["variants"]["partial"]
        self.assertEqual((part["outcome"], part["remaining"]["qty"]), ("known", "1"))
        self.assertEqual((part["completeness"]["complete_before"],
                          part["completeness"]["fills_at_or_after_horizon"]), (25, 1))

    def test_delayed_confirmation_that_contradicts_an_earlier_checkpoint(self):
        # Источник сказал «к 25 выдано 0», а позже сообщил исполнение с ts 20.
        scenario = confirmed([F1, dict(P1, available_ts=40)],
                             checkpoints=[checkpoint("partial", 0, 25)])
        early = replay(scenario, 30, max_checkpoint_age=10)["variants"]["partial"]
        self.assertEqual((early["outcome"], early["remaining"]["qty"],
                          early["completeness"]["complete_before"]), ("known", "2", 25))
        late = replay(scenario, 40, max_checkpoint_age=20)["variants"]["partial"]
        self.assertEqual(codes(late), ["CHECKPOINT_CONFLICT", "COMPLETENESS_STALE"])
        self.assertEqual((late["completeness"]["basis"], late["completeness"]["complete_before"],
                          late["remaining"]["status"], net(late)),
                         ("not_established", None, "upper_bound", None))
        self.assertEqual(late["remaining"]["streams"][0]["status"], "conflict")

    def test_coinciding_stamps_at_the_cutoff(self):
        # Цена, исполнение, сверка и отсечка в один момент 30.
        scenario = confirmed([F1, P1, dict(P2, qty="0.5")],
                             checkpoints=[checkpoint("partial", 2, 30), checkpoint("partial", 1, 30),
                                          checkpoint("full", 1, 30), checkpoint("full", 0, 30)])
        out = replay(scenario, 30, max_checkpoint_age=0, max_mark_age=0)
        self.assertEqual(reproduce(out), [])
        part = out["variants"]["partial"]
        self.assertEqual((part["outcome"], part["remaining"]["qty"], part["stage1_mark"]),
                         ("known", "0.5", "121"))
        self.assertEqual(part["remaining"]["streams"][0]["checkpoint"]["count"], 2)
        self.assertEqual(part["remaining"]["streams"][0]["checkpoints"], 2)
        self.assertEqual(part["completeness"]["fills_at_or_after_horizon"], 1)
        # Те же записи, но отсечка на шаг раньше: ничего из момента 30 не видно.
        earlier = replay(scenario, 29)
        self.assertEqual(earlier["as_of"]["visible_checkpoints"], 0)
        self.assertEqual(ids(earlier["variants"]["partial"]), ["confirmed:P1"])
        self.assertEqual(earlier["mark"]["price"], "111")

    def test_gap_inside_at_the_tail_and_below_the_checkpoint(self):
        p3 = fill("partial", "P3", 3, "0.5", "125", "0.01", 35)
        cases = [
            # пропуск внутри виден без сверки
            ([P1, p3], [], [[2, 2]]),
            # пропуск в хвосте виден только по сверке
            ([P1], [checkpoint("partial", 3, 40)], [[2, 3]]),
            # пропуск в начале
            ([P2], [], [[1, 1]]),
            # сверка требует больше, чем видно, и внутри тоже дыра
            ([p3], [checkpoint("partial", 4, 40)], [[1, 2], [4, 4]]),
        ]
        for fills, points, missing in cases:
            out = replay(confirmed([F1] + fills, qty="4", checkpoints=points,
                                   events=[tick(1, "105"), tick(4, "118")]), 40)
            part = out["variants"]["partial"]
            self.assertEqual(codes(part), ["FILL_GAP"])
            self.assertEqual(part["reasons"][0]["missing_seq"], missing)
            self.assertEqual((part["completeness"]["basis"], part["remaining"]["status"],
                              part["remaining"]["streams"][0]["status"]),
                             ("not_established", "upper_bound", "gap"))
            self.assertEqual(part["stage1_scope"], "undisputed_only")
            self.assertIsNone(net(part))
            self.assertEqual(reproduce(out), [])
        # Хвост без сверки не виден вовсе: это не пропуск, а «только полученное».
        blind = replay(confirmed([P1], qty="4"), 40)["variants"]["partial"]
        self.assertEqual((blind["outcome"], blind["completeness"]["basis"]), ("known", "reports_only"))

    def test_several_sources_horizon_is_the_oldest_and_silent_source_needs_zero(self):
        fills = [A1, B1]
        base = dict(two(fills), qty="3")
        both = dict(base, fill_checkpoints=[checkpoint("partial", 1, 40, source=SRC_A),
                                            checkpoint("partial", 1, 28, source=SRC_B)])
        part = replay(both, 40)["variants"]["partial"]
        self.assertEqual((part["completeness"]["basis"], part["completeness"]["complete_before"],
                          part["completeness"]["lag"]), ("checkpoint", 28, 12))
        self.assertEqual([s["complete_before"] for s in part["remaining"]["streams"]], [40, 28])
        one = dict(base, fill_checkpoints=[checkpoint("partial", 1, 40, source=SRC_A)])
        part = replay(one, 40)["variants"]["partial"]
        self.assertEqual((part["outcome"], part["completeness"]["basis"],
                          part["completeness"]["complete_before"]), ("known", "reports_only", None))
        # Источник без исполнений тоже обязан подтвердить ноль.
        silent = dict(two([A1]), qty="3",
                      fill_checkpoints=[checkpoint("partial", 1, 40, source=SRC_A)])
        part = replay(silent, 40, max_checkpoint_age=5)["variants"]["partial"]
        self.assertEqual(part["reasons"][0]["sources"], [{"source": SRC_B, "age": None}])
        silent["fill_checkpoints"].append(checkpoint("partial", 0, 38, source=SRC_B))
        part = replay(silent, 40, max_checkpoint_age=5)["variants"]["partial"]
        self.assertEqual((part["outcome"], part["completeness"]["complete_before"]), ("known", 38))

    def test_volume_closed_needs_no_checkpoint_but_hard_reasons_still_block(self):
        out = replay(confirmed([F1, P1, P2]), 90, max_checkpoint_age=0)
        self.assertEqual(out["difference"]["status"], "final")
        self.assertEqual(out["difference"]["completeness"],
                         {"full": "volume_closed", "partial": "volume_closed"})
        # Объём сходится, но в потоке дыра: закрытым вариант не считается.
        holed = replay(confirmed([F1, P1, dict(P2, seq=3)]), 90, max_checkpoint_age=0)
        part = holed["variants"]["partial"]
        self.assertEqual(codes(part), ["FILL_GAP", "COMPLETENESS_STALE"])
        self.assertEqual((part["remaining"]["qty"], part["remaining"]["status"],
                          part["completeness"]["basis"], part["stage1"]),
                         ("0", "upper_bound", "not_established", None))

    def test_truthful_sources_with_delays(self):
        """Честные источники с опозданиями: что обещано блоком полноты, то и верно.

        Проверяется против истины, которой модуль не видит: все исполнения
        строго до complete_before учтены; закрытый объём означает, что учтено
        всё; остаток никогда не меньше истинного на отсечке; необратимых
        отказов нет; когда всё доставлено, вариант известен и равен истине.
        """
        rng = random.Random(1328)
        seen = {"checkpoint": 0, "volume_closed": 0, "reports_only": 0, "not_established": 0}
        stale = strict_known = 0
        for case in range(250):
            scenario, truth = truthful(rng, qty=rng.choice(("2", "3", "4")))
            qty = Fraction(scenario["qty"])
            for cutoff in (15, 25, 30, 40, 55, 70, 200):
                for limit in (None, 0, 12):
                    out = replay(scenario, cutoff, max_checkpoint_age=limit)
                    self.assertEqual(reproduce(out), [])
                    part = out["variants"]["partial"]
                    block = part["completeness"]
                    seen[block["basis"]] += 1
                    self.assertLessEqual(set(codes(part)), {"FILL_GAP", "COMPLETENESS_STALE"})
                    shown = {e["fill_id"] for e in part["executions"]}
                    self.assertLessEqual(shown, {row["fill_id"] for row in truth})
                    self.assertTrue(all(row["available_ts"] <= cutoff for row in truth
                                        if row["fill_id"] in shown))
                    happened = sum(Fraction(row["qty"]) for row in truth if row["ts"] <= cutoff)
                    self.assertGreaterEqual(Fraction(part["remaining"]["qty"]), qty - happened)
                    if block["basis"] == "checkpoint":
                        before = {row["fill_id"] for row in truth
                                  if row["ts"] < block["complete_before"]}
                        self.assertLessEqual(before, shown)
                        self.assertEqual(block["lag"], cutoff - block["complete_before"])
                        self.assertEqual(block["policy_met"], limit is None or block["lag"] <= limit)
                        self.assertEqual(block["fills_at_or_after_horizon"], len(shown - before))
                    if block["basis"] == "volume_closed":
                        self.assertEqual(shown, {row["fill_id"] for row in truth})
                        self.assertEqual(part["outcome"], "known")
                    if "COMPLETENESS_STALE" in codes(part):
                        stale += 1
                        self.assertIsNone(net(part))
                    if limit == 0 and part["outcome"] == "known" and block["basis"] == "checkpoint":
                        strict_known += 1
                        # Всё, что случилось строго до отсечки, учтено.
                        self.assertEqual(
                            Fraction(part["remaining"]["qty"]),
                            qty - sum(Fraction(row["qty"]) for row in truth
                                      if row["ts"] < cutoff or row["fill_id"] in shown))
                    if cutoff == 200 and limit is None:
                        self.assertEqual((part["outcome"], shown),
                                         ("known", {row["fill_id"] for row in truth}))
        self.assertTrue(all(count > 100 for count in seen.values()), seen)
        self.assertGreater(stale, 100)
        self.assertGreater(strict_known, 3)


class Claims(unittest.TestCase):
    """Какие утверждения отчёт делает в каждом режиме и чем они помечены."""

    def test_modeled_claims_nothing_about_fills_or_their_completeness(self):
        for cutoff in (25, 30):
            out = replay(modeled(PRICES), cutoff, max_mark_age=10)
            self.assertIsNone(out["fill_contract"])
            self.assertIsNone(out["difference"]["completeness"])
            self.assertEqual(out["policy"], {"max_mark_age": 10, "max_checkpoint_age": None})
            self.assertEqual((out["as_of"]["visible_fills"], out["as_of"]["visible_checkpoints"]),
                             (None, None))
            for name in ("full", "partial"):
                report = out["variants"][name]
                self.assertIsNone(report["completeness"])
                self.assertIsNone(report["remaining"]["streams"])
                self.assertEqual(report["remaining"]["status"], "modeled")
                for line in report["remaining"]["ledger"]:
                    self.assertEqual(line["basis"], "modeled_from_price")
                    self.assertEqual(sorted(line["data"]), ["events_seq", "known_at"])
        # Поток цен доказан только до последнего сплошного наблюдения.
        out = replay(modeled(PRICES), 25)
        self.assertEqual(out["as_of"]["events_through"], {"seq": 2, "ts": 20, "available_ts": 20})
        holed = replay(modeled([tick(1, "105"), tick(3, "121")]), 30)
        self.assertEqual(holed["as_of"]["events_through"], {"seq": 1, "ts": 10, "available_ts": 10})
        self.assertEqual(holed["as_of"]["missing"][0]["from_seq"], 2)
        self.assertIsNone(replay(modeled([tick(2, "111")]), 30)["as_of"]["events_through"])
        self.assertIsNone(replay(modeled(PRICES), 5)["as_of"]["events_through"])

    def test_confirmed_status_follows_the_basis(self):
        p3 = fill("partial", "P3", 3, "1", "125", "0.01", 30)
        table = [
            (confirmed([F1, P1, P2]), {}, "known", "volume_closed", "closed"),
            (confirmed([F1, P1], checkpoints=[checkpoint("partial", 1, 30)]), {},
             "known", "checkpoint", "complete_before_horizon"),
            (confirmed([F1, P1]), {}, "known", "reports_only", "reported_only"),
            (confirmed([F1, P1]), {"max_checkpoint_age": 9}, "unknown", "reports_only",
             "reported_only"),
            (confirmed([F1, P1, dict(P2, seq=3)], qty="3"), {}, "unknown", "not_established",
             "upper_bound"),
            (confirmed([F1, P1, P2, p3]), {}, "unknown", "not_established", "unknown"),
        ]
        for scenario, limits, outcome, basis, status in table:
            out = replay(scenario, 30, **limits)
            part = out["variants"]["partial"]
            self.assertEqual((part["outcome"], part["completeness"]["basis"],
                              part["remaining"]["status"]), (outcome, basis, status))
            self.assertEqual(out["difference"]["completeness"]["partial"], basis)
            self.assertEqual(reproduce(out), [])
            # Число разности есть только при двух известных вариантах.
            self.assertEqual(out["difference"]["partial_minus_full"] is not None,
                             outcome == "known" and out["variants"]["full"]["outcome"] == "known")

    def test_known_second_alternative_survives_every_refusal(self):
        p3 = fill("partial", "P3", 3, "1", "125", "0.01", 30)
        refusals = {
            "FILL_GAP": (confirmed([F1, P2]), {}),
            "COMPLETENESS_STALE": (confirmed([F1, P1], checkpoints=[checkpoint("partial", 1, 10)]),
                                   {"max_checkpoint_age": 5}),
            "CHECKPOINT_CONFLICT": (confirmed([F1, P1], checkpoints=[checkpoint("partial", 0, 25)]), {}),
            "FILL_ORDER": (confirmed([F1, dict(P1, ts=30, available_ts=30), dict(P2, ts=20)]), {}),
            "FILL_CONFLICT": (confirmed([F1, P1, dict(P1, qty="0.5")]), {}),
            "OVERFILL": (confirmed([F1, P1, P2, p3]), {}),
            "ORIGIN_UNDECLARED": (confirmed([F1, fill("partial", "PX", 1, "1", "110", "0.022", 20,
                                                      source="other")]), {}),
            "FILL_INVALID": (confirmed([F1, dict(P1, price="x")]), {}),
        }
        for code, (scenario, limits) in refusals.items():
            out = replay(scenario, 30, **limits)
            part, full = out["variants"]["partial"], out["variants"]["full"]
            self.assertIn(code, codes(part), code)
            self.assertIsNone(part["stage1_mark"])
            self.assertTrue(part["stage1"] is None or part["stage1"]["total_net"] is None)
            self.assertEqual((full["outcome"], full["reasons"], net(full),
                              full["stage1_scope"]), ("known", [], "39.852", "all_executions"))
            self.assertEqual((out["difference"]["status"], out["difference"]["partial_minus_full"]),
                             ("unknown", None))
            self.assertEqual({r["variant"] for r in out["difference"]["reasons"]}, {"partial"})
            self.assertEqual(reproduce(out), [])
        # И в обратную сторону: неизвестен full, partial сохраняет итог.
        out = replay(confirmed([dict(F1, seq=2), P1, P2]), 30)
        self.assertEqual(codes(out["variants"]["full"]), ["FILL_GAP"])
        self.assertEqual(net(out["variants"]["partial"]), "29.854")
        # modeled: то же свойство.
        out = replay(modeled([tick(1, "111"), bar(2, "89", "121", "100")]), 20)
        known = [n for n in ("full", "partial") if out["variants"][n]["outcome"] == "known"]
        self.assertEqual(out["difference"]["partial_minus_full"], None)
        self.assertEqual(reproduce(out), [])
        self.assertLess(len(known), 2)


class LedgerToStage1(unittest.TestCase):
    """Каждый шаг журнала против независимого счёта и против отчёта этапа 1."""

    def recount(self, out):
        sign = 1 if out["position"]["side"] == "long" else -1
        entry = Fraction(out["position"]["entry"])
        for name in ("full", "partial"):
            report = out["variants"][name]
            rest = Fraction(out["position"]["qty"])
            realized, fees = Fraction(0), Fraction(out["position"]["entry_fee"])
            known_at = 0
            call = None if report["stage1_call"] is None else out["stage1_calls"][report["stage1_call"]]
            for index, line in enumerate(report["remaining"]["ledger"]):
                step = sign * Fraction(line["qty"]) * (Fraction(line["price"]) - entry)
                rest -= Fraction(line["qty"])
                realized += step
                fees += Fraction(line["fee"])
                known_at = max(known_at, line["data"].get("available_ts", line["data"].get("known_at")))
                self.assertEqual(Fraction(line["gross"]), step)
                self.assertEqual(Fraction(line["realized_gross_after"]), realized)
                self.assertEqual(Fraction(line["fees_after"]), fees)
                self.assertEqual(line["known_at"], known_at)
                self.assertLessEqual(known_at, out["cutoff"])
                if line["remaining_after"] is not None:
                    self.assertEqual(Fraction(line["remaining_after"]), rest)
                if call is None:
                    self.assertIsNone(line["stage1_index"])
                else:
                    # Строка журнала — это ровно элемент аргумента этапа 1 с тем же номером.
                    passed = call["args"][name][line["stage1_index"]]
                    self.assertEqual(passed, {k: line[k] for k in ("id", "qty", "price", "fee")})
            stage1 = report["stage1"]
            if stage1 is None:
                continue
            self.assertEqual(len(call["args"][name]), len(report["remaining"]["ledger"]))
            self.assertEqual(Fraction(stage1["remaining_qty"]), rest)
            self.assertEqual(Fraction(stage1["realized_gross"]), realized)
            self.assertEqual(Fraction(stage1["fees_paid"]), fees)
            if stage1["status"] == "final":
                self.assertEqual(Fraction(stage1["total_net"]), realized - fees)
            elif stage1["status"] == "estimate":
                open_part = sign * rest * (Fraction(report["stage1_mark"]) - entry)
                self.assertEqual(Fraction(stage1["unrealized_gross"]), open_part)
                self.assertEqual(Fraction(stage1["total_net"]), realized + open_part - fees)
            else:
                self.assertIsNone(stage1["total_net"])

    def test_fixed_cases_in_both_modes(self):
        for scenario, cutoff in Stage1Reproduction.CASES + [
                (CutoffCompleteness.EPISODE, 30), (CutoffCompleteness.EPISODE, 45),
                (CutoffCompleteness.EPISODE, 50),
                (confirmed([F1, P1], side="short"), 30), (modeled(PRICES, side="short"), 30)]:
            out = json.loads(json.dumps(replay(scenario, cutoff)))
            self.recount(out)
            self.assertEqual(reproduce(out), [])

    def test_short_example_by_hand(self):
        # Шорт 2 по 100, вход 0.1. Закрыто 0.5 по 90 (комиссия 0.01) и 1 по 95 (0.02).
        fills = [fill("partial", "S1", 1, "0.5", "90", "0.01", 20),
                 fill("partial", "S2", 2, "1", "95", "0.02", 30)]
        out = replay(confirmed(fills, side="short", events=[tick(1, "98"), tick(3, "96")]), 30)
        part = out["variants"]["partial"]
        self.assertEqual(part["remaining"]["opening"],
                         {"qty": "2", "realized_gross": "0", "fees": "0.1"})
        self.assertEqual([(l["stage1_index"], l["gross"], l["realized_gross_after"], l["fees_after"],
                           l["remaining_after"]) for l in part["remaining"]["ledger"]],
                         [(0, "5", "5", "0.11", "1.5"), (1, "5", "10", "0.13", "0.5")])
        # Остаток 0.5 по цене 96: (100 - 96) * 0.5 = 2; итог 10 + 2 - 0.13.
        self.assertEqual(part["stage1"], {
            "status": "estimate", "remaining_qty": "0.5", "realized_gross": "10",
            "fees_paid": "0.13", "unrealized_gross": "2", "total_net": "11.87"})
        # full без исполнений: 2 * (100 - 96) - 0.1.
        self.assertEqual(net(out["variants"]["full"]), "7.9")
        self.assertEqual(out["difference"]["partial_minus_full"], "3.97")

    def test_lines_not_passed_to_stage1_have_no_index(self):
        p3 = fill("partial", "P3", 3, "1", "125", "0.01", 30)
        over = replay(confirmed([F1, P1, P2, p3]), 30)["variants"]["partial"]
        self.assertEqual([(l["stage1_index"], l["remaining_after"], l["realized_gross_after"])
                          for l in over["remaining"]["ledger"]],
                         [(None, None, "10"), (None, None, "30"), (None, None, "55")])
        half = replay(confirmed([fill("full", "F1", 1, "1", "120", "0.024", 30)]), 30)["variants"]["full"]
        self.assertEqual([(l["stage1_index"], l["remaining_after"]) for l in half["remaining"]["ledger"]],
                         [(None, "1")])
        # Бесспорная часть при пропуске передаётся и нумеруется.
        gap = replay(confirmed([F1, P1, dict(P2, seq=3)], qty="3"), 30)["variants"]["partial"]
        self.assertEqual([l["stage1_index"] for l in gap["remaining"]["ledger"]], [0, 1])
        self.assertEqual((gap["stage1_scope"], gap["stage1"]["realized_gross"],
                          gap["remaining"]["ledger"][-1]["realized_gross_after"]),
                         ("undisputed_only", "30", "30"))

    def test_random_truthful_streams(self):
        rng = random.Random(404)
        for case in range(120):
            scenario, _ = truthful(rng, qty=rng.choice(("2", "3", "4")))
            for cutoff in (15, 30, 45, 70, 200):
                out = json.loads(json.dumps(replay(scenario, cutoff, max_checkpoint_age=rng.choice(
                    (None, 0, 15)), max_mark_age=rng.choice((None, 20)))))
                self.recount(out)
                self.assertEqual(reproduce(out), [])


class ReportDamage(unittest.TestCase):
    """Собственные случаи порчи отчёта: каждая должна быть замечена reproduce."""

    BASES = {
        "closed": (confirmed([F1, P1, P2], checkpoints=[checkpoint("partial", 2, 30)]), 30, {}),
        "estimate": (confirmed([F1, P1], checkpoints=[checkpoint("partial", 1, 25),
                                                     checkpoint("full", 1, 30)]),
                     30, {"max_checkpoint_age": 5, "max_mark_age": 5}),
        "gap": (confirmed([F1, dict(P1, available_ts=70), P2]), 30, {}),
        "stale": (confirmed([F1, P1], checkpoints=[checkpoint("partial", 1, 20)]), 30,
                  {"max_checkpoint_age": 5}),
        "two": (two([FA, A1, B1, dict(A1, available_ts=22)],
                    [checkpoint("partial", 1, 25, source=SRC_A),
                     checkpoint("partial", 1, 25, source=SRC_B)]), 30, {}),
        "modeled": (modeled(PRICES), 30, {}),
        "modeled_open": (modeled(PRICES), 25, {}),
    }

    def base(self, label):
        scenario, cutoff, limits = self.BASES[label]
        out = json.loads(json.dumps(replay(scenario, cutoff, **limits)))
        self.assertEqual(reproduce(out), [], label)
        return out

    def test_named_damage(self):
        part = lambda r: r["variants"]["partial"]
        line = lambda r, i=0: part(r)["remaining"]["ledger"][i]
        stream = lambda r, i=0: part(r)["remaining"]["streams"][i]
        cases = [
            # журнал и его арифметика
            ("closed", "середина журнала: остаток", lambda r: line(r).update(remaining_after="1.5")),
            ("closed", "середина журнала: объём согласован с исполнением, но не с остатком",
             lambda r: (line(r).update(qty="0.5"), part(r)["executions"][0].update(qty="0.5"))),
            ("closed", "вклад шага", lambda r: line(r).update(gross="11")),
            ("closed", "нарастающий итог", lambda r: line(r, 1).update(realized_gross_after="31")),
            ("closed", "комиссии итогом", lambda r: line(r, 1).update(fees_after="0.145")),
            ("closed", "цена строки", lambda r: line(r).update(price="111")),
            ("closed", "строки переставлены", lambda r: part(r)["remaining"]["ledger"].reverse()),
            ("closed", "строки и исполнения переставлены вместе", lambda r: (
                part(r)["remaining"]["ledger"].reverse(), part(r)["executions"].reverse())),
            ("closed", "строка удвоена вместе с исполнением", lambda r: (
                part(r)["remaining"]["ledger"].append(copy.deepcopy(line(r, 1))),
                part(r)["executions"].append(copy.deepcopy(part(r)["executions"][1])))),
            ("closed", "место в аргументе этапа 1", lambda r: line(r, 1).update(stage1_index=0)),
            ("closed", "начальная строка", lambda r: part(r)["remaining"]["opening"].update(fees="0")),
            ("closed", "позиция", lambda r: r["position"].update(entry="101")),
            ("closed", "сторона позиции и вызова вместе", lambda r: (
                r["position"].update(side="short"), r["stage1_calls"][0]["args"].update(side="short"))),
            ("estimate", "отчёт этапа 1 и вызов согласованы между собой, но не с журналом",
             lambda r: (line(r).update(fee="0.5", fees_after="0.6"))),
            # время и свидетельства
            ("closed", "время известности остатка", lambda r: line(r, 1).update(known_at=20)),
            ("closed", "запись из будущего", lambda r: (
                line(r, 1)["data"].update(available_ts=31), line(r, 1).update(known_at=31),
                line(r, 1)["data"]["evidence"][0].update(available_ts=31),
                part(r)["executions"][1].update(available_ts=31))),
            ("closed", "отчёт раньше исполнения", lambda r: (
                line(r, 1)["data"].update(ts=40), part(r)["executions"][1].update(ts=40))),
            ("two", "свидетельство: путь не от ранней копии",
             lambda r: line(r)["data"].update(path="fills[3]")),
            ("two", "свидетельство: копий меньше, чем учтено",
             lambda r: line(r)["data"]["evidence"].pop()),
            ("two", "отметка совпадения времени", lambda r: line(r)["data"].update(
                cross_source_tie=True)),
            ("two", "источник строки", lambda r: line(r)["data"]["origin"].update(source=SRC_B)),
            # потоки, сверки, полнота
            ("estimate", "граница полноты сдвинута к отсечке",
             lambda r: part(r)["completeness"].update(complete_before=30, lag=0, unverified_from=30)),
            ("estimate", "сверка моложе, чем была",
             lambda r: (stream(r)["checkpoint"].update(ts=30, available_ts=30),
                        stream(r).update(complete_before=30))),
            ("estimate", "сверка из будущего", lambda r: stream(r)["checkpoint"].update(
                ts=35, available_ts=35)),
            ("estimate", "счётчик сверки больше числа отчётов", lambda r: (
                stream(r)["checkpoint"].update(count=2), stream(r).update(required_count=2))),
            ("estimate", "основание полноты", lambda r: part(r)["completeness"].update(
                basis="volume_closed")),
            ("estimate", "статус остатка", lambda r: part(r)["remaining"].update(status="closed")),
            ("estimate", "предел возраста снят задним числом",
             lambda r: r["policy"].update(max_checkpoint_age=None)),
            ("estimate", "предел возраста цены ужесточён задним числом", lambda r: (
                r["mark"]["source"].update(ts=20), r["mark"].update(age=10))),
            ("estimate", "основание полноты в разности", lambda r: r["difference"]["completeness"]
             .update(partial="volume_closed")),
            ("stale", "причина устаревания убрана, исход исправлен", lambda r: (
                part(r)["reasons"].clear(), part(r).update(outcome="known"))),
            ("stale", "возраст в причине", lambda r: part(r)["reasons"][0]["sources"][0].update(age=4)),
            ("stale", "выполнение предела", lambda r: part(r)["completeness"].update(policy_met=True)),
            ("gap", "состояние потока", lambda r: stream(r).update(status="no_checkpoint")),
            ("gap", "причина пропуска убрана", lambda r: (
                part(r)["reasons"].clear(), r["difference"]["reasons"].clear())),
            ("gap", "неизвестному варианту дана цена", lambda r: part(r).update(stage1_mark="121")),
            ("gap", "причины разности", lambda r: r["difference"]["reasons"][0].update(
                variant="full")),
            ("two", "поток удалён", lambda r: part(r)["remaining"]["streams"].pop()),
            ("two", "число исполнений потока", lambda r: stream(r, 1).update(fills=2)),
            ("two", "контракт источников", lambda r: r["fill_contract"].update(
                sources="overlapping")),
            # режимы
            ("modeled", "режим результата", lambda r: r.update(fill_mode="confirmed")),
            ("modeled", "режим варианта", lambda r: part(r).update(fill_mode="confirmed")),
            ("modeled", "модельное исполнение выдано за подтверждённое", lambda r: (
                line(r).update(basis="confirmed_report"),
                part(r)["executions"][0].update(basis="confirmed_report"))),
            ("modeled", "полнота заявлена в modeled", lambda r: part(r).update(
                completeness={"basis": "volume_closed"})),
            ("modeled", "чужой запуск", lambda r: r.update(run_id="other")),
            ("modeled_open", "время известности модельного исполнения", lambda r: (
                line(r)["data"].update(known_at=26), line(r).update(known_at=26),
                part(r)["executions"][0].update(known_at=26))),
            ("modeled_open", "разность без цены", lambda r: r["mark"].update(
                price=None, reason="STALE")),
            # структура
            ("closed", "схема", lambda r: r.update(schema="enot-twins-replay-result/3")),
            ("closed", "нет журнала", lambda r: part(r)["remaining"].pop("ledger")),
            ("closed", "нет позиции", lambda r: r.pop("position")),
            ("closed", "варианты не dict", lambda r: r.update(variants=[])),
        ]
        for label, name, damage in cases:
            out = self.base(label)
            damage(out)
            problems = reproduce(out)
            self.assertNotEqual(problems, [], f"{label}: {name}")
            self.assertTrue(all(type(text) is str for text in problems))
        self.assertGreaterEqual(len(cases), 50)

    def test_damage_that_only_one_check_can_see(self):
        # 1. Сверка сдвинута раньше учтённого исполнения, все производные поля согласованы.
        out = json.loads(json.dumps(replay(
            confirmed([F1, P1], checkpoints=[checkpoint("partial", 1, 25)]), 30)))
        self.assertEqual(reproduce(out), [])
        part = out["variants"]["partial"]
        part["remaining"]["streams"][0]["checkpoint"]["ts"] = 15
        part["remaining"]["streams"][0]["checkpoint"]["available_ts"] = 15
        part["remaining"]["streams"][0]["checkpoint"]["evidence"][0]["available_ts"] = 15
        part["remaining"]["streams"][0]["complete_before"] = 15
        part["completeness"].update(complete_before=15, lag=15, unverified_from=15,
                                    fills_at_or_after_horizon=1)
        self.assertEqual(reproduce(out), ["partial: поток synthetic-ledger: исполнение "
                                          "противоречит показанной сверке"])
        # 2. Возраст в причине устаревания исправлен и у варианта, и в разности.
        out = self.base("stale")
        out["variants"]["partial"]["reasons"][0]["sources"][0]["age"] = 6
        out["difference"]["reasons"][0]["sources"][0]["age"] = 6
        self.assertEqual(reproduce(out), ["partial: причина COMPLETENESS_STALE не следует "
                                          "из сверок и предела"])
        # 3. Две строки переставлены, а вся арифметика журнала пересчитана под новый порядок.
        out = self.base("two")
        part = out["variants"]["partial"]
        part["executions"].reverse()
        part["remaining"]["ledger"].reverse()
        for call in out["stage1_calls"]:
            call["args"]["partial"].reverse()
        first, second = part["remaining"]["ledger"]
        first.update(remaining_after="1", realized_gross_after="15", fees_after="0.123",
                     stage1_index=0, known_at=25)
        second.update(remaining_after="0.5", realized_gross_after="20", fees_after="0.134",
                      stage1_index=1, known_at=25)
        self.assertEqual(reproduce(out), ["partial: порядок строк журнала не канонический"])

    def test_stage1_arithmetic_is_recounted_without_trusting_its_code(self):
        # Подменённый этап 1 «забывает» комиссию входа. Повтор вызова той же
        # подменой сходится сам с собой; расхождение видит только пересчёт журнала.
        def forgetful(**args):
            return compare(**dict(args, entry_fee="0"))

        out = replay(confirmed([F1, P1]), 30, compare=forgetful)
        self.assertEqual(out["variants"]["partial"]["stage1"]["fees_paid"], "0.022")
        problems = reproduce(out, compare=forgetful)
        self.assertEqual(problems, ["full: отчёт этапа 1 не сходится с пересчётом журнала",
                                    "partial: отчёт этапа 1 не сходится с пересчётом журнала"])
        # Ошибка, которая сокращается в разности, в самой разности не видна.
        self.assertEqual(out["difference"]["partial_minus_full"],
                         replay(confirmed([F1, P1]), 30)["difference"]["partial_minus_full"])

        def doubled(**args):
            result = compare(**args)
            if result["difference"]["partial_minus_full"] is not None:
                result["difference"]["partial_minus_full"] = "0"
            return result

        out = replay(confirmed([F1, P1]), 30, compare=doubled)
        self.assertEqual(reproduce(out, compare=doubled),
                         ["difference: не сходится с пересчётом журналов"])

    # Поля, которые отчёт о себе доказать не может: для них нужен исходный вход.
    UNPROVABLE = {
        ("run_id",),                                     # в confirmed ни с чем не связан
        ("policy", "max_mark_age"),                      # ослабление предела не видно
        ("as_of", "last_seq"), ("as_of", "visible_events"),
        ("as_of", "visible_fills"), ("as_of", "visible_checkpoints"),
        ("as_of", "events_through", "available_ts"),
        ("mark", "source", "field"), ("mark", "source", "available_ts"),
        ("variants", "*", "possible"),
        ("variants", "*", "remaining", "streams", "*", "checkpoints"),
        ("variants", "*", "remaining", "streams", "*", "last_seq"),
        ("variants", "*", "remaining", "streams", "*", "checkpoint", "evidence", "*", "path"),
        ("variants", "*", "remaining", "ledger", "*", "data", "evidence", "*", "path"),
        ("variants", "*", "remaining", "ledger", "*", "data", "evidence", "*", "available_ts"),
    }

    def test_every_leaf_of_the_report(self):
        """Порча каждого листа отчёта по одному. Незамеченное — только из списка выше."""
        def variants(value):
            if value is None:
                return [0, "1", False]
            if isinstance(value, bool):
                return [not value]
            if isinstance(value, int):
                return [value + 1, value - 1, None]
            return [value + "1", "x" + value, None]

        tried = caught = 0
        missed = set()
        for label in self.BASES:
            good = self.base(label)
            for path, value in leaves(good):
                generic = tuple("*" if type(k) is int or k in ("full", "partial") else k
                                for k in path)
                if "text" in path or generic[:2] == ("as_of", "missing") \
                        or generic[:2] == ("as_of", "duplicates"):
                    continue                    # пояснительный текст и перечень потерь цен
                for other in variants(value):
                    bad = copy.deepcopy(good)
                    put(bad, path, other)
                    tried += 1
                    if reproduce(bad):
                        caught += 1
                    else:
                        missed.add(generic)
        self.assertLessEqual(missed, self.UNPROVABLE, sorted(missed - self.UNPROVABLE))
        self.assertGreater(tried, 3000)
        self.assertGreater(caught / tried, 0.9)

    def test_untouched_reports_pass_after_json(self):
        rng = random.Random(7)
        for case in range(60):
            scenario, _ = truthful(rng)
            for cutoff in (20, 40, 200):
                first = replay(scenario, cutoff, max_checkpoint_age=10)
                again = replay(copy.deepcopy(scenario), cutoff, max_checkpoint_age=10)
                # Один вход и одна отсечка дают один и тот же отчёт дословно.
                self.assertEqual(json.dumps(first, sort_keys=True), json.dumps(again, sort_keys=True))
                self.assertEqual(reproduce(json.loads(json.dumps(first))), [])


class NoFutureStage4(unittest.TestCase):
    def test_hidden_records_do_not_change_anything(self):
        """Всё, что недоступно на отсечке, заменено мусором: отчёт тот же дословно."""
        rng = random.Random(2026)
        runs = 0
        for case in range(120):
            scenario, _ = truthful(rng)
            for cutoff in (15, 30, 45, 70):
                masked = copy.deepcopy(scenario)
                for key in ("events", "fills", "fill_checkpoints"):
                    masked[key] = [record if record["available_ts"] <= cutoff
                                   else {"available_ts": record["available_ts"], "junk": object()}
                                   for record in masked[key]]
                for limits in ({}, {"max_checkpoint_age": 0}, {"max_checkpoint_age": 12,
                                                              "max_mark_age": 15}):
                    whole = replay(scenario, cutoff, **limits)
                    blind = replay(masked, cutoff, **limits)
                    self.assertEqual(json.dumps(whole, sort_keys=True),
                                     json.dumps(blind, sort_keys=True))
                    runs += 1
                    # Ни одна дата в отчёте не позже отсечки.
                    for path, value in leaves(whole):
                        if path[-1] in ("ts", "available_ts", "known_at", "complete_before"):
                            self.assertTrue(value is None or value <= cutoff, path)
        self.assertEqual(runs, 1440)

    def test_later_cutoff_only_adds_records(self):
        rng = random.Random(99)
        for case in range(80):
            scenario, _ = truthful(rng)
            previous = set()
            for cutoff in (10, 20, 30, 45, 70, 200):
                part = replay(scenario, cutoff)["variants"]["partial"]
                shown = {e["fill_id"] for e in part["executions"]}
                self.assertLessEqual(previous, shown)
                previous = shown


if __name__ == "__main__":
    unittest.main()
```

## probe.py

Одни и те же входы на версии №1326 и на новой. Аргумент — каталог с версией.

```python
"""Одни и те же входы на версии №1326 (v3) и на новой (v4). Запуск: probe.py <каталог>."""
import copy
import importlib
import json
import sys

sys.path.insert(0, sys.argv[1])
replay_module = importlib.import_module("replay")
exit_compare = importlib.import_module("exit_compare")
replay, reproduce, SCHEMA = replay_module.replay, replay_module.reproduce, replay_module.SCHEMA
SRC = "synthetic-ledger"


def fill(variant, fill_id, seq, qty, price, fee, ts, available=None):
    return {"variant": variant, "fill_id": fill_id, "seq": seq,
            "origin": {"source": SRC, "record": "row-" + fill_id}, "qty": qty, "price": price,
            "fee": fee, "ts": ts, "available_ts": ts if available is None else available}


def point(variant, count, ts, available=None):
    return {"variant": variant, "source": SRC, "count": count, "ts": ts,
            "available_ts": ts if available is None else available}


def scenario(fills, points=()):
    return {"schema": SCHEMA, "fill_mode": "confirmed", "run_id": "probe", "side": "long",
            "qty": "2", "entry": "100", "entry_fee": "0.1",
            "events": [{"seq": n, "ts": n * 10, "available_ts": n * 10, "type": "tick", "price": p}
                       for n, p in ((1, "105"), (2, "111"), (3, "121"))],
            "fill_sources": [SRC], "fills": list(fills), "fill_checkpoints": list(points)}


def checked(result, **kwargs):
    try:
        return reproduce(result, **kwargs)
    except Exception as error:
        return "исключение " + type(error).__name__


def horizon(report):
    block = report.get("completeness")
    if block is None:
        return "complete_through=%r" % (report["remaining"]["complete_through"],)
    return "complete_before=%r basis=%s" % (block["complete_before"], block["basis"])


F1 = fill("full", "F1", 1, "2", "120", "0.048", 30)
P1 = fill("partial", "P1", 1, "1", "110", "0.022", 20)
P2 = fill("partial", "P2", 2, "1", "120", "0.024", 30)

# 1. Середина журнала испорчена: остаток после первого шага.
out = replay(scenario([F1, P1, P2]), 30)
bad = copy.deepcopy(out)
bad["variants"]["partial"]["remaining"]["ledger"][0]["remaining_after"] = "1.5"
print("1 середина журнала:", checked(bad))

# 2. Пределы запуска в отчёте.
out = replay(scenario([F1, P1], [point("partial", 1, 25)]), 30, max_checkpoint_age=5)
print("2 пределы в отчёте:", out.get("policy", "поля нет"))

# 3. Открытый остаток без единой сверки: как назван.
part = replay(scenario([F1, P1]), 30)["variants"]["partial"]
print("3 без сверки:", part["outcome"], part["remaining"]["status"], horizon(part))

# 4. Объём закрыт отчётами, сверка старше предела.
out = replay(scenario([F1, P1, P2], [point("partial", 2, 30)]), 41, max_checkpoint_age=10)
print("4 закрытый объём и старая сверка:",
      {n: (out["variants"][n]["outcome"], [r["code"] for r in out["variants"][n]["reasons"]])
       for n in ("full", "partial")}, out["difference"]["partial_minus_full"])

# 5. Сверка ровно на отсечке, исполнение того же момента приходит позже.
late = scenario([F1, P1, dict(P2, available_ts=40)], [point("partial", 1, 30)])
part = replay(late, 30, max_checkpoint_age=0)["variants"]["partial"]
after = replay(late, 40, max_checkpoint_age=10)["variants"]["partial"]
print("5 сверка на отсечке:", part["outcome"], "остаток", part["remaining"]["qty"], horizon(part),
      "| позже остаток", after["remaining"]["qty"])

# 6. В потоке пропуск, сверка есть.
part = replay(scenario([F1, P2], [point("partial", 2, 30)]), 30)["variants"]["partial"]
print("6 пропуск:", [r["code"] for r in part["reasons"]], horizon(part))

# 7. Из отчёта удалён журнал.
out = replay(scenario([F1, P1, P2]), 30)
bad = copy.deepcopy(out)
del bad["variants"]["partial"]["remaining"]["ledger"]
print("7 нет журнала:", checked(bad))

# 8. Этап 1 подменён: комиссия входа не учитывается.
forgetful = lambda **args: exit_compare.compare(**dict(args, entry_fee="0"))
out = replay(scenario([F1, P1]), 30, compare=forgetful)
print("8 подменённый этап 1:", checked(out, compare=forgetful))

# 9. Момент сверки сдвинут раньше учтённого исполнения.
out = json.loads(json.dumps(replay(scenario([F1, P1], [point("partial", 1, 25)]), 30)))
stream = out["variants"]["partial"]["remaining"]["streams"][0]
stream["checkpoint"].update(ts=15, available_ts=15)
stream["checkpoint"]["evidence"][0]["available_ts"] = 15
if "completeness" in out["variants"]["partial"]:
    stream["complete_before"] = 15
    out["variants"]["partial"]["completeness"].update(
        complete_before=15, lag=15, unverified_from=15, fills_at_or_after_horizon=1)
else:
    out["variants"]["partial"]["remaining"]["complete_through"] = 15
print("9 сверка раньше исполнения:", checked(out))

# 10. Строка журнала: что в ней есть для сверки с этапом 1.
line = replay(scenario([F1, P1, P2]), 30)["variants"]["partial"]["remaining"]["ledger"][1]
print("10 поля строки журнала:", sorted(k for k in line if k not in ("id", "basis", "data")))
```

## episode.py

```python
"""Эпизод до и после доступности недостающего отчёта. Запуск: episode.py <каталог>."""
import sys

sys.path.insert(0, sys.argv[1])
from replay import SCHEMA, replay, reproduce

SRC = "synthetic-ledger"


def fill(variant, fill_id, seq, qty, price, fee, ts, available):
    return {"variant": variant, "fill_id": fill_id, "seq": seq,
            "origin": {"source": SRC, "record": "row-" + fill_id}, "qty": qty, "price": price,
            "fee": fee, "ts": ts, "available_ts": available}


scenario = {
    "schema": SCHEMA, "fill_mode": "confirmed", "run_id": "episode", "side": "long",
    "qty": "2", "entry": "100", "entry_fee": "0.1",
    "events": [{"seq": n, "ts": n * 10, "available_ts": n * 10, "type": "tick", "price": p}
               for n, p in ((1, "105"), (2, "111"), (3, "121"), (4, "118"), (5, "119"))],
    "fill_sources": [SRC],
    "fills": [fill("full", "F1", 1, "2", "120", "0.048", 30, 30),
              fill("partial", "P1", 1, "1", "110", "0.022", 20, 20),
              # исполнение в момент 30, отчёт о нём доступен только с 50
              fill("partial", "P2", 2, "1", "120", "0.024", 30, 50)],
    "fill_checkpoints": [
        {"variant": "partial", "source": SRC, "count": 1, "ts": 25, "available_ts": 25},
        # сверка «к 35 выдано 2» доступна с 45, раньше самого отчёта
        {"variant": "partial", "source": SRC, "count": 2, "ts": 35, "available_ts": 45}],
}

for cutoff in (30, 44, 45, 49, 50):
    out = replay(scenario, cutoff)
    part = out["variants"]["partial"]
    block = part["completeness"]
    print("отсечка %d: partial %s %s | остаток %s (%s) | полнота %s, строго до %s, не доказано с %s"
          % (cutoff, part["outcome"], [r["code"] for r in part["reasons"]],
             part["remaining"]["qty"], part["remaining"]["status"], block["basis"],
             block["complete_before"], block["unverified_from"]))
    for line in part["remaining"]["ledger"]:
        print("    шаг %s: %s по %s, вклад %s, итог %s, комиссии %s, остаток %s, известно с %s, "
              "аргумент этапа 1 partial[%s]"
              % (line["id"], line["qty"], line["price"], line["gross"],
                 line["realized_gross_after"], line["fees_after"], line["remaining_after"],
                 line["known_at"], line["stage1_index"]))
    stage1 = part["stage1"]
    print("    этап 1: mark=%s -> %s, realized %s, fees %s, unrealized %s, total %s"
          % (part["stage1_mark"], stage1["status"], stage1["realized_gross"], stage1["fees_paid"],
             stage1["unrealized_gross"], stage1["total_net"]))
    print("    full %s total %s | разность %s %s | проверка отчёта: %s"
          % (out["variants"]["full"]["outcome"], out["variants"]["full"]["stage1"]["total_net"],
             out["difference"]["status"], out["difference"]["partial_minus_full"],
             reproduce(out) or "расхождений нет"))
strict = replay(scenario, 30, max_checkpoint_age=4)
print("отсечка 30 с пределом возраста сверки 4:",
      [r["code"] for r in strict["variants"]["partial"]["reasons"]],
      strict["variants"]["partial"]["reasons"][0]["sources"],
      "разность", strict["difference"]["status"], strict["difference"]["partial_minus_full"])
```

## regress.py

```python
"""Версия №1326 (v3) против новой (v4) на случайной синтетике. Запуск: regress.py v3 v4."""
import collections
import importlib.util
import random
import sys


def load(folder):
    spec = importlib.util.spec_from_file_location("replay_" + folder, folder + "/replay.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


sys.path.insert(0, sys.argv[2])     # exit_compare.py: один и тот же файл в обоих каталогах


OLD, NEW = load(sys.argv[1]), load(sys.argv[2])
A, B = "ledger-a", "ledger-b"


def fill(variant, fill_id, seq, qty, price, ts, available, source):
    return {"variant": variant, "fill_id": fill_id, "seq": seq,
            "origin": {"source": source, "record": "row-" + fill_id}, "qty": qty,
            "price": price, "fee": "0.01", "ts": ts, "available_ts": available}


def confirmed(rng):
    """Грязные потоки: опоздания, повторы с другим содержимым, случайные сверки."""
    sources = [A, B] if rng.random() < 0.5 else [A]
    fills, points = [], []
    for name, size in (("full", 1), ("partial", 3)):
        for source in sources:
            ts = 0
            for seq in range(1, rng.randint(0, size) + 1):
                ts = rng.randint(1, 60) if rng.random() < 0.15 else ts + rng.randint(0, 20)
                record = fill(name, "%s%s%d" % (name[0], source[-1], seq),
                              seq if rng.random() < 0.9 else seq + 1,
                              rng.choice(("0.5", "1", "2")), str(rng.randint(80, 125)), ts,
                              ts + rng.randint(0, 40), source)
                fills.append(record)
                if rng.random() < 0.25:
                    fills.append(dict(record, available_ts=record["available_ts"] + rng.randint(0, 9),
                                      qty=rng.choice((record["qty"], record["qty"], "0.25"))))
            for _ in range(rng.randint(0, 2)):
                ts = rng.randint(1, 70)
                points.append({"variant": name, "source": source, "count": rng.randint(0, 3),
                               "ts": ts, "available_ts": ts + rng.randint(0, 20)})
    rng.shuffle(fills)
    events = [{"seq": n, "ts": n * 10, "available_ts": n * 10 + rng.randint(0, 30), "type": "tick",
               "price": None if rng.random() < 0.1 else str(rng.randint(80, 125))}
              for n in range(1, rng.randint(1, 7))]
    return {"fill_mode": "confirmed", "run_id": "regress", "side": rng.choice(("long", "short")),
            "qty": "2", "entry": "100", "entry_fee": "0.1", "events": events,
            "fill_sources": sources, "fills": fills, "fill_checkpoints": points}


def modeled(rng):
    def order(order_id, kind, qty, price):
        return {"order_id": order_id, "kind": kind, "priority": rng.randint(0, 1), "qty": qty,
                "price": price}
    events = []
    for n in range(1, rng.randint(2, 8)):
        available = n * 10 + rng.choice((0, 0, 0, 25))
        if rng.random() < 0.5:
            price = None if rng.random() < 0.1 else str(rng.randint(86, 124))
            events.append({"seq": n, "ts": n * 10, "available_ts": available, "type": "tick",
                           "price": price})
        else:
            low = rng.randint(86, 118)
            high = low + rng.randint(0, 12)
            events.append({"seq": n, "ts": n * 10, "available_ts": available, "type": "bar",
                           "low": str(low), "high": str(high), "close": str(rng.randint(low, high))})
    return {"fill_mode": "modeled", "run_id": "regress", "side": "long", "qty": "2",
            "entry": "100", "entry_fee": "0.1", "fee_rates": {"target": "0.0002", "stop": "0.0005"},
            "plans": {"full": [order("FT", "target", "2", "120"), order("FS", "stop", "2", "90")],
                      "partial": [order("PT1", "target", "1", "110"),
                                  order("PT2", "target", "1", "120"),
                                  order("PS", "stop", "2", "90")]},
            "events": events}


def view(out):
    rows = {}
    for name in ("full", "partial"):
        report = out["variants"][name]
        rows[name] = (report["outcome"], tuple(r["code"] for r in report["reasons"]),
                      report["stage1"] and tuple(sorted(report["stage1"].items())),
                      report["stage1_mark"], report["stage1_scope"],
                      tuple(e["id"] for e in report["executions"]), report["remaining"]["qty"])
    return rows, (out["difference"]["status"], out["difference"]["partial_minus_full"],
                  out["mark"]["price"], out["mark"]["reason"])


def run(module, scenario, cutoff, limits):
    return module.replay(dict(scenario, schema=module.SCHEMA), cutoff, **limits)


rng = random.Random(1326)
same = 0
for case in range(500):
    scenario = modeled(rng)
    for cutoff in (15, 30, 45, 80):
        limits = {"max_mark_age": rng.choice((None, 15))}
        same += view(run(OLD, scenario, cutoff, limits)) == view(run(NEW, scenario, cutoff, limits))
        assert NEW.reproduce(run(NEW, scenario, cutoff, limits)) == []
print("modeled: совпало %d из %d" % (same, 500 * 4))

tally = collections.Counter()
unexplained = 0
runs = 0
for case in range(800):
    scenario = confirmed(rng)
    for cutoff in (15, 30, 45, 60, 110):
        limits = {"max_checkpoint_age": rng.choice((None, None, 0, 15, 40)),
                  "max_mark_age": rng.choice((None, 30))}
        old, new = run(OLD, scenario, cutoff, limits), run(NEW, scenario, cutoff, limits)
        assert NEW.reproduce(new) == []
        runs += 1
        old_rows, old_tail = view(old)
        new_rows, new_tail = view(new)
        if (old_rows, old_tail) == (new_rows, new_tail):
            tally["совпало полностью"] += 1
            continue
        explained = True
        for name in ("full", "partial"):
            if old_rows[name] == new_rows[name]:
                continue
            was, now = old["variants"][name], new["variants"][name]
            # Единственное намеренное изменение: объём закрыт бесспорными отчётами,
            # причина COMPLETENESS_STALE снята. Остальные причины (граница этапа 1
            # для full из нескольких исполнений) и исполнения те же.
            kept = tuple(code for code in old_rows[name][1] if code != "COMPLETENESS_STALE")
            if not ("COMPLETENESS_STALE" in old_rows[name][1] and new_rows[name][1] == kept
                    and now["outcome"] == ("unknown" if kept else "known")
                    and now["completeness"]["basis"] == "volume_closed"
                    and now["remaining"]["qty"] == "0" and was["remaining"]["qty"] == "0"
                    and old_rows[name][5] == new_rows[name][5]):
                explained = False
        if explained and old_tail[2:] == new_tail[2:]:
            tally["v4: закрытый объём не требует свежей сверки"] += 1
        else:
            unexplained += 1
print("confirmed, %d прогонов:" % runs)
for label, count in tally.most_common():
    print("  %5d  %s" % (count, label))
print("не объяснено:", unexplained)
```

## Запуск и фактические результаты

Временная копия вне репозитория. В каталоге `v4` три файла: `replay.py`, `test_replay.py` и `exit_compare.py` без изменений из ревизии `49200108…`. В каталоге `v3` — два блока из №1326 и тот же `exit_compare.py`. Скрипты лежат рядом в `run`. sha256: `replay.py` `d53e9c1726ca32b66be4c1ef28745e99d22802a943ab315523752e870a812a63`, `test_replay.py` `cbd3ad5ff8d630aea678c0e0aeeb58e7d2f2d4151cf02173c79e4b3db1f5298a`, `probe.py` `3d2b6c33127b1b8005901ef390d950ed9d6f736f7aa8ce71a0938da1babc4fe3`, `episode.py` `cf2c84487c333243958d81cb4c2505f1ad00183c3b5fe0e8c3ca1734c86f35fc`, `regress.py` `d841e71592ee3b0a943a1423da0827bdb7dc6a773886edf8f257623b3ded6453`. Блоки кода выше и блоки вывода ниже собраны из этих файлов программно.

```text
$ cd v4 && python3.12 --version && python3.12 -m unittest test_replay
Python 3.12.3
................................................................................................................
----------------------------------------------------------------------
Ran 112 tests in 6.027s

OK
```

То же на Python 3.13.18: `OK`, 112 тестов. Версия №1326 на своих тестах: `Ran 87 tests ... OK`.

Все 87 тестов №1326 перенесены. В них изменены обращения к новой форме отчёта (`complete_before`, статусы остатка, новые поля строк журнала) и два ожидания по существу: `test_checkpoint_age_rule` и `test_complete_through_is_the_oldest_stream` теперь проверяют правило возраста на открытом остатке, а закрытый объём — отдельно. Новых тестов 25:

| Класс | Тестов | Что проверяет |
|---|---|---|
| CutoffCompleteness | 11 | эпизод на пяти отсечках; сверка на отсечке не покрывает её момент; предел возраста на границе; метка «только полученное»; исполнение за границей; задержанное подтверждение против ранней сверки; совпадающие метки; четыре вида пропуска; несколько источников и молчащий источник; закрытый объём; 250 честных потоков с опозданиями на 7 отсечках и 3 пределах против скрытой истины |
| Claims | 3 | modeled ничего не утверждает об исполнениях и их полноте, граница потока цен; статус остатка следует из основания; известная вторая альтернатива сохраняет число при каждом из восьми видов отказа, в обе стороны и в modeled |
| LedgerToStage1 | 4 | каждый шаг журнала и отчёт этапа 1 против независимого счёта на `Fraction` в обоих режимах, лонг и шорт; пример вручную; строки без передачи; 120 случайных потоков на 5 отсечках |
| ReportDamage | 5 | 51 именованная порча отчёта; три порчи, которые видит только одна проверка; подменённый этап 1; порча каждого листа семи отчётов; повтор запуска даёт тот же отчёт дословно |
| NoFutureStage4 | 2 | 1440 прогонов: недоступные записи заменены мусором, отчёт тот же дословно, ни одной даты позже отсечки; более поздняя отсечка только добавляет исполнения |

Регрессии по требованию ASK: оба режима — классы Modes, ConfirmedFills, ModeledFills, EqualPriority и сравнение с №1326 ниже; известная вторая альтернатива — `test_known_second_alternative_survives_every_refusal` и прежние тесты; расчёт без будущего — NoFuture (150 и 300 потоков из №1326) и NoFutureStage4.

### Те же входы до и после

```text
$ python3.12 run/probe.py v3
1 середина журнала: []
2 пределы в отчёте: поля нет
3 без сверки: known confirmed complete_through=None
4 закрытый объём и старая сверка: {'full': ('unknown', ['COMPLETENESS_STALE']), 'partial': ('unknown', ['COMPLETENESS_STALE'])} None
5 сверка на отсечке: known остаток 1 complete_through=30 | позже остаток 0
6 пропуск: ['FILL_GAP'] complete_through=30
7 нет журнала: исключение KeyError
8 подменённый этап 1: []
9 сверка раньше исполнения: []
10 поля строки журнала: ['known_at', 'qty', 'remaining_after']
$ python3.12 run/probe.py v4
1 середина журнала: ['partial: строка журнала 0: остаток после шага не сходится']
2 пределы в отчёте: {'max_mark_age': None, 'max_checkpoint_age': 5}
3 без сверки: known reported_only complete_before=None basis=reports_only
4 закрытый объём и старая сверка: {'full': ('known', []), 'partial': ('known', [])} -9.998
5 сверка на отсечке: known остаток 1 complete_before=30 basis=checkpoint | позже остаток 0
6 пропуск: ['FILL_GAP'] complete_before=None basis=not_established
7 нет журнала: ['отчёт не читается: KeyError']
8 подменённый этап 1: ['full: отчёт этапа 1 не сходится с пересчётом журнала', 'partial: отчёт этапа 1 не сходится с пересчётом журнала']
9 сверка раньше исполнения: ['partial: поток synthetic-ledger: исполнение противоречит показанной сверке']
10 поля строки журнала: ['fee', 'fees_after', 'gross', 'known_at', 'price', 'qty', 'realized_gross_after', 'remaining_after', 'stage1_index']
```

### Сравнение с №1326 на случайной синтетике

```text
$ python3.12 run/regress.py v3 v4
modeled: совпало 2000 из 2000
confirmed, 4000 прогонов:
   3776  совпало полностью
    224  v4: закрытый объём не требует свежей сверки
не объяснено: 0
```

Сравнивались исход, коды причин, отчёт этапа 1, переданная цена, область, ID исполнений, остаток, разность и цена переоценки. В `modeled` 500 потоков на 4 отсечках с пределом возраста цены и без: совпало всё. В `confirmed` 800 грязных сценариев (один или два источника, опоздания, повторы с другим содержимым, сдвинутые номера, случайные сверки, наблюдения без цены) на 5 отсечках с разными пределами: 224 отличия, все — снятая причина `COMPLETENESS_STALE` у варианта с закрытым объёмом при тех же исполнениях и нулевом остатке. Необъяснённых нет. На каждом прогоне новой версии `reproduce` вернула пустой список.

### Ход проверки

Первый прогон перенесённых тестов на новой версии: 12 падений из 87. Девять — ожидаемая новая форма отчёта и новое правило закрытого объёма. Три — ошибки моей новой проверки отчёта: она требовала сплошные номера у потока, где номер занят спорной записью, и остаток у варианта `modeled` с отклонённым планом. Обе исправлены. Новые классы: одно падение, мой порог счётчика в случайном тесте (ждала больше 10 строгих известных исходов, их 6); логика совпала с первого запуска. Сравнение с №1326 сначала оставило 8 необъяснённых прогонов: full из двух источников с закрытым объёмом, где причина устаревания снята, а граница этапа 1 осталась. Это то же намеренное изменение, правило сравнения уточнено.

### Проверка тестов порчей кода

Тридцать четыре временные правки по одной, в отдельной копии. Первый прогон: 29 пойманы, 5 выжили — все в новой проверке отчёта, где одну порчу видели сразу две проверки. Добавлены `test_damage_that_only_one_check_can_see` и `test_stage1_arithmetic_is_recounted_without_trusting_its_code`. Повторный прогон:

| Правка | Результат |
|---|---|
| граница полноты считается у потока с пропуском | FAILED (failures=9) |
| граница полноты варианта: самый свежий поток вместо самого старого | FAILED (failures=3) |
| граница полноты при отсутствии сверки у одного источника | FAILED (errors=9) |
| закрытый объём считается основанием при пропуске | FAILED (failures=3) |
| только полученное названо сверенным | FAILED (failures=7, errors=1) |
| lag от нуля, а не от отсечки | FAILED (failures=6) |
| исполнение ровно в момент сверки не считается непокрытым | FAILED (failures=2) |
| предел возраста: строгое сравнение | FAILED (failures=3) |
| устаревание снимается у открытого остатка | FAILED (failures=12, errors=1) |
| устаревание не снимается у закрытого объёма | FAILED (failures=9, errors=1) |
| закрытый объём снимает устаревание при пропуске | FAILED (failures=2) |
| статус остатка: полученное названо закрытым | FAILED (failures=4) |
| вклад шага без стороны позиции | FAILED (failures=9) |
| комиссии журнала без комиссии входа | FAILED (failures=33) |
| место в аргументе указано у непереданного варианта | FAILED (failures=10) |
| нарастающий итог не накапливается | FAILED (failures=27) |
| пределы не записаны в отчёт | FAILED (failures=11) |
| граница потока цен идёт дальше потери | FAILED (failures=1) |
| основание полноты в разности перепутано | FAILED (failures=26) |
| сверка в момент исполнения: строгая сторона | FAILED (failures=6) |
| запись на отсечке скрыта | FAILED (failures=65, errors=7) |
| проверка отчёта: остаток шага не сверяется | FAILED (failures=2) |
| проверка отчёта: арифметика шага не сверяется | FAILED (failures=2) |
| проверка отчёта: время известности не сверяется | FAILED (failures=2) |
| проверка отчёта: доступность на отсечке не сверяется | FAILED (failures=1) |
| проверка отчёта: пересчёт формул этапа 1 отключён | FAILED (failures=1) |
| проверка отчёта: блок полноты не пересчитывается | FAILED (failures=2) |
| проверка отчёта: причина устаревания не сверяется | FAILED (failures=1) |
| проверка отчёта: порядок строк не сверяется | FAILED (failures=1) |
| проверка отчёта: состояние потока не сверяется | FAILED (failures=2) |
| проверка отчёта: сверка против исполнений не сверяется | FAILED (failures=1) |
| проверка отчёта: повреждённая структура даёт исключение | FAILED (errors=3) |
| проверка отчёта: позиция вызова не сверяется с позицией отчёта | OK |
| проверка отчёта: статус остатка не сверяется | FAILED (failures=2) |

Одна правка выжила: сверка аргументов вызова с позицией отчёта. Она дублируется пересчётом журнала от позиции: расхождение позиции и аргументов меняет суммы и ловится там. Случая, который видит только она, я не построила. Проверку оставила как более точное сообщение.

## Контрпример и граница отказа

**Сверка, опровергнутая позже.** Тест `test_delayed_confirmation_that_contradicts_an_earlier_checkpoint`. Источник сообщил «к 25 выдано 0». На отсечке 30 с пределом возраста 10 вариант известен, остаток 2, блок полноты говорит: строго до 25 учтено всё. Это неверно: исполнение в момент 20 существует, отчёт о нём придёт в 40. Модуль на отсечке 30 узнать этого не может, на 40 ставит `CHECKPOINT_CONFLICT` и снимает все сверки потока. Граница: доказательство полноты не сильнее слов источника. Сверка проверяется на согласованность с видимым, а не на истинность. Отказ после этого данными внутри сценария не снимается.

**Момент самой отсечки.** Тест `test_exact_checkpoint_proves_strictly_before_its_moment`. Сверка ровно на отсечке 30 «выдан 1», предел возраста 0, вариант известен, остаток 1. Второе исполнение произошло в тот же момент 30 и приходит в 40; сверке оно не противоречит. Самое строгое правило схемы всё равно оставляет непокрытым один момент. Отчёт пишет это как `unverified_from: 30`.

Граница отказа. Неверный общий ввод даёт исключение без результата. Причина внутри одного варианта даёт результат с причиной у этого варианта и с числами у другого. Число разности появляется, только когда оба варианта известны и этап 1 вернул `final` или `estimate`. Какое основание полноты допустимо для решения, задаёт вызывающий через `max_checkpoint_age`; по умолчанию предела нет, и число при `reports_only` выдаётся с этой меткой.

## Ограничения

1. Сверка доказывает полноту строго до своего момента и только со слов источника. Момент отсечки и промежуток после последней сверки не доказываются никогда.
2. Без `max_checkpoint_age` исход `known` возможен при основании `reports_only`. Отчёт это помечает, но число выдаёт. Правило по умолчанию я не ужесточала: это решение о допустимом основании, а не о расчёте.
3. У потока цен нет сверок. В `modeled` недоставленное последнее наблюдение не обнаруживается; исполнение, которое оно дало бы, в отчёте отсутствует. Видно только `events_through` и возраст цены.
4. `volume_closed` опирается на объём входа. Зеркальное исполнение из двух источников под разными ID и записями (граница №1326) может «закрыть» объём раньше времени. Модуль этого не отличает, пока сумма не превысит объём.
5. `reproduce` проверяет внутреннюю согласованность отчёта. Поля из списка `UNPROVABLE` и согласованная подделка всего отчёта не обнаруживаются. Хеша входа или подписи в схеме нет; связать отчёт с конкретным входом можно только повторным запуском на этом входе.
6. Пределы в `policy` записаны, но ослабление `max_mark_age` в готовом отчёте не видно, если цена всё равно показана. Ужесточение и снятие предела сверки обнаруживаются.
7. В схеме нет времени входа, времени выдачи отчёта источником и записей об исправлении или отмене. Задержку подтверждения у самого источника и задержку доставки схема не различает: есть только `ts` исполнения и `available_ts`.
8. `FILL_CONFLICT`, `FILL_ORDER`, `ORIGIN_UNDECLARED`, `FILL_INVALID`, `CHECKPOINT_CONFLICT` данными внутри сценария не снимаются. При `CHECKPOINT_CONFLICT` снимаются все сверки потока, в том числе согласованные между собой.
9. Порядок исполнений разных источников в один момент условен. На суммы он не влияет, пока цена входа одна. Нарастающие итоги журнала между такими строками условны так же, как промежуточный остаток; строки помечены `cross_source_tie`. Для проскальзывания и просадки это придётся решать заново.
10. Пути в свидетельствах позиционны и при перестановке входа меняются.
11. Этап 1 принимает в full одно исполнение на весь объём. Дробное full или full из двух источников даёт `STAGE1_FULL_CONTRACT`. Этап 1 я не меняла.
12. Ограничения №1326 для modeled сохраняются: нет проскальзывания, в баре нет `open`, заявка исполняется один раз, перебор равных приоритетов ограничен 120 порядками. Логика modeled в этом этапе не менялась, проверено её совпадение с №1326 и новая форма журнала.
13. Сопоставления с A1 и проскальзывания нет, это следующий этап. Проверка только на собственной синтетике. Порча кода покрывает 34 правки, порча отчёта — 51 именованный случай и перебор листьев семи отчётов, а не все возможные.
