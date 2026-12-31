"""Stream of received final captions. The provider must release only sealed cues."""
from pathlib import Path
import sys
def shown(events,now):
    if type(now)!=int or now<0:raise ValueError()
    out=[]
    previous=arrival=0
    for arrived,get_row in events:
        if type(arrived)!=int or arrived<arrival:raise ValueError()
        if arrived>now:break
        arrival=arrived
        n,start,end,words=get_row()
        if type(n)!=int or n!=len(out)+1 or type(start)!=int or type(end)!=int or not previous<=start<end<=arrival:raise ValueError()
        if type(words)!=str or not words.strip():raise ValueError()
        out.append((n,words))
        previous=end
    return tuple(out)
if __name__=='__main__':
    if not __debug__:raise ValueError()
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'shift20'))
    from context20b import parse
    rows=list(parse(Path(sys.argv[1]).read_bytes()).values())
    delay=1750
    events=[(r[2]+delay,lambda r=r:r) for r in rows]
    def forbidden():raise AssertionError('opened unreleased row')
    for i in [782,801,804,891,917,1037,1222,1645,1697,1822,2126,2166,2324]:
        when=events[i-1][0]
        expect=tuple((r[0],r[-1]) for r in rows[:i-1])
        assert shown(events[:i-1]+[(when,forbidden)],when-1)==expect==shown(events,when-1)
        assert shown(events,when)==expect+((i,rows[i-1][-1]),)
        n,a,b,w=rows[i-1]
        for bad in [(i+1,a,b,w),(i,a,a,w),(i,a,when+1,w),(i,a,b,''),(i,rows[i-2][2]-1,b,w)]:
            try:shown(events[:i-1]+[(when,lambda:bad)],when)
            except ValueError:continue
            raise AssertionError()
    print('13 boundaries with synthetic 1750 ms lag, unopened unseen payloads; 65 single faults rejected')
    print('requires an ordered trusted arrival channel; no sentence or chart event inference')

    import inspect
    src=inspect.getsource(shown)
    for old,new,bad in [
        ('n!=len(out)+1','False',(2,0,2,'word')),
        ('previous<=start','0<=start',(2,1,3,'word')),
        ('start<end','start<=end',(1,2,2,'word')),
        ('end<=arrival','end<=now',(1,1,4,'word')),
        ('not words.strip()','False',(1,1,2,''))]:
        assert src.count(old)==1
        scope={}
        exec(src.replace(old,new),scope)
        e=[(2,lambda:(1,0,2,'first'))] if old=='previous<=start' else []
        e.append((3,lambda:bad))
        try:shown(e,5)
        except ValueError:pass
        else:raise AssertionError(old)
        assert scope['shown'](e,5)[-1]==(bad[0],bad[-1])
    print('5 separate guard deletions distinguished on minimal fixtures')
