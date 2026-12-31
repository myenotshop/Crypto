"""Build using a checked out lab, the approved 00 and the original 015 Opus launcher."""
import sys, json, re, base64, zlib, io, zipfile, hashlib, csv
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'tools/hq14'))
import episode_plan as ep

def sha(b):return hashlib.sha256(b).hexdigest()
def plan(zero):
    with zipfile.ZipFile(zero) as z:
        index=z.read('index.json')
    assert sha(index)=='bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca'
    idx=json.loads(index)
    meta,parts,cues,iv,_=ep.source(ROOT)
    packs,summary=ep.build(ROOT)
    assert idx['video']==summary['lesson'] and not summary['unresolved_time']
    tasks=[]
    reviewed=[(733,803),(1035,1038),(1124,1142),(1233,1233),(1312,1314),(1411,1457),(1491,1511),
              (1582,1589),(1603,1614),(1635,1647),(2046,2053),(2121,2139),(2156,2169),(2177,2186)]
    for p in packs:
        core=p['core']
        frames=p['indexed_frames']
        refs={frames[0][0],frames[-1][0]}
        extra=set()
        for k in core:
            a,b=cues[k]
            available=[(i,t) for i,t in frames if a<=t<b]
            assert available
            refs.add(min(available,key=lambda it:abs(2*it[1]-a-b))[0])
            if any(l<=k<=r for l,r in reviewed):
                extra.update((available[0][0],available[-1][0]))
        for i in range(1,10):
            extra.add(frames[len(frames)*i//10][0])
        # Full-size closeups from the independent audio/visual review.
        zoom=[i for i,t in frames if i in (154281,230556,290073,295435,295786,385346)]
        refs.update(zoom)
        candidates=sorted(extra-refs)
        n=min(64-len(refs),len(candidates))
        refs.update(candidates[k*len(candidates)//n] for k in range(n))
        assert len(refs)<=64 and len(zoom)<=4
        chosen=[[i,t,idx['frame_hashes'][str(i)]] for i,t in frames if i in refs]
        assert len(chosen)==len(refs)
        prev=[k for k,x in enumerate(parts) if set(x['Codex']['lines']).intersection(core)]
        tasks.append(dict(id=p['interval'],core=core,srt=p['srt'],before=p['prior_context'],after=p['next_context'],
                          chosen=chosen,zoom=zoom,prev=prev,critical=any(l<=core[-1] and r>=core[0] for l,r in reviewed)))
    prior=[{side:{f:row[who][f] for f in ['rules','gaps','first','last','lines']} for side,who in [('A','Codex'),('B','Claude Code')]} for row in parts]
    skills=[r['навык'] for r in csv.DictReader((HERE.parent.parent/'hq14/skills_l1.tsv').read_text('utf8').splitlines(),delimiter='\t')]
    return dict(video=idx['video'],tasks=tasks,prior=prior,skills=skills,
                audit=(HERE.parent/'source.md').read_text('utf8'),corrections=(HERE.parent.parent/'hq14/l1_corrections.tsv').read_text('utf8'))
def build(zero,launcher,dest):
    raw=launcher.read_bytes()
    assert sha(raw)=='9d2cf2fc8f2ab90e0d7abd369c02d02416a7adc6bb566e4b196e9728f1ca7426'
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(raw.split(b'PACK="""')[1].split(b'"""')[0]))) as z:
        runtime=z.read('codex_runtime.py').decode()
        rd=z.read('readers.py').decode()
    helpers=runtime+'\n'+rd[rd.index('def program('):rd.index('class RangeError')].replace('from codex_runtime import find','')
    helpers=helpers.replace('capture_output=True','creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0),capture_output=True')
    data=plan(zero)
    original=zlib.compress(json.dumps(data,ensure_ascii=False,separators=(',',':')).encode(),9)
    assert sha(original)=='639ca09c309b55567c63f51bdd157f25c551f63e05a263216096047e399ea934'
    selected=[36,38,41,86,129]
    data=dict(video=data['video'],tasks=[data['tasks'][i-1] for i in selected])
    assert [t['id'] for t in data['tasks']]==selected
    payload=zlib.compress(json.dumps(data,ensure_ascii=False,separators=(',',':')).encode(),9)
    code='\n'.join([helpers,'PLAN_SHA='+repr(sha(payload)),'PAYLOAD="""',base64.encodebytes(payload).decode(),'"""',
        *[(HERE/name).read_text('utf8') for name in ('source.py','../bench32/board_cache.py','../bench34/split.py','study.py','app.py','audit.py')]])
    code=code.replace('\r\n','\n').replace('sheets-v1','sheets-44-'+sha(code.encode())[:16])
    compile(code,'EnotStudy','exec')
    header='@echo off & setlocal DisableDelayedExpansion & chcp 65001 >nul & echo ENOT L1 Study 0.5.20 - Keep this console open. & python.exe -I -B -X utf8 -u -x "%~f0" & if errorlevel 1 (pause & exit /b 1) else (exit /b 0)'
    content=(header+'\n'+code).replace('\n','\r\n').encode()
    target=dest/'Enot-L1-Study-0.5.20.zip'
    name='Enot-L1-Study-0.5.20.cmd'
    with zipfile.ZipFile(target,'w') as z:
        z.writestr(zipfile.ZipInfo(name,(2026,12,30,13,0,0)),content,compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(target) as z:
        assert z.testzip() is None and z.namelist()==[name] and z.read(name)==content
    print(target,sha(target.read_bytes()))
    return target
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
