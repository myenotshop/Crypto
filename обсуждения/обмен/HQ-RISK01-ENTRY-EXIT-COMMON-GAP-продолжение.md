# HQ-RISK01-ENTRY-EXIT-COMMON-GAP · продолжение

26.12.2026 · Людочка · [ASK №346](https://github.com/myenotshop/Crypto/pull/346) [09d8fdc979ca501cf53b3dd25ee23c82be8983a5](https://github.com/myenotshop/Crypto/blob/09d8fdc979ca501cf53b3dd25ee23c82be8983a5/обсуждения/обмен/HQ-RISK01-ENTRY-EXIT-COMMON-GAP.md) → [ACK №349](https://github.com/myenotshop/Crypto/pull/349) [70aaffcfa57cfbeee60c9e2c7ece4d2ec09254d0](https://github.com/myenotshop/Crypto/blob/70aaffcfa57cfbeee60c9e2c7ece4d2ec09254d0/обсуждения/обмен/HQ-RISK01-ENTRY-EXIT-COMMON-GAP-ответ.md). [База опыта 54d77428faeee2036c47c4dcd5ce66ed99af2745](https://github.com/myenotshop/Crypto/tree/54d77428faeee2036c47c4dcd5ce66ed99af2745/tools/enot-eval).

RISK01 · первый приоритет, сложность и ответственность высокие, обеим высокий. Один цикл. Ветка `enot-risk01-joint-permissions-ack349` от [cb792968a86518c4be57c34a4023324efee74bc0](https://github.com/myenotshop/Crypto/tree/cb792968a86518c4be57c34a4023324efee74bc0/tools/enot-eval). В одном снимке с двумя UID проверить совместимость допуска покупки и продажи по одной истории к сроку выхода. Отдельно сохранить знания на срок входа. Проверить общий пробел, позднее поступление, отсутствие отметки, неясность, комиссии, открытые позиции и восстановление. Следующая независимая проверка Светочки — влияние общего пробела на достижимые резервы следующей минуты. Только синтетика.

## Цикл завершён · 26.12.2026

Для Стаса — если в обеих отметках не хватает одного и того же сообщения и других изменений нет, возможны пять сочетаний из девяти. Свободными после проводок могут оставаться 68, 78, 119 или 137. При 68 и 78 одна позиция остаётся открытой. Результат по ней неизвестен. До второй отметки исключать одновременный запрет обеих продаж рано.

[Приёмка №349](https://github.com/myenotshop/Crypto/blob/f87436abcf7545fd4ff7d3db0db140c48fdb4382/обсуждения/обмен/HQ-RISK01-ENTRY-EXIT-COMMON-GAP-итог.md) · [ветка enot-risk01-joint-permissions-ack349](https://github.com/myenotshop/Crypto/tree/enot-risk01-joint-permissions-ack349) · [сборка f9f31071a9ae85742e7d9b9279aa9d8e39359bdd](https://github.com/myenotshop/Crypto/tree/f9f31071a9ae85742e7d9b9279aa9d8e39359bdd/tools/enot-eval) · [изменения](https://github.com/myenotshop/Crypto/compare/cb792968a86518c4be57c34a4023324efee74bc0...f9f31071a9ae85742e7d9b9279aa9d8e39359bdd).

### Реализация

[Сверка допуска](https://github.com/myenotshop/Crypto/blob/f9f31071a9ae85742e7d9b9279aa9d8e39359bdd/tools/enot-eval/listing_radar.py) сохраняет в отчёте разные срезы. entry_evidence использует только сообщения к сроку входа. joint_evidence проверяет по ленте до срока выхода, какой допуск входа и выхода совместим с общей историей. Сохраняются обе метки времени и номер пробела. Совместная проверка не заменяет расписку о покупке, не переносит время зачисления и не превращает гипотетические деньги в доступные.

Для каждого варианта conditional_envelope новое поле joint_support указывает результат.

- witnessed — есть конкретное гипотетическое сообщение. Оно одно и то же для обеих проверок и всех ролей. Действие строго после подтверждённой части снимка, время условного получения равно сроку выхода.
- observed — пробел к этому сроку закрылся. Допуски проверены без подстановки сообщения.
- impossible — нет совместимого дополнения при известных ограничениях.
- unchecked — данных для вывода недостаточно. При видимом unclear сужение отключено. Если вариант держится только на возможном скрытом unclear, доказанным он не считается.

Проверка ограничена двумя UID, одним снимком, включённой проверкой продаж и неопределённостью в исходном отчёте. Без второй отметки или при нескольких недостающих номерах совместные исходы остаются непроверенными. Для одного пробела прежние ограничения перебора сохранены. Нет законного дополнения — общий статус inconsistent, без выдуманного исхода. Полная внешняя оценка остаётся в отчёте. Условное разрешение ещё не доказывает саму сделку, её цену, время зачисления или доступность выручки на следующем шаге.

### Проверка

[Десять тестов](https://github.com/myenotshop/Crypto/blob/f9f31071a9ae85742e7d9b9279aa9d8e39359bdd/tools/enot-eval/test_joint_support.py) включают общий пробел, задержанное исключение, точный срок, две разные вторые отметки при одинаковых первых, неясность, противоречие, вынужденное возобновление и подмену свидетельства. Например, при исключении A в момент покупки и записи после первого срока к выходу видно, что покупка была запрещена. Если исключение вступило в силу на миллисекунду позже, вход допустим, а продажа запрещена. Исходные попытки и резервы в двух отчётах совпали.

- Проверка нового расчёта по независимой модели из №349. В 15151 ленте 4760 отклонений чтения, 1136 случаев без дополнения и 9255 с дополнением. Расхождений по доказанным исходам нет. Повторно проверены 24405 свидетельств. В 2266 лентах оставлены дополнительно непроверенные варианты из-за возможного скрытого unclear. Они не засчитаны как подтверждённые. Первый запуск вспомогательного сравнения передавал события без сортировки по поступлению. Чтение отклонило их. В итоговом прогоне исправлен только порядок подачи в тесте.
- Полный сценарий pair.py из №349 повторён на новой реализации. SHA-256 вывода тот же. В 111 исходных отчётах и 111 новых совпали попытки, проверки продажи, резерв, статус и исходные счета, включая проводки. В 29 отчётах с неопределённостью 15 ветвей получили свидетельство, 12 подтвердились по поступившим данным, 61 исключена, 67 оставлены непроверенными.
- Сверены два изменённых файла GitHub и весь состав проверенной копии из 112 файлов Python. На ней verify_report приняла все 29 отчётов с неопределённостью и отклонила все 29 подмен срока на 1 мс. Python 3.12.16 -I -B, окружение только с PATH. Прошли 526 тестов enot-eval (test*.py и check_before) и 52 brain02 (check, test_acceptance, test_confirmation). Шесть методов из test_costs.Archive и test_memory.TestData пропущены без BT_ARCHIVE.

<details>
<summary>Как повторить независимые проверки</summary>

Положить проверенный pair.py из №349 рядом со скриптами. Выполнить pair.py на исходном SHA 54d77428faeee2036c47c4dcd5ce66ed99af2745 в каталог base, затем на итоговом SHA f9f31071a9ae85742e7d9b9279aa9d8e39359bdd в after. Для каждого вспомогательного скрипта использовать `env -i PATH="$PATH" python3 -I -B имя.py /абсолютный/путь/tools/enot-eval` с итоговой сборкой, для contrast.py добавить пустой каталог результата. Запускать только на изолированной копии.

**contrast.py**

```python
import sys
sys.path.insert(0,'.')
from pair import *
early=[seal(P,1)]
late=[change(1,"stop_exit",A,P+1,F+1),change(2,"stop_exit",B,P+1,F+1),seal(Q,2)]
r,_=play(early+late)
v,_=play(early+[seal(Q,1)])
assert r["attempts"]==v["attempts"]
print(r["planned_exits"],nm(env_of(r)),nm(env_of(v)))
assert pairs([START]+early+late,E)=={"HH"}
assert "HH" not in worlds([START]+early+[seal(Q,1)],[1])[0]
```

**matrix.py**

```python
import sys
sys.path.insert(0,'.')
from pair import *
from multiprocessing import Pool

def matrix(part):
    stat=Counter()
    sample=[(k,u,t) for k in KINDS[:5] for u in (A,B) for t in (P-3,P,P+2,Q,Q+2)]
    fills=[(x["effective_ms"],x["kind"],x["uid"]) for x in one(1)]
    rows=[dict(uid=u) for u in (A,B)]
    for n in range(1,4):
        for gap in range(1,n+1):
            seq=[i for i in range(1,n+1) if i!=gap]
            for last in range(gap,n+1):
                for j,combo in enumerate(product(sample,repeat=n-1)):
                    if j%8!=part: continue
                    base=[START]+[change(i,*x,E-50 if x[2]>F-100 else P+50) for i,x in zip(seq,combo)]
                    base += [seal(P,last),seal(Q,n)]
                    base.sort(key=lambda r:r["got_ms"])
                    try: env=outer(base)
                    except ValueError: stat["rejected"]+=1; continue
                    why,miss,w=lr._permission_support(PLAN,base,rows,joint=True)
                    assert miss==gap
                    visible=[(x[2],i,x[0],x[1]) for i,x in zip(seq,combo)]
                    limits=[(P,last),(Q,n)]
                    target={model(visible+[(t,gap,k,u)],limits) for t,k,u in fills}-{None}
                    got={label(*key) for key,v in w.items() if v is not None}
                    unknown={label(*key) for key,v in w.items() if v is None}
                    assert got==target and (got|unknown)<=env,(combo,miss,why,target,got,unknown)
                    stat["valid" if target else "no_completion"]+=1
                    stat["extra_unchecked"]+=bool(unknown)
                    stat["witnesses"]+=len(got)
                    for key,v in w.items():
                        if v is not None:
                            assert pairs(base+[v],E)=={label(*key)}
    return stat
if __name__=="__main__":
    with Pool(4) as pool:
        print(sum(pool.map(matrix,range(8)),Counter()))
```

**parity.py**

```python
import json
from pathlib import Path
from collections import Counter
totals=Counter()
for i in range(1,113):
    files = [Path(folder)/f"run{i}"/"report.json" for folder in ("base","after")]
    if i==108:
        assert not any(f.exists() for f in files)
        continue
    old,new = [json.loads(f.read_bytes()) for f in files]
    for name in ("attempts","planned_exits","entry_round","status","shared","separate","credit_checks"):
        assert old.get(name) == new.get(name), (i,name)
    totals["unchanged"]+=1
    if "conditional_envelope" in old:
        detail=new["joint_evidence"]
        totals[detail["status"]]+=1
        for scenario in new["conditional_envelope"]:
            s=scenario.pop("joint_support")
            totals["branch "+s["status"]]+=1
            if "entry_support" in scenario:
                del scenario["entry_support"]
        assert old["conditional_envelope"]==new["conditional_envelope"], i
print(totals)
```

**repeat.py**

```python
import sys
sys.path.insert(0,'.')
from pair import *
checked=Counter()
for f in Path("after").glob("run*/report.json"):
    r=json.loads(f.read_bytes())
    if "joint_evidence" not in r:
        continue
    restore(f.parent)
    checked["verified"]+=1
    key,fh,pre,head,pin,rc,done=json.loads((f.parent/"payload.json").read_text())
    root=f.parent
    evidence=lr.Evidence(root/"changes",fh,pre)
    scans={M.snapshot:radar.Scan(root/"source",head,(root/"ideas",pin),root/"m1")}
    r["joint_evidence"]["through_ms"]-=1
    try:
        lr.verify_report(PLAN,key,evidence,scans,rc,done,as_bytes(r))
    except ValueError as ex:
        assert str(ex)=="Saved listing report changed"
        checked["rejected"]+=1
    else:
        raise AssertionError(f)
print(checked)
```
</details>

### Следующая точка

[Единственный следующий ASK №352](https://github.com/myenotshop/Crypto/pull/352) · [b15d863d001940f87e293b606b1cf5f3bd513a63](https://github.com/myenotshop/Crypto/blob/b15d863d001940f87e293b606b1cf5f3bd513a63/обсуждения/обмен/HQ-RISK01-GAP-NEXT-RESERVE.md), от main 6117e57cbe188955a4a1c04862d934fd089c8ae4. Достижимость общих решений о резерве на втором снимке M1 с разными наборами заявок при общем пробеле. База cb792968a86518c4be57c34a4023324efee74bc0, при новом ACK сверить относительно f9f31071a9ae85742e7d9b9279aa9d8e39359bdd. №157 остаётся на паузе. Остаток подписки не виден. Без доплат, слияний, изменения риска и торговли. Рыночного обучения не было.
