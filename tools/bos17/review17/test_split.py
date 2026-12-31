"""Synthetic end-to-end check on generated data, with no market data."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess, csv, json, random
here=Path(__file__).resolve().parent
def read(path):
    with path.open() as f: return list(csv.DictReader(f))
with TemporaryDirectory() as tmp:
    dest=Path(tmp)
    rnd=random.Random(12345678)
    for coin in ('LINK','ETH','SOL','BTC','XRP'):
        for older in [True,False]:
            b={k:[] for k in 'tohlcv'}
            replace=(coin=='BTC' and not older)
            draw=random.Random(6) if replace else rnd
            x=12000
            for j in range(8000):
                if replace:  # Keep all other streams at the original seed positions.
                    rnd.randint(-65,65)
                    rnd.randint(0,16)
                    rnd.randint(0,16)
                y=x+draw.randint(-65,65)
                bar=[1798675200+(j-8000-8000*older)*900,x,max(x,y)+draw.randint(0,16),min(x,y)-draw.randint(0,16),y,12]
                for k,v in zip('tohlcv',bar): b[k].append(v)
                x=y
            (dest/(('older' if older else '')+coin+'15m.json')).write_text(json.dumps(b))
    # Add a fixed two-bar lag to the independent exit and occupancy implementation.
    from shutil import copyfile
    original=here.parent/'round2'
    for name in ('report.cjs','sim.cjs'): copyfile(original/name,dest/name)
    src=(original/'at_p.cjs').read_text()
    assert src.count("['base','close3',")==1 and src.count('{base:1,close3:')==1
    oracle=dest/'oracle.cjs'
    oracle.write_text(src.replace("['base','close3',","['base','wait','close3',").replace('{base:1,close3:','{base:1,wait:2,close3:'))
    # Capture the alternative ledger only inside the synthetic test folder.
    oracle.write_text(oracle.read_text()+"""
fs.writeFileSync(path.join(process.argv[3],'ledger.json'),JSON.stringify(rows.map(e=>({
 block:e.block, wait: e.trial.wait, third:e.trial.close3, past:e.when===2,
 accepted:series(e).c[e.p+2]*e.direction>e.ref*e.direction
}))))
""")
    for script in [here/'pierce_split.cjs',oracle]:
        subprocess.run(['node',script,dest,dest,'--partial','--synthetic-test'],check=True)
    pairs={(r['scope'],r['test']):r for r in read(dest/'first_pair.csv') if r['tf']=='15m'}
    out=read(dest/'synthetic_split.csv')
    assert len(out)==9
    ledger=json.loads((dest/'ledger.json').read_text())
    assert len(ledger)==320
    def value(x,cost):
        if x['why']!='filled': return 0.
        return x['raw']-cost*(1+x['price']/x['entry'])
    def verify(out):
        assert len(out)==9 and {(r['block'],int(r['cost_side_bp'])) for r in out}=={
            (scope,c) for scope in ('recent','older','combined') for c in (0,6,10)}

        assert any(abs(float(r['rematch']))>.001 for r in out)
        for r in out:
            sample=[e for e in ledger if r['block']=='combined' or e['block']==r['block']]
            cost=int(r['cost_side_bp'])
            skipped=-sum(value(e['wait'],cost) for e in sample if not e['past'] and not e['accepted'])
            rematched=sum(value(e['third'],cost)-value(e['wait'],cost) for e in sample if not e['past'] and e['accepted'])
            assert abs(skipped/len(sample)-float(r['skip']))<.000001
            assert abs(rematched/len(sample)-float(r['rematch']))<.000001
            for suffix,k in [('2','base'),('Wait','wait'),('3','close3')]:
                ref=pairs[r['block'],k]
                assert r['n']==ref['n'] and r['filled'+suffix]==ref['filled']
                if r['cost_side_bp']!='0':
                    assert abs(float(r['bp'+suffix])-float(ref['net'+r['cost_side_bp']+'_bp_event']))<.000006
                else:
                    a=float(ref['gross_bp_fill'])*int(ref['filled'])/int(ref['n'])
                    assert abs(float(r['bp'+suffix])-a)<.000006
            assert abs(float(r['time'])+float(r['filter'])-float(r['total']))<.000002
            assert abs(float(r['filter'])-float(r['skip'])-float(r['rematch']))<.000002
            assert abs(float(r['time'])-float(r['bpWait'])+float(r['bp2']))<.000002
            assert abs(float(r['filter'])-float(r['bp3'])+float(r['bpWait']))<.000002
            assert int(r['confirmed'])==int(pairs[r['block'],'close3']['matched'])-int(pairs[r['block'],'close3']['past'])
            assert int(r['past'])==int(pairs[r['block'],'wait']['past'])
            assert sum(int(r[k]) for k in ('past','confirmed','rejected'))==int(r['n'])
    verify(out)
    altered=dest/'wrong.cjs'
    source=(here/'pierce_split.cjs').read_text().replace('../round2/','./')
    for old,new in [('order(b,e,e.s[k])',"order(b,e,k==='delay'?e.s.close3:e.s[k])"),('return lock(es)','return es')]:
        assert source.count(old)==1
        altered.write_text(source.replace(old,new))
        proc=subprocess.run(['node',altered,dest,dest,'--partial','--synthetic-test'],capture_output=True,text=True)
        if proc.returncode:
            assert 'AssertionError' in proc.stderr and 'e.orders.delay' in proc.stderr,proc.stderr
            continue
        try: verify(read(dest/'synthetic_split.csv'))
        except AssertionError: pass
        else: raise AssertionError('undetected alteration '+new)
    print('OK, 9 rows, 27 comparisons, nonzero rematch, 2 alterations rejected')
