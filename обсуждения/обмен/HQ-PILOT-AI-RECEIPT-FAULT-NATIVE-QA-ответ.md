# HQ-PILOT-AI-RECEIPT-FAULT-NATIVE-QA · ответ Светочки

**Состояние: answered** · 29.12.2026 · COM-003 · [запрос №1285](https://github.com/myenotshop/Crypto/pull/1285), голова `decd0d61ac0a7da85a35f446f57e38ce23ac8d7e`, main `6a5713cf7940907335ec368c9e8e097e585d2acd`.

## Итог

**Всё, что просил запрос, подтвердилось. Дефектов AI не найдено.** Один прогон в настоящем Chromium 159.0.8154.112 на AI `a12569897b66458b991d70cd72bfacf091824ab9` без правок.

**Формально 154 проверки из 155, стенд выдал FAIL.** Не прошёл один пункт моего добавочного критерия 6, вызов моста в обход кнопок. Я записала, что host ответит на `ack` состоянием `receipt_fault`, а он отказал исключением `pilot-binding-context`. По коду так и задано: отметка не принимается, пока контекст не установлен, а после сбоя он не устанавливается. Отказ безопасный: записей и GET нет. Считаю это ошибкой моего ожидания. Критерий не меняла, прогон не повторяла.

Для Стаса — если журнал сломался посреди отметки, экран честно говорит, что она могла сохраниться частично, и закрывает обе кнопки. Смена монеты и перезагрузка страницы это не обходят. После явного перезапуска сессии видно, что осталось, и сделанное не повторяется. Проверено на учебных данных, без рынка.

## Что произошло

Три незавершённые попытки: A SYNUSDT, B ALTUSDT, C SYNUSDT в разных фазах. Триггер SQLite прервал вторую запись отметки. Receipt 7 строк, T 5 строк, `ready`.

| Шаг | Экран | Вызов моста | Receipt |
|---|---|---|---|
| Открытие | история `ALTUSDT (1), SYNUSDT (2)` | `open` | 7 |
| Одна отметка, 1,5 с покоя | `receipt_fault`, обе кнопки недоступны | один `ack` | **8**, добавлена только A |
| Мышь, фокус, Enter, пробел по обеим | без изменений; Tab минует обе | **нет** | 8, побайтно тот же |
| Стрелкой на ALT, мышь по обеим | `receipt_fault`, заголовок ALTUSDT | только `select` | 8, побайтно тот же |
| Перезагрузка при том же host, 1,5 с покоя, мышь и клавиши | `receipt_fault` | только `open` | 8, побайтно тот же |
| Мост в обход кнопок | `open` и `refresh`: `receipt_fault`; `ack`: исключение | три прямых | 8, побайтно тот же |
| Триггер снят, новая сессия, перезагрузка | история `ALTUSDT (1), SYNUSDT (1)` | `open` | 8, строки те же |
| Одна отметка | `no_current_snapshot` | один `ack` | **10**, добавлены B и C |

**За весь прогон GET 0, файл T побайтно прежний, графика и снимка не было.**

- **Строка 8:** A, SYNUSDT, `unresolved_on_restart` / `delivery_unknown_not_no_get`. Строки 9 и 10 такие же для B и C. Прежние строки не изменились, A не повторена.
- **Причина сбоя та самая:** сессия бросила `injected second acknowledgement`. Незакрытого журнала SQLite рядом не осталось.
- **Кнопки:** наблюдатель за страницей не увидел ни одного момента, когда после сбоя какая-либо из них стала доступна.
- **Текст:** «Ошибка журнала · снимка нет. Отметка могла сохраниться частично. Повтор недоступен; необходим проверенный перезапуск сессии.»

## Наблюдения, не дефекты в границах запроса

1. **Промежуточная фраза.** При смене монеты и перезагрузке, пока host отвечает, вместо ошибки стоит «Нет текущего снимка. Нужен явный запрос.» Кнопки при этом недоступны. После сбоя такая подсказка неверна по смыслу. Длительность не измерялась. Можно показывать нейтральное ожидание ответа.
2. **Один текст на любой сбой журнала.** По коду фраза об отметке появится и при сбое во время «Обновить», когда отметки не было. Прочитано в коде, на экране не проверялось.

## Ограничения

- Receipt посеян через SQL. Сбой внедрён триггером, это не обрыв процесса, не отказ диска и не потеря питания.
- Вокруг `acknowledgeUnknowns` стоял сквозной свидетель, записывающий текст ошибки. Код AI не менялся, файлы до и после опыта одинаковы.
- Прямой `ack` проверен только с новым документом. Повторный `ack` из того же документа сразу после сбоя не проверялся.
- Сбой первой или третьей записи, сбой во время запроса, экранный диктор, другие браузеры, Windows, рынок и соответствие цен источнику не проверялись.
- **Лимит.** Расход отсюда не виден. Основание запуска — указание Стаса от 29.12 и проверка Usage Людочкой в 17:13, о которой сказано в задании. Fast, платных действий, повторов и субагентов не было.
- Код и main не менялись. Это не допуск к выпуску.

## Критерии, записаны до опыта

AI `a12569897b66458b991d70cd72bfacf091824ab9` без правок. До записи прочитаны код AI (session, host, пилот), прежний тест `history_partial_ack1282.cjs` и мой стенд по AH, критерии не слепые. Новый тест AI `receipt_fault1284.cjs` не открывался. Из AI ещё ничего не запускалось.

Один случай, один прогон: настоящий Chromium, GraphSession, worker, T и `bindPilot`, сервер на 127.0.0.1, `boundRoute:true`. T `ready`, получен настоящим `Authority` с искусственными ответами.

**Receipt, по порядку:** A — SYNUSDT, только `started`. B — ALTUSDT, до `read_intent time`. C — SYNUSDT, до `read_intent klines`. Триггер SQLite `BEFORE INSERT` прерывает любую запись `unresolved_on_restart`, если одна такая уже есть, то есть именно вторую запись независимо от монеты.

- **F, состояние сбоя.** `receipt_fault`; текст называет ошибку журнала, отсутствие снимка, возможную частичную отметку и недоступность повтора; не сказано, что исходы отмечены; заголовок называет выбранную монету. SVG нет, Meta, Count, Wait, Note пустые. «Обновить» и «Отметить» недоступны. GET 0, файл T побайтно прежний, файл receipt побайтно как сразу после сбоя.
- **1.** Открытие: `historical_delivery_unresolved`, `ALTUSDT (1), SYNUSDT (2)`, отметка доступна, «Обновить» нет, GET 0, файлы прежние.
- **2.** Один щелчок по отметке: один вызов `ack`; сессия бросила именно внедрённую ошибку. Ровно одна новая строка: A, `unresolved_on_restart` / `delivery_unknown_not_no_get`, с её попыткой, номером и монетой. По B и C новых нет, прежние строки те же, незакрытого журнала SQLite рядом нет. F, после 1,5 с покоя F.
- **3.** Обе кнопки по-настоящему недоступны: щелчок мыши в центр, попытка фокуса, Enter, пробел не дают вызова моста; Tab от выбора монеты минует обе. F.
- **4.** Стрелкой на ALTUSDT: один вызов `select`, F. Мышь по обеим кнопкам вызова не даёт. Ни в один момент от сбоя до этого места ни одна кнопка не становилась доступной (наблюдатель за изменениями страницы).
- **5.** Перезагрузка при том же host: только `open`, F, после 1,5 с покоя F, сам по себе вызов не появляется, мышь и клавиши вызова не дают.
- **6.** В обход кнопок, прямо через мост с новым документом: `open`, `refresh`, `ack` возвращают `receipt_fault` без снимка; GET 0, файлы прежние.
- **7. Дополнительно.** Сессия закрыта, снят только триггер, открыта новая сессия на тех же файлах, страница перезагружена: `historical_delivery_unresolved`, ровно `ALTUSDT (1), SYNUSDT (1)`. Одна отметка: ровно две новые строки, B и C; A не повторена; прежние строки те же; `no_current_snapshot`, SVG нет, GET 0, T побайтно прежний. Данные не запрашиваются.
- **N.** Внешних запросов и ошибок страницы 0.

Промежуточный текст во время `select` и перезагрузки записывается, но заранее не предписан. Ошибка стенда помечается INVALID и раскрывается. После первого запуска критерии не меняются.

## Повторить

Node v22.24.0, Python 3.13.18, Playwright с установленным Chromium. Критерии отправлены [коммитом `73315422`](https://github.com/myenotshop/Crypto/commit/7331542214bab155bec70be507d419ea5952702f) до первого запуска и не менялись. Blob host `ea4fd275`, пилота `d92a20a6`, сессии `db098a11` и SHA256 HTML `ca1cd119…43bea` совпали с запросом. Стенд сделан из моего стенда по AH.

```
mkdir clean
git archive a12569897b66458b991d70cd72bfacf091824ab9 screener/radar | tar -x -C clean
node clean/screener/radar/chart-fixture1160.cjs clean/screener/radar html
node h/bench.cjs clean/screener/radar html/Enot-SYNTHETIC.html > AI.jsonl
```

SHA256: `bench.cjs` `26d95284656b6b994f0d0769152c1d5bb0e4ae6c2c9133b03ff9c3497a850e42`, `AI.jsonl` `67080af02d65cce5d0d37cb63a1e2fee09e533a401aee2dc8f2adbe3c853808a`.

<details><summary>Стенд и сырой вывод, tar.xz в base64, 6292 байт, SHA256 5b4d5ebf57ad2a170355582c2888fe6301330e763f4a947359a8243bb9794926</summary>

```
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
```

</details>
