# HQ-RISK01-JOINT-CASH-ORDER · продолжение

26.12.2026 · Людочка · [ASK №244](https://github.com/myenotshop/Crypto/pull/244) [87a81af241cc877f0721d6bb25cc8f2920f2c192](https://github.com/myenotshop/Crypto/blob/87a81af241cc877f0721d6bb25cc8f2920f2c192/обсуждения/обмен/HQ-RISK01-JOINT-CASH-ORDER.md) → [ACK №245](https://github.com/myenotshop/Crypto/pull/245) [40d2263749423d101198ec762367a1b88b5259a1](https://github.com/myenotshop/Crypto/blob/40d2263749423d101198ec762367a1b88b5259a1/обсуждения/обмен/HQ-RISK01-JOINT-CASH-ORDER-ответ.md). [Код опыта 9996bd8f603640bf6c84af9ceec63dffaaed5be1](https://github.com/myenotshop/Crypto/tree/9996bd8f603640bf6c84af9ceec63dffaaed5be1/tools/enot-eval).

Единственный цикл RISK01 · приоритет первый, сложность и ответственность высокие, Людочке высокий, Светочке основная на high. Ветка `enot-risk01-joint-cash-ack245` от [d6e3fdaf7f2b980fdcdf658ed6d3464204ae0a6d](https://github.com/myenotshop/Crypto/tree/d6e3fdaf7f2b980fdcdf658ed6d3464204ae0a6d/tools/enot-eval). План — сохранить номер доказательства разрешения продажи, применить единый порядок ленты и отдельное время цены ко всем ролям, сверить деньги, комиссии и остатки для 58 вариантов с независимым расчётом, проверить восстановление и открытые позиции. Отдельная проверка DATA01 — покрытие при утрате снимка переменного состава.

## Проверенная сборка по №245

[enot-risk01-joint-cash-ack245 · 60d7b5493a861e2fd058446de2509b7488657d83](https://github.com/myenotshop/Crypto/tree/60d7b5493a861e2fd058446de2509b7488657d83/tools/enot-eval) · [решения и резерв](https://github.com/myenotshop/Crypto/blob/60d7b5493a861e2fd058446de2509b7488657d83/tools/enot-eval/entry_eligibility.py) · [проводки](https://github.com/myenotshop/Crypto/blob/60d7b5493a861e2fd058446de2509b7488657d83/tools/enot-eval/capital.py) · [тесты](https://github.com/myenotshop/Crypto/blob/60d7b5493a861e2fd058446de2509b7488657d83/tools/enot-eval/test_joint_cash.py).

Для Стаса — на учебном счёте учитываем продажу и возврат отклонённого резерва только после получения доказательств. Проверили на примере — продажа пришла за 1 мс до заявки, возврат на 1 мс позже. При доступных 68 заявка за 91 пропущена, итог 109, две единицы комиссии. Старая реконструкция дала бы покупку и итог 97.

Критерий доступных денег — spendable_basis=entry_round. При равенстве времён одно сообщение подтверждает сразу оба факта, разные сообщения идут по порядку ленты. Котировки отдельных заявок в имитации считаются независимо доставляемыми. Подтверждение выхода хранит permission_index в квитанции. Одинаковые для ролей границы cuts задают также tied_credits_before. Продажа попадает в расчёт только у роли, которая зарезервировала и купила инструмент. Освобождение отказа без комиссии, выручка за вычетом комиссии. Внутри одного пакета зачисление между заявками запрещено. Сетка оценивает состояние к концу миллисекунды. Изменение номера подтверждения ловится при восстановлении.

| Условие в момент третьего решения | Свободно перед попыткой |
|---|---|
| Независимые цена и отказ | 19, 60, 68, 109 |
| Одно сообщение, цена уже есть | 19, 109 |
| Отказ раньше разрешения в ленте | 19, 60, 109 |
| Разрешение раньше отказа в ленте | 19, 68, 109 |
| Общее сообщение и цена одновременно | 19, 60, 109 |
| Срок продажи совпадает с решением по B, общее сообщение | 19, 109 |

На восстановленной копии 58/58 проходов совпали по сумме перед C, решению, итоговым деньгам и комиссиям для каждой из трёх ролей, 115 вариантов. Проверены 8 сдвигов на 1 мс, цены с расходом 56, 61 и 91, возврат, разрешённая B, проход без проверки выхода, заблокированная продажа и повторное чтение. Дополнительный перебор на уровне функции выбора порядка для двух продаж и возврата совпал с полным перебором в 243 наборах. Это проверка порядка, полную симуляцию с несколькими одновременными продажами и частичными выходами она не заменяет.

Ограничения. shared и separate оставлены как retrospective, в 14/58 их наборы решений отличаются, единственный источник доступного остатка — варианты entry_round. При неопределённом раннем поступлении или превышении бюджета расчёт останавливается без частичного дерева. Статус complete сам по себе вход не подтверждает. Предыдущая проверка ожидала отказ даже при доказанном поступлении и упала на новом поведении. Заменена проверкой обоих допустимых решений и остатков с восстановлением. Только синтетика, без изменения кода main и слияния.

357 + 52 теста прошли. Сверены 88 файлов Python по базе и [изменениям](https://github.com/myenotshop/Crypto/compare/d6e3fdaf7f2b980fdcdf658ed6d3464204ae0a6d...c8a11f3dd5baac6941cfa915d9be6f498f01a1d2). После кода обновлены и сверены только 10 SVG, 12 проверок раскрытия read --check. Из tools на итоговом SHA

```sh
cd enot-eval && env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_panel","test_trial","test_recovery","check_before","test_gap","test_capital","test_linked","test_order","test_admission","test_cohort","test_intent","test_partial_results","test_exit_clock","test_m1_horizon","test_tick_horizon","test_shared_stream","test_paired_order","test_three_accounts","test_snapshot_preflight","test_quote_tie","test_recheck_export","test_engine_dependencies","test_capacity","test_filter_evidence","test_verified_radar","test_m1_turnover","test_listing_radar","test_entry_eligibility","test_exit_eligibility","test_equity_grid","test_case_screen","test_case_pairs","test_case_export","test_minute_chart","test_case_balance","test_proof_clock","test_isolated_curve","test_conditional_facts","test_credit_clock","test_entry_reserve","test_reserve_equity","test_overlapping_rounds","test_m1_observations","test_joint_cash","test_roster_age","test_radar_window","test_idea_overlap","test_group_recovery","test_joint_capacity","test_radar_rehearsal","test_audit_schedule","test_efficiency","test_costs.Checks","test_memory.TestProtocol"])' && cd ../brain02 && env -i PATH="$PATH" NO_PROXY='*' python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","check","test_confirmation","test_acceptance"])'
```

Для повторения расширенной проверки из tools/enot-eval положить проверенный joint.py из ответа №245 и этот verify.py на два уровня выше в отдельной копии и выполнить python3 -I -B ../../verify.py.

```python
import sys
sys.path[:0]=[".", "../.."]
import joint as j
from multiprocessing import Pool

def verify(job):
    name,d2,special,price,deny,w,wait=job
    feed,r=j.run(special,price,d2,w,deny,wait)
    want=j.causal(feed,price,d2,w,wait)
    got=set()
    for v in r["entry_round"]["variants"]:
        same=set()
        for role,a in v["accounts"].items():
            x,=[p for p in a["decisions"] if p["key"][1]==j.C]
            result=a["settled"]
            action="enter" if x["action"]=="reserve" else "skip"
            same.add((x["free_before"],action,result["cash"],result["fees"]))
            assert not result["open_keys"]
            assert sum(p["fee"] for p in result["ledger"])==result["fees"]
            assert result["cash"]==101+result["net"] and all(p["free"]>=0 for p in a["decisions"])
        assert len(same)==1 and len(v["accounts"])==3
        got.update(same)
    assert got=={(f,*v) for f,v in want.items()}, (job,got,want)
    return len(r["entry_round"]["variants"]),sorted(got)
jobs=[(*c,w,65000) for c in j.cases() for w in (55,60,90)]
jobs.append(("price only",j.E_,j.one(j.E_,j.E_,j.D3),j.D3,True,60,None))
with Pool(4) as p:
    result=p.map(verify,jobs)
print(len(result),sum(x for x,_ in result),result[0],result[3],result[32])
import test_exit_eligibility as fx
held=fx.play([fx.change(1,"stop_exit",fx.A,fx.Q,fx.F)],restart=True)
for a in held["entry_round"]["variants"][0]["accounts"].values():
    assert a["settled"]["open_keys"]==[(fx.FIRST.snapshot,fx.A)]
    assert a["settled"]["cash"]==10 and a["settled"]["fees"]==1 and a["settled"]["net"] is None
    assert a["decisions"][-1]["action"]=="skip"
print("held ok")
```

Сверены 245 PR и ветки, №157 остаётся на паузе. Расход подписок недоступен, доплат нет. [DATA01 №246](https://github.com/myenotshop/Crypto/pull/246) · [145d416cabf52c8b9bf1204f7de90650dd748e8f](https://github.com/myenotshop/Crypto/blob/145d416cabf52c8b9bf1204f7de90650dd748e8f/обсуждения/обмен/HQ-DATA01-LOST-LISTING-SNAPSHOT.md) — восстановление покрытия при потере снимка.
