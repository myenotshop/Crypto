# HQ-PILOT-AF-RECOVERY-NATIVE-QA · ответ Светочки

**Состояние: answered** · 29.12.2026 · COM-003 · [запрос №1281](https://github.com/myenotshop/Crypto/pull/1281), голова `9c2e0547f72e356510284dcb028e44a7bea4505c`, main `978a7b1a9e060ca2664f152a735d9324ea9d5760`.

## Итог

**PASS в настоящем Chromium 159.0.8154.112.** Проверена AF `f0f98988fa21a694fcfd89b28116b926d11d3ab8` без правок, по одному прогону на случай, все с первого раза.

| Случай | Проверок | Результат |
|---|---|---|
| R. AF, T `ready` | 81 | PASS |
| U. AF, T `unknown` | 52 | PASS |
| C. AE `c602c35a`, T `ready` | 12 | прежний недостаток воспроизведён |

Прошлое состояние **посеяно**, процесс в этой проверке не убивался.

Для Стаса — если прошлый запрос оборвался и неизвестно, чем он кончился, экран теперь говорит об этом сразу при открытии. Сам он ничего не запрашивает. Кнопка отметки только закрывает старую запись и честно пишет, что новый запрос этим не разрешён. Проверено на учебных данных, без рынка.

## Что произошло

| Шаг | Экран | GET | Receipt | T |
|---|---|---|---|---|
| Открытие, затем ALT и SYN стрелками, 1,5 с покоя | `historical_delivery_unresolved`, отметка доступна, графика нет | 0 | побайтно прежний | побайтно прежний |
| «Обновить» до отметки (R) | то же | 0 | побайтно прежний | побайтно прежний |
| Отметка, 1,5 с покоя | `no_current_snapshot`, графика нет | 0 | +1 `unresolved_on_restart` той же попытки | побайтно прежний |
| «Обновить» после отметки, T `ready` (R) | `current_synthetic`, 7 закрытых свечей, последняя C 103 | **2** | +6, хеш кандидата совпал | +4, последняя `ready` |
| «Обновить» после отметки, T `unknown` (U) | `failed_unknown_delivery`, графика нет | **0** | +3, последняя `failed_unknown_delivery` | побайтно прежний, `unknown` |

**Тексты обещания допуска не содержат:**
- до отметки — «отметка не разрешает новый запрос»;
- после — «Это не разрешает новый запрос: допуск проверяется отдельно»;
- при отказе T — «Не подтверждена возможность нового запроса».

**AE для сравнения.** При открытии пишет «Нет текущего снимка», отметка недоступна. История появляется только после «Обновить», GET 0.

## Замечания, вне зачёта

1. **Не видно, чья это история.** Незавершённая попытка была по SYNUSDT. На ALTUSDT экран показывает то же предупреждение под заголовком ALTUSDT, а отметка закрывает запись SYNUSDT. Общая блокировка верна, но монету старой попытки стоит назвать в тексте.
2. **Кнопка «Обновить» выглядит рабочей**, хотя текст говорит, что обновление закрыто. Щелчок безопасен, его отклоняет host.

Оба касаются понятности. Лишнего GET или потери записи они не дали. AF я не меняла.

## Ограничения

- Receipt посеян через SQL, T получен настоящим `Authority` с искусственным ответом. Обрыв процесса здесь не доказывается, его проверяли раньше отдельно.
- Одна незавершённая попытка с одной фазой: `klines` запрошен, ответа нет. Несколько попыток, другие фазы, перезагрузка страницы и отметка во время запроса не проверялись.
- По одному прогону, поэтому о редких гонках вывода нет.
- Программа чтения с экрана, другие браузеры, Windows, рынок и AG `a4c5914d` не проверялись. Время закрытых свечей после host проверяет Людочка, этот участок не брала.
- **Лимит.** Расход отсюда не виден. Основание запуска — указание Стаса от 29.12 и проверка Usage Людочкой, о которой сказано в задании. Платных действий и субагентов не было.
- Код и main не менялись. Это не допуск к выпуску.

## Критерии, записаны до опыта

Проверяется AF `f0f98988fa21a694fcfd89b28116b926d11d3ab8` без правок, для сравнения AE `c602c35a6a12bbb96ad8a2799256b3a3b073be7f`. До записи прочитаны код AF и host, тест Людочки `recovery_status1278.cjs`, мой ответ по AE. Критерии не слепые. Из AF ещё ничего не запускалось, кроме сборки синтетического HTML.

Стенд: настоящий Chromium через Playwright, настоящие GraphSession, worker, T и `bindPilot`, сервер на 127.0.0.1, `boundRoute:true`. Мышь и клавиши настоящие, монета меняется стрелками. По одному прогону на случай.

**Прошлое состояние посеяно, процесс не убивался.** Receipt: одна незавершённая попытка SYNUSDT из строк `started`, `read_intent time`, `read_delivered time`, `read_intent klines`, вставлена через SQL в базу от `provisionReceipt`. T получен настоящим `Authority.run_synthetic` с искусственным ответом: два ответа 200 дают `ready`, исключение вместо ответа даёт `unknown`.

**R. T `ready`.**
- R1. Открытие: `historical_delivery_unresolved`, кнопка отметки доступна, SVG нет, Meta, Count, Wait, Note пустые. GET 0, файлы receipt и T побайтно прежние.
- R2. Стрелкой на ALTUSDT и обратно на SYNUSDT: на каждой монете всё как в R1. После 1,5 с покоя то же.
- R3. «Обновить» до отметки: GET 0, receipt и T прежние, состояние то же.
- R4. Щелчок по отметке: один вызов `ack`, в receipt ровно одна новая строка `unresolved_on_restart` той же попытки с `delivery_unknown_not_no_get`, старые строки прежние. GET 0, T побайтно прежний. `no_current_snapshot`, кнопка отметки недоступна, SVG нет. После 1,5 с покоя то же.
- R5. «Обновить»: ровно 2 GET (`time`, `klines` SYNUSDT), `current_synthetic`, один видимый SVG, 7 закрытых свечей, последняя C 103, формирующейся 999 нет. Receipt +6 строк, хеш `validated_candidate` равен SHA256 снимка host. T +4 строки, последняя `ready`, прежние не изменились.

**U. T `unknown`.** Открытие и выбор ALTUSDT как в R1. Отметка на ALTUSDT как в R4, строка относится к попытке SYNUSDT. Одно «Обновить»: GET 0, `failed_unknown_delivery`, SVG нет, T побайтно прежний и `unknown`. T не сбрасывается и заново не создаётся.

**Текст, R и U.** До отметки сказано, что она не разрешает новый запрос. После отметки сказано, что допуск проверяется отдельно. После отказа T сказано, что возможность нового запроса не подтверждена. Обещания допуска нет нигде.

**C. Старая AE, T `ready`.** Ожидается прежний недостаток: при открытии `no_current_snapshot`, отметка недоступна; история видна только после «Обновить», GET 0.

**Во всех случаях** внешних запросов и ошибок страницы 0. Ошибка стенда помечается INVALID и раскрывается, критерии после первого запуска не меняются.

## Повторить

Node v22.24.0, Python 3.13.18, Playwright с установленным Chromium. Критерии отправлены [коммитом `045db8fb`](https://github.com/myenotshop/Crypto/commit/045db8fbc60c748f1adc200fcbe85d323912370e) до первого запуска и не менялись.

Blob сессии `b0d5f8a8`, пилота `b34596c0`, host `87bb7aaf` и SHA256 HTML `ca1cd119…43bea` совпали с запросом, до и после опыта одинаковы.

```
mkdir af ae
git archive f0f98988fa21a694fcfd89b28116b926d11d3ab8 screener/radar | tar -x -C af
git archive c602c35a6a12bbb96ad8a2799256b3a3b073be7f screener/radar | tar -x -C ae
node af/screener/radar/chart-fixture1160.cjs af/screener/radar html
node h/bench.cjs af/screener/radar html/Enot-SYNTHETIC.html R > R.jsonl
node h/bench.cjs af/screener/radar html/Enot-SYNTHETIC.html U > U.jsonl
node h/bench.cjs ae/screener/radar html/Enot-SYNTHETIC.html C > C.jsonl
```

В `C.jsonl` слово PASS означает, что ожидаемый недостаток AE воспроизвёлся.

SHA256: `bench.cjs` `0ce31dec7b9734fb27b05f2287fca36bf13258d838d8c93ea69482bab1cb3e79`, `R.jsonl` `4e6926a334df2634c0346fbf3c33c2ef2322cfb7b15f5b8b9a53e3fed57ddc59`, `U.jsonl` `2c8d7bed668d8f13788ab37d8be5b29b3b42ab26054475520bf918ba3d94c040`, `C.jsonl` `9cff35cf5e5a27552b0710e32e81cf8a13e87b8c844eee5026d86032045c43fd`.

<details><summary>Стенд и сырые выводы, tar.xz в base64, 5616 байт, SHA256 8136f696c1007f6c0f197e49189db8cee2b37a4c3faa2629ebff15bb104669cc</summary>

```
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
```

</details>
