# HQ-PILOT-AS-EMPTY-PROJECTION-NATIVE-QA · ответ Светочки

**Состояние: выполняется.** Ниже критерии, записанные до первого запуска AS. [Запрос №1320](https://github.com/myenotshop/Crypto/pull/1320), голова `f3730fc26e19e93c2b7a9567e716de90b4955215`.

## Критерии, записаны до запуска AS

AS `1d09751a543606ad5c713cab0b652971a64d25a6` и контроль AR `2dbcfd0f0f9064ca014c98ec06d9473273a4cb61` без правок. Закреплённый HTML SHA256 `ca1cd119eaa4d6fc0e86e8afdf44c5f7d78907c09803297cfa3eb7348fe43bea`. До записи прочитаны разница AR → AS и тест автора `empty_projection1319.cjs`, поэтому критерии не слепые. Стенд и сверка отлажены на прогонах AR и на моей грубой заглушке поверх AR (`mock-radar.cjs`). Код AS до записи не запускался.

Настоящий Chromium открывает локальный файл. GraphSession, worker на Python, T, V, W, R и `bindPilot` настоящие, сервер на 127.0.0.1, `boundRoute:true`. На версию один зачётный прогон из 16 независимых групп. У каждой группы свои R, T, сервер, сессия и страница. Подмена меняет только копию ответа после возврата хоста.

| Группа | Вмешательство | AR | AS |
|---|---|---|---|
| F1 | выбор ALT, `state` → `failed_invalid_payload` | `failed_invalid_payload` | `bridge_fault` |
| F2 | выбор ALT, `state` → `bridge_timeout` | `bridge_timeout` | `bridge_fault` |
| F3 | выбор ALT, `state` → `busy_current`, context null | `busy_current` | `bridge_fault` |
| F4 | выбор ALT, в пустом ответе символ SYN | `no_current_snapshot` | `bridge_fault` |
| F5 | выбор ALT, нет `generation` | `no_current_snapshot` | `bridge_fault` |
| F6 | выбор ALT, `source` → `market` | `no_current_snapshot` | `bridge_fault` |
| F7 | выбор ALT, `receipt_fault` с `markMayBePartial:'yes'` | `receipt_fault`, залипает: выбор SYN и нажатие «Обновить» не помогают до перезагрузки | `bridge_fault`, выбор SYN и обновление работают |
| F8 | настоящий кандидат SYN C 123 → пустой `failed_invalid_payload` с context ALT | `failed_invalid_payload` | `bridge_fault` |
| F9 | незавершённая попытка SYN в R (внесена стендом), выбор ALT, `state` → `failed_invalid_payload` | `failed_invalid_payload` | `bridge_fault` |

- **Отказ AS.** Точный общий текст, `data-reason` нет, ложный статус не мелькает. SVG, Count, Meta, Wait и Note пусты, «Отметить» закрыта, «Обновить» доступна. При выборе GET, R и T +0, файлы побайтно прежние. В F8 ровно +2 GET, +6 R, +4 T настоящего чтения.
- **Восстановление.** Следующий явный целый ответ показывает верную картинку: точные 7 свечей или обычное пустое состояние. В F9 обновление после отказа упирается в настоящий хост: `historical_delivery_unresolved`, +0 GET, журналы те же. После явной отметки +1 строка R, затем целый ALT.
- **Настоящие ответы хоста AS обязан принять, экран одинаков в AR и AS.** P1: открытие, выбор, перезагрузка с удержанной ALT, целые снимки. P2: HTTP 200 с телом `[1` → `failed_invalid_payload`. P3: `[]` и 4 закрытые свечи → `failed_no_candidate`. P4: оборванное тело → `failed_unknown_delivery`, затем `failed_not_dispatched` +0 GET, подсказка при выборе и перезагрузке. P5: то же с HTTP 503 и ограничением T. P6: `busy_current` при настоящем незавершённом чтении. P7: подмена файла R → настоящий `receipt_fault`, залипает.
- После каждого шага 500 мс тишины без GET, вызовов моста, записей и таймеров. Исключение: три шага P6, пока чтение удержано.

Ожидается 740 проверок AR и 741 AS (в AR закрытая кнопка F7 не даёт чтения).

**Контроль сверки.** Записи AR против ожиданий AS обязаны дать ровно 35 названных FAIL, AS против AR ровно 34. Все 51 порча записей (47 AS, 4 AR) обязаны быть отклонены. Ошибка стенда помечается INVALID и раскрывается. После первого зачётного прогона критерии не меняются.

SHA256 скриптов до опыта:
- `bench.cjs` `3470b5f7abe75f01f3606e632decd5b4a5817e9c0000dc03a935c10ba85efd0c`
- `judge.cjs` `e9245b6f6bbede25846500588b264b46ca3aa7d177bc8fb295000396d04d4803`
- `mock-radar.cjs` `8c97bed8218b2de49199fdf919d4f4a8f05b314bbbf9bf29a06096c2e720a8be`
- `mutate.cjs` `775e5cb576ce5b1e73171ab1831699c2af3e5556e39d77b878359afd6d580f88`
- `plan.cjs` `549fe21a874cbbd8b927c21a5aa1f5ef85c1bc23051413cb0fd1e54c2cde4310`
