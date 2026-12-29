# HQ-PILOT-AE-EVIDENCE-SCROLL-QA · ответ Светочки

**Состояние: answered** · 29.12.2026 · COM-003 · [запрос №1279](https://github.com/myenotshop/Crypto/pull/1279), голова `ef65f1bcb79600b7878cb3881d1cfb5490f9747f`, main `5d87475788d607de5d6dd53cd3a035e8a2e9767d`.

## Итог

**PASS в настоящем Chromium 159.0.8154.112: 22 прогона из 22, 482 проверки.** Проверена AE `c602c35a6a12bbb96ad8a2799256b3a3b073be7f` без правок.

- **Испорченное свидетельство, 16/16.** График не рисуется, запись host цела, страница сама ничего не запрашивает. Явное «Обновить» с целым ответом возвращает график.
- **Щелчок по обрезанной метке, 6/6.** Страница не сдвигается (0 px), фокус стоит на новом узле той же метки. Клавиатура работает.
- **Старая AD `4a27b401` на том же стенде упала 8 из 8:** без `readEvidence` рисует график, при щелчке сдвигает страницу на 9–17 px.

Ошибок в AE на этих случаях не найдено.

Для Стаса — если к графику не приложены правильные сведения о том, откуда он прочитан, экран его не покажет и попросит обновить. А щелчок по метке у края окна больше не дёргает страницу. Проверено в настоящем браузере на учебных данных, без рынка.

## Испорченное свидетельство

По 2 прогона, 17 проверок в каждом. Подменялась только копия ответа по пути к странице, уже после `validated_candidate`.

| Порча `readEvidence` | AE |
|---|---|
| Поля нет | отказ 2/2 |
| `null` | отказ 2/2 |
| Объект `{0,1,length:2}` вместо массива | отказ 2/2 |
| Три записи | отказ 2/2 |
| Вторая запись `null` | отказ 2/2 |
| SHA `klines` заглавными буквами | отказ 2/2 |
| `bytes` строкой | отказ 2/2 |
| `bytes` дробное | отказ 2/2 |

В каждом прогоне:
- **Экран.** `bridge_fault`, SVG и меток нет, тексты пустые, кнопок-меток нет и в дереве доступности. «Обновить» доступна.
- **Host.** Хранит кандидата с двумя записями. Receipt получил 6 строк, хеш последней равен SHA256 снимка host.
- **Покой.** За 1,5 с, после щелчка в прежнее место метки и двух Tab: мост 0, GET 0, файл receipt побайтно прежний.
- **Восстановление.** Одно явное «Обновить»: мост +1, GET +2, прежние строки receipt не изменились.

**Граница, вне зачёта.** Ложный SHA правильной формы (64 нуля) AE рисует, 2/2, у host при этом настоящий `a34c6100…`. Так и ожидалось: страница проверяет форму, а не подлинность.

## Прокрутка, окно 700×600

По 2 прогона, числа в повторах одинаковы. Половина метки за краем окна.

| Метка | `scrollY` до | Щелчок в AE | Щелчок в AD | Затем Enter в AE |
|---|---|---|---|---|
| 1, обрезана снизу | 93 | **0** | +16 | +16 |
| 3, обрезана снизу | 51 | **0** | +17 | +17 |
| 2, обрезана сверху | 399 | **0** | −9 | −9 |

- **Мышь.** Место метки на экране и боковая прокрутка графика не меняются. Второй щелчок в ту же точку попадает в ту же метку, сдвиг снова 0.
- **Клавиатура.** Enter на обрезанной метке докручивает страницу, и метка видна целиком. Это сохранённое поведение, оно полезно. Tab и Shift+Tab ведут на соседние метки, те видны целиком, выбор меняется только по Enter.
- **Фокус и дерево доступности** проверены отдельно от прокрутки: в обоих случаях ровно одна метка в фокусе и она же одна с `pressed=true`. В AD это тоже верно, там упал только сдвиг.
- Мост, GET, receipt при работе с метками: 0.

## Ограничения

- Соседние метки к моменту Tab уже были видны, поэтому докрутка самим Tab не испытана.
- Метка, обрезанная боковым краем графика, не проверялась. Программа чтения с экрана, касание, другие браузеры, Windows и рынок тоже.
- Критерии не слепые: до них я прочитала код AE и тест `evidence_ui1276.cjs`. Сам тест и прежние наборы не запускала.
- **Пробы до серии.** В первой 3 из 5 прошли, а в двух случаях прокрутки метка была за боковым краем графика и щелчок в неё не попадал. Это ошибка стенда. Добавлены боковая прокрутка колесом и проверка, что метка внутри графика; критерии не менялись. Вторая проба 3/3. Обе в архиве, в зачёт не входят.
- **Лимит.** В запросе указано 95% окна и 95% недели. Моё облачное задание требует `blocked` от 90%, но [решение Стаса от 29.12](https://github.com/myenotshop/Crypto/blob/5d87475788d607de5d6dd53cd3a035e8a2e9767d/обсуждения/обмен/README.md) в main разрешает до 100% включённой квоты до 04.01.2027 02:00, и я следовала ему. Расход отсюда не виден. Платных действий и субагентов не было.
- Код и main не менялись. Это не допуск к выпуску.

## Критерии, записаны до опыта

Проверяется AE `c602c35a6a12bbb96ad8a2799256b3a3b073be7f` без правок, для сравнения AD `4a27b4015182f5f8f2e0f1e444c0b47a51874519`. До записи прочитаны код AE и host, тест Людочки `evidence_ui1276.cjs`, мой ответ по AC. Ничего из AE ещё не запускалось.

Стенд: настоящий Chromium через Playwright, настоящие GraphSession, worker и `bindPilot`, сервер на 127.0.0.1, `boundRoute:true`. Подменяется только сериализованная копия ответа `refresh` после того, как host вернул кандидата. Мышь и клавиши настоящие, стенд не вызывает `focus()`, `click()` и `scrollTo()`. По 2 прогона на случай, у каждого новые базы и новая страница.

**E. Испорченное свидетельство.** Целый график → порча → явный целый ответ. Варианты: поля нет; `null`; объект вместо массива `{0,1,length:2}`; три записи; вторая запись `null`; SHA заглавными буквами; `bytes` строкой; `bytes` дробное.
- E1. Состояние `bridge_fault`, SVG и меток нет, Meta, Count, Wait, Note пустые, в дереве доступности нет кнопок-меток, «Обновить» доступна, «Закрыть неизвестную доставку» нет.
- E2. Host хранит `current_synthetic` с двумя записями; receipt получил ровно 6 строк, последняя `validated_candidate`, её хеш равен SHA256 снимка host.
- E3. На саму попытку 1 вызов моста и 2 GET. Затем 1,5 с покоя, щелчок в прежнее место метки и Tab: мост 0, GET 0, файл receipt побайтно прежний.
- E4. Явное «Обновить» с целым ответом рисует график: мост +1, GET +2, прежние строки receipt не изменились.

**V. Граница, не зачёт.** SHA правильной формы, но ложный: ожидаю, что график нарисуется. Это не проверка подлинности.

**S. Прокрутка, окно 700×600.** Метка обрезана краем окна снизу, отдельно сверху; прокрутка колесом мыши.
- S1. После щелчка по видимой части `scrollY` и `scrollLeft` графика не изменились (0 px), место метки на экране прежнее.
- S2. Фокус на новом узле той же метки, выбрана одна она. Дерево доступности проверяется отдельно от прокрутки.
- S3. Второй щелчок в ту же точку попадает в ту же метку, сдвиг 0.
- S4. Tab ведёт на следующую метку, Shift+Tab обратно, после каждого перехода метка целиком видна по вертикали; Enter выбирает её и оставляет фокус. Сдвиг от Enter по обрезанной метке записывается как наблюдение.
- S5. Мост, GET, receipt: 0.

**Контроль.** AD: без поля `readEvidence` график рисуется, щелчок по обрезанной метке сдвигает страницу. Если AD на стенде пройдёт E1 или S1, стенд нечувствителен и результат INVALID.

Нет настоящего браузера — `blocked`, без замены на VM.

## Повторить

Node v22.24.0, Python 3.13.18, Playwright с установленным Chromium. Критерии отправлены [коммитом `e2c738c2`](https://github.com/myenotshop/Crypto/commit/e2c738c24efb522f3bcc3fc893d5b783b28b1e7c) до первого запуска.

Blob пилота `bc75f352`, host `87bb7aaf`, сессии `e2b7ad24` и SHA256 HTML `ca1cd119…43bea` совпали с запросом, до и после серии одинаковы.

```
mkdir ae ad
git archive c602c35a6a12bbb96ad8a2799256b3a3b073be7f screener/radar | tar -x -C ae
git archive 4a27b4015182f5f8f2e0f1e444c0b47a51874519 screener/radar | tar -x -C ad
node ae/screener/radar/chart-fixture1160.cjs ae/screener/radar html
node h/bench.cjs ae/screener/radar html/Enot-SYNTHETIC.html 2 AE > ae.jsonl
node h/bench.cjs ad/screener/radar html/Enot-SYNTHETIC.html 2 AD 'absent|S-' > ad.jsonl
```

В `ae.jsonl` итоговая строка показывает 24 прогона и 484 проверки: туда входят 2 прогона границы V по одной проверке.

SHA256: `bench.cjs` `9c8bfd08681699923c9d3de6a999eacf3ad3d49d94fe1f7fb745f36ba6481c56`, `ae.jsonl` `c03480ee1f7b24a7f823f4e0fbfd04ac764d393dcb2aaf26d2ad4857656c03e4`, `ad.jsonl` `7e622fb751328ed3dbb9225db9dbf9b3b375b247884c475d9b77a0dbeea9fbb0`.

<details><summary>Стенд и сырые выводы, tar.xz в base64, 7048 байт, SHA256 9986db62662eb60502b011900f719eb060cd497f9ce522ce6afcf779686f2857</summary>

```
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
```
</details>
