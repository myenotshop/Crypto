"""Read only selected original receipts, not a new review or grading run."""
import hashlib,json,sys,zipfile
if not __debug__:raise ValueError()
def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
with open(sys.argv[1],'rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='6b91513e0af9cfc1fbc98c5873e39c2d6a565ae27eee36a6cf80113d816317e5'
terms={313:'приписывать преподавателю критерий закрепления телом',346:'не засчитывается',
347:'только тогда',355:'каждая ниже предыдущей при восходящем движении или выше при нисходящем',
358:'в структуру не берётся',359:'новый hl не образует',365:'где закрылась тень',
366:'закреп тілом свечи',367:'решающее условие одно'}
with zipfile.ZipFile(sys.argv[1]) as z:
    for side in 'AB':
        rows=json.loads(z.read('notes/'+side+'.json'))
        notes={row['label']:row for row in rows}
        assert len(notes)==len(rows)
        for n,term in terms.items():
            r=notes['zoom-'+str(n-1)]
            assert r['side']==side and digest(r['reply'])==r['output']
            found=[field for field in ('rules','observations','gaps') if term in r['reply'][field].lower()]
            if side=='B':assert found,n
            print(side,n,r['label'],','.join(found) or '-',r['output'][:16])
print('exact substrings only; absence is not correctness')
