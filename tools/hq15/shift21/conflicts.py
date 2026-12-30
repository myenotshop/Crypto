"""Retrospective address check. Exact saved fragments, not a test of their meaning."""
import hashlib,json,sys,zipfile
from pathlib import Path
if not __debug__:raise RuntimeError()
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'shift20'))
from context20b import parse
from timing20 import digest,encode,FIELDS
c=parse(Path(sys.argv[1]).read_bytes())
with open(sys.argv[2],'rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='6b91513e0af9cfc1fbc98c5873e39c2d6a565ae27eee36a6cf80113d816317e5'
cases=[
('question',957,967,'на якому таймфреймі',[(152,'в вопросе №961','вопрос из context'),(153,'отдельно допускается','Исключение из context')]),
('scope',1356,1386,'тілом трьох свічок',[(222,'телами трёх свечей','тілом трьох свічок'),(226,'не доказывает обязательность','Строгость правила')]),
('subject',1491,1496,'вона й ушла нижче',[(247,'Уход тени ниже','тень ушла дальше'),(249,'приписать третьей свече','цена после выхода ушла ниже')]),
('sound',1644,1653,'як lower low',[(283,'LL исключительно','между ними — HL'),(284,'экстремум — lower low','отмечают как lower low')]),
('ambiguous_yes',1691,1693,'це працює',[(291,'не исключают применимость','провал под CONF засчитывается')]),
('direction',1695,1701,'при висходному',[(292,'допускает неоднозначность','Терминологический риск')]),
('connective',1705,1714,'максимум або мінімум',[(294,'максимум или минимум','максимум или мінімум'),(295,'обновление «структурних максимумів»','максимумы и мінімуми')]),
('pronoun',1930,1940,'Ось цей',[(330,'прежнего HL','минимумы прошлой восходящей фазы'),(331,'сопоставление минимума','один это вопрос или два')])]
with zipfile.ZipFile(sys.argv[2]) as z:
    records={}
    for side in 'AB':
        rows=json.loads(z.read('notes/'+side+'.json'))
        records[side]={x['label']:x for x in rows}
        assert len(rows)==len(records[side])
def verify(row,side,key,term):
    if (row['side'],row['label'])!=(side,key) or digest(encode(row['reply']))!=row['output']:raise ValueError()
    hits=[k for k in FIELDS if term in row['reply'][k]]
    if not hits:raise ValueError((side,key,term))
    return ','.join(hits)
n=0
for issue,a,b,anchor,checks in cases:
    assert anchor in ' '.join(c[i][-1] for i in range(a,b+1))
    print(issue,a,b,c[a][1],c[b][2])
    for part,x,y in checks:
        key='zoom-'+str(part-1)
        for side,term in zip('AB',(x,y)):
            row=records[side][key]
            print(part,side,key,verify(row,side,key,term),row['output'][:16])
            for corrupt in [records[side]['part-'+str(part-1)],records['B' if side=='A' else 'A'][key],dict(row,output='')]:
                try:verify(corrupt,side,key,term)
                except ValueError:n+=1
                else:raise AssertionError()
print('negative tests',n,'8 selected issues, 1-based parts; no automatic verdicts')
