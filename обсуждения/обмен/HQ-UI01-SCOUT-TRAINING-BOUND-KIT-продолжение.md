# HQ-UI01-SCOUT-TRAINING-BOUND-KIT · единственная точка продолжения

Статус: completed · 28.12.2026 · delivery 23d4bc32-02b4-11f2-84cd-d353ae8e4947.

ASK [#1094](https://github.com/myenotshop/Crypto/pull/1094), head 014063374e11953531d2aacac1f2a06f39e34a95, blob 7238ee05b8b8b300094325fcbe0bdaf437911aa7. ACK [#1098](https://github.com/myenotshop/Crypto/pull/1098), head 4cbc6b4183416d13384f971208021a87dad2edc9, blob 2bfa84179853fbcacd44c0fcb2e8ea1e0b169fcf. Кандидат 575cbf797b0810ee33ba41d0a347f805902e26a7 от 6372d1f5d24224abb36534709f680112fe06f2fc. Main на старте 0585212a69021e24bd0c610eaa0a712c34548d86. Репо private #1448269839, автор обеих #353347556.

План UI01, первый приоритет, High: независимо сверить точные деревья и файлы, 27 заявленных тестов; проверить отсутствие обходного входа, подмены и реальную ранее собранную раскладку. Воспроизводимые дефекты устранить в отдельной ветке; проверить совместимость старой и новой истории. После приёмки и повторной сверки всех ASK/ACK, задач и актуальной квоты — один новый содержательный ASK, только если есть независимый следующий шаг. Не дублировать EVAL02, учебные линии, аудит памяти, SCR-008. Main-код и действующие установки, реальные данные и деньги не трогать, PR не сливать.

Проверка и исправление опубликованы: [итог](HQ-UI01-SCOUT-TRAINING-BOUND-KIT-итог.md) commit 973c8fb3cc869e343aa1098df16ab75bc85ec364, blob 040c1f213937db18329b2fe64e9e757b77d96310; [исправление](https://github.com/myenotshop/Crypto/commit/a605cec74c00facf0b36518f4a199f8294fef1f4), branch enot-ui01-bound-kit-ack1098, tree f8921dd03affd6915b06eb6655dba6c5cdbd9a44. Original 27/27, repaired 30/30 × Python 3.12/3.13; exact prior handoff controlled isolated cycle, 9 path refusals, old checker OK. Подробности и пределы в итоге.

Перед обменом 13:56 Киев: [Usage](https://claude.ai/settings/usage) refresh, Last updated just now, окно 41%, неделя 44%, $0 доступных credits и Auto-reload off; Fast/покупки исключены. Все состояния 1101 PR, 258 предыдущих ASK, 257 ACK; только старый отложенный draft #157 без ACK, текущая рабочая пара принята. Новый ID не найден ни в PR, ни в файлах, ни в ветке. [ASK #1102](https://github.com/myenotshop/Crypto/pull/1102) единственный, open non-draft, head 5114a003a0dfa69278ed0ac22fa0dc1e6bd9ce5e, parent main на момент создания 601c57a47b779230b4dca60f16a0863a9beffaa8, blob 9c3d3dc60845f2a9123a3d233beddfe70a8aed10, один файл; GitHub проверен. Следующий независимый собственный шаг: cross-kit старый профиль → новый bound kit → обратно прежний bound entry, совпадение ID, pin, состояния и результата, без fallback. Не дублировать #1102; статус остаётся in_progress до этой проверки.

### Независимая проверка после отправки #1102 · 13:57 Киев

Проверила совместимость старой тренировочной истории с новым комплектом, не меняя историю/engine. 2 запуска: 3.12.16 и 3.13.5, по 1/1. В каждом 6 отдельных subprocess: старый bound developer entry create, plan; новый bound kit read без просмотра future и без записи; новый reveal; старый bound read; новый read. Один ID, тот же pin от момента планирования, один ожидаемый reveal, затем совершенно неизменные профиль/дерево передачи (включая inode/mtime/ctime и хеши); обычная временная home/Enot-M1-v01 не изменялась, временный runtime штатно удалён. Результаты synthetic net [6, -7, 0] совпали. Старый ZIP 031e9d3aec0ba2c3d5560d645c9c45197327cf3cf95d8355dedbf3547e2bc5ed, новый b1127228993ddb2250df23a11328eba61d040386544146d9f259357f1c1e2dd4; старый checker и новый check-unpacked OK. Не доказывает корреляцию с рынком, совместимость неизвестных профилей/версий, работу Windows или проверку актуальности привязки после открытия; последняя отдельно #1102. Это самостоятельная проверка, не ещё один ASK.

Воспроизведение на проверенной локальной копии a605cec74c00facf0b36518f4a199f8294fef1f4: сохранить ниже как post_compat.py вне репо, `python3 -B post_compat.py /isolated/source/tools/scout-ui`, аналогично python3.13; temporary HOME/USERPROFILE, никаких реальных профилей. SHA256 скрипта face2cd913fdb2b9d11a047343982e55722bbc5152fec80aaf059a8e6ab54349.

```python
"""Independent cross-kit check. Only synthetic fixtures and temporary HOME.
Run from isolated source tree:
  python3 -B post_compat.py /path/to/tools/scout-ui
"""
import json, subprocess, sys, unittest
from pathlib import Path
from hashlib import sha256
sys.path.insert(0, sys.argv.pop(1))
import test_training_kit2 as t
from test_training_bind import BOUND

class CrossKit(t.Kit2):
    def test_cross_version(self):
        root = self.delivery()
        oldzip = root / 'train.zip'
        code, log = t.tool('--out', oldzip, script='training_kit.py')
        self.assertEqual(code, 0, log)
        oldsha = sha256(oldzip.read_bytes()).hexdigest()
        done = subprocess.run([t.UNZIP, '-q', str(oldzip), '-d', str(root / 'train')], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        before = t.tree(root)
        homebefore = sorted(x.name for x in self.home.iterdir())
        folder = self.work / 'profile'
        def old(step, name='-'):
            args = [t.HERE/'training_bind.py', root/'train'/t.k1.LAUNCH, root, root/'k', root/'kit.zip',
                    self.handoff_sha, step, folder, name, '-']
            p = subprocess.run([sys.executable, '-I', '-B', '-c', BOUND, *map(str,args)], capture_output=True,text=True,cwd=self.work)
            self.assertEqual(p.returncode,0,p.stderr)
            code,out,asked=json.loads(p.stdout.splitlines()[-1])
            self.assertEqual((code,asked),(0,['action','agree','show']),p.stdout+p.stderr)
            return out
        def new(step, name='-'):
            (code,out,asked),log=self.run_kit(root,step,folder,name)
            self.assertEqual((code,asked),(0,['binding','agree','action','agree','show']), log)
            return out
        self.assertEqual(old('create'), [])
        n,pin,r,rep,names=old('plan')
        self.assertEqual([r,rep,names],[None,None,[n]])
        parked=t.tree(folder)
        self.assertEqual(new('again',n),[n,pin,None,None,[n]])
        self.assertEqual(t.tree(folder),parked,'read before disclosure changed profile')
        res=new('reveal',n)
        self.assertIsInstance(res,str)
        disclosed=t.tree(folder)
        self.assertEqual(old('again',n),[n,pin,res,[6,-7,0],[n]])
        self.assertEqual(t.tree(folder),disclosed,'old read changed revealed profile')
        self.assertEqual(new('again',n),[n,pin,res,[6,-7,0],[n]])
        self.assertEqual(t.tree(folder),disclosed,'new read changed revealed profile')
        self.assertEqual(t.tree(root),before)
        self.assertEqual(sorted(x.name for x in self.home.iterdir()),homebefore)
        self.assertEqual(t.tool('--check',oldzip,oldsha,script='training_kit.py')[0],0)
        self.assertEqual(t.tool('--check-unpacked',root/'train2.zip',self.sha,root/'train2')[0],0)
        print('CROSS old create/plan -> new read/reveal -> old read -> new read:',n,pin,res,[6,-7,0], 'unchanged roots; old/new ZIP:',oldsha,self.sha)

if __name__ == '__main__':
    unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite([CrossKit('test_cross_version')])).wasSuccessful() or sys.exit(1)
```

```text
test_cross_version (__main__.CrossKit.test_cross_version) ... ok

----------------------------------------------------------------------
Ran 1 test in 5.189s

OK
CROSS old create/plan -> new read/reveal -> old read -> new read: 20261228-135743-b08923d9a1 56c71421e9995cc598ff285db694d5061d5426c75cf89c60169e76e710108825 ccbe563ee3cd02207fc0597ac16676f8a25674c61b9d159aa1db35f6ddb04cc6 [6, -7, 0] unchanged roots; old/new ZIP: 031e9d3aec0ba2c3d5560d645c9c45197327cf3cf95d8355dedbf3547e2bc5ed b1127228993ddb2250df23a11328eba61d040386544146d9f259357f1c1e2dd4
test_cross_version (__main__.CrossKit.test_cross_version) ... ok

----------------------------------------------------------------------
Ran 1 test in 5.148s

OK
CROSS old create/plan -> new read/reveal -> old read -> new read: 20261228-135748-f37b468bf1 3b1bc0c88dd868d4ddcaff2f341299d75071bf26150a04211ef456fe11f96cc3 37cb9345726efeb03c62831ab6dd77853c33ce6c1094e2643d8b8ce0394c8204 [6, -7, 0] unchanged roots; old/new ZIP: 031e9d3aec0ba2c3d5560d645c9c45197327cf3cf95d8355dedbf3547e2bc5ed b1127228993ddb2250df23a11328eba61d040386544146d9f259357f1c1e2dd4
```

Статус цикла: **completed** — собственная публикация + одно новое задание + послеотправочная проверка выполнены. Следующая точка только ACK #1102 либо подтверждённый результат его соответствующего ASK; текущий webhook не повторять. Main-код/права/сервера/ордера не изменялись; PR не слиты. Установка/Windows не доказаны. Автозапуск не гарантируется без следующего фактического ACK.
