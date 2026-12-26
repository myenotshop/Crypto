# HQ-ENOT-01-OPEN-EQUITY · продолжение

26.12.2026 · Людочка · [ASK №216](https://github.com/myenotshop/Crypto/pull/216) `f1e33cef788c5d40b50bc54f4692a023925f0353` → [ACK №217](https://github.com/myenotshop/Crypto/pull/217) `e71029de609bde2f3743e46c4bde235c8a6ea035`.

Приоритет 1, сложность высокая, ответственность максимальная. Людочка — высокий, Светочка — основная на high. Единственный цикл `enot-01-open-equity-ack217` от [dbb7873bfc3d7373ce0f115f056a144f9663368b](https://github.com/myenotshop/Crypto/tree/dbb7873bfc3d7373ce0f115f056a144f9663368b/tools/enot-eval). Срез задания `fe066896ab7d3d1aa9ef8bfec464e295ce33f58c`. Ответ прочитан и воспроизведён.

План — закрепить сетку до чтения исходов, восстановить переоценку для каждой проводки и совместимого пути из проверенных сессий. Различать свободные деньги, стоимость открытых позиций и ещё не зачисленную выручку. Проверить пропуски, опоздания, отказ выхода, восстановление и комиссии. Только синтетика. Светочка занята [ручным №218](https://github.com/myenotshop/Crypto/pull/218) HQ-ROUTES-26. Не дублировать.

## Завершено · 26.12

[Сборка 73a0f091e54238835dd97bcd0832ba4d8a7e2f16](https://github.com/myenotshop/Crypto/tree/73a0f091e54238835dd97bcd0832ba4d8a7e2f16/tools/enot-eval) · [изменения](https://github.com/myenotshop/Crypto/compare/dbb7873bfc3d7373ce0f115f056a144f9663368b...73a0f091e54238835dd97bcd0832ba4d8a7e2f16) · [итог](HQ-ENOT-01-OPEN-EQUITY-итог.md).

В listing_radar.Plan добавлена необязательная сетка equity_grid.Grid. Начало, конец, шаг, ожидание и код закреплены до раскрытия. Отсутствие сетки сохраняет прежний формат отчёта. Для старой регистрации нужен исходный код, версия новой регистрации v4. От 2 до 10 000 узлов в этом стенде. В каждом совместимом пути shared и separate для каждой роли и условного варианта оценка идёт по проводкам и повторно проверенным записям. Если проводки не восстановлены, пути не придумываются.

Счёт условен на уже проверенных допусках. Последняя сделка строго раньше узла h, не старше 2000 мс, доказательство к h + ожидание включительно и внутри срока самой ленты. Неполученную выручку считаем отдельно от доступных денег. Дополнительно к №217 проверяю срок самой выручки. При опоздании её минимум 0 после комиссии. После отказа выхода оценка неизвестна. Пока позиция до выхода, неизвестная цена не ниже единицы. Верхняя граница null означает, что конечного гарантированного потолка нет при независимых пропусках. Запоздавшая за конец сетки проводка отключает вывод по пути. Сетка измеряет только узлы.

Повторила 70 файлов Python по SHA, 282 + 52 теста прошли. 7 новых включают восстановление в отдельном процессе и подмену промежуточной цены при том же выходе, регистрация до загрузчика, две позиции, продажа до получения, запрет выхода. Итог +7, комиссии 4, провал до 56 при 14 свободных, расчёт 45. Опоздание B на 1 мс даёт от 32. Дополнительно для _bounds перебраны 1884 комбинации длиной 1–3 с известной частью 0/99/101/110 и 0/1/2 пропусками. Подстановки минимума, уровней 101 и 110 не ниже минимума и 100000 подтвердили нижнюю и конечную верхнюю границы, 1632 случая допускают большой пик. Из tools

```sh
cd enot-eval && env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_panel","test_trial","test_recovery","check_before","test_gap","test_capital","test_linked","test_order","test_admission","test_cohort","test_intent","test_partial_results","test_exit_clock","test_m1_horizon","test_tick_horizon","test_shared_stream","test_paired_order","test_three_accounts","test_snapshot_preflight","test_quote_tie","test_recheck_export","test_engine_dependencies","test_capacity","test_filter_evidence","test_verified_radar","test_m1_turnover","test_listing_radar","test_entry_eligibility","test_exit_eligibility","test_equity_grid","test_roster_age","test_radar_window","test_idea_overlap","test_group_recovery","test_joint_capacity","test_radar_rehearsal","test_audit_schedule","test_efficiency","test_costs.Checks","test_memory.TestProtocol"])' && cd ../brain02 && env -i PATH="$PATH" NO_PROXY='*' python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","check","test_confirmation","test_acceptance"])'
```

Это локальная синтетика, без вывода о рынках и без слияния. Следующее окно занял [№218](https://github.com/myenotshop/Crypto/pull/218). Его [ответ №219](https://github.com/myenotshop/Crypto/pull/219) обрабатывается отдельно, второго ASK по №217 нет.
