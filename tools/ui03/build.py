"""UI03. The desktop fixture supplies the M1 scanner, never the suggested actions."""
from pathlib import Path
import sys, json, hashlib
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'ai02'))
import replay as ai
sys.path.insert(0,str(ROOT.parent/'ui02'/'source'/'tools'/'scout-ui'))
import training_start
app=training_start.engine()
import case_screen as core
import capital, volume_scan, listing_radar as lr
from costs import require

VERSION='ui03.1'
SOURCE='a93518a1b197c4563140f1962160961322414bde'
RULE='d40bac78ed5a66e66ba0352f2314ec1e180bbfa6aaa3f5820998524d86674720'
REPLAY='dddd6a411e35396ce5e1dbf98b724c949b98efa36c176c41cafc8b491ffe3218'
def pin():
    for name,expected in [('enot.py',RULE),('replay.py',REPLAY)]:
        require(hashlib.sha256((ROOT/'ai02'/name).read_bytes()).hexdigest()==expected,'changed AI02 source')


A,B,C=core.A,core.B,core.C
# Minute 5 is built from the four actual synthetic trades of UI02.
TAPE={A:[55,58,57,60],B:[75,70,72,70],C:[24,25,25,24]}
LEFT={A:[[54,56,47,52],[52,61,49,56],[56,57,50,54],[54,58,51,55]],
      B:[[78,82,73,76],[76,81,69,72],[72,80,71,75],[75,79,73,75]]}
RIGHT={A:[[59,59,54,56],[56,64,55,62],[62,63,56,57]],
       B:[[71,74,71,73],[73,73,67,68],[68,72,68,70]]}
CASES=('main','other','gap','repeat','fork','conflict')


def digest(o):
    return hashlib.sha256(ai.encode(o).encode()).hexdigest()


def select(oi, missing=None):
    m=core.M
    roster,_=lr.before(core.PLAN,lr.pin(core.PLAN),core.SID,[])
    tape=[]
    for sym in roster:
        for i,price in enumerate(TAPE[sym]):
            t=core.T-60000+15000*i
            tape.append(core.trade(i+1,t,price,1,t+30,rule=m.rule,symbol=sym))
        if sym!=missing:
            tape.append(core.count(4,rule=m.rule,symbol=sym))
    scan=volume_scan.select(m.rule,m.snapshot,m.at_ms,roster,sorted(tape,key=lambda x:x['got_ms']))
    require(not scan['unresolved'] and set(scan['measured'])==set(roster),'incomplete radar')
    items=[dict(symbol=s,inputs=dict(price=core.fx.obs(TAPE[s][-1],core.T+100),
                                    oi=core.fx.obs(oi[s],core.T+100))) for s in scan['candidates']]
    snapshot=dict(id=m.snapshot,mode='fixture',kind='snapshot',at_ms=m.at_ms,candidates=items)
    ranked=capital.select(capital.Batch(snapshot,core.D,5000,5000,1))
    require(all(not issue for issue,_,_ in ranked.values()),'unavailable')
    names=sorted(scan['candidates'],key=lambda s:(-ranked[m.snapshot,s][2],s))
    require(set(names)=={A,B},'different universe')
    return dict(focus=names[0],oi=oi,volumes={s:scan['measured'][s]['value'] for s in roster},
                minute_end=core.T,asof=core.D,filter=m.rule.reject_below)


def streams(code):
    require(code in CASES,'unknown fixture')
    result={}
    for sym in [A,B]:
        tape=TAPE[sym]
        right=RIGHT[sym]
        if code=='fork' and sym==A:
            right=[right[0],[56,58,55,57],[57,58,56,57]]
        bars=LEFT[sym]+[[tape[0],max(tape),min(tape),tape[-1]]]+right
        result[sym]=[dict(stream='SIM/M1',end=i,received=i,final=True,o=o,h=h,l=l,c=c)
                     for i,(o,h,l,c) in enumerate(bars,1)]
    if code in ('gap','repeat'):
        result[A if code=='gap' else B][5]['received']=8
    if code=='conflict':
        result[A].append(dict(result[A][2],received=7,h=68))
    return result


def packet(rows,t):
    # Fixed horizon, no symbol, ID, labels, graph selection, prior answer or future rows.
    require(type(t) is int and 5<=t<=8,'expired snapshot')
    seen=set()
    visible=[]
    for r in sorted(rows,key=lambda r:r['received']):
        if r['received']>t: continue
        key=ai.encode({k:v for k,v in r.items() if k!='received'})
        if key not in seen:
            visible.append(r)
            seen.add(key)
    transient=ai.packet(visible,t,8,tolerance=2,shelf=True)
    require(all(set(row)=={'stream','end','received','final','o','h','l','c'} for row in transient['rows']),
            'unexpected input')
    return transient


def run(code,folder):
    pin()
    source=streams(code)
    radar=select({A:900,B:700} if code not in ('other','repeat') else {A:700,B:900})
    focus=radar['focus']
    ep='u03-'+digest([VERSION,SOURCE,code,radar])[:12]
    path=Path(folder)/(ep+'.db')
    fresh=not path.exists()
    db=ai.open_db(path)
    steps=[]
    try:
        existing=list(db.execute('SELECT ep,t,record FROM log ORDER BY t'))
        if not fresh:
            meta=db.execute('SELECT rule,replay,n,receipt FROM receipt').fetchall()
            require(len(existing)==4 and meta==[(RULE,REPLAY,4,digest(ai.export(db)))],'missing or changed receipt')
        require([(name,t) for name,t,_ in existing]==[(ep,t) for t in range(5,5+len(existing))]
                and len(existing)<=4,'broken journal')
        for i,t in enumerate(range(5,9)):
            p=packet(source[focus],t)
            if i<len(existing):
                item=json.loads(existing[i][2])
                require(item['input']==p and item['ep']==ep and item['answer']==ai.answer(p),'changed decision')
            else:
                item=ai.append(db,ep,p)
            steps.append(dict(t=t,seal=digest(item),action=item['answer']['action'],
                              previous=item['previous_pair_t']))
        # Reproduce original answers and revision links independently on reopen.
        mirror=ai.open_db(':memory:')
        try:
            for line in ai.export(db).splitlines():
                r=json.loads(line)
                require(ai.encode(ai.append(mirror,ep,r['input']))==line,'replay mismatch')
        finally:
            mirror.close()
        pin()
        if fresh:
            with db:
                db.execute('CREATE TABLE receipt(rule,replay,n,receipt)')
                db.execute('INSERT INTO receipt VALUES(?,?,?,?)',(RULE,REPLAY,4,digest(ai.export(db))))
        return dict(id=ep,radar=radar,streams=source,steps=steps,rule=RULE)
    finally:
        db.close()


def build(out,folder):
    folder=Path(folder)
    folder.mkdir(parents=True,exist_ok=True)
    cases=[run(code,folder) for code in CASES]
    # Portable reader receives raw fixtures. No expected answer is shipped to the page.
    for c in cases:
        del c['steps']
    page=(ROOT/'screen.html').read_text()
    reader=(ROOT/'reader.js').read_text()
    page=page.replace('READER_ID',hashlib.sha256(reader.encode()).hexdigest()[:10])
    result=page.replace('/*READER*/',reader).replace(
        '/*DATA*/null',ai.encode(cases).replace('<',r'\u003c'))
    Path(out).write_text(result)
    return cases


if __name__=='__main__':
    build(sys.argv[2],sys.argv[1])
