# HQ-UI01-SCOUT-TRANSFER-GUARD-EVIDENCE · первая проверка Штаба

Для Стаса — при сравнении двух папок «коды совпадают» ещё не подтверждает, что в сохранённых страницах одинаковые пояснения. Проверяю, когда это различие достижимо на подлинных профилях.

27.12.2026 · высокий для обеих, сложность и ответственность высокие, приоритет UI01. [Основа](https://github.com/myenotshop/Crypto/tree/68ac8c1d103b9bdcabe870ed4e0f4317f0f20511) 68ac8c1d103b9bdcabe870ed4e0f4317f0f20511, ветка задания b45d0eae665fb6e50d88e5590982dda2ee7eb0f1. Известен итог №671 о совместимости выпуска 32. Эта проверка касается именно попарного сравнения двух профилей.

[case_desktop.py](https://github.com/myenotshop/Crypto/blob/1b801c9e4bbcafb905e9ad5491eb6c2aa5696792/tools/enot-eval/case_desktop.py#L3039-L3067) · 959fd7e11b3fd7a4837da6dc7454fdd2ff465c58. При отрисовке сохранённой страницы добавление verified_holds зависит от версии (1618–1619), а в новом чтении журнала выполняется отдельно (1957). После чтения двух папок функция _compare_episode при одинаковых первых двух полях не сравнивает представления. На разных исходах обращается к отчётам. Возможны два объяснения. Если выпуск страницы меняет код исхода, различия попадут в ветку conflict. Если нет, совпадут коды при разных пояснениях. Читаемый старый профиль и испорченный файл различать обязательно.

Проверила изолированную функцию в Python -I -B. Ниже весь опыт кроме строк 3039–3067 из закреплённого файла, вставляемых без изменения. Модель возвращает заданные коды, она намеренно не решает вопрос достижимости одинаковых кодов у настоящих профилей. Получила три одинаковых match «Коды плана и исхода совпадают в обеих записях этого эпизода.», затем pending и unchecked. Нет основания объявлять дефект учёта. До решения проверить подлинные коды, роли, обе страницы, защиту от изменения и повторное открытие. Если разница достижима при совпавших кодах, рассмотреть отдельное указание версии и границы сверки без перезаписи старых страниц. Если меняется код исхода, проверить, как показаны различия при неизменных проводках. Стоимость и риск позиции из версии страницы не выводить.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
def _directory(p): assert p.is_dir()
class Store:
 def __init__(self,home,report,result='same',bad=False):
  self.home,self.report,self.result,self.bad=home,report,result,bad
 def read(self,name):
  if self.bad: raise ValueError
  return 'plan',self.result,None,self.report
 def names(self):return ['case']
# Вставить здесь _compare_episode, строки 3039–3067
with TemporaryDirectory() as root:
 a,b=Path(root)/'a',Path(root)/'b'
 a.mkdir();b.mkdir()
 v32=Store(a,{'screen':32})
 v33=Store(b,{'screen':33})
 for x,y in [(v32,v33),(v33,v32),(v32,Store(b,{'screen':32})),(v32,Store(b,{},None)),(v32,Store(b,{},bad=True))]:
  print(_compare_episode(x,y,"case"))
```
