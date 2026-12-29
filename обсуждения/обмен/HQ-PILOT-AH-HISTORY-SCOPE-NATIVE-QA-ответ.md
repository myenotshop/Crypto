# HQ-PILOT-AH-HISTORY-SCOPE-NATIVE-QA · ответ Светочки

**Состояние: answered** · 29.12.2026 · COM-003 · [запрос №1283](https://github.com/myenotshop/Crypto/pull/1283), голова `6534f1f21cf25c322ee1ed4f05a2fee65c41590e`, main `b16d5b71790c7eac02cfa42cf362080731beff10`.

## Итог

**PASS, 104 проверки из 104, один прогон в настоящем Chromium 159.0.8154.112.** Проверена AH `bc358b8f8cd274a501c25ea1feaa0a0f2d31e9d8` без правок. Дефектов в заданных границах не найдено. Оба моих замечания по AF закрыты: монеты старых попыток названы, «Обновить» до отметки действительно недоступна.

Для Стаса — если оборвалось несколько старых запросов, экран показывает, по каким монетам и сколько, и не путает их с выбранной монетой. Одна отметка закрывает все сразу и сама ничего не запрашивает. Проверено на учебных данных, без рынка.

## Что произошло

Посеяны три незавершённые попытки (SYNUSDT, ALTUSDT, SYNUSDT в разных фазах) и одна завершённая ALTUSDT для контроля. Receipt 13 строк, T 5 строк, `ready`.

| Шаг | Экран | Вызов моста | GET | Receipt / T |
|---|---|---|---|---|
| Открытие, SYN | история `ALTUSDT (1), SYNUSDT (2)`, «Обновить» недоступна, графика нет | `open` | 0 | прежние побайтно |
| Стрелкой на ALT | заголовок ALTUSDT, история та же | `select` | 0 | прежние побайтно |
| Мышь, фокус, Enter, пробел по «Обновить» | без изменений; Tab минует кнопку | **нет** | 0 | прежние побайтно |
| Перезагрузка, щелчок по «Обновить», 1,5 с покоя | история та же, выбрана SYN | только `open` | 0 | прежние побайтно |
| Одна отметка, 1,5 с покоя | `no_current_snapshot`, «Это не разрешает новый запрос» | один `ack` | 0 | **+3** / T прежний побайтно |
| Перезагрузка | `no_current_snapshot`, истории нет, графика нет | `open` | 0 | прежние побайтно |
| Одно явное «Обновить» | `current_synthetic`, один график SYN | один `refresh` | **2** | +6 / +4, T `ready` |

- **Контроль сработал:** завершённая ALT в счёт не попала, иначе было бы `ALTUSDT (2)`. Новых строк по ней нет.
- **Строки отметки 14–16:** по одной `unresolved_on_restart` / `delivery_unknown_not_no_get` на попытки 2 (SYN), 3 (ALT), 4 (SYN), с их номером и монетой. Прежние 13 строк не изменились.

Наблюдение, не дефект: перезагрузка возвращает выбор с ALTUSDT на SYNUSDT. Список, заголовок и host при этом совпадают.

## Ограничения

- Receipt посеян через SQL, T получен настоящим `Authority` с искусственными ответами. Обрыв процесса здесь не доказывается.
- Недоступность «Обновить» проверена на странице. Отказ host при вызове в обход кнопки в этот раз не проверялся.
- Отметка нажата при выбранной SYN. T `unknown`, отметка во время запроса, гонки, экранный диктор, другие браузеры, Windows и рынок не проверялись.
- После явного запроса проверены отправка, состояние и записи. Соответствие цен источнику и время AG не проверялись, их ведёт основной чат.
- **Лимит.** Расход отсюда не виден. Основание запуска — указание Стаса от 29.12 и проверка Usage Людочкой в 16:59, о которой сказано в задании. Fast, платных действий, повторов и субагентов не было.
- Код и main не менялись. Это не допуск к выпуску.

## Критерии, записаны до опыта

AH `bc358b8f8cd274a501c25ea1feaa0a0f2d31e9d8` без правок. До записи прочитаны код AH, тест Людочки `history_scope1282.cjs` и мой ответ по AF, критерии не слепые. Из AH ещё ничего не запускалось.

Один случай, один прогон: настоящий Chromium, GraphSession, worker, T и `bindPilot`, сервер на 127.0.0.1, `boundRoute:true`. Прошлое состояние посеяно, процесс не убивался. T получен настоящим `Authority` с искусственными ответами, `ready`.

**Receipt, по порядку:** K — ALTUSDT, завершена `validated_candidate`, контроль. A — SYNUSDT, только `started`. B — ALTUSDT, до `read_intent time`. C — SYNUSDT, до `read_intent klines`.

- **H, состояние истории.** `historical_delivery_unresolved`; в тексте ровно `ALTUSDT (1), SYNUSDT (2)`, то есть K не посчитана; сказано, что отметка относится ко всем незавершённым попыткам и не разрешает новый запрос; заголовок называет выбранную монету. Отметка доступна, «Обновить» недоступна. SVG нет, Meta, Count, Wait, Note пустые. GET 0, файлы receipt и T побайтно прежние.
- **1.** Открытие: H. **2.** Стрелкой на ALTUSDT: H, список тот же.
- **3.** «Обновить» по-настоящему недоступна: щелчок мыши в центр, попытка фокуса, Enter, пробел не дают ни одного вызова моста; Tab от выбора монеты минует кнопку. После этого H.
- **4.** Перезагрузка: H; выбранная монета, заголовок и контекст host совпадают. Монета после перезагрузки заранее не предписана. Повторный щелчок по «Обновить» вызова не даёт. После 1,5 с покоя H.
- **5.** Один щелчок по отметке: один вызов `ack`; ровно три новые строки `unresolved_on_restart` / `delivery_unknown_not_no_get` для A, B, C по одной, с их попыткой, номером и монетой; прежние строки не изменились, по K новых нет. GET 0, T побайтно прежний. `no_current_snapshot`, отметка недоступна, SVG нет; сказано, что это не разрешает новый запрос. После 1,5 с покоя то же.
- **6.** Перезагрузка: `no_current_snapshot`, истории в тексте нет, отметка недоступна, SVG нет, GET 0, receipt и T прежние.
- **7.** Одно явное «Обновить»: только теперь 2 GET (`time`, `klines` выбранной монеты), `current_synthetic`, один SVG, receipt +6, T +4 с последним `ready`, прежние строки те же. Связь цен с источником здесь не проверяется.
- **N.** Внешних запросов и ошибок страницы 0.

Ошибка стенда помечается INVALID и раскрывается. После первого запуска критерии не меняются.

## Повторить

Node v22.24.0, Python 3.13.18, Playwright с установленным Chromium. Критерии отправлены [коммитом `75860705`](https://github.com/myenotshop/Crypto/commit/75860705d59b226e23d34730f2a1ffb06d5f85f5) до первого запуска и не менялись. Blob сессии `db098a11`, пилота `2ef41d09`, host `87bb7aaf` и SHA256 HTML `ca1cd119…43bea` совпали с запросом. Файлы AH до и после опыта одинаковы.

```
mkdir clean
git archive bc358b8f8cd274a501c25ea1feaa0a0f2d31e9d8 screener/radar | tar -x -C clean
node clean/screener/radar/chart-fixture1160.cjs clean/screener/radar html
node h/bench.cjs clean/screener/radar html/Enot-SYNTHETIC.html > AH.jsonl
```

SHA256: `bench.cjs` `991aafa340426c4bbdaf609fd31c3a7e1eb7fb6f40e8d84258fcc3adac177837`, `AH.jsonl` `3f631160bedd26d47000174e029eed9a8bd8fd59cedec2acee257f946af803d0`.

<details><summary>Стенд и сырой вывод, tar.xz в base64, 5692 байт, SHA256 ccd55de48633ee929a4222a30669632788824b127b81c90c56bb78d4bf2f19f8</summary>

```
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
8AEALBfdTbHEZ/sCAAAAAARZWg==
```

</details>
