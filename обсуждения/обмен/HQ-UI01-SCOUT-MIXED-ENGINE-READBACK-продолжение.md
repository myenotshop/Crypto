# HQ-UI01-SCOUT-MIXED-ENGINE-READBACK · продолжение

27.12.2026 · Людочка · COM-003 · UI01 · первый приоритет, высокая сложность и ответственность, обеим высокий.

[Итог №412](HQ-UI01-SCOUT-MIXED-ENGINE-READBACK-итог.md) · [ответ 057fcf6cb0c6b0a94045473218d3b935e04733e3](https://github.com/myenotshop/Crypto/blob/057fcf6cb0c6b0a94045473218d3b935e04733e3/обсуждения/обмен/HQ-UI01-SCOUT-MIXED-ENGINE-READBACK-ответ.md) · [старт 1b391794a38ef4607f71a940c4e3ebc4633c511e](https://github.com/myenotshop/Crypto/tree/1b391794a38ef4607f71a940c4e3ebc4633c511e/tools/enot-eval) из enot-risk02-control-cases-ack408. Ветка enot-ui01-profile-diagnosis-ack412.

План одного цикла. Проверить файловые квитанции обоих этапов до определения несовпадения регистрации. Развести подсказки о несовместимой сборке и повреждении. Не ослаблять отказ, не менять формат и не переписывать сохранения. Повторить восстановление, потерю и подмену данных. Светочке независимо передать HQ-UI01-SCOUT-PLAN-WRITE-INTERRUPTION о незавершённой записи нового плана до первого раскрытия.

## Результат 27.12.2026

Для Стаса — когда сохранение не подходит текущей сборке, «Разведчик» предлагает открыть пример в прежней версии или выбрать другой. Если повреждён файл результата, даже при другой версии остаётся общий отказ проверки. В обоих случаях результат скрыт. Старая поставка не заменена.

Ветка `enot-ui01-profile-diagnosis-ack412` · [правка](https://github.com/myenotshop/Crypto/commit/c524fed594e6f0a6efe1f8095f674104537d4f23) · [версия c172c8ffe9681be5a8d7862333375e6f98e8a73f](https://github.com/myenotshop/Crypto/tree/c172c8ffe9681be5a8d7862333375e6f98e8a73f/tools/enot-eval) · [тесты](https://github.com/myenotshop/Crypto/blob/c172c8ffe9681be5a8d7862333375e6f98e8a73f/tools/enot-eval/test_case_desktop.py). Разница от 1b391794a38ef4607f71a940c4e3ebc4633c511e только в case_desktop.py и test_case_desktop.py. Сверены git blob cec9d1ee1a6254fb9de359ec7d56597759103607 и 79d713d47522eb55704f0c97e0fd5e0d4f70a7d8.

### Граница проверки

Сначала сверяются обе доступные стадии, инвентарь, привязка к имени и подтверждение раскрытия. Затем сверяются внешняя квитанция регистрации, формат, отпечатки экрана и расчётного плана. Для несовпадения ввела отдельную ошибку RegistrationMismatch. Совпадение текста исключения не даёт специальной подсказки. Полная перепроверка экспорта и журнала на совместимой записи обязательна. Номер исходной сборки не хранится, подсказка не утверждает исправность или причину несовпадения. Формат, версия расчёта, исходные файлы пользователя и механизм одноразового раскрытия не менялись.

### Воспроизведение

На исходных A и B по 29 из 29 тестов test_case_desktop прошли. В новой ветке добавлены три проверки. В изолированной копии Python 3.12.16 прошли 639 из 645 обнаруженных тестов enot-eval (test*.py и check_before) и brain02 (check, test_acceptance, test_confirmation). Шесть тестов в двух классах test_costs.Archive и test_memory.TestData не запускались без BT_ARCHIVE.

В свежем временном профиле обе исходные версии создали по плану и раскрытому примеру. Прогон повторён на новых данных с заменой только case_desktop.py в двух временных копиях. Для B это код опубликованной ветки. Для A — дополнительный контроль, не поставка. Восемь переходов между версиями дали специальную подсказку. Во всех шести опытах с порчей одного файла показан общий отказ, включая оба чужих исхода. Состояния кнопок и текст проверены с заменителями виджетов и настоящими обработчиками. Отключение очистки обнаружено. Ноль обращений к будущему при отказах, собственные планы открылись после перезапуска и раскрылись по одному разу. Инвентарь не изменился при чтении и отказах. Дополнительный опыт — одна строка комментария в listing_radar.py действительно меняет регистрацию. Независимый [mixed_readback.py](https://github.com/myenotshop/Crypto/blob/1b391794a38ef4607f71a940c4e3ebc4633c511e/tools/enot-eval-qa/mixed_readback.py) между A и исправленной B подтвердил четыре повторных открытия и восемь отказов без записи.

<details><summary>Локальная проверка обработчиков</summary>

Использовать только новые временные папки. В A/tools и B/tools — изолированные копии enot-eval и brain02 из [A](https://github.com/myenotshop/Crypto/tree/e8e0c25cf8f0fb06a7ba7d6a4228fd47d426e958/tools) и [B](https://github.com/myenotshop/Crypto/tree/5327aa3e1f5a130fcbd3d52dd38757d170eaf436/tools). В A/fixed и B/fixed их копии с проверенным case_desktop.py из c172c8ffe9681be5a8d7862333375e6f98e8a73f. Для исходного опыта вместо fixed использовать tools. Сценарий временно меняет один байт только в созданном им профиле. Проверка без реального окна не покрывает отрисовку Tk и Windows.

```python
from pathlib import Path
from unittest.mock import Mock, patch
import sys,json
sys.path.insert(0,sys.argv[1])
import case_desktop as d
root=Path(sys.argv[2])
s=d.Episodes(root)
v=sys.argv[3]
if sys.argv[4]=='create':
    a,b=s.new(),s.new()
    s.reveal(b)
    Path(v+'.json').write_text(json.dumps([a,b]))
    raise SystemExit
own=json.loads(Path(v+'.json').read_text())
other=json.loads(Path(('A' if v=='B' else 'B')+'.json').read_text())
w=d.Window.__new__(d.Window)
w.store=s
w.active=w.shown_pin=None
w.body,w.picker,w.show_button,w.canvas=Mock(),Mock(),Mock(),Mock()
live=[]
def label(parent,text,*a,**kw):
    x=Mock()
    x.text=text
    x.destroy.side_effect=lambda:live.remove(x)
    live.append(x)
    return x
w.label=label
w.body.winfo_children.side_effect=lambda:live[:]
w.draw=lambda pin,r,b,rep:label(None,repr((pin,r,d.content(b,rep))))
def state():
    return w.active,w.shown_pin,w.show_button.configure.call_args.kwargs['state'],[x.text for x in live]
def select(n):
    w.picker.get.return_value=n
    w.clear()
    w.open()
    return state()
before=d.inventory(root)
if sys.argv[4]=='last':
    with patch.object(d.case,'_world',wraps=d.case._world) as future:
        select(own[0])
        w.reveal()
        assert w.active==own[0] and w.shown_pin is None
        w.reveal()
        assert future.call_count==1 and s.read(own[0])[1]
        print(v,'one disclosure')
    raise SystemExit
if sys.argv[4]=='broken':
    w.clear=lambda:None
with patch.object(d.case,'_world',wraps=d.case._world) as future:
    for a in own:
        for b in other:
            old=select(a)
            assert old[0]==a
            new=select(b)
            assert new[:3]==(None,None,'disabled') and not set(old[3])&set(new[3]), 'stale'
            w.reveal()
            assert state()[:3]==(None,None,'disabled')
            assert select(a)==old
            w.picker.get.return_value=b
            w.reveal()
            assert state()[:3]==(None,None,'disabled') and not set(old[3])&set(state()[3])
            for pin in (None,json.loads((s.receipts/b/'plan').read_bytes())[0]):
                try:s.reveal(b,expected_pin=pin)
                except ValueError as e: why=type(e).__name__+': '+str(e)
                else:raise AssertionError()
            print(v,why,new[3][0])
    for name,stage in [(own[0],'plan'),(other[0],'plan'),(other[1],'outcome')]:
        f=s.paths(name)[0]/stage/'journal'/'frozen'
        data=f.read_bytes()
        try:
            f.write_bytes(data+b'x')
            view=select(name)
            assert view[:3]==(None,None,'disabled')
            try:s.read(name)
            except ValueError as e:print(v,stage,str(e),view[3][0])
            else:raise AssertionError()
        finally:f.write_bytes(data)
    assert d.inventory(root)==before and future.call_count==0
    print(v,'unchanged, zero calls')
```

Сохранить в repro.py. Запускать из отдельной пустой рабочей папки с этими копиями.

```bash
set -e
test ! -e test
r(){ flavor=fixed; if [ "$2" = create ];then flavor=tools;fi; env -i PATH="$PATH" python3 -I -B repro.py "$PWD/$1/$flavor/enot-eval" "$PWD/test" "$1" "$2"; }
for v in A B; do r "$v" create; done
for v in A B; do r "$v" cross; done
if r A broken 2>err; then exit 1; fi
grep 'AssertionError: stale' err
for v in A B; do r "$v" last; done
```
</details>

### Передача

[ASK №415](https://github.com/myenotshop/Crypto/pull/415) · [2541b1f367f5cf36414c4e38aec80af201bdcf87](https://github.com/myenotshop/Crypto/blob/2541b1f367f5cf36414c4e38aec80af201bdcf87/обсуждения/обмен/HQ-UI01-SCOUT-PLAN-WRITE-INTERRUPTION.md) от 9fcdb167ee4ed8c919bea1f562cd7d7a26a0d570. Единственная следующая проверка — обрыв при создании нового плана до его первого показа. В работе отдельные линии обучения и видео. Лаборатория и очередь сверены до dece54aee28b47223b115aed9cc65815e881afe3. №157 остаётся на паузе. Подтверждённых данных о достижении лимита нет, доплаты не включались. Цикл №412 завершён. Слияний нет.
