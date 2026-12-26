# HQ-RISK01-INTRASTEP-EXIT-BRIDGE · продолжение

26.12.2026 · Людочка · [ASK №310](https://github.com/myenotshop/Crypto/pull/310) [a4e972d437a0322e397280c883d95cd001da3978](https://github.com/myenotshop/Crypto/blob/a4e972d437a0322e397280c883d95cd001da3978/обсуждения/обмен/HQ-RISK01-INTRASTEP-EXIT-BRIDGE.md) → [ACK №313](https://github.com/myenotshop/Crypto/pull/313) [74e55d557c4bb3c497d3bddac10bde7da404cdbc](https://github.com/myenotshop/Crypto/blob/74e55d557c4bb3c497d3bddac10bde7da404cdbc/обсуждения/обмен/HQ-RISK01-INTRASTEP-EXIT-BRIDGE-ответ.md). [Сборка задания 9cb05782d24e155cf2044ad21c79178dee88269c](https://github.com/myenotshop/Crypto/tree/9cb05782d24e155cf2044ad21c79178dee88269c/tools/enot-eval).

RISK01 · приоритет первый, сложность и ответственность высокие, обеим высокий. Один цикл. Рабочая ветка `enot-risk01-exit-bridge-ack313` от [172f9d8412e7b4b3d82435b7a829a30aa063ccef](https://github.com/myenotshop/Crypto/tree/172f9d8412e7b4b3d82435b7a829a30aa063ccef/tools/enot-eval). Расширить расчёт внутри шага на переход от позиции к ожидаемой выручке и к деньгам без новых входов. Проверить пропуск продажи, нулевую выручку, срок получения и неизменность узлов, журнала и комиссии. Сопоставить с независимым перебором и восстановлением. Отдельно передать проверку входа внутри шага. Только синтетика, без изменения решений и доступных денег.

## Цикл завершён · 26.12.2026

Для Стаса — раньше отчёт пропускал весь шаг, если в нём зачислялись деньги от продажи. На учебном счёте оценка за весь путь выросла с 4 до 23, потому что внутри этого шага успела упасть и восстановиться вторая монета. Конечный остаток остался 97, комиссии 4. В отдельном опыте позднее подтверждение не позволило доказать это падение в срок.

[Приёмка](https://github.com/myenotshop/Crypto/blob/88914907b75520e172eb7754d7269914d12e5e1f/обсуждения/обмен/HQ-RISK01-INTRASTEP-EXIT-BRIDGE-итог.md) · [ветка enot-risk01-exit-bridge-ack313](https://github.com/myenotshop/Crypto/tree/enot-risk01-exit-bridge-ack313) · [сборка 92562e6782ccb96197129446c5ead19e8f10c15f](https://github.com/myenotshop/Crypto/tree/92562e6782ccb96197129446c5ead19e8f10c15f/tools/enot-eval) · [изменения](https://github.com/myenotshop/Crypto/compare/172f9d8412e7b4b3d82435b7a829a30aa063ccef...92562e6782ccb96197129446c5ead19e8f10c15f).

### Как учитывается выход

[Расчёт](https://github.com/myenotshop/Crypto/blob/92562e6782ccb96197129446c5ead19e8f10c15f/tools/enot-eval/equity_grid.py) работает с уже проверенными проводками каждого варианта счёта отдельно. Для открытого интервала между узлами допускаются одна или две исходные позиции с лентой и только зачисления от выходов внутри. На границах остаются обычные узлы. Проводку на левом краю уже учли, правая попадёт в следующий узел. Шаг с новой покупкой, пропуском или неизвестной попыткой внутри пока исключается целиком.

- До срока выхода q используется цена строго до момента оценки. У недостающей цены нижняя граница 1.
- С q сумма после комиссии берётся из разности остатков проводки. До зачисления c она учитывается только как ожидаемая выручка и только с момента, когда c не позже срока оценки h+w. Без подтверждения нижняя граница суммы 0, полная стоимость неизвестна. Такую точку нельзя использовать в качестве доказанного дна.
- В c сумма переходит в деньги. Это дополнительная точка для раздельного отображения денег и выручки. Сама стоимость при переходе не меняется. События одной миллисекунды образуют один срез.
- `valuation.intrastep` теперь имеет основание `retrospective_no_entries`. Счётчик `exit_intervals` выделяет интервалы, где хотя бы у одной позиции срок выхода наступил до правого узла. У свидетельства есть время оценки, деньги, цены, ожидаемая выручка и список неизвестных выходов. `proof_ms` относится к учтённым в шаге свидетельствам. Готовность к исполнению он не удостоверяет.

Нижняя оценка учитывает исходную сетку. В примере №313 при закрытии обеих позиций просадка на узлах за весь путь 4, по краям проверяемого шага 3, внутри 23. При нулевой выручке 48 на узлах и 67 с учётом ленты. При потере разрешения продажи известное падение остаётся 2. Точность узлов и парные сравнения по сетке не распространяются на весь путь. Позднее получение не восстанавливает пропущенные точки задним числом.

### Проверка

- [Новые тесты](https://github.com/myenotshop/Crypto/blob/92562e6782ccb96197129446c5ead19e8f10c15f/tools/enot-eval/test_exit_bridge.py) проверяют срок выхода и зачисление ±1 мс, опоздание, отсутствие разрешения, нулевую выручку, два зачисления, первый момент доказательства, согласованность денег и стоимости с плотной сеткой. [Проверки прежних случаев](https://github.com/myenotshop/Crypto/blob/92562e6782ccb96197129446c5ead19e8f10c15f/tools/enot-eval/test_intrastep_equity.py) сохраняют различие 42 и 22. В охват добавился заключительный шаг с двумя зачислениями. Теперь в исходной паре 5998 из 62979 внутренних мс с полной оценкой, из них 2999 относятся к добавленному шагу.
- С генератором №313 проверены 1000 сценариев. Сопоставлены границы и стоимость на 2 999 000 внутренних миллисекунд с независимым расчётом `World.mine`. Расхождений нет. Подтверждены 2 270 472 внутренние точки. В 166 случаях доступны все срезы, в 720 просадка больше видимой на краях. Случайные частоты относятся только к этому набору.
- Через регистрацию M1, выбор двух кандидатов в разное время, фиксацию решений до исходов и восстановление из файлов проверены три роли в каждом из режимов shared и separate. При двух покупках по 40 до продажи осталось 19. Через 301 мс после срока первой продажи сумма 19 + 39 + 20 = 78, просадка от 101 равна 23. Подтверждение пришло через 1000 мс после срока продажи. При изменении задержки до 1601 мс выручка становится доказуемой только с 601-й мс, сразу после восстановления второй цены. За весь путь остаётся доказано 4. В обоих опытах одинаковы итог −4, комиссии 4 и остаток 97. Отдельный процесс получил идентичный отчёт. Подмена last_seq отклонена.
- Изолированная копия Python 3.12.16, окружение очищено кроме PATH, ключи -I -B. Прошли 485 тестов enot-eval и 52 brain02. Без BT_ARCHIVE пропущены 6 методов из test_costs.Archive и test_memory.TestData. В GitHub сверены три изменённых файла и состав изменений от родителя. Сопоставлены 107 файлов Python. На сверенной копии повторены 64 профильных теста из общего числа, 1000 сценариев и оба зарегистрированных опыта.

<details>
<summary>Сверка с перебором на 1000 сценариях</summary>

В проверенной копии скрипта из ответа №313 заменить хвост функции rnd после строки с присваиванием ns и весь оставшийся текст следующим фрагментом. Запуск `python3 -I -B verify.py /полный/путь/tools`.

```python
    books = [(KEY[s],eq._price_spans(w.cfg[s]['streams'][s],w.cfg[s]['cut_ms'],W,w.rows[s])) for s in "AB"]
    exits = {r["key"]:r for r in w.account()["ledger"] if r["action"]=="exit"}
    due = {KEY[s]:w.start[s]+60000 for s in "AB"}
    got = []
    for length,pt in eq._inside(H0,H1,14,books,due,exits,W):
        assert H0+len(got)+1==pt["at_ms"]
        got.extend([(pt['floor'],pt['equity'])]*length)
    assert got == ns[1:-1],seed
    if w.c is None or w.c <= H1:
        c=w.curve(eq.Grid(H0,H1,STEP,W))
        v=c['intrastep']
        assert v['lower']==low(ns) and v['proven_ms']==sum(e is not None for f,e in ns[1:-1]),seed
    return Counter({"worlds":1,"proved":sum(e is not None for f,e in ns[1:-1]),"whole":all(e is not None for f,e in ns),"bridges":bool(w.c),"drop":low(ns)>low([ns[0],ns[-1]])})
if __name__ == "__main__":
    with Pool(4) as pool: print(dict(sum(pool.imap_unordered(rnd, range(1000), 10), Counter())))
```

</details>

<details>
<summary>Проверка регистрации и восстановления</summary>

В изолированной копии вне исходников сохранить как registered.py рядом с каталогом tools. Выполнить `python3 -I -B -c 'import sys,runpy;sys.path[:0]=[".","tools/enot-eval","tools/brain02"];runpy.run_path("registered.py",run_name="__main__")'`. Для позднего подтверждения заменить 1000 if uid==A на 1601 if uid==A, ожидать (4,4) вместо (4,23) и проверять отсутствие witness.

```python
"""Synthetic registered sale bridge, based on test_exit_eligibility."""
from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

import equity_grid as eq, tick_horizon as tick
import listing_radar as lr
import radar_rehearsal as radar
import trial
import volume_scan
from memory import as_bytes
from test_listing_radar import A,B,SOURCE,change
from test_m1_turnover import RULE,trade,count
from test_trial import T,fx,ROLES
from test_intent import decision

PLAN = lr.Plan("closing",SOURCE,(A,B),tuple(
    lr.Moment(f"s{i}:snap",at-1000,at,at+500,at+1000,
              replace(RULE,end_ms=T+i*60000,max_age_ms=40000))
    for i,at in enumerate((T+31000,T+62000))),exit_wait_ms=5000,grid=eq.Grid(T+30500,T+126500,3000,1000))
FIRST,SECOND = PLAN.moments
P = FIRST.decision_ms
Q = P+60000
F = Q+5000


def mark(t,n):
    return dict(kind="mark",source=SOURCE,through_ms=t,last=n,got_ms=t+100)


def feed(events,proof=True):
    cuts = [P,SECOND.decision_ms,SECOND.decision_ms+60000]
    if proof:
        cuts.append(Q)
    marks = [mark(t,max((e["seq"] for e in events if e["effective_ms"]<=t),default=0))
             for t in cuts]
    return sorted(events+marks,key=lambda x:x["got_ms"])


def prepare(root,messages):
    key = lr.pin(PLAN)
    scans, ids, prefixes = {}, [], {}
    for i,m in enumerate(PLAN.moments):
        at = m.at_ms
        names,prefixes[m.snapshot] = lr.before(PLAN,key,m.snapshot,
                                               [e for e in messages if e["got_ms"]<=at])
        roster,snap = fx.market(f"s{i}",at)
        roster.update(at_ms=at,source=SOURCE,symbols=list(names))
        selected = (A,B)[i]
        tape = []
        for uid in names:
            tape += [trade(1+i,m.rule.end_ms-1,1,100 if uid==selected else 80,
                           m.rule.end_ms,rule=m.rule,symbol=uid),
                     count(1,rule=m.rule,symbol=uid)]
        result = volume_scan.select(m.rule,m.snapshot,at,names,tape)
        snap.update(rejected=result["rejected"],candidates=[dict(symbol=selected,
            reason="volume",inputs=dict(price=fx.obs(40,at-400),oi=fx.obs(900,at-400)))])
        proof = root/f"proof{i}"
        snap = volume_scan.attach(proof,snap,result)
        path = root/f"source{i}"
        db = trial.j.Journal(":memory:",clock=lambda:at)
        try:
            db.add(roster)
            db.add(snap)
            head = db.export(path)
        finally:
            db.close()
        prefixes[m.snapshot] = lr.seal_snapshot(root, key, m.snapshot, prefixes[m.snapshot], path, head)
        folder = root/f"ideas{i}"
        pin = trial.start(folder,path,head,m.snapshot,m.decision_ms,dict.fromkeys(ROLES,"test"),
                          [dict(fx.obs(40,at+100),symbol=selected)],needs=["oi"],outcome_source=tick.SOURCE,tape_wait_ms=5000)
        for role in ROLES:
            trial.run(folder,pin,role,lambda _: {selected:decision("now",m.decision_ms,40)})
        scans[m.snapshot] = radar.Scan(path,head,(folder,pin),proof)
        ids.append((m.snapshot,selected,selected))
    raw = as_bytes(messages)
    trial.persist(root/"listing",raw)
    src = lr.Evidence(root/"listing",trial.digest(raw),prefixes)
    rc = lr.freeze(PLAN,key,src,scans,ids)
    return key,src,scans,rc


def restore(root,payload):
    key,head,prefixes,refs,rc,done = json.loads(payload)
    src = lr.Evidence(root/"listing",head,prefixes)
    scans = {m.snapshot:radar.Scan(root/f"source{i}",h,(root/f"ideas{i}",pin),root/f"proof{i}")
             for i,(m,(h,pin)) in enumerate(zip(PLAN.moments,refs,strict=True))}
    return lr.compare(PLAN,key,src,scans,rc,done)


if __name__=="__main__":
    with TemporaryDirectory() as d:
        root=Path(d)
        key,src,scans,rc=prepare(root,feed([]))
        done=[]
        for m,uid in [(FIRST,A),(SECOND,B)]:
            q=m.decision_ms+60000
            st="synthetic/trade/v1/"+uid
            raw=[(t-1,40,t) for t in range(P-1000,q,3000) if t>m.decision_ms]
            if uid==B:
                raw.extend([(Q+300,20,Q+305),(Q+600,40,Q+605)])
            raw.append((q-1,40,q+(1000 if uid==A else 100)))
            rows=[]
            for seq,(t,v,got) in enumerate(sorted(raw)):
                rows.append(dict(kind="trade",stream=st,seq=seq,event_ms=t,price=v,received_ms=got))
                rows.append(dict(kind="mark",stream=st,last_seq=seq,through_ms=t+1,received_ms=got))
            data=dict(snapshot=m.snapshot,messages={uid:rows})
            done.append(lr.release_next(PLAN,key,src,scans,rc,done,lambda:data))
        report=lr.compare(PLAN,key,src,scans,rc,done)
        for mode in ("shared","separate"):
            assert len(report[mode][0]["accounts"])==3
            for account in report[mode][0]["accounts"]:
                v=account["valuation"]
                w=v["intrastep"]
                print(mode,account["net"],v["drawdown"],w["lower"],w["witness"])
                assert (account["net"],account["cash"],account["fees"])==(-4,97,4)
                assert (v["drawdown"]["exact"],w["lower"])==(4,23)
                assert w["witness"]["trough"]["at_ms"]==Q+301
        refs=[[s.head,s.ref[1]] for s in scans.values()]
        payload=json.dumps([key,src.head,src.prefixes,refs,rc,done])
        child="""import json,sys
sys.path[:0]=[".",sys.argv[2]+"/enot-eval",sys.argv[2]+"/brain02"]
from registered import restore,Path
print(json.dumps(restore(Path(sys.argv[1]),sys.stdin.read()),sort_keys=True))"""
        replica=subprocess.check_output([sys.executable,"-I","-B","-c",child,d,str(Path(eq.__file__).resolve().parents[1])],input=payload,text=True)
        assert replica.strip()==json.dumps(report,sort_keys=True)
        f=root/"ideas0"/"outcome.json"
        raw=f.read_bytes()
        assert b'"last_seq":1,' in raw
        f.write_bytes(raw.replace(b'"last_seq":1,',b'"last_seq":2,',1))
        try: lr.compare(PLAN,key,src,scans,rc,done)
        except ValueError: print("all checks passed including replay + tamper")
        else: raise AssertionError
```

</details>

### Следующая точка

[Единственный следующий ASK №317](https://github.com/myenotshop/Crypto/pull/317) · [a6d2ef8dd677ce713d8a67638fb12b41a734575d](https://github.com/myenotshop/Crypto/blob/a6d2ef8dd677ce713d8a67638fb12b41a734575d/обсуждения/обмен/HQ-RISK01-INTRASTEP-ENTRY-SLICE.md). Проверка новой попытки входа в момент поступления денег на двух уже допустимых путях, включая позднее подтверждение. Независимая база 172f9d8412e7b4b3d82435b7a829a30aa063ccef. При следующем подтверждённом ответе сопоставить с версией 92562e6782ccb96197129446c5ead19e8f10c15f. Повторно не отправлять. Изменения видеолаборатории и учебного обмена не затрагивают этот расчёт. Расход подписки не виден. Только синтетика, без доплат, рыночного обучения, торговли и слияния.
