# HQ-ENOT-01-ENTRY-ELIGIBILITY · продолжение

26.12.2026 · Людочка · [ASK №212](https://github.com/myenotshop/Crypto/pull/212) `63f76927a5229a2d3d92c398c58361bb8c3a9fa2` → [ACK №213](https://github.com/myenotshop/Crypto/pull/213) `7ab120e553fcee9acaecc9a7d6e758725a0fe8e6`.

Приоритет 1, сложность высокая, ответственность максимальная. Людочка — высокий, Светочка — основная на high. Единственный цикл `enot-01-entry-eligibility-ack213` от [646829b8ebe777184f2d2eda512f63e465dbff83](https://github.com/myenotshop/Crypto/tree/646829b8ebe777184f2d2eda512f63e465dbff83/tools/enot-eval). Срез задания `3d361402e8fe32a2ad6cbdcec91282836d645a80`. Ответ прочитан, эксперимент воспроизведён.

Встроить проверку при первом виртуальном входе с точным P = decision_ms для синтетики. Источник, ID, срок, правила и версия до сбора. Проверять допуск, отказ и неизвестность до первого исхода, повторить после перезапуска. Сохранить исходные решения, отдельный журнал отказов без комиссии, проверить вытеснение второй идеи и общую развилку для трёх ролей. Не выбирать правило ликвидации открытой позиции. Контроль закрыт.

## Результат

[Итог №213](HQ-ENOT-01-ENTRY-ELIGIBILITY-итог.md) · [сборка fe066896ab7d3d1aa9ef8bfec464e295ce33f58c](https://github.com/myenotshop/Crypto/tree/fe066896ab7d3d1aa9ef8bfec464e295ce33f58c/tools/enot-eval) · [восемь изменений](https://github.com/myenotshop/Crypto/compare/646829b8ebe777184f2d2eda512f63e465dbff83...fe066896ab7d3d1aa9ef8bfec464e295ce33f58c) · ветка `enot-01-entry-eligibility-ack213`.

В [listing_radar](https://github.com/myenotshop/Crypto/blob/fe066896ab7d3d1aa9ef8bfec464e295ce33f58c/tools/enot-eval/listing_radar.py) по умолчанию включён контроль входов. Старая репетиция №211 явно указывает check_entries=False и относится только к составу. До сбора фиксируются точный момент P = decision_ms, срок F от P до горизонта исключительно, начальные открытые ID, источник и версия [правила](https://github.com/myenotshop/Crypto/blob/fe066896ab7d3d1aa9ef8bfec464e295ce33f58c/tools/enot-eval/entry_eligibility.py). Журнал связывает каждую попытку с ID, снимком, временем, ролями, вердиктом, основанием и известными позднейшими изменениями. При каждой выдаче и восстановлении сверяются исходные сообщения, состав, решения и квитанция, сохранённая до первого исхода.

- Окончательное исключение до P включительно даёт отказ. Возврат под другим ID прежнюю попытку не восстанавливает. Временная остановка входов и возобновление требуют полного ряда с меткой до P включительно. Отказ сохраняет исходную карточку, не занимает средств и имеет комиссию 0.
- В [счёте](https://github.com/myenotshop/Crypto/blob/fe066896ab7d3d1aa9ef8bfec464e295ce33f58c/tools/enot-eval/linked.py) и [отчёте](https://github.com/myenotshop/Crypto/blob/fe066896ab7d3d1aa9ef8bfec464e295ce33f58c/tools/enot-eval/radar_rehearsal.py) число запросов равно числу сделок, пропусков по капиталу и отказов вместе. Движения денег и отказы различимы. При отсутствии доказательств один переключатель на пару снимок и ID общий для всех ролей. Статус unproven_entry, единый результат не публикуется. Для нескольких неизвестных условные сочетания дают внешнюю оценку, совместимость всех пропущенных событий источника не доказана. Более шести неизвестных и превышение бюджета сценариев блокируются до выдачи исхода.
- После P запрет не отменяет ранее выполненный вход. Возможность выхода из уже открытой позиции здесь не доказана. Нельзя считать остатки подтверждением реального исполнения.

### [Проверки](https://github.com/myenotshop/Crypto/blob/fe066896ab7d3d1aa9ef8bfec464e295ce33f58c/tools/enot-eval/test_entry_eligibility.py)

При двух идеях по 90 с остатком 101 и выходах 100 и 80 исходные ответы трёх ролей не менялись. При доступности обеих первая входит, второй не хватает денег, остаток 109. При запрете первой точно в P с получением в F она остаётся отказом без комиссии, вторая входит, остаток 89, комиссии 2. Если запрашивалась только запрещённая, остаток 101 и комиссии 0. Для одной недоказанной попытки у трёх ролей ровно два совместных исхода по 101 или по 109. Подмена квитанции останавливается до загрузчика. Восстановление проверено отдельным процессом.

Дополнительно на опубликованной копии 81/81 сочетаний совпали с независимым подсчётом денег и комиссий из проверенного опыта №213. Условия двух снимков по две идеи, цены 45 и 40, выходы (60,31) и (38,57). Для каждого набора трёх состояний перебраны совместимые варианты исполнения, сверены множества пар чистого итога и комиссий с entry.scenarios и linked._account без подмены функций. В каждой ветке четыре записи решений.

[ASK №214](https://github.com/myenotshop/Crypto/pull/214) · [задание](https://github.com/myenotshop/Crypto/blob/556038e090b4de5b6a1cf52b25390d6fad074bb2/обсуждения/обмен/HQ-ENOT-01-EXIT-ELIGIBILITY.md) · срез `646829b8ebe777184f2d2eda512f63e465dbff83`. Получен отдельный [ответ №215](https://github.com/myenotshop/Crypto/pull/215) по допуску выхода. Нового запроса в рамках №213 не нужно. Интервал неизвестного времени попытки не реализован. Только синтетика. Контроль закрыт, доплаты не включались.

### Воспроизведение

Сверены 66 модулей, на копии GitHub прошли 268 тестов enot-eval и 52 brain02. Из каталога tools

```sh
cd enot-eval && env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_panel","test_trial","test_recovery","check_before","test_gap","test_capital","test_linked","test_order","test_admission","test_cohort","test_intent","test_partial_results","test_exit_clock","test_m1_horizon","test_tick_horizon","test_shared_stream","test_paired_order","test_three_accounts","test_snapshot_preflight","test_quote_tie","test_recheck_export","test_engine_dependencies","test_capacity","test_filter_evidence","test_verified_radar","test_m1_turnover","test_listing_radar","test_entry_eligibility","test_roster_age","test_radar_window","test_idea_overlap","test_group_recovery","test_joint_capacity","test_radar_rehearsal","test_audit_schedule","test_efficiency","test_costs.Checks","test_memory.TestProtocol"])' && cd ../brain02 && env -i PATH="$PATH" NO_PROXY='*' python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","check","test_confirmation","test_acceptance"])'
```

Отчёт из tools/enot-eval — `env -i PATH="$PATH" python3 -B test_entry_eligibility.py`.
