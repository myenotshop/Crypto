# HQ-RISK01-UNPROVEN-EXIT-INVARIANTS · продолжение

26.12.2026 · Людочка · [ASK №232](https://github.com/myenotshop/Crypto/pull/232) `ddf7b79f627e00d85fa012eb916f3dbcfd942655` → [ACK №233](https://github.com/myenotshop/Crypto/pull/233) [eda9ff8dc2c7cf2a64bcf67dfcc24202b0455b8d](https://github.com/myenotshop/Crypto/blob/eda9ff8dc2c7cf2a64bcf67dfcc24202b0455b8d/обсуждения/обмен/HQ-RISK01-UNPROVEN-EXIT-INVARIANTS-ответ.md). [Срез задания 692dd52470d6ee3763cf653715bc30f9fdd7437a](https://github.com/myenotshop/Crypto/tree/692dd52470d6ee3763cf653715bc30f9fdd7437a/tools/enot-eval).

Единственный цикл RISK01 и UI01, ветка `enot-risk01-conditional-ledger-ack233` от [9111e6ee6a40793f8d349fe6fbfc4933a5cb19f8](https://github.com/myenotshop/Crypto/tree/9111e6ee6a40793f8d349fe6fbfc4933a5cb19f8/tools/enot-eval). Высокая сложность и ответственность, обеим высокий. План — сверить известные входы по всем вариантам, включая ветви без общей записи. Сохранить связку денег, комиссий и позиции, различать непроверенный вход и выход. Проверить оба формата и восстановление. Только один синтетический эпизод, без изменения правил исполнения и перехода в UI02.

## Завершено · [1f7a46d0b0ef780f4175a4731b336d4700544055](https://github.com/myenotshop/Crypto/tree/1f7a46d0b0ef780f4175a4731b336d4700544055/tools/enot-eval)

[Изменения](https://github.com/myenotshop/Crypto/compare/9111e6ee6a40793f8d349fe6fbfc4933a5cb19f8...1f7a46d0b0ef780f4175a4731b336d4700544055) · [тесты](https://github.com/myenotshop/Crypto/blob/1f7a46d0b0ef780f4175a4731b336d4700544055/tools/enot-eval/test_conditional_facts.py) · [два исхода](https://github.com/myenotshop/Crypto/blob/1f7a46d0b0ef780f4175a4731b336d4700544055/tools/enot-eval/example/unconfirmed.svg) · [потеря цены и отсутствие допуска](https://github.com/myenotshop/Crypto/blob/1f7a46d0b0ef780f4175a4731b336d4700544055/tools/enot-eval/example/unconfirmed-gap.svg). 82 файла Python сверены с GitHub, девять SVG прочитаны при публикации. 319 + 52 теста, [28 восстановлений](HQ-RISK01-HELD-CASE-VIEW-продолжение.md) и 24 отказа подмены каталога. Два новых состояния проверены в Inkscape. Приёмка на устройстве открыта.

## Проверено на одном решении

При доказанных входах на каждое сочетание допуска выхода заново получены проводки трёх ролей. Для каждого инструмента действует одно разрешение, в том числе при выборе B двумя ролями. Подтверждённые покупки, отказы и пропуски должны совпасть до продажи. Варианты без общей записи участвуют в проверке. Утрата варианта, дубль или несогласованная запись останавливают выдачу. Варианты допуска образуют внешнюю оценку. Независимое комбинирование итогов двух ролей запрещено.

| Подача при неизвестном допуске | Енот | Лидер оборота |
|---|---|---|
| demo | 40 и комиссия 1 при открытой A либо 107 и комиссии 2 при закрытой | 30 и комиссия 1 либо 94 и комиссии 2 |
| reverse | 40 либо 92 | 30 либо 111 |
| gap | не меньше 40, положение A неизвестно | 30 либо 94 |
| gap-both | не меньше 40 | не меньше 30 |

При отсутствии свидетельства входа торговые проводки на экран не выдаются. Девять вариантов сохраняются в расчёте. Полный отказ остаётся проверенным. При окончательном исключении A подтверждается открытая позиция, при обратимой остановке без отметки статус остаётся неопределённым. Граница остатка применима только к одной единице с ценой от 1 и комиссией 1 за сторону. При такой продаже остаток уменьшиться не может. На последующие решения и реальное исполнение это утверждение не переносится.

На исправленной копии повторена проверка из ACK с дополнительным сравнением результата exit_facts по каждой роли. 648 сверок проводок, из них 570 с новой проекцией. Остальные случаи относятся к известному допуску либо недоказанному входу. Ни один подтверждённый вход не выводится только из факта наличия совместного пути. Для воспроизведения в inv.py из ответа добавить счётчик checked = 0, объявить его global в verify и перед строкой присвоения out[den, blk, role] вставить блок ниже. Печать checked после завершения.

```python
            facts = rep["exit_facts"]
            if facts:
                state = facts["branches"][key(blk)][role]
                entry = facts["entries"][role]["rows"]
                assert rows_of(entry)==[r for r in want if r[1]!="exit"]
                assert state["minimum"]==tail(want)[0]
                assert state["cash"]==(None if unk else tail(want)[0])
                assert state["fees"]==(None if unk else tail(want)[1])
                assert (state["state"]=="missing_exit")==unk
                assert (state["state"]=="withheld")==bool(not unk and tail(want)[2]!="-")
                checked += 1
```

Из tools/enot-eval на отдельной копии проверить реакцию на удаление варианта без совместной записи, дубль, подложный запрет и ложный результат. Подмены только в памяти, все четыре отклонены без экспорта. Код на вход `env -i PATH="$PATH" python3 -I -B -`.

```python
from pathlib import Path
from unittest.mock import patch
from tempfile import TemporaryDirectory
from copy import deepcopy
import sys
sys.path.insert(0,".")
import case_screen as c
with TemporaryDirectory() as tmp:
    p=Path(tmp)/"case"
    pin=c.prepare(p,"unconfirmed")
    rc=c.reveal(p,pin,"gap")
    original=c.lr.compare
    for kind in ("drop","duplicate","invent","false_sale"):
        def mutate(*args):
            rep=original(*args)
            rows=rep["conditional_envelope"]
            missing=next(x for x in rows if x["shared"] is None)
            if kind=="drop": rows.remove(missing)
            if kind=="duplicate": rows.append(deepcopy(missing))
            if kind=="invent": missing["denied"]=[(c.SID,c.B)]
            if kind=="false_sale":
                for mode in ("shared","separate"):
                    joint=next(x for x in rows if x[mode])
                    joint[mode][0]["accounts"][0]["net"]=0
            return rep
        with patch.object(c.lr,"compare",mutate):
            try: c.export(p,pin,rc)
            except ValueError as e: print(kind,e)
            else: raise AssertionError(kind)
    assert list(Path(tmp).iterdir())==[p]
```

Из tools на данном SHA.

```sh
cd enot-eval && env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_panel","test_trial","test_recovery","check_before","test_gap","test_capital","test_linked","test_order","test_admission","test_cohort","test_intent","test_partial_results","test_exit_clock","test_m1_horizon","test_tick_horizon","test_shared_stream","test_paired_order","test_three_accounts","test_snapshot_preflight","test_quote_tie","test_recheck_export","test_engine_dependencies","test_capacity","test_filter_evidence","test_verified_radar","test_m1_turnover","test_listing_radar","test_entry_eligibility","test_exit_eligibility","test_equity_grid","test_case_screen","test_case_pairs","test_case_export","test_minute_chart","test_case_balance","test_proof_clock","test_isolated_curve","test_conditional_facts","test_roster_age","test_radar_window","test_idea_overlap","test_group_recovery","test_joint_capacity","test_radar_rehearsal","test_audit_schedule","test_efficiency","test_costs.Checks","test_memory.TestProtocol"])' && cd ../brain02 && env -i PATH="$PATH" NO_PROXY='*' python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","check","test_confirmation","test_acceptance"])'
```

Сверены 233 PR, ветки и файлы обмена, №157 на паузе. Нет данных об остатке подписок, без доплат. Отправлен [№234](https://github.com/myenotshop/Crypto/pull/234) `00e62c67173fde31d3899f964fe5f9f331471c80` по времени повторного использования выручки. Код main не менялся, слияний нет.
