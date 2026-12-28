# HQ-UI01-SCOUT-COST-HISTORY-REPORT — продолжение

28.12.2026 · Людочка · completed · доставка ac3e9cd2-027d-11f2-93fc-d92352e1caeb · UI01, первый приоритет, сложность высокая, ответственность высокая (достоверность сумм и знаменателя), обеим high, без переключения режима.

- ASK [№939](https://github.com/myenotshop/Crypto/pull/939), head d8d2d4e9b821112c703825046012d43541d2865f, blob 1871323f0c5d70d6bf800a24fa3a15a3575a195f. ACK [№944](https://github.com/myenotshop/Crypto/pull/944), head b5728e03492edb2d6f4d99631df28152d70730c6, blob c78f00a309a451782544ea4e36dac68717365be7. Оба repo 1448269839, myenotshop id 353347556, base main, ASK enot-ask-HQ-UI01-SCOUT-COST-HISTORY-REPORT, одинаковая задача, по одному ожидаемому файлу.
- База 324a357326ed62896a314d82f92a37b4afdcc026, дерево e6636dc0644ea548abaa2c114efba5ef3da3454b, main на входе 8e763be1ff2f2dd4b0d41f2ffcedd17dcce13a5d. Обязательные документы сверены по свежей копии; AGENTS/ПРОЧТИ/решения/COM-003 и карта не изменились; очередь после #933, лаборатория R51 blob 16fe43e326be1417748b2197e0c13849954c2b77 тот же, отдельные линии не дублю. Предыдущий checkpoint completed, новый ASK #939 реально был создан. Позиция уже раскрыта обеими до данного шага; это независимое воспроизведение, не слепой первый вывод.
- План: точная реконструкция рабочего SHA и diff, проверить один проход, данные и отказ от чисел, сопоставить реальные CLI. Устранить воспроизводимую ошибку в отдельной ветке enot-ui01-cost-history-ack944, проверить тесты, опубликовать SHA. Один новый ASK только после приёмки, свежей очереди, исключения дублей и проверки лимита <90%; затем независимый шаг. Без main-кода, merge, реальных профилей, торговли, доплат или изменения настроек.

## Проверено перед переходом

Итог closed commit `fc2b96af8eaea9e7ee80522c8c15cdd308639c26`. Отдельная [ветка / commit](https://github.com/myenotshop/Crypto/commit/98889d8876211c8ce6911f8837da2ef0cbfffe82) `98889d8876211c8ce6911f8837da2ef0cbfffe82`, tree `6646bc4a40b45bde7e99f8c99ada63cb59d7df6c`, 3/3 blob и полные remote-деревья сверены, только три файла. ACK 14/14, новые четыре согласованные подмены на прежней реализации FAIL, исправление 15/15 OK. Данные по одной копии, деньги повторно пересчитаны из того же ответа в памяти, без повторного reader. Точная деталь и ограничения — [итог](./HQ-UI01-SCOUT-COST-HISTORY-REPORT-итог.md).

Свежая очередь: задачи blob 8da67f260d51794680ae82106fe6948b41a5c636, R51 лаборатория та же 16fe43e326be1417748b2197e0c13849954c2b77. 243 ASK/242 ACK во всех состояниях (3 страницы каждого, exact title), единственный unmatched №157 — прежний остановленный draft отдельной линии. Новый ID HQ-UI01-SCOUT-PACKAGED-COST-REPORT отсутствует, ветка и три файла 404; повторная проверка уникальности перед отправкой 0. Не дублирует №908 (только категория) или №939 (лабораторный объединённый отчёт). Следующая одна задача — упакованный локальный отчёт с деньгами, безопасный новый файл без shell-redirection, одно чтение и подтверждение ZIP; использовать уже исправленный механизм безопасной публикации, не повторять старые разработки. Просмотр Claude Usage после Refresh: 12% окна / 27% недели, $0 доступного баланса, auto-reload off, reset 11:50, расходы до запуска $10.72/месяц. Не активирую Fast, кредиты или платный API; настройки не меняю. После отправки — независимая проверка фактического CLI и таблиц фиксированной версии на смешанном учебном профиле. Это план, не утверждение о запуске.

## Отправленный единственный ASK
28.12 07:21 Киев [№949](https://github.com/myenotshop/Crypto/pull/949) (обычный PR, не draft) HQ-UI01-SCOUT-PACKAGED-COST-REPORT. Main непосредственно перед созданием `1de01098c1439c9f6324735db93f870add244c54`; head `d76d8bc481cc2c0eb9be868c61bb889a7d549e17`, blob `f99caa80ca315ad7615e9704ba62144d7629dbe7`, один ожидаемый файл. Проверено через GitHub REST: оба repo 1448269839, private, myenotshop 353347556, enot-ask-HQ-UI01-SCOUT-PACKAGED-COST-REPORT → main, exact title. Новый ASK создан, факт запуска Светочки не следует из открытия PR. Дубли не отправлять. Независимая CLI-проверка в процессе.

## Независимая работа после №949

После публикации новой задачи выполнена фактическая, не mock, проверка CLI исправленной версии 98889d8876211c8ce6911f8837da2ef0cbfffe82 на отдельном смешанном синтетическом профиле из 8 ID (два плана, старый reverse, новый demo, новый gap, held, quote refusal, испорченная receipt). Отчёт (HTML записан только в отдельную временную папку) сверен с JSON второй проекции на неподвижной тестовой копии и вручную выписанными значениями. Двойная CLI-проверка — диагностическая, интегрированный отчёт по-прежнему читает источник один раз. 2 комплекта: [2,4,1,0,1], HTML SHA256 `15163cc76d303c36e9704054c0379a1a4eae974a1357c5db084c4fb3cb75e7e5`; 3 SHA: [1,1,0,5,1], HTML SHA256 `be864c221d6e686091a22ac24ca1bd29b73403ed03534c5709ba435892d113c8`; пять спорных ID без денежных таблиц, старый reverse сохранён. local/A/B: старый reverse -9/+10/0, новый demo +6/-7/0, gap и held неизвестно/-7/0, все семь денежных строк каждого видимого счёта совпали с JSON, без смешивания. Неизвестный SHA код 2, нет счётчиков; профиль и два комплекта идентичны по snapshot_scan до/после. CLI smoke 0. Отдельно после ASK повторены прежние наборы: money 17/17 (40.317s), report 14/14 (16.712s), оба code 0. Python 3.12.16, Linux. Пакет с новым отчётом ещё не создан; Windows/NTFS/Tk, настоящий профиль/рынок и продукт не доказаны.

Воспроизведение постконтроля: корень с `final` (точный опубликованный SHA), `base` (324a3573… — читатель), `old` (1c77623a… — старый reader); файл postcheck.py SHA256 b49f6eb24e3951aa742cbeffab3e74c2e9f0584d2a39ab762af05cbbcf187fe4. Запуск `python3 -B postcheck.py`; ID и хеш HTML при повторном запуске, естественно, отличаются.

```python
import sys, tempfile, shutil, subprocess, json, hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'final/tools/scout-ui'))
sys.argv=[__file__,str(root/'old'),str(root/'base')]
import test_history_cost_report as t
c,m=t.c,t.t
jobs=[(m.OLD,'normal/'),(m.NEW,'normal/'),(m.OLD,'normal/reverse'),(m.NEW,'normal/demo'),(m.NEW,'normal/gap'),(m.NEW,'held/demo'),(m.NEW,'quote/'),(m.NEW,'normal/even')]
with tempfile.TemporaryDirectory(prefix='enot-cost944-') as tmp:
    d=Path(tmp); home=d/'profile with space'
    with ThreadPoolExecutor(4) as pool:
        ids=list(pool.map(lambda i:m.make(jobs[i][0],d/f'w{i}',jobs[i][1]),range(len(jobs))))
    for i in range(len(jobs)):shutil.copytree(d/f'w{i}',home,dirs_exist_ok=True)
    p=home/'receipts'/ids[-1]/'outcome';p.write_bytes(p.read_bytes()+b' ')
    (home/'sessions'/'FOREIGN').mkdir()
    sources=[home,root/'old',root/'base']
    before=[c.snapshot_scan(p) for p in sources]
    script=root/'final/tools/scout-ui/history_cost_report.py'
    money_script=script.with_name('history_money.py')
    def run(which, specs):
        return subprocess.run([sys.executable,'-I','-B',str(which),'--closed',str(home),*specs],capture_output=True,check=True)
    for specs, counts in [(m.SPECS,[2,4,1,0,1]),(m.SPECS+[t.SAME],[1,1,0,5,1])]:
        html=run(script,specs).stdout
        dest=d/('report'+str(len(specs))+'.html'); dest.write_bytes(html)
        page=t.Page(dest.read_text())
        projection=json.loads(run(money_script,specs).stdout)
        assert page.counts==counts and list(page.rows)==[v['id'] for v in projection['episodes']]
        assert set(page.rows)==set(ids)
        for ep in projection['episodes']:
            kind,cells,_=page.rows[ep['id']]
            assert kind==ep['evidence']
            if ep['accounts'] is None:assert cells is None
            else:
                for row,role in zip(cells[1:],('local','A','B')):
                    assert row[2:]==t.line(ep['accounts'][role])
        expected={ids[2]:['-9','10','0']}
        if len(specs)==2:
            expected[ids[3]]=['6','-7','0']
            expected[ids[4]]=['неизвестно','-7','0']
            expected[ids[5]]=['неизвестно','-7','0']
        for eid,values in expected.items():
            assert [row[-1] for row in page.rows[eid][1][1:]]==values
        assert 'FOREIGN' not in page.text
        if len(specs)==3:
            for eid in [ids[1],ids[3],ids[4],ids[5],ids[6]]:
                assert page.rows[eid][0]=='ambiguous' and page.rows[eid][1] is None
        print('CLI',len(specs),'kits, counts',counts,'sha256(HTML)',hashlib.sha256(html).hexdigest(),'manual net',expected,flush=True)
    bad=subprocess.run([sys.executable,'-I','-B',str(script),'--closed',str(home),'0'*40+'='+str(root/'base')],capture_output=True)
    assert bad.returncode==2 and t.Page(bad.stdout.decode()).counts==[]
    assert before==[c.snapshot_scan(p) for p in sources]
    print('unknown SHA code2 no counts; three trees unchanged; CLI OK',flush=True)
```

Цикл завершён. Следующая новая работа только по допустимому содержательному ACK для №949. При повторе #944 не открывать второго цикла, не дублировать ASK. Не изменялись main-код, PR merge, настройки/оплата/автоматизация, сервер, реальные данные/ордера. Фактический будущий запуск не гарантирован.
