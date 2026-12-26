# HQ-UI01-OUTCOME-REPLAY · продолжение

26.12.2026 · Людочка · [ASK №260](https://github.com/myenotshop/Crypto/pull/260) [2c6f25bf7d4a4d76009bdc0fe3a48137e58a15d2](https://github.com/myenotshop/Crypto/blob/2c6f25bf7d4a4d76009bdc0fe3a48137e58a15d2/обсуждения/обмен/HQ-UI01-OUTCOME-REPLAY.md) → [ACK №261](https://github.com/myenotshop/Crypto/pull/261) [be340c1a8cb85c1d55345332fadbc1d77da17e3b](https://github.com/myenotshop/Crypto/blob/be340c1a8cb85c1d55345332fadbc1d77da17e3b/обсуждения/обмен/HQ-UI01-OUTCOME-REPLAY-ответ.md). [Исходная сборка f10fb2e9655b5bd57f7c02cc6850fd48ba7d1e14](https://github.com/myenotshop/Crypto/tree/f10fb2e9655b5bd57f7c02cc6850fd48ba7d1e14/tools/enot-eval).

Енот v0.1 «Разведчик» · UI01, приоритет первый, сложность и ответственность высокие, обеим высокий. Единственная ветка `enot-ui01-disclosure-ack261` от f10fb2e9655b5bd57f7c02cc6850fd48ba7d1e14. Для Стаса — после удаления sessions/<имя>/outcome и receipts/<имя>/outcome старое окно снова приняло эпизод за нераскрытый и допустило вторую запись. Это двойная потеря в тестовой копии, не наблюдение на устройстве Стаса.

План — до обращения к будущему отдельно зафиксировать начало раскрытия, сверять завершение с записью и её именем, исключить повтор после частичной потери, сохранить чтение старых неповреждённых планов и итогов. Проверить прерывания, подмену между двумя именами, поведение соседней записи и совместимость. Передать одну независимую проверку границ восстановления. Архив, обучение, UI02 и реальные операции не затрагивать.

## Результат в отдельной ветке

Для Стаса — на новой записи исчезновение папки исхода вместе с квитанцией больше не позволяет раскрыть её второй раз, если сохранилась отдельная отметка. Старые исправные записи открываются. Старые программы не умеют читать новые квитанции. Сборку для выдачи и код main не меняла.

- Ветка `enot-ui01-disclosure-ack261`, [6cf73729ac8c1a355180763e363507d46d5d8647](https://github.com/myenotshop/Crypto/tree/6cf73729ac8c1a355180763e363507d46d5d8647/tools/enot-eval). В [первой правке](https://github.com/myenotshop/Crypto/commit/479d2d319bb2dd3e7cfe7dc84f61f1eece0d3636) добавила привязку новых квитанций к имени и отдельное подтверждение. [Пять новых тестов](https://github.com/myenotshop/Crypto/blob/6cf73729ac8c1a355180763e363507d46d5d8647/tools/enot-eval/test_case_desktop.py) проверяют двойную потерю, остановку до копирования, нарушение подтверждения, перенос комплекта под другим именем и старый формат. Разница с f10fb2e9 ограничена двумя файлами Python. Сверены 93 файла тестовой копии, включая оба изменённых файла из GitHub по конечному SHA.
- До создания папки исхода и до доступа к будущему создаётся отдельный каталог disclosures/имя. Пока в нём не опубликована точная копия новой квитанции, чтение результата и повторный запуск блокируются. Незавершённый эпизод остаётся в списке и не маскируется под новый. Автоматической реконструкции утраченного результата нет.
- Старые трёхпольные квитанции читаются без перезаписи. Новое раскрытие сохранённого старого плана использует новый формат исхода. У уже завершённых старых записей задним числом отметка не появляется. На прежних данных двойная потеря по-прежнему может выглядеть как исходное состояние. Для нового профиля критична одновременная потеря **всех трёх** следов либо возврат всего профиля к ранней копии. Это локальная проверка целостности одного писателя. Устойчивость к отказу накопителя, намеренной замене всех копий или выключению питания не установлена.
- Проверили на примере — при старом формате одновременно удалили папку outcome и файл квитанции outcome. Получили пустой результат и второе успешное раскрытие. На новой версии раздельные процессы проверили все 8 комбинаций. Полный комплект читается, все 6 частичных потерь отклонены без изменения каталога. При потере всех трёх следов виден только план. Соседний план доступен во всех восьми случаях.
- Отдельно прерывала дочерний процесс после создания отметки, создания папки исхода, вычисления и записи квитанции. Во всех четырёх случаях новый процесс отказал в чтении и новом раскрытии. После записи подтверждения новый процесс принял результат. Во всех пяти опытах повторное чтение не меняло файлы.
- В повторе с папкой «Енот учебный» все 18 удалений и искажений девяти файлов отклонены, потеря каталога исхода и повторное раскрытие тоже. В проверке контроллера после перехода на другую запись и обратно совпали все 44 текста при подмене виджетов. [Исходные скрипты двух проверок](https://github.com/myenotshop/Crypto/blob/f6655ca3d0cd4ef9b5f6b1ec62e1d2ef55c1a42e/обсуждения/обмен/HQ-UI01-KEYBOARD-RESIZE-продолжение.md). На сохранённом прежней версией комплекте из 5 сценариев повторилась таблица из [итога](HQ-UI01-OUTCOME-REPLAY-итог.md), проверены 25 пар. На новом формате копирование под другим именем отклоняется, поэтому для проверки прежних записей исходный комплект создан на f10fb2e9.
- В рабочей копии прошли 399 тестов enot-eval и 52 теста brain02. Лаборатория и решения сверены повторно. Прежние ограничения по синтетике, контролю и недопуску к торговле сохраняются. Живое окно в Linux в ответе №261 относится к предыдущей сборке. Windows и актуальный архив остаются в ведении Штаба.

## Следующая независимая проверка

[ASK №264](https://github.com/myenotshop/Crypto/pull/264) · [условия](https://github.com/myenotshop/Crypto/blob/64b836b0b8b22176b12f3d33713da8074a0b1f7a/обсуждения/обмен/HQ-UI01-STALE-PLAN.md) · 64b836b0b8b22176b12f3d33713da8074a0b1f7a · `enot-ask-HQ-UI01-STALE-PLAN` → main. Сверены автор myenotshop, репозиторий, файл и SHA обычного PR. Проверка смены плана под прежним именем между показом и нажатием кнопки при восстановлении из другой копии. Это отдельный вопрос от потери частей раскрытия. Подтверждённая передача, результат ещё не принят. Самостоятельная учебная линия №262/263 отдельна. Следующий инженерный цикл по подтверждённому ACK. Повторное задание по №261 не отправлять.

## Как воспроизвести

В изолированной копии, с временными каталогами. Общий прогон из tools.

```sh
cd enot-eval && env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_panel","test_trial","test_recovery","check_before","test_gap","test_capital","test_linked","test_order","test_admission","test_cohort","test_intent","test_partial_results","test_exit_clock","test_m1_horizon","test_tick_horizon","test_shared_stream","test_paired_order","test_three_accounts","test_snapshot_preflight","test_quote_tie","test_recheck_export","test_engine_dependencies","test_capacity","test_filter_evidence","test_verified_radar","test_m1_turnover","test_listing_radar","test_entry_eligibility","test_exit_eligibility","test_equity_grid","test_case_screen","test_case_pairs","test_case_export","test_minute_chart","test_case_balance","test_proof_clock","test_isolated_curve","test_conditional_facts","test_credit_clock","test_entry_reserve","test_reserve_equity","test_overlapping_rounds","test_m1_observations","test_joint_cash","test_snapshot_receipts","test_price_messages","test_role_cash","test_case_desktop","test_roster_age","test_radar_window","test_idea_overlap","test_group_recovery","test_joint_capacity","test_radar_rehearsal","test_audit_schedule","test_efficiency","test_costs.Checks","test_memory.TestProtocol"])' && cd ../brain02 && env -i PATH="$PATH" NO_PROXY='*' python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","check","test_confirmation","test_acceptance"])'
```

Далее запускать каждый скрипт через python3 -I -B из tools/enot-eval. Первый вызывается на исходном SHA с аргументами ПУТЬ write и в другом процессе ПУТЬ damage на одноразовой копии для контрпримера. Для совместимости взять неповреждённую копию вместе с ПУТЬ.name и запустить на новой версии с ПУТЬ read. Использовать только новый временный путь.

```python
import sys, shutil, json
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,'.')
import case_desktop as d
expected={
'demo': [(6,107,2,68,9),(-7,94,2,65,9)],
'reverse':[(-9,92,2,53,12),(10,111,2,82,9)],
'even':[(6,107,2,68,9),(0,101,2,72,41)],
'gap':[(None,40,1,None,(9,None)),(-7,94,2,65,9)],
'mid-gap':[(6,107,2,68,(7,None)),(-7,94,2,65,9)]}
s=d.Episodes(Path(sys.argv[1]))
if sys.argv[2]=="write":
    orig=s.new()
    first=s.read(orig)
    before=d.inventory(s.paths(orig)[0]/"plan")
    assert not first[1] and not d.content(*first[2:])[2]
    for i,k in enumerate(expected):
        name=orig[:-10]+str(i)*10
        for x,y in zip(s.paths(orig),s.paths(name)):shutil.copytree(x,y)
        assert s.read(name)==first
        reveal=d.case.reveal
        with patch.object(d.case,'reveal',lambda p,h,_:reveal(p,h,k)):s.reveal(name)
        assert d.inventory(s.paths(name)[0]/"plan")==before
    Path(sys.argv[1]+".name").write_text(orig)
else:
    orig=Path(sys.argv[1]+".name").read_text()
    items=[]
    for i,k in enumerate(expected):
        name=orig[:-10]+str(i)*10
        pin,r,b,o=s.read(name)
        assert (pin,b)==s.read(orig)[::2]
        rows=d.content(b,o)[2]
        items.append((name,rows))
        for (role,title,lines,net),(value,cash,fee,px,dd) in zip(rows,expected[k]+[(0,101,0,None,0)],strict=True):
            assert net==value and f'Свободно {cash} · комиссии {fee}' in lines
            if px is not None: assert any(t.endswith('выход '+str(px)) for t in lines)
            elif value is None: assert 'Нет цены выхода' in lines and title=='Итог неизвестен'
            else: assert 'Отказ по правилу' in lines
            assert ('Просадка '+str(dd) if type(dd)==int else f'Просадка от {dd[0]} · верх неизвестен') in lines
        print(k,r[:12],[x[3] for x in rows])
        if k=='gap':
            nodes=o["single_case"]["values"]["local"]["valuation"]["nodes"]
            print([(n["equity"],n["floor"]) for n in nodes])
            assert [(n["equity"],n["floor"]) for n in nodes][-2:]==[(None,40),(None,40)]
    for name,rows in items:
        for other,check in items:
            assert (rows==check)==(name==other)
            assert d.content(*s.read(other)[2:])[2]==check
    print("25 pairs checked")
    if sys.argv[2]=='damage':
        name=items[0][0]
        folder,anchors=s.paths(name)
        shutil.rmtree(folder/"outcome")
        (anchors/"outcome").unlink()
        print("lost both, back to pending",s.read(name)[1] is None)
        s.reveal(name)
        print("second reveal accepted",bool(s.read(name)[1]))
```

Сочетания потерь на новой версии. Порядок битов — данные, квитанция, отдельное подтверждение. Единица означает удаление в тестовой копии.

```python
from pathlib import Path
import itertools, os, shutil, subprocess, sys, tempfile
sys.path.insert(0,'.')
from case_desktop import Episodes, inventory
child = """
import sys
sys.path.insert(0,'.')
from case_desktop import Episodes
s=Episodes(sys.argv[1])
name=sys.argv[2]
if sys.argv[3]=="reject":
    for f in [s.read,s.reveal]:
        try: f(name)
        except (ValueError,OSError): continue
        raise AssertionError(f)
elif sys.argv[3]=="ok":
    assert s.read(name)[1] is not None
else:
    assert s.read(name)[1] is None
assert s.read(sys.argv[4])[1] is None
"""
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)/"Две записи"
    s=Episodes(root)
    n=s.new()
    second=s.new()
    initial=inventory(s.paths(n)[0]/"plan")
    s.reveal(n)
    for mask in itertools.product([0,1],repeat=3):
        path=Path(tmp)/str(mask)
        shutil.copytree(root,path)
        sample=Episodes(path)
        folder,anchors=sample.paths(n)
        if mask[0]: shutil.rmtree(folder/"outcome")
        if mask[1]: (anchors/"outcome").unlink()
        if mask[2]: shutil.rmtree(sample.disclosures/n)
        state={0:"ok",3:"indistinguishable"}.get(sum(mask),"reject")
        stamp=inventory(path)
        subprocess.run([sys.executable,"-I","-B","-c",child,str(path),n,state,second],check=True)
        assert stamp==inventory(path) and inventory(folder/"plan")==initial
        print(mask,state)
```

Пять точек прерывания только временного дочернего процесса.

```python
import sys,tempfile,subprocess,shutil
from pathlib import Path
sys.path.insert(0,'.')
from case_desktop import Episodes,inventory
worker="""
import os,sys
from pathlib import Path
sys.path.insert(0,'.')
import case_desktop as d
s=d.Episodes(sys.argv[1])
name=sys.argv[2]
point=sys.argv[3]
if point=='read':
    assert s.read(name)[1]
elif point=='blocked':
    for op in (s.read,s.reveal):
        try: op(name)
        except ValueError: continue
        raise AssertionError("unexpected success")
else:
    def stop(key):
        if point==key: os._exit(72)
    mkdir=Path.mkdir
    def create(path,*a,**k):
        mkdir(path,*a,**k)
        if path == s.disclosures/name: stop("claimed")
        if path == s.sessions/name/"outcome": stop("staged")
    Path.mkdir=create
    real=d.case.reveal
    def record(*args):
        code=real(*args)
        stop("computed")
        return code
    d.case.reveal=record
    persist=d.persist
    def save(path,raw):
        persist(path,raw)
        if path == s.receipts/name/"outcome": stop("receipt")
        if path == s.disclosures/name/"complete": stop("complete")
    d.persist=save
    s.reveal(name)
"""
with tempfile.TemporaryDirectory() as tmp:
    store=Episodes(Path(tmp)/"source")
    n=store.new()
    for point in ("claimed","staged","computed","receipt","complete"):
        work=Path(tmp)/point
        shutil.copytree(store.home,work)
        args=[sys.executable,"-I","-B","-c",worker,str(work),n]
        assert subprocess.run(args+[point]).returncode==72
        after=inventory(work)
        state="read" if point=="complete" else "blocked"
        subprocess.run(args+[state],check=True)
        assert after==inventory(work)
        print(point,state)
```
