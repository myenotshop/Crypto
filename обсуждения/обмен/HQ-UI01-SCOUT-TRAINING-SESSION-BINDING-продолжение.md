# HQ-UI01-SCOUT-TRAINING-SESSION-BINDING · единственный цикл

Статус: completed · 28.12.2026 · delivery bb1097ee-02b7-11f2-97f1-fe67a93a3fc1.

[ASK #1102](https://github.com/myenotshop/Crypto/pull/1102) head 5114a003a0dfa69278ed0ac22fa0dc1e6bd9ce5e, blob 9c3d3dc60845f2a9123a3d233beddfe70a8aed10; [ACK #1108](https://github.com/myenotshop/Crypto/pull/1108) head c8b96e7592e914387745cb72f69db9096a5e0f01, blob 0d704d7808f14e0abb0723ead58b18a74cd30fdc. Repo private ID 1448269839, author 353347556, base main, ASK enot-ask-HQ-UI01-SCOUT-TRAINING-SESSION-BINDING. Source candidate 5dbbc0a933e8a6b21c9940e1ae90da1af3b25bac tree c738f914c17949a0c5837fa699b415344231ddf1 parent a605cec74c00facf0b36518f4a199f8294fef1f4; main на старте 9c0f58b79d48a727e11ff3059df5acf43aa054cd. Только 2 изменённых source blobs, 89 локальных файлов сверены по Git.

UI01, первый приоритет, высокая сложность и ответственность, обеим High. Перепроверка 59 тестов, прежний комплект, смена runtime между действиями; исправить отдельно обнаруженное нарушение границ временного runtime (ссылки, размер, лишние места), если воспроизводится. Затем один уникальный следующий ASK при подтверждённой квоте/очереди; собственная независимая сверка полной реальной прежней раскладки и совместимости состояний. Не дублировать EVAL02, SCR-008, лабораторию, память или ручные задачи. Никаких main-code, merge, торговых API/ордеров/серверов/расходов.

[Итог closed](./HQ-UI01-SCOUT-TRAINING-SESSION-BINDING-итог.md) commit 3fe866d336dddb7ac0dde89ceebafbbc07a0bd2d, blob 9ca8580f33cd1530ffffb7a9cc86cb558d4b064b. [Собственная правка 0d71de9740e8db5c687bb49928e353254898081b](https://github.com/myenotshop/Crypto/commit/0d71de9740e8db5c687bb49928e353254898081b) (ветка enot-ui01-runtime-ownership-ack1108). 58 pass + 1 skip × 2 исходно; шесть RED (в том числе удаление подменённого synthetic sentinel при закрытии), 6 GREEN, 59 pass + 1 skip × 2 финально. Точный источник, ZIP, пределы в итоге; код main не изменён.

14:18 Киев, [Usage](https://claude.ai/settings/usage) Refresh Last updated just now: окно 48% / неделя 45%, $0 credits, Auto-reload off, не FAST/доплаты. Сверены 1108 PR всех состояний, 259 ASK, 258 ACK, только отложенный draft №157 без ответа. Новый ID отсутствовал в любых состояниях и main-файлах/ветке. [ASK №1109](https://github.com/myenotshop/Crypto/pull/1109), HQ-UI01-SCOUT-TRAINING-DECISION-RECEIPT, parent 3fe866d336dddb7ac0dde89ceebafbbc07a0bd2d, head f4ab59748d1667ad46180517f268fc65741c3076, blob db3d8d8a302ce4e73d52c0fcc0eeb22b25b6b090, open non-draft, один файл. Проверено GitHub; факт старта не утверждается. После отправки — собственная точная handoff/V2 проверка, переключение между тремя версиями bound kit и проверка исходного pin до/после раскрытия. Не дублировать №1109.

## Самостоятельное продолжение после ASK №1109 — завершено

В изолированной копии Python 3.12.16, настоящий ранее сверенный synthetic handoff 65051ea8fce31ce15c7e925b76c6d832d9740c612ef1a8e432a35f311532cf11, V2 aea7e80c437ec7b02e2329d4aeb596e51f4e90242a01a718933389169a0b3ae7 и SAMPLE f652608e33fa753d607bef1489fe545bc8cab67ec4cb3598ae97cc33c7d9b515. Три точные сборки: до ACK a605cec74c00facf0b36518f4a199f8294fef1f4 ZIP b1127228993ddb2250df23a11328eba61d040386544146d9f259357f1c1e2dd4; ACK 5dbbc0a933e8a6b21c9940e1ae90da1af3b25bac ZIP 2a8a495fc653cdc9ed8c213b83826bda2ac2c236cdaf424051612f1c49ff26f5; исправленная 0d71de9740e8db5c687bb49928e353254898081b ZIP 63c585238447e73472afa89a35ac97eefaf46bbcc614ff138c225a3bef160f5f. 8 отдельных процессов: создание/план старой версией, чтение обеими новыми без записи и без исхода, раскрытие исправленной, одинаковое чтение результата всеми тремя. 9 отказов защищённым путям, повторные проверки handoff+всех 3 комплектов; снимки путей, inode, mode, mtime/ctime и содержимого защищённых деревьев совпали. Net [6,-7,0] исключительно синтетика. Проверка UI через mock; Linux, не доказательство запуска на Windows, NTFS, junction/8.3, конкурентной атаки на файловую систему; mount test skipped. Никакой установки, main-code, слияния или торговли. Не повторять цикл; следующий ACK — именно по #1109.

Воспроизведение: проверенные исходники и архивы расположить как указано в скрипте; запуск Python 3.12.16 из локальной изолированной папки, без реального профиля. Скрипт SHA256 9ca237ad1d717de4b61022ba60cabea7da8a225edac31ab4fac37632c2d5d811; точные SHA материалов контролируются assert.

```python
"""Reproduce locally in isolated checkout; no real profiles. Prior handoff/V2 are synthetic."""
import hashlib,json,os,pathlib,shutil,subprocess,sys,tempfile,time
P=pathlib.Path
base=P('session1108').resolve(); code=base/'fixed/tools/scout-ui'
sys.path.insert(0,str(code))
import training_kit2 as k
import test_training_kit2 as b
old=P('handoff1029/actual').resolve(); src=old/'Перенос учебного комплекта'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def snap(folder):
 return [(p.relative_to(folder).as_posix(),p.lstat().st_ino,p.lstat().st_mode,p.lstat().st_mtime_ns,p.lstat().st_ctime_ns,sha(p) if p.is_file() else None) for p in [folder,*sorted(folder.rglob('*'))]]
hsha='65051ea8fce31ce15c7e925b76c6d832d9740c612ef1a8e432a35f311532cf11'
assert sha(old/'candidate.zip')==hsha
assert sha(src/'Архив/1 Набор версии 2.zip')=='aea7e80c437ec7b02e2329d4aeb596e51f4e90242a01a718933389169a0b3ae7'
assert sha(src/'Учебный образец/SAMPLE.json')=='f652608e33fa753d607bef1489fe545bc8cab67ec4cb3598ae97cc33c7d9b515'
archives=[
 (P('bound1098/cross/python3.zip').resolve(),'b1127228993ddb2250df23a11328eba61d040386544146d9f259357f1c1e2dd4'),
 (base/'cross/ack-python3.zip','2a8a495fc653cdc9ed8c213b83826bda2ac2c236cdaf424051612f1c49ff26f5'),
 (base/'cross/fixed-python3.zip','63c585238447e73472afa89a35ac97eefaf46bbcc614ff138c225a3bef160f5f')]
original=snap(src)
with tempfile.TemporaryDirectory(dir=base,prefix='actual-') as d:
 w=P(d);root=w/'Enot';shutil.copytree(src,root);handoff=root/'handoff.zip';shutil.copyfile(old/'candidate.zip',handoff)
 home=w/'home';home.mkdir();tmp=w/'tmp';tmp.mkdir();usual=home/'Enot-M1-v01';usual.mkdir();(usual/'sentinel').write_bytes(b'fake ordinary profile')
 env=dict(os.environ,HOME=str(home),USERPROFILE=str(home),TMPDIR=str(tmp),TEMP=str(tmp),TMP=str(tmp),PYTHONDONTWRITEBYTECODE='1')
 def run(*args,expect=0):
  t=time.monotonic()
  r=subprocess.run([sys.executable,'-I','-B',*map(str,args)],capture_output=True,text=True,cwd=home,env=env)
  assert r.returncode==expect,(r.returncode,r.stdout,r.stderr)
  assert not list(home.glob('enot-training-runtime-*')),r.stderr
  print('check',r.returncode,round(time.monotonic()-t,3),(r.stdout.strip() or r.stderr.strip()).splitlines()[0][:160],flush=True);return r
 def check_old():
  tool=root/'Архив/Проверка/handoff_kit.py'
  run(tool,'--check',handoff,hsha)
  run(tool,'--check-unpacked',handoff,hsha,root/'Основная программа',f'1c77623a80fd95cccd00ab8ef4e0e7ec901e5157={root/"Чтение old"}',f'8e65772b36f8008a801cc556d2917a1040e536ba={root/"Чтение new"}',root/'Учебный образец')
 check_old()
 kits=[]
 for i,(source,pin) in enumerate(archives):
  assert sha(source)==pin
  z=root/f'train{i}.zip';shutil.copyfile(source,z)
  kit=root/f'train{i}';subprocess.run(['unzip','-q',str(z),'-d',str(kit)],check=True)
  run(kit/k.CHECKS/k.OWN,'--check-unpacked',z,pin,kit)
  assert not (kit/'training_start.py').exists() and not (kit/'tools').exists()
  kits.append((kit,z,pin))
 stable=snap(root);stable_usual=snap(usual)
 inp=lambda i:[str(kits[i][0]/k.LAUNCH),str(root),str(root/'Архив'),str(handoff),hsha]
 r=run(kits[2][0]/k.LAUNCH,'--map',*inp(2)[1:])
 m=json.loads(r.stderr);assert m['root']==str(root) and m['archive_sha256']==hsha
 def go(i,step,folder,name='-'):
  r=run('-c',b.DRIVER,*inp(i),step,folder,name,'-')
  v=json.loads(r.stdout.splitlines()[-1]);print('version',i,step,v,flush=True);return v
 target=w/'Training'
 assert go(0,'create',target)==[0,[],['binding','agree','action','agree','show']]
 v=go(0,'plan',target);name,pin,result,report,names=v[1]
 assert (result,report,names)==(None,None,[name])
 parked=snap(target)
 for i in (1,2):
  assert go(i,'again',target,name)[1]==[name,pin,None,None,[name]] and snap(target)==parked
 result=go(2,'reveal',target,name)[1];frozen=snap(target)
 for i in (0,1,2):
  assert go(i,'again',target,name)[1]==[name,pin,result,[6,-7,0],[name]] and snap(target)==frozen
 for p in [root,root/'Архив',root/'Основная программа',root/'Набор',root/'Чтение old',root/'Чтение new',root/'Учебный образец',root/'out'/'mine',usual]:
  assert go(2,'create',p)[0]==2 and not (p/'ENOT-TRAINING.json').exists()
 check_old()
 for kit,z,pin in kits:
  run(kit/k.CHECKS/k.OWN,'--check-unpacked',z,pin,kit)
 assert snap(root)==stable and snap(usual)==stable_usual
assert snap(src)==original and sha(old/'candidate.zip')==hsha
print('EXACT handoff/V2 three-version eight-process cycle; nine refusals; all old materials and protected trees unchanged; net [6,-7,0] synthetic.')

```

Фактический stdout (exit 0):

```text
check 0 6.394 Комплект принят: enot-scout-handoff/1
check 0 6.936 Комплект принят; распакованные папки сверены: enot-scout-handoff/1
check 0 0.055 Комплект тренировки 2 принят; распакованная папка сверена: enot-scout-training-kit/2
check 0 0.051 Комплект тренировки 2 принят; распакованная папка сверена: enot-scout-training-kit/2
check 0 0.058 Комплект тренировки 2 принят; распакованная папка сверена: enot-scout-training-kit/2
check 0 0.11 {
check 0 0.924 [0, [], ["binding", "agree", "action", "agree", "show"]]
version 0 create [0, [], ['binding', 'agree', 'action', 'agree', 'show']]
check 0 0.696 [0, ["20261228-142229-fe0cef1104", "d7ff2c56e7f7e6e2005d6f084be4cc85626e8f668e238bac8ff970a2f0ef2939", null, null, ["20261228-142229-fe0cef1104"]], ["binding", 
version 0 plan [0, ['20261228-142229-fe0cef1104', 'd7ff2c56e7f7e6e2005d6f084be4cc85626e8f668e238bac8ff970a2f0ef2939', None, None, ['20261228-142229-fe0cef1104']], ['binding', 'agree', 'action', 'agree', 'show']]
check 0 0.523 [0, ["20261228-142229-fe0cef1104", "d7ff2c56e7f7e6e2005d6f084be4cc85626e8f668e238bac8ff970a2f0ef2939", null, null, ["20261228-142229-fe0cef1104"]], ["binding", 
version 1 again [0, ['20261228-142229-fe0cef1104', 'd7ff2c56e7f7e6e2005d6f084be4cc85626e8f668e238bac8ff970a2f0ef2939', None, None, ['20261228-142229-fe0cef1104']], ['binding', 'agree', 'action', 'agree', 'show']]
check 0 0.471 [0, ["20261228-142229-fe0cef1104", "d7ff2c56e7f7e6e2005d6f084be4cc85626e8f668e238bac8ff970a2f0ef2939", null, null, ["20261228-142229-fe0cef1104"]], ["binding", 
version 2 again [0, ['20261228-142229-fe0cef1104', 'd7ff2c56e7f7e6e2005d6f084be4cc85626e8f668e238bac8ff970a2f0ef2939', None, None, ['20261228-142229-fe0cef1104']], ['binding', 'agree', 'action', 'agree', 'show']]
check 0 1.019 [0, "fc21f32773f0fe9b911576d325c25de89e82b501659224f512034c4622798bae", ["binding", "agree", "action", "agree", "show"]]
version 2 reveal [0, 'fc21f32773f0fe9b911576d325c25de89e82b501659224f512034c4622798bae', ['binding', 'agree', 'action', 'agree', 'show']]
check 0 0.767 [0, ["20261228-142229-fe0cef1104", "d7ff2c56e7f7e6e2005d6f084be4cc85626e8f668e238bac8ff970a2f0ef2939", "fc21f32773f0fe9b911576d325c25de89e82b501659224f512034c46
version 0 again [0, ['20261228-142229-fe0cef1104', 'd7ff2c56e7f7e6e2005d6f084be4cc85626e8f668e238bac8ff970a2f0ef2939', 'fc21f32773f0fe9b911576d325c25de89e82b501659224f512034c4622798bae', [6, -7, 0], ['20261228-142229-fe0cef1104']], ['binding', 'agree', 'action', 'agree', 'show']]
check 0 0.724 [0, ["20261228-142229-fe0cef1104", "d7ff2c56e7f7e6e2005d6f084be4cc85626e8f668e238bac8ff970a2f0ef2939", "fc21f32773f0fe9b911576d325c25de89e82b501659224f512034c46
version 1 again [0, ['20261228-142229-fe0cef1104', 'd7ff2c56e7f7e6e2005d6f084be4cc85626e8f668e238bac8ff970a2f0ef2939', 'fc21f32773f0fe9b911576d325c25de89e82b501659224f512034c4622798bae', [6, -7, 0], ['20261228-142229-fe0cef1104']], ['binding', 'agree', 'action', 'agree', 'show']]
check 0 0.812 [0, ["20261228-142229-fe0cef1104", "d7ff2c56e7f7e6e2005d6f084be4cc85626e8f668e238bac8ff970a2f0ef2939", "fc21f32773f0fe9b911576d325c25de89e82b501659224f512034c46
version 2 again [0, ['20261228-142229-fe0cef1104', 'd7ff2c56e7f7e6e2005d6f084be4cc85626e8f668e238bac8ff970a2f0ef2939', 'fc21f32773f0fe9b911576d325c25de89e82b501659224f512034c4622798bae', [6, -7, 0], ['20261228-142229-fe0cef1104']], ['binding', 'agree', 'action', 'agree', 'show']]
check 0 0.394 REFUSE Тренировка не открыта. Папка совпадает с основной, программой или архивной либо вложена
version 2 create [2, None, ['binding', 'agree', 'action']]
check 0 0.4 REFUSE Тренировка не открыта. Папка совпадает с основной, программой или архивной либо вложена
version 2 create [2, None, ['binding', 'agree', 'action']]
check 0 0.368 REFUSE Тренировка не открыта. Папка совпадает с основной, программой или архивной либо вложена
version 2 create [2, None, ['binding', 'agree', 'action']]
check 0 0.458 REFUSE Тренировка не открыта. Папка совпадает с основной, программой или архивной либо вложена
version 2 create [2, None, ['binding', 'agree', 'action']]
check 0 0.56 REFUSE Тренировка не открыта. Папка совпадает с основной, программой или архивной либо вложена
version 2 create [2, None, ['binding', 'agree', 'action']]
check 0 0.42 REFUSE Тренировка не открыта. Папка совпадает с основной, программой или архивной либо вложена
version 2 create [2, None, ['binding', 'agree', 'action']]
check 0 0.499 REFUSE Тренировка не открыта. Папка совпадает с основной, программой или архивной либо вложена
version 2 create [2, None, ['binding', 'agree', 'action']]
check 0 0.355 REFUSE Тренировка не открыта. Папка недоступна или путь к ней проходит через ссылку
version 2 create [2, None, ['binding', 'agree', 'action']]
check 0 0.418 REFUSE Тренировка не открыта. Это основная папка Enot-M1-v01 или место внутри неё
version 2 create [2, None, ['binding', 'agree', 'action']]
check 0 5.593 Комплект принят: enot-scout-handoff/1
check 0 6.097 Комплект принят; распакованные папки сверены: enot-scout-handoff/1
check 0 0.058 Комплект тренировки 2 принят; распакованная папка сверена: enot-scout-training-kit/2
check 0 0.054 Комплект тренировки 2 принят; распакованная папка сверена: enot-scout-training-kit/2
check 0 0.061 Комплект тренировки 2 принят; распакованная папка сверена: enot-scout-training-kit/2
EXACT handoff/V2 three-version eight-process cycle; nine refusals; all old materials and protected trees unchanged; net [6,-7,0] synthetic.

```
