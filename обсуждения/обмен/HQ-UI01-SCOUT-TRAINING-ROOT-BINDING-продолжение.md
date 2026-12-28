# HQ-UI01-SCOUT-TRAINING-ROOT-BINDING · единственная точка продолжения

Статус: completed · 28.12.2026 · delivery 5a4c242e-02b1-11f2-9c0b-cdc21ea50b3b.

ASK [#1088](https://github.com/myenotshop/Crypto/pull/1088), head cd5365a310d378c8587ba8ffdc256bbd47e6922e. ACK [#1090](https://github.com/myenotshop/Crypto/pull/1090), head 3464ade6b39cec2238fafe4b70908723fa0af009, blob ff202f84509806392467407bbc4f8675c92dc656. Кандидат 9b924811f7e0862caf4f30fad7600f4ed12564e7 от 14b8e648bec44a383d49363d7a59a130e98b4afe. Main при старте 54c8ac1a019b2c6840b3991535d807fab792fdf9. Репо private #1448269839, автор обеих #353347556. R51 лаборатории 16fe43e326be1417748b2197e0c13849954c2b77.

План (первый приоритет UI01, High): сверить дерево и байты, независимо воспроизвести тесты кандидата и проверить границу доверия до исполнения launcher, карту и фактические прежние ZIP. Если выявлен воспроизводимый риск, исправить отдельно и проверить red/green, сохранить точный результат. Не встраивать непроверенную привязку в готовый пользовательский запуск. После приёмки и сверки всей очереди выбрать один новый независимый шаг, если нет активного ASK и подтверждена возможность без доплат; не дублировать ручную EVAL02 и учебные линии. Только синтетика, main-код неизменен, PR не сливать.

Приёмка [итог](./HQ-UI01-SCOUT-TRAINING-ROOT-BINDING-итог.md) closed, blob 34b825d6fe24b7fd4897251d6f04cc4e7d60115f, commit 046f32f3a663a1b064372f4c560466d29a2830a2. Исправленная отдельная ветка [6372d1f5d24224abb36534709f680112fe06f2fc](https://github.com/myenotshop/Crypto/commit/6372d1f5d24224abb36534709f680112fe06f2fc), tree 07f15f06775e77473aefd400731c1f8a8c6782f4, 20/20 на обеих версиях Python, настоящий прежний handoff и пять процессов на синтетике. Пять контрпримеров устранены; новый пользовательский ZIP пока не готов.

13:34 Киев: перечитано 1092 PR во всех состояниях (257 ASK / 256 ACK), единственный непарный #157 — старый отложенный draft. Новых дублей не найдено, исходный предыдущий ACK принят. Свежая [Usage](https://claude.ai/settings/usage) 35% окна/44% недели, $0 credits, auto-reload off, $10.72/$40; без Fast. Следующий единственный [ASK №1094](https://github.com/myenotshop/Crypto/pull/1094) HQ-UI01-SCOUT-TRAINING-BOUND-KIT, head 014063374e11953531d2aacac1f2a06f39e34a95, blob 7238ee05b8b8b300094325fcbe0bdaf437911aa7, parent 046f32f3a663a1b064372f4c560466d29a2830a2. Main продвинулся документами параллельно между созданием ветки и PR, base main подтверждён. Следующая независимая проверка после отправки: совместимость перемещённой **целой** проверенной раскладки с ранее созданным профилем после полного перезапуска; не реализация нового комплекта. Старт Светочки не утверждается до подтверждённого события.

## После нового ASK · самостоятельная проверка переноса целой раскладки

Python 3.12.16, отдельная проверенная копия 6372d1f5d24224abb36534709f680112fe06f2fc, synthetic. Новый профиль создан вне общего корня, сохранён план до раскрытия. Целый корень с архивом/распаковкой/комплектом переименован; старый заявленный путь отказал до диалога, новый корректный путь повторно прочитал прежний план без изменения. Затем явное раскрытие и повторное чтение с тем же ID. Перемещение одного комплекта отдельно и неверный SHA отказали до диалога, профиль и исправная перенесённая раскладка неизменны. 1/1 OK. Это не доказательство произвольного переноса отдельных частей, Windows или работы при конкурирующей записи. Исходник самостоятельного теста ниже (путь к проверенной копии заменить на соответствующий workspace):

```python
"""Independent after-ASK restart/relocation proof, no new launcher code."""
import pathlib,sys,unittest,shutil,hashlib
P=pathlib.Path
sys.path.insert(0,str(P('root1090/fixed/tools/scout-ui').resolve()))
import test_training_bind as t
import training_start as s
import training_bind as b
from test_training_kit import tree
class Move(t.Bind):
 def test_relocate_whole_root_and_resume_profile(self):
  root=self.delivery('Enot')
  profile=self.work/'Training'
  def go(root,step,folder=profile,name='-'):
   return self.bound(root/'train',root,step,folder,name)[0]
  assert go(root,'create')==[0,[],['action','agree','show']]
  opened=go(root,'plan')[1]
  name,pin,res,rep,names=opened
  assert (res,rep,names)==(None,None,[name])
  before=tree(profile)
  moved=self.work/'MovedEntireDelivery'
  root.rename(moved)
  unchanged=tree(moved)
  assert go(root,'again',name=name)==[2,None,[]]
  assert tree(profile)==before
  assert go(moved,'again',name=name)[1]==[name,pin,None,None,[name]]
  assert tree(profile)==before
  result=go(moved,'reveal',name=name)[1]
  after=tree(profile)
  assert go(moved,'again',name=name)[1]==[name,pin,result,[6,-7,0],[name]]
  assert tree(profile)==after and tree(moved)==unchanged
  # Moved only training kit: map must not infer old parts' new locations.
  separate=self.work/'KitOnly';separate.mkdir();shutil.copytree(moved/'train',separate/'train')
  (code,out,asked),msg=self.bound(separate/'train',moved,'again',profile,name)
  assert (code,out,asked)==(2,None,[]) and tree(profile)==after
  (code,out,asked),msg=self.bound(moved/'train',moved,'again',profile,name,number='0'*64)
  assert (code,out,asked)==(2,None,[]) and tree(profile)==after
  print('ID',name,'plan',pin,'reveal',result,'net',[6,-7,0], 'stale/moved-only/wrong-sha refused; profile and moved parts unchanged')
if __name__=='__main__':unittest.main()
```

```text
.
----------------------------------------------------------------------
Ran 1 test in 5.114s

OK
ID 20261228-133510-1429900e40 plan e8d794859f4d0c81c63e073999e926ca69a7d1dfed666b5f5665d981d63aa94e reveal 365baab13033cb95834251b3fb1af19247f104050816b1a0043d36be187b57a2 net [6, -7, 0] stale/moved-only/wrong-sha refused; profile and moved parts unchanged
```

Цикл №1090 завершён; следующий допустимый запуск только по подтверждённому ответу на №1094. Обычный прежний startup не является новым защищённым комплектом. Новые ASK в этом цикле не отправлять.
