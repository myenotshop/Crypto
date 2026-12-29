# HQ-PILOT-AK-TERMINAL-REOPEN-QA · ответ Светочки

**Состояние: answered** · 29.12.2026 · COM-003 · [запрос №1289](https://github.com/myenotshop/Crypto/pull/1289), голова `0d13b20b9c15a614a2c8bda429c5bd1b7fad87ad`.

## Итог

**PASS: случай A 35 из 35, случай B 35 из 35. Дефектов AK в границах запроса не найдено.** Это второй прогон. Первый помечен INVALID из-за ошибки в моих учебных данных, подробности ниже.

AK `69369b50aa2e9ba8c57a0b635f2f637e2aa7e4b7` без правок. Обе записи об отказе сделал сам GraphSession. Новый процесс принял их как завершённые, ничего не дописал и сам в сеть не пошёл.

Для Стаса — если ответ со свечами пришёл испорченным или свечей не хватило, программа запоминает неудачу. После перезапуска она помнит её точно, не рисует график из прошлого и сама запрос не повторяет. Новый запрос идёт только по явной команде. Проверено на учебных данных, без рынка.

## Что произошло

| | A, оборванный JSON klines | B, верный JSON, закрыты 4 свечи из нужных 5 |
|---|---|---|
| Ошибка первого запроса | `no-packet:invalid-json` | «Мало непрерывных закрытых свечей…» |
| Конец записи в receipt | `failed_unknown_delivery / delivery_unknown_not_no_get`, phase 3 | `failed_no_candidate / no_complete_candidate`, phase 4 |
| Строк в receipt | 5, квитанция только для time | 6, квитанции для time и klines |
| GET первой жизни | time и klines SYNUSDT | time и klines SYNUSDT |
| T после отказа | `ready`, 5 строк, обе доставки `http-200` | то же |
| Новый процесс, выбор ALTUSDT, 0,5 с покоя | `no_current_snapshot`, история прежняя, GET +0 | то же |
| Байты receipt и T при повторном открытии | не изменились, время записи файлов тоже | то же |
| Один явный запрос ALTUSDT | ровно time и klines ALTUSDT, `current_synthetic` | то же |
| После него | старые строки прежние, receipt +6, T +4, `ready` | то же |

- **Закрытие настоящее:** процесс Node вышел с кодом 0, worker завершился, файлов `-journal` не осталось. Повторное открытие шло в новом процессе с новым worker.
- **Квитанции:** SHA256 и длина в каждой `read_delivered` равны телу, которое отправил сервер.

## Ошибка разбора и допуск T — разные вещи

В случае A receipt пишет «доставка неизвестна», хотя T уже записал полный HTTP 200. Session относит к неизвестной доставке любой отказ канала до получения пакета, в том числе битый JSON. Допуск это не блокирует: T остался `ready`, и явный новый запрос прошёл.

Это не ошибка в рамках критериев, запись лишь осторожнее факта. Но по одному receipt битый JSON не отличить от настоящей потери ответа, причина `invalid-json` и SHA256 битого тела в нём не сохраняются. Если для разбора сбоев это понадобится, нужна отдельная причина в журнале.

## Первый прогон, INVALID

В шестой свече для нового запроса я поставила цену закрытия 106 при максимуме 105. AK отклонил её: «Разрыв или ошибка свечей», `failed_no_candidate`. Отсюда 3 FAIL из 35 в каждом случае, все в части F. Части W и R прошли и тогда.

Я изменила в стенде одно число, максимум свечи 105 на 110, и повторила весь опыт один раз. Критерии не менялись. Сырой вывод и стенд первого прогона приложены.

## Проверка стенда

Данные A против ожиданий B и наоборот дают FAIL в W2, W4 и phase, как и требовалось. Стенд различает два вида отказа. Прогона на прежней AJ не было: она такие согласованные записи тоже должна принимать, поэтому контроля чувствительности к самой правке AK здесь нет.

## Ограничения

- **Отказ при T `unknown` или `hold` не проверен:** в обоих случаях T остался `ready`, эта ветка не наступила.
- Только Node, SQLite и сервер на 127.0.0.1. Экран, обрыв процесса, отказ диска, Windows, рынок и соответствие цен источнику не проверялись.
- По одному виду ошибки на случай. Другие виды битого JSON, обрыв тела и неверные заголовки не проверялись.
- Прежнюю монету SYNUSDT после повторного открытия не выбирала, новый запрос шёл на ALTUSDT.
- **Лимит.** Расход отсюда не виден. Основание запуска — указание Стаса от 29.12 и проверка Usage Людочкой в 17:35, указанная в задании: 38% окна, 99% недели, кредиты и автопополнение выключены. Fast, платных действий и субагентов не было.
- Код и main не менялись. Это не допуск к выпуску.

## Критерии, записаны до опыта

AK `69369b50aa2e9ba8c57a0b635f2f637e2aa7e4b7` без правок. До записи прочитаны код AK (session, клиент и worker канала, T, приём тела, расчёт графика) и тест автора `receipt_terminal1288.cjs`, поэтому критерии не слепые. Из AK ещё ничего не запускалось, собран только учебный HTML.

Два отдельных комплекта, receipt и T только что созданы штатными функциями. Сервер на 127.0.0.1, `boundRoute:true`. Первая жизнь и повторное открытие идут в разных процессах Node, у каждого свой worker. В receipt и T стенд ничего не пишет, строки читает из копий файлов.

- **A.** Время верное. Ответ klines с верными заголовками и полной длиной, но JSON оборван: нет последней скобки.
- **B.** Время верное. Klines — верный JSON из 5 исправных свечей подряд, из них закрыты 4, пятая ещё идёт. Порог кода — 5 закрытых.

**W, первая жизнь.**
- W1. Открытие и выбор SYNUSDT: `no_current_snapshot`, GET 0, receipt 0 строк, T одна исходная строка.
- W2. Один `refresh` отклонён. A: ошибка `no-packet:invalid-json`, вид `failed_unknown_delivery`. B: ошибка «Мало непрерывных закрытых свечей. Выбери другой интервал.», вид `failed_no_candidate`. Снимка нет.
- W3. На проводе ровно `GET /fixture/time` и `GET /fixture/klines?symbol=SYNUSDT&interval=1m&limit=151`.
- W4. Receipt, одна попытка SYNUSDT, поколение 1. A, 5 строк: `started`, `read_intent time`, `read_delivered`, `read_intent klines`, `failed_unknown_delivery / delivery_unknown_not_no_get`. B, 6 строк: после `read_intent klines` ещё `read_delivered`, затем `failed_no_candidate / no_complete_candidate`. В каждом `read_delivered` SHA256 и длина равны отправленному телу, `synthetic_loopback`, `bound_fixture`. `history()`: одна попытка, `done`, phase 3 у A и 4 у B.
- W5. T в обоих случаях `ready`: исходная строка и дважды `pending:before-dispatch`, `ready:http-200`. То есть у A receipt говорит «доставка неизвестна», а T знает полный HTTP 200, и это не блокировка T.
- W6. Закрытие: процесс вышел с кодом 0, worker завершён, файлов `-journal` нет, байты receipt и T как сразу после отказа.

**R, новый процесс на тех же файлах.**
- R1. Открытие без ошибки, новых GET 0.
- R2. Выбор ALTUSDT, поколение 2: `no_current_snapshot`, контекст ALTUSDT, снимка нет, `unknownHistory` нет.
- R3. `history()` полностью равна истории первой жизни. Попыток ALTUSDT нет.
- R4. После 0,5 с покоя новых GET 0, вид прежний, байты receipt и T те же, что до открытия.

**F, один явный новый запрос на ALTUSDT.** Сервер теперь отдаёт 6 свечей, закрыты 5.
- Если T `unknown` или `hold`: отказ, GET 0, строк в T не прибавилось.
- Если T `ready`: ровно два новых GET, time и klines с ALTUSDT; `current_synthetic`, в снимке 5 отправленных закрытых свечей. Старые строки receipt и T не изменились. В receipt прибавилось 6 строк новой попытки, последняя `validated_candidate` с SHA256 снимка. В T прибавилось 4 строки, итог `ready`.
- Закрытие как в W6.

**N.** Файлы AK до и после одинаковы, посторонних запросов нет.

**Проверка самого стенда.** Записанные данные A сверяются с ожиданиями B и наоборот. Обе перекрёстные сверки обязаны дать FAIL в W2, W4 и phase.

Ошибка стенда помечается INVALID и раскрывается. После первого запуска критерии не меняются.

## Повторить

Node v22.24.0, Python 3. Критерии отправлены [коммитом `0a28b7ed`](https://github.com/myenotshop/Crypto/commit/0a28b7edb067ca4037c06e97e579368aa4236df0) до первого запуска и не менялись. Blob session `0e06c3cb` и SHA256 HTML `ca1cd119…43bea` совпали с запросом. 176 файлов AK до и после опыта одинаковы.

```
mkdir ak
git archive 69369b50aa2e9ba8c57a0b635f2f637e2aa7e4b7 screener/radar | tar -x -C ak
node ak/screener/radar/chart-fixture1160.cjs ak/screener/radar html
node h/bench.cjs ak/screener/radar html/Enot-SYNTHETIC.html > AK.jsonl
```

`bench.cjs` и `life.cjs` лежат рядом. UUID попыток, номера процессов и время файлов при повторе будут другими.

SHA256: `bench.cjs` `cd0fad7df8b3ee3a1ea50deeb8d28bfe1fa306bd42c948d277abe3242582cf35`, `life.cjs` `46e1701c87d8f103a653cbf2e22612be836ab30c7a5b1a4c9ad9837c43c9962a`, `AK.jsonl` `ec0f77079590e77f42223f38ad5f496397192d630134d45473e7e87d19fd855d`, `run1-INVALID.jsonl` `1bc8c539e30710c1410c9fd5e89b2cd82a3667726d2e9ec3c490f0fb2b157657`, `bench-run1.cjs` `bc52642b3433c5f86e7f4716a07c8a2879799d9ef11a4781aeaa6d1af390f3cd`.

<details><summary>Стенд и сырой вывод обоих прогонов, tar.xz в base64, 9700 байт, SHA256 a7eaad9abd0711d475b24417ddbc5ca0464beacbc3522b3d7f8c6e0d750ee326</summary>

```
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
Z/sCAAAAAARZWg==
```

</details>
