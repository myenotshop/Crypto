# HQ-UI01-SCOUT-CATALOG-REPORT-ONE-PASS — продолжение

28.12.2026 · Людочка · in_progress (единственный цикл, доставка 89c1af4a-026a-11f2-8902-ebde8a867f30).

- ASK [№898](https://github.com/myenotshop/Crypto/pull/898), head `1d8ca1e235ce5d0a0614940d2fd5312c3f1b9e14`.
- ACK [№904](https://github.com/myenotshop/Crypto/pull/904), head `5a81ec855551b6a13f88069fc114e0f09af01e77`, blob `abbf9b3fa6ed4768c607858b76023ddb193ddd5b`.
- Проверенная база кода `d1103cbe463663295e3920d75b2633d47176674e`, дерево `9e48218325dbb890ec880c43150a89eb5ff84e6f`; main на входе `ebdc9921368e85eb268e2009db004b8c2961488b`.
- План: реконструкция и хеши файлов ответа, независимый прогон в изоляции, проверка пути исполнения проверенных байтов и отказов, устранение воспроизводимого дефекта отдельной веткой `enot-ui01-one-pass-report-ack904`. Проверка очереди и лимита до единственного нового ASK. Зафиксировать результат, код, тесты, точный SHA и продолжение. Без изменения main-кода, торговли, доплат или параллельных задач.

## Выполнено до отправки

- Итог [closed](./HQ-UI01-SCOUT-CATALOG-REPORT-ONE-PASS-итог.md), коммит main `d75df169ed05fcdf4bce4887556a294b6cab8322`. На exact ACK 8/8 page, 14/14 report, 21/21 compare, 5/5 catalog, 41/41 unit, 15/15 мутаций обнаружены и 7 контрольных прогонов без дефектов прошли. Первые 11 ложных срабатываний теста gate устранены разделением папок тестируемого кода и trusted NEW_KIT, не подменой assertions. Повтор контрпримеров и ограничений см. итог.
- [Код 2c5257c2cb4c99fab8764f5808a713819603a6db](https://github.com/myenotshop/Crypto/commit/2c5257c2cb4c99fab8764f5808a713819603a6db), дерево `23cda5a149f0cdbda8036d39c7ea07299854d674`; 5/5 Git blob подтверждены. Временная согласованная замена двух программ с манифестом ранее исполняла marker и показывала обычную сводку; теперь дочерние trusted pins дают отказ до исполнения. Финальные 9/9 page, 14/14 report, 41/41 unit. Не sandbox для враждебной среды, старые SHA для reader сохранены; новый launcher нужен в ZIP.
- Проверены все состояния 240 ASK / 239 ACK (по 3 страницы без усечения), единственный без ACK — отдельный приостановленный draft №157, не запускается. ID HQ-UI01-SCOUT-PACKAGED-LOCAL-HISTORY-PAGE: 0 одноименных PR, ветка и файл 404. Квота обновлена в Claude Usage: 81% пятиточасового окна, 23% недели, $0 кредитов, auto-reload off; настройки не менялись, доплат не требуется. Один новый конкретный результат: интегрировать локальную HTML-страницу в проверяемый распакованный учебный комплект (с явным безопасным выводом в новый файл, без перенаправления оболочки); не повтор уже проверенного JSON/renderer, не затрагивать UI или 35 reader-модулей.
- Следующий ASK зарезервирован: HQ-UI01-SCOUT-PACKAGED-LOCAL-HISTORY-PAGE. На этом checkpoint цикл ещё in_progress; не создавать другой ASK.

- Новый [ASK №908](https://github.com/myenotshop/Crypto/pull/908) проверен повторно: head `f28f0cac360544cec73779f952afe6d5980d9c73`, ASK blob `5af8722542d4bbde85b610f265bf4d1787f1421d`, base main, обычный PR, 1 файл, repo 1448269839. Новый цикл только по ACK №908; факт запуска Светочки не гарантирован. После ASK — собственный независимый тест совместимости JSON/HTML старого и нового комплекта на точных байтах опубликованного изменения.

## После отправки №908 — независимая проверка точных опубликованных байтов

Обе реальные упаковки старой и новой ветки с семью штатными smoke-этапами каждая (new, reopen, result, failure, loss, restart, catalog), ZIP по 45 файлов, 44 манифестных записи. Не доставлялись как готовый релиз. Два прямых JSON launcher вернули одинаковый byte-for-byte JSON на семи учебных ID; новый HTML adapter принимает обновлённый launcher; старый launcher даёт 2 без цифр; старые 35 модулей остаются допустимым reader через новый launcher. Хеши обоих распакованных комплектов и snapshot_scan профиля до/после совпали. 35 модулей между упаковками побайтно совпали. 4/4 отдельных совместимых сценария. Точные хеши конкретного прогона ниже (временной ID и ZIP метаданные зависят от прогона).

Воспроизведение: сохранить приведённый скрипт как временный postask.py, аргументы: UI_BASE_2c5257c, UI_PREVIOUS_d1103cb, OLD_KIT_1c77623, NEW_KIT_8e65772 (35 доверенных модулей). Отдельные папки, не один и тот же kit и UI script. Только временные профили и учебный HTML, никаких рыночных данных.

~~~~text
"""Real pack smoke + compatibility of published one-pass and prior JSON packages; synthetic."""
import hashlib,json,sys,subprocess,tempfile,zipfile
from pathlib import Path
ui,previous,old,new=map(lambda x:Path(x).resolve(),sys.argv[1:])
sys.path.insert(0,str(ui));sys.argv=['postask',str(old),str(new)]
import test_history_page as t
from manifest_check import verify_manifest, module_paths
from history_catalog import snapshot_scan
t.OnePass.setUpClass()
try:
 with tempfile.TemporaryDirectory() as td:
  td=Path(td); html=td/'example.html';html.write_text('<html><body>synthetic</body></html>',encoding='utf8')
  packs={}
  for tag,src in [('old',previous),('new',ui)]:
   archive=td/f'{tag}.zip';root=td/(tag+' kit')
   subprocess.run([sys.executable,'-B',str(src/'package.py'),str(archive),str(html),'test'],check=True)
   with zipfile.ZipFile(archive) as z:z.extractall(root)
   entries=verify_manifest(root);assert len(entries)==44 and len(module_paths())==35
   packs[tag]=root
   print(tag,'zip',hashlib.sha256(archive.read_bytes()).hexdigest(),len(entries),'manifest',flush=True)
  def hashes(root):return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file()}
  snapshots={key:hashes(p) for key,p in packs.items()}
  assert all(snapshots['old'][p]==snapshots['new'][p] for p in module_paths())
  home=t.OnePass.home;before=snapshot_scan(home)
  specs=[t.r.OLD,f'{t.r.t.NEW}={packs["new"]}'];args=['--closed',str(home),*specs]
  def call(script,*args):return subprocess.run([sys.executable,'-I','-B',str(script),*map(str,args)],capture_output=True)
  prior=call(packs['old']/'catalog_launch.py',*args)
  current=call(packs['new']/'catalog_launch.py',*args)
  assert prior.returncode==current.returncode==0 and prior.stdout==current.stdout
  print('JSON old=new',hashlib.sha256(current.stdout).hexdigest(),json.loads(current.stdout)['accounting']['verification'],flush=True)
  for tag,p in packs.items():
   done=call(ui/'history_page.py','--package',p,*args)
   body=done.stdout.decode('utf8')
   page=t.r.Page(body)
   assert (done.returncode,page.numbers)==((0,[2,1,2,0,2]) if tag=='new' else (2,[])),(tag,done.returncode,done.stderr,page.numbers)
   if tag=='new':
    assert hashlib.sha256(current.stdout).hexdigest() in body and page.text.count('Учебный контур')
   else: assert 'catalog_launch.py' in body
   print(tag,'HTML',done.returncode,page.numbers,hashlib.sha256(done.stdout).hexdigest(),flush=True)
  # New launcher and both historical reader specs with different kit location.
  specs2=[t.r.OLD,f'{t.r.t.NEW}={packs["old"]}']
  done=call(ui/'history_page.py','--package',packs['new'],'--closed',home,*specs2)
  assert done.returncode==0 and t.r.Page(done.stdout.decode()).numbers==[2,1,2,0,2]
  print('old packaged 35 modules as reader via updated launcher OK',flush=True)
  assert before==snapshot_scan(home) and all(hashes(p)==snapshots[k] for k,p in packs.items())
  print('profile and both unpacked kits immutable; 35 module bytes unchanged; 4 compatibility controls passed',flush=True)
finally:t.OnePass.doClassCleanups()

---LOG---
new OK
reopen OK
result OK
failure OK
loss OK
restart OK
catalog OK
OK 45 220082
OK 45 220249
old zip b9a70c67ed7630845d586b36c15fac7dfe6968b802b2f33b708b405ba01c01ba 44 manifest
new OK
reopen OK
result OK
failure OK
loss OK
restart OK
catalog OK
OK 45 220254
new zip 5b17726dd7cc5c5b7e68ca3e88b68ebeecfc7c70da0e44cc20c9c0f7e8ffebaa 44 manifest
JSON old=new 72657fd21e75aae6755457771d5c2734c8fb8d5405dbe5924901956d3b154775 {'plan': 2, 'result': 1, 'refusal': 2, 'ambiguous': 0, 'unconfirmed': 2}
old HTML 2 [] 957d7115016166cf22e370a6cb5b8a2e4165bd7e2561380119f9e66791e7a833
new HTML 0 [2, 1, 2, 0, 2] 28b18acbb063c3d17a61b22d0b3ea0e301db90d3d1a53b8830e3f27ec9c43f5d
old packaged 35 modules as reader via updated launcher OK
profile and both unpacked kits immutable; 35 module bytes unchanged; 4 compatibility controls passed
~~~~

## Статус: completed

Проверенный [ACK №904](https://github.com/myenotshop/Crypto/pull/904), [итог](./HQ-UI01-SCOUT-CATALOG-REPORT-ONE-PASS-итог.md), [собственный SHA 2c5257c2cb4c99fab8764f5808a713819603a6db](https://github.com/myenotshop/Crypto/commit/2c5257c2cb4c99fab8764f5808a713819603a6db), [следующий ASK №908](https://github.com/myenotshop/Crypto/pull/908) head `f28f0cac360544cec73779f952afe6d5980d9c73`, blob `5af8722542d4bbde85b610f265bf4d1787f1421d`. Локальные действия завершены, следующий новый цикл только по его ACK, не дублировать. Нет доказательства самостоятельного запуска Светочки или непрерывной работы. Стоп порог 90% и запрет доплат остаются. Нет готового ZIP с HTML-адаптером, Windows/NTFS/Tk, рынка и реального профиля; задача интеграции именно в №908.
