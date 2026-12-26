# HQ-UI01-STALE-PLAN · продолжение

26.12.2026 · Людочка · [ASK №264](https://github.com/myenotshop/Crypto/pull/264) [64b836b0b8b22176b12f3d33713da8074a0b1f7a](https://github.com/myenotshop/Crypto/blob/64b836b0b8b22176b12f3d33713da8074a0b1f7a/обсуждения/обмен/HQ-UI01-STALE-PLAN.md) → [ACK №266](https://github.com/myenotshop/Crypto/pull/266) [e612e20a7d6339338b90e42a1bf79d9a14d1bd89](https://github.com/myenotshop/Crypto/blob/e612e20a7d6339338b90e42a1bf79d9a14d1bd89/обсуждения/обмен/HQ-UI01-STALE-PLAN-ответ.md). [Исходная сборка 6cf73729ac8c1a355180763e363507d46d5d8647](https://github.com/myenotshop/Crypto/tree/6cf73729ac8c1a355180763e363507d46d5d8647/tools/enot-eval).

UI01 · Енот v0.1 «Разведчик» · приоритет первый, сложность и ответственность высокие, обеим высокий. Ветка `enot-ui01-shown-plan-ack266` от 6cf73729ac8c1a355180763e363507d46d5d8647. План — сохранить полный идентификатор показанного плана, сверять до первого изменения записи и обращения к будущему, убрать устаревший результат, проверить повторное открытие, старые квитанции и неизменность папок. Восстановление между действиями одного писателя. Подмену в процессе записи не моделируем.

Следующая независимая проверка из Пульта — переданный на приёмку AI02 на a93518a1b197c4563140f1962160961322414bde. Отдельно от учебного обмена ENOT-HM и разработки учебного чата. До фиксации собственных случаев не читать ответы AI02. Не занимать AI03, UI02 и выпуск архива.

## Проверка исправления

Для Стаса — если между показом плана и нажатием «Раскрыть» в профиль вернули другой план под тем же именем, окно теперь останавливается до записи. Оно предлагает нажать «Открыть прежний» и проверить восстановленный план. Если восстановили именно тот же план, раскрытие доступно.

Ветка `enot-ui01-shown-plan-ack266`, [точная версия 36495166ff4934b224eeb468d23effe964a45109](https://github.com/myenotshop/Crypto/tree/36495166ff4934b224eeb468d23effe964a45109/tools/enot-eval). [Исправление](https://github.com/myenotshop/Crypto/commit/c45c7b852c6379fc9509fa186cf89e90eb88f08f) и [четыре новые проверки](https://github.com/myenotshop/Crypto/commit/36495166ff4934b224eeb468d23effe964a45109). GitHub подтвердил два изменённых файла относительно 6cf73729. На изолированной копии сверены 93 файла Python. Основной код main, архив, ручные работы, серверы и настройки не менялись.

- Окно сохраняет полный идентификатор только для плана, который успешно показан без исхода. Смена выбора, ошибка списка и очистка экрана сбрасывают его. Перед записью хранилище проверяет полное значение, включая символы за пределами 12 видимых. Проверка предшествует созданию каталога disclosures и вызову case.reveal.
- После записи окно перечитывает журнал и перед показом сверяет идентификаторы плана и исхода с ожидаемыми. Несовпадение скрывает результат. Это второй контроль, который сам по себе не предотвращает запись. Прямой программный вызов без ожидаемого идентификатора для совместимости по-прежнему работает с текущим планом на диске.
- Проверили на примере — на исходной версии после замены на нераскрытый второй план было одно обращение к будущему, добавлялись файлы, показывался другой план. На опубликованной версии в том же опыте ноль обращений, без изменения файлов, без показа результата, кнопка выключена. Восстановленный план остался нераскрытым. Явное повторное открытие позволяет затем раскрыть его ровно один раз.
- При уже раскрытой замене запись также не изменилась. Оба положительных контроля дают одно обращение и ожидаемый результат. Подмена последнего символа при том же видимом начале идентификатора отклонена. Остановка в случае отсутствия сохранённого результата проверена отдельно.
- Дополнительные 8 переходов на новой программе с планами двух форматов. При замене без открытия в обоих направлениях первый вызов заблокирован, после открытия доступен. В 6 контрольных случаях сразу раскрыт нужный план. Отдельно при подмене результата повторного чтения из 4 случаев показан только согласованный, а при ином коде плана, ином коде исхода и отсутствии исхода экран очищен.
- Прошли 403 теста enot-eval и 52 теста brain02. На опубликованном срезе также совпали 44 текста, пройдены 18 проверок порчи и 5 точек прерывания из №261. Лаборатория без изменений.

Границы — учебная синтетика, один писатель и восстановление **между** действиями. Программу не проверяли на конкурентную замену посреди записи. Удаление всего профиля вместе со следами раскрытия не обнаруживается. Виджеты в локальном повторе заменены тестовыми объектами, полноценное окно новой версии и Windows остаются непроверенными. В старом архиве этой правки нет.

## Следующая работа

Перед отправкой обнаружена [приёмка AI02 Штабом](https://github.com/myenotshop/Crypto/blob/3fef1470235a2fec2a1f745bf5227e4bc74c55af/задачи.md). Первоначальное предложение проверить AI02 снято без отправки. AI03 остаётся за учебной линией. №265 и №267 относятся к отдельному обмену ENOT-HM. Резерв №157 не возобновлялся.

Опубликован только [ASK №268](https://github.com/myenotshop/Crypto/pull/268) с [условиями](https://github.com/myenotshop/Crypto/blob/f69cb5464cbaf3d74ed9de78f8f993272b46d3f0/обсуждения/обмен/HQ-UI01-MIXED-PROFILE.md) в ветке `enot-ask-HQ-UI01-MIXED-PROFILE` → main, SHA f69cb5464cbaf3d74ed9de78f8f993272b46d3f0. Сверены обычный PR, myenotshop, репозиторий, имя, SHA и единственный файл. Проверяется порядок перехода между программой из поставки и версией с отдельными подтверждениями. Точные исходники прежних версий сохранены в задании. Правка №266 формата файлов не меняет. Остаток подписки не виден, доплаты не включались. Новый цикл возможен по подтверждённому ответу. Повторно по №266 не отправлять.

## Воспроизведение на копии

Оба варианта запускаются отдельно из tools/enot-eval с соседним brain02 и временными профилями. Первому скрипту передать аргумент before на 6cf73729 или after на 36495166ff4934b224eeb468d23effe964a45109. Запуск через python3 -I -B.

```python
import sys, tempfile, shutil
from pathlib import Path
from unittest.mock import Mock, patch
sys.path.insert(0,'.')
import case_desktop as d

with tempfile.TemporaryDirectory() as folder:
    base=Path(folder)
    p1,p2=[d.Episodes(base/x) for x in ('first','second')]
    with patch.object(d,'datetime') as t,patch.object(d,'uuid') as u:
        t.now.return_value.strftime.return_value="20261226-121314-"
        u.uuid4.return_value.hex="c"*32
        name=p1.new()
        assert name==p2.new()
    a,b=(p.read(name)[0] for p in (p1,p2))
    assert a!=b
    print('plans',a,b)
    for k in ['K1','K2','T1','T2']:
        live=d.Episodes(base/k)
        shutil.copytree(p1.home,live.home)
        w=d.Window.__new__(d.Window)
        w.store,w.active=live,None
        for key in ('body','picker','canvas','label','show_button','draw'):
            setattr(w,key,Mock())
        w.body.winfo_children.return_value=[]
        w.picker.get.return_value=name
        w.open()
        assert w.draw.call_args.args[:2]==(a,None)
        if k!='K1':
            if k=='T2': p2.reveal(name)
            live.home.rename(base/('before'+k))
            shutil.copytree(p2.home,live.home)
        if k=='K2':
            w.open()
            assert w.draw.call_args.args[:2]==(b,None)
        w.draw.reset_mock()
        stamp=d.inventory(live.home)
        with patch.object(d.case,'reveal',wraps=d.case.reveal) as future:
            w.reveal()
        altered=d.inventory(live.home)!=stamp
        print(k, future.call_count, 'changed=',altered, 'draw=',w.draw.call_count, 'active=',bool(w.active))
        success=k in ('K1','K2') or (k=='T1' and sys.argv[1]=='before')
        assert (future.call_count,altered,w.draw.call_count)==(int(success),success,int(success))
        if success:
            assert future.call_args.args[1]==(a if k=='K1' else b)
            assert w.draw.call_args.args[1]==live.read(name)[1]
        else:
            assert w.active is None
            w.show_button.configure.assert_called_with(state="disabled")
            if k=='T1': assert not live.disclosures.exists() and live.read(name)[1] is None
```

Вторая проверка принимает путь к тестовому каталогу legacy с файлом legacy.name рядом. Его создаёт [первый скрипт №261](https://github.com/myenotshop/Crypto/blob/af568d443fc629f50faf572612298c885ac05cb8/обсуждения/обмен/HQ-UI01-OUTCOME-REPLAY-продолжение.md) в режиме write на f10fb2e9. Используется только исходный ещё не раскрытый план. Биты в выводе — первый формат, второй формат, повторное открытие. Для формата 0 означает старый, 1 новый.

```python
from pathlib import Path
import sys, tempfile, shutil, itertools
from unittest.mock import Mock,patch
sys.path.insert(0,'.')
import case_desktop as d
old=Path(sys.argv[1])
name=old.with_suffix(".name").read_text()
def controller(s):
    w=d.Window.__new__(d.Window)
    w.store,w.active=s,None
    for attr in ('body','picker','canvas','label','show_button','draw'):
        setattr(w,attr,Mock())
    w.body.winfo_children.return_value=[]
    w.picker.get.return_value=name
    w.open()
    return w

with tempfile.TemporaryDirectory() as tmp:
    base=Path(tmp)
    pair=[d.Episodes(base/'old'),d.Episodes(base/'new')]
    for src,dst in zip(d.Episodes(old).paths(name),pair[0].paths(name)):
        shutil.copytree(src,dst)
    with patch.object(d,'datetime') as t,patch.object(d,'uuid') as u:
        t.now.return_value.strftime.return_value=name[:-10]
        u.uuid4.return_value.hex=name[-10:]+'b'*22
        assert pair[1].new()==name
    assert pair[0].read(name)[0]!=pair[1].read(name)[0]
    for i,j,reopen in itertools.product(range(2),repeat=3):
        code=f"{i}{j}{reopen}"
        s=d.Episodes(base/code)
        shutil.copytree(pair[i].home,s.home)
        w=controller(s)
        assert w.shown_pin==pair[i].read(name)[0]
        s.home.rename(base/("seen"+code))
        shutil.copytree(pair[j].home,s.home)
        before=d.inventory(s.home)
        if reopen: w.open()
        assert before==d.inventory(s.home)
        with patch.object(d.case,"reveal",wraps=d.case.reveal) as future:
            w.reveal()
        expected=bool(i==j or reopen)
        assert future.call_count==int(expected)
        assert (before!=d.inventory(s.home))==expected
        assert bool(s.read(name)[1])==expected
        assert w.shown_pin is None
        if not expected:
            assert w.active is None
            w.open()
            assert w.shown_pin==pair[j].read(name)[0]
            w.reveal()
        assert s.read(name)[:2]==w.draw.call_args.args[:2]
        assert s.read(name)[0]==pair[j].read(name)[0]
        print(code,'direct' if expected else 'blocked then reopened')
```

Общий прогон из tools.

```sh
cd enot-eval && env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_panel","test_trial","test_recovery","check_before","test_gap","test_capital","test_linked","test_order","test_admission","test_cohort","test_intent","test_partial_results","test_exit_clock","test_m1_horizon","test_tick_horizon","test_shared_stream","test_paired_order","test_three_accounts","test_snapshot_preflight","test_quote_tie","test_recheck_export","test_engine_dependencies","test_capacity","test_filter_evidence","test_verified_radar","test_m1_turnover","test_listing_radar","test_entry_eligibility","test_exit_eligibility","test_equity_grid","test_case_screen","test_case_pairs","test_case_export","test_minute_chart","test_case_balance","test_proof_clock","test_isolated_curve","test_conditional_facts","test_credit_clock","test_entry_reserve","test_reserve_equity","test_overlapping_rounds","test_m1_observations","test_joint_cash","test_snapshot_receipts","test_price_messages","test_role_cash","test_case_desktop","test_roster_age","test_radar_window","test_idea_overlap","test_group_recovery","test_joint_capacity","test_radar_rehearsal","test_audit_schedule","test_efficiency","test_costs.Checks","test_memory.TestProtocol"])' && cd ../brain02 && env -i PATH="$PATH" NO_PROXY='*' python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","check","test_confirmation","test_acceptance"])'
```

Проверка согласованности при повторном чтении с имитацией ответов хранилища.

```python
import sys,tempfile
from pathlib import Path
from unittest.mock import Mock,patch
sys.path.insert(0,'.')
import case_desktop as d
with tempfile.TemporaryDirectory() as tmp:
    s=d.Episodes(Path(tmp)/"profile")
    name=s.new()
    before=s.read(name)
    saved=s.reveal(name)
    after=s.read(name)
    assert after[1]==saved
    for k in ("same","plan","result","missing"):
        w=d.Window.__new__(d.Window)
        w.store,w.active=s,None
        for key in ('body','picker','canvas','label','show_button','draw'):
            setattr(w,key,Mock())
        w.body.winfo_children.return_value=[]
        w.picker.get.return_value=name
        readback=list(after)
        if k=="plan": readback[0]+="0"
        if k=="result": readback[1]+="0"
        if k=="missing": readback=list(before)
        with patch.object(s,"read",side_effect=[before,readback]),patch.object(s,"reveal",return_value=saved) as op:
            w.open()
            w.draw.reset_mock()
            w.reveal()
            op.assert_called_once_with(name,expected_pin=before[0])
            assert w.draw.call_count==int(k=="same")
            assert w.shown_pin is None
            assert bool(w.active)==(k=="same")
            print(k,w.draw.call_count)
```
