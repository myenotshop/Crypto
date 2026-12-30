"""Text available by subtitle end, with no claims about sentence completion."""
import sys
from pathlib import Path
def available(stream,now):
    if type(now)!=int or now<0:raise ValueError()
    result=[]
    prev=0
    for i,(n,start,end,words) in enumerate(stream,1):
        if type(n)!=int or n!=i or type(start)!=int or type(end)!=int or not prev<=start<end:raise ValueError()
        if end>now:break
        if type(words)!=str or not words.strip():raise ValueError()
        result.append((n,words))
        prev=end
    return tuple(result)
if __name__=='__main__':
    if not __debug__:raise ValueError()
    from bisect import bisect_right
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'shift20'))
    from context20b import parse
    rows=list(parse(Path(sys.argv[1]).read_bytes()).values())
    ends=[r[2] for r in rows]
    times={0}
    for n,a,b,s in rows:
        if 758<=n<=894 or 1057<=n<=1106 or 1219<=n<=1252 or 1643<=n<=1653:
            times.update([a-1,a,a+1,b-1,b,b+1])
    for t in sorted(times):
        k=bisect_right(ends,t)
        expected=tuple((i+1,rows[i][-1]) for i in range(k))
        assert available(rows[:k],t)==expected==available(rows,t)
        if k<len(rows):
            def stream():
                yield from rows[:k]
                yield (*rows[k][:3],None)
                raise AssertionError('read beyond first unfinished')
            assert available(stream(),t)==expected
        if k:
            assert available(rows[:k-1]+[(*rows[k-1][:3],'changed')],t)!=expected
    print(len(times),'times; identical for prefix, complete input, and sentinel on the first unfinished cue')
    print('cue end only; no sentence completion, future plan, group IDs, answers or decision times')
