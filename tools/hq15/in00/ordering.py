"""Verify the tie, ordinary and reversed snapshot/decision order via decide."""
import runpy
from pathlib import Path
if not __debug__: raise RuntimeError('Assertions required')
scope=runpy.run_path(str(Path(__file__).with_name('boundary.py')))
src=scope['src']
compile_decide=scope['compile_decide']
yes=scope['yes']
no='incomplete market'
def observe(code,lag):
    at=1800000000000
    quote=dict(event_ms=at-10,available_ms=at,verified_ms=at,value=7)
    item=dict(symbol='X',inputs=dict(price=quote,oi=quote))
    snap=dict(mode='fixture',id='T',kind='snapshot',at_ms=at,candidates=[item])
    selected={'X':dict(status='complete',available_ms=at)}
    row=dict(decision_ms=at+lag,snapshot='T',symbols=['X'],selection=dict(selected=selected))
    try:compile_decide(code)('T','pin',dict(row=row,snapshot=snap))
    except scope['Passed']:return yes
    except ValueError as exc:return str(exc)
    raise AssertionError()
marker=b"snap['at_ms']<=d"
assert src.count(marker)==1
strict=src.replace(marker,b"snap['at_ms']<d")
removed=src.replace(marker,b"snap['at_ms']")
for lag in (-1,0,1):
    result=observe(src,lag)
    assert result==(no if lag<0 else yes)
    print('decision minus snapshot',lag,result)
assert observe(strict,0)==no
print('strict comparison caught at equality')
other=observe(removed,-1)
assert other!=no and other!=yes
print('removed guard caught by refusal reason, fallback still refused:',other)
