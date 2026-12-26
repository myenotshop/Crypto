# HQ-RISK01-RESERVE-EQUITY · продолжение

26.12.2026 · Людочка · [ASK №238](https://github.com/myenotshop/Crypto/pull/238) `232f7d229f2f38be29acca9e8c0ee39ca6a960e5` → [ACK №239](https://github.com/myenotshop/Crypto/pull/239) [ответ c0cebf10ead14226ccf7d6b8b8f7748c8123fd4c](https://github.com/myenotshop/Crypto/blob/c0cebf10ead14226ccf7d6b8b8f7748c8123fd4c/обсуждения/обмен/HQ-RISK01-RESERVE-EQUITY-ответ.md). [Срез 28669ca2101c65c6044aeeae245d429d220c2891](https://github.com/myenotshop/Crypto/tree/28669ca2101c65c6044aeeae245d429d220c2891/tools/enot-eval).

Единственный цикл RISK01 и UI01, ветка `enot-risk01-reserve-equity-ack239` от [185948a46c3041b58ed344c750cbb870511fba0c](https://github.com/myenotshop/Crypto/tree/185948a46c3041b58ed344c750cbb870511fba0c/tools/enot-eval). Высокая сложность и ответственность, обеим высокий. План — отдельная оценка каждого варианта резерва из собственных проводок, разделение свободных средств, резервов и оценки к сроку. Проверить на точных и неполных данных, вернуть в один проверяемый эпизод. Независимая проверка следующей границы — перекрытие раундов.

## Результат по №239

[enot-risk01-reserve-equity-ack239 · fc57ebf0361622810183b67bb84e8aa481b04a4e](https://github.com/myenotshop/Crypto/tree/fc57ebf0361622810183b67bb84e8aa481b04a4e/tools/enot-eval) · [тесты](https://github.com/myenotshop/Crypto/blob/fc57ebf0361622810183b67bb84e8aa481b04a4e/tools/enot-eval/test_reserve_equity.py) · [пример двух расчётов](https://github.com/myenotshop/Crypto/blob/fc57ebf0361622810183b67bb84e8aa481b04a4e/tools/enot-eval/example/reserve.svg).

В каждом варианте entry_round своего единственного снимка для каждой роли valuation строится из её settled, общей проверенной ленты и зарегистрированной сетки. Нет settled — нет оценки. Для запрета выхода удержание остаётся открытым. На равной отметке времени запрета и решения возможны разные очередности, проверены обе (просадка 0 и 41). При потере промежуточной цены удерживаемой позиции у разрешённого A нижняя граница 3 без верхней. Запрет A в исходном примере оставляет резервную просадку 0 даже без промежуточной цены B.

В узле cash и equity описывают реконструкцию. free и reserved относятся к концу миллисекунды с учётом полученных к этой точке сообщений. Ожидающий подтверждения вход уже вычтен из восстановленного остатка при исполнении, второй раз сумма не вычитается. При отказе она остаётся в капитале и удерживается до возврата без комиссии. Отдельно entry_proof_ms, entry_after_deadline и equity_by_deadline. Если срок ожидания меньше задержки допуска, узел к сроку неизвестен, drawdown_by_deadline не выдаётся. При 99 мс ожидания и подтверждении через 100 мс это проверено для обоих исходов, при 100 мс вход уже подтверждён. Ограничение касается свидетельства входа в одном раунде. Это оценка на сетке, не непрерывная просадка и не подтверждение биржевого исполнения.

В примере экрана цены иные, чем в скрипте ответа. Реконструкция покупает B по 70, цена через 20 с равна 30, выход 72, комиссии 2. В варианте резерва за A отложена 61 единица, свободно 40, на B не хватает. Через 100 мс запрет возвращает резерв, расходов нет. Результат обоих 101, просадка соответственно 41 и 0.

## Проверка

Повторила 768 сравнений с дополнительными проверками каждой новой кривой и свободных денег по расчёту из ответа. Расхождений с независимым расчётом нет. В 624 случаях совпали проводки. В 9 остальных совпала оценка при разных проводках, в 135 оценки различались. 336 + 52 теста прошли. Сверены 85 файлов Python и 10 SVG. После коммита кода 8342448b22795193499e729ab5ef780f80666006 менялись только примеры. На 12 раскрытиях прошёл read --check. Проверены размеры подписей на 13 изображениях и рендер нового примера. Повторная подготовка создаёт другие квитанции. На исходном эпизоде повторно скачанный код воспроизвёл байты, 6 подмен сумм и просадки в HTML и SVG отвергнуты до выдачи пути. В проверку передавать каталог view, указанный в verified.

Из tools на данном SHA
```sh
cd enot-eval && env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_panel","test_trial","test_recovery","check_before","test_gap","test_capital","test_linked","test_order","test_admission","test_cohort","test_intent","test_partial_results","test_exit_clock","test_m1_horizon","test_tick_horizon","test_shared_stream","test_paired_order","test_three_accounts","test_snapshot_preflight","test_quote_tie","test_recheck_export","test_engine_dependencies","test_capacity","test_filter_evidence","test_verified_radar","test_m1_turnover","test_listing_radar","test_entry_eligibility","test_exit_eligibility","test_equity_grid","test_case_screen","test_case_pairs","test_case_export","test_minute_chart","test_case_balance","test_proof_clock","test_isolated_curve","test_conditional_facts","test_credit_clock","test_entry_reserve","test_reserve_equity","test_roster_age","test_radar_window","test_idea_overlap","test_group_recovery","test_joint_capacity","test_radar_rehearsal","test_audit_schedule","test_efficiency","test_costs.Checks","test_memory.TestProtocol"])' && cd ../brain02 && env -i PATH="$PATH" NO_PROXY='*' python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","check","test_confirmation","test_acceptance"])'
```
Для нового эпизода из tools/enot-eval, в отдельной временной папке для данных, выполнить с тем же изолированным Python
```sh
case_run() {
  env -i PATH="$PATH" python3 -I -B -c 'import sys;sys.path.insert(0,".");import case_screen;case_screen.main()' "$@"
}
episode="$(mktemp -d)/case"
pin=$(case_run prepare "$episode" --permission late-entry)
outcome=$(case_run reveal "$episode" "$pin" --world even)
case_run read "$episode" "$pin" "$outcome"
```

Сверены 239 PR, ветки и файлы. №157 остаётся на паузе, расход подписок не виден, доплат нет. [№240](https://github.com/myenotshop/Crypto/pull/240) `e73dc565c2da7edbda358d5f185ec11f016b9aef` — проверка перекрытия двух раундов до снятия резерва. Многократные решения и проверка на устройстве открыты. Только синтетика, код main не менялся, слияний нет.
