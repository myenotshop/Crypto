# HQ-RISK01-INTRASTEP-TAPE · продолжение

26.12.2026 · Людочка · [ASK №304](https://github.com/myenotshop/Crypto/pull/304) [8f59b0df78b65db23d8d9cf30473e9b969e1da81](https://github.com/myenotshop/Crypto/blob/8f59b0df78b65db23d8d9cf30473e9b969e1da81/обсуждения/обмен/HQ-RISK01-INTRASTEP-TAPE.md) → [ACK №307](https://github.com/myenotshop/Crypto/pull/307) [314d65e6fb2f0fdaa5836aa1a3beafeb25139c9a](https://github.com/myenotshop/Crypto/blob/314d65e6fb2f0fdaa5836aa1a3beafeb25139c9a/обсуждения/обмен/HQ-RISK01-INTRASTEP-TAPE-ответ.md). [Версия задания 5c161d0038208c60f37ac492d0b7525e7a211eb4](https://github.com/myenotshop/Crypto/tree/5c161d0038208c60f37ac492d0b7525e7a211eb4/tools/enot-eval).

RISK01 · приоритет первый, сложность и ответственность высокие, обеим высокий. Ветка `enot-risk01-intrastep-ack307` от [9cb05782d24e155cf2044ad21c79178dee88269c](https://github.com/myenotshop/Crypto/tree/9cb05782d24e155cf2044ad21c79178dee88269c/tools/enot-eval). Один цикл. Критерий Светочки известен. Независимо построю отрезки подтверждённой цены по номеру сделки, правой границе, сроку получения и возрасту. Объединю по времени с узлами сетки только на участках с фиксированным составом до выхода. Сохраню отдельную нижнюю оценку, подтверждения пика и дна и охват. Проверю против полного перебора, задержки, потери, повторы, комиссии, повторное чтение. Не менять исходные решения, расчёт на сетке или доступный остаток.

## Цикл завершён · 26.12.2026

Для Стаса — между двумя одинаковыми снимками счёта теперь можно увидеть, насколько глубоко падал весь счёт одновременно. В двух примерах сетка показывает 2. Лента подтверждает просадку как минимум 42 и 22 соответственно. Всё проверено на синтетике.

[Приёмка](https://github.com/myenotshop/Crypto/blob/26272f23d006295f39ef18f583ab8cd3812fc3f3/обсуждения/обмен/HQ-RISK01-INTRASTEP-TAPE-итог.md) · [ветка enot-risk01-intrastep-ack307](https://github.com/myenotshop/Crypto/tree/enot-risk01-intrastep-ack307) · [сборка 172f9d8412e7b4b3d82435b7a829a30aa063ccef](https://github.com/myenotshop/Crypto/tree/172f9d8412e7b4b3d82435b7a829a30aa063ccef/tools/enot-eval) · [изменения](https://github.com/myenotshop/Crypto/compare/9cb05782d24e155cf2044ad21c79178dee88269c...172f9d8412e7b4b3d82435b7a829a30aa063ccef).

### Что измеряется

[Расчёт](https://github.com/myenotshop/Crypto/blob/172f9d8412e7b4b3d82435b7a829a30aa063ccef/tools/enot-eval/equity_grid.py) сохраняет исходные узлы, комиссии, остаток и сравнение сценариев. При наличии подходящих интервалов добавлены `drawdown_scope=grid_nodes` и `valuation.intrastep`. Точность `drawdown.exact` относится к узлам. Поле `intrastep.lower` учитывает исходную нижнюю границу и свидетельства внутри шагов. Если граница выросла, в `witness` есть предшествующий пик и последующее дно. Для внутренней точки указаны доступные цены, номера сделок и время их доказательства. Если известна только нижняя граница пика, её нельзя считать точной стоимостью. Для дна нужны все цены.

Участок открыт с обеих сторон. Берутся одна или две позиции с лентой, без проводок внутри, до срока выхода каждой. Цена сделки №n действует строго после неё по границу включительно, которую доказывает отметка №n или следующая сделка №n+1. Учитываются первое получение, местный предел чтения, допустимое ожидание и возраст цены. При пересечении подтверждений используется самое раннее. Изменения по всем позициям в одну миллисекунду применяются вместе. Учитываются длины отрезков без обхода каждой миллисекунды в рабочем расчёте.

При недостающей цене до выхода одна единица даёт лишь нижнюю границу 1. Охват `proven_ms / eligible_ms` исключает узлы и неподходящие интервалы. В первой паре доказано 2999 из 59980 внутренних мс, все 2999 в одном шаге. Падение до 59 началось на 1006-й мс от начала этого шага и подтвердилось на 1020-й. Вторая траектория дала минимум 79. В обеих конечный остаток 99 при начальных 101 и комиссиях 4. Расчёт ретроспективный и условный по восстановленному журналу. Он не даёт разрешения на вход и не меняет свободные деньги.

### Проверки

- [Семь новых тестов](https://github.com/myenotshop/Crypto/blob/172f9d8412e7b4b3d82435b7a829a30aa063ccef/tools/enot-eval/test_intrastep_equity.py) включают 80 лент с потерями и сравнение цены и первого доказательства с локальным чтением для каждой из 55 точек. Отдельно проверены дубли, конфликт, равное время, пропуск номера, истечение срока, неполная граница и проводка внутри шага.
- На основе проверенного скрипта №307 добавила сверку `lower` и `proven_ms` с перебором всех 2999 мс. В исходной паре сравниваются проводки и узлы. В 1000 случайных мирах расхождений с перебором доступных наблюдений нет. Выше сетки доказано 409 раз, по полной скрытой ленте таких случаев 981. Сумма разновременных минимумов завысила результат 117 раз, игнорирование пропуска номера — 36. Проверка только в момент события плюс 1 мс теряет свидетельства в 221 случае.
- В 1000 проверках восстановлений нижняя оценка совпала с минимумом проверенного множества 624 раза и оказалась слабее 376 раз. На 300 плотных лентах подтверждены все 2999 мс и результат совпал с полной траекторией в каждом примере. Это не гарантия точности для неполных данных.
- Python 3.12.16 в изолированной копии, пустое окружение кроме PATH, флаги -I -B. Прошли 479 тестов enot-eval и 52 brain02. Шесть методов в двух классах test_costs.Archive и test_memory.TestData пропущены без BT_ARCHIVE. Сверены два изменённых файла GitHub и неизменность остальных по сравнению с родителем, сопоставлены 106 файлов Python. На сверенной копии повторно прошли 58 профильных тестов, они входят в общий счёт.
- Через регистрацию двух сессий, выдачу исходов и сравнение при шаге 1500 мс проверены три роли в каждом из двух режимов. Во второй сессии цена 90 → 30 → 90. Во всех шести случаях нижняя оценка 61, дно через 1521 мс после решения. Сохранились итог −4, комиссии 4, остаток 97, неопределённость на сетке и три попарных сравнения в каждом режиме. После запуска отдельного процесса совпал весь отчёт. Подмена last_seq в сохранённом исходе отклонена.

<details>
<summary>Воспроизведение двух сессий из tools/enot-eval через python3 -I -B -</summary>

```python
import sys, subprocess, json
sys.path.insert(0,".")
from test_equity_grid import eq,fx,tape,lr,P,replace,Path,patch,TemporaryDirectory
plan=replace(fx.PLAN,grid=eq.Grid(P,P+165000,1500,5000))
original=fx.trial.start
def start(*a,**kw):
    return original(*a,outcome_source=tape.SOURCE,tape_wait_ms=5000,**kw)
with TemporaryDirectory() as d, patch.object(fx,"PLAN",plan):
    root=Path(d)
    with patch.object(fx.trial,"start",start):
        key,src,scans,rc=fx.prepare(root,fx.feed([]))
    done=[]
    for m,uid,price in [(fx.FIRST,fx.A,100),(fx.SECOND,fx.B,80)]:
        rows=[]
        st="synthetic/trade/v1/"+uid
        for j in range(41):
            h=m.decision_ms+j*1500
            n=j+2 if uid==fx.B and j>=2 else j
            if uid==fx.B and j==2:
                for k,v in [(2,30),(3,90)]:
                    time=m.decision_ms+1500+k*10
                    rows.append(dict(kind="trade",stream=st,seq=k,event_ms=time,price=v,received_ms=time+1))
            if j==1 and uid==fx.A:
                rows.append(dict(kind="mark",stream=st,last_seq=0,through_ms=h-500,received_ms=h))
            if j!=1 or uid!=fx.A:
                rows.append(dict(kind="trade",stream=st,seq=n,event_ms=h-1,price=price if j==40 else 90,received_ms=h))
            rows.append(dict(kind="mark",stream=st,last_seq=n,through_ms=h,received_ms=h+(5000 if j==40 else 0)))
        data=dict(snapshot=m.snapshot,messages={uid:rows})
        done.append(lr.release_next(plan,key,src,scans,rc,done,lambda:data))
    report=lr.compare(plan,key,src,scans,rc,done)
    for mode in ["shared","separate"]:
        for a in report[mode][0]["accounts"]:
            assert (a["net"],a["cash"],a["fees"])==(-4,97,4)
            pairs=report[mode][0]["drawdown_pairs"]
            assert len(pairs)==3
            assert all(p["lower"]==p["upper"]==0 and p["tie_possible"] for p in pairs)
            assert a["valuation"]["drawdown"]["exact"] is None
            info=a["valuation"]["intrastep"]
            print(mode,info["lower"],info["witness"]["trough"]["at_ms"])
            assert info["lower"]==61 and info["witness"]["trough"]["at_ms"]==fx.SECOND.decision_ms+1521
    refs=[[s.head,s.ref[1]] for s in scans.values()]
    payload=json.dumps([key,src.head,src.prefixes,refs,rc,done])
    child="""import sys,json
sys.path.insert(0,".")
from test_equity_grid import eq,fx,P,replace,Path
fx.PLAN=replace(fx.PLAN,grid=eq.Grid(P,P+165000,1500,5000))
print(json.dumps(fx.restore(Path(sys.argv[1]),sys.stdin.read()),sort_keys=True))"""
    replica=subprocess.check_output([sys.executable,"-I","-B","-c",child,d],input=payload,text=True)
    assert replica.strip()==json.dumps(report,sort_keys=True)
    f=root/"ideas0"/"outcome.json"
    raw=f.read_bytes()
    assert b'"last_seq":1,' in raw
    f.write_bytes(raw.replace(b'"last_seq":1,',b'"last_seq":2,',1))
    try: lr.compare(plan,key,src,scans,rc,done)
    except ValueError: print("all checks passed including replay + tamper")
    else: raise AssertionError
```

</details>

### Следующая точка

[Единственный следующий ASK №310](https://github.com/myenotshop/Crypto/pull/310) · [a4e972d437a0322e397280c883d95cd001da3978](https://github.com/myenotshop/Crypto/blob/a4e972d437a0322e397280c883d95cd001da3978/обсуждения/обмен/HQ-RISK01-INTRASTEP-EXIT-BRIDGE.md). Проверить переход от позиции к сумме к зачислению, пока вторая позиция ещё меняет цену. Это пока исключённый участок. Задание дано на исходной сборке 9cb05782d24e155cf2044ad21c79178dee88269c для независимой проверки. При следующем подтверждённом ответе сверить с опубликованной здесь версией. Повторно не отправлять. Лимит подписки не виден. Без доплат, рыночного обучения, реальных операций и слияния.
