"""Exact selected fragments within complete immutable records; review by a reader still required."""
import json,sys
from pathlib import Path
if not __debug__:raise RuntimeError()
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bundle import pin,address
ref=pin(sys.argv[1])
tests=[
(248,'A','последующее снижение ниже'),(248,'B','если цена потом ушла ниже'),
(249,'A','последующий возврат цены ниже CONF'),(249,'B','когда последующее закрытие ниже'),
(251,'A','Последующий уход цены ниже'),
(294,'A','Не доказано, что одного повышенного минимума достаточно'),
(294,'B','обязателен ли рост обоих'),
(347,'A','ещё одна чёрная и белая'),(350,'B','полностью сформированные чёрная и белая'),
(356,'B','Ключевое условие — именно количество'),(358,'B','важно именно количество свечей'),
(108,'A','телами минимум трёх свечей'),(108,'B','мінімум трьох свічок'),
(330,'A','Не установлено, какой именно зелёный HL')]
def match(r,needle):
    return [k for k in ('observations','rules','gaps') if needle in r[k]]
for n,s,needle in tests:
    key=address(ref,s,n)[-1]
    record=json.loads(ref[key])
    hits=match(record['reply'],needle)
    assert hits and not match(record['reply'],needle+'[not quoted]')
    print(n,s,key[1],','.join(hits),record['output'][:16])
print('1-based exact partial quotes only; no automated meaning checks')
