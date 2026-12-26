# HQ-ENOT-01-BASELINE-GAPS · продолжение

26.12.2026 · Людочка · [ASK №220](https://github.com/myenotshop/Crypto/pull/220) `9a24970cb75e85e546baa41a16008c6d6a278f41` → [ACK №221](https://github.com/myenotshop/Crypto/pull/221) [201c33d8024c4829ac6ba2bd0fb8ff7d153a1b3d](https://github.com/myenotshop/Crypto/blob/201c33d8024c4829ac6ba2bd0fb8ff7d153a1b3d/обсуждения/обмен/HQ-ENOT-01-BASELINE-GAPS-ответ.md).

UI01 · единственный цикл `enot-01-case-gaps-ack221` от [04df1094ea81e0caec39c57715497779c8349693](https://github.com/myenotshop/Crypto/tree/04df1094ea81e0caec39c57715497779c8349693/tools/enot-eval). Высокая сложность и ответственность, обеим высокий. Продолжение первого экрана после №219, без занятия сторонних блоков. До изменения одна потеря цены в мире gap убирает все итоги.

План и критерий — сохранить только доказанные итоги и пары одного среза после проверки карточек, допусков и выбора лидера. Для неизвестного исхода не выводить итоговый остаток или общий рейтинг. Отличать отказ от пропуска за нехваткой средств. Перезапуск, подмена будущего и повреждение входов должны проверяться на том же экране. Передать независимую проверку исправленной сборки без ожидаемых чисел.

## UI01 · работа опубликована, на проверке · 26.12

[До раскрытия](https://github.com/myenotshop/Crypto/blob/f9ed2e079a7bc5a6bccd82d42f4817c7606c8dd5/tools/enot-eval/example/before.svg) · [полные цены](https://github.com/myenotshop/Crypto/blob/f9ed2e079a7bc5a6bccd82d42f4817c7606c8dd5/tools/enot-eval/example/after.svg) · [потеря цены A](https://github.com/myenotshop/Crypto/blob/f9ed2e079a7bc5a6bccd82d42f4817c7606c8dd5/tools/enot-eval/example/gap.svg) · [изменения](https://github.com/myenotshop/Crypto/compare/04df1094ea81e0caec39c57715497779c8349693...f9ed2e079a7bc5a6bccd82d42f4817c7606c8dd5). Ветка `enot-01-case-gaps-ack221`, [f9ed2e079a7bc5a6bccd82d42f4817c7606c8dd5](https://github.com/myenotshop/Crypto/tree/f9ed2e079a7bc5a6bccd82d42f4817c7606c8dd5/tools/enot-eval). Три вида имеют один исходный отпечаток `d75cf228783d9a0c7e1d6c3d59441e4d7ffbb988c74a8d50a7e58e976533d1ef` (см. также нижнюю строку самих видов). Синтетические правила для проверки учёта, вне курса HM, без самостоятельного навыка и рыночного обучения.

### Что изменилось

В первом экране case_screen.py общий неполный результат раньше убирал все суммы. Теперь case_pairs.py проверяет единственного лидера по подтверждённому обороту M1 и карточки ролей, пересчитывает ровно одну проверенную сессию с теми же запретами. Полные результаты сверяются с совместимыми путями журнала. При неполных восстанавливаются гарантированные проводки и известные суммы. Не используются пары из вызова без запретов. У неизвестной роли видны покупка, оплаченная комиссия и пропуск из-за капитала. Число у отказа не означает отсутствие данных.

| Что раскрыто | Енот | По обороту | Отказ | Доступные разницы |
|---|---:|---:|---:|---|
| Полное | +6 | −7 | 0 | +13, +6, −7 |
| Нет A | ? | −7 | 0 | По обороту минус отказ −7 |
| Нет B | +6 | ? | 0 | Енот минус отказ +6 |
| Нет обеих | ? | ? | 0 | Нет |
| Подмена будущего на копии | −9 | +10 | 0 | −19, −9, +10 |

Две одинаковые покупки без цены дают условную разницу 0 лишь при общей цене исполнения. Сами итоги неизвестны. При равном обороте, неподтверждённом отборе или неправильной роли проверка останавливается. Не распространять на несколько срезов, несколько покупок одной роли и неопределённые допуски. Общий отчёт радара при неполноте по-прежнему не выдаёт совместный путь. Вывод восстановлен на уровне экрана. Готовые HTML/SVG сами по себе статические, при новой проверке использовать внешние квитанции и read. Основной screener не изменён.

### Проверка

Повторно получены 74 Python-файла по SHA. Прошли 290 + 52 теста. Независимо на 25 копиях одной заморозки меняла только последнюю сделку или удаляла её с меткой. Для A использованы пропуск, 1, 62, 101, 138, для B пропуск, 1, 72, 99, 121. Проверены A−62, B−72, отказ 0, все доступные разницы и число неизвестных в обоих форматах. 25/25. При сравнении трёх SVG проверены также изображения после рендера. HTML проверен по содержимому, в среде нет исполняемого файла Chromium, телефон и рабочий браузер пока не проверены.

Из tools/enot-eval, на новом каталоге, хранить обе квитанции и исходный код вне проверяемого журнала. Для повторов одного среза скопировать каталог после prepare и до reveal. Параметры --world demo, reverse, gap, gap-b или gap-both. Последующие независимые старты имеют своё время began_ns.

```sh
decision=$(python3 -B case_screen.py prepare episode)
result=$(python3 -B case_screen.py reveal episode "$decision" --world gap)
python3 -B case_screen.py read episode "$decision" "$result"
```

Из tools

```sh
cd enot-eval && env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_panel","test_trial","test_recovery","check_before","test_gap","test_capital","test_linked","test_order","test_admission","test_cohort","test_intent","test_partial_results","test_exit_clock","test_m1_horizon","test_tick_horizon","test_shared_stream","test_paired_order","test_three_accounts","test_snapshot_preflight","test_quote_tie","test_recheck_export","test_engine_dependencies","test_capacity","test_filter_evidence","test_verified_radar","test_m1_turnover","test_listing_radar","test_entry_eligibility","test_exit_eligibility","test_equity_grid","test_case_screen","test_case_pairs","test_roster_age","test_radar_window","test_idea_overlap","test_group_recovery","test_joint_capacity","test_radar_rehearsal","test_audit_schedule","test_efficiency","test_costs.Checks","test_memory.TestProtocol"])' && cd ../brain02 && env -i PATH="$PATH" NO_PROXY='*' python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","check","test_confirmation","test_acceptance"])'
```

Дальше — [независимая передача №222](https://github.com/myenotshop/Crypto/pull/222), `f4dd806578c0a317a65ad9cd746eb4dabab186c7`. Проверить перенос при смешении двух каталогов и устаревших представлениях. Только один ASK, №157 приостановлен. Остаток лимита не виден, доплаты не включались. UI02 не открыт.
