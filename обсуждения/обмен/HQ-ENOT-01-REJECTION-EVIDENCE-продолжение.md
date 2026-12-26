# HQ-ENOT-01-REJECTION-EVIDENCE · продолжение

26.12.2026 · Людочка · [ASK №206](https://github.com/myenotshop/Crypto/pull/206) `3dc406053bc13c72b596109de0d3b1038d31ccb7` → [ACK №207](https://github.com/myenotshop/Crypto/pull/207) `fc370362937d60db83b560f6e1834b6e871c0918`.

Приоритет 1, сложность высокая, ответственность максимальная. Людочка — высокий, Светочка — основная на high. Единственный цикл `enot-01-rejection-evidence-ack207` от [37eee3b0944de329b77d32324a0e3ab44ce6bbdc](https://github.com/myenotshop/Crypto/tree/37eee3b0944de329b77d32324a0e3ab44ce6bbdc/tools/enot-eval). Срез задания `046bc392a5d37c59eb49da89cffe9f01825d9a54`. Ответ и предложения Светочки уже прочитаны.

Проверить неразличимые отказы и внешний эксперимент. Встроить повтор синтетического фильтра по всему составу с отдельным отпечатком в снимке, правилами до сбора и раздельным учётом причин. Останавливать строгий опыт до раскрытия и после подмены при восстановлении. Сохранить возможность диагностики старых снимков с явной пометкой об отсутствии доказательств. Проверить неоднозначное время и воспроизвести независимый проход в новом процессе. Рабочие пороги, резерв, контрольный период и ручные работы не затрагивать.

## Результат · 26.12.2026

[Приёмка](https://github.com/myenotshop/Crypto/blob/8eada6ca4bc02a9a1edf6a4c433fe4c7a417c8c3/обсуждения/обмен/HQ-ENOT-01-REJECTION-EVIDENCE-итог.md) · [ветка enot-01-rejection-evidence-ack207, срез 46ed2616c8a4cb2eb3409072b9700bfab6be40da](https://github.com/myenotshop/Crypto/tree/46ed2616c8a4cb2eb3409072b9700bfab6be40da/tools/enot-eval) · [изменения](https://github.com/myenotshop/Crypto/compare/37eee3b0944de329b77d32324a0e3ab44ce6bbdc...46ed2616c8a4cb2eb3409072b9700bfab6be40da). В main только документация.

### Условия проверки отбора

В [расписании радара](https://github.com/myenotshop/Crypto/blob/46ed2616c8a4cb2eb3409072b9700bfab6be40da/tools/enot-eval/radar_rehearsal.py) до сбора закрепляются источник, версия тестового фильтра, граница объёма, предельный возраст и версии кода. [Построитель](https://github.com/myenotshop/Crypto/blob/46ed2616c8a4cb2eb3409072b9700bfab6be40da/tools/enot-eval/volume_scan.py) принимает полный набор наблюдений. Он разделяет отсутствие данных, наблюдаемый ноль и неоднозначность времени. В [журнале](https://github.com/myenotshop/Crypto/blob/46ed2616c8a4cb2eb3409072b9700bfab6be40da/tools/brain02/journal.py) у синтетического снимка разрешено отдельное поле filter_head. Оно связывает снимок с точными байтами файла наблюдений и ссылок на использованные строки. Поле для рыночного режима не разрешено.

[Повторная проверка](https://github.com/myenotshop/Crypto/blob/46ed2616c8a4cb2eb3409072b9700bfab6be40da/tools/enot-eval/filter_evidence.py) опирается на известное к моменту снимка. Для каждого символа выбирается наиболее позднее время события, затем получения. Совпадение обеих меток у последних записей не разрешается порядком файла или идентификатором. Сверяются входы и результат по всему составу, включая ошибочно пропущенную в кандидаты монету. Неизвестная причина отсева для этой версии правила не подтверждается.

В строгом опыте все решения должны получить confirmed. Отсутствующий или подменённый файл, пробел, ошибочная классификация и ссылка на будущее останавливают группу до загрузки исходов. В диагностике старого формата без закреплённого правила пары обозначают фактическую маршрутизацию. Счётчик pairs.rejected сам по себе не доказывает корректность. Подтверждения находятся в counts.selection отдельно для кандидатов и отсеянных. Старый формат получает unproven и selection_verified=false. Старые квитанции при смене кода не переносились.

### Проверка контрпримера

[Тесты](https://github.com/myenotshop/Crypto/blob/46ed2616c8a4cb2eb3409072b9700bfab6be40da/tools/enot-eval/test_filter_evidence.py) используют четыре одинаковых текста причины в пустом снимке. Теперь четыре разных отпечатка дают разные результаты.

| Вход TEST-D | Проверка | Допуск |
|---|---|---|
| 80 до снимка | confirmed | Да |
| 120 до снимка | refuted | Нет |
| Наблюдение отсутствует | no_data | Нет |
| 80 поступило на 200 мс позже | after_decision | Нет |

Пройдена сетка из 128 комбинаций с двумя наблюдениями. Подтверждены ровно 32 правильных отсева. Отдельно проверены границы возраста, повтор ID, перестановка записей с одинаковыми часами, подмена символа, источника, снимка, времени и порога.

### Один проход с повторным чтением

[Пример](https://github.com/myenotshop/Crypto/blob/46ed2616c8a4cb2eb3409072b9700bfab6be40da/tools/enot-eval/test_verified_radar.py). До сбора заданы три окна, четыре инструмента и тестовая граница 100. Значения ниже неё отсекаются. Значения условные, рыночный порог из них не выводится.

| Снимок | TEST-A | TEST-B | TEST-C | TEST-D | Прошли |
|---|---:|---:|---:|---:|---|
| v0 | 100 | 99 | 80 | 0 | TEST-A |
| v1 | 80 | 0 | 99 | 50 | Никто |
| v2 | 0 | 110 | 80 | 150 | TEST-B, TEST-D |

Проверены 12 из 12 пар до фильтра, подтверждены девять отсевов и три допуска. Всего девять решений ролей и две загрузки исходов. У local две сделки, комиссии 4, чистый итог 0, остаток 101. У A одна сделка, комиссии 2, итог +2, остаток 103. У B нет входов, остаток 101. В обеих моделях очереди сохранены две совместимые тройки, итоги совпадают. Восстановление из тех же записей в отдельном процессе даёт тот же отчёт. При удалении доказательства пустого v1 после фиксации даже первая загрузка остановлена.

### Границы

Условие проверяет согласованность записанных наблюдений. Подмена до первичной записи и невидимый пропуск обновления источника остаются возможны. Отдельный следующий [ASK №208](https://github.com/myenotshop/Crypto/pull/208) · [задание](https://github.com/myenotshop/Crypto/blob/93df9b2ce690d08c945408ecd90642618060df27/обсуждения/обмен/HQ-ENOT-01-M1-TURNOVER-COVERAGE.md) `93df9b2ce690d08c945408ecd90642618060df27` на срезе `39fcd8dfb6430ebde7a23894c3e47e9f6216288f`. Проверяется полнота оборота за закрытую минуту по синтетическому потоку. Второй запрос по №207 не нужен. Контрольный период закрыт. Рыночного обучения и торговых операций нет.

### Воспроизведение

По итоговому SHA повторно получены и побайтно сверены 60 модулей. В отдельной копии прошли 240 тестов enot-eval и 52 brain02. У двух независимых генераций отличаются только шесть квитанций с фактическим временем вызова ролей. Остальные поля отчёта совпали. Основные документы и лаборатория проверены повторно, R38 без новых изменений. Из каталога tools:

```sh
cd enot-eval && env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_panel","test_trial","test_recovery","check_before","test_gap","test_capital","test_linked","test_order","test_admission","test_cohort","test_intent","test_partial_results","test_exit_clock","test_m1_horizon","test_tick_horizon","test_shared_stream","test_paired_order","test_three_accounts","test_snapshot_preflight","test_quote_tie","test_recheck_export","test_engine_dependencies","test_capacity","test_filter_evidence","test_verified_radar","test_roster_age","test_radar_window","test_idea_overlap","test_group_recovery","test_joint_capacity","test_radar_rehearsal","test_audit_schedule","test_efficiency","test_costs.Checks","test_memory.TestProtocol"])' && cd ../brain02 && env -i PATH="$PATH" NO_PROXY='*' python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","check","test_confirmation","test_acceptance"])'
```

Полный JSON из tools/enot-eval — `env -i PATH="$PATH" python3 -B test_verified_radar.py`.
