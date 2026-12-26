# HQ-UI01-MIXED-PROFILE · продолжение

26.12.2026 · Людочка · [ASK №268](https://github.com/myenotshop/Crypto/pull/268) [f69cb5464cbaf3d74ed9de78f8f993272b46d3f0](https://github.com/myenotshop/Crypto/blob/f69cb5464cbaf3d74ed9de78f8f993272b46d3f0/обсуждения/обмен/HQ-UI01-MIXED-PROFILE.md) → [ACK №269](https://github.com/myenotshop/Crypto/pull/269) [c2000ece38f03455137be0ad666ff4e456264b00](https://github.com/myenotshop/Crypto/blob/c2000ece38f03455137be0ad666ff4e456264b00/обсуждения/обмен/HQ-UI01-MIXED-PROFILE-ответ.md). [Поставка 20d628342bd3ac0e15ae37f78f4e0ec25259634d](https://github.com/myenotshop/Crypto/tree/20d628342bd3ac0e15ae37f78f4e0ec25259634d/tools/enot-eval), [ветка проверки 6cf73729ac8c1a355180763e363507d46d5d8647](https://github.com/myenotshop/Crypto/tree/6cf73729ac8c1a355180763e363507d46d5d8647/tools/enot-eval), [текущая ветка 36495166ff4934b224eeb468d23effe964a45109](https://github.com/myenotshop/Crypto/tree/36495166ff4934b224eeb468d23effe964a45109/tools/enot-eval).

UI01 · Енот v0.1 «Разведчик» · приоритет первый, сложность и ответственность высокие, обеим высокий. Отдельная ветка `enot-ui01-legacy-guard-ack269` от 36495166ff4934b224eeb468d23effe964a45109. План — только для трёхпольного плана до начала раскрытия сохранить постоянную отдельную отметку в индексе квитанций. Старый читатель отклоняет незнакомый состав. Проверить раннюю остановку, потерю обеих копий исхода, штатный переход, неизменность плана и соседние записи. Поставку и основной код не менять. Следующая независимая часть DATA01 — влияние конфликта двух источников по разные стороны фильтра активности на полный учёт попыток.

## Что изменилось

Для Стаса — при раскрытии старого учебного плана в исправленной программе остаётся отметка, которую замечает даже версия из выданного архива. Пока отметка на месте, старая программа откажется раскрывать этот эпизод повторно. Чтобы прочитать его итог, нужна исправленная версия. Другие старые записи доступны как прежде. Архив не пересобирала, исправление пока находится в инженерной ветке.

[Ветка enot-ui01-legacy-guard-ack269 на f4c23e7a9f3906d52759a4e8d93fab0550f93fa6](https://github.com/myenotshop/Crypto/tree/f4c23e7a9f3906d52759a4e8d93fab0550f93fa6/tools/enot-eval). [Правка](https://github.com/myenotshop/Crypto/commit/99f02728c59122f37796d82567988b38742a23a4) и [четыре новых теста](https://github.com/myenotshop/Crypto/commit/f4c23e7a9f3906d52759a4e8d93fab0550f93fa6). От 36495166 изменены только case_desktop.py и test_case_desktop.py, сверены 93 файла Python.

- До создания заявки в disclosures и до обращения к будущему для старого трёхпольного плана записывается receipts/имя/legacy-started. Имя эпизода и полный идентификатор плана проверяются. Данные плана и исходная квитанция не меняются. Несовпадение показанного плана останавливает действие ещё до этой отметки.
- Старые версии проверяют точное совпадение состава папок. Поэтому лишняя для них запись блокирует раскрытие, в том числе после одновременной потери двух файловых частей исхода. В новой версии подтверждение complete связывает результат с наличием отметки. Потеря или подмена отметки при целом подтверждении приводит к отказу.
- Новые четырёхпольные планы используют прежний формат. Успешные раскрытия, сделанные предыдущими версиями до исправления, остаются читаемыми без изменений на диске. Защита не добавляется задним числом. Исчезновение самой отметки вместе с исходом и его квитанцией может вновь открыть путь к повтору в старой версии. Возврат всего профиля, параллельные писатели, отключение питания и Windows не проверены. При неполной записи выдаётся отказ, автоматического восстановления утерянного результата нет.

## Проверка на отдельных процессах

Каждая строка проверена на независимой копии. Старая программа — 20d62834. До изменения отдельно проверены 6cf73729 и 36495166. В таблице указано число обращений к будущему за весь опыт, включая первоначальное успешное раскрытие, если оно было.

| Опыт | До изменения | f4c23e7a |
|---|---|---|
| Обрыв между заявкой и созданием папки исхода, затем старая программа | повторно доступен план, 1 обращение | отказ, 0 обращений |
| Потеря папки исхода и квитанции, затем старая программа | повторное раскрытие, 2 обращения | отказ, 1 первоначальное обращение |
| Без обрыва, четыре записи, возврат в новую программу | прежние итоги совпали | прежние итоги совпали |

- В цепочке без обрыва проверены ещё не раскрытый старый план, старый итог, старый план с раскрытием после возврата и новый план. При отказе и чтении состав, содержимое и время изменения не менялись. В старой программе защищённая запись остаётся в списке. Старая программа выводит общий отказ, пояснения о несовместимости в ней нет.
- Семь точек остановки дочернего процесса. До публикации отметки во время записи временного файла, после её привязки до очистки временной папки, после возврата из persist, после заявки, после создания папки исхода — по нулю обращений. После квитанции и после полного подтверждения — по одному. При повторной попытке на всех четырёх версиях не было дополнительных обращений. Только после полного подтверждения исправленный читатель показал итог. На первых двух остановках временный каталог способен заблокировать запись. Программа его сама не удаляет.
- Повторены 4 сценария подмены плана и 8 сочетаний форматов и явного открытия из [№266](HQ-UI01-STALE-PLAN-продолжение.md), 5 остановок на новых планах из [№261](HQ-UI01-OUTCOME-REPLAY-продолжение.md). Прошли 407 тестов enot-eval и 52 теста brain02. Лаборатория сверена повторно. Изменение AGENTS по Навигатору учтено, смена уровня не требуется.

## Передача DATA01

[Единственный ASK №272](https://github.com/myenotshop/Crypto/pull/272) · [условия на b31a55f056841f6976e0837700007c44c2f8cbd5](https://github.com/myenotshop/Crypto/blob/b31a55f056841f6976e0837700007c44c2f8cbd5/обсуждения/обмен/HQ-DATA01-M1-SPLIT-FILTER.md) · ветка `enot-ask-HQ-DATA01-M1-SPLIT-FILTER`, base main. Проверены автор myenotshop, ID репозитория, SHA, один файл и обычный PR. Сравнить доказуемость решений радара, когда источники по одной минуте дают обороты по разные стороны порога. Учебная линия ENOT-HM независима. №157 остаётся на паузе. Остаток подписки не виден. Повторный ASK по №269 не отправлять. Для следующего цикла требуется подтверждённый ACK.

## Воспроизведение

Папки v255, v261, v266 и checked269 содержат изолированные копии tools для 20d62834, 6cf73729, 36495166 и f4c23e7a9f3906d52759a4e8d93fab0550f93fa6 соответственно. Полные SHA указаны выше. Команда из родительской папки — python3 -I -B downgrade.py v261 v266 checked269. Она создаёт временные профили и запускает проверенные модули без подключения к рынку.

```python
from pathlib import Path
import sys,subprocess,tempfile,shutil,json
worker="""
from pathlib import Path
import sys,os
sys.path.insert(0, ".")
import case_desktop as d
home,name,op=sys.argv[1:]
s=d.Episodes(Path(home))
if op=="new":
    print(s.new())
    sys.exit()
assert name in s.names()
real=d.case.reveal
def traced(*a,**kw):
    print("future",flush=True)
    return real(*a,**kw)
d.case.reveal=traced
mkdir=Path.mkdir
def cut(path,*a,**kw):
    if path==s.sessions/name/"outcome": os._exit(72)
    return mkdir(path,*a,**kw)
if op=="cut": Path.mkdir=cut
try:
    if op!="read": s.reveal(name)
    p,r,*_=s.read(name)
    print("done" if r else "pending",p,r)
except (ValueError,OSError) as e:
    print("blocked",type(e).__name__,str(e))
"""
def snapshot(home):
    return [(str(p.relative_to(home)),p.stat().st_mtime_ns,p.read_bytes() if p.is_file() else None)
            for p in sorted(home.rglob("*"))]
def run(ver,home,name="",op="read"):
    before=snapshot(home)
    p=subprocess.run([sys.executable,"-I","-B","-c",worker,str(home),name,op],
                     cwd=Path(ver)/"enot-eval",capture_output=True,text=True)
    assert p.returncode==(72 if op=="cut" else 0),p.stderr
    lines=p.stdout.splitlines()
    if op=="new": return lines[0]
    if op=="cut": assert not lines; return
    state=lines[-1].split()[0]
    if op=="read" or state=="blocked": assert snapshot(home)==before
    return state,lines.count("future"),lines[-1]
old="v255"
for ver in sys.argv[1:]:
    fixed=ver.startswith("checked")
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp)
        home=base/"profile"
        a,b,c=[run(old,home,op="new") for _ in range(3)]
        prior=run(old,home,b,"show")
        assert prior[:2]==("done",1)
        for mode in ["cut","loss"]:
            other=base/mode
            shutil.copytree(home,other)
            hits=0
            if mode=="cut": run(ver,other,a,"cut")
            else:
                out=run(ver,other,a,"show")
                assert out[:2]==("done",1)
                hits+=out[1]
                shutil.rmtree(other/"sessions"/a/"outcome")
                (other/"receipts"/a/"outcome").unlink()
            assert run(ver,other,a)[0]=="blocked"
            state=run(old,other,a)[0]
            attempt=run(old,other,a,"show")
            hits+=attempt[1]
            print(ver,mode,state,attempt[:2],"future total",hits)
            assert state==("blocked" if fixed else "pending")
            assert attempt[:2]==(("blocked",0) if fixed else ("done",1))
            assert run(ver,other,a)[0]=="blocked"
            for v in (old,ver): assert run(v,other,b)[2]==prior[2]
        assert run(ver,home,a)[0]=="pending"
        migrated=run(ver,home,a,"show")
        assert migrated[:2]==("done",1)
        new=run(ver,home,op="new")
        for n in [a,b,new]: assert run(old,home,n,"show")[:2]==("blocked",0)
        last=run(old,home,c,"show")
        assert last[:2]==("done",1)
        for n,check in [(a,migrated),(b,prior),(c,last)]:
            assert run(ver,home,n)[2]==check[2]
            assert run(ver,home,n,"show")[:2]==("blocked",0)
        assert run(ver,home,new,"show")[:2]==("done",1)
        print(ver,"roundtrip ok")
```

Проверка прерываний через python3 -I -B cuts.py.

```python
from pathlib import Path
import sys,subprocess,tempfile,shutil,json
worker="""
from pathlib import Path
import sys,os
sys.path.insert(0, ".")
import case_desktop as d
home,name,op=sys.argv[1:]
s=d.Episodes(Path(home))
if op=="new":
    print(s.new())
    sys.exit()
assert name in s.names()
real=d.case.reveal
def traced(*a,**kw):
    print("future",flush=True)
    return real(*a,**kw)
d.case.reveal=traced
mkdir=Path.mkdir
def cut(path,*a,**kw):
    if path==s.sessions/name/"outcome": os._exit(72)
    return mkdir(path,*a,**kw)
if op=="cut": Path.mkdir=cut
if op.startswith("stop"):
    def create(path,*a,**kw):
        value=mkdir(path,*a,**kw)
        if (op=="stop-claim" and path==s.disclosures/name) or (op=="stop-stage" and path==s.sessions/name/"outcome"): os._exit(72)
        return value
    Path.mkdir=create
    pub=d.persist
    def record(path,raw):
        pub(path,raw)
        if path.name==op[5:]: os._exit(72)
    d.persist=record
    link=os.link
    def linked(src,dst,*a,**kw):
        if Path(dst).name=="legacy-started":
            if op=="stop-link": os._exit(72)
            value=link(src,dst,*a,**kw)
            if op=="stop-cleanup": os._exit(72)
            return value
        return link(src,dst,*a,**kw)
    os.link=linked
try:
    if op!="read": s.reveal(name)
    p,r,*_=s.read(name)
    print("done" if r else "pending",p,r)
except (ValueError,OSError) as e:
    print("blocked",type(e).__name__,str(e))
"""
def snapshot(home):
    return [(str(p.relative_to(home)),p.stat().st_mtime_ns,p.read_bytes() if p.is_file() else None)
            for p in sorted(home.rglob("*"))]
def run(ver,home,name="",op="read"):
    before=snapshot(home)
    p=subprocess.run([sys.executable,"-I","-B","-c",worker,str(home),name,op],
                     cwd=Path(ver)/"enot-eval",capture_output=True,text=True)
    if op.startswith("stop"):
        assert p.returncode==72,(p.returncode,p.stderr,p.stdout)
        return p.stdout.count("future")
    assert p.returncode==0,p.stderr
    lines=p.stdout.splitlines()
    if op=="new": return lines[0]
    if op=="cut": assert not lines; return
    state=lines[-1].split()[0]
    if op=="read" or state=="blocked": assert snapshot(home)==before
    return state,lines.count("future"),lines[-1]
old="v255"
new='checked269'
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)/"original"
    name=run(old,root,op="new")
    for point in ("link","cleanup","legacy-started","claim","stage","outcome","complete"):
        home=Path(tmp)/point
        shutil.copytree(root,home)
        calls=run(new,home,name,"stop-"+point)
        assert calls==int(point in ("outcome","complete"))
        for v in (old,'v261','v266',new):
            state=run(v,home,name)[0]
            assert state==("done" if point=="complete" and v==new else "blocked"),(point,v,state)
            assert run(v,home,name,"show")[:2]==("blocked",0)
        print(point,calls,state)
```

Прогон из tools.

```sh
cd enot-eval && env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_panel","test_trial","test_recovery","check_before","test_gap","test_capital","test_linked","test_order","test_admission","test_cohort","test_intent","test_partial_results","test_exit_clock","test_m1_horizon","test_tick_horizon","test_shared_stream","test_paired_order","test_three_accounts","test_snapshot_preflight","test_quote_tie","test_recheck_export","test_engine_dependencies","test_capacity","test_filter_evidence","test_verified_radar","test_m1_turnover","test_listing_radar","test_entry_eligibility","test_exit_eligibility","test_equity_grid","test_case_screen","test_case_pairs","test_case_export","test_minute_chart","test_case_balance","test_proof_clock","test_isolated_curve","test_conditional_facts","test_credit_clock","test_entry_reserve","test_reserve_equity","test_overlapping_rounds","test_m1_observations","test_joint_cash","test_snapshot_receipts","test_price_messages","test_role_cash","test_case_desktop","test_roster_age","test_radar_window","test_idea_overlap","test_group_recovery","test_joint_capacity","test_radar_rehearsal","test_audit_schedule","test_efficiency","test_costs.Checks","test_memory.TestProtocol"])' && cd ../brain02 && env -i PATH="$PATH" NO_PROXY='*' python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","check","test_confirmation","test_acceptance"])'
```
