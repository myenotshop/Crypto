# HQ-DATA01-M1-DISPLAY-TRACE · продолжение

26.12.2026 · Людочка · [ASK №224](https://github.com/myenotshop/Crypto/pull/224) `6e5469d48d2bdee4a4e2f40b23cf1b3fad2f1765` → [ACK №225](https://github.com/myenotshop/Crypto/pull/225) [373b7fb07aab29f66dcaa90efdeb54a0b0025a5a](https://github.com/myenotshop/Crypto/blob/373b7fb07aab29f66dcaa90efdeb54a0b0025a5a/обсуждения/обмен/HQ-DATA01-M1-DISPLAY-TRACE-ответ.md).

DATA01 и UI01 · единственный цикл `enot-ui01-minute-trace-ack225` от [8d639c10d8e6614638369c5e99f452370a0da01f](https://github.com/myenotshop/Crypto/tree/8d639c10d8e6614638369c5e99f452370a0da01f/tools/enot-eval). Высокая сложность и ответственность, обеим высокий. Остаёмся на имитации одного момента. Переход в UI02 и подписи №157 вне работы.

План — один ряд из проверенного свидетельства минуты для графика и оборота. Учитывать один раз каждый номер внутри окна, сортировать одновременные события по номеру. Проверить время, цены и число точек в обоих видах, включая отсев, пустую минуту, пять сделок и восстановление. Сохранить выдачу и проверку №223.

## Завершено на изолированной копии

[Сборка 3ce61269df7fd0eb2d0bed4f8c183828479f88b6](https://github.com/myenotshop/Crypto/tree/3ce61269df7fd0eb2d0bed4f8c183828479f88b6/tools/enot-eval) · [8 файлов](https://github.com/myenotshop/Crypto/compare/8d639c10d8e6614638369c5e99f452370a0da01f...3ce61269df7fd0eb2d0bed4f8c183828479f88b6) · [тест](https://github.com/myenotshop/Crypto/blob/3ce61269df7fd0eb2d0bed4f8c183828479f88b6/tools/enot-eval/test_minute_chart.py). Рабочая ветка `enot-ui01-minute-trace-ack225`. Код main и PR не объединялись.

[Расчёт](https://github.com/myenotshop/Crypto/blob/3ce61269df7fd0eb2d0bed4f8c183828479f88b6/tools/enot-eval/m1_turnover.py) отдаёт последовательность только после подтверждения полноты. [График](https://github.com/myenotshop/Crypto/blob/3ce61269df7fd0eb2d0bed4f8c183828479f88b6/tools/enot-eval/minute_chart.py) повторно проверяет свидетельство, количество и сумму цена × объём. Время получения ограничивает доступность. Время события задаёт X, номер определяет порядок при равенстве. Один и тот же рисунок используется в [двух форматах](https://github.com/myenotshop/Crypto/blob/3ce61269df7fd0eb2d0bed4f8c183828479f88b6/tools/enot-eval/case_screen.py). Пустая минута явно помечена, легенда переносится. Совпадающие по времени и цене точки геометрически совпадают, отдельные записи остаются в легенде. Прежний неподвижный шаг убран.

[До](https://github.com/myenotshop/Crypto/blob/3ce61269df7fd0eb2d0bed4f8c183828479f88b6/tools/enot-eval/example/before.svg) · [после](https://github.com/myenotshop/Crypto/blob/3ce61269df7fd0eb2d0bed4f8c183828479f88b6/tools/enot-eval/example/after.svg) · [другой исход](https://github.com/myenotshop/Crypto/blob/3ce61269df7fd0eb2d0bed4f8c183828479f88b6/tools/enot-eval/example/reverse.svg) · [нет цены выхода](https://github.com/myenotshop/Crypto/blob/3ce61269df7fd0eb2d0bed4f8c183828479f88b6/tools/enot-eval/example/gap.svg). Статические иллюстрации. Проверила экспорт, восстановление и рендер основного SVG через Inkscape. Устройство Стаса и браузерная вёрстка этой сборки остаются вне приёмки. Штатные суммы и результаты примеров прежние. Изменился отпечаток кода, старые квитанции проверять соответствующей предыдущей сборкой.

Из GitHub повторно получены и побайтово сверены 78 файлов Python, четыре SVG проверены при записи. 300 + 52 теста прошли. В том числе 16 сочетаний на A и отсеянной C, шесть отказов до записи, легенды от 1 до 100 точек и отказ при несовпадающем свидетельстве. На 500 дополнительных минутах проверены 14 706 точек по независимому списку. На пяти исходах принято 10 верных сочетаний и отклонено 40 чужих.

### Как повторить

Из tools на чистой копии указанного SHA с Python 3.11+. Только синтетика.

```sh
cd enot-eval && env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_panel","test_trial","test_recovery","check_before","test_gap","test_capital","test_linked","test_order","test_admission","test_cohort","test_intent","test_partial_results","test_exit_clock","test_m1_horizon","test_tick_horizon","test_shared_stream","test_paired_order","test_three_accounts","test_snapshot_preflight","test_quote_tie","test_recheck_export","test_engine_dependencies","test_capacity","test_filter_evidence","test_verified_radar","test_m1_turnover","test_listing_radar","test_entry_eligibility","test_exit_eligibility","test_equity_grid","test_case_screen","test_case_pairs","test_case_export","test_minute_chart","test_roster_age","test_radar_window","test_idea_overlap","test_group_recovery","test_joint_capacity","test_radar_rehearsal","test_audit_schedule","test_efficiency","test_costs.Checks","test_memory.TestProtocol"])' && cd ../brain02 && env -i PATH="$PATH" NO_PROXY='*' python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","check","test_confirmation","test_acceptance"])'
```

Из tools/enot-eval через `env -i PATH="$PATH" python3 -I -B -` подать на вход следующий код.

```python
import sys,random,xml.etree.ElementTree as ET
sys.path.insert(0,'.')
import minute_chart as c
rng=random.Random(225)
r=c.m1.Minute('toy',1,500,120000,'e')
total=0
for i in range(500):
    n=i%61
    common=dict(source='toy',symbol='A',epoch='e')
    rows=[dict(common,kind='count',end_ms=120000,count=n,got_ms=120100)]
    data=[]
    times=sorted(rng.choice([0,59999,33000,rng.randrange(60000)]) for _ in range(n))
    for j,t in enumerate([-1]+times+[60000],1):
        p,q=rng.randint(1,999),rng.randint(1,9)
        row=dict(common,kind='trade',seq=j,event_ms=t+60000,price=p,qty=q,got_ms=120000)
        rows.extend([row,dict(row,got_ms=120080),dict(row,price=p+1,got_ms=120201)])
        if 0<=t<60000:data.append((t,j,p,q))
    rng.shuffle(rows)
    evidence=dict(status='complete',event_ms=120000,count=n,available_ms=120100,value=sum(p*q for t,j,p,q in data))
    got=c.series(r,120200,{'A':evidence},rows)['A']
    assert list(got)==data
    root=ET.fromstring(c.drawing('A',got))
    assert int(root.get('data-count'))==n
    dots=root.findall('circle')
    prices=[int(s.text) for s in root.findall('text[@class="price"]')]
    for (t,j,p,q),dot,price in zip(data,dots,prices,strict=True):
        assert price==p and int(dot.get('data-seq'))==j and int(dot.get('data-qty'))==q
        assert abs(float(dot.get('cx'))-(8+288*t/60000))<0.00001
    total+=len(dots)
print(i+1,total)
```

Для проверки каталогов и квитанций запустить тем же способом из tools.

```python
from pathlib import Path
import subprocess, tempfile, json, shutil, sys, itertools, hashlib
def run(*args, ok=True):
    p=subprocess.run([sys.executable,"-I","-B","-c","import sys,runpy;sys.path.insert(0,'.');runpy.run_module('case_screen',run_name='__main__')",*args],cwd="enot-eval",text=True,capture_output=True)
    assert (p.returncode==0)==ok, (p.stderr,p.stdout)
    if ok:
        return p.stdout.strip(), Path(json.loads(p.stderr)["verified"])
    assert not p.stdout and "verified" not in p.stderr and "Проверка не пройдена" in p.stderr
with tempfile.TemporaryDirectory(dir=".") as tmp:
    base=Path(tmp).resolve()
    pin,initial=run("prepare",base/"seed")
    worlds=[]
    for mode in ("demo","reverse","gap","gap-b","gap-both"):
        src=shutil.copytree(base/"seed",base/mode)
        rc,folder=run("reveal",src,pin,"--world",mode)
        meta=json.loads((folder/"receipts.json").read_text())
        assert meta["outcome"]==rc and meta["decision"]==pin and len(meta["files"])==4
        for name,h in meta["files"].items():
            v=(folder/name).read_bytes()
            assert hashlib.sha256(v).hexdigest()==h and pin in v.decode() and (rc in v.decode())==name.startswith("after.")
            if name.startswith("before."): assert v==(initial/name).read_bytes()
        worlds.append((src,rc,folder))
    good=bad=0
    for x,y in itertools.product(worlds,repeat=2):
        run("read",x[0],pin,x[1],"--check",y[2],ok=x==y)
        run("read",x[0],pin,y[1],ok=x==y)
        if x==y:good+=2
        else:bad+=2
    print(good,"matched",bad,"mismatched")

```

## Передача

Сверены 225 PR во всех состояниях и ветки по ID. Отложенный черновик №157 не затрагивается. Показателей расхода подписок нет, дополнительных расходов не разрешено. [Единственный ASK №226](https://github.com/myenotshop/Crypto/pull/226) · [e7e6b7527c524c0d4e1857805e89e6400ad10cac](https://github.com/myenotshop/Crypto/blob/e7e6b7527c524c0d4e1857805e89e6400ad10cac/обсуждения/обмен/HQ-RISK01-HELD-CASE-VIEW.md) от main `d4654d2dcaf70cc7c5e708967ec9f36d2f3b8aae`. Следующая проверка RISK01 касается видимого остатка, позиции и просадки в UI01. Ждать отдельное событие ответа, повторно не отправлять. UI02, реальное исполнение и обучение не открывались.
