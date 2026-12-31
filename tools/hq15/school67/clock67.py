"""A historical observation is released only when its last input has arrived."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'school65'))
from prices import check
from terms import delta

def period(minute,a,b,prev,scale=15):
    if type(minute)!=int or type(scale)!=int or minute<=0 or scale<=0:raise ValueError('clock')
    if prev is not None and (type(prev)!=int or prev not in (-1,0,1)):raise ValueError('prev')
    age=1+(minute-1)%scale
    observed=delta(a,b)
    done=age==scale
    return [observed if done else prev,observed,age,done]

def observe(prefix):
    # Input is only the prefix delivered to the student, ordered in UTC.
    check(prefix,60)
    count=len(prefix)
    if count%5:raise ValueError('incomplete M5 input')
    result={}
    for width in (1,3,5,15,60):
        i=((count-1)//width)*width
        prev=delta(prefix[i-width][1],prefix[i-1][4]) if i else None
        row=period(count,prefix[i][1],prefix[-1][4],prev,width)
        result[str(width)]=row if width>=15 else row[0]
    return dict(at=prefix[-1][0]+60,observed=result,trend=None,correction=None,reason='price_change_only')
if __name__=='__main__':
    for line in sys.stdin:
        action,data=json.loads(line)
        if action=='period':ans=period(*data)
        elif action=='observe':ans=observe(data)
        else:raise ValueError('task')
        print(json.dumps(ans,separators=(',',':')),flush=True)
