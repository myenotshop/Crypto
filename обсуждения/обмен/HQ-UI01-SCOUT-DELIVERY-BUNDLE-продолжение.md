# HQ-UI01-SCOUT-DELIVERY-BUNDLE — продолжение

28.12.2026 · Людочка · completed · delivery a5911652-0288-11f2-95a7-cde126bc4ca5 · UI01, первый приоритет, сложность высокая, ответственность высокая (сохранность и полнота переносимого набора); обеим high без смены режима.

- [ASK №981](https://github.com/myenotshop/Crypto/pull/981) head 8badcda6ad30e07cfe502098f49d9b0d3088426c, blob 8193619a3d915a4e7d2e97f56339795b28187a29; [ACK №986](https://github.com/myenotshop/Crypto/pull/986) head 956b209b508547718faac1a1ad96811a992f1921, blob a42d533b7540c00315f7b7814cb93d7a830b45b6. Обе myenotshop 353347556, repo/head/base 1448269839, base main, ASK enot-ask-HQ-UI01-SCOUT-DELIVERY-BUNDLE, по одному ожидаемому файлу. База 297e30855f80cdd409f70c34210c0985894f3347/tree 46c1e4ee523d2d332b811e261f18dcae9f1afc82, main на входе b561e4603de163458f808e96a94228cbde0f2029. Прежняя точка completed, задачи 970ea3d4d5b9bc0c4bb2ca813805dda998306976, лаборатория R51 16fe43e326be1417748b2197e0c13849954c2b77 без новых материалов. Позиция Светочки уже известна; независимая проверка результата, не слепой тест. Отдельные линии не дублировать.
- План: проверить Git blob, точный diff/дерево, статически изучить код, воспроизвести тесты и реальный набор из известных локальных архивов. Найти воспроизводимые нарушения границ/достоверности, при необходимости исправить в отдельной ветке enot-ui01-bundle-ack986, сверить SHA, принять/отклонить по результатам. Затем актуальная очередь, лимиты, один новый конкретный ASK только при наличии независимой задачи; реальная собственная пост-ASK проверка отдельно. Синтетика, без торговли/рыночного обучения, main-кода, merge, серверов, прав, денег/платных API.

## Приёмка и следующий единственный результат

[Итог](./HQ-UI01-SCOUT-DELIVERY-BUNDLE-итог.md) создан в 57444d9d62f5563611af0fb0a32ac8efc7e1581e, blob dffd2d8c0734cfa6f7df9f8371060eddce48e2ca. Собственный проверенный SHA [b26a0f4741a293565efda856cc67fe1f9f71d157](https://github.com/myenotshop/Crypto/commit/b26a0f4741a293565efda856cc67fe1f9f71d157), 23/23 исходных и 24/24 после исправления (10 красных → зелёных контрпримеров). Реально собраны две идентичные копии набора OLD+NEW и отдельный вариант OLD+SAME. 247 ASK/246 ACK во всех состояниях, без ответа только №157 (draft, документированная пауза). #473 был восстановлением структуры профиля после переноса, не подготовкой пользовательского синтетического задания. Новый уникальный ID HQ-UI01-SCOUT-TRAINING-PROFILE отсутствует в PR, ветке и файлах main. Смысл для первого прохода: у Стаса пока нет готовой учебной истории для теста отчёта из единого OFFLINE набора без использования рабочей Enot-M1-v01; передать один отдельный генератор явно синтетического закрытого образца с ручным oracle. Самостоятельная часть после отправки — фактический эксперимент на распакованных внешних двух наборах, ручная сверка денег и неоднозначности, не реализация генератора. Usage после Refresh: 49% окна, 32% недели, $0 credits, Auto-reload off; настройки не менялись. Только один обычный PR от свежего main. Не обещать запуск Светочки.

- В 08:41 по Киеву создан [ASK №990](https://github.com/myenotshop/Crypto/pull/990), head 5df403d7960a79ad1d6e305aa31d2587b6afb77d, blob 4d4d1f7688dd21eb779e36fbcf1c226aa2e98945, parent 7c1949ada8e41e2fad15d77f3d52b8c16b0dd812; обычный PR, автор/оба repo, main, ветка и единственный новый файл сверены. Отправка не доказывает запуск Светочки. Продолжаю только независимый post-ASK эксперимент. Повторное событие не создаёт другого ASK.

## Собственный эксперимент после ASK и завершение цикла · 08:44 Киев

Работала на Python 3.12.16, точный опубликованный SHA b26a0f4741a293565efda856cc67fe1f9f71d157, лаборатория на итоговом срезе R51 без изменений (16fe43e326be1417748b2197e0c13849954c2b77). Основной архив с #976 `aa057e57cab05d1c5fcd71d8c225a569ab34f64291ced1e810484b7bb673889b`, проверенный той же цепочкой, и reader OLD/NEW/SAME из #976. Два OLD+NEW ZIP получены с одинаковыми входами (SHA и cmp совпали), один OLD+SAME. Для воспроизведения: в inputs/main.zip, OLD.zip, NEW.zip, SAME.zip поместить точные архивы, выбрать внешний outputs, вызвать `python3 -I -B final/tools/scout-ui/bundle_kit.py --main inputs/main.zip SHA256 --reader OLD_SHA inputs/OLD.zip SHA256 --reader NEW_SHA inputs/NEW.zip SHA256 --out outputs/a.zip`, повторить для b.zip, сменить NEW на SAME для twin.zip. Все SHA в [итоге](./HQ-UI01-SCOUT-DELIVERY-BUNDLE-итог.md), а основной ZIP собирать с BASE 297e30855f80cdd409f70c34210c0985894f3347, не с SHA инструмента: в манифесте намеренно указывается версия основных файлов. Номер сборки текста сам по себе не доказывает происхождение.

После отправки #990 реально распакованы обе внешние сборки в разные новые папки, проверены 5 вложений, 2 основных ZIP по 52 файла/51 манифест, 4 папки reader по 37 файлов/35 закреплённых bytes, SHA вложений сверены с исходными. Через штатные fixture из распакованных reader собраны 8 временных синтетических попыток, испорчена одна квитанция и добавлена посторонняя папка. Не делала новый генератор Светочки. Три вызова исполняемого CLI из вложенных основных ZIP дали все 8 ID; денежные ячейки NEW и отдельно SAME равны, оба twin одновременно делают 5 строк неоднозначными без денег. Сверены ручные чистые итоги, сохранены предыдущие HTML. 11 деревьев по составу/байтам/mode/mtime неизменны, ровно 3 HTML. Дополнительно повторены регрессии reader 20/20, cost_save 14/14, dialog 16 успешно + 2 оконных пропущены, package 7/7. Для package первый прямой запуск файла не выполнял тестов (нет unittest.main), затем действительно запущен `python3 -B -m unittest -v test_package`, засчитан только он. Итого собственная финальная проверка в пяти наборах: **81 успешный тест, 2 пропуска**, плюс реальный отдельный эксперимент; исходные 23/23 не суммируются с финальным 24. Windows/Tk/Python 3.10/3.13 здесь не проверены, архивы не доставлены на ПК и не установлены. Не рыночное обучение/реальная торговля. Не подписанный релиз, не атомарная защита от конкурентной подмены.

```text
actual nested bundle CLI new counts [2, 4, 1, 0, 1] HTML SHA256 0afdf346bceb92eb84637a7dc1c7e62d25886d34b9f9f4ce092612122d0b5161 IDs 8
actual nested bundle CLI twin counts [2, 4, 1, 0, 1] HTML SHA256 7702951743fd353298839f9cc562eb6e58722ba6194d126ae4f17e225e8fa2e3 IDs 8
actual nested bundle CLI three counts [1, 1, 0, 5, 1] HTML SHA256 0ffe354818a390a62b5774ae22a1b25d9d67b7f09c24a5bcdcad46206000f6ad IDs 8
manual net [['-9', '10', '0'], ['6', '-7', '0'], ['неизвестно', '-7', '0'], ['неизвестно', '-7', '0']]
11 trees unchanged; both outer ZIPs validated, 4 nested reader folders verified; 3 reports, no money for ambiguous rows; no real market or display
===bundle986/green.log
Ran 24 tests in 42.755s
OK
===bundle986/reg-reader.log
Ran 20 tests in 17.964s
OK
===bundle986/reg-cost-save.log
Ran 14 tests in 103.716s
OK
===bundle986/reg-dialog.log
test_clicks (__main__.RealWindow.test_clicks) ... skipped 'no Tk or display'
test_refusal_is_shown (__main__.RealWindow.test_refusal_is_shown) ... skipped 'no Tk or display'
Ran 18 tests in 16.302s
OK (skipped=2)
===bundle986/reg-package-real.log
Ran 7 tests in 1.630s
OK
```

### Воспроизведение независимого эксперимента

`postcheck.py` SHA256 08b462d89e1abaa0201adb865c2ded168596ca3ad70c34b39462fce1d29063b0. Соседние base (297e30855f80cdd409f70c34210c0985894f3347), old (35 reader файлов OLD), final (точный новый SHA), inputs и outputs выше. Запуск `python3 -B postcheck.py`. Хеши HTML конкретного опыта, при повторе пути/ID могут отличаться.

```python
import sys,tempfile,shutil,zipfile,hashlib,json,subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'final/tools/scout-ui'))
sys.argv=[__file__,str(root/'old'),str(root/'base')]
import test_history_cost_report as k
from manifest_check import verify_manifest,module_paths
t=k.t
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def state(p):
 return {x.relative_to(p).as_posix():(x.lstat().st_mode,x.lstat().st_mtime_ns,sha(x) if x.is_file() else None) for x in [p,*p.rglob('*')]}
def unpack(src,dest,count):
 with zipfile.ZipFile(src) as z:
  assert len(z.namelist())==len(set(z.namelist()))==count and z.testzip() is None
  assert all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in z.namelist())
  z.extractall(dest)
hashes={t.OLD:'42937d2b38d793cf143c99b49f4b91622e207e13ec73b592d27a570eec3744eb',t.NEW:'0be3239f215eea4fcacdd53a5fc5219402a2553ce367a1acfcdce0a11d04c284',t.SAME:'4e6be757562d966be4e9759b0f2273204429b36bcf6fdaa75df6b2def667c928'}
mainhash='aa057e57cab05d1c5fcd71d8c225a569ab34f64291ced1e810484b7bb673889b'
outerhash={'a':'218d2da0f97bf7e1a9afc787206a1ec48cfeea2955767c8d3dd3378034152504','twin':'1f9e6e45af4c6c132209e8c7ca9598dcafdbf90b16710799f789afc48bdb256d'}
jobs=[(t.OLD,'normal/'),(t.NEW,'normal/'),(t.OLD,'normal/reverse'),(t.NEW,'normal/demo'),(t.NEW,'normal/gap'),(t.NEW,'held/demo'),(t.NEW,'quote/'),(t.NEW,'normal/even')]
with tempfile.TemporaryDirectory(prefix='enot-bundle986-') as tmp:
 d=Path(tmp);profile=d/'закрытый учебный профиль';external=d/'отчёты';external.mkdir()
 assert (root/'outputs/a.zip').read_bytes()==(root/'outputs/b.zip').read_bytes()
 unpacked={}
 for label,builds in [('a',(t.OLD,t.NEW)),('twin',(t.OLD,t.SAME))]:
  outer=d/('набор '+label);src=root/f'outputs/{label}.zip'
  assert sha(src)==outerhash[label];unpack(src,outer,5)
  info=json.loads((outer/'BUNDLE.json').read_text())
  assert info['base']=='297e30855f80cdd409f70c34210c0985894f3347'
  assert sha(outer/info['guide']['file'])==info['guide']['sha256']
  assert info['main']['sha256']==sha(outer/info['main']['file'])==mainhash
  primary=d/('основной '+label);unpack(outer/info['main']['file'],primary,52)
  manifest=verify_manifest(primary);assert len(manifest)==51 and len(module_paths())==35
  for n in module_paths():assert (primary/n).read_bytes()==(root/'base'/n).read_bytes()
  assert [x['reader'] for x in info['readers']]==list(builds)
  readers={}
  for row in info['readers']:
   build=row['reader'];z=outer/row['file'];assert sha(z)==row['sha256']==hashes[build]
   kit=readers[build]=d/(label+' читатель '+build);unpack(z,kit,37)
   ri=json.loads((kit/'READER-KIT.json').read_text());assert ri['reader']==build and ri['same_bytes']==row['same_bytes']
   assert set(ri['files'])==set(module_paths())
   for n in module_paths():assert sha(kit/n)==ri['files'][n] and (kit/n).read_bytes()==(root/('old' if build==t.OLD else 'base')/n).read_bytes()
  unpacked[label]=(outer,primary,manifest,readers)
 # Reuse established synthetic smoke only; not developing a new sample-profile tool.
 t.KITS={build:str(unpacked['a'][3][build]) for build in (t.OLD,t.NEW)}
 with ThreadPoolExecutor(4) as pool:
  names=list(pool.map(lambda i:t.make(jobs[i][0],d/f'w{i}',jobs[i][1]),range(len(jobs))))
 for i in range(len(jobs)):shutil.copytree(d/f'w{i}',profile,dirs_exist_ok=True)
 bad=profile/'receipts'/names[-1]/'outcome';bad.write_bytes(bad.read_bytes()+b' ')
 (profile/'sessions'/'FOREIGN').mkdir()
 sources=[profile,root/'inputs',root/'outputs',*[p for outer,primary,_,rs in unpacked.values() for p in (outer,primary,*rs.values())]]
 before=[state(p) for p in sources]
 expected={names[2]:['-9','10','0'],names[3]:['6','-7','0'],names[4]:['неизвестно','-7','0'],names[5]:['неизвестно','-7','0']}
 _,pa,_,ra=unpacked['a'];_,pb,_,rb=unpacked['twin']
 results={}
 for label,primary,readers,counts in [('new',pa,ra,[2,4,1,0,1]),('twin',pb,rb,[2,4,1,0,1]),('three',pa,{**ra,t.SAME:rb[t.SAME]},[1,1,0,5,1])]:
  out=external/(label+'.html')
  cmd=[sys.executable,'-I','-B',str(primary/'history_cost_report.py'),'--out',str(out),'--closed',str(profile),*[f'{b}={p}' for b,p in readers.items()]]
  run=subprocess.run(cmd,cwd=primary,capture_output=True)
  assert run.returncode==0 and run.stderr==b'',(run.returncode,run.stderr)
  digest=sha(out);assert digest in run.stdout.decode()
  report=k.Page(out.read_text());assert report.counts==counts and set(report.rows)==set(names)
  assert 'FOREIGN' not in report.text and all(m is None for kind,m,_ in report.rows.values() if kind!='result')
  for eid,want in (expected if len(readers)==2 else {names[2]:expected[names[2]]}).items():
   assert [row[-1] for row in report.rows[eid][1][1:]]==want
  if label=='three':
   for eid in [names[1],names[3],names[4],names[5],names[6]]:assert report.rows[eid][0]=='ambiguous' and report.rows[eid][1] is None
  results[label]=(digest,{eid:(kind,money) for eid,(kind,money,_) in report.rows.items()})
  print('actual nested bundle CLI',label,'counts',counts,'HTML SHA256',digest,'IDs',len(report.rows),flush=True)
 assert results['new'][1]==results['twin'][1]
 for label,(h,_) in results.items(): assert sha(external/(label+'.html'))==h
 assert [state(p) for p in sources]==before
 for _,primary,manifest,_ in unpacked.values():assert verify_manifest(primary)==manifest
 assert sorted(x.name for x in external.iterdir())==['new.html','three.html','twin.html']
 print('manual net',list(expected.values()),flush=True)
 print(len(sources),'trees unchanged; both outer ZIPs validated, 4 nested reader folders verified; 3 reports, no money for ambiguous rows; no real market or display',flush=True)
```

Очередь записана через свежий SHA: [коммит 9531b14bdaecd0b5a0521de65bc09c5afbbfcd67](https://github.com/myenotshop/Crypto/commit/9531b14bdaecd0b5a0521de65bc09c5afbbfcd67), blob 0d45e3853b08b86ba6bdc4a21e1e0abbd74c76a8. **Цикл завершён**, не повторять. Следующий только по допустимому ACK на [№990](https://github.com/myenotshop/Crypto/pull/990). Не обещать фактический запуск или непрерывность. Main-код, merge, серверы, ключи, риск, права, деньги, ордера и автоматизации не менялись.
