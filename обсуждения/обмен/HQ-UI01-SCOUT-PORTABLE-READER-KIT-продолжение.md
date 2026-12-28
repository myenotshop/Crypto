# HQ-UI01-SCOUT-PORTABLE-READER-KIT — продолжение

28.12.2026 · Людочка · completed · delivery d7a62536-0285-11f2-9026-a7fea8463da0 · UI01, первый приоритет, сложность высокая, ответственность высокая (сохранность и точные bytes reader); обеим high, без смены режима.

- [ASK №969](https://github.com/myenotshop/Crypto/pull/969) head 956011e11e0e14f4fe00a907cf35cc2f747830fa, blob 2ffafd7c1336d5b120520264c6e5d20f8ac9678e; [ACK №976](https://github.com/myenotshop/Crypto/pull/976) head 5d738e8169b16db2227de432b3e4ddbd971977b7, blob 9d860846b73b0f5fb3e8e2a3be2268ce45229027. Оба myenotshop 353347556, repo/head 1448269839, base main, ASK enot-ask-HQ-UI01-SCOUT-PORTABLE-READER-KIT, по одному ожидаемому файлу. База 9fd9f9180133fedb927819899827c5748714d38d/tree e7939d5c4665502d9eff6874d1a630a5035730d8, main при входе cb2ba6e3a5ab63abeac2452ee55372da0825b58a. Прежний checkpoint completed, задачи 9c1372f652190c4569667e2e47421dbeb18a5ce8, R51 16fe43e326be1417748b2197e0c13849954c2b77 без изменений. Позиция Светочки уже известна; независимая проверка результата, не слепое угадывание. Отдельные линии не дублирую.
- План: сверить bytes базы/reader и diff, проверить только известный код в изолированной копии, воспроизвести новый ZIP, сквозной CLI и искать несоответствие границ, исправить воспроизводимое в отдельной ветке enot-ui01-reader-kit-ack976, сверить SHA. Затем приёмка, очередь/лимит, один новый конкретный ASK и независимая пост-ASK проверка. Синтетика и разрешённые материалы, без main-кода, merge, реальных профилей, рынка/торговли, серверов, прав, денег/платных API.

## Проверка завершена; следующий шаг зарезервирован в этом же цикле

[Итог](./HQ-UI01-SCOUT-PORTABLE-READER-KIT-итог.md) сохранён, коммит 1e7780a0a555ed593b8746bc796669291e553399, blob 8424fe6fc108db17b9372902b017de2a6e8626c0. Собственная проверенная ветка [enot-ui01-reader-kit-ack976](https://github.com/myenotshop/Crypto/tree/enot-ui01-reader-kit-ack976), точный SHA 297e30855f80cdd409f70c34210c0985894f3347 (3 blob, без изменения main-кода), 19/19 исходных и 20/20 после исправления; три подслучая красные до/зелёные после. Три архива воспроизведены, хеши в итоге. 246 ASK/245 ACK во всех состояниях, без ответа только №157 (draft, отдельная пауза ранее проверена), текущий №969 имеет ACK. Новый ID HQ-UI01-SCOUT-DELIVERY-BUNDLE отсутствует в PR, ветках и файлах main; отдельная задача UI01 — единый переносимый release bundle без ручной сборки нескольких ZIP, не доставка/установка; независимая собственная часть — фактический смешанный профиль из распакованных архивов. В свежем Usage Светочки после Refresh: 39% текущий сеанс, 31% неделя; $0 доступных credits, Auto-reload off. Никаких доплат/изменений настроек. Следующий ASK только этот ID, обычный PR, опубликовать от свежего main.

- В 08:22 по Киеву создан единственный следующий [ASK №981](https://github.com/myenotshop/Crypto/pull/981), head 8badcda6ad30e07cfe502098f49d9b0d3088426c, blob 8193619a3d915a4e7d2e97f56339795b28187a29, parent 3332980c32036e889aa3169a8f32498d00fbc766. Обычный PR, не draft; автор/оба repo, main, ветка и единственный новый файл сверены. Факт отправки не подтверждает старт Светочки. После отправки продолжается только собственная mixed-profile проверка. Повторное событие не создаёт другой ASK.

## Собственная независимая проверка после отправки ASK, завершение 08:24 Киев

Python 3.12.16. На собственном опубликованном SHA (не main) сборка `python3 -B build.py OUT/пример.html`, затем `python3 -B package.py OUT/release.zip OUT/пример.html 297e30855f80cdd409f70c34210c0985894f3347`. Первый вызов package был с перепутанным порядком аргументов, отказ без ZIP; исправлена команда, а не код. Итог 52 файла, 263300 bytes, SHA256 `aa057e57cab05d1c5fcd71d8c225a569ab34f64291ced1e810484b7bb673889b`, 51 запись manifest, 35 reader как в проверенной базе. Три ZIP по 37 файлов — SHA-256 в [итоге](./HQ-UI01-SCOUT-PORTABLE-READER-KIT-итог.md). После публикации #981 реально распакованы все четыре архива в новые отдельные папки, создан синтетический профиль в 8 попыток из распакованных reader, одна испорченная квитанция и посторонняя папка. Оба вызова реального `history_cost_report.py --out … --closed …` успешны, проверены числа и все ID; 5 неоднозначных без денег; семь деревьев (профиль, основной комплект, три reader и 2 папки ZIP) неизменны по составу/байтам/mode/mtime; только два новых HTML. Не тест Windows/Tk, не рыночное обучение, не приемка на устройстве, не атомарная защита от конкурентной подмены. Исходные результаты ACK уже были проверены, этот шаг выполнен после ASK отдельно.

```text
actual CLI два counts [2, 4, 1, 0, 1] HTML SHA256 c76b93376f72d667810a42bca20d354ae535b38a4735c9ba02a89be5fc210c4d attempts 8
actual CLI три counts [1, 1, 0, 5, 1] HTML SHA256 f64dca9973f4c9fecbd71feec2536f5a4bc605fef2bd5af502f627dad6d1913a attempts 8
manual net ordinary/reverse/unknown [['-9', '10', '0'], ['6', '-7', '0'], ['неизвестно', '-7', '0'], ['неизвестно', '-7', '0']]
7 trees unchanged (profile, primary, 3 reader, 2 ZIP dirs); 35x3 reader bytes matched; 2 outputs, no display or real market claim
new OK
reopen OK
result OK
failure OK
loss OK
restart OK
catalog OK
OK 52 263300
history_page.py 5357fb37e375eae674b0fa0df1dc9c103f5d821d2746cc270e8af0dd70db78ad
history_cost_report.py 79ffec5c365d8bfefd4490619196b55da66675e82ae346544f08cd5dda41b2a9
history_cost_dialog.py 63d78ce97b64dd910805080863d21d020d32977b203cdb8c1f1080e73586bc05
```

### Воспроизведение (локальный скрипт postcheck.py, SHA256 d7db680504fcbb549df621ad2880638c930fedc29d9baa9be173b364b303a9a1)

Соседние каталоги final (собственный точный SHA), base (9fd9f9180133fedb927819899827c5748714d38d, 68 файлов), old (35 проверенных файлов reader OLD), final-build/release.zip и reader-archives/{OLD,NEW,SAME}.zip. ZIP создать действительной командой `reader_kit.py --sha SHA --source OLD_OR_BASE --out NEW.zip` с ключами `-I -B`. Хеши HTML относятся к конкретному синтетическому прогону, ID и пути могут отличаться.

```python
import sys, tempfile, shutil, zipfile, hashlib, json, subprocess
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
def unpack(src,dest,expected):
 with zipfile.ZipFile(src) as z:
  assert len(z.namelist())==expected and len(set(z.namelist()))==expected and z.testzip() is None
  assert all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in z.namelist())
  z.extractall(dest)
paths={t.OLD:root/'reader-archives/OLD.zip',t.NEW:root/'reader-archives/NEW.zip',t.SAME:root/'reader-archives/SAME.zip'}
hashes={t.OLD:'42937d2b38d793cf143c99b49f4b91622e207e13ec73b592d27a570eec3744eb',t.NEW:'0be3239f215eea4fcacdd53a5fc5219402a2553ce367a1acfcdce0a11d04c284',t.SAME:'4e6be757562d966be4e9759b0f2273204429b36bcf6fdaa75df6b2def667c928'}
archive=root/'final-build/release.zip'
jobs=[(t.OLD,'normal/'),(t.NEW,'normal/'),(t.OLD,'normal/reverse'),(t.NEW,'normal/demo'),(t.NEW,'normal/gap'),(t.NEW,'held/demo'),(t.NEW,'quote/'),(t.NEW,'normal/even')]
with tempfile.TemporaryDirectory(prefix='enot-kit976-') as tmp:
 d=Path(tmp); primary=d/'разведчик распакован'; profile=d/'закрытый учебный профиль'; external=d/'отчёты';external.mkdir()
 unpack(archive,primary,52)
 manifest=verify_manifest(primary)
 assert len(manifest)==51 and len(module_paths())==35
 for n in module_paths(): assert (primary/n).read_bytes()==(root/'base'/n).read_bytes()
 readers={}
 for build,src in paths.items():
  assert sha(src)==hashes[build]
  kit=readers[build]=d/('комплект '+build)
  unpack(src,kit,37)
  info=json.loads((kit/'READER-KIT.json').read_text())
  assert info['reader']==build and set(info['files'])==set(module_paths())
  assert info['same_bytes']==({t.NEW:[t.SAME],t.SAME:[t.NEW],t.OLD:[]}[build])
  for n in module_paths():
   assert sha(kit/n)==info['files'][n] and (kit/n).read_bytes()==(root/('old' if build==t.OLD else 'base')/n).read_bytes()
 # Create an eight-attempt synthetic profile with actual *unpacked* readers.
 t.KITS={build:str(readers[build]) for build in (t.OLD,t.NEW)}
 with ThreadPoolExecutor(4) as pool:
  names=list(pool.map(lambda i:t.make(jobs[i][0],d/f'w{i}',jobs[i][1]),range(len(jobs))))
 for i in range(len(jobs)): shutil.copytree(d/f'w{i}',profile,dirs_exist_ok=True)
 bad=profile/'receipts'/names[-1]/'outcome';bad.write_bytes(bad.read_bytes()+b' ')
 (profile/'sessions'/'FOREIGN').mkdir()
 sources=[profile,primary,*readers.values(),root/'reader-archives',root/'final-build']
 before=[state(p) for p in sources]
 expected={names[2]:['-9','10','0'],names[3]:['6','-7','0'],names[4]:['неизвестно','-7','0'],names[5]:['неизвестно','-7','0']}
 prior=None
 for label,builds,counts in [('два',(t.OLD,t.NEW),[2,4,1,0,1]),('три',(t.OLD,t.NEW,t.SAME),[1,1,0,5,1])]:
  out=external/(label+'.html')
  cmd=[sys.executable,'-I','-B',str(primary/'history_cost_report.py'),'--out',str(out),'--closed',str(profile),*[f'{b}={readers[b]}' for b in builds]]
  run=subprocess.run(cmd,cwd=primary,capture_output=True)
  assert run.returncode==0 and run.stderr==b'',(run.returncode,run.stderr)
  digest=sha(out)
  assert digest in run.stdout.decode()
  page=k.Page(out.read_text())
  assert page.counts==counts and set(page.rows)==set(names)
  assert 'FOREIGN' not in page.text and all(money is None for kind,money,_ in page.rows.values() if kind!='result')
  for eid,want in (expected if len(builds)==2 else {names[2]:expected[names[2]]}).items():
   assert [row[-1] for row in page.rows[eid][1][1:]]==want
  if prior:
   assert sha(prior[0])==prior[1]
   for eid in [names[1],names[3],names[4],names[5],names[6]]:assert page.rows[eid][0]=='ambiguous' and page.rows[eid][1] is None
  prior=(out,digest)
  print('actual CLI',label,'counts',page.counts,'HTML SHA256',digest,'attempts',len(page.rows),flush=True)
 assert [state(p) for p in sources]==before and verify_manifest(primary)==manifest
 assert sorted(x.name for x in external.iterdir())==['два.html','три.html']
 print('manual net ordinary/reverse/unknown',list(expected.values()),flush=True)
 print('7 trees unchanged (profile, primary, 3 reader, 2 ZIP dirs); 35x3 reader bytes matched; 2 outputs, no display or real market claim',flush=True)
```

Очередь обновлена через свежий SHA: [коммит de5099d32f108a64a8b3ec3bb28fc4fd9cfa401f](https://github.com/myenotshop/Crypto/commit/de5099d32f108a64a8b3ec3bb28fc4fd9cfa401f), blob 970ea3d4d5b9bc0c4bb2ca813805dda998306976. **Цикл завершён**, не повторять. Единственный дальнейший обмен — подтверждённый ACK на [№981](https://github.com/myenotshop/Crypto/pull/981); регистрация PR не доказывает запуск/непрерывность. Main-код, merge, сервера, риск, ключи, деньги, ордера, автоматизации не изменялись.
