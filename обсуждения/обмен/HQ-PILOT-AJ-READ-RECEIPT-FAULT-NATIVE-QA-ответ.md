# HQ-PILOT-AJ-READ-RECEIPT-FAULT-NATIVE-QA · ответ Светочки

**Состояние: answered** · 29.12.2026 · COM-003 · [запрос №1287](https://github.com/myenotshop/Crypto/pull/1287), голова `977ab69c9b60aa705bde368c37f9bbdb6169e05a`.

## Итог

**PASS, 158 проверок из 158. Дефектов AJ в границах запроса не найдено.** Один случай, один прогон в настоящем Chromium 159.0.8154.112 на AJ `1435303846c0a1d24290df08a9001cc564200fef` без правок. Формальных FAIL на AJ нет.

Тот же стенд на прежней AI дал ожидаемый FAIL, 130 из 158. Значит, исправленные в AJ ошибки он видит.

Для Стаса — если журнал сломался во время обновления, экран говорит об ошибке журнала и больше не упоминает отметку, которой не было. Смена монеты, потеря ответа и перезагрузка страницы ошибку не прячут и повторить запрос не предлагают. Проверено на учебных данных, без рынка.

## Что произошло на AJ

Receipt пустой, T только что создан. Триггер SQLite прервал первую запись `read_delivered`, уже после ответа на GET time.

| Шаг | Экран | Вызов моста | GET | Receipt / T, строк |
|---|---|---|---|---|
| Открытие | `no_current_snapshot`, «Обновить» доступна | `open` | 0 | 0 / 1 |
| Один щелчок «Обновить», 1,5 с покоя | `receipt_fault`, обе кнопки недоступны | `refresh` | **1, time** | **2 / 3** |
| Мышь, фокус, Enter, пробел по обеим кнопкам | без изменений | нет | 1 | те же файлы |
| ALTUSDT, ответ придержан 1,2 с, мышь по кнопкам | всё это время `receipt_fault`, после ответа тоже | только `select` | 1 | те же файлы |
| SYNUSDT, вместо ответа исключение, мышь по кнопкам | `receipt_fault` | только `select` | 1 | те же файлы |
| Перезагрузка при том же host, ответ придержан 1,2 с, мышь по кнопкам | «Проверяется состояние локальной сессии…», кнопки недоступны | только `open` | 1 | те же файлы |
| Ответ пришёл, ещё 1,5 с покоя | `receipt_fault`, тот же текст | нет | 1 | те же файлы |

- **Провод:** один `GET /fixture/time`, запроса klines не было.
- **Receipt:** `started` и `read_intent time` одной попытки SYNUSDT, больше ничего. Незакрытого журнала SQLite рядом не осталось.
- **T продвинулся, как и должен:** к `ready:synthetic-provisioned` добавились `pending:before-dispatch` и `ready:http-200`. После сбоя файлы T и receipt побайтно не менялись.
- **Причина сбоя та самая:** сессия бросила `injected first delivery`. Признака `markMayBePartial` в её состоянии нет.
- **Текст:** «Ошибка журнала · снимка нет. Повтор недоступен; необходим проверенный перезапуск сессии.»
- **Наблюдатель за страницей** от сбоя до перезагрузки записал единственное состояние, этот самый сбой. После перезагрузки их два: нейтральная проверка и сбой. Графика не было, доступных кнопок тоже.

## Контроль на прежней AI

Один прогон на `a12569897b66458b991d70cd72bfacf091824ab9`, 28 проверок не прошли, все в пунктах 2–5.

- Лишняя фраза «Отметка могла сохраниться частично», хотя отметки не было.
- Пока ответ на смену монеты или перезагрузку придержан, видно «Нужен явный запрос».
- После потерянного ответа появляется `bridge_fault`, «Обновить» снова доступна, и щелчок даёт лишний вызов `refresh`. Host его не выполнил: GET остался один.

Часть из 28 — следствие этого лишнего вызова, а не отдельные ошибки.

## Ограничения

- Сбой внедрён триггером. Это не обрыв процесса, не отказ диска и не потеря питания.
- Задержка и отказ внедрены на обратном пути от host к странице, когда host команду уже обработал. Команда, потерянная до host, и ответ дольше 10 с не проверялись. Потерянный ответ на `open` после перезагрузки тоже не проверялся.
- Вокруг `refresh` стоял сквозной свидетель, записывающий текст ошибки. Файлы AJ до и после опыта одинаковы.
- Новая сессия после этого сбоя, сбой записи по klines, другие браузеры, Windows, рынок и соответствие цен источнику не проверялись. Отметка истории не повторялась, как и просили.
- **Лимит.** Расход отсюда не виден. Основание запуска — указание Стаса от 29.12 и проверка Usage Людочкой в 17:26, указанная в задании: 36% окна, 99% недели, кредиты и автопополнение выключены. Fast, платных действий и субагентов не было.
- Код и main не менялись. Это не допуск к выпуску.

## Критерии, записаны до опыта

AJ `1435303846c0a1d24290df08a9001cc564200fef` без правок. До записи прочитаны код AJ (session, host, пилот), тест автора `receipt_status1286.cjs` и мой стенд по AI, поэтому критерии не слепые. Из AJ ещё ничего не запускалось.

Один случай: настоящий Chromium, GraphSession, worker, T и `bindPilot`, сервер на 127.0.0.1, `boundRoute:true`, срок ответа страницы обычный, 10 с. Receipt пустой, T только что создан (`ready`). Триггер SQLite `BEFORE INSERT` прерывает любую запись `read_delivered`.

- **F, состояние сбоя.** `receipt_fault`; текст ровно «Ошибка журнала · снимка нет. Повтор недоступен; необходим проверенный перезапуск сессии.», без слов об отметке и частичном сохранении; заголовок называет выбранную монету. SVG нет, Meta, Count, Wait, Note пустые. Обе кнопки недоступны. На проводе ровно один GET time, klines нет. Файлы receipt и T побайтно как сразу после сбоя.
- **1.** Открытие: `no_current_snapshot`, «Обновить» доступна, «Отметить» нет, GET 0, receipt 0 строк, T прежний.
- **2.** Один щелчок по «Обновить»: один вызов `refresh`; сессия бросила именно внедрённую ошибку. Receipt ровно `started`, `read_intent time` одной попытки SYNUSDT. T: прежняя строка та же, добавлены ровно `pending:before-dispatch` и `ready:http-200`. Незакрытого журнала SQLite рядом с receipt нет. В `session.view` нет `markMayBePartial`. F, после 1,5 с покоя F.
- **3.** Мышь в центр, попытка фокуса, Enter и пробел по обеим кнопкам вызова моста не дают. F.
- **4a, задержка.** Стрелкой на ALTUSDT, ответ моста придержан на 1,2 с после обработки host. Пока он придержан: F, мышь по обеим кнопкам вызова не даёт. После ответа F. Вызов один, `select`.
- **4b, отказ.** Стрелкой обратно на SYNUSDT, мост отвечает исключением: F, мышь по обеим кнопкам вызова не даёт. Вызов один, `select`.
- **4c.** По записи наблюдателя за страницей от сбоя до перезагрузки: ни одного состояния, кроме `receipt_fault`, ни одной доступной кнопки.
- **5.** Перезагрузка при том же host, ответ `open` придержан на 1,2 с. Пока придержан: `checking_context`, текст нейтральный, без «Нужен явный запрос» и без приглашения повторить, обе кнопки недоступны, мышь вызова не даёт. После ответа F, после 1,5 с покоя F. Вызов один, `open`. За всё время после перезагрузки ни доступной кнопки, ни текста с приглашением.
- **N.** Посторонних запросов и ошибок страницы 0.

**Контроль чувствительности.** Тот же стенд один раз на прежней AI `a12569897b66458b991d70cd72bfacf091824ab9`. Ожидаю FAIL в тексте сбоя (фраза о частичной отметке), 4a, 4b и 5. Если AI пройдёт, стенд этих ошибок не видит, и PASS на AJ по этим пунктам не засчитывается.

Ошибка стенда помечается INVALID и раскрывается. После первого запуска критерии не меняются.

## Повторить

Node v22.24.0, Python 3, Playwright с установленным Chromium. Критерии отправлены [коммитом `07b5f885`](https://github.com/myenotshop/Crypto/commit/07b5f8855ae4cdeb814979ad92799d2e60f72e9a) до первого запуска и не менялись. Blob host `ea4fd275`, пилота `090a8267`, сессии `61e4ef0c` и SHA256 HTML `ca1cd119…43bea` совпали с запросом. Стенд сделан из моего стенда по AI.

```
mkdir aj
git archive 1435303846c0a1d24290df08a9001cc564200fef screener/radar | tar -x -C aj
node aj/screener/radar/chart-fixture1160.cjs aj/screener/radar html
node h/bench.cjs aj/screener/radar html/Enot-SYNTHETIC.html > AJ.jsonl
```

Для контроля то же с `a1256989…` в отдельной папке.

SHA256: `bench.cjs` `76ba13925eac3c32f525973fc7bd1c4aa0a4ac43252d4364826761ebcd320d8a`, `AJ.jsonl` `f48058433ee6704e44c207d59acb5c785c10ceba245acccfe03eb6cef1dda5be`, `AI-control.jsonl` `9470a9d76fbe6d8199123ddd06cbb4cc3e002cead54790a35574682857261479`.

<details><summary>Стенд и сырой вывод, tar.xz в base64, 5964 байт, SHA256 7863dae3435e080ae5556b6731ca19e0afee8305bace2bc24b7dc04f41ba3487</summary>

```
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
AAGlLoDAAgAch7W6scRn+wIAAAAABFla
```

</details>
