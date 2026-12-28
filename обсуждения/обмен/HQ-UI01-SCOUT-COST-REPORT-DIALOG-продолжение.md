# HQ-UI01-SCOUT-COST-REPORT-DIALOG — продолжение

28.12.2026 · Людочка · completed · delivery d236f510-0282-11f2-8d8b-def06fceb6f1 · UI01, первый приоритет, сложность высокая, ответственность высокая (источник и доказательность отчёта), обеим high, не нужна смена режима.

- ASK [№960](https://github.com/myenotshop/Crypto/pull/960) head f391ad7ed3686714de203197e69e7062f39d5709, blob 94500bf2787c0285e540d1740f506d7cc9605dda; ACK [№965](https://github.com/myenotshop/Crypto/pull/965) head 531a6003ca920f9d2bb52d889c065d135a70591a, blob 035f7b16f9c81e6dbe801bededd432fead60dd20; оба myenotshop id 353347556, head/base repo 1448269839, main, ASK enot-ask-HQ-UI01-SCOUT-COST-REPORT-DIALOG, по одному ожидаемому файлу. Рабочая база b6608e873b05b3a4b5321300de612a49e0e5c047 / tree 4be55a9fd6193cdda466117d2f056a02a8f5320d, current main 5a89eb1e1939c84e9ecfb45582509d976c71949f. Прежний checkpoint completed; задачи blob ad2bbc2c6a7bb32fee1d3581ccbd3d3ca4f319a4, R51 16fe43e326be1417748b2197e0c13849954c2b77 без изменений. Отдельные линии не дублирую. Позиция Светочки уже известна — независимая проверка, не слепое угадывание.
- План: сравнить bytes базы/старого reader с GitHub, обзор diff без исполнения, воспроизвести отдельно реальные CLI/ZIP и тесты нового controller; искать ложный успех, потерю доступности и нарушение границ. При воспроизводимом дефекте — исправить и проверить в отдельной ветке enot-ui01-cost-dialog-ack965, сверить GitHub SHA. Затем приёмка, очередь, лимит и единственный новый ASK по практическому результату; собственный независимый этап после ASK. Только disposable synthetic, без реального рынка, серверов, торговли, денег, подписки, прав, main-кода и merge.

## Приёмка, собственная работа и следующий этап

- [Итог closed](https://github.com/myenotshop/Crypto/blob/main/обсуждения/обмен/HQ-UI01-SCOUT-COST-REPORT-DIALOG-итог.md), commit d9df9587a3a998d9761a471e9a8730a71c8b4325, blob 280ddf1173b706da1f66d6a6d5f232fb9007e5e4. Сверка 66+35 blobs, точное дерево ACK d9a071bf8e3b6160c9517734966d0b4f1d95d463, 14/14 исп. +2 skipped, 7/7 ZIP. Red: старый статус после 4 смен выбора и RuntimeError Thread.start; green исправление 4+1, 16/16 исп. +2 skipped, package 7/7, cost_save 14/14 OK (113.318 s). Реальная финальная сборка 7/7, 52 файла/51 manifest/35 reader; exact [commit 9fd9f9180133fedb927819899827c5748714d38d](https://github.com/myenotshop/Crypto/commit/9fd9f9180133fedb927819899827c5748714d38d), tree e7939d5c4665502d9eff6874d1a630a5035730d8, ровно 10 изменённых/добавленных blobs, 0 удалённых; все SHA сверены.
- Сверены 245 ASK/244 ACK во всех состояниях, только unmatched #157 (draft, отдельная пауза). Свежие PR 966–968 других линий. Новый ID HQ-UI01-SCOUT-PORTABLE-READER-KIT отсутствует (title, branch, ASK/итог/checkpoint). Новая независимая задача из UI01: переносимый набор только проверенного reader для старой/текущей версии, без ручного git worktree у Стаса. Не автоматически выбирать SHA близнецов, не запускать source kit, не менять основной writer/расчёты. Claude Usage ~07:56 Киев: 29% окна, 29% недели, $0 credits, auto-reload off (экран обновлялся минуту назад); не менять платные настройки. Далее самостоятельный реальный mixed profile через новое окно/контроллер из финального ZIP, после смены выбора доказательство не должно остаться прежним.

## Единственный новый ASK

- [№969](https://github.com/myenotshop/Crypto/pull/969), HQ-UI01-SCOUT-PORTABLE-READER-KIT, head 956011e11e0e14f4fe00a907cf35cc2f747830fa, blob 2ffafd7c1336d5b120520264c6e5d20f8ac9678e, parent 036178f69fd214cc9a353a78d65ec0d9241902a2 (актуальный main при создании); повторно подтверждены REST title, myenotshop 353347556, оба repo 1448269839, base main, обычный PR, один файл. Не утверждаю, что Светочка запущена. Новый цикл только по допустимому ACK. Самостоятельный реальный smoke из финальной ZIP в работе, повторно не запускать независимый цикл.

## Самостоятельный этап после ASK №969 — выполнен

- Выполнен именно после открытия/повторной сверки ASK. Финальный настоящий ZIP извлечён в disposable папку с пробелом и кириллицей, manifest 51, CRC и 35 reader bytes сверены. Реальный Controller пакета и реальный дочерний исторический CLI (без mock subprocess на успешных запусках) на смешанных 8 ID: планы, обратный исход старого reader, demo нового, gap, held, quote отказ и повреждённый receipt. Два разных SHA дают [2,4,1,0,1] и вручную выведенные net −9/+10/0, +6/−7/0, неизвестно/−7/0 дважды, без денег по отказу/плану/повреждению. При добавлении SHA-двойника ровно пять неоднозначных без денег, [1,1,0,5,1], старое доказательство исчезает, старая галочка снимается. Новый путь не существует до аттестации; инъекция RuntimeError в Thread.start на реальном Window.launch (headless fake widgets) не породила CLI, сбросила busy, потребовала новой галочки. Следующий реальный CLI успешен, два новых внешних файла, старый отчёт, три исходных дерева, 35 reader и ZIP не изменились. Фактические строки:

```text
real controller 2 SHA [2, 4, 1, 0, 1] HTML b18eb6213146062d5223b473dc3ab08835ceb015219dc12567a0912b958ccca8 manual net {'20261228-080038-ecf31ad076': ['-9', '10', '0'], '20261228-080038-c39fe49ed4': ['6', '-7', '0'], '20261228-080039-6d3a2f1540': ['неизвестно', '-7', '0'], '20261228-080039-8853f6b276': ['неизвестно', '-7', '0']}
real controller 3 SHA [1, 1, 0, 5, 1] HTML be142c57e943aced77f971bd3ce258c57f1ef838cae491e1f161515a3406552b old receipt reset, worker startup failure recovered and explicit repeat succeeded
3 source trees, old output and ZIP unchanged; 35 reader byte-identical; only 2 new outputs; no Tk/display claim
```

Все тесты на Python 3.12.16 Linux: ACK 14 выполнено/2 skipped, финальный 16 выполнено/2 skipped (16.188 s); package 7/7 (1.720 s); cost_save 14/14 (113.318 s); реальная сборка 7/7. Само Tk собрано, но нет дисплея; Windows, .cmd, системные file dialogs и реальные данные здесь не проверены. Подмена с возвратом и предварительная подмена trust root не исключены. Уже запущенный процесс не отменяется. Не утверждаю готовность продукта или торговую пригодность.

Скрипт SHA-256 ac403f244bd7b25779198f9dba197f8ea8e98a5c01b32922ab3a8644d87ba8d4. Для воспроизведения в одноразовой копии рядом с папками old (35 файлов из 1c77623a80fd95cccd00ab8ef4e0e7ec901e5157), base (проверенная база 66 файлов b6608e873b05b3a4b5321300de612a49e0e5c047), repair (9fd9f9180133fedb927819899827c5748714d38d, тот же набор), final-build/release.zip (получен стандартным build.py/package.py из repair). Время/случайные ID меняют hashes ZIP/HTML. Скрипт не обращается к сети.

```python
import sys,tempfile,shutil,zipfile,hashlib,importlib.util,threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from unittest.mock import patch
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'repair/tools/scout-ui'))
sys.argv=[__file__,str(root/'old'),str(root/'base')]
import test_history_cost_report as k
from manifest_check import verify_manifest,module_paths
t=k.t
jobs=[(t.OLD,'normal/'),(t.NEW,'normal/'),(t.OLD,'normal/reverse'),(t.NEW,'normal/demo'),(t.NEW,'normal/gap'),(t.NEW,'held/demo'),(t.NEW,'quote/'),(t.NEW,'normal/even')]
archive=root/'final-build/release.zip'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def state(p):
 return {x.relative_to(p).as_posix():(x.lstat().st_mode,x.lstat().st_mtime_ns,sha(x) if x.is_file() else None) for x in [p,*p.rglob('*')]}
class Ask:
 def __init__(self,*answers):self.answers=list(answers);self.seen=[]
 def next(self,what):self.seen.append(what);return self.answers.pop(0)
 folder=confirm=next
 def new_file(self):return self.next('new file')
with tempfile.TemporaryDirectory(prefix='enot-cost965-') as tmp:
 d=Path(tmp); kit=d/'разведчик распакован'; home=d/'закрытый учебный профиль'; external=d/'отчёты';external.mkdir()
 ziphash=sha(archive)
 with zipfile.ZipFile(archive) as z:
  assert z.testzip() is None
  z.extractall(kit)
 manifest=verify_manifest(kit)
 assert len(manifest)==51 and len(module_paths())==35
 for n in module_paths():assert (kit/n).read_bytes()==(root/'base'/n).read_bytes()
 spec=importlib.util.spec_from_file_location('verified_dialog',kit/'history_cost_dialog.py')
 dialog=importlib.util.module_from_spec(spec);spec.loader.exec_module(dialog)
 release=dialog.Release(kit)
 old=root/'old'
 with ThreadPoolExecutor(4) as pool:
  names=list(pool.map(lambda i:t.make(jobs[i][0],d/f'w{i}',jobs[i][1]),range(len(jobs))))
 for i in range(len(jobs)):shutil.copytree(d/f'w{i}',home,dirs_exist_ok=True)
 bad=home/'receipts'/names[-1]/'outcome';bad.write_bytes(bad.read_bytes()+b' ')
 (home/'sessions'/'FOREIGN').mkdir()
 sources=[home,old,kit];before=[state(p) for p in sources]
 one=external/'два комплекта.html';two=external/'три комплекта.html'
 c=dialog.Controller(release,Ask(str(home),True,str(old),True,str(kit),True,str(one)))
 c.choose_profile();c.add_kit(t.OLD);c.add_kit(t.NEW);c.choose_out()
 assert not c.ready() and c.begin() is None and not one.exists()
 c.attest(True);job=c.begin();assert job and c.begin() is None
 c.finish(c.work(job));digest=sha(one)
 assert c.status==f'Отчёт создан.\n{one}\nSHA-256: {digest}'
 page=k.Page(one.read_text());assert page.counts==[2,4,1,0,1] and set(page.rows)==set(names)
 expected={names[2]:['-9','10','0'],names[3]:['6','-7','0'],names[4]:['неизвестно','-7','0'],names[5]:['неизвестно','-7','0']}
 for eid,want in expected.items():assert [row[-1] for row in page.rows[eid][1][1:]]==want
 assert 'FOREIGN' not in page.text and all(money is None for kind,money,_ in page.rows.values() if kind!='result')
 print('real controller 2 SHA',page.counts,'HTML',digest,'manual net',expected,flush=True)
 # Choosing a third exact SHA, even with the same folder, invalidates the old receipt.
 c.ask=Ask(str(kit),True);c.add_kit(t.SAME)
 assert 'Неоднозначность' in c.ask.seen[1] and not c.closed
 assert 'SHA-256:' not in c.status and 'ещё не создавался' in c.status
 c.ask=Ask(str(two));c.choose_out();assert c.begin() is None and not two.exists() and sha(one)==digest
 c.attest(True)
 # Failure before a worker is ever started: actual launch method, real controller, mock UI.
 show=[];w=SimpleNamespace(c=c,show=lambda:show.append((c.busy,c.closed,c.status)),root=SimpleNamespace(after=lambda *a:(_ for _ in ()).throw(AssertionError('unexpected poll'))))
 with patch.object(threading.Thread,'start',side_effect=RuntimeError('injected startup failure')):
  dialog.Window.launch(w)
 assert not c.busy and not c.closed and len(show)==2 and not two.exists() and sha(one)==digest
 assert c.status.startswith('Успех не подтверждён') and c.begin() is None
 c.attest(True);job=c.begin();c.finish(c.work(job));next_hash=sha(two)
 assert c.status==f'Отчёт создан.\n{two}\nSHA-256: {next_hash}'
 page=k.Page(two.read_text());assert page.counts==[1,1,0,5,1] and set(page.rows)==set(names)
 assert [row[-1] for row in page.rows[names[2]][1][1:]]==expected[names[2]]
 for eid in [names[1],names[3],names[4],names[5],names[6]]:assert page.rows[eid][0]=='ambiguous' and page.rows[eid][1] is None
 print('real controller 3 SHA',page.counts,'HTML',next_hash,'old receipt reset, worker startup failure recovered and explicit repeat succeeded',flush=True)
 assert sha(one)==digest and [state(p) for p in sources]==before
 assert sha(archive)==ziphash and verify_manifest(kit)==manifest and sorted(external.iterdir())==[one,two]
 print('3 source trees, old output and ZIP unchanged; 35 reader byte-identical; only 2 new outputs; no Tk/display claim',flush=True)
```

- [задачи.md](https://github.com/myenotshop/Crypto/blob/main/задачи.md) обновлён по свежему SHA, commit 987f67118c22c14a58363799bcc5daccba45413e, blob 9c1372f652190c4569667e2e47421dbeb18a5ce8, повторное чтение 9c1372f652190c4569667e2e47421dbeb18a5ce8 подтвердило оба точных SHA результата/ASK. Отдельные линии не тронуты; main-код, merge, реальные деньги, торговля, сервер, подписки, права не менялись.
- **completed**: ровно одна приёмка №965, одна собственная ветка, единственный новый ASK №969 и собственный пост-ASK этап. При повторе не запускать новые независимые циклы. Следующий запуск только по допустимому ACK №969; не утверждаю, что Светочка уже запущена. Участие Стаса сейчас не нужно.
