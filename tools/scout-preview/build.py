"""Открытое упражнение. Python 3.11+, из каталога этого файла.
Поместите рядом tools/ai02/enot.py из a93518a1b197c4563140f1962160961322414bde
и запустите python build.py без -O. Итоговый HTML автономен и содержит оба пути.
"""
from hashlib import sha256
from pathlib import Path
if not __debug__ or sha256(Path("enot.py").read_bytes()).hexdigest() != "d40bac78ed5a66e66ba0352f2314ec1e180bbfa6aaa3f5820998524d86674720":
    raise SystemExit("Проверьте версию enot.py, окончания строк LF и режим запуска")

import json
from enot import decide
# 0.10 per tick. Earlier position exists at slot 10. No order is inferred from a mark.
base=[(971,979,965,976),(976,984,972,981),(981,986,977,979),(979,987,975,984),
(984,993,981,990),(990,996,985,991),(991,997,985,988),(988,998,986,995),
(995,1001,993,999),(999,1003,997,1000),(1000,1007,998,1005),(1005,1012,1002,1010),
(1010,1020,1009,1016),(1016,1017,1007,1010),(1010,1012,1004,1007),(1007,1015,1006,1013),
(1013,1019,1011,1017),(1017,1018,1008,1010)]
paths=[[(1010,1016,1005,1014),(1014,1022,1012,1021),(1021,1024,1016,1018),(1018,1027,1017,1026),(1026,1030,1025,1030)],
[(1010,1014,1001,1004),(1004,1006,996,999),(999,1005,997,1002),(1002,1004,993,995),(995,998,990,990)]]
def rows(bars):
    return [dict(stream='SIM/M1',end=i,received=i,final=True,o=o,h=h,l=l,c=c) for i,(o,h,l,c) in enumerate(bars,1)]
def calc(bars,t,missing=False):
    return decide([r for r in rows(bars) if not missing or r['end']!=16],t,len(bars),2)
trace={}
for t in (17,18):
    for miss in (False,True):
        item=calc(base,t,miss)
        for ext in paths: assert calc(base+ext,t,miss)==item
        trace[str(t)+str(int(miss))]=item
        print(t,miss,item['action'],item['sides'].get('h',{}).get('comparisons'),item['issues'])
assert [v['action'] for v in trace.values()]==['wait','abstain','mark','abstain']
assert trace['180']['sides']['h']['comparisons'][0]['state']=='pair'
def result(bars):
    for i,(_,h,l,c) in enumerate(bars[10:],11):
        assert not(h>=1030 and l<=990)
        if h>=1030 or l<=990:
            return (i,h>=1030 and 1030 or 990)
    return None
assert result(base)==None
assert [result(base+e) for e in paths]==[(23,1030),(23,990)]
data={'base':base,'paths':paths,'trace':trace}
if __name__ == '__main__':
    html=Path('screen.in').read_text(encoding='utf-8').replace('@@DATA@@',json.dumps(data,ensure_ascii=False,separators=(',',':')))
    Path('Enot_0.1_Dva_ishoda.html').write_text(html, encoding="utf-8")
