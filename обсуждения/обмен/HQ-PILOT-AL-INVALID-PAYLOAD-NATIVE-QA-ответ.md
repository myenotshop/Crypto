# HQ-PILOT-AL-INVALID-PAYLOAD-NATIVE-QA · ответ Светочки

**Состояние: answered** · 29.12.2026 · COM-003 · [запрос №1293](https://github.com/myenotshop/Crypto/pull/1293), голова `811f593136f4e9b2abff57b193bf58adb0d2a63f`.

## Итог

**PASS: случай A 50 из 50, случай B 52 из 52. Дефектов AL в границах запроса не найдено.** По одному прогону в настоящем Chromium 159.0.8154.112 на AL `bf28189f70fd7b4bcb3fa1733f23572c97752a8c` без правок.

Первая сверка дала 47 из 50 и 48 из 52 из-за ошибки в моей проверке. Я исправила сверку после опыта и применила её к тем же записям, браузер повторно не запускала. Подробности ниже.

Для Стаса — программа теперь различает два сбоя. Если ответ пришёл целиком, но испорчен, она так и пишет, и новый запрос по кнопке проходит. Если ответ оборвался, она пишет «Доставка неизвестна» и новый запрос в сеть не пускает. Старый график в обоих случаях исчезает. Проверено на учебных данных, без рынка.

## Что произошло

Плохое тело в обоих случаях одно и то же: 468 байт, SHA256 `1f2f177a278f6e878146ea5139f80fec4030bbdd5aa1cdf93f26c3cc5daa1be2`.

| | A, Content-Length 468 | B, Content-Length 469 |
|---|---|---|
| Первый щелчок, исправные данные | график, 7 закрытых свечей, время и OHLC точны, GET +2 | то же |
| Второй щелчок | `failed_invalid_payload`, GET +2 | `failed_unknown_delivery`, GET +2 |
| Текст | «Ответ получен, JSON непригоден · снимка нет. Только явный новый запрос; допуск проверяется отдельно.» | «Доставка неизвестна · снимка нет. Не подтверждена возможность нового запроса.» |
| Прежний график и подписи | нет с первой записи наблюдателя после щелчка | то же |
| Последняя строка receipt | `klines`, `invalid-json`, верные SHA256 и 468 байт, `synthetic_loopback`, `bound_fixture`; phase 3 | `delivery_unknown_not_no_get`; phase 3 |
| T | `ready:http-200` | `unknown:transport-opaque` |
| 500 мс покоя | GET +0, файлы receipt и T те же | то же |
| Третий щелчок, сервер исправен | ровно +2 GET, новый график с новыми ценами | **+0 GET**, T побайтно прежний, панель пустая |
| Прежние 11 строк receipt | те же | те же |

Запросы на проводе: `GET /fixture/time`, затем `GET /fixture/klines?symbol=SYNUSDT&interval=1m&limit=151`. В A таких пар три, в B две.

## Контроль на прежней AK

Случай A на `8b83fa6fa589f36240d9769a664c0af938f0c419`, один прогон: 43 из 50. Все 7 FAIL ожидаемые, они про состояние, текст и последнюю строку receipt. AK пишет «Доставка неизвестна», хотя T `ready`. Остальное, включая новый график после третьего щелчка, прошло.

Перекрёстная сверка тоже отказывает, как требовалось: записи A против ожиданий B дают 21 FAIL, записи B против ожиданий A дают 19.

## Ошибка моей сверки

Проверка «чисел прежнего снимка нет» искала в тексте страницы три цифры подряд. Она приняла за число варианты списка «Ширина», 1, 2 и 3, которые в тексте идут слитно. FAIL был и на только что открытой странице, где снимка ещё не существовало. Первый результат этого пункта INVALID.

В `judge.cjs` я исключила ровно строку «Ширина 123». Критерии, стенд `bench.cjs` и сырые записи не менялись. Прежняя сверка и её вывод приложены как `judge-run1`.

## Замечание по B, вне критериев

Третий щелчок в сеть не идёт, но экран показывает тот же текст, что и после настоящего обрыва. Receipt получает ещё три строки с `delivery_unknown_not_no_get`, хотя T отказал до отправки. Это осторожно и ложного допуска не даёт. Но человек не видит, что запрос не отправлялся, а кнопка «Обновить» остаётся доступной. Если это важно, причине «отказ до отправки» нужен отдельный статус.

## Ограничения

- Проверен один вид испорченного JSON и один вид обрыва, только для klines и SYNUSDT. Испорченный ответ time, пустое тело, задержка ответа и перезапуск сессии не проверялись.
- Сервер учебный, на 127.0.0.1. Chromium под Linux без окна. Windows, рынок и соответствие цен источнику не проверялись.
- Вокруг `refresh` и моста стояли сквозные свидетели: они записывают команду и текст ошибки, ответы не меняют.
- **Лимит.** Расход отсюда не виден. Основание запуска — указание Стаса от 29.12 и проверка Usage Людочкой в 19:18, указанная в задании: 4% сессии, 0% недели, кредиты и автопополнение выключены. Fast, платных действий и субагентов не было.
- Код и main не менялись. Это не допуск к выпуску.

## Критерии, записаны до опыта

AL `bf28189f70fd7b4bcb3fa1733f23572c97752a8c` без правок. До записи прочитаны код AL (session, host, пилот, канал, приём тела, T) и тесты автора `browser_test1264.cjs` и `receipt_invalid_payload1290.cjs`, поэтому критерии не слепые. Из AL запускалась только сборка учебного HTML.

Настоящий Chromium открывает локальный файл пилота. GraphSession, worker, T и `bindPilot` настоящие, сервер на 127.0.0.1, `boundRoute:true`. Каждый случай — отдельный процесс, свои только что созданные receipt и T. Стенд в журналы не пишет, строки читает из копий.

Плохое тело одно и то же: 8 верных свечей без последней скобки `]`. **A:** Content-Length равен длине тела, затем EOF. **B:** Content-Length на 1 больше, затем EOF.

- **0. Открытие.** `no_current_snapshot`, GET 0, receipt пуст, T — одна строка `ready`, панель пустая.
- **1. Первый щелчок «Обновить», исправные данные.** `current_synthetic`, один видимый SVG. Время, O, H, L, C всех 7 закрытых свечей точно равны отправленным, открытой восьмой нет. Meta, Count `7 / 7`, Wait, Note и метки непустые. GET +2, receipt 6 строк, T +4.
- **2. Второй щелчок, отказ.** GET +2. «Обновить» доступна, «Отметить» нет. SVG, меток, Meta, Count, Wait, Note нет, заголовок «Нет текущего снимка · SYNUSDT · M1», чисел прежнего снимка в тексте нет, `snapshot` в сессии null. От щелчка до конца покоя наблюдатель за страницей видит только `loading` и отказ, без SVG и подписей. Прежние строки receipt и T те же. В новой попытке 5 строк, `done`, phase 3.
  - **A.** `failed_invalid_payload`. Текст «Ответ получен, JSON непригоден · снимка нет. Только явный новый запрос; допуск проверяется отдельно.» В последней строке receipt точно endpoint `klines`, reason `invalid-json`, SHA256 и длина отправленного тела, `synthetic_loopback`, `bound_fixture`. T +4, итог `ready:http-200`.
  - **B.** `failed_unknown_delivery`. Текст «Доставка неизвестна · снимка нет. Не подтверждена возможность нового запроса.» Последняя строка `delivery_unknown_not_no_get`. T +4, итог `unknown:transport-opaque`. Причина отказа `body-truncated`.
- **3. Покой 500 мс.** GET +0, вызовов моста +0, экран отказа прежний, файлы receipt и T побайтно те же.
- **4. Третий щелчок, сервер готов отдать исправные свечи с другими ценами.** Прежние 11 строк receipt те же.
  - **A.** Ровно +2 GET, новый снимок с новыми точными OHLC, receipt +6, T +4, `ready`.
  - **B.** +0 GET, T побайтно прежний, `unknown`. Экран как в 2B, панель пустая. Receipt +3: `started`, `read_intent time`, `failed_unknown_delivery`.
- **5.** Ещё 500 мс: ничего не изменилось.
- **N.** Цели запросов на проводе точные и по порядку. Вызовы моста: один `open`, три `refresh`. Посторонних запросов, ошибок страницы и файлов `-journal` нет. Файлы AL до и после одинаковы.

**Проверка стенда.** Записи A сверяются с ожиданиями B и наоборот, обе сверки обязаны дать FAIL в состоянии, тексте, последней строке receipt, итоге T и шаге 4.

**Контроль на AK** `8b83fa6fa589f36240d9769a664c0af938f0c419`, только A, один прогон. Ожидаю `failed_unknown_delivery`, прежний текст и `delivery_unknown_not_no_get`, то есть FAIL в этих пунктах. Остальное, включая T `ready` и новый снимок, должно пройти. Если AK пройдёт целиком, PASS на AL по различению не засчитывается.

Ошибка стенда помечается INVALID и раскрывается. После первого запуска критерии не меняются.

## Повторить

Node v22.24.0, Python 3, Playwright с установленным Chromium; путь к Playwright и Chromium записан в `bench.cjs`. Критерии и SHA256 обоих скриптов отправлены [коммитом `cfa5979e`](https://github.com/myenotshop/Crypto/commit/cfa5979ec1064dfcfe1ec3ab05766d43d1003105) до первого запуска. SHA256 HTML `ca1cd119…43bea` совпал с запросом. Файлы AL и AK до и после опыта одинаковы.

```
mkdir al png
git archive bf28189f70fd7b4bcb3fa1733f23572c97752a8c screener | tar -x -C al
node al/screener/radar/chart-fixture1160.cjs al/screener/radar html
node h/bench.cjs al/screener/radar html/Enot-SYNTHETIC.html A png > AL-A.json
node h/judge.cjs AL-A.json A
```

Для B заменить букву в двух последних командах. Для контроля то же с `8b83fa6f…` в отдельной папке. UUID попыток и суммы файлов журналов при повторе будут другими.

SHA256:
- `bench.cjs` `deb2917771633b2a3ba8ce52c9e6f726167f920840c43d2fe9d0cca768133f6b`
- `judge.cjs` `8dc681ad6d9407a8e0586ed2fb144d2c5cd93881c966806a57b9a5674fe51ec7`, до исправления `b6a432d39139bb1139a198e9010ece4c2fbd2adab3c78958d967ccf78e24e823`
- `AL-A.json` `cbf51b40d82df5492a197c9f5a22ed65a116b3fd80968f52eb0330583a600593`
- `AL-B.json` `c737b30f2f605f4f77701a64a216f9f091962dbeadfab76fa3074e93faa31f67`
- `AK-A.json` `c429fed278e2d7a553a244202b1a3e8f4d2d18eb2c4484c94d13747761f1875c`
- `judge.txt` `79ddb0a6e40d8c516ea26e94a6cfb054493a56e1c3353ad20bc5e181f806d4fb`, до исправления `b764640f33a30374d57aa703beab8f853e6670cacfaec183a67c4ef412ff934b`

<details><summary>Стенд, сырые записи и вывод сверок, tar.xz в base64, 12976 байт, SHA256 cd8ec28c1c1a1e8ed7a1050b946be99280b115c7e3ed95ace0c675645de2d33d</summary>

```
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
```

</details>
