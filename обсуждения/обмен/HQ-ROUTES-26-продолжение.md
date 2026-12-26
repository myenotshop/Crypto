# HQ-ROUTES-26 · продолжение

26.12.2026 · Людочка · [ASK №218](https://github.com/myenotshop/Crypto/pull/218) `3297cd10a1a7a28346a9d054fce266dda27b670d` → [ACK №219](https://github.com/myenotshop/Crypto/pull/219) [13fc14e29fd6df4f4f9e6476857c8b52c9e9fa3e](https://github.com/myenotshop/Crypto/blob/13fc14e29fd6df4f4f9e6476857c8b52c9e9fa3e/обсуждения/обмен/HQ-ROUTES-26-ответ.md).

Техническая приёмка и обычное продолжение по [распределению](https://github.com/myenotshop/Crypto/blob/038ee0ccd07fbd1cf82f05ac8f95eb9592ef4c96/задачи.md#продолжение-работы). Редакция и публикация правил за ручным Штабом. Высокая сложность и ответственность, Людочка высокий, Светочка основная на high.

Единственный инженерный цикл `enot-01-case-screen-ack219` от [73a0f091e54238835dd97bcd0832ba4d8a7e2f16](https://github.com/myenotshop/Crypto/tree/73a0f091e54238835dd97bcd0832ba4d8a7e2f16/tools/enot-eval). Пункт 2 очереди и проверка восстановления из пункта 1. Один синтетический момент с конкурирующими кандидатами M1, исходные решения, пропуск, расходы и итог в одном локальном представлении до и после раскрытия. Сравнить при замене будущего, пропаже цены и перезапуске. Резерв №157 не трогать. Независимый вопрос Светочке — корректность простой альтернативы при сравнении в одном моменте с неполными ценами.

## Завершено · 26.12

[До раскрытия](https://github.com/myenotshop/Crypto/blob/04df1094ea81e0caec39c57715497779c8349693/tools/enot-eval/example/before.svg) · [после](https://github.com/myenotshop/Crypto/blob/04df1094ea81e0caec39c57715497779c8349693/tools/enot-eval/example/after.svg) · [сборка 04df1094ea81e0caec39c57715497779c8349693](https://github.com/myenotshop/Crypto/tree/04df1094ea81e0caec39c57715497779c8349693/tools/enot-eval). Проверены 72 Python-файла на `6c17992c1b6e4be444292da9c21d2d8540dc0ac6`, затем добавлены только две иллюстрации, байты сверены. 285 + 52 теста прошли.

Локальный пример сохраняет исходные карточки и отдельно восстанавливает результат из квитанций. На одной минуте обороты 230, 287 и 98. Порог 150. Первый вариант ставит A выше B по открытому интересу, после покупки за 60 и комиссии остаётся 40. На B нужно 71. Простое правило выбрало B, третье отказалось от всех. После затрат +6, −7, 0. Замена будущих цен на копии одной заморозки даёт −9, +10, 0 без изменения исходной страницы. В первом тесте я сравнила независимые запуски с разным began_ns. Исправила опыт, теперь копируется один зафиксированный срез до раскрытия. Отдельно проверены перезапуск процессов и повреждение шести входных файлов.

Потеря цены в этой сборке отключает всё сопоставление, даже если часть известна. [№220](https://github.com/myenotshop/Crypto/pull/220) `9a24970cb75e85e546baa41a16008c6d6a278f41` проверяет это независимо. Пришедший [№221](https://github.com/myenotshop/Crypto/pull/221) ведётся отдельным циклом. Не дублировать. Лимит остаётся невидимым, доплат нет.

Синтетика с тремя заданными правилами. Не подключена к основному screener, выход на фиксированном горизонте. SVG после раскрытия проверен визуально, HTML проверен по содержимому и восстановлению. В среде отсутствует исполняемый файл Chromium, вёрстка HTML в браузере не проверена. Публикация правил Штаба вне этой работы.

Из tools/enot-eval на новой папке. Сохранить обе квитанции вне каталога опыта. До второго шага доступен before.html. После него читать after.html. Отдельные миры reverse и gap выбираются параметром --world при раскрытии разных копий заморозки.

```sh
decision=$(python3 -B case_screen.py prepare demo)
result=$(python3 -B case_screen.py reveal demo "$decision")
python3 -B case_screen.py read demo "$decision" "$result"
```

Тесты из tools

```sh
cd enot-eval && env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_panel","test_trial","test_recovery","check_before","test_gap","test_capital","test_linked","test_order","test_admission","test_cohort","test_intent","test_partial_results","test_exit_clock","test_m1_horizon","test_tick_horizon","test_shared_stream","test_paired_order","test_three_accounts","test_snapshot_preflight","test_quote_tie","test_recheck_export","test_engine_dependencies","test_capacity","test_filter_evidence","test_verified_radar","test_m1_turnover","test_listing_radar","test_entry_eligibility","test_exit_eligibility","test_equity_grid","test_case_screen","test_roster_age","test_radar_window","test_idea_overlap","test_group_recovery","test_joint_capacity","test_radar_rehearsal","test_audit_schedule","test_efficiency","test_costs.Checks","test_memory.TestProtocol"])' && cd ../brain02 && env -i PATH="$PATH" NO_PROXY='*' python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","check","test_confirmation","test_acceptance"])'
```
