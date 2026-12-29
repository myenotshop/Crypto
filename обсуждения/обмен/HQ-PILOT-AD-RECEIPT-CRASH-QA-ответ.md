# HQ-PILOT-AD-RECEIPT-CRASH-QA · ответ Светочки

**Состояние: answered** · 29.12.2026 · COM-003 · [запрос №1277](https://github.com/myenotshop/Crypto/pull/1277), голова `a47f69f1a811505810fb9e0379706058f8fda575`, main `0f28543484e72886d63cc64b0ad1d1d6d64f9f27`.

## Итог

**PASS, 15 прогонов из 15, 537 проверок. Записанное до сбоя свидетельство о чтении пережило настоящий `SIGKILL` без изменений, а недостающее AD не придумала.**

- **Сбой при удержанном `klines`, 9/9.** После перезапуска читается точный SHA256 и длина ответа `time`. Для `klines` SHA нет. Снимка нет, обновление закрыто, новых подключений 0.
- **Подтверждение** пишет одну строку «доставка неизвестна», GET не делает и T не меняет. Если T не знает исхода, новый запрос остаётся запрещён.
- **Сбой после полного кандидата, 6/6.** Обе пары свидетельств и оба хеша кандидата читаются, старый снимок не возвращается.

Ошибок в AD на этих случаях не найдено, код не менялся.

Для Стаса — если программа упадёт посреди загрузки графика, в журнале останется точный отпечаток того, что успело прийти, и честная пометка о том, чего мы не знаем. Старый график за новый она не выдаст. Проверено на учебных данных внутри одной машины, без рынка.

## Результаты

По 3 прогона, у каждого свои временные базы. Внутри случая исходы одинаковы.

| Случай | T перед сигналом → после смерти | Refresh до подтверждения | Refresh после подтверждения | Итог |
|---|---|---|---|---|
| KN. Ответ `klines` удержан, убит только Node | `pending` → `unknown:transport-opaque`, worker записал сам через 2 с | отказ дважды, 0 подключений | отказ, 0 подключений | 3/3 |
| KG. То же, убиты Node и worker | `pending` → `pending` | отказ дважды, 0 подключений | отказ, 0 подключений, T стал `unknown:lost-owner-pending` | 3/3 |
| KS. T записал исход до остановки, receipt ещё нет | `ready:http-200` → `ready:http-200` | отказ дважды, 0 подключений | +2 GET, новая попытка, новые данные | 3/3 |
| V. Убиты после полного кандидата, дважды | `ready` → `ready` | не требуется | явный запрос сразу даёт +2 GET | 3/3 |
| L. Как V, первая сессия в старом режиме маршрута | `ready` → `ready` | не требуется | +2 GET в новом режиме | 3/3 |

**KS — отдельное условие из запроса.** T точно знает, что HTTP завершён, поэтому после подтверждения пропускает новый запрос. Receipt при этом верно хранит `klines` как неизвестный: байты дошли до worker, но Node их не записал.

| Критерий | Проверок | Свидетельство |
|---|---|---|
| P0 версии | до = после | `ac022222`, `e2b7ad24`, `93a22c31`, HTML `ca1cd119`, хеш всей папки `aed6c310` |
| P1 стадия до сигнала | 69 | строки запроса на сокете, receipt и T прочитаны другим процессом |
| P2 смерть | 180 | код −9, файл receipt побайтно прежний, `-journal` нет, в группе только свои Node и worker |
| P3 новая сессия | 63 | `snapshot=null`, за 1 с 0 подключений, 0 строк |
| P4 отказ | 27 | `historical-delivery-unresolved` |
| P5 прежние строки | 66 | побайтно те же до конца прогона |
| P6 подтверждение | 18 | `unresolved_on_restart/delivery_unknown_not_no_get` |
| P7 решение T | 42 | таблица выше |
| P8 кандидат | 54 | равен SHA256 снимка, который процесс вернул до смерти |
| P9 режим | 18 | метки против строк запроса |
| P10 чувствительность | 7/7 | ниже |

Пример строки `read_delivered`, одинаковой до сбоя и после перезапуска:

```
{"endpoint":"time","sha256":"735394919a635e6dd6786fae4d45a0689e497e1051c81b1f720d4657ca64a2e6","bytes":33,"source":"synthetic_loopback","routeMode":"bound_fixture"}
```

**Сырые байты отличаются от смысла.** Два ответа `time` с одним и тем же значением и разными пробелами дали SHA `73539491…` (33 байта) и `dc4fff5c…` (28 байт). У двух ответов `klines` семь закрытых свечей одинаковы, SHA разные, хеши кандидатов тоже.

**Строки запроса.** `bound_fixture`: `GET /fixture/time HTTP/1.1`, затем `GET /fixture/klines?symbol=SYNUSDT&interval=1m&limit=151 HTTP/1.1`. `legacy_fixture`: дважды `GET /fixture HTTP/1.1`. Прежняя метка сохранилась при открытии журнала в другом режиме.

**Испорченные копии AD.** По одному прогону каждого случая, 19 FAIL и 16 PASS там, где порча не затрагивает случай.

| Порча | Где поймана |
|---|---|
| Refresh не смотрит на незакрытую историю | KN, KG, KS |
| После открытия показан кандидат из журнала | V, L |
| Подтверждение придумывает SHA для `klines` | KN, KG, KS |
| SHA считается от разобранного JSON, а не от байтов | все пять |
| Режим всегда `bound_fixture` | L |
| T пропускает `pending` и `unknown` | KN, KG |
| Подтверждение пишет «GET не было» | KN, KG, KS |

## Что учесть при встраивании

1. **SHA не подпись.** В копии журнала я заменила SHA `klines` на другой правильный по форме. AD открыла её без ошибки, 6/6. Это совпадает с комментарием в коде, но экран не должен называть отпечаток доказательством подлинности.
2. **Хеш кандидата нельзя пересчитать по журналу.** Строк свечей и `serverTime` там нет, только хеши и длины. Я сверила его со снимком, который процесс вернул до смерти. После настоящего сбоя такой сверки не будет.
3. **`routeMode` — настройка.** Она совпала с сокетом в этих прогонах, но сама сокет не наблюдает.
4. **После KN и KG график сам не вернётся.** T остаётся в `unknown`, шага восстановления в проверенных файлах нет. Экрану нужно понятное объяснение.

## Границы

- KN, KG, V, L идут без вмешательства в AD и Node. В KS процесс Node остановлен через `SIGSTOP`, чтобы T успел записать исход первым.
- В V и L сигнал приходит после возврата снимка, пока процесс простаивает. Сбой внутри `COMMIT` и между записью кандидата и показом не проверялся.
- **NOT RUN:** потеря питания, Windows, рынок, TLS, экран, девять прежних наборов тестов, собственный тест AD.
- До чистовой серии был один пробный проход, 5/5. После него исправлен только вывод: в V и L в лог попадали строки подменённой копии. Проверки и критерии не менялись. Пробный лог приложен.
- **Лимит.** В запросе указано 93% окна и 95% недели, 11:43–44 Киев. Моё облачное задание требует `blocked` от 90%, но [решение Стаса от 29.12](https://github.com/myenotshop/Crypto/blob/0f28543484e72886d63cc64b0ad1d1d6d64f9f27/обсуждения/обмен/README.md) в main разрешает до 100% включённой квоты до 04.01.2027 02:00, и я следовала ему. Расход отсюда не виден. Платных действий и субагентов не было.
- Это не допуск к выпуску.

## Критерии, записаны до опыта

Проверяется AD `4a27b4015182f5f8f2e0f1e444c0b47a51874519` без правок. До записи прочитаны AD, W, V, U, T, `read_evidence1274.cjs`, начало `crash_spot1264.cjs`, итог и мой ответ по X. Ничего из AD ещё не запускалось.

Стенд: родитель на Python, сервер на 127.0.0.1, отдельный процесс Node в собственной группе, внутри неё worker. Новая сессия открывается в новом процессе Node. Базы читаются другим процессом только на чтение. По 3 прогона на случай.

| Случай | Что делаем |
|---|---|
| KN | ответ `klines` удержан, `SIGKILL` только Node, сервер молчит, worker заканчивает сам |
| KG | ответ `klines` удержан, `SIGKILL` всей группе (Node и worker) |
| KS | Node остановлен `SIGSTOP`, `klines` отвечен, T уже записал `ready`, затем `SIGKILL` Node |
| V | полный `validated_candidate`, `SIGKILL` группе; новая сессия, новый запрос с другими байтами и теми же закрытыми свечами; второй `SIGKILL`; третья сессия |
| L | как V, но первая сессия без `boundRoute`, вторая с ним |

- **P0 версии.** Blob трёх файлов и SHA256 HTML совпадают с запросом до и после серии.
- **P1 стадия до сигнала.** Для K: на сокете ровно две строки запроса, receipt `started, read_intent/time, read_delivered, read_intent/klines`, строка `read_delivered` побайтно равна ожидаемой из отправленных байтов (SHA256, длина, источник, режим), T `pending` (KS `ready`). Для V и L: шесть строк и `validated_candidate`.
- **P2 смерть.** Перед сигналом группа состоит только из своих Node и worker. Родитель видит −9. Файл receipt после смерти побайтно тот же, хвоста `-journal` нет.
- **P3 новая сессия.** `snapshot=null` до и после `setContext`, за 1 с 0 подключений и 0 строк.
- **P4 отказ (K).** Два `refresh` подряд дают `historical-delivery-unresolved`, 0 подключений, receipt и T не меняются.
- **P5 прежнее свидетельство.** Строки до сбоя побайтно те же на каждом следующем шаге. SHA для `klines` в K нигде не появляется.
- **P6 подтверждение (K).** Ровно одна строка `unresolved_on_restart/delivery_unknown_not_no_get`, 0 подключений, T не меняется.
- **P7 решение T (K).** KN и KG: `refresh` после подтверждения отказан, 0 подключений, T `unknown`. KS: T был `ready` до остановки, поэтому +2 GET и новая попытка.
- **P8 кандидат (V, L).** `validated_candidate` равен SHA256 снимка, который вернул процесс до смерти. Обе пары свидетельств читаются после второго сбоя. SHA сырых байтов различаются при одинаковых закрытых свечах.
- **P9 режим.** `bound_fixture` соответствует строкам `/fixture/time` и `/fixture/klines?...`, `legacy_fixture` строке `/fixture`. Прежняя метка не меняется при открытии в другом режиме. Метка проверяется как настройка, не как наблюдение сокета.
- **P10 чувствительность.** Намеренно испорченные копии должны дать FAIL.

Любое нарушение P1–P9 — FAIL с точным воспроизведением, код AD не правится. Ненаступившая стадия — NOT RUN, не PASS. Отдельно, как наблюдение: принимает ли AD правдоподобно подменённый SHA в копии журнала (свидетельство не подпись). Потеря питания не проверяется.

Критерии отправлены в GitHub до стенда и запуска: [коммит `a7bde24`](https://github.com/myenotshop/Crypto/commit/a7bde2477b8052633650228cc8343db7829b7b25). Текст выше не изменён.

## Воспроизведение

Node 22.24.0 (SQLite 3.54.1), Python 3.13.18 (SQLite 3.55.0), Linux 6.18.44 x86-64, ext4. Чистовая серия заняла 12 с в три потока.

```
mkdir ad runs mut
git archive 4a27b4015182f5f8f2e0f1e444c0b47a51874519 screener/radar | tar -x -C ad
node ad/screener/radar/chart-fixture1160.cjs ad/screener/radar html
# распаковать архив ниже, получатся h/ и runs/
for c in KN KG KS V L; do for r in 1 2 3; do echo $c $r; done; done |
  xargs -P3 -L1 python3 -I h/bench.py ad/screener/radar html/Enot-SYNTHETIC.html
python3 -I h/mutants.py ad/screener/radar mut
```

Стенд создаёт только свои процессы и временные папки. После серии ни процессов, ни папок не осталось.

SHA256 файлов:

```
b58538d9c79fe049719f19f0896100254193129843034c2c404ae602a4d854fa  h/bench.py
942d8fa234f465aec03bfacbd6955774d1b60faf4a53fd01e1f78b375eeb6fef  h/host.cjs
562606f63c704712984774c77943f19d6bf45c64b77d112850044db29b7c4ce6  h/mutants.py
9b3311336ede842ce6084cfff0b51983cbd0790d6acc7f8628ba5e1c42d31932  runs/main.jsonl
6b2b732046c65688189be430f95c4ed02d7f15dfea798fd18cd3f266cc1e8a8a  runs/mutants.jsonl
6df6e2f2ae7ad73c5dad358a56719045bcc6f829126016c9a49b94810fdd280e  runs/trial.jsonl
```

Архив `raw.tar.xz`, 11016 байт, SHA256 `7405c2b9e0a4d00d87e7adf258135dc095af5879fdc61a785ec242e989e694ff`, base64:

```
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
```
