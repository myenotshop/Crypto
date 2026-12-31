"""Regression for GAP30. Bounds chosen by teachers, not inferred by the verifier."""
import io, contextlib, runpy
from pathlib import Path
if not __debug__:
    raise RuntimeError("requires assertions")
with contextlib.redirect_stdout(io.StringIO()):
    w = runpy.run_path(str(Path(__file__).with_name('windows.py')))
from bundle import Incomplete
get, verify, c = (w[k] for k in ('get', 'verify', 'c'))
# Each request is bound to a topic externally. A truncated request can agree with itself.
scopes = {
    'adding': (603, 634),
    'correction': (2017, 2068),
    'engulfing': (2092, 2115),
    'visibility': (2287, 2308),
}
def inspect(topic, side, packet):
    verify(packet, side, *scopes[topic], True)
assert c[624][1]-c[623][2] == 899
print('623 to 624 gap ms', c[624][1]-c[623][2])
assert c[2025][3].strip().endswith('то')
assert 'бажано' in c[2044][3] and 'однією' in c[2062][3]
assert 'Можливо' in c[2100][3] and 'навпаки' in c[2301][3]
for topic, (lo, hi) in scopes.items():
    for side in 'AB':
        whole = get(side,lo,hi)
        inspect(topic,side,whole)
        cuts = 0
        for end in range(lo,hi):
            partial = get(side,lo,end)
            verify(partial,side,lo,end)
            try:
                inspect(topic,side,partial)
            except Incomplete:
                cuts += 1
            else:
                raise AssertionError((topic,side,end))
        assert cuts == hi-lo
        print(topic,side,lo,hi,'rows',len(whole[3]),'parts',whole[4],
              'right cuts valid alone but rejected by topic',cuts)
        if topic=='correction':
            small=get(side,2017,2025)
            print('short',side,'parts',small[4],'omitted rows',len(whole[3])-len(small[3]))
print('Only the specified bounds have been checked. No automatic claim of semantic completeness.')
