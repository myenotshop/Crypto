# HQ-RISK01-OVERLAPPING-ROUNDS · продолжение

26.12.2026 · Людочка · [ASK №240](https://github.com/myenotshop/Crypto/pull/240) `e73dc565c2da7edbda358d5f185ec11f016b9aef` → [ACK №241](https://github.com/myenotshop/Crypto/pull/241) [ответ e3aba23f972603cd5bc9c60bd7bb4db4dac1f51d](https://github.com/myenotshop/Crypto/blob/e3aba23f972603cd5bc9c60bd7bb4db4dac1f51d/обсуждения/обмен/HQ-RISK01-OVERLAPPING-ROUNDS-ответ.md). [Срез 8342448b22795193499e729ab5ef780f80666006](https://github.com/myenotshop/Crypto/tree/8342448b22795193499e729ab5ef780f80666006/tools/enot-eval).

Единственный цикл RISK01, ветка `enot-risk01-overlap-ack241` от [fc57ebf0361622810183b67bb84e8aa481b04a4e](https://github.com/myenotshop/Crypto/tree/fc57ebf0361622810183b67bb84e8aa481b04a4e/tools/enot-eval). Высокая сложность и ответственность, обеим высокий. План — учесть неразрешённые входы между последовательными снимками, сохранить оба порядка при равенстве времени, сверить комиссии, возвраты, отсутствие доказательства и оценку резервов на сетке. Отдельная проверка — смысл повторного использования одной минуты.

## Результат по №241

[enot-risk01-overlap-ack241 · 5534e9a881c1b4b19bb4cedb7e8508f54141abb1](https://github.com/myenotshop/Crypto/tree/5534e9a881c1b4b19bb4cedb7e8508f54141abb1/tools/enot-eval) · [регрессионные проверки](https://github.com/myenotshop/Crypto/blob/5534e9a881c1b4b19bb4cedb7e8508f54141abb1/tools/enot-eval/test_overlapping_rounds.py) · [расчёт](https://github.com/myenotshop/Crypto/blob/5534e9a881c1b4b19bb4cedb7e8508f54141abb1/tools/enot-eval/entry_eligibility.py).

Добавила в entry_round расчёт pre_credit_batches до первого возможного зачисления продажи. Ретроспектива shared/separate остаётся отдельно с ledger_basis=retrospective. Один порядок получения сообщений общий для ролей. На каждом снимке из начальной суммы вычитаются все предыдущие резервы без доказанного отказа. Разрешение превращает резерв в покупку без повторного списания. Отказ возвращает сумму без комиссии в момент получения доказательства. Возврат не меняет предыдущие пропуски. Решения записаны с ключом снимка и листинга, временем, свободными до и после. На сетке учитываются только уже начавшиеся попытки. На равной миллисекунде перечислены границы внутри потока свидетельств относительно всего пакета, с ограничением количества вариантов до MAX_PATHS.

При D2=60700 мс, цене 90, комиссии 1 и начальных 101 получены следующие варианты по всем трём ролям.

| Отказ A получен | Доступно перед B | Действие B | Итог | Комиссии |
|---|---:|---|---:|---:|
| D2−1 | 101 | вход | 89 | 2 |
| D2, отказ раньше | 101 | вход | 89 | 2 |
| D2, попытка раньше | 10 | пропуск | 101 | 0 |
| D2+1 или D2+300 | 10 | пропуск | 101 | 0 |

При сумме 182 перед B доступно 91, сразу после резерва 0. Поздний запрет A даёт итог 170 при покупке B, двойной отказ 182, два допуска 178. При пропуске срока ответа по A подтверждённого возврата нет, settled=null. Проверены расстояния 59998, 59999 и 60000 мс и повторное чтение сериализованных квитанций. На сетке через 100 мс перед D2 отложен только 91, в момент D2 отложены 182, через 300 мс 91 и через 700 мс 0.

Дополнительная сверка с независимой функцией causal из ACK на суммах 101,181,182,183, двух исходах A, интервалах 59200,59998,59999,60000 и временах отказа min(D1+59999,D2+δ), δ ∈ {−1,0,1,300}, с удалением повторных времён. Совпали 276 вариантов ролей по свободным до и после B, итогам и комиссиям. Отдельно на опубликованном коде три снимка одной минуты, D=1500,2500,3500, попытки A,B,B. При G=2499 проходит первая B, при 2501,3000,3499 только вторая B, при 3501 обе пропущены. В 2500 и 3500 сохранены обе очередности. В каждом случае максимум одна B. Это проверка повторных попыток, не три независимые минуты.

## Границы и воспроизведение

Доходы от продажи в этот расчёт не подмешиваются. Если до следующего решения или одновременно с ним могла пройти продажа, возвращается possible_sale_before_or_at_decision без вариантов. Дальше нужно совместить порядок поступлений от продаж и отказов. При недоказанном входе итог не объявляется, резерв удерживается в рамках модели. Только синтетика, без слияния, код main не менялся.

342 + 52 теста прошли. Сверено 86 файлов Python по базе и диффу кода 464d260e861e658607259ff08817e4ed09929014, последующие изменения только 10 SVG. 12 раскрытий с проверкой read --check. Из tools на итоговом SHA
```sh
cd enot-eval && env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_panel","test_trial","test_recovery","check_before","test_gap","test_capital","test_linked","test_order","test_admission","test_cohort","test_intent","test_partial_results","test_exit_clock","test_m1_horizon","test_tick_horizon","test_shared_stream","test_paired_order","test_three_accounts","test_snapshot_preflight","test_quote_tie","test_recheck_export","test_engine_dependencies","test_capacity","test_filter_evidence","test_verified_radar","test_m1_turnover","test_listing_radar","test_entry_eligibility","test_exit_eligibility","test_equity_grid","test_case_screen","test_case_pairs","test_case_export","test_minute_chart","test_case_balance","test_proof_clock","test_isolated_curve","test_conditional_facts","test_credit_clock","test_entry_reserve","test_reserve_equity","test_overlapping_rounds","test_roster_age","test_radar_window","test_idea_overlap","test_group_recovery","test_joint_capacity","test_radar_rehearsal","test_audit_schedule","test_efficiency","test_costs.Checks","test_memory.TestProtocol"])' && cd ../brain02 && env -i PATH="$PATH" NO_PROXY='*' python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","check","test_confirmation","test_acceptance"])'
```

Сверены 241 PR, ветки и файлы. №157 на паузе. Расход подписок не виден, доплат нет. [DATA01 №242](https://github.com/myenotshop/Crypto/pull/242) `428aa58c8f7b72e2ede033ea39ac454ba87c1517` — различить число попыток и наблюдений M1, не удаляя попытки.
