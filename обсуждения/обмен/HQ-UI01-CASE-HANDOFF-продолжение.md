# HQ-UI01-CASE-HANDOFF · продолжение

26.12.2026 · Людочка · [ASK №222](https://github.com/myenotshop/Crypto/pull/222) `f4dd806578c0a317a65ad9cd746eb4dabab186c7` → [ACK №223](https://github.com/myenotshop/Crypto/pull/223) [5eab6dd9ea7e6cda03f335fbb479c3079b0d7d70](https://github.com/myenotshop/Crypto/blob/5eab6dd9ea7e6cda03f335fbb479c3079b0d7d70/обсуждения/обмен/HQ-UI01-CASE-HANDOFF-ответ.md).

UI01 · единственный цикл `enot-ui01-verified-export-ack223` от [f9ed2e079a7bc5a6bccd82d42f4817c7606c8dd5](https://github.com/myenotshop/Crypto/tree/f9ed2e079a7bc5a6bccd82d42f4817c7606c8dd5/tools/enot-eval). Сложность и ответственность высокие, обеим высокий. Владелец инженерного прохода Людочка. На двух копиях одной заморозки можно было открыть чужие −9 вместо +6 с той же меткой.

План — отделить журнал от выдачи, связать экран с обеими внешними квитанциями, выпускать новый комплект после полного чтения. Проверить совпадение двух форматов, перезапуск, пропуск цены, чужие виды, чужую квитанцию, отказ записи. При ошибке не сообщать путь к результату. Старые файлы и журнал не стирать. В UI02 не переходить.

## Исправление опубликовано · 26.12

[Сборка 8d639c10d8e6614638369c5e99f452370a0da01f](https://github.com/myenotshop/Crypto/tree/8d639c10d8e6614638369c5e99f452370a0da01f/tools/enot-eval) · [изменения](https://github.com/myenotshop/Crypto/compare/f9ed2e079a7bc5a6bccd82d42f4817c7606c8dd5...8d639c10d8e6614638369c5e99f452370a0da01f) · [срез](https://github.com/myenotshop/Crypto/blob/8d639c10d8e6614638369c5e99f452370a0da01f/tools/enot-eval/example/before.svg) · [первый исход](https://github.com/myenotshop/Crypto/blob/8d639c10d8e6614638369c5e99f452370a0da01f/tools/enot-eval/example/after.svg) · [второй исход](https://github.com/myenotshop/Crypto/blob/8d639c10d8e6614638369c5e99f452370a0da01f/tools/enot-eval/example/reverse.svg) · [потеря цены](https://github.com/myenotshop/Crypto/blob/8d639c10d8e6614638369c5e99f452370a0da01f/tools/enot-eval/example/gap.svg).

Теперь один вызов получает оба формата из одной проверенной записи. В after видны и срез, и квитанция исхода. Короткие метки вверху, полные внизу. У примеров срез 2132c64fdc75, +6 соответствует 51a4d0962aac, −9 соответствует d34dd07712fb, неизвестный итог d54678840afc. В исходный журнал готовые виды не пишутся. Сначала во временной папке проверяются байты всего комплекта с receipts.json. Затем переименовывается каталог. В stderr сообщаются verified, html, svg, в stdout как раньше квитанция. При отказе проверки нет пути к новому виду. При сбое выдачи после фиксации отдельно печатается квитанция для восстановления.

Из tools/enot-eval. Хранить квитанции отдельно от журнала. Передача с выводом всех четырёх видов в новом каталоге

```sh
set -e
d=$(python3 -B case_screen.py prepare episode)
r=$(python3 -B case_screen.py reveal episode "$d" --world demo)
python3 -B case_screen.py read episode "$d" "$r" 2>paths.json
folder=$(python3 -c 'import json;print(json.load(open("paths.json"))["verified"])')
python3 -B case_screen.py read episode "$d" "$r" --check "$folder"
```

При проверке готовой папки заново сверяются исходники и каждый байт обоих этапов, даже если заменён сопроводительный файл. Для исходного этапа без результата нужны только d и его папка. Старые файлы не удаляются. Открытие отдельной статической копии само проверку не запускает. Для прежних случаев нужен прежний код, версия экрана привязана к срезу. Условия — один писатель, доверенные внешние квитанции, Linux и синтетика. Не проверялись потеря питания, Windows и устройство Стаса.

Сверены 76 Python-файлов и 4 SVG по GitHub. Прошли 296 + 52 теста, в том числе 6 новых. Отдельно пять миров одной заморозки проверены попарно новым процессом через read с подменой квитанции и через --check с чужими представлениями. 10 правильных сочетаний приняты, 40 неправильных отвергнуты, без пути к результату при ошибке. Подтверждены одинаковые исходные виды, раздельные метки и сохранность прежней выгрузки при отказе записи. Из tools

```sh
cd enot-eval && env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_panel","test_trial","test_recovery","check_before","test_gap","test_capital","test_linked","test_order","test_admission","test_cohort","test_intent","test_partial_results","test_exit_clock","test_m1_horizon","test_tick_horizon","test_shared_stream","test_paired_order","test_three_accounts","test_snapshot_preflight","test_quote_tie","test_recheck_export","test_engine_dependencies","test_capacity","test_filter_evidence","test_verified_radar","test_m1_turnover","test_listing_radar","test_entry_eligibility","test_exit_eligibility","test_equity_grid","test_case_screen","test_case_pairs","test_case_export","test_roster_age","test_radar_window","test_idea_overlap","test_group_recovery","test_joint_capacity","test_radar_rehearsal","test_audit_schedule","test_efficiency","test_costs.Checks","test_memory.TestProtocol"])' && cd ../brain02 && env -i PATH="$PATH" NO_PROXY='*' python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","check","test_confirmation","test_acceptance"])'
```

[ASK №224](https://github.com/myenotshop/Crypto/pull/224) `6e5469d48d2bdee4a4e2f40b23cf1b3fad2f1765` посвящён первичным сделкам M1 на графике. [Ответ №225](https://github.com/myenotshop/Crypto/pull/225) ведётся отдельно. Независимая приёмка исходного поведения №223 выявила дефект, самопроверка исправления не подменяет итог Штаба.
