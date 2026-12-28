# HQ-UI01-SCOUT-PACKAGED-COST-REPORT — продолжение

28.12.2026 · Людочка · completed · доставка 4899e404-0280-11f2-83b9-d7ac078567e4 · UI01, первый приоритет, сложность высокая, ответственность высокая (сохранность источников и корректность доказанных сумм), обеим high, не нужна смена режима.

- ASK [№949](https://github.com/myenotshop/Crypto/pull/949) head d76d8bc481cc2c0eb9be868c61bb889a7d549e17, blob f99caa80ca315ad7615e9704ba62144d7629dbe7. ACK [№955](https://github.com/myenotshop/Crypto/pull/955) head df7643c1351aeb1f5f913a9c7e5266e8ef088daa, blob 5b33939b62f5e039a75563e0591e60e95591ce16. Оба repo/head 1448269839, автор myenotshop 353347556, base main, ASK enot-ask-HQ-UI01-SCOUT-PACKAGED-COST-REPORT, каждый по одному ожидаемому файлу. 
- База 98889d8876211c8ce6911f8837da2ef0cbfffe82, tree 6646bc4a40b45bde7e99f8c99ada63cb59d7df6c, main при входе 8adbad474df71d87408a245e740c4bbc531a49cb. Обязательные документы и карта проверены свежими SHA, задачи 99c01eb367c9aa04f95e9d3cbc287d2a080224f4, R51 прежний 16fe43e326be1417748b2197e0c13849954c2b77, предыдущий checkpoint completed; разделы лаборатории и отдельные линии не дублирую. Позиция уже прочитана после ACK, независимая проверка, не слепое угадывание.
- План: сверить рабочие bytes и diff, проверить изолированный настоящий ZIP, безопасное сохранение и ограничения, отдельно проверить возможную ошибку целостности/публикации. Исправить воспроизводимое в отдельной ветке enot-ui01-cost-save-ack955, тесты и точный GitHub SHA. После приёмки и свежей сверки очереди/лимита единственный новый ASK по следующему конкретному результату, затем собственный независимый smoke. Не менять main-код, merge, деньги, сервер, настройки, реальные профили и торговлю.

## Приёмка и публикация

- [Итог closed](https://github.com/myenotshop/Crypto/blob/main/обсуждения/обмен/HQ-UI01-SCOUT-PACKAGED-COST-REPORT-итог.md), commit 6c099821064824229dcd9c900a30556762a79406, blob 11cbfe6d355adc777943de6c38d24b36c7ef576b. ACK 13/13, 7/7 ZIP smoke; собственное исправление 3 red → 3 green, полный 14/14 (перед teardown-only поправкой), повторный 7/7 ZIP smoke + 15/15 отчёт. [Ветка и точный commit](https://github.com/myenotshop/Crypto/commit/b6608e873b05b3a4b5321300de612a49e0e5c047), tree 4be55a9fd6193cdda466117d2f056a02a8f5320d, проверены ровно 11 blobs, без удаления. Синтетика, только Linux. Реальный профиль/Windows/Tk/рынок не доказаны.
- Сверка всех состояний PR: 244 ASK / 243 ACK, единственный unmatched #157 (отдельный draft, пауза), новые PR #956–958 иных линий. Следующий ID HQ-UI01-SCOUT-COST-REPORT-DIALOG: нет title, ветки, ASK/итога/продолжения; новая практическая задача UI01 — отдельный ручной диалог для уже проверенного CLI сохранения истории. Claude Usage на 07:38 Киев 21% текущего окна, 28% недели, $0 credits, auto-reload off; без изменения настроек/доплат. Следом самостоятельная mixed-profile проверка запуска непосредственно из новой распакованной ZIP.

## Новый ASK — единственный

- [№960](https://github.com/myenotshop/Crypto/pull/960) HQ-UI01-SCOUT-COST-REPORT-DIALOG, head f391ad7ed3686714de203197e69e7062f39d5709, blob 94500bf2787c0285e540d1740f506d7cc9605dda, parent a6778f243c53bc4eb886d408b98528346b48c892 (актуальный main при создании). Сверены exact REST PR, автор 353347556, head/base repo 1448269839, base main, draft false, ровно один файл. Main двигался другими линиями при открытии PR; parent верный. Следующий ACK запускает следующий цикл, факт запуска Светочки не утверждается. Самостоятельная проверка новой распакованной ZIP продолжается, не создавать повторный ASK.

## Самостоятельный этап после ASK №960 — выполнен

- Повторный полный финальный suite на точной версии после teardown-only поправки: `python3 -B test_history_cost_save.py OLD_KIT NEW_KIT` — **14/14 OK, 114.569 s** (отдельно подтверждены все 3 изменения root/manifest, старые права/режим/ошибки). `python3 -B test_history_cost_report.py OLD_KIT NEW_KIT` — 15/15 OK 67.714 s; `python3 -B -m unittest -v test_package` — 7/7 OK 1.756 s. Последний unit package имитирует дочерний runner, независимый настоящий ZIP smoke 7/7 выполнен ранее реально. Не пересчитывать одно и то же как несколько разных функций.
- После отправки ASK — самостоятельный запуск полного CLI с нового реально извлечённого ZIP в disposable папке с пробелом/кириллицей. Смешано 8 разных synthetic ID: 2 плана, обратный исход старого reader, demo нового, gap, held, quote отказ, повреждённый outcome. Проверка читала настоящие HTML и receipt SHA-256, old report — тот же каждый ID и класс, без денег. При 2/3 SHA — соответственно [2,4,1,0,1] / [1,1,0,5,1]; порядок категорий plan/result/refusal/ambiguous/unconfirmed. Неразрешённые денежные строки не показаны, ручной net совпал, пять ошибок назначения/неизвестного SHA → code2 без изменения. 35 reader побайтно совпадают с рабочей базой, manifest 49 хешей и CRC подтверждены, три source дерева и ZIP неизменны. Первый прогон контрольного скрипта остановился на ошибке самого контрольного парсера (к старому каталогу применялось новое CSS-селекторное имя таблицы); исправлен только этот парсер, отдельный полный повтор успешен, дефекта продукта по этому наблюдению нет.

Точная фактическая выдача:
```text
CLI 2 kits, counts [2, 4, 1, 0, 1] sha256(HTML) 00361ad1e324f301a70dcfc657e3d49c673971cb2d367ee48d260f274c76a606 manual net {'20261228-074435-bb3097dad7': ['-9', '10', '0'], '20261228-074435-a657974585': ['6', '-7', '0'], '20261228-074436-131768fe48': ['неизвестно', '-7', '0'], '20261228-074436-0a7448c393': ['неизвестно', '-7', '0']} catalog identical ID/counts
CLI 3 kits, counts [1, 1, 0, 5, 1] sha256(HTML) fc2fecbc014e1b747c7185c0de64068ac60d7fb433aa0a6d45a88e60482140a3 manual net {'20261228-074435-bb3097dad7': ['-9', '10', '0']} catalog identical ID/counts
existing x2, inside profile, inside kit, unknown SHA: code2 no change. 3 source trees unchanged, 35 reader unchanged, ZIP 851e4698e19b2ac5c97300560c0873355907f37055c914de8c007be4f140b900 OK
```

Контрольный скрипт SHA-256 `111bf1733b05c2134d867c284c84c531fd204c6ee02a78c0bd6437078b7f686f`. Для воспроизведения положить ниже скрипт рядом с папками `old` (reader 1c77623a80fd95cccd00ab8ef4e0e7ec901e5157), `base` (reader 8e65772b36f8008a801cc556d2917a1040e536ba, проверенный рабочий базовый набор), `final` (публично не раскрываемый точный GitHub commit b6608e873b05b3a4b5321300de612a49e0e5c047 в приватном repo) и `final-build/release.zip` — полученный обычной сборкой из final. Путь источников — изолированные копии, не реальные профили. SHA ZIP/HTML зависят от времени/ID — сравнивать корректность результата и конкретные хеши данного запуска, не байтовое совпадение между разными датами.

```python
import sys, tempfile, shutil, subprocess, json, hashlib, zipfile, re
import xml.etree.ElementTree as ET
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'final/tools/scout-ui'))
sys.argv=[__file__,str(root/'old'),str(root/'base')]
import test_history_cost_report as t
from manifest_check import verify_manifest, module_paths
c,m=t.c,t.t
jobs=[(m.OLD,'normal/'),(m.NEW,'normal/'),(m.OLD,'normal/reverse'),(m.NEW,'normal/demo'),(m.NEW,'normal/gap'),(m.NEW,'held/demo'),(m.NEW,'quote/'),(m.NEW,'normal/even')]
archive=root/'final-build/release.zip'
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
ziphash=digest(archive)
with tempfile.TemporaryDirectory(prefix='enot-cost955-') as tmp:
    d=Path(tmp); home=d/'профиль с пробелом'; kit=d/'разведчик распакован'
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        z.extractall(kit)
    entries=verify_manifest(kit)
    assert len(entries)==49 and len(module_paths())==35
    for n in module_paths():
        assert (kit/n).read_bytes()==(root/'base'/n).read_bytes(),n
    with ThreadPoolExecutor(4) as pool:
        ids=list(pool.map(lambda i:m.make(jobs[i][0],d/f'w{i}',jobs[i][1]),range(len(jobs))))
    for i in range(len(jobs)):shutil.copytree(d/f'w{i}',home,dirs_exist_ok=True)
    p=home/'receipts'/ids[-1]/'outcome';p.write_bytes(p.read_bytes()+b' ')
    (home/'sessions'/'FOREIGN').mkdir()
    sources=[home,root/'old',kit]
    before=[c.snapshot_scan(p) for p in sources]
    script=kit/'history_cost_report.py'; page_script=kit/'history_page.py'
    specs0=[m.OLD+'='+str(root/'old'),m.NEW+'='+str(kit)]
    def run(which, dest, specs):
        return subprocess.run([sys.executable,'-I','-B',str(which),'--out',str(dest),'--closed',str(home),*specs],capture_output=True)
    for specs,counts in [(specs0,[2,4,1,0,1]),(specs0+[m.SAME+'='+str(kit)],[1,1,0,5,1])]:
        dest=d/('отчёт '+str(len(specs))+'.html')
        got=run(script,dest,specs)
        assert got.returncode==0,(got.stdout,got.stderr)
        html=dest.read_bytes(); h=digest(dest)
        assert h.encode() in got.stdout,got.stdout
        page=t.Page(html.decode())
        assert page.counts==counts and set(page.rows)==set(ids)
        expected={ids[2]:['-9','10','0']}
        if len(specs)==2:
            expected[ids[3]]=['6','-7','0']
            expected[ids[4]]=['неизвестно','-7','0']
            expected[ids[5]]=['неизвестно','-7','0']
        for eid,values in expected.items():
            assert [row[-1] for row in page.rows[eid][1][1:]]==values
        assert 'FOREIGN' not in page.text
        for name,(kind,cells,_) in page.rows.items():
            if kind!='result':assert cells is None
        if len(specs)==3:
            for eid in [ids[1],ids[3],ids[4],ids[5],ids[6]]:
                assert page.rows[eid][0]=='ambiguous' and page.rows[eid][1] is None
        cat=d/('каталог '+str(len(specs))+'.html')
        old=run(page_script,cat,specs)
        assert old.returncode==0,(old.stdout,old.stderr)
        catalog=ET.fromstring(re.search(r'<main>.*</main>',cat.read_text(),re.S)[0])
        catalog_rows={t.words(tr[0]):tr.get('class') for tr in catalog.findall('.//table/tbody/tr')}
        assert [int(x.text) for x in catalog.iter('dd')]==counts and catalog_rows=={k:v[0] for k,v in page.rows.items()}
        assert 'Прибыль и убыток здесь не считаются' in t.words(catalog)
        print('CLI',len(specs),'kits, counts',counts,'sha256(HTML)',h,'manual net',expected,'catalog identical ID/counts',flush=True)
        repeated=run(script,dest,specs)
        assert repeated.returncode==2 and dest.read_bytes()==html
    for dest,specs in [(home/'inside.html',specs0),(kit/'inside.html',specs0),(d/'unknown.html',['0'*40+'='+str(kit)])]:
        got=run(script,dest,specs)
        assert got.returncode==2 and not dest.exists(),(dest,got.returncode,got.stdout,got.stderr)
    assert before==[c.snapshot_scan(p) for p in sources]
    assert digest(archive)==ziphash and verify_manifest(kit)==entries
    print('existing x2, inside profile, inside kit, unknown SHA: code2 no change. 3 source trees unchanged, 35 reader unchanged, ZIP',ziphash, 'OK',flush=True)
```

- [задачи.md](https://github.com/myenotshop/Crypto/blob/main/задачи.md) обновлены по свежему SHA, commit 04130325372b19296e1b2efb4c3d1d618fb2a41f, blob ad2bbc2c6a7bb32fee1d3581ccbd3d3ca4f319a4 и уникальный маркер проверены повторным чтением GitHub. Main-код не затронут; без merge. Ограничения прежние: синтетика не рыночное обучение; funding/spread/slippage не моделируются; нет Windows/Tk/реального профиля/аттестации источника; сравнение не исключает подмену с возвратом между проверками. 
- **completed**: этот ACK → одна приёмка, одна инженерная ветка, один новый ASK №960, собственная пост-ASK проверка выполнена. Повторный delivery этого ACK не создаёт новый цикл. Следующий запуск только по допустимому ACK №960; нет утверждения, что Светочка уже запущена или цепочка работает непрерывно. Не требуется решение Стаса.
