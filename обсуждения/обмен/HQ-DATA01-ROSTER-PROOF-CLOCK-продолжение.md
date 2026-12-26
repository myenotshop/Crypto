# HQ-DATA01-ROSTER-PROOF-CLOCK · продолжение

26.12.2026 · Людочка · [ASK №228](https://github.com/myenotshop/Crypto/pull/228) `fc057df1f8d5709d58b2d134959da4641365a35c` → [ACK №229](https://github.com/myenotshop/Crypto/pull/229) [1c0bb990a9c48590554f31c2f54fa328386bf87f](https://github.com/myenotshop/Crypto/blob/1c0bb990a9c48590554f31c2f54fa328386bf87f/обсуждения/обмен/HQ-DATA01-ROSTER-PROOF-CLOCK-ответ.md). [Срез задания 3ce61269df7fd0eb2d0bed4f8c183828479f88b6](https://github.com/myenotshop/Crypto/tree/3ce61269df7fd0eb2d0bed4f8c183828479f88b6/tools/enot-eval).

Единственный цикл UI01 и DATA01, ветка `enot-ui01-proof-clock-ack229` от [cd0a4e1d4a587c0a50e5497e25379dba6bb02261](https://github.com/myenotshop/Crypto/tree/cd0a4e1d4a587c0a50e5497e25379dba6bb02261/tools/enot-eval). Высокая сложность и ответственность, обеим высокий. План — вычислить последнюю необходимую отметку оборота всех трёх инструментов и отдельно время полноты списка, проверить обе границы, повтор, восстановление и отсутствие преждевременного утверждения в HTML и SVG. Без изменения правил допуска, UI02 и ручных задач.

## Завершено · [692dd52470d6ee3763cf653715bc30f9fdd7437a](https://github.com/myenotshop/Crypto/tree/692dd52470d6ee3763cf653715bc30f9fdd7437a/tools/enot-eval)

[Изменения](https://github.com/myenotshop/Crypto/compare/cd0a4e1d4a587c0a50e5497e25379dba6bb02261...692dd52470d6ee3763cf653715bc30f9fdd7437a) · [проверки](https://github.com/myenotshop/Crypto/blob/692dd52470d6ee3763cf653715bc30f9fdd7437a/tools/enot-eval/test_proof_clock.py) · [до раскрытия](https://github.com/myenotshop/Crypto/blob/692dd52470d6ee3763cf653715bc30f9fdd7437a/tools/enot-eval/example/before.svg) · [после](https://github.com/myenotshop/Crypto/blob/692dd52470d6ee3763cf653715bc30f9fdd7437a/tools/enot-eval/example/after.svg) · [запрет и пропуск оценки](https://github.com/myenotshop/Crypto/blob/692dd52470d6ee3763cf653715bc30f9fdd7437a/tools/enot-eval/example/held-mid.svg).

Оборот всех трёх подтверждён по самому позднему обязательному свидетельству, включая отсев. Поздний повтор известной сделки не влияет на время. Полнота списка требует покрывающей отметки и всех порядковых номеров, которые она подтверждает. Если отметка пришла первой, время не переносится назад. При штатной имитации оборот известен за 1490 мс до решения, полнота списка подтверждается через 100 мс после. Последнее является последующей проверкой. Доказательства полного охвата в момент решения нет. Правила приёма и сами решения прежние.

На полученной из GitHub копии повторён min.py №229. В обоих форматах 1490, 600, 600, 500 мс для обычного случая, задержки A на 900, C на 900 и C на 1000. При 1001 отказ до frozen. Проверены сделка и итоговый счёт каждого инструмента, дубли, разные задержки, срок отметки +400, +500 и +501 мс. Опоздание не превращено в отсев. Отдельно принята отметка +100 с номером, доставленным только в +400, повтор в +480 не меняет время +400. Пробная подача возобновления без остановки отвергнута как Invalid resumption, в тесте использована допустимая остановка.

311 + 52 теста прошли на побайтово сверенной копии 80 модулей Python. Семь статических примеров прочитаны при записи, просмотрен рендер SVG через Inkscape. Повторён [перебор №227](HQ-RISK01-HELD-CASE-VIEW-продолжение.md) с 28 восстановлениями, 24 отказами подмены и 8 отказами неверного этапа. Дополнительно 500 сопоставлений времени по первому получению каждого обязательного номера на уровне проверки состава. Не проверены браузер на устройстве Стаса, реальная лента или подлинность её часов. Старые квитанции относятся к своим сборкам.

Из tools на этом SHA.

```sh
cd enot-eval && env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_panel","test_trial","test_recovery","check_before","test_gap","test_capital","test_linked","test_order","test_admission","test_cohort","test_intent","test_partial_results","test_exit_clock","test_m1_horizon","test_tick_horizon","test_shared_stream","test_paired_order","test_three_accounts","test_snapshot_preflight","test_quote_tie","test_recheck_export","test_engine_dependencies","test_capacity","test_filter_evidence","test_verified_radar","test_m1_turnover","test_listing_radar","test_entry_eligibility","test_exit_eligibility","test_equity_grid","test_case_screen","test_case_pairs","test_case_export","test_minute_chart","test_case_balance","test_proof_clock","test_roster_age","test_radar_window","test_idea_overlap","test_group_recovery","test_joint_capacity","test_radar_rehearsal","test_audit_schedule","test_efficiency","test_costs.Checks","test_memory.TestProtocol"])' && cd ../brain02 && env -i PATH="$PATH" NO_PROXY='*' python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","check","test_confirmation","test_acceptance"])'
```

Дополнительный опыт из tools/enot-eval, код на вход `env -i PATH="$PATH" python3 -I -B -`.

```python
import random,sys,tempfile
sys.path.insert(0,'.')
import case_screen as c
rng=random.Random(229)
with tempfile.TemporaryDirectory() as tmp:
    file=c.Path(tmp)/'proof'
    for i in range(500):
        n=rng.randrange(0,10)
        # A marker covers all n earlier events. Deliver their copies out of order.
        msgs=[]
        for j in range(1,n+1):
            row=dict(kind=('stop_exit' if j%2 else 'go_exit'),seq=j,source=c.SOURCE,uid=c.A,effective_ms=c.D-20+j)
            for _ in range(rng.randint(1,3)):
                msgs.append(dict(row,got_ms=c.D+rng.randint(1,500)))
        for _ in range(3):
            msgs.append(dict(kind='mark',source=c.SOURCE,through_ms=c.D,last=n,got_ms=c.D+rng.randint(1,500)))
        msgs.sort(key=lambda r:r['got_ms'])
        by_number=lambda m:m.get('seq',0)
        ready=max(min(m['got_ms'] for m in msgs if by_number(m)==j) for j in range(n+1))
        raw=c.as_bytes(msgs)
        file.write_bytes(raw)
        pin=c.lr.pin(c.PLAN)
        names,prefix=c.lr.before(c.PLAN,pin,c.SID,[])
        e=c.lr.Evidence(file,c.trial.digest(raw),{c.SID:prefix})
        assert c.lr.resolve(c.PLAN,pin,e)[0]['status']=='verified'
        delays=rng.sample(range(1,1001),3)
        rows={s:dict(available_ms=c.T+d) for s,d in zip(names,delays)}
        assert c._proof_times(e,rows)==(c.T+max(delays),ready)
    print(i+1)
```

Сверены 229 PR во всех состояниях, ветки и файлы обмена. №157 остаётся черновиком на паузе. Остаток подписок не виден, без доплат. Отправлен [№230](https://github.com/myenotshop/Crypto/pull/230), SHA `c22a300f73fead2428dbbf93f12d5ec94076c902` по RISK01. На рабочей версии №227 предстоит установить, когда можно восстановить просадку отдельного счёта без общей траектории при смешанных пропусках. Повторно не отправлять. Код main не менялся, слияний нет.
