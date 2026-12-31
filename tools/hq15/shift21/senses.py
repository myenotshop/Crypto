"""Reproduce selected text addresses, not semantic validation or listening."""
import json,sys,io,runpy,contextlib,re
from pathlib import Path
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    e=runpy.run_path(str(Path(__file__).with_name('linkage.py')))
c=e['c']
pattern=r'\b(?:фейк|фейков|винос|пробі[гй]|девіац|свіп|рейд)\w*'
print('SRT lexical matches only',[(n,x[0]) for n,(_,_,_,t) in c.items() if (x:=re.findall(pattern,t,re.I))])
tests=[
(2,'A','очень часто и ответ'),(2,'B','часто повторяющиеся или объёмные'),
(61,'B','Звук я не слышал'),(186,'B','даже после закріпу'),
(187,'B','то есть девиацией в боковике'),(196,'B','Пробой телом свечей'),
(198,'B','начала формировать движение'),(238,'B','логически вытекает'),
(239,'B','Неизвестно, как считать'),(267,'A','одной тенью'),
(268,'B','друга і третя свічка'),(280,'A','нижняя тень'),
(280,'B','лишь фитиль'),(281,'B','тело закрылось выше'),
(313,'B','вывод из слова'),(316,'B','Условие отмены выведено логически'),
(318,'A','поскольку цена не закрепилась'),(369,'A','требуют самостоятельной проверки'),
(372,'B','потому что там ціна торгувалася найдовше')]
for i,s,needle in tests:
    rec=e['address'](e['ref'],s,i)[-1]
    obj=json.loads(e['ref'][rec])
    keys=[k for k in ('rules','observations','gaps') if needle in obj['reply'][k]]
    assert keys,(i,s)
    print(i,s,rec[1],','.join(keys),obj['output'][:12])
for low,high in [(1152,1184),(1181,1194),(1222,1252),(1233,1252),(1576,1589),(1634,1643),(1783,1832),(1807,1824),(1807,1832),(2184,2206)]:
    print(low,high,'complete windows',[i for i,(a,b) in enumerate(e['spans'],1) if a<=low<=high<=b])
