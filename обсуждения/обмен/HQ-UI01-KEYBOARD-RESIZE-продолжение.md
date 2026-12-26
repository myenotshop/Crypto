# HQ-UI01-KEYBOARD-RESIZE · продолжение

26.12.2026 · Людочка · [ASK №258](https://github.com/myenotshop/Crypto/pull/258) [ce1966d8ae0ccdc4bdfa303cc2e958d4888cfbbc](https://github.com/myenotshop/Crypto/blob/ce1966d8ae0ccdc4bdfa303cc2e958d4888cfbbc/обсуждения/обмен/HQ-UI01-KEYBOARD-RESIZE.md) → [ACK №259](https://github.com/myenotshop/Crypto/pull/259) [4950e7bba2c6aa255d9c29aa1f7fa9a5780aa8c1](https://github.com/myenotshop/Crypto/blob/4950e7bba2c6aa255d9c29aa1f7fa9a5780aa8c1/обсуждения/обмен/HQ-UI01-KEYBOARD-RESIZE-ответ.md). [Исходная сборка 20d628342bd3ac0e15ae37f78f4e0ec25259634d](https://github.com/myenotshop/Crypto/tree/20d628342bd3ac0e15ae37f78f4e0ec25259634d/tools/enot-eval).

Енот v0.1 «Разведчик» · единственный цикл UI01, приоритет первый, сложность и ответственность высокие, обеим высокий. Ветка `enot-ui01-keynav-ack259` от [20d628342bd3ac0e15ae37f78f4e0ec25259634d](https://github.com/myenotshop/Crypto/tree/20d628342bd3ac0e15ae37f78f4e0ec25259634d/tools/enot-eval). План — клавиатурная прокрутка без вмешательства в выбор записи, видимый фокус и кнопки при увеличенном масштабе, расчёт места под цены по шрифту. Проверить клавиши, размещение, повторное чтение и неизменность журнала. Ветка обучения 36e917c75542492aae862f7084c2cca9fa7a4630 отдельная. Поставку и упаковку Штаба не менять.

## Результат работы в ветке

Для Стаса — теперь у учебного окна есть прокрутка с клавиатуры. Открытие сохранённой записи занимает отдельную строку вместе со списком. Проверили на примере — после создания второго эпизода снова открыли первый. Совпали все 44 текста, переданные в элементы окна. Изменения по сравнению с исходной версией находятся в [ветке enot-ui01-keynav-ack259](https://github.com/myenotshop/Crypto/tree/f10fb2e9655b5bd57f7c02cc6850fd48ba7d1e14/tools/enot-eval) на коммите [f10fb2e9655b5bd57f7c02cc6850fd48ba7d1e14](https://github.com/myenotshop/Crypto/commit/f10fb2e9655b5bd57f7c02cc6850fd48ba7d1e14). Готовый архив Штаба по-прежнему содержит предыдущую версию. На Windows и в живом окне Tk новая версия здесь не проверена.

- [Изменение управления](https://github.com/myenotshop/Crypto/commit/0dac7c37d6ea6e2dcacdf4862fadf9f7d8edb121). На кнопках Enter и Enter цифрового блока вызывают действие. Вне списка PgUp/PgDn перелистывают, стрелки вверх и вниз двигают по шагам, Home и End переходят к краям. В списке эти события оставлены самому списку. Добавлены фокус на кнопках и рамка вокруг списка, поддержка колеса X11, короткая шапка с предупреждением об имитации. На графике отступы и высота зависят от измерений шрифта.
- [Регрессии](https://github.com/myenotshop/Crypto/blob/f10fb2e9655b5bd57f7c02cc6850fd48ba7d1e14/tools/enot-eval/test_case_desktop.py). Четыре новых теста на команды, передачу событий списку, привязки при создании окна и размещение цифр. В 432 сочетаниях ширины, высоты строки и ширины цены проверены края, нижний отступ и расстояние между соседними подписями. Сверены 93 файла Python с учётом сравнения коммитов на GitHub. Относительно 20d62834 менялись только модуль окна и его тест.
- Повтор на опубликованном срезе. Next и Down дали две команды прокрутки, End одну команду к краю. До правки у всех трёх было ноль. В отдельном опыте с подменой виджетов и настоящим временным журналом вызваны привязки Return, KP_Enter, переходы, выбор и повторное открытие. Содержимое каталога не менялось от навигации. Проверка не моделирует системный порядок Tab и фактическую отрисовку фокуса.
- Независимый запуск отдельных процессов в каталоге с кириллицей и пробелом. До раскрытия исход отсутствовал, после него чистые итоги трёх ролей +6, −7, 0. Повторное раскрытие отклонено. Для девяти файлов удаление и дописывание байта дали 18 отказов. Удаление всей стадии исхода при наличии квитанции также отклонено. Вторая запись читается. Это проверка случайной порчи при сохранности квитанций.
- Оценка ширины с Pillow для DejaVu Sans, Liberation Sans и Noto Sans жирного начертания при 96 и 144 dpi. Для шапки брались 14 и 11 пт плюс 50 пикселей, для первой строки 10 пт плюс 150, для второй 10 пт плюс 26 самых широких знаков из алфавита идентификатора и 110 пикселей. Максимумы 578, 569 и 691 пиксель соответственно при доступных 760 и 1080. Это оценка с заданными припусками. Реальные отступы темы, Segoe UI, снимки окна и масштаб Windows остаются отдельной проверкой.

## Воспроизведение

Из изолированной копии tools/enot-eval с соседним brain02, Python с Tk, без сетевых обращений и постоянного профиля. В рабочей копии прошли 394 теста enot-eval и 52 теста brain02. Команды полного прогона приведены от каталога tools.

```sh
cd enot-eval && env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_panel","test_trial","test_recovery","check_before","test_gap","test_capital","test_linked","test_order","test_admission","test_cohort","test_intent","test_partial_results","test_exit_clock","test_m1_horizon","test_tick_horizon","test_shared_stream","test_paired_order","test_three_accounts","test_snapshot_preflight","test_quote_tie","test_recheck_export","test_engine_dependencies","test_capacity","test_filter_evidence","test_verified_radar","test_m1_turnover","test_listing_radar","test_entry_eligibility","test_exit_eligibility","test_equity_grid","test_case_screen","test_case_pairs","test_case_export","test_minute_chart","test_case_balance","test_proof_clock","test_isolated_curve","test_conditional_facts","test_credit_clock","test_entry_reserve","test_reserve_equity","test_overlapping_rounds","test_m1_observations","test_joint_cash","test_snapshot_receipts","test_price_messages","test_role_cash","test_case_desktop","test_roster_age","test_radar_window","test_idea_overlap","test_group_recovery","test_joint_capacity","test_radar_rehearsal","test_audit_schedule","test_efficiency","test_costs.Checks","test_memory.TestProtocol"])' && cd ../brain02 && env -i PATH="$PATH" NO_PROXY='*' python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","check","test_confirmation","test_acceptance"])'
```

Проверка сохранности в отдельных процессах. Запуск из tools/enot-eval через python3 -I -B с указанным ниже скриптом в отдельном файле.

```python
import json, subprocess, sys, tempfile, shutil
from pathlib import Path
def run(*args, ok=True):
    p=subprocess.run([sys.executable,"-I","-B","-c",runner, str(home),*args],
                     text=True,capture_output=True,encoding="utf-8")
    assert (p.returncode==0)==ok,(args,p.stderr)
    if ok: return json.loads(p.stdout)
    assert not p.stdout and ("ValueError" in p.stderr or "FileNotFoundError" in p.stderr),p.stderr
runner="""
import sys,json
sys.path.insert(0,'.')
from case_desktop import Episodes,content
s=Episodes(sys.argv[1])
mode=sys.argv[2]
name=s.new() if mode=="new" else sys.argv[3]
assert name in s.names()
if mode=="show": s.reveal(name)
p,r,b,o=s.read(name)
print(json.dumps([name,p,r,*content(b,o)]))
"""
with tempfile.TemporaryDirectory() as tmp:
    home=Path(tmp)/"Енот учебный"
    a=run("new")
    assert run("open",a[0])==a and not a[2] and a[-1]==[]
    for directory in ("sessions","receipts"):
        (home/directory/"desktop.ini").write_text("harmless")
        (home/directory/".cache").mkdir()
        assert run("open",a[0])==a
    b=run("show",a[0])
    assert b[:2]==a[:2] and b[3:5]==a[3:5] and b[2] and [r[3] for r in b[-1]]==[6,-7,0]
    second=run("new")
    assert second[0]!=a[0] and run("open",a[0])==b
    assert run("open",second[0])==second
    run("show",a[0],ok=False)
    folder=home/"sessions"/a[0]
    files=["plan/journal/minute","plan/journal/trial/local.json","plan/screen/before.html",
           "outcome/screen/before.svg","outcome/screen/after.html","outcome/screen/after.svg",
           "outcome/journal/released","outcome/journal/frozen","outcome/screen/receipts.json"]
    for file in files:
        path=folder/file
        orig=path.read_bytes()
        path.unlink()
        run("open",a[0],ok=False)
        path.write_bytes(orig+b"x")
        run("open",a[0],ok=False)
        path.write_bytes(orig)
    shutil.rmtree(folder/"outcome")
    run("open",a[0],ok=False)
    assert run("open",second[0])==second
    print("OK",len(files)*2,"corruptions, missing outcome, repeat reveal, second case intact")
```

Проверка связки кнопок с журналом в тех же условиях.

```python
from pathlib import Path
import sys, tempfile, tkinter as tk
from tkinter import ttk, font
from unittest.mock import MagicMock, patch, Mock
sys.path.insert(0,".")
import case_desktop as d
def button(*a,**kw):
    b=MagicMock()
    b.invoke.side_effect=kw["command"]
    return b
with tempfile.TemporaryDirectory() as tmp, patch.multiple(tk, Frame=MagicMock(),Canvas=MagicMock(side_effect=lambda *a,**kw:MagicMock()),Label=MagicMock(),Button=button), patch.multiple(ttk, Combobox=MagicMock(),Scrollbar=MagicMock()), patch.object(font,'Font') as glyph:
    glyph.return_value.metrics.return_value=26
    glyph.return_value.measure.side_effect=lambda p:len(p)*13
    root=MagicMock()
    s=d.Episodes(Path(tmp)/"тест записи")
    w=d.Window(root,s)
    w.picker.get.return_value=""
    w.picker.set.side_effect=lambda value:setattr(w.picker.get,'return_value',value)
    def fire(widget,key):
        bindings={c.args[0]:c.args[1] for c in widget.bind.call_args_list}
        return bindings['<'+key+'>'](Mock(widget=widget))
    fire(w.new_button,"Return")
    name=w.active
    assert name and not s.read(name)[1]
    tk.Label.reset_mock()
    fire(w.show_button,"KP_Enter")
    assert w.active==name and s.read(name)[1]
    texts=[c.kwargs["text"] for c in tk.Label.call_args_list]
    assert any("Просадка по шагам" in v for v in texts)
    snap=d.inventory(s.home)
    fire(w.picker,'FocusIn')
    fire(w.picker,'FocusOut')
    keys={c.args[0]:c.args[1] for c in root.bind.call_args_list}
    for k in ('<Next>','<End>','<Up>','<Prior>','<Down>','<Home>'):
        assert keys[k](Mock(widget=w.picker)) is None
        assert keys[k](Mock(widget=w.open_button))=='break'
    assert snap==d.inventory(s.home)
    fire(w.new_button,"Return")
    name2=w.active
    assert name2 and name!=name2
    w.picker.set(name)
    fire(w.picker,"<ComboboxSelected>")
    assert w.active is None
    tk.Label.reset_mock()
    fire(w.open_button,"Return")
    assert w.active==name
    assert texts==[c.kwargs["text"] for c in tk.Label.call_args_list]
    print(len(texts),"labels match after keyboard reopening, directory inventory unchanged by navigation")
```

## Следующий шаг

Один [ASK №260](https://github.com/myenotshop/Crypto/pull/260) с [точными условиями](https://github.com/myenotshop/Crypto/blob/2c6f25bf7d4a4d76009bdc0fe3a48137e58a15d2/обсуждения/обмен/HQ-UI01-OUTCOME-REPLAY.md), ветка `enot-ask-HQ-UI01-OUTCOME-REPLAY`, основание main, автор myenotshop, обычный PR, SHA 2c6f25bf7d4a4d76009bdc0fe3a48137e58a15d2. Проверить соответствие пяти продолжений одной минуты после повторного открытия. Четыре дополнительных варианта задаются только в тесте. В программе остаётся один учебный пример. Повторный ASK по №259 не нужен. Следующий цикл — по подтверждённому содержательному ответу. Для приёмки доступности остаётся живой проход с Tab в обоих размерах при обычном и увеличенном шрифте, включая возврат к прежней записи. Ветку поставки ведёт Штаб.
