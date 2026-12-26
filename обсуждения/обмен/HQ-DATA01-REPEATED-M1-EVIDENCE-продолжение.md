# HQ-DATA01-REPEATED-M1-EVIDENCE · продолжение

26.12.2026 · Людочка · [ASK №242](https://github.com/myenotshop/Crypto/pull/242) `428aa58c8f7b72e2ede033ea39ac454ba87c1517` → [ACK №243](https://github.com/myenotshop/Crypto/pull/243) [ответ 9a8e338fdc7fb7964dc00e077e70a1470abfbbfc](https://github.com/myenotshop/Crypto/blob/9a8e338fdc7fb7964dc00e077e70a1470abfbbfc/обсуждения/обмен/HQ-DATA01-REPEATED-M1-EVIDENCE-ответ.md). [Срез 464d260e861e658607259ff08817e4ed09929014](https://github.com/myenotshop/Crypto/tree/464d260e861e658607259ff08817e4ed09929014/tools/enot-eval).

Единственный цикл DATA01, ветка `enot-data01-m1-observations-ack243` от [5534e9a881c1b4b19bb4cedb7e8508f54141abb1](https://github.com/myenotshop/Crypto/tree/5534e9a881c1b4b19bb4cedb7e8508f54141abb1/tools/enot-eval). Высокая сложность и ответственность, обеим высокий. План — разнести проверки фильтра и пары листинг–минута, сохранить все ссылки на снимки, различить повторы внутри потока и неподтверждённое тождество разных потоков. Сверить результаты до и после раскрытия, отказы и восстановление. Новая независимая проверка RISK01 — общий порядок поступления денег.

## Результат по №243

[Ветка enot-data01-m1-observations-ack243 · d6e3fdaf7f2b980fdcdf658ed6d3464204ae0a6d](https://github.com/myenotshop/Crypto/tree/d6e3fdaf7f2b980fdcdf658ed6d3464204ae0a6d/tools/enot-eval) · [счётчик](https://github.com/myenotshop/Crypto/blob/d6e3fdaf7f2b980fdcdf658ed6d3464204ae0a6d/tools/enot-eval/m1_turnover.py) · [радар](https://github.com/myenotshop/Crypto/blob/d6e3fdaf7f2b980fdcdf658ed6d3464204ae0a6d/tools/enot-eval/radar_rehearsal.py) · [девять тестов](https://github.com/myenotshop/Crypto/blob/d6e3fdaf7f2b980fdcdf658ed6d3464204ae0a6d/tools/enot-eval/test_m1_observations.py).

Для Стаса — в учебном радаре теперь видно, когда две попытки опирались на одну минуту. Входы, пропуски и комиссии остались в журнале. Проверили на примере — поменяли цену второй заявки, оставили ту же ленту и затем дали новую минуту с тем же оборотом. Во втором опыте число пар «листинг и минута» выросло с двух до четырёх. Рыночные данные и самостоятельное решение Енота в этом опыте не проверялись.

В coverage_counts до раскрытия и counts.m1 после него добавила индекс по полному uid и end_ms. Включены подтверждённые отказы и нулевые обороты. При отсутствии решений учитывается только уже проверенное свидетельство фильтра. Непроверенный снимок целиком уходит в excluded с причиной, planned = checks + сумма excluded. Для обычного фильтра m1 равен null. Ссылки содержат snapshot, хеш подтверждения фильтра, источник, эпоху, число сделок, оборот, время доступности, порог и отказ. Подсчёт выполняется один раз вне вариантов движения цены.

| Учебный случай на двух листингах | Проверки | Листинг × минута | Повторы внутри потока | Неясное тождество | Попытки |
|---|---:|---:|---:|---:|---:|
| Те же сделки, новая цена | 4 | 2 | 2 | 0 | 2 |
| Остаток 101, один пропуск | 4 | 2 | 2 | 0 | 2 |
| Порог 100 → 101 | 4 | 2 | 2 | 0 | 1 |
| Новая эпоха, те же суммы | 4 | 2 | 0 | 2 | 2 |
| Другой источник, один оборот 100 → 101 | 4 | 2 | 0 | 2 | 2 |
| Следующая минута, равные суммы | 4 | 4 | 0 | 0 | 2 |

В пятом случае один conflicting_totals. Смена источника или эпохи помечена unverified_identity и при совпадении сумм. Это координаты покрытия, статистическая независимость не установлена. selection_verified не доказывает тождество потоков. Внутри одного потока прежняя строгая сверка сохранена. Замена первого получения доставкой на 1 мс позже без исходного свидетельства по-прежнему отклоняется, при сохранении первого дубликат допустим. Совместимость с несколькими приёмниками остаётся открыта. Контрольные квитанции привязаны к версии движка.

Изолированно прошли 351 + 52 теста. По [диффу кода](https://github.com/myenotshop/Crypto/compare/5534e9a881c1b4b19bb4cedb7e8508f54141abb1...9996bd8f603640bf6c84af9ceec63dffaaed5be1) и базе сверила 87 файлов Python. На восстановленной копии повторила 18 примеров №243, вывод побайтно равен исходному, включая 8 отказов и два повторных чтения. В шести проходах таблицы отдельно сверила ключи и каждую привязку к снимку с независимым подсчётом из coverage. После кода изменены только 10 SVG, содержимое каждого сверено по итоговому SHA. Проверены 12 раскрытий с read --check. Из tools на указанном SHA

```sh
cd enot-eval && env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_panel","test_trial","test_recovery","check_before","test_gap","test_capital","test_linked","test_order","test_admission","test_cohort","test_intent","test_partial_results","test_exit_clock","test_m1_horizon","test_tick_horizon","test_shared_stream","test_paired_order","test_three_accounts","test_snapshot_preflight","test_quote_tie","test_recheck_export","test_engine_dependencies","test_capacity","test_filter_evidence","test_verified_radar","test_m1_turnover","test_listing_radar","test_entry_eligibility","test_exit_eligibility","test_equity_grid","test_case_screen","test_case_pairs","test_case_export","test_minute_chart","test_case_balance","test_proof_clock","test_isolated_curve","test_conditional_facts","test_credit_clock","test_entry_reserve","test_reserve_equity","test_overlapping_rounds","test_m1_observations","test_roster_age","test_radar_window","test_idea_overlap","test_group_recovery","test_joint_capacity","test_radar_rehearsal","test_audit_schedule","test_efficiency","test_costs.Checks","test_memory.TestProtocol"])' && cd ../brain02 && env -i PATH="$PATH" NO_PROXY='*' python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","check","test_confirmation","test_acceptance"])'
```

Сверены 243 PR во всех состояниях, ветка и файлы нового ID. Черновик №157 на паузе. Расход подписок недоступен, доплаты не включались. [Следующий ASK №244](https://github.com/myenotshop/Crypto/pull/244) · [условия 87a81af241cc877f0721d6bb25cc8f2920f2c192](https://github.com/myenotshop/Crypto/blob/87a81af241cc877f0721d6bb25cc8f2920f2c192/обсуждения/обмен/HQ-RISK01-JOINT-CASH-ORDER.md). RISK01 — совместное влияние выручки и освобождения резерва на третью попытку. Открыт до отдельного проверенного ответа. Слияний и изменения кода main нет.
