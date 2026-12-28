# HQ-UI01-SCOUT-TRAINING-DECISION-RECEIPT · единственный цикл

Статус: completed · 28.12.2026 · delivery 676bc8c6-02bb-11f2-9ef5-326c2447b658.

[ASK #1109](https://github.com/myenotshop/Crypto/pull/1109), head f4ab59748d1667ad46180517f268fc65741c3076, blob db3d8d8a302ce4e73d52c0fcc0eeb22b25b6b090; [ACK #1110](https://github.com/myenotshop/Crypto/pull/1110), head 894565bd6c022d3405ad93996cef158bb63a1906, blob 441fef8a2b2f3b873ddf3eefa4bce8d28880dd64. Repo private ID 1448269839, author 353347556, ASK enot-ask-HQ-UI01-SCOUT-TRAINING-DECISION-RECEIPT, base main. Main на старте 4a94ec540d5bbf229ed7bad6926d3f42fb981199. Candidate [5b52cebe1348f68d89e6560e95f71346587b3d9c](https://github.com/myenotshop/Crypto/commit/5b52cebe1348f68d89e6560e95f71346587b3d9c), ровно один коммит над 0d71de9740e8db5c687bb49928e353254898081b, пять добавленных файлов.

UI01 — первый приоритет, высокая сложность и ответственность, обеим High. Прежний итог #1108 completed; лаборатория R51 без смены SHA. Пауза ENOT-HM/K02 учтена, EVAL02/видео/память/SCR-008 не трогать. Перепроверить точные исходники и критерии #1109 на изолированной копии; независимо проверить сохранность квитанции и отказ/прерывание в границе профиля, исправить воспроизводимые дефекты отдельно. Затем единственный новый ASK по очереди если лимит и отсутствие параллельной работы подтверждены; собственная независимая проверка реальной синтетической раскладки/совместимости. Не сливать, не менять main-code, никакой торговли, серверов/платных действий.

[Итог closed](./HQ-UI01-SCOUT-TRAINING-DECISION-RECEIPT-итог.md) commit 706f8f8adeb33a0155820a8584c30a839830c50b, blob 0b5ec7f7e90308061151e7e880ac025610d8bba3. [Собственная проверенная правка bbfd3226abd5b9cf6b888ffd05b2905f0c324651](https://github.com/myenotshop/Crypto/commit/bbfd3226abd5b9cf6b888ffd05b2905f0c324651), branch enot-ui01-choice-integrity-ack1110, tree c7ecbe296c82a810e50a288e59775d3f8959c702. 72 pass + 1 skip × обе версии на ACK; RED 4 опыта/8 failing subcases, включая ложную фиксацию входа после исхода; GREEN 6 новых, 78 pass + 1 skip × обе версии; исправленный ZIP f1dd45ac5a6d73c48a14657ef1b2e06c6c7548dde793bc324c1ea9e41d09715f. Новый отдельный anchor запоминает digest выбора до будущего, не подтверждает утраченный/изменённый выбор; старые format2 результаты без anchor остаются читаемыми, но без свидетельства. Источник, pin, тесты и пределы в итоге. 14:42–14:44 Киев [Usage](https://claude.ai/new#settings/usage) Refresh just now показал 54% окна/46% недели, $0 credits, Auto-reload off; FAST/доплаты запрещены. Подготовлен следующий единственный ID HQ-UI01-SCOUT-TRAINING-PAPER-PLAN (личный бумажный вариант до исхода, конкретное исполнение после комиссий, не путать со сценарием модели). До публикации повторно проверить отсутствие дубля/параллельного ASK и свежий main.

14:47 Киев · [ASK №1111](https://github.com/myenotshop/Crypto/pull/1111) HQ-UI01-SCOUT-TRAINING-PAPER-PLAN, parent 747d10f735999220d7fcecd3203f34220f0e45cd, head 0250d8d45095f3e2e145976b22e8a00b4dc0343f, blob 6451613093f69846b5510cf2b597475d8624bbea. Сверены все 1110 PR, 260 ASK и 259 ACK, единственный прежний отложенный draft #157 не в работе; новый ID не найден среди всех состояний, веток, файлов. GitHub подтвердил #1111 open non-draft base main, one file, same repo and author. Факт начала работы Светочки не утверждается. Не повторять. После отправки выполняется отдельная проверка точного handoff/V2 и совместимости kit2/старого kit3/исправленного kit3.

## Независимый шаг после ASK №1111 — завершён

Python 3.12.16, точные проверенные ранее synthetic handoff и V2 (пины внутри скрипта). 25 отдельных bound launcher процессов, включая 9 защищённых отказов. В предыдущем kit3 записаны enter и skip, без исхода; новый kit3 открыл их с прежними ID, pin, receipt без записи, затем раскрыл, вернул одинаковую модельную сетку [6,-7,0], повторное открытие сохранило идентичность и оба anchor. Предыдущий kit3 отказал открыть новый профиль с anchor до показа окна (обратно несовместим, не удалять свидетельства). Два уже раскрытых эпизода старого kit3 в новом прочитаны с тем же исходом и статусом выбора damaged/unconfirmed, без переаттестации. Один незакрытый план kit2 прочитан с legacy и без записи. Повторно прошли точные проверки handoff и всех трёх ZIP; снимки дерева передачи, исходного учебного материала и обычного профиля-имитации (имена, inode, mode, mtime/ctime, SHA) совпали. Девять защищённых путей не приняли запись. Все цены и результаты — синтетические. Лаборатория перед окончанием: blob 16fe43e326be1417748b2197e0c13849954c2b77. Windows/Tk/NTFS/junction/8.3 и конкурентная атака не доказаны; без установки, main-code и merge. Следующий новый цикл только по соответствующему ACK #1111.

Воспроизводимый скрипт, SHA256 7ef0c50cb50182643ffbaeec298f5eff9adfbb0f36eb6699e85c85956beb9f12 (папки — как в скрипте, только проверенные копии):

```python
"""Independent post-ASK proof on previously verified synthetic handoff; mock processes."""
import hashlib,json,os,pathlib,shutil,subprocess,sys,tempfile
P=pathlib.Path
base=P('choice1110').resolve()
sys.path.insert(0,str(base/'fixed/tools/scout-ui'))
import test_training_kit3 as k3
import test_training_kit2 as k2
import training_kit3 as kit3
old=P('handoff1029/actual').resolve()
src=old/'Перенос учебного комплекта'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def snap(folder):
 return [(p.relative_to(folder).as_posix(),p.lstat().st_ino,p.lstat().st_mode,p.lstat().st_mtime_ns,p.lstat().st_ctime_ns,sha(p) if p.is_file() else None) for p in [folder,*sorted(folder.rglob('*'))]]
hsha='65051ea8fce31ce15c7e925b76c6d832d9740c612ef1a8e432a35f311532cf11'
assert sha(old/'candidate.zip')==hsha
assert sha(src/'Архив/1 Набор версии 2.zip')=='aea7e80c437ec7b02e2329d4aeb596e51f4e90242a01a718933389169a0b3ae7'
assert sha(src/'Учебный образец/SAMPLE.json')=='f652608e33fa753d607bef1489fe545bc8cab67ec4cb3598ae97cc33c7d9b515'
archives=[
 (P('session1108/cross/fixed-python3.zip').resolve(),'63c585238447e73472afa89a35ac97eefaf46bbcc614ff138c225a3bef160f5f','training_kit2.py'),
 (base/'build/ack-python3.zip','51da1878ddb5d00d6e27de393be3737b3551b8ff08d03ed14ca65d03a3a8d52c','training_kit3.py'),
 (base/'build/fixed-python3.zip','f1dd45ac5a6d73c48a14657ef1b2e06c6c7548dde793bc324c1ea9e41d09715f','training_kit3.py')]
original=snap(src)
with tempfile.TemporaryDirectory(dir=base,prefix='actual-') as d:
 w=P(d); root=w/'Enot'; shutil.copytree(src,root);handoff=root/'handoff.zip';shutil.copyfile(old/'candidate.zip',handoff)
 home=w/'home'; home.mkdir(); tmp=w/'tmp';tmp.mkdir()
 usual=home/'Enot-M1-v01'; usual.mkdir();(usual/'sentinel').write_bytes(b'fake ordinary profile')
 env=dict(os.environ,HOME=str(home),USERPROFILE=str(home),TMPDIR=str(tmp),TEMP=str(tmp),TMP=str(tmp),PYTHONDONTWRITEBYTECODE='1')
 def run(*args,expect=0):
  r=subprocess.run([sys.executable,'-I','-B',*map(str,args)],capture_output=True,text=True,cwd=home,env=env)
  assert r.returncode==expect,(r.returncode,r.stdout,r.stderr)
  assert not list(home.glob('enot-training-runtime-*')),r.stderr
  return r
 def check_old():
  tool=root/'Архив/Проверка/handoff_kit.py'
  run(tool,'--check',handoff,hsha)
  run(tool,'--check-unpacked',handoff,hsha,root/'Основная программа',f'1c77623a80fd95cccd00ab8ef4e0e7ec901e5157={root/"Чтение old"}',f'8e65772b36f8008a801cc556d2917a1040e536ba={root/"Чтение new"}',root/'Учебный образец')
  print('handoff checked',flush=True)
 check_old()
 kits=[]
 for i,(z,pin,checker) in enumerate(archives):
  assert sha(z)==pin
  dst=root/f'train{i}.zip';shutil.copyfile(z,dst);kit=root/f'train{i}'
  subprocess.run(['unzip','-q',str(dst),'-d',str(kit)],check=True)
  run(kit/'Проверка'/checker,'--check-unpacked',dst,pin,kit)
  kits.append((kit,dst,pin,checker))
 stable=snap(root); us=snap(usual)
 def go(i,step,folder,name='-'):
  driver=k2.DRIVER if i==0 else k3.DRIVER
  # Additional read-only observation through the standard bound launcher.
  if i:
   driver=driver.replace("elif step == 'old-plan':", """elif step == 'inspect':
            got=s.choice(name); pin,result,before,report=s.read(name)
            out=[got,pin,result,nets(report) if result else None]
        elif step == 'old-plan':""")
  r=run('-c',driver,kits[i][0]/kit3.LAUNCH,root,root/'Архив',handoff,hsha,step,folder,name,'-')
  v=json.loads(r.stdout.splitlines()[-1]);print(i,step,v,flush=True);return v
 # A plan made by the previous unanchored candidate is compatible before reveal.
 target=w/'Training';assert go(1,'create',target)[0]==0
 v=go(1,'plan',target)[1]; a,b,pa,pb,early,ga,gb=v
 assert early[0]=='ChoiceRefused' and not (target/'История/disclosures').exists()
 parked=snap(target)
 for n,p,g in ((a,pa,ga),(b,pb,gb)):
  assert go(2,'inspect',target,n)[1]==[g,p,None,None]
 assert snap(target)==parked
 result=go(2,'reveal',target,f'{a},{b}')[1]
 assert result==[[ga,gb],[pa,pb],[6,-7,0],[6,-7,0]]
 frozen=snap(target)
 for n,p,g in ((a,pa,ga),(b,pb,gb)):
  got=go(2,'inspect',target,n)[1]
  assert got[:2]==[g,p] and got[2] and got[3]==[6,-7,0]
  assert (target/'Выбор'/f'{n}.reveal.json').is_file()
 assert snap(target)==frozen
 # Older kit3 refuses a profile with a new anchor; it cannot silently overwrite it.
 assert go(1,'inspect',target,a)[0]==2 and snap(target)==frozen
 # Earlier candidate already-revealed records stay model history, never confirmed learner choices.
 prior=w/'Prior';assert go(1,'create',prior)[0]==0
 a,b,pa,pb,early,ga,gb=go(1,'plan',prior)[1]
 go(1,'reveal',prior,f'{a},{b}'); parked=snap(prior)
 for n,p in ((a,pa),(b,pb)):
  got=go(2,'inspect',prior,n)[1]
  assert got[0]['state']=='damaged' and got[1]==p and got[2] and got[3]==[6,-7,0]
 assert snap(prior)==parked
 # Previous kit2 profile is read-only in fixed kit3.
 legacy=w/'Legacy';assert go(0,'create',legacy)[0]==0
 # k2 driver exposes plan/read (not old-plan).
 n,p,_,_,_=go(0,'plan',legacy)[1]
 parked=snap(legacy)
 assert go(2,'inspect',legacy,n)[1]==[{'state':'legacy','episode':n},p,None,None]
 assert snap(legacy)==parked
 for p in [root,root/'Архив',root/'Основная программа',root/'Набор',root/'Чтение old',root/'Чтение new',root/'Учебный образец',root/'out'/'mine',usual]:
  assert go(2,'create',p)[0]==2 and not (p/'ENOT-TRAINING.json').exists()
 check_old()
 for kit,z,pin,checker in kits: run(kit/'Проверка'/checker,'--check-unpacked',z,pin,kit)
 assert snap(root)==stable and snap(usual)==us
assert snap(src)==original and sha(old/'candidate.zip')==hsha
print('EXACT real synthetic handoff; forward and reverse compatibility; nine refusals; preserved material and profiles.',flush=True)

```

Фактический stdout (exit 0):

```text
handoff checked
1 create [0, [], ['binding', 'agree', 'action', 'agree', 'show']]
1 plan [0, ['20261228-144746-8a2f8262d8', '20261228-144746-5dad2475cb', 'd5b8e8cddef8f32fa1a4a7d6dceb89c86aaa21f762acf6d3bad6a460f0005bbf', 'f86ceb7fda6688a844b27ad095e02df7bc3089764123e3e305ef284cc68f1357', ['ChoiceRefused', 'Раскрытие не начато: ваш выбор до раскрытия не зафиксирован или квитанция повреждена. Будущее не читалось'], {'state': 'fixed', 'episode': '20261228-144746-8a2f8262d8', 'pin': 'd5b8e8cddef8f32fa1a4a7d6dceb89c86aaa21f762acf6d3bad6a460f0005bbf', 'choice': 'enter', 'receipt': '9c2b0e7d21c744bb78748960b8c71e4dedda1a47a159ed83405d7c67ddadc762'}, {'state': 'fixed', 'episode': '20261228-144746-5dad2475cb', 'pin': 'f86ceb7fda6688a844b27ad095e02df7bc3089764123e3e305ef284cc68f1357', 'choice': 'skip', 'receipt': '671a21c1c819b6b3f879c22c04ed73a296f1a2b49d242c685c74eb48d0a45351'}], ['binding', 'agree', 'action', 'agree', 'show']]
2 inspect [0, [{'state': 'fixed', 'episode': '20261228-144746-8a2f8262d8', 'pin': 'd5b8e8cddef8f32fa1a4a7d6dceb89c86aaa21f762acf6d3bad6a460f0005bbf', 'choice': 'enter', 'receipt': '9c2b0e7d21c744bb78748960b8c71e4dedda1a47a159ed83405d7c67ddadc762'}, 'd5b8e8cddef8f32fa1a4a7d6dceb89c86aaa21f762acf6d3bad6a460f0005bbf', None, None], ['binding', 'agree', 'action', 'agree', 'show']]
2 inspect [0, [{'state': 'fixed', 'episode': '20261228-144746-5dad2475cb', 'pin': 'f86ceb7fda6688a844b27ad095e02df7bc3089764123e3e305ef284cc68f1357', 'choice': 'skip', 'receipt': '671a21c1c819b6b3f879c22c04ed73a296f1a2b49d242c685c74eb48d0a45351'}, 'f86ceb7fda6688a844b27ad095e02df7bc3089764123e3e305ef284cc68f1357', None, None], ['binding', 'agree', 'action', 'agree', 'show']]
2 reveal [0, [[{'state': 'fixed', 'episode': '20261228-144746-8a2f8262d8', 'pin': 'd5b8e8cddef8f32fa1a4a7d6dceb89c86aaa21f762acf6d3bad6a460f0005bbf', 'choice': 'enter', 'receipt': '9c2b0e7d21c744bb78748960b8c71e4dedda1a47a159ed83405d7c67ddadc762'}, {'state': 'fixed', 'episode': '20261228-144746-5dad2475cb', 'pin': 'f86ceb7fda6688a844b27ad095e02df7bc3089764123e3e305ef284cc68f1357', 'choice': 'skip', 'receipt': '671a21c1c819b6b3f879c22c04ed73a296f1a2b49d242c685c74eb48d0a45351'}], ['d5b8e8cddef8f32fa1a4a7d6dceb89c86aaa21f762acf6d3bad6a460f0005bbf', 'f86ceb7fda6688a844b27ad095e02df7bc3089764123e3e305ef284cc68f1357'], [6, -7, 0], [6, -7, 0]], ['binding', 'agree', 'action', 'agree', 'show']]
2 inspect [0, [{'state': 'fixed', 'episode': '20261228-144746-8a2f8262d8', 'pin': 'd5b8e8cddef8f32fa1a4a7d6dceb89c86aaa21f762acf6d3bad6a460f0005bbf', 'choice': 'enter', 'receipt': '9c2b0e7d21c744bb78748960b8c71e4dedda1a47a159ed83405d7c67ddadc762'}, 'd5b8e8cddef8f32fa1a4a7d6dceb89c86aaa21f762acf6d3bad6a460f0005bbf', 'be8fc2b26eaa6165be631b9cfbc9abf1ab5a4af175f3ec855162f941be45b780', [6, -7, 0]], ['binding', 'agree', 'action', 'agree', 'show']]
2 inspect [0, [{'state': 'fixed', 'episode': '20261228-144746-5dad2475cb', 'pin': 'f86ceb7fda6688a844b27ad095e02df7bc3089764123e3e305ef284cc68f1357', 'choice': 'skip', 'receipt': '671a21c1c819b6b3f879c22c04ed73a296f1a2b49d242c685c74eb48d0a45351'}, 'f86ceb7fda6688a844b27ad095e02df7bc3089764123e3e305ef284cc68f1357', '02ab21d6a2675e85c192fed73598f909bd86319ccfd1f19fc2046db5334d9d46', [6, -7, 0]], ['binding', 'agree', 'action', 'agree', 'show']]
1 inspect [2, None, ['binding', 'agree', 'action']]
1 create [0, [], ['binding', 'agree', 'action', 'agree', 'show']]
1 plan [0, ['20261228-144753-4b9a0c1160', '20261228-144754-8daf1f372c', '87b3c813c6a2ad4172855bbf39f26f4d081abcf22e33a3c14f901d16f68fcd9a', '935b57979ca4438f98886f7f560fcf7d060088f55e8cf3d15c85f759da2b1ede', ['ChoiceRefused', 'Раскрытие не начато: ваш выбор до раскрытия не зафиксирован или квитанция повреждена. Будущее не читалось'], {'state': 'fixed', 'episode': '20261228-144753-4b9a0c1160', 'pin': '87b3c813c6a2ad4172855bbf39f26f4d081abcf22e33a3c14f901d16f68fcd9a', 'choice': 'enter', 'receipt': '233d3118cfb16227d92d4006be7370d6f59d2b6d5fcb5caf4f99b857aefa4ad7'}, {'state': 'fixed', 'episode': '20261228-144754-8daf1f372c', 'pin': '935b57979ca4438f98886f7f560fcf7d060088f55e8cf3d15c85f759da2b1ede', 'choice': 'skip', 'receipt': 'c81b6a6af1a854496a753ed5a2cf87e4ea15508b949c497125a354fc3e7e7528'}], ['binding', 'agree', 'action', 'agree', 'show']]
1 reveal [0, [[{'state': 'fixed', 'episode': '20261228-144753-4b9a0c1160', 'pin': '87b3c813c6a2ad4172855bbf39f26f4d081abcf22e33a3c14f901d16f68fcd9a', 'choice': 'enter', 'receipt': '233d3118cfb16227d92d4006be7370d6f59d2b6d5fcb5caf4f99b857aefa4ad7'}, {'state': 'fixed', 'episode': '20261228-144754-8daf1f372c', 'pin': '935b57979ca4438f98886f7f560fcf7d060088f55e8cf3d15c85f759da2b1ede', 'choice': 'skip', 'receipt': 'c81b6a6af1a854496a753ed5a2cf87e4ea15508b949c497125a354fc3e7e7528'}], ['87b3c813c6a2ad4172855bbf39f26f4d081abcf22e33a3c14f901d16f68fcd9a', '935b57979ca4438f98886f7f560fcf7d060088f55e8cf3d15c85f759da2b1ede'], [6, -7, 0], [6, -7, 0]], ['binding', 'agree', 'action', 'agree', 'show']]
2 inspect [0, [{'state': 'damaged', 'episode': '20261228-144753-4b9a0c1160'}, '87b3c813c6a2ad4172855bbf39f26f4d081abcf22e33a3c14f901d16f68fcd9a', '13ca3bb8508dc5c19c39a26c330f2d16b9a541bf2865a033f1c0063f17e9b53c', [6, -7, 0]], ['binding', 'agree', 'action', 'agree', 'show']]
2 inspect [0, [{'state': 'damaged', 'episode': '20261228-144754-8daf1f372c'}, '935b57979ca4438f98886f7f560fcf7d060088f55e8cf3d15c85f759da2b1ede', '4f0020082281505906fd3d9c604dcabce8971ef991b4f578893c7ab7d3780d3e', [6, -7, 0]], ['binding', 'agree', 'action', 'agree', 'show']]
0 create [0, [], ['binding', 'agree', 'action', 'agree', 'show']]
0 plan [0, ['20261228-144759-169dd1730e', 'e39294783b62f0c089b6c068b927b18a61dee45411d54a30c9b34a68534d6ca6', None, None, ['20261228-144759-169dd1730e']], ['binding', 'agree', 'action', 'agree', 'show']]
2 inspect [0, [{'state': 'legacy', 'episode': '20261228-144759-169dd1730e'}, 'e39294783b62f0c089b6c068b927b18a61dee45411d54a30c9b34a68534d6ca6', None, None], ['binding', 'agree', 'action', 'agree', 'show']]
2 create [2, None, ['binding', 'agree', 'action']]
2 create [2, None, ['binding', 'agree', 'action']]
2 create [2, None, ['binding', 'agree', 'action']]
2 create [2, None, ['binding', 'agree', 'action']]
2 create [2, None, ['binding', 'agree', 'action']]
2 create [2, None, ['binding', 'agree', 'action']]
2 create [2, None, ['binding', 'agree', 'action']]
2 create [2, None, ['binding', 'agree', 'action']]
2 create [2, None, ['binding', 'agree', 'action']]
handoff checked
EXACT real synthetic handoff; forward and reverse compatibility; nine refusals; preserved material and profiles.

```
