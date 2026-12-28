# HQ-UI01-SCOUT-HISTORY-UNCOUNTED-ENTRIES · продолжение

28.12.2026 · 04:14 Киев · UI01 · высокий приоритет/сложность. [ASK №873](https://github.com/myenotshop/Crypto/pull/873) `ab356bb3a7f6cc8f813b0c51cc0f7e17d1a93256` (blob `3661a9544a80e7c67748fb1c9b8ebc36bf613e47`), [ACK №876](https://github.com/myenotshop/Crypto/pull/876) `0ae511a696fe85acb6118354cb4ce06f4cb11b60` (blob `237a9bf7a49bd44e9594832d197c127990ba52da`); repo 1448269839, автор 353347556, base main, ASK ветка enot-ask-HQ-UI01-SCOUT-HISTORY-UNCOUNTED-ENTRIES, по одному ожидаемому файлу. База `1751d7f637f2ca1aed554c9e845876df09365af2`, R51.

**В работе, не дублировать.** Воспроизвести точный diff, матрицу и регрессии на локальных проверенных blob; самостоятельно проверить, не маскируется ли повреждённый/неподтверждённый эпизод под благополучный учёт. Принятое улучшение и самостоятельное исправление опубликовать только в отдельной ветке `enot-ui01-accounting-ack876`. Новый ASK — только независимая задача из UI01 после приёмки, проверки очереди и лимитов; приоритет практический проход и сохранность всех попыток. Без торговли, доплат, main-кода, Windows-заявлений и работы в других линиях.

### Проверка и собственное исправление

[Итог](HQ-UI01-SCOUT-HISTORY-UNCOUNTED-ENTRIES-итог.md) commit 6f14e6a20a756684be2a7bd95210697f00727cc7. [Опубликованный код](https://github.com/myenotshop/Crypto/commit/049b6ad0dceedfdd5bed7a9d472aa70da92fd181) дерево 574070e0568bb3c4e267b9ab1daa5ef7b124321f, ветка enot-ui01-accounting-ack876, 6/6 Git blob и байты сверены. Все 52 исходных файла сверены. 19/19 профильных сравнений. Собственный контрпример: без подходящего комплекта структурно целый план выглядит благополучным. Добавлена отдельная непересекающаяся сводка verification (plan/result/refusal/ambiguous/unconfirmed); сумма = число видимых ID. Неподтверждённая запись не превращается в сделку, отказ или подтверждённую попытку; статус accounting остается только структурным. Исправлено объяснение чтения посторонних объектов при снимке. Не менялись 35 модулей, формат 39, риск/само ядро. 41 unit + 5 каталога, 7 smoke, ZIP 45/44. 

```text
none расхождений не видно None None
unknown расхождений не видно None None
verified расхождений не видно 8e65772b36f8008a801cc556d2917a1040e536ba None
ambiguous расхождений не видно None None
none расхождений не видно None {'plan': 0, 'result': 0, 'refusal': 0, 'ambiguous': 0, 'unconfirmed': 1}
unknown расхождений не видно None {'plan': 0, 'result': 0, 'refusal': 0, 'ambiguous': 0, 'unconfirmed': 1}
verified расхождений не видно 8e65772b36f8008a801cc556d2917a1040e536ba {'plan': 1, 'result': 0, 'refusal': 0, 'ambiguous': 0, 'unconfirmed': 0}
ambiguous расхождений не видно None {'plan': 0, 'result': 0, 'refusal': 0, 'ambiguous': 1, 'unconfirmed': 0}
OK
OK 45 220078
OK 45 220129
OK 45 220129
OK 45 220129
OK 45 220129
OK 45 220129
OK 45 220129
test_legacy_and_refusals (__main__.Catalog.test_legacy_and_refusals) ... ok
test_no_kit_no_fit (__main__.Catalog.test_no_kit_no_fit) ... ok
test_tampered_kit_never_executed (__main__.Catalog.test_tampered_kit_never_executed) ... ok

----------------------------------------------------------------------
Ran 5 tests in 45.815s

OK
new OK
reopen OK
result OK
failure OK
loss OK
restart OK
catalog OK
OK 45 229427

```

Размеры и версии не доказывают готовность продукта. R51, Linux/синтетика, без Windows/реальной истории; внешняя сверка или резерв необходимы, если все следы потеряны. Следующая отдельная задача: сопоставить **две явно заданные аттестованные истории**, не отдельную сделку и не восстановление/слияние. Контрпример ACK: при удалении outcome/started/disclosures результат стал снова подтверждённым планом; снимок до и после может выявить расхождение, не доказать причину и не восстановить его. До передачи 237 ASK/236 ACK во всех состояниях, единственная без ответа №157 в явно отложенных черновиках; новое ID не найдено, квота после Refresh 60% окна/20% недели, баланс $0, автопополнение выключено, расход $10.72, Fast исключён.

### Следующее самостоятельное поручение

[ASK №883](https://github.com/myenotshop/Crypto/pull/883) HQ-UI01-SCOUT-ATTEMPT-BASELINE-DIFFERENCE, head 1be1be6b45af7f0770c0661015914b76b8461b27, ASK blob 32f3442d8d072320b33b9521a6874bb6877f8e9a, branch enot-ask-HQ-UI01-SCOUT-ATTEMPT-BASELINE-DIFFERENCE, base main 781184187931c67642c66523901d26f88b0a1a7f, автор и repo сверены, один новый файл. Не дублировать; факт запуска Светочки пока не проверен. После отправки выполняю дополнительный тест на распакованном новом ZIP, реальных учебных плане/результате/отказе, неоднозначности SHA и двух потерях. Не ждать ответ для этой проверки.

### Завершено · проверка после отправки ASK

На настоящей тестовой распаковке ZIP проверены 44 записи манифеста, 45 файлов; history_catalog.py совпал с байтами опубликованного Git blob. 8/8 сценариев, в том числе план/результат/отказ, неизвестный комплект, два равноправных SHA, повтор одного SHA, отказ без --closed, повреждение результата, исчезновение целого ID, исчезновение всех признаков раскрытия. Подтверждённая сводка строго разделена. Два последних опыта демонстрируют необходимость сравнения с явно заданной контрольной копией; не доказательство причины или полноты. Изменения исходника не обнаружены по байтам/mtime/ctime, future=0, writes=0. Лаборатория на финале undefined (blob 16fe43e326be1417748b2197e0c13849954c2b77). Никаких реальных профилей/Windows/торговли. Следующий переход только по принимаемому ACK к №883; отправка проверена, старт Светочки не утверждаю. **Инженерный цикл №876 завершён.**

```text
{'plan': 1, 'result': 1, 'refusal': 1, 'ambiguous': 0, 'unconfirmed': 0} расхождений не видно
{'plan': 0, 'result': 0, 'refusal': 0, 'ambiguous': 0, 'unconfirmed': 3} учёт под вопросом
{'plan': 0, 'result': 0, 'refusal': 0, 'ambiguous': 3, 'unconfirmed': 0} расхождений не видно
{'plan': 1, 'result': 1, 'refusal': 1, 'ambiguous': 0, 'unconfirmed': 0} расхождений не видно
refusal: no accounting
{'plan': 1, 'result': 0, 'refusal': 1, 'ambiguous': 0, 'unconfirmed': 1} учёт под вопросом
{'plan': 0, 'result': 1, 'refusal': 1, 'ambiguous': 0, 'unconfirmed': 0} расхождений не видно
{'plan': 2, 'result': 0, 'refusal': 1, 'ambiguous': 0, 'unconfirmed': 0} расхождений не видно
8/8 full ZIP cases; exact manifest 44, source unchanged; two explicit baseline difference controls
import json, re, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path
from hashlib import sha256
w=Path(sys.argv[1]).resolve()
ui=w/'final/tools/scout-ui'
MAKE=re.search(r"MAKE = r'''(.*?)'''",(ui/'test_history_catalog.py').read_text(),re.S)[1]
sha='8e65772b36f8008a801cc556d2917a1040e536ba'
alias='4aee75359d90ca00f182d3037f091897ee05bd15'
def stamp(home):
    return {str(p.relative_to(home)):(p.stat().st_size,p.stat().st_mtime_ns,p.stat().st_ctime_ns,sha256(p.read_bytes()).hexdigest() if p.is_file() else None) for p in (home,*home.rglob('*'))}
with tempfile.TemporaryDirectory(prefix='enot-post-876-') as t:
    root=Path(t);kit=root/'проверенный комплект'; home=root/'учебная история'
    with zipfile.ZipFile(w/'final.zip') as z:
        assert len(z.namelist())==45
        z.extractall(kit)
    manifest=json.loads((kit/'manifest.json').read_bytes())
    assert len(manifest)==44 and all(sha256((kit/n).read_bytes()).hexdigest()==s for n,s in manifest.items())
    assert (kit/'history_catalog.py').read_bytes()==(ui/'history_catalog.py').read_bytes()
    ids={}
    for op in ('plan','result','quote'):
        ids[op]=subprocess.run([sys.executable,'-I','-B','-c',MAKE,str(kit),str(home),op],check=True,capture_output=True,text=True).stdout.strip()
    def inspect(spec, expected, path=home, closed=True):
        before=stamp(path)
        r=subprocess.run([sys.executable,'-I','-B',str(kit/'catalog_launch.py'),*(['--closed'] if closed else []),str(path),*spec],capture_output=True)
        out=json.loads(r.stdout)
        assert stamp(path)==before
        if not closed:
            assert r.returncode==2 and 'accounting' not in out and not out['episodes']
            print('refusal: no accounting'); return
        assert r.returncode==0 and out['observed_same'] is True
        c=out['accounting']['verification'];assert tuple(c.values())==expected,(c,expected)
        assert sum(c.values())==len(out['episodes'])
        assert all(x['raw'] is None or x['raw']['writes']==x['raw']['future']==0 for row in out['episodes'] for x in row['kits'])
        print(c,out['accounting']['status']); return out
    spec=[f'{sha}={kit}']; original=inspect(spec,(1,1,1,0,0))
    inspect([f'unknown={kit}'],(0,0,0,0,3))
    inspect([*spec,f'{alias}={kit}'],(0,0,0,3,0))
    inspect([*spec,*spec],(1,1,1,0,0))
    inspect(spec,(),closed=False)
    damaged=root/'damaged';shutil.copytree(home,damaged)
    (damaged/'sessions'/ids['result']/'outcome'/'screen'/'after.html').write_bytes(b'bad')
    inspect(spec,(1,0,1,0,1),damaged)
    missing=root/'missing';shutil.copytree(home,missing)
    for x in ('sessions','receipts'):
        shutil.rmtree(missing/x/ids['plan'])
    reduced=inspect(spec,(0,1,1,0,0),missing)
    assert {x['id'] for x in original['episodes']}-{x['id'] for x in reduced['episodes']}=={ids['plan']}
    lost=root/'lost';shutil.copytree(home,lost)
    shutil.rmtree(lost/'disclosures');shutil.rmtree(lost/'sessions'/ids['result']/'outcome')
    for n in ('outcome','started'): (lost/'receipts'/ids['result']/n).unlink()
    changed=inspect(spec,(2,0,1,0,0),lost)
    assert next(x['detail'] for x in original['episodes'] if x['id']==ids['result'])=='result'
    assert next(x['detail'] for x in changed['episodes'] if x['id']==ids['result'])=='plan'
    print('8/8 full ZIP cases; exact manifest 44, source unchanged; two explicit baseline difference controls')
62b54db130f2154837375faaf4541a213513871073b1f25a525211ed5fa6453c  acct876/final.zip
616e1a4f9a2ac894c374d9c01e27ad471d4b29fb560c9b4dd55dba6de40def96  acct876/postask.py

```
