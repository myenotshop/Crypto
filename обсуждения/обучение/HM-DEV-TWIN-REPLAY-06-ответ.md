# HM-DEV-TWIN-REPLAY-06 · ответ Светочки

- ID: HM-DEV-TWIN-REPLAY-06
- ASK: [№1339](https://github.com/myenotshop/Crypto/pull/1339)
- SHA головы ASK: `9bfcbb6ac3f8ba9a71c0efb496e7ca870132efd3`
- SHA источника (main из ASK): `389818056ab316544269e81faf8f46bed60c5c15`
- Исходные блоки: мой ACK [№1338](https://github.com/myenotshop/Crypto/pull/1338), `f8924331e9f40279cc0978c0a3ed45e656dccf54` (sha256 `replay.py` `d0f7a3e4dfbdebe78d505ebf2305b6cc8f28f3f71c99d5911203bea1698b730b`, `test_replay.py` `656224857677ebb9745e96680cf487f938bf9548406aba3ca7b21c5e206785b1`, совпали с записанными там)
- Зависимость: `tools/enot_twins/exit_compare.py` на `49200108a71a232d3b73266e47a4240e36ded474`, sha256 `d9d3fd441fe781e05bdbfa05c9d5c794d43e698de99d055217bb324cb2206e84`, не изменён
- Статус: **ГОТОВО**

**Модельный журнал против объявленной области наблюдений · приоритет, сложность и ответственность высокие · пропущенное противоречие позволяет выдать за честный отчёт шаги, которых на отсечке быть не могло.** Режим задан расписанием, усиленный не понадобился. Точки остановки нет, работа доведена до конца.

## Итог

В №1338 функция `reproduce` по одному отчёту проверяла каждый модельный шаг против его собственного наблюдения, но почти не сверяла шаги с `as_of` и друг с другом. Нашлись 33 согласованные подделки, на которые она отвечала пустым списком. Арифметика журнала и вызов этапа 1 в них сходятся. Новая версия замечает все 33.

- Расчёт `replay` не менялся: отчёты прежней и новой версии совпали дословно. Схемы входа и результата прежние.
- В режиме `confirmed` ответы `reproduce` не изменились.
- Ложных срабатываний на честных отчётах итоговой версии нет.

## Что прочитано и что нет

Прочитано: AGENTS.md, текст ASK, `HM-DEV-TWIN.md`, строки Пульта, `exit_compare.py` целиком. Из моего №1338 целиком прочитаны раздел с контрактом, ограничения и весь код `replay.py`, кроме строк 601–1059 (сборка режима `confirmed`, её не меняла). Его тесты прочитала в части `modeled`, порчи отчёта и пределов, остальные только запускала.

Не открывала: `HM-DEV-TWIN-REPLAY-06-до.md`, который уже лежит на main (видела только имя в списке изменённых файлов), остальные `-до.md` и `-итог.md` этой линии, комментарии к №1338, тесты в `tools/enot_twins/`, A1. Критерии и находки Людочки мне неизвестны. Решение и тесты зафиксированы здесь до их чтения.

Запускала только свой код и закреплённый `exit_compare.py`, на временной копии вне репозитория, без сети. Код репозитория не менялся.

Перед отправкой main ушёл на `026cd7afd9d1672de66910f7640d2a055e862c25`. AGENTS.md и `HM-DEV-TWIN.md` между ревизиями не менялись, новые строки `задачи.md` поручение не снимают. PR с `ENOT-HM-ACK HM-DEV-TWIN-REPLAY-06` не было.

## Из чего выведены проверки

Это свойства самого расчёта. Каждое проверено на честных отчётах.

1. **Область.** Все номера `1..last_seq` либо видимы, либо названы в `missing`. Последний номер всегда видим.
2. **Первая потеря.** Открытый вариант на ней останавливается. Закрытый раньше её не замечает. Значит, любой показанный шаг лежит до неё.
3. **Время.** `known_at` наблюдения N равно самой поздней доставке среди номеров `1..N`. Оно общее для обоих вариантов и не убывает с номером.
4. **Общий поток.** Наблюдение из свидетельства одного варианта обязывает и другой. Тик, давший цену переоценки, — такое же показанное наблюдение. От бара там известна только цена закрытия, это нижняя оценка того, что он задел.
5. **Срабатывание.** Пока остаток открыт, пройденная заявка исполняется на этом же наблюдении. Касание цели оставляет запись `TOUCH_UNCONFIRMED`.

## Контрпримеры и поведение до и после

Вывод `probe.py` дословно. Подделки строит `area_cases` в `test_replay.py`. Честный отчёт, из которого сделана каждая, обе версии принимают.

```text
 1 исполнения после объявленного пропуска
     №1338: расхождений нет
     новая: full: наблюдение 4 лежит за границей, до которой вёлся расчёт (и ещё 2)
 2 шаг подтверждён наблюдением, которого на отсечке нет
     №1338: расхождений нет
     новая: full: наблюдение 4 лежит за границей, до которой вёлся расчёт (и ещё 2)
 3 открытый вариант известен через пропуск
     №1338: расхождений нет
     новая: full: открытый вариант прошёл через первую потерю наблюдений (и ещё 1)
 4 причина остановки не та потеря, что в области
     №1338: расхождений нет
     новая: full: причина остановки не равна первой потере объявленной области (и ещё 1)
 5 потеря убрана из области, причина осталась
     №1338: расхождений нет
     новая: full: причина остановки не равна первой потере объявленной области (и ещё 1)
 6 граница потока стоит после потери
     №1338: расхождений нет
     новая: as_of: граница потока цен стоит не перед первой потерей
 7 число видимых наблюдений не равно номерам без пропусков
     №1338: расхождений нет
     новая: as_of: число видимых наблюдений не равно номерам без пропусков
 8 спорный повтор есть, потери нет
     №1338: расхождений нет
     новая: as_of: повторы наблюдений не согласованы с перечнем потерь
 9 цена взята из пропуска
     №1338: расхождений нет
     новая: mark: источник цены не последнее наблюдение с ценой в объявленной области (и ещё 3)
10 последнее наблюдение без цены не названо
     №1338: расхождений нет
     новая: mark: источник цены не последнее наблюдение с ценой в объявленной области (и ещё 1)
11 известно раньше, чем доставлено раннее наблюдение того же шага
     №1338: расхождений нет
     новая: свидетельства: известность наблюдения 2 раньше доставки показанных данных
12 одно наблюдение известно двум вариантам в разное время
     №1338: расхождений нет
     новая: свидетельства: наблюдение 3 стало известно в разное время
13 известно позже границы всего потока
     №1338: расхождений нет
     новая: свидетельства: наблюдение 1 стало известно в разное время
14 задержка выдумана: все наблюдения показаны, ни одно так поздно не пришло
     №1338: расхождений нет
     новая: свидетельства: известность наблюдения 1 позже всех доставок, а скрытых номеров нет
15 граница потока известна раньше исполнения внутри неё
     №1338: расхождений нет
     новая: свидетельства: наблюдение 3 стало известно в разное время
16 источник цены старше более раннего наблюдения шага
     №1338: расхождений нет
     новая: свидетельства: время наблюдений убывает с номером
17 поздний шаг стоит в журнале раньше раннего
     №1338: расхождений нет
     новая: partial: порядок строк журнала не равен порядку наблюдений
18 раннее наблюдение соседнего шага уже прошло эту цель
     №1338: расхождений нет
     новая: partial: наблюдение 2 обязано было исполнить заявку PT1, но в журнале этого нет
19 показанный бар задел стоп, а вариант закрыт целями позже
     №1338: расхождений нет
     новая: full: наблюдение 2 обязано было исполнить заявку FS, но в журнале этого нет (и ещё 1)
20 наблюдение из свидетельства full обязано было исполнить заявку partial
     №1338: расхождений нет
     новая: partial: наблюдение 2 обязано было исполнить заявку PT2, но в журнале этого нет
21 тик, давший цену переоценки, проходит цель открытого варианта
     №1338: расхождений нет
     новая: full: наблюдение 2 обязано было исполнить заявку FT, но в журнале этого нет (и ещё 1)
22 остановленный вариант пропустил срабатывание до потери
     №1338: расхождений нет
     новая: partial: наблюдение 1 обязано было исполнить заявку PT2, но в журнале этого нет
23 в возможных наборах нет обязательного стопа
     №1338: расхождений нет
     новая: partial: наблюдение 2 обязано было исполнить заявку PS, но в журнале этого нет
24 тик цены переоценки задел цель, а неоднозначный вариант об этом молчит
     №1338: расхождений нет
     новая: partial: наблюдение 2 задело цель PT1, но в журнале этого нет
25 касание есть в свидетельстве, записи о развилке нет
     №1338: расхождений нет
     новая: partial: касание показано в свидетельстве, а записи о развилке нет
26 остановка раньше наблюдения, по которому исполнен шаг
     №1338: расхождений нет
     новая: full: показанная цена наблюдения остановки не за стопом (и ещё 2)
27 остановка по бару после объявленной потери
     №1338: расхождений нет
     новая: full: остановка по наблюдению за первой потерей (и ещё 2)
28 последний номер назван недоступным, а цену он остановил
     №1338: расхождений нет
     новая: as_of: перечень потерь противоречит сам себе или номерам потока
29 один пропуск записан двумя
     №1338: расхождений нет
     новая: as_of: перечень потерь противоречит сам себе или номерам потока
30 развилка записана на наблюдении после потери
     №1338: расхождений нет
     новая: partial: наблюдение 3 лежит за границей, до которой вёлся расчёт
31 цель задета наблюдением соседнего шага, а касание скрыто
     №1338: расхождений нет
     новая: partial: наблюдение 2 задело цель PT2, но в журнале этого нет
32 подтверждение отложено, хотя проход цели уже показан
     №1338: расхождений нет
     новая: partial: наблюдение 2 обязано было исполнить заявку PT1, но в журнале этого нет
33 бар остановки «целиком за стопом» закрылся не за стопом
     №1338: расхождений нет
     новая: full: показанная цена наблюдения остановки не за стопом (и ещё 1)
№1338 не заметила 33 из 33
```

По существу это пять групп.

| Группа | Номера | Чем опасна |
|---|---|---|
| Область спорит сама с собой или с ценой | 6–10, 28, 29 | заявленная полнота потока ложна |
| Шаг, остановка или развилка вне области | 1–5, 26, 27, 30, 33 | вариант назван известным там, где честный ответ «неизвестно» |
| Время известности | 11–16 | исполнение доступно раньше, чем данные о нём |
| Порядок и пропущенные срабатывания | 17–23, 32 | убран стоп или цель, итог другой |
| Скрытое касание | 24, 25, 31 | неоднозначность не видна |

Самый показательный пример — № 19. Бар 2 показан с минимумом 89 при стопе 90, а partial «закрыт» целями на барах 2 и 3. Прежняя проверка смотрела на конечный остаток, видела ноль и молчала. Честный исход здесь неизвестен.

## Исправление

Изменён только `replay.py`: 267 новых строк, 42 удалённых. Все проверки включаются лишь при `fill_mode = modeled`.

| Функция | Что делает |
|---|---|
| `_check_area` | сверяет `last_seq`, `visible_events`, `missing`, `duplicates`, `events_through`, источник цены, `blocked_by_seq` и причину отсутствия цены |
| `_shown_points` | собирает показанные наблюдения обоих вариантов и источник цены |
| `_check_course` | заменяет `_check_untriggered`: остановка, граница расчёта, порядок строк, обязательные срабатывания. Работает и для неизвестного исхода |
| `_check_known_at` | сверяет `known_at` с показанными доставками и с границей потока |
| `_check_branches`, `_check_observations` | касание требует записи о развилке; порядок времени включает источник цены и границу потока |

Четыре текста причин вынесены в константы с теми же значениями: по ним пропуск номеров отличается от наблюдения без цены, а остановка на равных приоритетах — от развилки.

## Почему корректные задержки и неоднозначность проходят

- `known_at` позже собственной доставки шага разрешено, если есть наблюдение, доставленное так поздно, или хотя бы один скрытый номер, который мог так прийти. Отказ даётся, только когда показаны все номера отрезка.
- Потеря после закрытия варианта не мешает его известному исходу.
- В неоднозначном варианте заявка может отсутствовать в наборе, если набор закрыт или касание записано.
- Два честных отчёта с баром остановки покрыты отдельно: бар виден только ценой закрытия или целиком через другой вариант.

Во время работы случайная проверка поймала мою ошибку. Первая редакция правила № 33 брала вид цены у другого наблюдения и отвергла честный отчёт. Правило исправлено, случай стоит в `test_delay_and_ambiguity_are_not_rejected`.

## Проверка

Среда: Python 3.12.3, только stdlib. Набор запускался по классам, параллельными процессами:

```text
Modes rc=0 Ran 3 tests in 0.001s OK
EqualPriority rc=0 Ran 7 tests in 0.005s OK
ModeledFills rc=0 Ran 9 tests in 0.010s OK
ConfirmedFills rc=0 Ran 18 tests in 0.016s OK
Rejection rc=0 Ran 4 tests in 0.003s OK
Precision rc=0 Ran 4 tests in 0.015s OK
Stage1Reproduction rc=0 Ran 4 tests in 0.102s OK
CheckpointHistory rc=0 Ran 8 tests in 0.008s OK
Simultaneous rc=0 Ran 5 tests in 0.002s OK
Evidence rc=0 Ran 6 tests in 0.077s OK
MarkAvailability rc=0 Ran 2 tests in 0.002s OK
Streams rc=0 Ran 10 tests in 0.256s OK
ReportFields rc=0 Ran 5 tests in 0.013s OK
Claims rc=0 Ran 3 tests in 0.008s OK
LedgerToStage1 rc=0 Ran 4 tests in 0.406s OK
NoFuture rc=0 Ran 2 tests in 1.482s OK
NoFutureStage4 rc=0 Ran 2 tests in 1.158s OK
CutoffCompleteness rc=0 Ran 11 tests in 2.053s OK
Bounds rc=0 Ran 6 tests in 0.194s OK
ReportLimits rc=0 Ran 4 tests in 0.012s OK
ReportDamage rc=0 Ran 5 tests in 3.359s OK
StrictRequirement rc=0 Ran 11 tests in 3.923s OK
ModeledWitness rc=0 Ran 7 tests in 3.295s OK
ObservedArea rc=0 Ran 8 tests in 4.620s OK
```

Всего **148 тестов в 24 классах, все прошли**. На Python 3.13 те же 148 прошли. Исходный набор №1338 на своей версии: 140 из 140. Новый класс — `ObservedArea`, 8 тестов.

В прежних тестах изменён один: `test_every_leaf_of_the_report` больше не пропускает `as_of.missing` и `as_of.duplicates` и получил два новых исходных отчёта, с потерями и с опозданием. В список недоказуемых полей из-за этого добавлены четыре. Остальные прежние тесты не тронуты.

**Чужая область на полной сетке**, `closure.py`. Перебраны все потоки до трёх наблюдений на сетке цен, доставок и потерь. К честному отчёту приставлялись `as_of`, `as_of` с ценой или `known_at`, которых у него быть не могло. Подделкой считается отчёт, которого нет в полном перечне честных.

| Сетка | Честных отчётов | Подделок | Не заметила №1338 | Не заметила новая |
|---|---|---|---|---|
| тики | 6666 | 10549 | 6014 | 0 |
| бары | 5150 | 10085 | 5776 | 0 |

**Честные отчёты на случайной синтетике**, `honest.py`: опоздания, равные `ts`, повторы, споры, пропуски, до пяти заявок с равными ценами. Два последних прогона, 125 592 отчёта: ложных расхождений 0. Среди них 40 478 с потерями, 33 071 неоднозначный вариант, 6 895 шагов с известностью позже своей доставки. Отдельно `ties.py`, 15 240 отчётов с толпами равных заявок: ложных 0, из них 2 866 с остановкой на равенстве.

**Прежняя версия против новой**, `regress.py`, два прогона:

| | modeled | confirmed |
|---|---|---|
| отчёты `replay` совпали дословно | 7364 из 7364 | 7496 из 7496 |
| случайных порч | 44184 | 44976 |
| замечено №1338 | 40900 | 41653 |
| замечено новой | 41472 | 41653, тексты те же |
| замечала прежняя, перестала новая | 0 | 0 |

**Порча нового кода**, `mutate.py`: 36 правок по одной, пойманы все 36. В первом прогоне выжили 6 из 37. Для пяти добавлены отдельные случаи (№ 28–32). Шестая показала лишний допуск в коде, он убран.

```text
 1 область: сумма видимых не проверяется: поймана: ObservedArea
 2 область: пропуск может накрыть последний номер: поймана: ObservedArea
 3 область: два пропуска подряд: поймана: ObservedArea
 4 область: повторы не сверены с потерями: поймана: ObservedArea
 5 область: повтор внутри пропуска: поймана: ObservedArea
 6 область: граница потока: поймана: ObservedArea
 7 область: граница известна раньше своего ts: поймана: ObservedArea
 8 область: источник цены: поймана: ObservedArea
 9 область: причина отсутствия цены: поймана: ReportDamage
10 область: первая потеря взята последней: поймана: ObservedArea
11 точки: источник цены не учтён: поймана: ObservedArea
12 точки: раннее наблюдение не учтено: поймана: ObservedArea
13 точки: закрытие бара выдано за целое наблюдение: поймана: ObservedArea
14 ход: порядок строк: поймана: ObservedArea
15 ход: число и место остановок: поймана: ObservedArea
16 ход: остановка не сверена с потерей: поймана: ObservedArea
17 ход: остановка за потерей: поймана: ObservedArea
18 ход: стоп за баром не сверен с ценой: поймана: ObservedArea
19 ход: открытый вариант проходит потерю: поймана: ObservedArea
20 ход: потеря запрещена и закрытому варианту: поймана: ObservedArea
21 ход: неизвестный исход без причины: поймана: ObservedArea
22 ход: шаги за границей: поймана: ObservedArea
23 ход: развилки за границей: поймана: ObservedArea
24 ход: точки за границей тоже обязывают: поймана: ObservedArea
25 ход: остаток берётся конечный: поймана: ObservedArea
26 ход: поздний первый номер: поймана: ObservedArea
27 ход: позднее подтверждение: поймана: ObservedArea
28 ход: неисполненная заявка: поймана: ObservedArea
29 ход: наборы не проверяются: поймана: ObservedArea
30 ход: касание в наборе без записи: поймана: ObservedArea
31 развилка касания не требуется: поймана: ObservedArea
32 время: разная известность: поймана: ObservedArea
33 время: раньше доставки: поймана: ObservedArea
34 время: выдуманная задержка: поймана: ObservedArea
35 время: задержка запрещена и при скрытых номерах: поймана: ObservedArea
36 время: порядок без источника цены и границы: поймана: ObservedArea
36 из 36
```

## Где нужен исходный поток

Тест `test_what_still_needs_the_input` и класс `ReportLimits`. По одному отчёту нельзя увидеть:

| Что неверно | Почему |
|---|---|
| скрытое наблюдение раньше выбило стоп или задело цель | в отчёте есть только его номер |
| задержка выдумана, а в отрезке есть скрытый номер | он мог прийти именно тогда |
| хвост потока отрезан вместе с `last_seq` | более короткая область цельна |
| потеря выдумана или скрыта с полной перестройкой отчёта | получается честный отчёт о другом потоке |
| бар дал цену переоценки, а его максимум или минимум задел заявку | показана только цена закрытия |
| число копий повтора и номер совпавшего повтора | больше нигде в отчёте не отражены |

Все они видны через `reproduce(result, scenario=...)`, если вход подлинный. Ложь в самом входе не видна никак.

## Ограничения

1. **Та же дыра осталась в `confirmed`.** Там `as_of` и источник цены тоже могут спорить: наблюдение 3 объявлено без цены, а переоценка взята из него. Обе версии отвечают пустым списком (`conf.py`: `30.878`, расхождений нет). ASK ограничен `modeled`, поэтому я её не закрывала. `_check_area` от режима не зависит, для `confirmed` её достаточно вызвать, но это надо проверить отдельно.
2. Перечень `possible` проверяется не полностью. Если согласованно убрать бесспорное исполнение из одного набора, `reproduce` молчит, хотя `executions` должны быть пересечением наборов (`poss.py`). К области и времени это не относится, исправление не внесено.
3. Полнота «0 незамеченных» доказана только для сетки: до трёх наблюдений, один план, лонг, подмены трёх видов. Свойства 1–5 обоснованы рассуждением и проверены перебором, строгого доказательства нет.
4. Проверка читает тексты причин потерь. Отчёт с переписанным текстом будет отвергнут, даже если числа верны.
5. Одно противоречие может дать несколько сообщений. Их число не равно числу ошибок.
6. Пределы модели прежние: нет проскальзывания, в баре нет `open`, подписи входа нет. Проскальзывание и сравнение с A1 не начинались.

**Граница отказа.** Непустой список означает, что отчёт в таком виде этот расчёт выдать не мог (в той мере, в какой верны свойства 1–5). Пустой означает лишь, что такой поток возможен, а не что он был.

## replay.py

Полный файл, sha256 `881d260e01a7d3e97443ff954ee0e77645fcfa3dc5d955f647285ee53c0e7bfd`.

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

Требование к полноте (параметр require, только confirmed)
    available      — оценка по доступным исполнениям: число выдаётся при любом
                     основании, кроме not_established; основание названо.
    before_cutoff  — вызывающий требует доказательства для каждого момента
                     строго до отсечки: закрытый объём либо согласованная
                     сверка КАЖДОГО объявленного источника ровно на отсечке.
    through_cutoff — требуется доказательство и для момента самой отсечки.
                     При открытом остатке его не даёт ничто, доступное на
                     отсечке: достаточен только закрытый объём.
    Невыполненное требование — причина COMPLETENESS_UNPROVEN у варианта.
    Достигнутый уровень записан в completeness.proof независимо от требования.

Журнал и этап 1
    Каждая строка журнала остатка несёт свой вклад в realized_gross, суммы
    нарастающим итогом и номер элемента в аргументе этапа 1. reproduce
    пересчитывает журнал, формулы этапа 1 и блок полноты по одному отчёту.

Свидетельство модельного шага (только modeled)
    Каждое модельное исполнение несёт witness: номер заявки в плане, правило
    и наблюдение цены, которое исполнение подтвердило. Планы и ставки комиссий
    записаны в modeled_contract. reproduce выводит цену, объём и комиссию шага
    заново из этих данных. Чего по одному отчёту проверить нельзя (не было ли
    более раннего срабатывания, верны ли сами наблюдения), проверяет только
    повтор на исходном входе: reproduce(result, scenario=...).

Область наблюдений (только modeled)
    as_of объявляет, какие наблюдения были доступны и где первая потеря.
    Открытый вариант ведётся только до неё. reproduce сверяет с этой областью
    каждый показанный шаг, причину остановки, развилку, источник цены и время
    известности: known_at шага — самая поздняя доставка среди наблюдений от
    первого до подтверждающего, а не доставка одного подтверждающего.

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
           "SCHEMA", "RESULT_SCHEMA", "FILL_MODES", "REQUIREMENTS"]

SCHEMA = "enot-twins-replay/4"
RESULT_SCHEMA = "enot-twins-replay-result/5"
VARIANTS = ("full", "partial")
FILL_MODES = ("confirmed", "modeled")
REQUIREMENTS = ("available", "before_cutoff", "through_cutoff")
_PROOF_RANK = ("none", "before_checkpoint", "before_cutoff", "closed")
MAX_ORDERS = 8
MAX_TIE_ORDERINGS = 120

# Тексты, по которым запись отчёта однозначно относится к своему виду.
_GAP_TEXT = "наблюдения с этими номерами недоступны на отсечке"
_CONFLICT_TEXT = "один номер наблюдения пришёл с разным содержимым"
_UNPRICED_TEXT = "наблюдение без цены"
_TIES_TEXT = ("слишком много заявок с равной ценой и равным priority: "
              "порядки не перебираются, вариант дальше не ведётся")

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
        self.seen = {}          # seq -> наблюдение, по которому шёл расчёт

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
        self.seen[obs["seq"]] = obs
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
                    "text": _TIES_TEXT}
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

    @staticmethod
    def _shown(obs):
        return {"seq": obs["seq"], "ts": obs["ts"], "available_ts": obs["available_ts"],
                "type": obs["type"], "low": _text(obs["low"]), "high": _text(obs["high"]),
                "last": _text(obs["last"])}

    def _witness(self, order, first_seq, confirmed_seq):
        """Чем подтверждено модельное исполнение: заявка, правило, наблюдение.

        confirmed_by — наблюдение, после которого исполнение перестало зависеть
        от выбора: цель пройдена строго либо достигнут стоп. first_seen — более
        раннее наблюдение, где исполнение стало возможным (касание), если оно
        было. Правило stop_single_price: одиночная цена за стопом, исполнение
        по ней; stop_inside: цена стопа лежит внутри наблюдения.
        """
        obs = self.seen[confirmed_seq]
        favourable = obs["high"] if self.sign == 1 else obs["low"]
        level = order["price"]
        if order["kind"] == "target":
            rule = "target_passed" if self._better(favourable, level) else "target_touched"
        elif not self._better(level, favourable):
            rule = "stop_inside"
        else:
            rule = "stop_single_price"
        return {"order_index": order["index"], "rule": rule,
                "confirmed_by": self._shown(obs),
                "first_seen": (None if first_seq == confirmed_seq
                               else self._shown(self.seen[first_seq]))}

    def _execution(self, run_id, fill):
        index, part, price, first_seq, confirmed_seq = fill
        order = self.orders[index]
        fee = self.ctx.multiply(self.ctx.multiply(part, price), self.rates[order["kind"]])
        return {
            "witness": self._witness(order, first_seq, confirmed_seq),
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
                 "CHECKPOINT_CONFLICT", "FILL_GAP", "COMPLETENESS_STALE",
                 "COMPLETENESS_UNPROVEN", "OVERFILL", "STAGE1_FULL_CONTRACT")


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


_SOFT_REASONS = ("COMPLETENESS_STALE", "COMPLETENESS_UNPROVEN", "STAGE1_FULL_CONTRACT")


def _completeness(reasons, streams, fill_times, volume_closed, cutoff, max_age, require):
    """Чем обоснована полнота варианта на отсечке и выполнено ли требование.

    basis — на чём стоит утверждение:
      not_established — есть пропуск, противоречие или негодная запись;
      volume_closed   — бесспорные отчёты закрывают весь объём входа;
      checkpoint      — у каждого объявленного источника есть согласованная
                        сверка; полнота доказана СТРОГО ДО complete_before;
      reports_only    — хотя бы у одного источника сверки нет: известно только
                        то, что получено.
    proof — что из этого доказано:
      closed            — новых исполнений быть не может, момент отсечки включён;
      before_cutoff     — учтено всё строго до отсечки; исполнение в момент
                          самой отсечки не исключено;
      before_checkpoint — учтено всё строго до complete_before < cutoff;
      none              — ничего сверх полученного.
    complete_before — граница ВАРИАНТА: наименьшая по потокам. Она показана
    только при основании checkpoint. При пропуске, противоречии или спорной
    записи у варианта границы нет, даже если у отдельных потоков она есть: то,
    что бесспорно для одного потока, не делает полным вариант.
    """
    horizons = [stream["complete_before"] for stream in streams]
    if any(reason["code"] not in _SOFT_REASONS for reason in reasons):
        basis = "not_established"
    elif volume_closed:
        basis = "volume_closed"
    elif all(h is not None for h in horizons):
        basis = "checkpoint"
    else:
        basis = "reports_only"
    before = min(horizons) if basis == "checkpoint" else None
    lag = None if before is None else cutoff - before
    if basis == "volume_closed":
        proof = "closed"
    elif basis == "checkpoint":
        proof = "before_cutoff" if lag == 0 else "before_checkpoint"
    else:
        proof = "none"
    if require == "available":
        met = basis == "volume_closed" or (basis != "not_established" and (
            max_age is None or (lag is not None and lag <= max_age)))
    elif require == "before_cutoff":
        met = proof in ("closed", "before_cutoff")
    else:
        met = proof == "closed"
    # На чьих словах стоит утверждение: сам модуль этого не проверяет.
    assumes = []
    if basis != "not_established":
        assumes.append("reports_true")
        if basis == "checkpoint":
            assumes.append("checkpoints_true")
        if sum(1 for stream in streams if stream["fills"]) > 1:
            assumes.append("sources_disjoint")
    return {
        "basis": basis,
        "proof": proof,
        "complete_before": before,
        "lag": lag,
        "unverified_from": None if proof == "closed" else (0 if before is None else before),
        "fills_at_or_after_horizon": None if before is None else sum(
            1 for ts in fill_times if ts >= before),
        "fills_at_cutoff": sum(1 for ts in fill_times if ts == cutoff),
        "assumes": assumes,
        "require": require,
        "policy_max_age": max_age,
        "policy_met": met,
    }


def _unproven(completeness, streams, cutoff, open_remainder):
    """Причина отказа строгого режима; None, если требование выполнено."""
    if completeness["require"] == "available" or completeness["policy_met"]:
        return None
    lagging = []
    for stream in streams:
        if stream["complete_before"] != cutoff:
            point = stream["checkpoint"]
            lagging.append({"source": stream["source"], "status": stream["status"],
                            "age": None if point is None else cutoff - point["ts"]})
    if completeness["proof"] == "before_cutoff":
        text = ("остаток открыт: исполнение в момент самой отсечки не исключает "
                "ничто из доступного на отсечке; достаточен только закрытый объём")
    else:
        text = ("полнота на отсечке не доказана: нужен закрытый объём или согласованная "
                "сверка каждого объявленного источника ровно на отсечке")
    return {"code": "COMPLETENESS_UNPROVEN", "required": completeness["require"],
            "proof": completeness["proof"], "sources": lagging,
            "open_remainder": open_remainder, "text": text}


def _disputed_sources(reasons):
    """Источники, у которых есть спорная или переставленная запись."""
    out = set()
    for reason in reasons:
        if reason["code"] in ("FILL_CONFLICT", "FILL_ORDER"):
            if "source" in reason:
                out.add(reason["source"])
            out.update(reason.get("sources", ()))
    return out


def _common_completeness(blocks):
    """Полнота пары вариантов: разность не сильнее слабейшего из двух.

    Общая граница — наименьшая из границ вариантов, чья полнота стоит на
    сверках. Закрытый вариант границы не имеет и общую границу не сдвигает.
    Если хотя бы у одного варианта доказательства нет, общей границы нет.
    """
    proofs = [blocks[name]["proof"] for name in VARIANTS]
    weakest = min(proofs, key=_PROOF_RANK.index)
    bounds = [blocks[name]["complete_before"] for name in VARIANTS
              if blocks[name]["proof"] != "closed"]
    before = min(bounds) if bounds and weakest != "none" else None
    return {
        "full": blocks["full"]["basis"], "partial": blocks["partial"]["basis"],
        "common": {
            "proof": weakest,
            "complete_before": before,
            "unverified_from": None if weakest == "closed" else (
                0 if before is None else before),
            "require": blocks["full"]["require"],
            "policy_met": all(blocks[name]["policy_met"] for name in VARIANTS),
        },
    }


def _remaining_status(overfill, basis):
    if overfill:
        return "unknown"
    return {"not_established": "upper_bound", "volume_closed": "closed",
            "checkpoint": "complete_before_horizon",
            "reports_only": "reported_only"}[basis]


def _confirmed(ctx, scenario, cutoff, qty, max_checkpoint_age, require):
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
                        "sources": sorted({rec["source"] for rec in copies
                                           if rec["variant"] == name}),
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
            elif source in _disputed_sources(why):
                # Запись потока спорна и в журнал не вошла: поток не может
                # утверждать, что до сверки учтено всё.
                state = "disputed"
            elif latest is None:
                state = "no_checkpoint"
            else:
                state = "checkpointed"
            streams.append({
                "source": source, "status": state,
                # Строго до этого момента поток полон; сам момент не доказан.
                "complete_before": latest["ts"] if state == "checkpointed" else None,
                "fills_at_or_after_bound": (
                    sum(1 for rec in kept if rec["ts"] >= latest["ts"])
                    if state == "checkpointed" else None),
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
        if overfill:
            why.append({
                "code": "OVERFILL", "confirmed_qty": _text(total),
                "text": "подтверждено больше объёма входа: остаток не определён"})
        elif name == "full" and kept_all and not (len(kept_all) == 1 and total == qty):
            why.append({
                "code": "STAGE1_FULL_CONTRACT",
                "text": "этап 1 принимает в full только одно исполнение на весь объём"})
        completeness = _completeness(
            why, streams, [rec["ts"] for rec in kept_all], total == qty, cutoff,
            max_checkpoint_age, require)
        if stale and not closed:
            why.append({
                "code": "COMPLETENESS_STALE", "sources": stale,
                "text": "нет достаточно свежей сверки полноты у объявленного источника"})
        unproven = _unproven(completeness, streams, cutoff, total < qty)
        if unproven is not None:
            why.append(unproven)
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


def reproduce(result, compare=None, scenario=None):
    """Проверить отчёт по нему самому. Возвращает список расхождений.

    scenario — необязательный исходный вход. С ним отчёт дополнительно
    сравнивается с повторным расчётом на той же отсечке и при записанных
    пределах: это единственная проверка, которая видит согласованную подделку
    и то, чего в отчёте нет (пропущенное срабатывание, чужое наблюдение).

    Без исходного сценария проверяется всё, что отчёт утверждает о себе:
    1) повтор каждого вызова этапа 1 по сохранённым аргументам даёт показанные
       отчёты вариантов и разность;
    2) журнал остатка пересчитывается собственной арифметикой шаг за шагом:
       остаток, вклад шага, суммы нарастающим итогом, время известности;
       последняя строка сходится с отчётом этапа 1, а сам отчёт этапа 1 и
       разность — с пересчётом по формулам этапа 1;
    3) свидетельства, порядок строк, потоки, сверки и блок полноты согласованы
       между собой, с отсечкой и с записанными пределами (policy);
    4) неизвестный исход остался без суммы и без цены;
    5) только modeled: шаги, остановки, развилки, цена и время известности не
       противоречат объявленной области наблюдений (as_of) и друг другу.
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
    if scenario is not None:
        try:
            policy = result["policy"]
            again = replay(scenario, result["cutoff"], max_mark_age=policy["max_mark_age"],
                           max_checkpoint_age=policy["max_checkpoint_age"],
                           require=policy["require"], compare=compare)
        except Exception as error:
            problems.append(f"повтор на входе невозможен: {type(error).__name__}")
        else:
            if again != result:
                keys = sorted(set(again) | set(result)) if type(result) is dict else []
                where = [key for key in keys
                         if key not in again or key not in result or again[key] != result[key]]
                problems.append("отчёт не равен повторному расчёту на входе: "
                                + ", ".join(where))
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
    require = policy["require"]
    if require not in REQUIREMENTS:
        say("policy.require: неизвестное требование")
        return
    if len(policy) != 3 or (mode == "modeled" and (
            policy["max_checkpoint_age"] is not None or require != "available")) or (
            require != "available" and policy["max_checkpoint_age"] is not None):
        say("policy: лишний предел")
    plans = result["modeled_contract"]
    if (plans is None) != (mode == "confirmed"):
        say("modeled_contract: не соответствует режиму")
        return
    if plans is not None:
        # План и ставки в отчёте обязаны пройти ту же проверку, что и на входе.
        rates = plans["fee_rates"]
        if sorted(rates) != ["stop", "target"] or any(
                _parse(ctx, rates[kind]) is None for kind in rates) \
                or sorted(plans["plans"]) != sorted(VARIANTS) or len(plans) != 2:
            say("modeled_contract: ставки или планы не читаются")
            return
        for name in VARIANTS:
            if plans["plans"][name] is not None:
                try:
                    _plan(ctx, plans["plans"][name], name, qty, sign)
                except ReplayInputError as error:
                    say(f"modeled_contract: план {name} не проходит проверку входа ({error.code})")
                    return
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

    first_loss = points = None
    if mode == "modeled":
        first_loss = _check_area(result, say)
        points = _shown_points(ctx, result)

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
                for text in _check_witness(ctx, result, name, execution, sign,
                                           ctx.add(rest, part), report["outcome"] == "known"):
                    say(here + ": " + text)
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
            if (plans["plans"][name] is None) != ("PLAN_INVALID" in codes):
                say(f"{name}: план в отчёте не соответствует причине PLAN_INVALID")
            elif not void:
                broken = _check_branches(ctx, result, name, report, sign) \
                    + _check_possible(ctx, result, name, report, qty)
                for text in broken:
                    say(f"{name}: " + text)
                if first_loss is not None and not broken:
                    for text in _check_course(ctx, result, name, report, sign, qty,
                                              first_loss, points):
                        say(f"{name}: " + text)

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
    basis = None if mode == "modeled" else _common_completeness(
        {name: variants[name]["completeness"] for name in VARIANTS})
    if mine["completeness"] != basis:
        say("difference: основание полноты не равно основаниям вариантов")
    if mode == "modeled":
        if as_of["visible_fills"] is not None or as_of["visible_checkpoints"] is not None:
            say("as_of: счётчики исполнений в режиме modeled")
        _check_observations(ctx, result, say)
        if first_loss is not None:
            _check_known_at(result, say)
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
    disputed = _disputed_sources(reasons)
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
                    else "disputed" if source in disputed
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
        if stream["fills_at_or_after_bound"] != (
                sum(1 for _, ts in mine if ts >= point["ts"])
                if expected == "checkpointed" else None):
            say(here + ": число исполнений за границей потока не сходится")
        if point is None:
            if (expected in ("no_checkpoint", "gap", "disputed")) and (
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
                           cutoff, policy["max_checkpoint_age"], policy["require"])
    if report["completeness"] != wanted:
        say(f"{name}: блок полноты не следует из потоков")
    unproven = _unproven(wanted, streams, cutoff, not volume_closed and not over)
    shown = [{key: value for key, value in reason.items() if key != "text"}
             for reason in reasons if reason["code"] == "COMPLETENESS_UNPROVEN"]
    if shown != ([] if unproven is None else [
            {key: value for key, value in unproven.items() if key != "text"}]):
        say(f"{name}: причина COMPLETENESS_UNPROVEN не следует из требования и потоков")
    if remaining["status"] != _remaining_status(over, wanted["basis"]):
        say(f"{name}: статус остатка не следует из основания полноты")


# ------------------------------------------- свидетельства модельных шагов

_OBS_KEYS = ("seq", "ts", "available_ts", "type", "low", "high", "last")


def _read_observation(ctx, shown, cutoff):
    """Наблюдение из свидетельства: (low, high, last) или None, если негодно."""
    if type(shown) is not dict or sorted(shown) != sorted(_OBS_KEYS):
        return None
    low, high, last = (_parse(ctx, shown[key]) for key in ("low", "high", "last"))
    if low is None or high is None or last is None or low == _ZERO:
        return None
    if type(shown["seq"]) is not int or shown["seq"] < 1 \
            or not (_is_time(shown["ts"], cutoff) and _is_time(shown["available_ts"], cutoff)) \
            or shown["ts"] > shown["available_ts"] or not low <= last <= high:
        return None
    if shown["type"] == "tick":
        if not low == high == last:
            return None
    elif shown["type"] != "bar":
        return None
    return low, high, last


def _reach(sign, kind, level, low, high):
    """Что наблюдение делает с заявкой: (сила, цена исполнения).

    Сила: "forced" — исполнение обязательно; "touch" — цель задета без прохода,
    исполнение возможно; None — заявка не затронута. Цена None при "forced" —
    бар целиком за стопом: цена исполнения не наблюдалась.
    """
    favourable, adverse = (high, low) if sign == 1 else (low, high)
    better = (lambda a, b: a > b) if sign == 1 else (lambda a, b: a < b)
    if kind == "target":
        if better(favourable, level):
            return "forced", level
        return ("touch", level) if favourable == level else (None, None)
    if better(adverse, level):
        return None, None
    if not better(level, favourable):
        return "forced", level
    return "forced", (low if low == high else None)


def _plan_order(ctx, result, name, index):
    plan = result["modeled_contract"]["plans"][name]
    if plan is None or type(index) is not int or not 0 <= index < len(plan):
        return None
    item = plan[index]
    part, level = _parse(ctx, item["qty"]), _parse(ctx, item["price"])
    if part is None or level is None or item["kind"] not in ("target", "stop"):
        return None
    return item, part, level


def _check_witness(ctx, result, name, execution, sign, rest_before, known):
    """Шаг modeled выводится заново из заявки, правила и наблюдения."""
    cutoff = result["cutoff"]
    witness = execution["witness"]
    found = _plan_order(ctx, result, name, witness["order_index"])
    if found is None:
        return ["свидетельство ссылается на заявку, которой нет в плане"]
    item, order_qty, level = found
    out = []
    if (execution["order_id"], execution["kind"]) != (item["order_id"], item["kind"]):
        out.append("исполнение не равно заявке плана")
    confirmed_by = _read_observation(ctx, witness["confirmed_by"], cutoff)
    if confirmed_by is None or witness["confirmed_by"]["seq"] != execution["confirmed_seq"]:
        return out + ["подтверждающее наблюдение негодно или не то"]
    low, high, _ = confirmed_by
    strength, price = _reach(sign, item["kind"], level, low, high)
    rule = {"target": "target_passed"}.get(item["kind"]) or (
        "stop_inside" if price == level else "stop_single_price")
    if strength != "forced" or price is None:
        out.append("наблюдение не подтверждает исполнение заявки")
    elif witness["rule"] != rule or _parse(ctx, execution["price"]) != price:
        out.append("правило или цена исполнения не следуют из наблюдения")
    first = witness["first_seen"]
    if (first is None) != (execution["first_seq"] == execution["confirmed_seq"]):
        out.append("раннее наблюдение не соответствует номерам исполнения")
    elif first is not None:
        early = _read_observation(ctx, first, cutoff)
        if early is None or first["seq"] != execution["first_seq"] \
                or first["ts"] > witness["confirmed_by"]["ts"] \
                or _reach(sign, item["kind"], level, early[0], early[1])[0] is None:
            out.append("раннее наблюдение негодно или заявку не затрагивает")
    part, paid = _parse(ctx, execution["qty"]), _parse(ctx, execution["fee"])
    rate = _parse(ctx, result["modeled_contract"]["fee_rates"][item["kind"]])
    shown_price = _parse(ctx, execution["price"])
    if rate is None or paid != ctx.multiply(ctx.multiply(part, shown_price), rate):
        out.append("комиссия не равна объём × цена × ставка")
    # Заявка исполняется на весь свой объём или на весь остаток, если он меньше.
    if part > order_qty or part > rest_before or (
            known and part != min(order_qty, rest_before)):
        out.append("объём не равен меньшему из объёма заявки и остатка")
    if not (witness["confirmed_by"]["available_ts"] <= execution["known_at"] <= cutoff):
        out.append("исполнение известно раньше подтверждающего наблюдения")
    return out


def _check_area(result, say):
    """Объявленная область наблюдений согласована внутри себя и с ценой.

    Все номера 1..last_seq либо видимы, либо названы в missing. Потеря бывает
    трёх видов: пропуск номеров, спорный повтор, наблюдение без цены.
    Возвращает номер первой потери (last_seq + 1, если потерь нет): только до
    него ведётся открытый вариант. None — область не читается.
    """
    as_of, mark = result["as_of"], result["mark"]
    end = 0 if as_of["last_seq"] is None else as_of["last_seq"]
    if type(end) is not int or type(as_of["visible_events"]) is not int:
        return None                     # уже названо проверкой as_of
    previous, hidden, conflicts, gaps = 0, 0, [], []
    for loss in as_of["missing"]:
        start, stop = loss["from_seq"], loss["to_seq"]
        kind = (loss["code"], loss["text"])
        gap = kind == ("MISSING_DATA", _GAP_TEXT)
        if len(loss) != 4 or type(start) is not int or type(stop) is not int \
                or not previous < start <= stop <= end \
                or not (gap or kind in (("MISSING_DATA", _UNPRICED_TEXT),
                                        ("CONFLICTING_DUPLICATE", _CONFLICT_TEXT))) \
                or (stop == end if gap else start != stop) \
                or (gap and gaps and gaps[-1][1] + 1 == start):
            say("as_of: перечень потерь противоречит сам себе или номерам потока")
            return None
        if gap:
            gaps.append((start, stop))
            hidden += stop - start + 1
        elif loss["code"] == "CONFLICTING_DUPLICATE":
            conflicts.append(start)
        previous = stop
    if as_of["visible_events"] != end - hidden:
        say("as_of: число видимых наблюдений не равно номерам без пропусков")
    copies = as_of["duplicates"]
    seqs = [item["seq"] for item in copies]
    if any(type(item["seq"]) is not int or type(item["copies"]) is not int
           or type(item["identical"]) is not bool or item["copies"] < 2 or len(item) != 3
           for item in copies) \
            or seqs != sorted(set(seqs)) or any(not 1 <= seq <= end for seq in seqs) \
            or any(start <= seq <= stop for seq in seqs for start, stop in gaps) \
            or [item["seq"] for item in copies if not item["identical"]] != conflicts:
        say("as_of: повторы наблюдений не согласованы с перечнем потерь")

    first_loss = as_of["missing"][0]["from_seq"] if as_of["missing"] else end + 1
    through, source = as_of["events_through"], mark["source"]
    if (0 if through is None else through["seq"]) != first_loss - 1:
        say("as_of: граница потока цен стоит не перед первой потерей")
    elif through is not None and through["ts"] > through["available_ts"]:
        say("as_of: граница потока цен известна раньше своего времени")
    # Последнее наблюдение с ценой — последний номер, не вошедший в потери.
    priced, blocked = end, None
    for loss in reversed(as_of["missing"]):
        if loss["to_seq"] != priced:
            break
        if priced == end:
            blocked = end               # последний видимый номер цены не дал
        priced = loss["from_seq"] - 1
    if (0 if source is None else source["seq"]) != priced or mark["blocked_by_seq"] != blocked:
        say("mark: источник цены не последнее наблюдение с ценой в объявленной области")
    limit = result["policy"]["max_mark_age"]
    reason = "NO_OBSERVATION" if source is None else (
        "LATER_OBSERVATION_UNUSABLE" if blocked is not None else
        "STALE" if limit is not None and mark["age"] > limit else None)
    if mark["reason"] != reason:
        say("mark: причина отсутствия цены не следует из области и предела возраста")
    return first_loss


def _shown_points(ctx, result):
    """Что отчёт показывает о ценах: номер наблюдения -> (low, high, целиком ли).

    Поток цен общий, поэтому наблюдение из свидетельства одного варианта
    обязывает и другой. Источник цены переоценки известен одной ценой: для
    тика это всё наблюдение, для бара — нижняя оценка того, что он задел.
    """
    points = {}
    source, price = result["mark"]["source"], result["mark"]["price"]
    if source is not None and _parse(ctx, price) is not None:
        points[source["seq"]] = (_parse(ctx, price),) * 2 + (source["field"] == "price",)
    for name in VARIANTS:
        for execution in result["variants"][name]["executions"]:
            for shown in (execution["witness"]["first_seen"], execution["witness"]["confirmed_by"]):
                read = None if shown is None else _read_observation(ctx, shown, result["cutoff"])
                if read is not None:
                    points[shown["seq"]] = read[:2] + (True,)
    return points


_LOSS_CODES = ("MISSING_DATA", "CONFLICTING_DUPLICATE")


def _check_course(ctx, result, name, report, sign, qty, first_loss, points):
    """Ход варианта внутри области: где остановился и что успел исполнить.

    Открытый вариант обязан остановиться на первой потере или раньше по своей
    причине. Всё, что показано, лежит до остановки. Каждое показанное там
    наблюдение (из свидетельств ОБОИХ вариантов и цены переоценки) исполняет
    свои заявки сразу, пока остаток открыт: пройденную — точно, задетую —
    возможно. Наблюдения, которых в отчёте нет, не видны.
    """
    plan = result["modeled_contract"]["plans"][name]
    executions, possible = report["executions"], report["possible"]
    filled = {e["witness"]["order_index"]: e for e in executions}
    if len(filled) != len(executions):
        return ["одна заявка исполнена дважды"]
    if any(type(e[key]) is not int for e in executions for key in ("first_seq", "confirmed_seq")):
        return []                       # уже названо проверкой строки журнала
    if [e["confirmed_seq"] for e in executions] != sorted(e["confirmed_seq"] for e in executions):
        return ["порядок строк журнала не равен порядку наблюдений"]

    def left(items):
        rest = qty
        for item in items:
            rest = ctx.subtract(rest, _parse(ctx, item["qty"]))
        return rest

    # Наборы, в которых остаток ещё открыт, как множества ID.
    still_open = [{item["id"] for item in items}
                  for items in ([executions] if possible is None else possible)
                  if left(items) != _ZERO]
    out = []
    reasons = report["reasons"]
    halts = [r for r in reasons if r["code"] in _LOSS_CODES + ("STOP_PRICE_UNOBSERVED",)
             or r["code"] == "EQUAL_PRIORITY" and r["text"] == _TIES_TEXT]
    halt, horizon = None, first_loss
    if halts:
        halt = halts[0]
        if len(halts) > 1 or reasons[-1] is not halt or not still_open:
            out.append("причина остановки не одна, не последняя или стоит у закрытого варианта")
        losses = result["as_of"]["missing"]
        if halt["code"] in _LOSS_CODES:
            if not losses or halt != losses[0]:
                out.append("причина остановки не равна первой потере объявленной области")
        elif not halt["seq"] < first_loss:
            out.append("остановка по наблюдению за первой потерей")
        else:
            horizon = halt["seq"]
            if halt["code"] == "STOP_PRICE_UNOBSERVED" and horizon in points:
                # Известное целиком наблюдение цены исполнения не даёт; если
                # показана только цена закрытия бара, она строго за стопом.
                low, high, whole = points[horizon]
                for item in plan:
                    if item["order_id"] in halt["orders"]:
                        level = _parse(ctx, item["price"])
                        force, price = _reach(sign, item["kind"], level, low, high)
                        if item["kind"] != "stop" or force != "forced" \
                                or (price is not None if whole else price == level):
                            out.append("показанная цена наблюдения остановки не за стопом")
    elif still_open and result["as_of"]["missing"]:
        out.append("открытый вариант прошёл через первую потерю наблюдений")
    elif report["outcome"] == "unknown" and possible is None:
        out.append("неизвестный исход без остановки и без неоднозначности")

    late = {e["confirmed_seq"] for e in executions if e["confirmed_seq"] >= horizon} | {
        r["seq"] for r in report["resolved"] + reasons
        if r["code"] in _BRANCH_CODES and r is not halt and r["seq"] >= horizon}
    out += [f"наблюдение {seq} лежит за границей, до которой вёлся расчёт" for seq in sorted(late)]

    for seq in sorted(points):
        if seq >= horizon:
            break
        # Остаток после всего, что подтверждено к этому наблюдению.
        rest = left([e for e in executions if e["confirmed_seq"] <= seq])
        for index, item in enumerate(plan):
            force = _reach(sign, item["kind"], _parse(ctx, item["price"]), *points[seq][:2])[0]
            if force is None:
                continue
            other = filled.get(index)
            if other is not None:
                wrong = other["first_seq"] > seq or (
                    force == "forced" and other["confirmed_seq"] > seq)
            elif possible is None:
                wrong = rest != _ZERO
            else:
                ident = "modeled:{}:{}:{}".format(result["run_id"], name, item["order_id"])
                # Открытый набор без заявки: проход исполнил бы её, касание
                # оставило бы запись о развилке на этом же наблюдении.
                wrong = any(ident not in items for items in still_open) and (
                    force == "forced" or not any(
                        r["code"] == "TOUCH_UNCONFIRMED" and r["seq"] == seq
                        and item["order_id"] in r["orders"] for r in reasons))
            if wrong:
                out.append(f"наблюдение {seq} обязано было исполнить заявку "
                           f"{item['order_id']}, но в журнале этого нет" if force == "forced" else
                           f"наблюдение {seq} задело цель {item['order_id']}, "
                           "но в журнале этого нет")
    return out


def _check_known_at(result, say):
    """Время известности против доставки показанных наблюдений.

    known_at наблюдения N — самая поздняя доставка среди номеров 1..N, одна для
    обоих вариантов. Оно не убывает с номером и не раньше любой показанной
    доставки. Подняться выше показанных доставок оно может только за счёт
    номера, которого в отчёте нет: если все номера отрезка показаны, равенство
    обязано быть точным.
    """
    delivered = {}
    source, through = result["mark"]["source"], result["as_of"]["events_through"]
    moments = {}
    if source is not None:
        delivered[source["seq"]] = source["available_ts"]
    if through is not None:
        moments.setdefault(through["seq"], set()).add(through["available_ts"])
    for name in VARIANTS:
        for execution in result["variants"][name]["executions"]:
            for shown in (execution["witness"]["first_seen"], execution["witness"]["confirmed_by"]):
                if shown is not None:
                    delivered[shown["seq"]] = shown["available_ts"]
            moments.setdefault(execution["confirmed_seq"], set()).add(execution["known_at"])
    numbers = [*delivered, *delivered.values(), *moments, *(v for vs in moments.values() for v in vs)]
    if any(type(number) is not int for number in numbers):
        return                          # уже названо проверками строк и наблюдений
    before, known = 0, 0
    for seq in sorted(moments):
        shown = [delivered[n] for n in delivered if before < n <= seq]
        least = max([known] + shown)
        value = min(moments[seq])
        if len(moments[seq]) > 1:
            say(f"свидетельства: наблюдение {seq} стало известно в разное время")
        elif value < least:
            say(f"свидетельства: известность наблюдения {seq} раньше доставки показанных данных")
        elif value > least and len(shown) == seq - before:
            say(f"свидетельства: известность наблюдения {seq} позже всех доставок, "
                "а скрытых номеров нет")
        before, known = seq, max(least, value)


_BRANCH_CODES = ("ORDER_AMBIGUOUS", "TOUCH_UNCONFIRMED", "EQUAL_PRIORITY",
                 "STOP_PRICE_UNOBSERVED")


def _check_branches(ctx, result, name, report, sign):
    """Записи о развилках modeled: снятые (resolved) и действующие (reasons).

    Каждая называет наблюдение и заявки плана. Снятая развилка касания обязана
    закончиться исполнением каждой задетой цели, и номер касания лежит между
    первым возможным и подтверждающим наблюдением этого исполнения.
    """
    plan = result["modeled_contract"]["plans"][name]
    known_ids = {item["order_id"] for item in plan}
    last = result["as_of"]["last_seq"]
    spans = {e["order_id"]: (e["first_seq"], e["confirmed_seq"]) for e in report["executions"]}
    shown = {}      # (заявка, номер наблюдения) -> что наблюдение делает с заявкой
    for execution in report["executions"]:
        found = _plan_order(ctx, result, name, execution["witness"]["order_index"])
        for observation in (execution["witness"]["confirmed_by"], execution["witness"]["first_seen"]):
            read = None if observation is None else _read_observation(
                ctx, observation, result["cutoff"])
            if found is not None and read is not None:
                shown[(execution["order_id"], observation["seq"])] = _reach(
                    sign, found[0]["kind"], found[2], read[0], read[1])[0]
    out = []
    for kind, records in (("resolved", report["resolved"]), ("reasons", report["reasons"])):
        for record in records:
            if record["code"] not in _BRANCH_CODES:
                if kind == "resolved":
                    out.append("в снятых развилках посторонняя запись")
                continue
            if type(record["seq"]) is not int or last is None or not 1 <= record["seq"] <= last \
                    or not record["orders"] or not set(record["orders"]) <= known_ids:
                out.append("развилка ссылается на наблюдение или заявку, которых нет")
            elif kind == "resolved" and record["code"] == "TOUCH_UNCONFIRMED" and any(
                    order not in spans or not spans[order][0] <= record["seq"] <= spans[order][1]
                    for order in record["orders"]):
                out.append("снятое касание не закончилось исполнением задетой цели")
            elif kind == "resolved" and record["code"] == "TOUCH_UNCONFIRMED" and any(
                    shown.get((order, record["seq"]), "touch") != "touch"
                    for order in record["orders"]):
                out.append("касанием названо наблюдение, которое проходит цель строго")
    touches = {(order, record["seq"]) for record in report["resolved"] + report["reasons"]
               if record["code"] == "TOUCH_UNCONFIRMED" for order in record["orders"]}
    if not out and any(first < confirmed and shown.get((order, first)) == "touch"
           and (order, first) not in touches for order, (first, confirmed) in spans.items()):
        out.append("касание показано в свидетельстве, а записи о развилке нет")
    return out


def _check_possible(ctx, result, name, report, qty):
    """Перечень возможных наборов исполнений при неоднозначном исходе.

    Каждая запись обязана относиться к заявке плана: ID по запуску и заявке,
    объём не больше заявки, цена цели равна её уровню, комиссия по ставке.
    Какие наборы возможны на самом деле, без потока цен проверить нельзя.
    """
    possible = report["possible"]
    if possible is None:
        return []
    if report["outcome"] != "unknown" or type(possible) is not list or len(possible) < 2:
        return ["перечень возможных наборов при однозначном исходе"]
    contract = result["modeled_contract"]
    plan = {"modeled:{}:{}:{}".format(result["run_id"], name, item["order_id"]): item
            for item in contract["plans"][name]}
    for candidate in possible:
        total = _ZERO
        if len({item["id"] for item in candidate}) != len(candidate):
            return ["в возможном наборе заявка исполнена дважды"]
        for item in candidate:
            order = plan.get(item["id"])
            part, price, fee = (_parse(ctx, item[key]) for key in ("qty", "price", "fee"))
            if order is None or part is None or price is None or fee is None \
                    or sorted(item) != ["fee", "id", "price", "qty"] or part == _ZERO:
                return ["возможное исполнение не относится к заявке плана"]
            rate = _parse(ctx, contract["fee_rates"][order["kind"]])
            if part > _parse(ctx, order["qty"]) or (
                    order["kind"] == "target" and price != _parse(ctx, order["price"])) \
                    or fee != ctx.multiply(ctx.multiply(part, price), rate):
                return ["возможное исполнение не следует из заявки и ставки"]
            total = ctx.add(total, part)
        if total > qty:
            return ["возможный набор больше объёма входа"]
    return []


def _check_observations(ctx, result, say):
    """Наблюдения из свидетельств согласованы между собой и с ценой переоценки."""
    by_seq = {}
    for name in VARIANTS:
        for execution in result["variants"][name]["executions"]:
            for shown in (execution["witness"]["confirmed_by"], execution["witness"]["first_seen"]):
                if type(shown) is dict:
                    by_seq.setdefault(shown.get("seq"), []).append(shown)
    if any(type(seq) is not int for seq in by_seq) or any(
            copy != copies[0] for copies in by_seq.values() for copy in copies):
        say("свидетельства: одно наблюдение показано с разным содержимым")
        return
    order = [by_seq[seq][0] for seq in sorted(by_seq)]
    source = result["mark"]["source"]
    times = {obs["seq"]: obs["ts"] for obs in order}
    for item in (source, result["as_of"]["events_through"]):
        if item is not None:
            times.setdefault(item["seq"], item["ts"])
    if any(type(ts) is not int for ts in times.values()) \
            or [times[seq] for seq in sorted(times)] != sorted(times.values()):
        say("свидетельства: время наблюдений убывает с номером")
    last = result["as_of"]["last_seq"]
    if order and (source is None or order[-1]["seq"] > source["seq"]
                  or last is None or order[-1]["seq"] > last):
        say("свидетельства: наблюдение позже последнего наблюдения с ценой")
    if source is not None and source["seq"] in by_seq:
        same = by_seq[source["seq"]][0]
        price = result["mark"]["price"]
        if (same["ts"], same["available_ts"]) != (source["ts"], source["available_ts"]) or (
                price is not None and _parse(ctx, price) != _parse(ctx, same["last"])) \
                or source["field"] != ("price" if same["type"] == "tick" else "close"):
            say("свидетельства: наблюдение не совпадает с источником цены переоценки")
    through = result["as_of"]["events_through"]
    if through is not None and through["seq"] in by_seq \
            and by_seq[through["seq"]][0]["ts"] != through["ts"]:
        say("свидетельства: наблюдение не совпадает с границей потока цен")


# ------------------------------------------------------------------- вход

def replay(scenario, cutoff, *, max_mark_age=None, max_checkpoint_age=None,
           require="available", compare=None):
    """Воспроизвести сценарий на отсечке cutoff. Возвращает новый dict.

    scenario — dict схемы SCHEMA с обязательным fill_mode; вход не изменяется.
    max_mark_age — предел возраста цены переоценки (cutoff - ts).
    max_checkpoint_age — только для confirmed и require="available": предел
    возраста сверки полноты у КАЖДОГО объявленного источника.
    require — требование вызывающего к полноте исполнений (REQUIREMENTS):
    "available" — оценка по доступному; "before_cutoff" и "through_cutoff" —
    строгие режимы, только для confirmed и без max_checkpoint_age.
    compare — функция этапа 1; по умолчанию exit_compare.compare.
    Неверный общий ввод: ReplayInputError. Ошибка внутри одного варианта
    (план, запись исполнения) делает неизвестным только этот вариант.
    """
    cutoff = _integer(cutoff, "cutoff", minimum=0)
    if max_mark_age is not None:
        max_mark_age = _integer(max_mark_age, "max_mark_age", minimum=0)
    if max_checkpoint_age is not None:
        max_checkpoint_age = _integer(max_checkpoint_age, "max_checkpoint_age", minimum=0)
    if type(require) is not str or require not in REQUIREMENTS:
        raise ReplayInputError(
            "REQUIRE", "require", "нужно одно из: " + ", ".join(REQUIREMENTS))
    if require != "available" and max_checkpoint_age is not None:
        raise ReplayInputError(
            "REQUIRE", "max_checkpoint_age",
            "строгое требование само задаёт границу: предел возраста сверки с ним не сочетается")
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
    if mode == "modeled" and require != "available":
        raise ReplayInputError(
            "MODE_FIELDS", "require",
            "в режиме modeled полнота исполнений не утверждается: строгое требование невыполнимо")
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

    models, modeled_contract = {}, None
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
        # Заявки и ставки, по которым выведены исполнения: без них шаг не проверить.
        modeled_contract = {
            "fee_rates": {kind: raw_rates[kind] for kind in ("target", "stop")},
            "plans": {name: (None if models[name].invalid is not None else
                             [{key: item[key] for key in _ORDER_KEYS}
                              for item in raw_plans[name]])
                      for name in VARIANTS},
        }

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
                  "text": _GAP_TEXT})
        expected = obs["seq"] + 1
        if obs["conflict"]:
            lose({"code": "CONFLICTING_DUPLICATE", "from_seq": obs["seq"], "to_seq": obs["seq"],
                  "text": _CONFLICT_TEXT})
            blocked_by = obs["seq"]
            continue
        if last_ts is not None and obs["ts"] < last_ts:
            raise ReplayInputError("TS_ORDER", obs["path"] + ".ts", "ts не может убывать с ростом seq")
        last_ts = obs["ts"]
        if not obs["priced"]:
            lose({"code": "MISSING_DATA", "from_seq": obs["seq"], "to_seq": obs["seq"],
                  "text": _UNPRICED_TEXT})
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
        reports, counts = _confirmed(ctx, scenario, cutoff, qty, max_checkpoint_age, require)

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
    difference["completeness"] = None if mode == "modeled" else _common_completeness(
        {name: reports[name]["completeness"] for name in VARIANTS})
    difference["fill_mode"] = mode
    mark["used_by"] = [name for name in VARIANTS if reports[name]["stage1_mark_used"]]
    return {
        "schema": RESULT_SCHEMA,
        "fill_mode": mode,
        "run_id": run_id,
        "cutoff": cutoff,
        "policy": {"max_mark_age": max_mark_age, "max_checkpoint_age": max_checkpoint_age,
                   "require": require},
        "position": {"side": side, "qty": scenario["qty"], "entry": scenario["entry"],
                     "entry_fee": scenario["entry_fee"]},
        "fill_contract": None if mode == "modeled" else {
            "stream": "variant+source", "sources": "disjoint_additive",
            "declared_sources": list(scenario["fill_sources"])},
        "modeled_contract": modeled_contract,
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

Полный файл, sha256 `03819775513b0068bf6b765093d49b46930c8d0aa3dd8d8961faa151b20dc6b2`.

```python
import collections
import copy
import decimal
import json
import random
import unittest
from fractions import Fraction

from exit_compare import compare
from replay import (FILL_MODES, REQUIREMENTS, RESULT_SCHEMA, SCHEMA, ReplayInputError,
                    replay, reproduce)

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
                                       "complete_before": None, "fills_at_or_after_bound": None,
                                       "fills": 0, "last_seq": None,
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
            "completeness": {"full": "volume_closed", "partial": "volume_closed", "common": {
                "proof": "closed", "complete_before": None, "unverified_from": None,
                "require": "available", "policy_met": True}}})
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
        # Позже меняются только возраст цены и счётчик исполнений в момент отсечки.
        expected = copy.deepcopy(out) | {"cutoff": 69, "mark": dict(out["mark"], age=39)}
        for name in ("full", "partial"):
            self.assertEqual(expected["variants"][name]["completeness"]["fills_at_cutoff"], 1)
            expected["variants"][name]["completeness"]["fills_at_cutoff"] = 0
        self.assertEqual(replay(confirmed(late), 69), expected)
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
        # Закрытому варианту граница сверки не нужна: она остаётся у потока.
        self.assertIsNone(out["variants"]["full"]["completeness"]["complete_before"])
        self.assertEqual(out["variants"]["full"]["remaining"]["streams"][0]["complete_before"], 30)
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
        self.assertEqual((part["outcome"], part["remaining"]["streams"][0]["complete_before"],
                          part["completeness"]["proof"]), ("known", 38, "closed"))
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
        self.assertEqual((part["outcome"], part["remaining"]["streams"][0]["complete_before"]),
                         ("known", 30))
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
            (50, "known", [], "volume_closed", None, "0", "closed",
             "final", "29.854", "final", "-9.998"),
        ])
        # Оценка «до» была выше итога: исполнение по 120 в момент 30 уже
        # состоялось, но на отсечках 30 и 44 о нём ещё нельзя было знать.
        before = replay(self.EPISODE, 30)["variants"]["partial"]
        self.assertEqual(before["completeness"], {
            "basis": "checkpoint", "proof": "before_checkpoint", "complete_before": 25, "lag": 5,
            "unverified_from": 25, "fills_at_or_after_horizon": 0, "fills_at_cutoff": 0,
            "assumes": ["reports_true", "checkpoints_true"], "require": "available",
            "policy_max_age": None, "policy_met": True})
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
            "basis": "checkpoint", "proof": "before_cutoff", "complete_before": 30, "lag": 0,
            "unverified_from": 30, "fills_at_or_after_horizon": 0, "fills_at_cutoff": 0,
            "assumes": ["reports_true", "checkpoints_true"], "require": "available",
            "policy_max_age": 0, "policy_met": True})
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
            "basis": "reports_only", "proof": "none", "complete_before": None, "lag": None,
            "unverified_from": 0, "fills_at_or_after_horizon": None, "fills_at_cutoff": 0,
            "assumes": ["reports_true"], "require": "available",
            "policy_max_age": None, "policy_met": True})
        self.assertEqual(out["difference"]["completeness"],
                         {"full": "volume_closed", "partial": "reports_only", "common": {
                             "proof": "none", "complete_before": None, "unverified_from": 0,
                             "require": "available", "policy_met": True}})
        self.assertEqual(out["policy"], {"max_mark_age": None, "max_checkpoint_age": None,
                                         "require": "available"})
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
        self.assertEqual({key: out["difference"]["completeness"][key]
                          for key in ("full", "partial")},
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
            self.assertEqual(out["policy"], {"max_mark_age": 10, "max_checkpoint_age": None,
                                             "require": "available"})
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
        # этап 5: строгие требования и модельные шаги с касанием и стопом
        "strict": (confirmed([F1, P1], checkpoints=[checkpoint("partial", 1, 30),
                                                   checkpoint("full", 1, 30)]),
                   30, {"require": "before_cutoff"}),
        "refused": (confirmed([F1, P1], checkpoints=[checkpoint("partial", 1, 30)]),
                    30, {"require": "through_cutoff"}),
        "lagging": (two([FA, A1], [checkpoint("partial", 1, 30, source=SRC_A),
                                   checkpoint("partial", 0, 22, source=SRC_B)]),
                    30, {"require": "before_cutoff"}),
        "modeled_touch": (modeled([tick(1, "110"), tick(2, "112"), tick(3, "88")]), 30, {}),
        "modeled_unknown": (modeled([tick(1, "110")]), 10, {}),
        # этап 6: область наблюдений с потерями, повторами и опозданием
        "modeled_lost": (modeled([tick(1, "111", 25), tick(2, "112"), tick(2, "112"), tick(4, "115"),
                                  tick(5, "116"), tick(5, "117"), tick(6, None)]), 60, {}),
        "modeled_late": (modeled([tick(1, "110", 35), tick(2, "112"), tick(3, "121")]), 40, {}),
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
             lambda r: part(r)["completeness"].update(complete_before=30, lag=0, unverified_from=30,
                                                      proof="before_cutoff")),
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
            ("closed", "схема", lambda r: r.update(schema="enot-twins-replay-result/4")),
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
        part["remaining"]["streams"][0].update(complete_before=15, fills_at_or_after_bound=1)
        part["completeness"].update(complete_before=15, lag=15, unverified_from=15,
                                    fills_at_or_after_horizon=1, proof="before_checkpoint")
        out["difference"]["completeness"]["common"].update(complete_before=15, unverified_from=15)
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
        ("as_of", "last_seq"), ("as_of", "visible_events"),     # только confirmed
        # этап 6: сколько копий пришло и у какого из видимых номеров; время
        # границы, если её наблюдение не показано; собственная доставка шага,
        # когда известность задана более поздней доставкой другого наблюдения
        ("as_of", "duplicates", "*", "copies"), ("as_of", "duplicates", "*", "seq"),
        ("as_of", "events_through", "ts"),
        ("variants", "*", "executions", "*", "witness", "confirmed_by", "available_ts"),
        ("as_of", "visible_fills"), ("as_of", "visible_checkpoints"),
        ("as_of", "events_through", "available_ts"),
        ("mark", "source", "field"), ("mark", "source", "available_ts"),
        ("variants", "*", "possible"),
        ("variants", "*", "remaining", "streams", "*", "checkpoints"),
        ("variants", "*", "remaining", "streams", "*", "last_seq"),
        ("variants", "*", "remaining", "streams", "*", "checkpoint", "evidence", "*", "path"),
        ("variants", "*", "remaining", "ledger", "*", "data", "evidence", "*", "path"),
        ("variants", "*", "remaining", "ledger", "*", "data", "evidence", "*", "available_ts"),
        # этап 5, modeled: время наблюдения из свидетельства связано с отчётом
        # только порядком и отсечкой; у заявки, которая не исполнилась,
        # правдоподобная замена поля не видна, как и ставка комиссии вида, по
        # которому исполнений не было
        ("variants", "*", "executions", "*", "witness", "confirmed_by", "ts"),
        ("variants", "*", "executions", "*", "witness", "first_seen", "ts"),
        ("variants", "*", "executions", "*", "witness", "first_seen", "available_ts"),
        ("modeled_contract", "fee_rates", "stop"),
        ("modeled_contract", "plans", "*", "*", "order_id"),
        ("modeled_contract", "plans", "*", "*", "priority"),
        ("modeled_contract", "plans", "*", "*", "price"),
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
                if "text" in path and generic[:2] != ("as_of", "missing"):
                    continue                    # пояснительный текст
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


# ============================================================ этап 5

def strict_view(out, name="partial"):
    report = out["variants"][name]
    return (report["outcome"], codes(report), report["completeness"]["proof"],
            report["completeness"]["policy_met"])


class StrictRequirement(unittest.TestCase):
    """Контракт между оценкой по доступному и требованием доказанной полноты."""

    OPEN = confirmed([F1, P1], checkpoints=[checkpoint("partial", 1, 30),
                                            checkpoint("full", 1, 30)])

    def test_requirement_is_validated_and_recorded(self):
        self.assertEqual(REQUIREMENTS, ("available", "before_cutoff", "through_cutoff"))
        for bad in (None, "strict", "", 1, True, ["available"]):
            with self.assertRaises(ReplayInputError) as caught:
                replay(self.OPEN, 30, require=bad)
            self.assertEqual((caught.exception.code, caught.exception.path), ("REQUIRE", "require"))
        # Строгое требование и предел возраста сверки — два разных правила об
        # одном и том же: вместе не задаются, даже если предел нулевой.
        for strict in REQUIREMENTS[1:]:
            with self.assertRaises(ReplayInputError) as caught:
                replay(self.OPEN, 30, require=strict, max_checkpoint_age=0)
            self.assertEqual(caught.exception.code, "REQUIRE")
            # В modeled полнота исполнений не утверждается: возможен только отказ ввода.
            with self.assertRaises(ReplayInputError) as caught:
                replay(modeled(PRICES), 30, require=strict)
            self.assertEqual((caught.exception.code, caught.exception.path),
                             ("MODE_FIELDS", "require"))
            out = replay(self.OPEN, 30, require=strict, max_mark_age=5)
            self.assertEqual(out["policy"], {"max_mark_age": 5, "max_checkpoint_age": None,
                                             "require": strict})
            for name in ("full", "partial"):
                self.assertEqual(out["variants"][name]["completeness"]["require"], strict)
            self.assertEqual(out["difference"]["completeness"]["common"]["require"], strict)
        self.assertEqual(replay(modeled(PRICES), 30)["policy"]["require"], "available")

    def test_default_is_the_available_estimate(self):
        rng = random.Random(55)
        for case in range(40):
            scenario, _ = truthful(rng)
            for cutoff in (20, 40, 70):
                for limits in ({}, {"max_checkpoint_age": 10}):
                    self.assertEqual(replay(scenario, cutoff, **limits),
                                     replay(scenario, cutoff, require="available", **limits))

    def test_three_requirements_on_one_input(self):
        # Partial: одно исполнение из двух, сверка источника ровно на отсечке.
        got = {require: replay(self.OPEN, 30, require=require) for require in REQUIREMENTS}
        self.assertEqual(strict_view(got["available"]), ("known", [], "before_cutoff", True))
        self.assertEqual(strict_view(got["before_cutoff"]), ("known", [], "before_cutoff", True))
        self.assertEqual(strict_view(got["through_cutoff"]),
                         ("unknown", ["COMPLETENESS_UNPROVEN"], "before_cutoff", False))
        # Число там, где оно есть, одно и то же: требование расчёт не меняет.
        for require in ("available", "before_cutoff"):
            self.assertEqual((net(got[require]["variants"]["partial"]),
                              got[require]["difference"]["status"],
                              got[require]["difference"]["partial_minus_full"]),
                             ("30.878", "estimate", "-8.974"))
        refused = got["through_cutoff"]
        part = refused["variants"]["partial"]
        reason = dict(part["reasons"][0])
        self.assertIn("в момент самой отсечки", reason.pop("text"))
        self.assertEqual(reason, {"code": "COMPLETENESS_UNPROVEN", "required": "through_cutoff",
                                  "proof": "before_cutoff", "sources": [], "open_remainder": True})
        # Отказ не стирает бесспорное: шаг в журнале, этап 1 без цены и без суммы.
        self.assertEqual((ids(part), part["stage1"]["realized_gross"], part["stage1_mark"],
                          net(part), part["stage1_scope"]),
                         (["confirmed:P1"], "10", None, None, "undisputed_only"))
        self.assertEqual((part["remaining"]["qty"], part["remaining"]["status"]),
                         ("1", "complete_before_horizon"))
        # Закрытый full доказан при любом требовании и сохраняет число.
        for require in REQUIREMENTS:
            self.assertEqual(strict_view(got[require], "full"), ("known", [], "closed", True))
            self.assertEqual(net(got[require]["variants"]["full"]), "39.852")
            self.assertEqual(reproduce(json.loads(json.dumps(got[require]))), [])
        self.assertEqual((refused["difference"]["status"],
                          refused["difference"]["partial_minus_full"]), ("unknown", None))
        self.assertEqual(refused["difference"]["reasons"], [dict(part["reasons"][0],
                                                                 variant="partial")])

    def test_what_counts_as_sufficient_evidence(self):
        point = lambda count, ts, **kw: checkpoint("partial", count, ts, **kw)
        table = [
            # исполнения partial, сверки partial, отсечка: proof; исходы трёх требований
            ("закрыт без единой сверки", [P1, P2], [], 30, "closed", "kkk"),
            ("закрыт, сверка старая", [P1, P2], [point(1, 25)], 90, "closed", "kkk"),
            ("открыт, сверка на отсечке", [P1], [point(1, 30)], 30, "before_cutoff", "kku"),
            ("открыт, сверка на единицу раньше", [P1], [point(1, 29)], 30,
             "before_checkpoint", "kuu"),
            ("открыт, сверок нет", [P1], [], 30, "none", "kuu"),
            ("ничего не было, сверка нуля на отсечке", [], [point(0, 30)], 30,
             "before_cutoff", "kku"),
            ("ничего не было, сверок нет", [], [], 30, "none", "kuu"),
            ("сверка на отсечке доставлена позже", [P1], [point(1, 30, available=31)], 30,
             "none", "kuu"),
            ("та же сверка после доставки, отсечка ушла", [P1], [point(1, 30, available=31)], 31,
             "before_checkpoint", "kuu"),
            ("сверка обещает отчёт, которого нет", [P1], [point(2, 30)], 30, "none", "uuu"),
            ("объём сходится, но номер пропущен", [P1, dict(P2, seq=3)], [], 30, "none", "uuu"),
            ("сверка противоречит исполнению", [P1], [point(0, 25), point(1, 30)], 30,
             "none", "uuu"),
        ]
        for label, fills, points, cutoff, proof, outcomes in table:
            scenario = confirmed([F1] + fills, checkpoints=points)
            for require, expected in zip(REQUIREMENTS, outcomes):
                out = replay(scenario, cutoff, require=require)
                part = out["variants"]["partial"]
                self.assertEqual((part["completeness"]["proof"], part["outcome"][0]),
                                 (proof, expected), (label, require))
                self.assertEqual(part["completeness"]["policy_met"], expected == "k",
                                 (label, require))
                # Причина строгого отказа стоит ровно тогда, когда требование не выполнено.
                self.assertEqual("COMPLETENESS_UNPROVEN" in codes(part),
                                 require != "available" and not part["completeness"]["policy_met"],
                                 (label, require))
                self.assertEqual(reproduce(json.loads(json.dumps(out))), [], (label, require))

    def test_coincident_labels_at_the_cutoff(self):
        # 1. Исполнение в момент сверки и отсечки, внутри счётчика: оно учтено,
        #    но момент отсечки всё равно не доказан.
        inside = confirmed([F1, P1, P2], qty="3", checkpoints=[checkpoint("partial", 2, 30)])
        inside["fills"][0] = dict(F1, qty="3")
        part = replay(inside, 30, require="before_cutoff")["variants"]["partial"]
        self.assertEqual(strict_view(replay(inside, 30, require="before_cutoff")),
                         ("known", [], "before_cutoff", True))
        self.assertEqual((part["completeness"]["fills_at_cutoff"],
                          part["completeness"]["fills_at_or_after_horizon"],
                          part["remaining"]["streams"][0]["fills_at_or_after_bound"],
                          part["remaining"]["qty"]), (1, 1, 1, "1"))
        # 2. То же исполнение ЗА счётчиком сверки того же момента: согласовано,
        #    учтено, но сверка о нём не говорит ничего.
        beyond = copy.deepcopy(inside)
        beyond["fill_checkpoints"] = [checkpoint("partial", 1, 30)]
        part = replay(beyond, 30, require="before_cutoff")["variants"]["partial"]
        self.assertEqual((part["outcome"], part["completeness"]["proof"], ids(part),
                          part["completeness"]["fills_at_cutoff"]),
                         ("known", "before_cutoff", ["confirmed:P1", "confirmed:P2"], 1))
        # 3. Почему through_cutoff отказывает: третье исполнение того же момента
        #    30 приходит в 40 и НЕ противоречит ни одной сверке. Результат
        #    before_cutoff на отсечке 30 был верен строго до 30 и неверен на 30.
        late = copy.deepcopy(inside)
        late["fills"].append(fill("partial", "P3", 3, "1", "121", "0.024", 30, available=40))
        at_30 = replay(late, 30, require="before_cutoff")["variants"]["partial"]
        self.assertEqual((at_30["outcome"], at_30["remaining"]["qty"]), ("known", "1"))
        self.assertEqual(strict_view(replay(late, 30, require="through_cutoff")),
                         ("unknown", ["COMPLETENESS_UNPROVEN"], "before_cutoff", False))
        at_40 = replay(late, 40, require="through_cutoff")["variants"]["partial"]
        self.assertEqual((at_40["outcome"], codes(at_40), at_40["remaining"]["qty"],
                          at_40["completeness"]["proof"]), ("known", [], "0", "closed"))
        # Всё, что было строго до 30, на отсечке 30 уже стояло в журнале.
        self.assertEqual([e["fill_id"] for e in at_40["executions"] if e["ts"] < 30],
                         [e["fill_id"] for e in at_30["executions"] if e["ts"] < 30])
        # 4. Две сверки одного момента с разными счётчиками согласованы только
        #    с исполнениями ровно этого момента; берётся больший счётчик.
        double = copy.deepcopy(inside)
        double["fill_checkpoints"] = [checkpoint("partial", 1, 30), checkpoint("partial", 2, 30)]
        part = replay(double, 30, require="before_cutoff")["variants"]["partial"]
        self.assertEqual((part["outcome"], part["remaining"]["streams"][0]["required_count"]),
                         ("known", 2))
        double["fill_checkpoints"][1] = checkpoint("partial", 3, 30)
        self.assertEqual(codes(replay(double, 30, require="before_cutoff")["variants"]["partial"]),
                         ["FILL_GAP", "COMPLETENESS_UNPROVEN"])
        # Счётчик момента отсечки считает только его: исполнение на единицу раньше не входит.
        near = confirmed([F1, P1, dict(P2, ts=29, available_ts=29)], qty="3",
                         checkpoints=[checkpoint("partial", 2, 30)])
        part = replay(near, 30, require="before_cutoff")["variants"]["partial"]
        self.assertEqual((part["outcome"], part["completeness"]["fills_at_cutoff"],
                          part["completeness"]["fills_at_or_after_horizon"]), ("known", 0, 0))
        # 5. Исполнение строго раньше сверки, но за её счётчиком — противоречие.
        early = confirmed([F1, P1, dict(P2, ts=29)], qty="3",
                          checkpoints=[checkpoint("partial", 1, 30)])
        self.assertEqual(codes(replay(early, 30, require="before_cutoff")["variants"]["partial"]),
                         ["CHECKPOINT_CONFLICT", "COMPLETENESS_UNPROVEN"])

    def test_several_sources(self):
        a_at = checkpoint("partial", 1, 30, source=SRC_A)
        b_at = checkpoint("partial", 1, 30, source=SRC_B)
        base = dict(two([FA, A1, B1]), qty="3")
        base["fills"][0] = dict(FA, qty="3")
        # Сверка одного источника ничего не говорит о другом.
        out = replay(dict(base, fill_checkpoints=[a_at]), 30, require="before_cutoff")
        part = out["variants"]["partial"]
        self.assertEqual(strict_view(out), ("unknown", ["COMPLETENESS_UNPROVEN"], "none", False))
        self.assertEqual(part["reasons"][0]["sources"],
                         [{"source": SRC_B, "status": "no_checkpoint", "age": None}])
        # Оба источника сверены на отсечке: достаточно.
        out = replay(dict(base, fill_checkpoints=[a_at, b_at]), 30, require="before_cutoff")
        part = out["variants"]["partial"]
        self.assertEqual(strict_view(out), ("known", [], "before_cutoff", True))
        self.assertEqual(part["completeness"]["assumes"],
                         ["reports_true", "checkpoints_true", "sources_disjoint"])
        # Один отстаёт на единицу времени: назван он, его состояние и возраст.
        out = replay(dict(base, fill_checkpoints=[a_at, dict(b_at, ts=29, available_ts=29)]), 30,
                     require="before_cutoff")
        part = out["variants"]["partial"]
        self.assertEqual((strict_view(out), part["reasons"][0]["sources"]), (
            ("unknown", ["COMPLETENESS_UNPROVEN"], "before_checkpoint", False),
            [{"source": SRC_B, "status": "checkpointed", "age": 1}]))
        # Молчащий источник обязан подтвердить ноль ровно на отсечке.
        silent = dict(two([FA, A1]), fill_checkpoints=[a_at])
        self.assertEqual(strict_view(replay(silent, 30, require="before_cutoff")),
                         ("unknown", ["COMPLETENESS_UNPROVEN"], "none", False))
        silent["fill_checkpoints"].append(checkpoint("partial", 0, 30, source=SRC_B))
        out = replay(silent, 30, require="before_cutoff")
        self.assertEqual(strict_view(out), ("known", [], "before_cutoff", True))
        self.assertEqual(out["variants"]["partial"]["completeness"]["assumes"],
                         ["reports_true", "checkpoints_true"])
        # Объём закрыт двумя источниками без сверок: достаточно при любом
        # требовании, но стоит на допущении о непересекающихся источниках.
        closed = two([FA, A1, A2, B1])
        for require in REQUIREMENTS:
            out = replay(closed, 30, require=require)
            self.assertEqual(strict_view(out), ("known", [], "closed", True))
            self.assertEqual(out["variants"]["partial"]["completeness"]["assumes"],
                             ["reports_true", "sources_disjoint"])

    def test_mirrored_report_is_the_limit_of_volume_closed(self):
        # Одно и то же исполнение сообщили оба источника под разными ID и записями.
        # Истина: закрыта половина. Модуль видит закрытый объём: отличить нельзя.
        mirror = fill("partial", "M1", 1, "1", "110", "0.022", 20, source=SRC_B)
        out = replay(two([FA, dict(A1, qty="1", price="110", fee="0.022"), mirror]), 30,
                     require="through_cutoff")
        part = out["variants"]["partial"]
        self.assertEqual((part["outcome"], part["remaining"]["qty"],
                          part["completeness"]["proof"]), ("known", "0", "closed"))
        # Единственный след — названное допущение.
        self.assertIn("sources_disjoint", part["completeness"]["assumes"])

    def test_before_cutoff_equals_the_zero_age_limit(self):
        """Строгое требование before_cutoff и прежний предел возраста 0 дают один исход."""
        rng = random.Random(505)
        rename = {"COMPLETENESS_STALE": "X", "COMPLETENESS_UNPROVEN": "X"}
        runs = refused = 0
        for case in range(250):
            scenario, _ = truthful(rng)
            for cutoff in (10, 20, 25, 30, 40, 60, 200):
                old = replay(scenario, cutoff, max_checkpoint_age=0)
                new = replay(scenario, cutoff, require="before_cutoff")
                for name in ("full", "partial"):
                    was, now = old["variants"][name], new["variants"][name]
                    self.assertEqual(was["outcome"], now["outcome"])
                    self.assertEqual(was["stage1"], now["stage1"])
                    hard = [c for c in codes(was) if c not in rename]
                    if not hard:
                        self.assertEqual([rename.get(c, c) for c in codes(was)],
                                         [rename.get(c, c) for c in codes(now)])
                    refused += "COMPLETENESS_UNPROVEN" in codes(now)
                self.assertEqual(old["difference"]["partial_minus_full"],
                                 new["difference"]["partial_minus_full"])
                runs += 1
        self.assertEqual(runs, 1750)
        self.assertGreater(refused, 300)

    def test_strict_results_against_hidden_truth(self):
        """Честные потоки с опозданиями: что обещает каждое требование и держит ли."""
        rng = random.Random(8128)
        seen = collections.Counter()
        for case in range(700):
            if case < 400:
                scenario, truth = truthful(rng)
                cutoffs = (10, 20, 25, 30, 40, 50, 60)
            else:
                scenario, truth = at_the_moment(rng)
                cutoffs = (30,)
            for cutoff in cutoffs:
                before = {row["fill_id"] for row in truth if row["ts"] < cutoff}
                through = {row["fill_id"] for row in truth if row["ts"] <= cutoff}
                got = {}
                for require in REQUIREMENTS:
                    part = replay(scenario, cutoff, require=require)["variants"]["partial"]
                    got[require] = part
                    if part["outcome"] != "known":
                        continue
                    shown = {e["fill_id"] for e in part["executions"]}
                    seen[require] += 1
                    if require == "before_cutoff":
                        # Обещание: всё, что произошло строго до отсечки, учтено.
                        self.assertLessEqual(before, shown)
                        seen["момент отсечки упущен"] += not through <= shown
                    elif require == "through_cutoff":
                        # Обещание: учтено всё, включая момент отсечки; остаток точен.
                        self.assertLessEqual(through, shown)
                        self.assertEqual(part["remaining"]["qty"], "0")
                    else:
                        seen["оценка неполна до отсечки"] += not before <= shown
                # Требования вложены: более строгое известно только там, где известно слабее.
                known = [got[r]["outcome"] == "known" for r in REQUIREMENTS]
                self.assertTrue(known[0] >= known[1] >= known[2])
                # Достигнутый уровень от требования не зависит.
                self.assertEqual(len({got[r]["completeness"]["proof"] for r in REQUIREMENTS}), 1)
        # Оценка по доступному действительно бывает неполной, before_cutoff
        # действительно упускает момент отсечки, through_cutoff — никогда.
        self.assertGreater(seen["оценка неполна до отсечки"], 50)
        self.assertGreater(seen["момент отсечки упущен"], 0)
        self.assertGreater(seen["before_cutoff"], 100)
        self.assertGreater(seen["through_cutoff"], 50)
        self.assertGreater(seen["available"], seen["before_cutoff"])

    def test_known_second_alternative_survives_strict_refusal(self):
        full_point = checkpoint("full", 1, 30)
        # Partial не доказан, full закрыт: число full сохранено.
        out = replay(confirmed([F1, P1], checkpoints=[full_point]), 30, require="before_cutoff")
        self.assertEqual((strict_view(out)[:2], strict_view(out, "full")[:2],
                          net(out["variants"]["full"])),
                         (("unknown", ["COMPLETENESS_UNPROVEN"]), ("known", []), "39.852"))
        # Наоборот: full открыт и не сверен, partial закрыт.
        out = replay(confirmed([P1, P2]), 30, require="before_cutoff")
        self.assertEqual((strict_view(out, "full")[:2], strict_view(out)[:2],
                          net(out["variants"]["partial"])),
                         (("unknown", ["COMPLETENESS_UNPROVEN"]), ("known", []), "29.854"))
        self.assertEqual(out["difference"]["reasons"][0]["variant"], "full")
        # Обе открыты и сверены на отсечке: разность есть при before_cutoff
        # и её нет при through_cutoff.
        both = confirmed([P1], checkpoints=[checkpoint("partial", 1, 30),
                                            checkpoint("full", 0, 30)])
        out = replay(both, 30, require="before_cutoff")
        self.assertEqual((out["difference"]["status"], out["difference"]["partial_minus_full"]),
                         ("estimate", "-11.022"))
        out = replay(both, 30, require="through_cutoff")
        self.assertEqual(out["difference"]["status"], "unknown")
        self.assertEqual(sorted(r["variant"] for r in out["difference"]["reasons"]),
                         ["full", "partial"])

    def test_strict_modes_see_no_future(self):
        rng = random.Random(4242)
        runs = 0
        for case in range(120):
            scenario, _ = truthful(rng)
            for cutoff in (15, 30, 45, 70):
                masked = copy.deepcopy(scenario)
                for key in ("events", "fills", "fill_checkpoints"):
                    masked[key] = [record if record["available_ts"] <= cutoff
                                   else {"available_ts": record["available_ts"], "junk": object()}
                                   for record in masked[key]]
                for require in REQUIREMENTS[1:]:
                    whole = replay(scenario, cutoff, require=require)
                    self.assertEqual(json.dumps(whole, sort_keys=True),
                                     json.dumps(replay(masked, cutoff, require=require),
                                                sort_keys=True))
                    self.assertEqual(reproduce(whole), [])
                    self.assertEqual(reproduce(whole, scenario=masked), [])
                    for path, value in leaves(whole):
                        if path[-1] in ("ts", "available_ts", "known_at", "complete_before"):
                            self.assertTrue(value is None or value <= cutoff, path)
                    runs += 1
        self.assertEqual(runs, 960)


class Bounds(unittest.TestCase):
    """Как границы в отчёте относятся к потоку, варианту и паре вариантов."""

    def test_disputed_stream_claims_no_bound(self):
        point = checkpoint("partial", 2, 30)
        cases = {
            "один номер у двух ID": [P1, P2, fill("partial", "P9", 2, "0.5", "119", "0.01", 30)],
            "один ID с разным содержимым": [P1, P2, dict(P2, qty="0.5")],
            "одна запись под двумя ID": [P1, P2, dict(P2, fill_id="P9")],
            "время убывает с номером": [dict(P1, ts=30, available_ts=30),
                                        dict(P2, ts=20, available_ts=30)],
        }
        for label, fills in cases.items():
            out = replay(confirmed([F1] + fills, qty="3", checkpoints=[point]), 30)
            part = out["variants"]["partial"]
            stream = part["remaining"]["streams"][0]
            self.assertIn(codes(part)[0], ("FILL_CONFLICT", "FILL_ORDER"), label)
            # У потока есть сверка, но спорная запись в журнал не вошла или порядок
            # неизвестен: ни поток, ни вариант не утверждают границу.
            self.assertEqual((stream["status"], stream["complete_before"],
                              stream["fills_at_or_after_bound"]), ("disputed", None, None), label)
            self.assertIsNotNone(stream["checkpoint"], label)
            self.assertEqual((part["completeness"]["basis"], part["completeness"]["proof"],
                              part["completeness"]["complete_before"],
                              part["completeness"]["unverified_from"],
                              part["completeness"]["assumes"]),
                             ("not_established", "none", None, 0, []), label)
            self.assertEqual(reproduce(json.loads(json.dumps(out))), [], label)

    def test_dispute_in_one_stream_leaves_the_other_stream_its_bound(self):
        fills = [FA, A1, B1, dict(B1, qty="0.25")]
        points = [checkpoint("partial", 1, 28, source=SRC_A),
                  checkpoint("partial", 1, 28, source=SRC_B)]
        part = replay(two(fills, points), 30)["variants"]["partial"]
        streams = {s["source"]: s for s in part["remaining"]["streams"]}
        self.assertEqual((streams[SRC_A]["status"], streams[SRC_A]["complete_before"]),
                         ("checkpointed", 28))
        self.assertEqual((streams[SRC_B]["status"], streams[SRC_B]["complete_before"]),
                         ("disputed", None))
        # Бесспорный поток сохраняет свою границу; у варианта её нет.
        self.assertEqual(part["reasons"][0]["sources"], [SRC_B])
        self.assertEqual((part["completeness"]["complete_before"],
                          part["completeness"]["unverified_from"]), (None, 0))

    def test_variant_bound_is_shown_only_when_it_is_the_claim(self):
        point = checkpoint("partial", 1, 25)
        # checkpoint: граница варианта равна границе потока.
        part = replay(confirmed([F1, P1], checkpoints=[point]), 30)["variants"]["partial"]
        self.assertEqual((part["completeness"]["complete_before"],
                          part["remaining"]["streams"][0]["complete_before"]), (25, 25))
        # volume_closed: доказано всё, граница сверки осталась только у потока.
        part = replay(confirmed([F1, P1, P2], checkpoints=[point]), 30)["variants"]["partial"]
        self.assertEqual((part["completeness"]["proof"], part["completeness"]["complete_before"],
                          part["completeness"]["lag"], part["completeness"]["unverified_from"],
                          part["remaining"]["streams"][0]["complete_before"]),
                         ("closed", None, None, None, 25))
        # Негодная запись ни к какому потоку не относится: поток цел, вариант без границы.
        broken = dict(P2, qty="-1")
        part = replay(confirmed([F1, P1, broken], checkpoints=[point]), 30)["variants"]["partial"]
        self.assertEqual((codes(part), part["remaining"]["streams"][0]["complete_before"],
                          part["completeness"]["complete_before"],
                          part["completeness"]["unverified_from"]),
                         (["FILL_INVALID"], 25, None, 0))

    def test_variant_bound_is_the_oldest_stream_and_counts_are_separate(self):
        b_fill = fill("partial", "B1", 1, "0.5", "115", "0.023", 27, source=SRC_B)
        scenario = dict(two([FA, A1, b_fill], [checkpoint("partial", 1, 24, source=SRC_A),
                                              checkpoint("partial", 1, 29, source=SRC_B)]),
                        qty="3")
        scenario["fills"][0] = dict(FA, qty="3")
        part = replay(scenario, 30)["variants"]["partial"]
        streams = {s["source"]: s for s in part["remaining"]["streams"]}
        self.assertEqual((streams[SRC_A]["complete_before"], streams[SRC_B]["complete_before"],
                          part["completeness"]["complete_before"], part["completeness"]["lag"]),
                         (24, 29, 24, 6))
        # Исполнение B в момент 27 лежит за границей варианта, но внутри границы
        # своего потока: счётчик варианта его считает, счётчик потока — нет.
        self.assertEqual((part["completeness"]["fills_at_or_after_horizon"],
                          streams[SRC_A]["fills_at_or_after_bound"],
                          streams[SRC_B]["fills_at_or_after_bound"]), (1, 0, 0))

    def test_common_bound_of_the_pair(self):
        common = lambda out: out["difference"]["completeness"]["common"]
        # Оба открыты, сверки в 28 и 25: общая граница — меньшая.
        out = replay(confirmed([P1], checkpoints=[checkpoint("full", 0, 28),
                                                  checkpoint("partial", 1, 25)]), 30)
        self.assertEqual(common(out), {"proof": "before_checkpoint", "complete_before": 25,
                                       "unverified_from": 25, "require": "available",
                                       "policy_met": True})
        # Full закрыт: общую границу задаёт один partial.
        out = replay(confirmed([F1, P1], checkpoints=[checkpoint("partial", 1, 30)]), 30)
        self.assertEqual((common(out)["proof"], common(out)["complete_before"]),
                         ("before_cutoff", 30))
        # Оба закрыты: границы нет, недоказанного промежутка нет.
        out = replay(confirmed([F1, P1, P2]), 30)
        self.assertEqual((common(out)["proof"], common(out)["complete_before"],
                          common(out)["unverified_from"]), ("closed", None, None))
        # У одного доказательства нет: у пары нет ни границы, ни доказательства.
        out = replay(confirmed([P1], checkpoints=[checkpoint("partial", 1, 30)]), 30)
        self.assertEqual((common(out)["proof"], common(out)["complete_before"],
                          common(out)["unverified_from"]), ("none", None, 0))
        # Требование выполнено у пары, только если выполнено у обоих.
        out = replay(confirmed([F1, P1], checkpoints=[checkpoint("partial", 1, 29)]), 30,
                     require="before_cutoff")
        self.assertEqual((common(out)["require"], common(out)["policy_met"]),
                         ("before_cutoff", False))

    def test_bound_invariants_on_random_streams(self):
        rng = random.Random(77)
        rank = ("none", "before_checkpoint", "before_cutoff", "closed")
        for case in range(200):
            scenario, _ = truthful(rng)
            for cutoff in (10, 20, 30, 40, 60):
                out = replay(scenario, cutoff)
                blocks = []
                for name in ("full", "partial"):
                    report = out["variants"][name]
                    block, streams = report["completeness"], report["remaining"]["streams"]
                    blocks.append(block)
                    bounds = [s["complete_before"] for s in streams]
                    if block["complete_before"] is not None:
                        self.assertEqual(block["basis"], "checkpoint")
                        self.assertEqual(block["complete_before"], min(bounds))
                        self.assertLessEqual(block["complete_before"], cutoff)
                        self.assertGreaterEqual(
                            block["fills_at_or_after_horizon"],
                            sum(s["fills_at_or_after_bound"] for s in streams))
                    for stream in streams:
                        self.assertEqual(stream["complete_before"] is not None,
                                         stream["status"] == "checkpointed")
                    self.assertEqual(block["proof"] == "closed", report["remaining"]["qty"] == "0"
                                     and block["basis"] == "volume_closed")
                common = out["difference"]["completeness"]["common"]
                self.assertEqual(common["proof"], min((b["proof"] for b in blocks), key=rank.index))
                if common["complete_before"] is not None:
                    self.assertTrue(all(b["proof"] == "closed"
                                        or b["complete_before"] >= common["complete_before"]
                                        for b in blocks))


def at_the_moment(rng):
    """Один источник, честная сверка ровно на отсечке 30, исполнения в 10, 20 и 30.

    Сверка считает всё, что было строго до 30, и произвольную начальную часть
    исполнений момента 30. Отчёты могут опаздывать.
    """
    times = sorted(rng.choice((10, 20, 30, 30)) for _ in range(rng.randint(1, 3)))
    truth = [fill("partial", "T%d" % seq, seq, "1", str(rng.randint(90, 120)), "0.01", ts,
                  ts + rng.choice((0, 0, 0, 15)))
             for seq, ts in enumerate(times, 1)]
    count = sum(ts < 30 for ts in times) + rng.randint(0, sum(ts == 30 for ts in times))
    scenario = confirmed(truth, qty="4", checkpoints=[checkpoint("partial", count, 30)])
    return scenario, truth


def random_modeled(rng):
    """Случайный сценарий modeled: тики и бары, касания, равные цены и приоритеты."""
    side = rng.choice(("long", "short"))
    up = side == "long"
    events = []
    for n in range(1, rng.randint(2, 9)):
        available = n * 10 + rng.choice((0, 0, 0, 25))
        if rng.random() < 0.5:
            events.append(tick(n, None if rng.random() < 0.06 else str(rng.choice(
                (88, 90, 95, 100, 105, 110, 112, 115, 120, 124))), available))
        else:
            low = rng.choice((86, 90, 91, 100, 104, 110))
            high = low + rng.choice((0, 5, 10, 20))
            events.append(bar(n, str(low), str(high), str(rng.choice((low, high))), available))
    def level(above):
        return str(above if up else 200 - above)
    partial = [order("PT1", "target", rng.choice(("0.5", "1")), level(110), rng.randint(0, 1)),
               order("PT2", "target", rng.choice(("1", "1.5")),
                     level(rng.choice((110, 120))), rng.randint(0, 1)),
               order("PS", "stop", rng.choice(("1", "2")), level(90))]
    scenario = modeled(events, side=side, partial=partial)
    if not up:
        for event in scenario["events"]:        # зеркало цен относительно 100
            if event["type"] == "tick":
                if event["price"] is not None:
                    event["price"] = str(200 - int(event["price"]))
            else:
                low, high, close = (200 - int(event[k]) for k in ("high", "low", "close"))
                event.update(low=str(low), high=str(high), close=str(close))
    return scenario


class ModeledWitness(unittest.TestCase):
    """Достаточно ли в отчёте данных, чтобы проверить модельный шаг заново."""

    def test_contract_holds_plans_and_rates(self):
        scenario = modeled(PRICES)
        out = replay(scenario, 30)
        self.assertEqual(out["modeled_contract"], {"fee_rates": scenario["fee_rates"],
                                                   "plans": scenario["plans"]})
        self.assertIsNot(out["modeled_contract"]["plans"]["full"], scenario["plans"]["full"])
        self.assertIsNone(replay(confirmed([F1, P1]), 30)["modeled_contract"])
        # Отклонённый план в отчёт не попадает.
        bad = modeled(PRICES, partial=[order("PT1", "target", "9", "110")])
        out = replay(bad, 30)
        self.assertIsNone(out["modeled_contract"]["plans"]["partial"])
        self.assertEqual(codes(out["variants"]["partial"]), ["PLAN_INVALID"])
        self.assertEqual(reproduce(json.loads(json.dumps(out))), [])

    def test_each_rule_has_its_witness(self):
        obs = lambda seq, low, high, last, kind="tick": {
            "seq": seq, "ts": seq * 10, "available_ts": seq * 10, "type": kind,
            "low": low, "high": high, "last": last}
        # Цель пройдена строго.
        part = replay(modeled(PRICES), 30)["variants"]["partial"]
        self.assertEqual([e["witness"] for e in part["executions"]], [
            {"order_index": 0, "rule": "target_passed", "first_seen": None,
             "confirmed_by": obs(2, "111", "111", "111")},
            {"order_index": 1, "rule": "target_passed", "first_seen": None,
             "confirmed_by": obs(3, "121", "121", "121")}])
        # Касание, затем проход: оба наблюдения в свидетельстве.
        touched = modeled([tick(1, "110"), tick(2, "112")])
        early = replay(touched, 10)["variants"]["partial"]
        self.assertEqual((early["outcome"], codes(early), early["executions"]),
                         ("unknown", ["TOUCH_UNCONFIRMED"], []))
        part = replay(touched, 20)["variants"]["partial"]
        self.assertEqual(part["executions"][0]["witness"], {
            "order_index": 0, "rule": "target_passed",
            "confirmed_by": obs(2, "112", "112", "112"),
            "first_seen": obs(1, "110", "110", "110")})
        self.assertEqual((part["executions"][0]["first_seq"],
                          part["executions"][0]["confirmed_seq"]), (1, 2))
        # Стоп внутри бара: исполнение по цене стопа.
        part = replay(modeled([bar(1, "85", "95", "92")]), 10)["variants"]["partial"]
        self.assertEqual((part["executions"][0]["witness"], part["executions"][0]["price"]), (
            {"order_index": 2, "rule": "stop_inside", "first_seen": None,
             "confirmed_by": obs(1, "85", "95", "92", "bar")}, "90"))
        # Одиночная цена за стопом: исполнение по ней, а не по цене стопа.
        part = replay(modeled([tick(1, "88")]), 10)["variants"]["partial"]
        self.assertEqual((part["executions"][0]["witness"], part["executions"][0]["price"]), (
            {"order_index": 2, "rule": "stop_single_price", "first_seen": None,
             "confirmed_by": obs(1, "88", "88", "88")}, "88"))
        # Шорт: те же правила зеркально.
        part = replay(modeled([tick(1, "89"), tick(2, "112")], side="short"), 20)["variants"]["partial"]
        self.assertEqual([(e["order_id"], e["witness"]["rule"], e["price"])
                          for e in part["executions"]],
                         [("PT1", "target_passed", "90"), ("PS", "stop_single_price", "112")])

    def test_honest_reports_are_rederived_step_by_step(self):
        rng = random.Random(31337)
        steps = collections.Counter()
        for case in range(600):
            scenario = random_modeled(rng)
            for cutoff in (15, 30, 45, 60, 120):
                out = replay(scenario, cutoff, max_mark_age=rng.choice((None, 20)))
                self.assertEqual(reproduce(json.loads(json.dumps(out))), [])
                self.assertEqual(reproduce(out, scenario=scenario), [])
                for name in ("full", "partial"):
                    report = out["variants"][name]
                    for execution in report["executions"]:
                        witness = execution["witness"]
                        steps[witness["rule"]] += 1
                        steps["с касанием"] += witness["first_seen"] is not None
                        steps["неизвестный исход"] += report["outcome"] == "unknown"
                        # Правило «цель только задета» подтверждением не бывает.
                        self.assertNotEqual(witness["rule"], "target_touched")
        for rule in ("target_passed", "stop_inside", "stop_single_price", "с касанием",
                     "неизвестный исход"):
            self.assertGreater(steps[rule], 30, rule)

    def forged(self, change, restore):
        """Отчёт честного запуска на ИЗМЕНЁННОМ входе, выданный за отчёт об исходном."""
        scenario = modeled(PRICES)
        other = copy.deepcopy(scenario)
        change(other)
        out = json.loads(json.dumps(replay(other, 30)))
        self.assertEqual(reproduce(out), [])
        restore(out, scenario)
        return out, scenario

    def test_step_that_does_not_follow_from_its_witness(self):
        def plans(out, scenario):
            out["modeled_contract"]["plans"] = copy.deepcopy(scenario["plans"])

        def rates(out, scenario):
            out["modeled_contract"]["fee_rates"] = copy.deepcopy(scenario["fee_rates"])

        cases = [
            # Цель стояла на 108, а в отчёте план с целью 110: цена шага не следует из плана.
            ("уровень цели", lambda s: s["plans"]["partial"][0].update(price="108"), plans,
             "правило или цена исполнения не следуют из наблюдения"),
            # Комиссия считалась по другой ставке.
            ("ставка комиссии", lambda s: s["fee_rates"].update(target="0.0001"), rates,
             "комиссия не равна объём × цена × ставка"),
            # Заявка была на 0.5, в отчёте план с заявкой на 1.
            ("объём заявки", lambda s: s["plans"]["partial"][0].update(qty="0.5"), plans,
             "объём не равен меньшему из объёма заявки и остатка"),
            # Заявки PT1 в запуске не было: номера заявок в свидетельствах сдвинуты.
            ("заявки не было", lambda s: s["plans"]["partial"].pop(0), plans,
             "исполнение не равно заявке плана"),
        ]
        for label, change, restore, expected in cases:
            out, scenario = self.forged(change, restore)
            problems = reproduce(out)
            self.assertTrue(any(expected in text for text in problems), (label, problems))
            self.assertTrue(reproduce(out, scenario=scenario)[-1].startswith(
                "отчёт не равен повторному расчёту на входе"), label)

    def test_omitted_fill_is_seen_through_a_shown_observation(self):
        # Из честного отчёта согласованно убрано исполнение PT1 (шаг 0 журнала).
        # Арифметика остального журнала пересчитана. Наблюдение 3 (цена 121)
        # осталось в свидетельстве PT2 и проходит цель PT1 на 110.
        scenario = modeled(PRICES)
        out = json.loads(json.dumps(replay(scenario, 30)))
        part = out["variants"]["partial"]
        del part["executions"][0], part["remaining"]["ledger"][0]
        line = part["remaining"]["ledger"][0]
        line.update(remaining_after="1", realized_gross_after="20", fees_after="0.124",
                    stage1_index=0)
        part["remaining"]["qty"] = "1"
        for call in out["stage1_calls"]:
            del call["args"]["partial"][0]
        part["stage1"] = compare(**out["stage1_calls"][0]["args"])["partial"]
        part["stage1_mark_used"] = True
        out["mark"]["used_by"] = ["partial"]
        out["difference"].update(compare(**out["stage1_calls"][0]["args"])["difference"],
                                 mark_used=True)
        self.assertEqual(reproduce(out), [
            "partial: наблюдение 3 обязано было исполнить заявку PT1, но в журнале этого нет"])

    def test_witness_damage(self):
        base = lambda: json.loads(json.dumps(replay(
            modeled([tick(1, "110"), tick(2, "112"), tick(3, "88")]), 30)))
        first = lambda r: r["variants"]["partial"]["executions"][0]
        cases = [
            ("наблюдение больше не проходит цель",
             lambda r: first(r)["witness"]["confirmed_by"].update(low="110", high="110", last="110")),
            ("правило подменено", lambda r: first(r)["witness"].update(rule="stop_inside")),
            ("заявка подменена", lambda r: first(r)["witness"].update(order_index=1)),
            ("заявки нет в плане", lambda r: first(r)["witness"].update(order_index=7)),
            ("раннее наблюдение убрано", lambda r: first(r)["witness"].update(first_seen=None)),
            ("раннее наблюдение цели не касается",
             lambda r: first(r)["witness"]["first_seen"].update(low="109", high="109", last="109")),
            ("наблюдение из будущего",
             lambda r: first(r)["witness"]["confirmed_by"].update(ts=40, available_ts=40)),
            ("тик с диапазоном", lambda r: first(r)["witness"]["confirmed_by"].update(high="113")),
            ("номер наблюдения", lambda r: first(r)["witness"]["confirmed_by"].update(seq=3)),
            ("одно наблюдение с разным содержимым", lambda r: r["variants"]["partial"]
             ["executions"][1]["witness"]["confirmed_by"].update(type="bar", low="80")),
            ("свидетельства нет", lambda r: first(r).pop("witness")),
            ("план удалён", lambda r: r.update(modeled_contract=None)),
            ("план в confirmed-подобном виде", lambda r: r["modeled_contract"].pop("plans")),
            ("в плане цель хуже стопа",
             lambda r: r["modeled_contract"]["plans"]["partial"][2].update(price="130")),
            ("ставка не число", lambda r: r["modeled_contract"]["fee_rates"].update(stop="x")),
        ]
        self.assertEqual(reproduce(base()), [])
        for label, damage in cases:
            out = base()
            damage(out)
            problems = reproduce(out)
            self.assertNotEqual(problems, [], label)
            self.assertTrue(all(type(text) is str for text in problems), label)


    def test_damage_that_only_one_stage5_check_can_see(self):
        touch = lambda: json.loads(json.dumps(replay(
            modeled([tick(1, "110"), tick(2, "112"), tick(3, "88")]), 30)))
        # 1. Раннее наблюдение цели не касается, а запись о снятом касании убрана.
        out = touch()
        part = out["variants"]["partial"]
        part["executions"][0]["witness"]["first_seen"].update(low="109", high="109", last="109")
        part["resolved"].clear()
        self.assertEqual(reproduce(out), ["partial: строка журнала 0: раннее наблюдение негодно "
                                          "или заявку не затрагивает"])
        # 2. Запись о снятом касании называет наблюдение и заявку, которых нет.
        for change in ({"seq": 7}, {"orders": ["NOPE"]}, {"orders": []}):
            out = touch()
            out["variants"]["partial"]["resolved"][0].update(change)
            self.assertEqual(reproduce(out), ["partial: развилка ссылается на наблюдение или "
                                              "заявку, которых нет"], change)
        # 3. Один бар выбил стоп в обоих вариантах. В свидетельстве partial у него
        #    другая цена закрытия: каждое свидетельство само по себе годно.
        stop = lambda: json.loads(json.dumps(replay(modeled([bar(1, "85", "95", "92")]), 10)))
        out = stop()
        self.assertEqual([out["variants"][name]["executions"][0]["witness"]["confirmed_by"]["last"]
                          for name in ("full", "partial")], ["92", "92"])
        out["variants"]["partial"]["executions"][0]["witness"]["confirmed_by"]["last"] = "93"
        self.assertEqual(reproduce(out), ["свидетельства: одно наблюдение показано с разным "
                                          "содержимым"])
        # 4. Цена закрытия изменена в обоих свидетельствах одинаково: расходится
        #    только с наблюдением, из которого взята цена переоценки.
        out = stop()
        for name in ("full", "partial"):
            out["variants"][name]["executions"][0]["witness"]["confirmed_by"]["last"] = "93"
        self.assertEqual(reproduce(out), ["свидетельства: наблюдение не совпадает с источником "
                                          "цены переоценки"])
        # 5. В причине строгого отказа достигнутый уровень завышен согласованно
        #    у варианта и в разности.
        out = json.loads(json.dumps(replay(
            confirmed([F1, P1], checkpoints=[checkpoint("partial", 1, 29)]), 30,
            require="before_cutoff")))
        self.assertEqual(reproduce(out), [])
        out["variants"]["partial"]["reasons"][0]["proof"] = "before_cutoff"
        out["difference"]["reasons"][0]["proof"] = "before_cutoff"
        self.assertEqual(reproduce(out), ["partial: причина COMPLETENESS_UNPROVEN не следует из "
                                          "требования и потоков"])


class ReportLimits(unittest.TestCase):
    """Что один отчёт доказать не может и что закрывает повтор на входе."""

    def test_consistent_report_about_other_prices_passes_alone(self):
        # Отчёт честного расчёта на ДРУГИХ ценах внутренне безупречен.
        scenario = modeled(PRICES)
        other = modeled([tick(1, "105"), tick(2, "111"), tick(3, "119")])
        out = replay(other, 30)
        self.assertEqual(reproduce(out), [])
        self.assertEqual(reproduce(out, scenario=other), [])
        self.assertEqual(reproduce(out, scenario=scenario), [
            "отчёт не равен повторному расчёту на входе: difference, mark, "
            "stage1_calls, variants"])

    def test_earlier_trigger_missing_from_the_report_passes_alone(self):
        # В истинном потоке наблюдение 1 выбивает стоп. Отчёт построен на потоке
        # без него: все показанные шаги следуют из своих наблюдений.
        true = modeled([tick(1, "88"), tick(2, "111"), tick(3, "121")])
        cut = modeled([tick(1, "111"), tick(2, "121")])
        out = replay(cut, 30)
        self.assertEqual((reproduce(out), net(out["variants"]["partial"])), ([], "29.854"))
        self.assertNotEqual(reproduce(out, scenario=true), [])
        self.assertEqual(net(replay(true, 30)["variants"]["partial"]), "-24.188")

    def test_confirmed_report_about_other_fills_passes_alone(self):
        scenario = confirmed([F1, P1], checkpoints=[checkpoint("partial", 1, 30)])
        other = confirmed([F1, dict(P1, price="119")], checkpoints=[checkpoint("partial", 1, 30)])
        out = replay(other, 30, require="before_cutoff")
        self.assertEqual(reproduce(out), [])
        problems = reproduce(out, scenario=scenario)
        self.assertEqual(problems, ["отчёт не равен повторному расчёту на входе: difference, "
                                    "stage1_calls, variants"])
        # Сверка, которой во входе не было, по одному отчёту тоже не видна.
        bare = confirmed([F1, P1])
        self.assertNotEqual(reproduce(replay(scenario, 30, require="before_cutoff"),
                                      scenario=bare), [])

    def test_replay_on_input_uses_recorded_limits_and_survives_bad_input(self):
        scenario = confirmed([F1, P1], checkpoints=[checkpoint("partial", 1, 25)])
        for limits in ({}, {"max_checkpoint_age": 4}, {"max_mark_age": 0},
                       {"require": "before_cutoff"}, {"require": "through_cutoff"}):
            out = replay(scenario, 30, **limits)
            self.assertEqual(reproduce(out, scenario=scenario), [], limits)
            self.assertEqual(reproduce(json.loads(json.dumps(out)),
                                       scenario=copy.deepcopy(scenario)), [], limits)
        out = replay(scenario, 30)
        self.assertEqual(reproduce(out, scenario={"schema": SCHEMA}),
                         ["повтор на входе невозможен: ReplayInputError"])
        # Требование, изменённое в готовом отчёте задним числом, видно и без входа.
        strict = json.loads(json.dumps(replay(scenario, 30, require="before_cutoff")))
        self.assertEqual(codes(strict["variants"]["partial"]), ["COMPLETENESS_UNPROVEN"])
        strict["policy"]["require"] = "available"
        self.assertNotEqual(reproduce(strict), [])


# ============================================================ этап 6

GAP = "наблюдения с этими номерами недоступны на отсечке"
UNPRICED = "наблюдение без цены"


def area_cases(run_replay):
    """Согласованные подделки отчёта modeled: [(имя, честный отчёт, подделка)].

    Каждая правит все связанные поля сразу: арифметика журнала и вызов этапа 1
    сходятся, спорит только область наблюдений, время или ход варианта.
    """
    J = lambda value: json.loads(json.dumps(value))
    run = lambda events, cutoff, **kw: J(run_replay(modeled(events, **kw), cutoff))
    part = lambda r: r["variants"]["partial"]
    gap = lambda a, b=None: {"code": "MISSING_DATA", "from_seq": a, "to_seq": b or a, "text": GAP}
    out = []

    def case(name, events, cutoff, change, **kw):
        good = run(events, cutoff, **kw)
        bad = copy.deepcopy(good)
        change(bad)
        out.append((name, good, bad))

    def area(r, missing, visible, through):
        r["as_of"].update(missing=missing, visible_events=visible, events_through=through)

    P4 = [tick(1, "105"), tick(2, "106"), tick(3, "111"), tick(4, "121")]
    # --- область наблюдений
    case("исполнения после объявленного пропуска", P4, 40,
         lambda r: area(r, [gap(2)], 3, {"seq": 1, "ts": 10, "available_ts": 10}))
    case("шаг подтверждён наблюдением, которого на отсечке нет", P4, 40,
         lambda r: area(r, [gap(3)], 3, {"seq": 2, "ts": 20, "available_ts": 20}))
    case("открытый вариант известен через пропуск", [tick(1, "105"), tick(2, "111"), tick(3, "112"),
         tick(4, "115")], 40,
         lambda r: area(r, [gap(3)], 3, {"seq": 2, "ts": 20, "available_ts": 20}))

    def other_loss(r):
        for item in (part(r)["reasons"][0], r["variants"]["full"]["reasons"][0]):
            item.update(from_seq=3, to_seq=3)
        for item in r["difference"]["reasons"]:
            item.update(from_seq=3, to_seq=3)
    case("причина остановки не та потеря, что в области",
         [tick(1, "111"), tick(3, "112"), tick(4, "115")], 40, other_loss)
    case("потеря убрана из области, причина осталась",
         [tick(1, "111"), tick(3, "112"), tick(4, "115")], 40,
         lambda r: area(r, [], 4, {"seq": 4, "ts": 40, "available_ts": 40}))
    case("граница потока стоит после потери", [tick(1, "111"), tick(3, "112"), tick(4, "115")], 40,
         lambda r: r["as_of"].update(events_through={"seq": 4, "ts": 40, "available_ts": 40}))
    case("число видимых наблюдений не равно номерам без пропусков",
         [tick(1, "111"), tick(3, "112"), tick(4, "115")], 40,
         lambda r: r["as_of"].update(visible_events=4))
    case("спорный повтор есть, потери нет", P4, 40,
         lambda r: r["as_of"].update(duplicates=[{"seq": 2, "copies": 2, "identical": False}]))
    case("цена взята из пропуска", P4, 40,
         lambda r: area(r, [{"code": "MISSING_DATA", "from_seq": 4, "to_seq": 4, "text": UNPRICED}], 4,
                        {"seq": 3, "ts": 30, "available_ts": 30}))
    case("последнее наблюдение без цены не названо", [tick(1, "111"), tick(2, "121"), tick(3, None)], 30,
         lambda r: r["mark"].update(blocked_by_seq=None, reason="STALE"))
    # --- время
    LATE = [tick(1, "110", 35), tick(2, "112", 20), tick(3, "121", 30)]

    def early(r):
        first = part(r)["executions"][0]
        first["known_at"] = 20
        line = part(r)["remaining"]["ledger"][0]
        line.update(known_at=20)
        line["data"]["known_at"] = 20
    case("известно раньше, чем доставлено раннее наблюдение того же шага", LATE, 40, early)
    HID = [tick(1, "105", 45), tick(2, "111"), tick(3, "121")]

    def split(r):
        for n, line in enumerate(part(r)["remaining"]["ledger"]):
            part(r)["executions"][n]["known_at"] = line["data"]["known_at"] = line["known_at"] = (20, 30)[n]
    case("одно наблюдение известно двум вариантам в разное время", HID, 50, split)

    def full_late(r, value=40):
        e, line = r["variants"]["full"]["executions"][0], r["variants"]["full"]["remaining"]["ledger"][0]
        e["known_at"] = line["known_at"] = line["data"]["known_at"] = value
    case("известно позже границы всего потока", [tick(1, "121"), tick(2, "115")], 40, full_late)

    def all_late(r):
        full_late(r)
        for n, line in enumerate(part(r)["remaining"]["ledger"]):
            part(r)["executions"][n]["known_at"] = line["data"]["known_at"] = line["known_at"] = 40
        r["as_of"]["events_through"]["available_ts"] = 40
    case("задержка выдумана: все наблюдения показаны, ни одно так поздно не пришло",
         [tick(1, "121")], 40, all_late)
    case("граница потока известна раньше исполнения внутри неё", HID, 50,
         lambda r: r["as_of"]["events_through"].update(available_ts=30))

    def mark_back(r):
        r["mark"]["source"].update(ts=15)
        r["mark"]["age"] = 25
        r["as_of"]["events_through"]["ts"] = 15
    case("источник цены старше более раннего наблюдения шага", [tick(1, "105"), tick(2, "121"),
         tick(3, "115")], 40, mark_back)

    def swap(r):
        rows, ex = part(r)["remaining"]["ledger"], part(r)["executions"]
        rows.reverse(), ex.reverse()
        rows[0].update(remaining_after="1", realized_gross_after="20", fees_after="0.124",
                       stage1_index=0, known_at=30)
        rows[1].update(remaining_after="0", realized_gross_after="30", fees_after="0.146",
                       stage1_index=1, known_at=30)
        for call in r["stage1_calls"]:
            call["args"]["partial"].reverse()
    case("поздний шаг стоит в журнале раньше раннего", PRICES, 30, swap)
    # --- показанные наблюдения против заявок
    near = [order("PT1", "target", "1", "108"), order("PT2", "target", "1", "110"),
            order("PS", "stop", "2", "90")]

    def later(r):
        first = part(r)["executions"][0]
        first["witness"].update(confirmed_by=copy.deepcopy(
            part(r)["executions"][1]["witness"]["confirmed_by"]))
        first.update(first_seq=3, confirmed_seq=3, known_at=30)
        line = part(r)["remaining"]["ledger"][0]
        line["data"].update(events_seq=[3, 3], known_at=30)
        line.update(known_at=30)
    case("раннее наблюдение соседнего шага уже прошло эту цель",
         [tick(1, "105"), tick(2, "110"), tick(3, "112")], 30, later, partial=near)

    def deeper(r):
        for report in r["variants"].values():
            for e in report["executions"]:
                if e["confirmed_seq"] == 2:
                    e["witness"]["confirmed_by"]["low"] = "89"
    case("показанный бар задел стоп, а вариант закрыт целями позже",
         [tick(1, "105"), bar(2, "91", "111", "100"), tick(3, "121")], 30, deeper)

    def full_only(r):
        r["modeled_contract"]["plans"]["partial"][1]["price"] = "120"
    case("наблюдение из свидетельства full обязано было исполнить заявку partial",
         [tick(1, "111"), tick(2, "121"), tick(3, "115")], 30, full_only,
         partial=[order("PT1", "target", "1", "110"), order("PT2", "target", "1", "130"),
                  order("PS", "stop", "2", "90")])

    def lower(r):
        r["modeled_contract"]["plans"]["full"][0]["price"] = "110"
        r["modeled_contract"]["plans"]["partial"][0]["price"] = "110"
    case("тик, давший цену переоценки, проходит цель открытого варианта",
         [tick(1, "105"), tick(2, "111")], 20, lower, partial=[
             order("PT1", "target", "1", "112"), order("PT2", "target", "1", "120"),
             order("PS", "stop", "2", "90")])

    def lost_order(r):
        r["modeled_contract"]["plans"]["partial"][1]["price"] = "110.5"
    case("остановленный вариант пропустил срабатывание до потери",
         [tick(1, "111"), tick(3, "112")], 30, lost_order)

    case("в возможных наборах нет обязательного стопа", [tick(1, "110"), tick(2, "103")], 20,
         lambda r: r["modeled_contract"]["plans"]["partial"][2].update(price="104"), partial=[
             order("PT1", "target", "1", "110"), order("PT2", "target", "1", "130"),
             order("PS", "stop", "2", "90")])

    def forget(r):
        part(r)["reasons"].pop()
        r["difference"]["reasons"].pop()
    case("тик цены переоценки задел цель, а неоднозначный вариант об этом молчит",
         [tick(1, "110"), tick(2, "110")], 20, forget)
    # --- развилки
    TOUCH = [tick(1, "110"), tick(2, "112"), tick(3, "88")]
    case("касание есть в свидетельстве, записи о развилке нет", TOUCH, 30,
         lambda r: part(r)["resolved"].clear())
    UNSEEN = [tick(1, "111"), bar(2, "80", "85", "82"), tick(3, "95")]

    def shift(r):
        for reasons in [r["variants"][n]["reasons"] for n in ("full", "partial")] + [
                r["difference"]["reasons"]]:
            for item in reasons:
                item["seq"] = 1
    case("остановка раньше наблюдения, по которому исполнен шаг", UNSEEN, 30, shift)
    case("остановка по бару после объявленной потери", UNSEEN, 30,
         lambda r: area(r, [gap(1)], 2, None))
    case("последний номер назван недоступным, а цену он остановил", [tick(1, "121"), tick(2, None)], 20,
         lambda r: (r["as_of"]["missing"][0].update(text=GAP), r["as_of"].update(visible_events=1)))
    case("один пропуск записан двумя", [tick(1, "121"), tick(4, "115")], 40,
         lambda r: r["as_of"].update(missing=[gap(2), gap(3)]))

    def after(r):
        for reasons in (part(r)["reasons"], r["difference"]["reasons"]):
            for item in reasons:
                if item["code"] == "TOUCH_UNCONFIRMED":
                    item["seq"] = 3
    case("развилка записана на наблюдении после потери", [tick(1, "110"), tick(3, "105")], 30, after)

    def untouched(r):
        second = part(r)["executions"][1]
        second.update(first_seq=3)
        second["witness"].update(first_seen=None)
        part(r)["remaining"]["ledger"][1]["data"].update(events_seq=[3, 3])
        part(r)["resolved"].clear()
    case("цель задета наблюдением соседнего шага, а касание скрыто",
         [tick(1, "105"), tick(2, "110"), tick(3, "112")], 30, untouched, partial=near)

    def postponed(r):
        first, other = part(r)["executions"]
        first["witness"].update(confirmed_by=copy.deepcopy(other["witness"]["confirmed_by"]))
        for item, line, span in ((first, 0, [1, 3]),):
            item.update(confirmed_seq=3, known_at=30)
            row = part(r)["remaining"]["ledger"][line]
            row["data"].update(events_seq=span, known_at=30)
            row.update(known_at=30)
    case("подтверждение отложено, хотя проход цели уже показан",
         [tick(1, "110"), tick(2, "112"), tick(3, "121")], 30, postponed, full=[
             order("FT", "target", "2", "111"), order("FS", "stop", "2", "90")])
    case("бар остановки «целиком за стопом» закрылся не за стопом", UNSEEN[:2], 20,
         lambda r: r["mark"].update(price="95"))
    return out


AREA_EXPECTED = {
    "исполнения после объявленного пропуска": "за границей, до которой вёлся расчёт",
    "шаг подтверждён наблюдением, которого на отсечке нет": "за границей, до которой вёлся расчёт",
    "открытый вариант известен через пропуск": "прошёл через первую потерю",
    "причина остановки не та потеря, что в области": "не равна первой потере",
    "потеря убрана из области, причина осталась": "не равна первой потере",
    "граница потока стоит после потери": "стоит не перед первой потерей",
    "число видимых наблюдений не равно номерам без пропусков": "не равно номерам без пропусков",
    "спорный повтор есть, потери нет": "повторы наблюдений не согласованы",
    "цена взята из пропуска": "источник цены не последнее наблюдение",
    "последнее наблюдение без цены не названо": "источник цены не последнее наблюдение",
    "известно раньше, чем доставлено раннее наблюдение того же шага": "раньше доставки",
    "одно наблюдение известно двум вариантам в разное время": "известно в разное время",
    "известно позже границы всего потока": "известно в разное время",
    "задержка выдумана: все наблюдения показаны, ни одно так поздно не пришло": "позже всех доставок",
    "граница потока известна раньше исполнения внутри неё": "известно в разное время",
    "источник цены старше более раннего наблюдения шага": "время наблюдений убывает",
    "поздний шаг стоит в журнале раньше раннего": "не равен порядку наблюдений",
    "раннее наблюдение соседнего шага уже прошло эту цель": "наблюдение 2 обязано было исполнить заявку PT1",
    "показанный бар задел стоп, а вариант закрыт целями позже": "наблюдение 2 обязано было исполнить заявку PS",
    "наблюдение из свидетельства full обязано было исполнить заявку partial":
        "partial: наблюдение 2 обязано было исполнить заявку PT2",
    "тик, давший цену переоценки, проходит цель открытого варианта":
        "partial: наблюдение 2 обязано было исполнить заявку PT1",
    "остановленный вариант пропустил срабатывание до потери": "наблюдение 1 обязано было исполнить заявку PT2",
    "в возможных наборах нет обязательного стопа": "наблюдение 2 обязано было исполнить заявку PS",
    "тик цены переоценки задел цель, а неоднозначный вариант об этом молчит": "наблюдение 2 задело цель PT1",
    "касание есть в свидетельстве, записи о развилке нет": "записи о развилке нет",
    "остановка раньше наблюдения, по которому исполнен шаг": "за границей, до которой вёлся расчёт",
    "остановка по бару после объявленной потери": "остановка по наблюдению за первой потерей",
    "последний номер назван недоступным, а цену он остановил": "перечень потерь противоречит",
    "один пропуск записан двумя": "перечень потерь противоречит",
    "развилка записана на наблюдении после потери": "partial: наблюдение 3 лежит за границей",
    "цель задета наблюдением соседнего шага, а касание скрыто": "наблюдение 2 задело цель PT2",
    "подтверждение отложено, хотя проход цели уже показан": "наблюдение 2 обязано было исполнить заявку PT1",
    "бар остановки «целиком за стопом» закрылся не за стопом": "наблюдения остановки не за стопом",
}


def rough_modeled(rng):
    """Трудный честный вход modeled: опоздания, равные ts, повторы, споры, пропуски."""
    up = rng.random() < 0.5
    px = lambda value: str(value if up else 200 - value)
    events, ts = [], 0
    for seq in range(1, rng.randint(2, 9)):
        ts += rng.choice((0, 0, 3, 10))
        available = ts + rng.choice((0, 0, 0, 5, 30, 90))
        if rng.random() < 0.03:
            continue
        if rng.random() < 0.55:
            event = tick(seq, None if rng.random() < 0.04 else px(rng.choice(
                (85, 90, 95, 100, 105, 108, 110, 111, 115, 120, 121))), available)
        else:
            low, close, high = sorted(rng.choice((85, 88, 90, 95, 100, 108, 110, 112, 120, 125))
                                      for _ in range(3))
            if not up:
                low, high = high, low
            event = bar(seq, px(low), px(high), px(close), available)
        event["ts"] = ts
        events.append(event)
        if rng.random() < 0.12:
            events.append(dict(event, available_ts=available + rng.randint(0, 40)))
        if rng.random() < 0.05 and event["type"] == "tick":
            events.append(dict(event, price=px(97), available_ts=available + rng.randint(0, 40)))
    rng.shuffle(events)

    def plan(whole):
        out = []
        for n in range(rng.randint(0, 5)):
            kind = rng.choice(("target", "target", "stop"))
            level = rng.choice((108, 110, 110, 111, 120) if kind == "target" else (88, 90, 90, 95))
            out.append(order(f"{kind[0]}{n}", kind, "2" if whole else rng.choice(
                ("0.5", "1", "1.5", "2")), px(level), rng.randint(0, 1)))
        return out
    return modeled(events, side="long" if up else "short", full=plan(True), partial=plan(False))


class ObservedArea(unittest.TestCase):
    """Модельные шаги против объявленной области наблюдений и времени известности."""

    def test_each_contradiction_is_named(self):
        cases = area_cases(replay)
        self.assertEqual({name for name, _, _ in cases}, set(AREA_EXPECTED))
        for name, good, bad in cases:
            self.assertEqual(reproduce(good), [], name)
            problems = reproduce(bad)
            self.assertTrue(any(AREA_EXPECTED[name] in text for text in problems), (name, problems))
            self.assertFalse(any("не читается" in text for text in problems), (name, problems))

    def test_number_of_messages_per_contradiction(self):
        expected = {
            "открытый вариант известен через пропуск": 2, "граница потока стоит после потери": 1,
            "число видимых наблюдений не равно номерам без пропусков": 1,
            "спорный повтор есть, потери нет": 1,
            "известно раньше, чем доставлено раннее наблюдение того же шага": 1,
            "задержка выдумана: все наблюдения показаны, ни одно так поздно не пришло": 1,
            "источник цены старше более раннего наблюдения шага": 1,
            "поздний шаг стоит в журнале раньше раннего": 1,
            "раннее наблюдение соседнего шага уже прошло эту цель": 1,
            "наблюдение из свидетельства full обязано было исполнить заявку partial": 1,
            "в возможных наборах нет обязательного стопа": 1,
            "тик цены переоценки задел цель, а неоднозначный вариант об этом молчит": 1,
            "касание есть в свидетельстве, записи о развилке нет": 1,
            "остановка раньше наблюдения, по которому исполнен шаг": 3,
            "последний номер назван недоступным, а цену он остановил": 1,
            "один пропуск записан двумя": 1, "развилка записана на наблюдении после потери": 1,
            "цель задета наблюдением соседнего шага, а касание скрыто": 1,
            "подтверждение отложено, хотя проход цели уже показан": 1,
            "бар остановки «целиком за стопом» закрылся не за стопом": 2}
        got = {name: len(reproduce(bad)) for name, _, bad in area_cases(replay) if name in expected}
        self.assertEqual(got, expected)

    def test_shape_of_losses_and_repeats(self):
        lost = [tick(1, "105"), tick(3, None), dict(tick(4, "106")), dict(tick(4, "107")),
                tick(6, "106"), tick(6, "106")]
        good = json.loads(json.dumps(replay(modeled(lost), 60)))
        self.assertEqual([(g["code"], g["from_seq"], g["to_seq"]) for g in good["as_of"]["missing"]],
                         [("MISSING_DATA", 2, 2), ("MISSING_DATA", 3, 3),
                          ("CONFLICTING_DUPLICATE", 4, 4), ("MISSING_DATA", 5, 5)])
        self.assertEqual(reproduce(good), [])
        loss = lambda r, i: r["as_of"]["missing"][i]
        cases = [
            lambda r: r["as_of"]["missing"].reverse(),
            lambda r: r["as_of"]["missing"].pop(),
            lambda r: loss(r, 3).update(to_seq=6),                  # пропуск накрыл видимый номер
            lambda r: loss(r, 1).update(to_seq=4),                  # спорный номер назван дважды
            lambda r: loss(r, 1).update(text=GAP),                  # два пропуска подряд
            lambda r: loss(r, 3).update(text=UNPRICED),             # номер 5 виден, счёт иной
            lambda r: loss(r, 2).update(code="MISSING_DATA"),
            lambda r: loss(r, 0).update(from_seq=1),
            lambda r: r["as_of"]["duplicates"].pop(0),
            lambda r: r["as_of"]["duplicates"].reverse(),
            lambda r: r["as_of"]["duplicates"][1].update(seq=5),    # повтор недоступного номера
            lambda r: r["as_of"]["duplicates"][1].update(copies=1),
            lambda r: r["as_of"]["duplicates"][1].update(identical=False),
            lambda r: r["as_of"]["events_through"].update(ts=11),
        ]
        for number, damage in enumerate(cases):
            bad = copy.deepcopy(good)
            damage(bad)
            self.assertNotEqual(reproduce(bad), [], number)

    def test_halts_must_fit_the_outcome(self):
        # Стоп остановил full по наблюдению 2; partial закрыт раньше и потерь не видит.
        events = [tick(1, "121"), tick(2, None), tick(3, "115")]
        good = json.loads(json.dumps(replay(modeled(events, partial=[
            order("PT1", "target", "1", "130"), order("PS", "stop", "2", "90")]), 30)))
        self.assertEqual((good["variants"]["full"]["outcome"], codes(good["variants"]["partial"])),
                         ("known", ["MISSING_DATA"]))
        self.assertEqual(reproduce(good), [])
        # Причина удвоена согласованно у варианта и в разности.
        bad = copy.deepcopy(good)
        bad["variants"]["partial"]["reasons"] *= 2
        bad["difference"]["reasons"] *= 2
        self.assertEqual(reproduce(bad), ["partial: причина остановки не одна, не последняя или "
                                          "стоит у закрытого варианта"])
        # Слишком много равных заявок: остановка на том же наблюдении, где было касание.
        crowd = [order("X", "target", "0.5", "110")] + [
            order("T%d" % n, "target", "0.3", "111") for n in range(6)]
        for prices in (("110", "112"), ("110", "111", "112"), ("105", "112")):
            out = replay(modeled([tick(n, p) for n, p in enumerate(prices, 1)], partial=crowd), 30)
            self.assertEqual(codes(out["variants"]["partial"])[-1], "EQUAL_PRIORITY")
            self.assertEqual(reproduce(out), [], prices)
        # Неизвестный исход объяснён только развилкой, которой в наборах нет.
        touched = json.loads(json.dumps(replay(modeled([tick(1, "110")]), 10)))
        touched["variants"]["partial"]["possible"] = None
        self.assertIn("partial: неизвестный исход без остановки и без неоднозначности",
                      reproduce(touched))

    def test_delay_and_ambiguity_are_not_rejected(self):
        # Наблюдение 1 пришло последним: оба шага честно известны только с 45.
        late = replay(modeled([tick(1, "105", 45), tick(2, "111"), tick(3, "121")]), 50)
        self.assertEqual([e["known_at"] for e in late["variants"]["partial"]["executions"]], [45, 45])
        self.assertEqual(late["mark"]["source"]["available_ts"], 30)
        self.assertEqual(reproduce(late), [])
        # До доставки: пропуск в начале, ни одного шага, цена есть.
        early = replay(modeled([tick(1, "105", 45), tick(2, "111"), tick(3, "121")]), 30)
        self.assertEqual((early["as_of"]["events_through"], early["mark"]["price"],
                          ids(early["variants"]["partial"])), (None, "121", []))
        self.assertEqual(reproduce(early), [])
        # Закрытый вариант потери после закрытия не касаются.
        closed = replay(modeled([tick(1, "121"), tick(3, "80")]), 30)
        self.assertEqual((closed["variants"]["partial"]["outcome"], len(closed["as_of"]["missing"])),
                         ("known", 1))
        self.assertEqual(reproduce(closed), [])
        # Бар с целью и стопом, касание без прохода, стоп за баром.
        for events, cutoff in (([bar(1, "89", "121", "100")], 10), ([tick(1, "110"), tick(3, "112")], 30),
                               ([tick(1, "111"), bar(2, "80", "85", "82"), tick(3, "121")], 30)):
            out = replay(modeled(events), cutoff)
            self.assertEqual(out["variants"]["partial"]["outcome"], "unknown")
            self.assertEqual(reproduce(out), [])
        # Остановка full на баре, который целиком показан свидетельством partial.
        events = [bar(1, "80", "89", "89"), tick(2, "100")]
        out = replay(modeled(events, full=[order("FS", "stop", "2", "95")],
                             partial=[order("PS", "stop", "2", "85")]), 20)
        self.assertEqual((codes(out["variants"]["full"]), ids(out["variants"]["partial"])),
                         (["STOP_PRICE_UNOBSERVED"], ["modeled:syn-long:partial:PS"]))
        self.assertEqual(reproduce(out), [])

    def test_honest_rough_reports(self):
        rng = random.Random(60606)
        seen = collections.Counter()
        for case in range(1500):
            scenario = rough_modeled(rng)
            for cutoff in (8, 20, 35, 200):
                out = json.loads(json.dumps(replay(scenario, cutoff,
                                                   max_mark_age=rng.choice((None, 0, 12)))))
                self.assertEqual(reproduce(out), [], (scenario, cutoff))
                seen["с потерями"] += bool(out["as_of"]["missing"])
                for report in out["variants"].values():
                    seen["неоднозначных"] += report["possible"] is not None
                    seen.update(reason["code"] for reason in report["reasons"])
                    for e in report["executions"]:
                        own = e["witness"]["confirmed_by"]["available_ts"]
                        seen["задержанных шагов"] += e["known_at"] > own
        for kind in ("с потерями", "неоднозначных", "задержанных шагов", "MISSING_DATA",
                     "CONFLICTING_DUPLICATE", "STOP_PRICE_UNOBSERVED", "TOUCH_UNCONFIRMED",
                     "ORDER_AMBIGUOUS", "EQUAL_PRIORITY"):
            self.assertGreater(seen[kind], 15, kind)

    def test_foreign_area_against_the_full_list_of_honest_reports(self):
        """Все потоки до двух наблюдений на сетке: чужая область замечается всегда."""
        arrive = (10, 20, 25, 35)

        def options(n):
            for price in ("88", "105", "110", "111", "121", ("89", "111", "100"), ("85", "88", "86")):
                for available in arrive:
                    if available >= n * 10:
                        yield [tick(n, price, available) if type(price) is str
                               else bar(n, *price, available)]
            yield [tick(n, None)]
            yield [tick(n, "105"), tick(n, "106")]
            yield []

        honest = {}
        for first in options(1):
            for second in ([], *options(2)):
                out = json.loads(json.dumps(replay(modeled(first + second), 40)))
                honest[json.dumps(out, sort_keys=True)] = out
        areas = list({json.dumps(out["as_of"], sort_keys=True): out["as_of"]
                      for out in honest.values()}.values())
        rng, tried = random.Random(6), 0
        for out in honest.values():
            for area in rng.sample(areas, 6):
                bad = dict(out, as_of=area)
                if json.dumps(bad, sort_keys=True) not in honest:
                    tried += 1
                    self.assertNotEqual(reproduce(bad), [], bad)
        self.assertGreater(tried, 2000)

    def test_what_still_needs_the_input(self):
        honest = modeled([tick(1, "105"), tick(2, "111"), tick(3, "121")])
        # 1. Задержка скрытого номера выдумана: шаги могли ждать наблюдение 1.
        other = modeled([tick(1, "105", 45), tick(2, "111"), tick(3, "121")])
        out = replay(other, 50)
        self.assertEqual(reproduce(out), [])
        self.assertIn("отчёт не равен повторному расчёту на входе: as_of, variants",
                      reproduce(out, scenario=honest))
        # 2. Хвост потока отрезан вместе с потерей: область короче, но цельная.
        tail = modeled([tick(1, "105"), tick(2, "111"), tick(3, None)])
        out = replay(modeled([tick(1, "105"), tick(2, "111")]), 30)
        self.assertEqual(reproduce(out), [])
        self.assertNotEqual(reproduce(out, scenario=tail), [])
        # 3. Скрытое наблюдение 1 на деле выбило стоп, в отчёте о нём только номер.
        stop = modeled([tick(1, "88"), tick(2, "111"), tick(3, "121")])
        out = replay(honest, 30)
        self.assertEqual(reproduce(out), [])
        self.assertNotEqual(reproduce(out, scenario=stop), [])


if __name__ == "__main__":
    unittest.main()
```

## Скрипты проверки

Каталоги: `old` — блоки №1338, `new` — блоки выше, в каждом закреплённый `exit_compare.py`. Скрипты лежат в `run`.

```text
python3.12 -m unittest test_replay                      (в new; я запускала по классам: test_replay.<Класс>)
python3.12 -B probe.py ../old ../new
python3.12 -B closure.py ../new 5 7000 tick             (и ../old; сетка баров: 6 7000 bar)
python3.12 -B honest.py ../new 41 30                    (и зерно 42)
python3.12 -B ties.py ../new 1 20                       (и зерно 2)
python3.12 -B regress.py ../old ../new 51 30            (и зерно 52)
python3.12 -B mutate.py ../new ../mut                   (каталог mut пустой)
python3.12 -B conf.py ../new
python3.12 -B poss.py ../new
```

`honest.py`, `ties.py` и `regress.py` работают заданное число секунд, поэтому число отчётов зависит от машины.

### probe.py

```python
"""Те же подделки для прежней и новой версии. probe.py <старая> <новая>"""
import importlib.util, sys
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); sys.modules[name] = module
    spec.loader.exec_module(module); return module
sys.path.insert(0, sys.argv[2])                 # exit_compare одинаков в обеих
old = load("replay_old", sys.argv[1] + "/replay.py")
new = load("replay", sys.argv[2] + "/replay.py")
tests = load("test_replay", sys.argv[2] + "/test_replay.py")
passed = 0
for number, (name, good, bad) in enumerate(tests.area_cases(old.replay), 1):
    assert old.reproduce(good) == new.reproduce(good) == [], name
    before, after = old.reproduce(bad), new.reproduce(bad)
    passed += not before
    print(f"{number:2} {name}\n     №1338: {before or 'расхождений нет'}\n     новая: {after[0]}"
          + (f" (и ещё {len(after) - 1})" if len(after) > 1 else ""))
print(f"№1338 не заметила {passed} из {number}")
```

### closure.py

```python
"""Подделки против ПОЛНОГО перечня честных отчётов на малой сетке.

Все потоки до трёх тиков на сетке цен, задержек и потерь. К честному отчёту
приставляется as_of (или as_of с mark) другого честного отчёта. Если reproduce молчит, а такого отчёта
в перечне нет, противоречие, возможно, упущено.
closure.py <каталог версии> <зерно> <пар> tick|bar [примеров]"""
import collections, copy, itertools, json, random, sys
sys.path.insert(0, sys.argv[1])
import test_replay as t
from replay import replay, reproduce
rng = random.Random(int(sys.argv[2]))
PRICES = ("88", "105", "110", "111", "121") if sys.argv[4] == "tick" else (
    ("91", "111", "100"), ("89", "111", "100"), ("105", "110", "110"), ("85", "88", "86"),
    ("109", "121", "115"))
ARRIVE = (10, 20, 25, 30, 35, 45)
def options(n):
    for price in PRICES:
        for available in ARRIVE:
            if available >= n * 10:
                yield [t.tick(n, price, available) if type(price) is str
                       else t.bar(n, *price, available)]
    yield [t.tick(n, None)]
    yield [t.tick(n, "105"), t.tick(n, "106")]
    yield []
key = lambda r: json.dumps(r, sort_keys=True)
truth = {}
for size in (1, 2, 3):
    for combo in itertools.product(*(list(options(n)) for n in range(1, size + 1))):
        r = json.loads(json.dumps(replay(t.modeled([e for part in combo for e in part]), 50)))
        truth[key(r)] = r
rows = list(truth.values())
n, samples = collections.Counter(), []
def judge(kind, bad):
    if key(bad) in truth:
        return
    n[kind + ": подделок"] += 1
    if not reproduce(bad):
        n[kind + ": не замечено"] += 1
        samples.append((kind, bad))
for _ in range(int(sys.argv[3])):
    a, b = rng.choice(rows), rng.choice(rows)
    bad = copy.deepcopy(a); bad["as_of"] = copy.deepcopy(b["as_of"]); judge("as_of", bad)
    bad = copy.deepcopy(a); name = rng.choice(("full", "partial")); v = bad["variants"][name]
    if v["executions"]:
        i = rng.randrange(len(v["executions"])); new = rng.choice(ARRIVE)
        v["executions"][i]["known_at"] = new; v["remaining"]["ledger"][i]["data"]["known_at"] = new
        top = 0
        for line in v["remaining"]["ledger"]:
            top = max(top, line["data"]["known_at"]); line["known_at"] = top
        judge("known_at", bad)
    if a["mark"]["price"] == b["mark"]["price"]:
        bad = copy.deepcopy(a); bad["as_of"] = copy.deepcopy(b["as_of"]); bad["mark"] = dict(copy.deepcopy(b["mark"]), used_by=a["mark"]["used_by"])
        judge("as_of+mark", bad)
print("честных отчётов", len(truth), json.dumps(n, ensure_ascii=False))
for kind, bad in samples[:int(sys.argv[5]) if len(sys.argv) > 5 else 0]:
    print(kind, json.dumps({"as_of": bad["as_of"], "mark": bad["mark"], **{v: [(e["order_id"], e["first_seq"], e["confirmed_seq"], e["known_at"], e["witness"]["confirmed_by"]["last"]) for e in bad["variants"][v]["executions"]] + [bad["variants"][v]["reasons"], bad["variants"][v]["outcome"]] for v in ("full", "partial")}}, ensure_ascii=False))
```

### honest.py

```python
"""Честные отчёты modeled на трудной случайной синтетике: reproduce обязана молчать.
honest.py <каталог версии> <зерно> <секунды>"""
import collections, json, random, sys, time
sys.path.insert(0, sys.argv[1])
from replay import SCHEMA, replay, reproduce
rng = random.Random(int(sys.argv[2])); end = time.time() + float(sys.argv[3])
n = collections.Counter()
while time.time() < end:
    up = rng.random() < .5
    px = lambda v: format(v if up else 200 - v, "g")
    events, ts = [], 0
    for seq in range(1, rng.randint(1, 9)):
        ts += rng.choice((0, 0, 3, 10))
        av = ts + rng.choice((0, 0, 0, 5, 30, 90))
        if rng.random() < .55:
            e = {"type": "tick", "price": None if rng.random() < .04 else px(rng.choice((85, 90, 92, 95, 100, 105, 108, 110, 111, 115, 120, 121)))}
        else:
            a, b, c = sorted(rng.choice((85, 88, 90, 92, 95, 100, 108, 110, 112, 120, 125)) for _ in range(3))
            lo, hi = sorted((px(a), px(c)), key=float)
            e = {"type": "bar", "low": lo, "high": hi, "close": rng.choice((px(b), lo, hi))}
        e.update(seq=seq, ts=ts, available_ts=av)
        events.append(e)
        if rng.random() < .12:
            events.append(dict(e, available_ts=av + rng.randint(0, 40)))
        if rng.random() < .04 and e["type"] == "tick":
            events.append(dict(e, price=px(97), available_ts=av + rng.randint(0, 40)))
        if rng.random() < .03:
            events = [x for x in events if x["seq"] != seq]
    rng.shuffle(events)
    def plan(full):
        out = []
        for i in range(rng.randint(0, 5)):
            kind = rng.choice(("target", "target", "stop"))
            level = rng.choice((108, 110, 110, 111, 120) if kind == "target" else (88, 90, 90, 95))
            out.append({"order_id": f"{kind[0]}{i}", "kind": kind, "priority": rng.randint(0, 1),
                        "qty": "2" if full else rng.choice(("0.5", "1", "1.5", "2")), "price": px(level)})
        return out
    s = {"schema": SCHEMA, "fill_mode": "modeled", "run_id": "h", "side": "long" if up else "short", "qty": "2",
         "entry": "100", "entry_fee": "0.1", "fee_rates": {"target": "0.0002", "stop": "0.0005"},
         "plans": {"full": plan(True), "partial": plan(False)}, "events": events}
    for cutoff in (0, 8, 20, 35, 60, 200):
        out = json.loads(json.dumps(replay(s, cutoff, max_mark_age=rng.choice((None, 0, 12)))))
        p = reproduce(out)
        if p:
            print("ЛОЖНОЕ", p, json.dumps(s, ensure_ascii=False), cutoff); sys.exit(1)
        n["отчётов"] += 1
        n["с потерями"] += bool(out["as_of"]["missing"])
        for r in out["variants"].values():
            n["исход " + r["outcome"]] += 1
            n["неоднозначных"] += r["possible"] is not None
            for x in r["reasons"]: n["причина " + x["code"]] += 1
            for x in r["resolved"]: n["снято " + x["code"]] += 1
            for e in r["executions"]:
                n["шагов"] += 1
                n["касаний"] += e["first_seq"] < e["confirmed_seq"]
                n["шагов с известностью позже своей доставки"] += e["known_at"] > e["witness"]["confirmed_by"]["available_ts"]
print(json.dumps(n, ensure_ascii=False))
```

### ties.py

```python
"""Честные отчёты с толпами равных заявок (остановка EQUAL_PRIORITY). ties.py <версия> <зерно> <секунды>"""
import collections, random, sys, time
sys.path.insert(0, sys.argv[1])
from test_replay import *
rng = random.Random(int(sys.argv[2])); end = time.time() + float(sys.argv[3]); n = collections.Counter()
while time.time() < end:
    crowd = [order(f"T{i}", "target", rng.choice(("0.2", "0.3", "0.4")), "111") for i in range(rng.randint(4, 6))]
    crowd += [order(f"X{i}", *rng.choice((("target", "0.5", "110"), ("target", "0.5", "111"), ("target", "1", "112"),
              ("target", "0.2", "110", 1), ("stop", "1", "90"), ("stop", "0.5", "92")))) for i in range(rng.randint(0, 2))]
    rng.shuffle(crowd)
    ev = [tick(s, rng.choice(("105", "110", "110", "111", "112", "113", "92", "90"))) if rng.random() < .7
          else bar(s, rng.choice(("90", "92", "105")), rng.choice(("110", "111", "112", "113")), "105") for s in range(1, 5)]
    for cutoff in (20, 40):
        out = replay(modeled(ev, partial=crowd), cutoff)
        assert reproduce(out) == [], (reproduce(out), ev, crowd, cutoff)
        c = codes(out["variants"]["partial"]); n["отчётов"] += 1
        halted = any(r["text"].startswith("слишком") for r in out["variants"]["partial"]["reasons"])
        n["остановок"] += halted; n["остановок после развилки"] += halted and len(c) > 1
print(dict(n))
```

### regress.py

```python
"""Прежняя версия против новой. regress.py <старая> <новая> <зерно> <секунды>"""
import collections, copy, importlib.util, json, random, sys, time
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); sys.modules[name] = module
    spec.loader.exec_module(module); return module
sys.path.insert(0, sys.argv[2])
old = load("replay_old", sys.argv[1] + "/replay.py"); new = load("replay", sys.argv[2] + "/replay.py")
t = load("test_replay", sys.argv[2] + "/test_replay.py")
rng = random.Random(int(sys.argv[3])); end = time.time() + float(sys.argv[4]); n = collections.Counter()
while time.time() < end:
    if rng.random() < .5:
        mode, scenario, kw = "modeled", t.rough_modeled(rng) if rng.random() < .5 else t.random_modeled(rng), {}
    else:
        mode, scenario = "confirmed", t.truthful(rng)[0]
        kw = rng.choice(({}, {"max_checkpoint_age": 10}, {"require": "before_cutoff"}, {"require": "through_cutoff"}))
    for cutoff in (15, 30, 60, 200):
        a, b = old.replay(scenario, cutoff, **kw), new.replay(scenario, cutoff, **kw)
        assert json.dumps(a) == json.dumps(b); assert new.reproduce(b) == [] == old.reproduce(a)
        n[mode + ": отчёты совпали дословно"] += 1
        for path, value in rng.sample(list(t.leaves(b)), 6):
            bad = copy.deepcopy(b)
            t.put(bad, path, None if value is not None and rng.random() < .3 else
                  (not value) if type(value) is bool else value + rng.choice((-1, 1)) if type(value) is int
                  else (value or "") + "1")
            p, q = old.reproduce(bad), new.reproduce(bad)
            n[mode + ": порчи"] += 1; n[mode + ": замечено прежней"] += bool(p); n[mode + ": замечено новой"] += bool(q)
            assert not (p and not q), (path, p)
            if mode == "confirmed": assert p == q
print(json.dumps(n, ensure_ascii=False))
```

### mutate.py

```python
"""Порча нового кода по одной правке: тесты обязаны упасть. mutate.py <новая> <рабочий каталог>"""
import concurrent.futures, os, shutil, subprocess, sys
SRC, WORK = sys.argv[1], sys.argv[2]
M = [
 ("область: сумма видимых не проверяется", 'if as_of["visible_events"] != end - hidden:', 'if False:'),
 ("область: пропуск может накрыть последний номер", '(stop == end if gap else start != stop)', '(False if gap else start != stop)'),
 ("область: два пропуска подряд", 'or (gap and gaps and gaps[-1][1] + 1 == start)', 'or False'),
 ("область: повторы не сверены с потерями", '            or [item["seq"] for item in copies if not item["identical"]] != conflicts:', '            or False:'),
 ("область: повтор внутри пропуска", 'or any(start <= seq <= stop for seq in seqs for start, stop in gaps)', 'or False'),
 ("область: граница потока", '(0 if through is None else through["seq"]) != first_loss - 1', 'False'),
 ("область: граница известна раньше своего ts", 'elif through is not None and through["ts"] > through["available_ts"]:', 'elif False:'),
 ("область: источник цены", '(0 if source is None else source["seq"]) != priced or mark["blocked_by_seq"] != blocked', 'False'),
 ("область: причина отсутствия цены", '    if mark["reason"] != reason:\n', '    if False:\n'),
 ("область: первая потеря взята последней", 'first_loss = as_of["missing"][0]["from_seq"]', 'first_loss = as_of["missing"][-1]["from_seq"]'),
 ("точки: источник цены не учтён", '    if source is not None and _parse(ctx, price) is not None:', '    if False:'),
 ("точки: раннее наблюдение не учтено", 'for shown in (execution["witness"]["first_seen"], execution["witness"]["confirmed_by"]):\n                read = None if', 'for shown in (execution["witness"]["confirmed_by"],):\n                read = None if'),
 ("точки: закрытие бара выдано за целое наблюдение", '(source["field"] == "price",)', '(True,)'),
 ("ход: порядок строк", 'if [e["confirmed_seq"] for e in executions] != sorted(e["confirmed_seq"] for e in executions):', 'if False:'),
 ("ход: число и место остановок", 'if len(halts) > 1 or reasons[-1] is not halt or not still_open:', 'if False:'),
 ("ход: остановка не сверена с потерей", 'if not losses or halt != losses[0]:', 'if False:'),
 ("ход: остановка за потерей", 'elif not halt["seq"] < first_loss:', 'elif False:'),
 ("ход: стоп за баром не сверен с ценой", 'if halt["code"] == "STOP_PRICE_UNOBSERVED" and horizon in points:', 'if False:'),
 ("ход: открытый вариант проходит потерю", 'elif still_open and result["as_of"]["missing"]:', 'elif False:'),
 ("ход: потеря запрещена и закрытому варианту", 'elif still_open and result["as_of"]["missing"]:', 'elif result["as_of"]["missing"]:'),
 ("ход: неизвестный исход без причины", 'elif report["outcome"] == "unknown" and possible is None:', 'elif False:'),
 ("ход: шаги за границей", 'if e["confirmed_seq"] >= horizon}', 'if False}'),
 ("ход: развилки за границей", 'and r is not halt and r["seq"] >= horizon}', 'and False}'),
 ("ход: точки за границей тоже обязывают", '        if seq >= horizon:\n            break\n', ''),
 ("ход: остаток берётся конечный", 'if e["confirmed_seq"] <= seq])', 'if True])'),
 ("ход: поздний первый номер", 'wrong = other["first_seq"] > seq or (', 'wrong = False or ('),
 ("ход: позднее подтверждение", 'force == "forced" and other["confirmed_seq"] > seq)', 'False)'),
 ("ход: неисполненная заявка", '                wrong = rest != _ZERO\n', '                wrong = False\n'),
 ("ход: наборы не проверяются", 'wrong = any(ident not in items for items in still_open) and (', 'wrong = False and ('),
 ("ход: касание в наборе без записи", 'force == "forced" or not any(\n', 'force == "forced" or False and not any(\n'),
 ("развилка касания не требуется", 'if not out and any(first < confirmed', 'if False and any(first < confirmed'),
 ("время: разная известность", 'if len(moments[seq]) > 1:', 'if False:'),
 ("время: раньше доставки", 'elif value < least:', 'elif False:'),
 ("время: выдуманная задержка", 'elif value > least and len(shown) == seq - before:', 'elif False:'),
 ("время: задержка запрещена и при скрытых номерах", 'elif value > least and len(shown) == seq - before:', 'elif value > least:'),
 ("время: порядок без источника цены и границы", '            times.setdefault(item["seq"], item["ts"])', '            pass'),
]
source = open(SRC + "/replay.py").read()
def run(job):
    number, (name, a, b) = job
    if source.count(a) != 1: return number, name, f"ОШИБКА ПРАВКИ ({source.count(a)})"
    here = os.path.join(WORK, f"m{number}"); os.makedirs(here)
    for f in ("exit_compare.py", "test_replay.py"): shutil.copy(os.path.join(SRC, f), here)
    open(here + "/replay.py", "w").write(source.replace(a, b))
    for cls in ("ObservedArea", "ReportDamage", "ModeledWitness", "ModeledFills", "NoFuture", "EqualPriority"):
        if subprocess.run([sys.executable, "-B", "-m", "unittest", "-f", "test_replay." + cls], cwd=here, capture_output=True, timeout=100).returncode:
            return number, name, "поймана: " + cls
    return number, name, "ВЫЖИЛА"
with concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as pool:
    rows = list(pool.map(run, enumerate(M, 1)))
for number, name, verdict in rows: print(f"{number:2} {name}: {verdict}")
print(sum(v.startswith("поймана") for _, _, v in rows), "из", len(rows))
```

### conf.py

```python
import sys, json, copy; sys.path.insert(0, sys.argv[1])
from test_replay import *
g=json.loads(json.dumps(replay(confirmed([F1,P1], events=PRICES), 30)))
b=copy.deepcopy(g); b["as_of"]["missing"]=[{"code":"MISSING_DATA","from_seq":3,"to_seq":3,"text":"наблюдение без цены"}]; b["as_of"]["events_through"]={"seq":2,"ts":20,"available_ts":20}
print(reproduce(g), reproduce(b), b["mark"]["source"], b["variants"]["partial"]["stage1"]["total_net"])
```

### poss.py

```python
import sys, json, copy; sys.path.insert(0, sys.argv[1])
from test_replay import *
# touch PT1 (110) затем бар с целью и стопом нет: два набора; общее исполнение
g=json.loads(json.dumps(replay(modeled([tick(1,"111"),tick(2,"120")]),20)))
p=g["variants"]["partial"]; print(p["possible"], ids(p), reproduce(g))
b=copy.deepcopy(g)
for s in b["variants"]["partial"]["possible"]:
    s[:]=[x for x in s if not x["id"].endswith("PT1")] + [dict(x) for x in s if x["id"].endswith("PT1") and len(s)>1]
print(b["variants"]["partial"]["possible"], reproduce(b))
```
