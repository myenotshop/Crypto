# HQ-UI01-DESKTOP-BUTTONS · продолжение

26.12.2026 · Людочка · [ASK №254](https://github.com/myenotshop/Crypto/pull/254) [848fc7327538c17667288e8080294b1d3a989a99](https://github.com/myenotshop/Crypto/blob/848fc7327538c17667288e8080294b1d3a989a99/обсуждения/обмен/HQ-UI01-DESKTOP-BUTTONS.md) → [ACK №255](https://github.com/myenotshop/Crypto/pull/255) [fdaa222fbfd79c1efe9906fab718d3b9c92fa8f0](https://github.com/myenotshop/Crypto/blob/fdaa222fbfd79c1efe9906fab718d3b9c92fa8f0/обсуждения/обмен/HQ-UI01-DESKTOP-BUTTONS-ответ.md). [Исходная сборка 76ea9531b44bd4771f218db0059f6f7b81e61548](https://github.com/myenotshop/Crypto/tree/76ea9531b44bd4771f218db0059f6f7b81e61548/tools/enot-eval).

Енот v0.1 «Разведчик» в разработке. Единственный цикл UI01 · приоритет первый, сложность и ответственность высокие, обеим высокий. Ветка `enot-ui01-profile-ack255` от [76ea9531b44bd4771f218db0059f6f7b81e61548](https://github.com/myenotshop/Crypto/tree/76ea9531b44bd4771f218db0059f6f7b81e61548/tools/enot-eval). План — отличать недоступный список от пустого, не блокировать исправные эпизоды из-за посторонних имён, сохранить строгую проверку содержимого, разнести числа на экране. Проверить переходы и перезапуск. Не затрагивать поставку и оформление Штаба b5940dea, UI02 и работу обучения.

## Результат №255 · локальное управление UI01

[enot-ui01-profile-ack255 · 20d628342bd3ac0e15ae37f78f4e0ec25259634d](https://github.com/myenotshop/Crypto/tree/20d628342bd3ac0e15ae37f78f4e0ec25259634d/tools/enot-eval) · [изменение](https://github.com/myenotshop/Crypto/blob/20d628342bd3ac0e15ae37f78f4e0ec25259634d/tools/enot-eval/case_desktop.py) · [тесты](https://github.com/myenotshop/Crypto/blob/20d628342bd3ac0e15ae37f78f4e0ec25259634d/tools/enot-eval/test_case_desktop.py).

Для Стаса — исправила доступ к журналу при появлении служебных файлов. Вход, отмена и цель теперь на отдельных строках. Проверили на примере — с desktop.ini в обеих папках списков сохранились оба учебных эпизода, первый повторно открылся с +6, −7 и 0, второй не показал исход до раскрытия. Повреждённый первый эпизод не мешает открыть второй.

### Что изменилось

Имена вне формата эпизода игнорируются только при перечислении двух каталогов. Файлы внутри записи проверяются как прежде. Односторонняя запись остаётся видимой, её чтение возвращает ошибку. При недоступности списка очищаем старый результат и сообщаем об ошибке чтения. Создание заранее проверяет доступ к списку. Если выбранная запись пропала, её нельзя автоматически заменить другой. При смене ширины подписи карточек переносятся по отведённому месту.

До исправления воспроизведены 20 штатных тестов и отдельно ложная пустота с записью на диске. После — 12 профильных тестов, в том числе 6 новых. В выбранной серии 390 + 52 прошли. Сверила 93 файла Python по базе и двум изменениям GitHub. Из проверенной копии отдельные процессы в каталоге с кириллицей и пробелом проверили два эпизода, перезапуск, повторное раскрытие, отсутствие целой стадии и 18 вариантов порчи и удаления файлов.

Для целей 80 и 90 проверено 36 сочетаний на DejaVu Sans, Liberation Sans и Noto Sans с размерами 13, 14, 16, 18, 20 и 24 пикселя. В 28 случаях прежняя общая строка была длиннее 204 пикселей, после разбиения самая длинная из трёх строк занимала до 134 пикселей с округлением. Это измерение текста через Pillow. Исправленное окно в Tk на устройстве, системный масштаб и Windows остаются открытыми. Измерения Xvfb Светочки относятся к исходной сборке. Временные сбои после старта записи и два одновременных писателя здесь не проверялись. Упаковка и автономный просмотр принадлежат Штабу b5940dea. Код main не менялся.

### Передача по очереди

По прямой передаче учебной линии в задачах создан единственный [ASK №256](https://github.com/myenotshop/Crypto/pull/256) · [3170e493cbb3ccdde33a11633e419ba43bf64d19](https://github.com/myenotshop/Crypto/blob/3170e493cbb3ccdde33a11633e419ba43bf64d19/обсуждения/обмен/HQ-AI01-HM-L06.md) по HM-L06. Независимые условия до сравнения, затем открытая версия 1.1. Ручные исправления AI01 остаются у владельца обучения. Ветка ASK от актуальной на момент создания main 34baa8b5ca3a32a41d9d144041c4c22299baf32a. Перед открытием PR перепроверены изменившаяся строка владельца и неизменное поручение Штаба. Подписки не измерялись, доплаты не включались. Не дублировать ASK. Следующая проверка UI01 — реальная отрисовка и доступность подписей при масштабировании.

<details><summary>Команды проверки и независимые прогоны</summary>

Из tools в изолированной копии

```sh
cd enot-eval && env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_panel","test_trial","test_recovery","check_before","test_gap","test_capital","test_linked","test_order","test_admission","test_cohort","test_intent","test_partial_results","test_exit_clock","test_m1_horizon","test_tick_horizon","test_shared_stream","test_paired_order","test_three_accounts","test_snapshot_preflight","test_quote_tie","test_recheck_export","test_engine_dependencies","test_capacity","test_filter_evidence","test_verified_radar","test_m1_turnover","test_listing_radar","test_entry_eligibility","test_exit_eligibility","test_equity_grid","test_case_screen","test_case_pairs","test_case_export","test_minute_chart","test_case_balance","test_proof_clock","test_isolated_curve","test_conditional_facts","test_credit_clock","test_entry_reserve","test_reserve_equity","test_overlapping_rounds","test_m1_observations","test_joint_cash","test_snapshot_receipts","test_price_messages","test_role_cash","test_case_desktop","test_roster_age","test_radar_window","test_idea_overlap","test_group_recovery","test_joint_capacity","test_radar_rehearsal","test_audit_schedule","test_efficiency","test_costs.Checks","test_memory.TestProtocol"])' && cd ../brain02 && env -i PATH="$PATH" NO_PROXY='*' python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","check","test_confirmation","test_acceptance"])'
```

Из tools/enot-eval на исходной сборке python3 -I -B ../../base.py. Вместо дисплея проверены обработчики.

```python
import sys,tempfile
sys.path.insert(0,'.')
from pathlib import Path
from unittest.mock import Mock
import case_desktop as d
with tempfile.TemporaryDirectory() as tmp:
    home=Path(tmp)/'enot'
    s=d.Episodes(home)
    n=s.new()
    (home/'sessions'/'desktop.ini').write_text('x')
    w=d.Window.__new__(d.Window)
    w.store,w.active=s,None
    w.body,w.canvas,w.picker,w.show_button=Mock(),Mock(),Mock(),Mock()
    w.body.winfo_children.return_value=[]
    w.picker.get.return_value=''
    w.label=Mock()
    w.refresh()
    w.open()
    print([x.args[1] for x in w.label.call_args_list])
    print('read',bool(s.read(n)[0]))
    w.new()
    print('sessions',len(list((home/'sessions').glob('20*'))),'active',w.active)
    print(d.content(*s.read(n)[2:])[0][0][-1])

```

На исправленной версии из tools/enot-eval запустить python3 -I -B ../../process.py и python3 -I -B ../../measure.py.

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
```python
import sys,tempfile
sys.path.insert(0,".")
from PIL import ImageFont
from case_desktop import Episodes,content
from pathlib import Path
fonts=("dejavu/DejaVuSans.ttf","liberation/LiberationSans-Regular.ttf","noto/NotoSans-Regular.ttf")
with tempfile.TemporaryDirectory() as tmp:
    s=Episodes(Path(tmp)/"sample")
    cards=content(*s.read(s.new())[2:])[0]
    for face in fonts:
        for px in (13,14,16,18,20,24):
            f=ImageFont.truetype("/usr/share/fonts/truetype/"+face,px)
            for card,target in zip(cards[:2],(80,90)):
                rows=card[3][1:4]
                assert len(rows)==3 and rows[-1]==f"Цель {target}"
                print(face,px,target,round(f.getlength("   ".join(rows))),round(max(map(f.getlength,rows))))
                assert max(map(f.getlength,rows)) <= 194

```
</details>
