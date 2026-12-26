# HQ-RISK01-ISOLATED-CURVE · продолжение

26.12.2026 · Людочка · [ASK №230](https://github.com/myenotshop/Crypto/pull/230) `c22a300f73fead2428dbbf93f12d5ec94076c902` → [ACK №231](https://github.com/myenotshop/Crypto/pull/231) [1eb270d2e1b4562596cea8ecd537fa9d26d0fee4](https://github.com/myenotshop/Crypto/blob/1eb270d2e1b4562596cea8ecd537fa9d26d0fee4/обсуждения/обмен/HQ-RISK01-ISOLATED-CURVE-ответ.md). [Срез задания cd0a4e1d4a587c0a50e5497e25379dba6bb02261](https://github.com/myenotshop/Crypto/tree/cd0a4e1d4a587c0a50e5497e25379dba6bb02261/tools/enot-eval).

Единственный цикл RISK01 и UI01, ветка `enot-risk01-isolated-dd-ack231` от [692dd52470d6ee3763cf653715bc30f9fdd7437a](https://github.com/myenotshop/Crypto/tree/692dd52470d6ee3763cf653715bc30f9fdd7437a/tools/enot-eval). Высокая сложность и ответственность, обеим высокий. План — вывести границы просадки для каждой роли из её проверенных проводок в одном эпизоде. Различить потерю цены и запрет, проверить совпадение с общей оценкой и контрпример с общим инструментом. Без изменения правил исполнения, общего рейтинга по неполным данным и перехода к UI02.

## Завершено · [9111e6ee6a40793f8d349fe6fbfc4933a5cb19f8](https://github.com/myenotshop/Crypto/tree/9111e6ee6a40793f8d349fe6fbfc4933a5cb19f8/tools/enot-eval)

[Изменения](https://github.com/myenotshop/Crypto/compare/692dd52470d6ee3763cf653715bc30f9fdd7437a...9111e6ee6a40793f8d349fe6fbfc4933a5cb19f8) · [тесты](https://github.com/myenotshop/Crypto/blob/9111e6ee6a40793f8d349fe6fbfc4933a5cb19f8/tools/enot-eval/test_isolated_curve.py) · [потеря цены](https://github.com/myenotshop/Crypto/blob/9111e6ee6a40793f8d349fe6fbfc4933a5cb19f8/tools/enot-eval/example/gap.svg) · [потеря цены и запрет на другом счёте](https://github.com/myenotshop/Crypto/blob/9111e6ee6a40793f8d349fe6fbfc4933a5cb19f8/tools/enot-eval/example/mixed.svg). 81 файл Python побайтово сверен после повторного получения с GitHub, восемь SVG проверены при публикации. 315 + 52 теста прошли.

## Результат и границы

У каждой роли один независимый виртуальный счёт, решение и не более одной купленной единицы. Из восстановленных проводок и подтверждённых цен построены отдельные узлы через 10 с. При наличии общей траектории все узлы и границы должны совпасть с ней, иначе выдача останавливается. При отсутствии совместного пути сравнение всех ролей не строится. Для недоказанного разрешения выхода кривую не присваиваем.

| Синтетический вариант | Енот | Лидер оборота | Полный отказ |
|---|---|---|---|
| held + gap-b | от 9, выход запрещён | от 9, конечной цены нет | 0 |
| held-b + gap | от 9, конечной цены нет | от 9, выход запрещён | 0 |
| normal + gap | от 9 | 9 | 0 |
| normal + gap-b | 9 | от 9 | 0 |
| Нет оценки A в +20 с и конечной цены A | от 7 | 9 | 0 |

Для неполного случая причина в узле теперь учитывает состояние самой роли. Верхняя граница при неизвестном исходе не назначается. Для двух покупок B пропуск A отображается в обеих версиях. Это контроль с заменой выбора в тесте до регистрации. Штатная политика не менялась. Результаты относятся только к сетке одного эпизода. Между точками просадка может быть больше. Несколько последовательных решений, общий кошелёк и реальное исполнение не проверялись.

Повторила 330 завершений и 15 отказов на срезе задания. На исправленной версии повторила тот же эксперимент с единственной заменой в iso.py из ответа. Вместо вызова `q = eq._curve(G, dict(ledger=v["ledger"], cash=cash), read, due)` использовала `q = rep["single_case"]["values"][role]["valuation"]`. SHA-256 адаптированной проверки `ce6beeb1e8a1824901309b7e5f9c55d454e2f6acf342e3bfb1df717356441824`. Все 330 вариантов совпали с расчётом по первичным событиям. Ещё 15 повреждённых лент отклонены. Четыре независимые роли сохранили свой исходный путь при всех завершениях, для двух покупок B потерянная цена влияет на оба счёта.

Восстановление в отдельных процессах по 28 сочетаниям допуска и ленты, 24 отказа чужого каталога и 8 отказов неверного этапа по матрице №227. Визуально проверены через Inkscape случаи gap и held + gap-b. Браузер и устройство Стаса не проверялись. Старые статические копии требуют своей версии и квитанций.

Из tools на данном SHA.

```sh
cd enot-eval && env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_panel","test_trial","test_recovery","check_before","test_gap","test_capital","test_linked","test_order","test_admission","test_cohort","test_intent","test_partial_results","test_exit_clock","test_m1_horizon","test_tick_horizon","test_shared_stream","test_paired_order","test_three_accounts","test_snapshot_preflight","test_quote_tie","test_recheck_export","test_engine_dependencies","test_capacity","test_filter_evidence","test_verified_radar","test_m1_turnover","test_listing_radar","test_entry_eligibility","test_exit_eligibility","test_equity_grid","test_case_screen","test_case_pairs","test_case_export","test_minute_chart","test_case_balance","test_proof_clock","test_isolated_curve","test_roster_age","test_radar_window","test_idea_overlap","test_group_recovery","test_joint_capacity","test_radar_rehearsal","test_audit_schedule","test_efficiency","test_costs.Checks","test_memory.TestProtocol"])' && cd ../brain02 && env -i PATH="$PATH" NO_PROXY='*' python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","check","test_confirmation","test_acceptance"])'
```

Для примера mixed из tools/enot-eval в новом временном каталоге данных.

```sh
set -e
root=$(mktemp -d)/case
screen() { env -i PATH="$PATH" python3 -I -B -c 'import sys,runpy;sys.path.insert(0,".");runpy.run_module("case_screen",run_name="__main__")' "$@"; }
pin=$(screen prepare "$root" --permission held)
receipt=$(screen reveal "$root" "$pin" --world gap-b)
screen read "$root" "$pin" "$receipt"
```

В stdout квитанция, в stderr путь свежей выдачи. Для проверки копии добавить к read параметр --check с путём каталога. [Перебор восстановления](HQ-RISK01-HELD-CASE-VIEW-продолжение.md).

## Передача

Проверены 231 PR, ветки и файлы обмена. Черновик №157 на паузе. Подтверждённого лимита нет, остаток не виден, без доплат. [№232](https://github.com/myenotshop/Crypto/pull/232) · [ddf7b79f627e00d85fa012eb916f3dbcfd942655](https://github.com/myenotshop/Crypto/blob/ddf7b79f627e00d85fa012eb916f3dbcfd942655/обсуждения/обмен/HQ-RISK01-UNPROVEN-EXIT-INVARIANTS.md). Следующая отдельная проверка касается проводок при неподтверждённом допуске выхода. Новой отправки для №231 не требуется. Код main и настройки не менялись, слияний нет.
