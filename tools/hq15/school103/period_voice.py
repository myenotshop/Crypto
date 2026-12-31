"""Reconstruct 103Х teacher references. No model, student or media output."""
import argparse
import re
from zipfile import ZipFile
from source_clock import ROOT, require, sha
from clip_check import master
from cut_check import records

# Locked scopes include the question/continuation. These labels are human readings.
SCOPES = {
    'частота': (184,193,{186:"п'яти",190:'у мене',192:'чотири години'}),
    'варианты': (982,995,{982:'денному',987:'50%',992:'годинку',993:'або 15 М'}),
    'выбор': (996,1004,{996:'денний',999:'не буду',1000:'15 хвилинах',1001:'стопом'}),
    'локальный': (1005,1012,{1006:'15-хвилинний',1009:'shift',1012:'наступних уроках'}),
    'приоритет': (1013,1024,{1014:'будь-якому',1016:'вгору',1018:'шорти',1020:'старший',1021:'злам'}),
    'неясность': (1025,1034,{1025:'слабкими',1027:'Чекати',1030:'не шукати',1034:'чотири годинки'}),
    'длительность': (1049,1056,{1051:'послухати ці',1052:'15 хвилин',1055:'99%'}),
    'ретроспектива': (1544,1554,{1546:'приблизно',1547:'можна було',1548:'годинний',1550:'денний',1553:'опорних'}),
    'счёт': (2036,2044,{2037:'як мінімум',2038:'три свічки',2040:'Протилежного',2044:'бажано'}),
    'предпочтение': (2287,2308,{2287:'1 день?',2289:'будь-якому',2308:'один з основних'}),
}
HITS={993:1,1000:1,1006:2,1017:1,1019:1,1021:1,1052:1,1547:1}

def check(rows,cues):
    require(len(rows)==len(SCOPES),'count')
    hits={}
    for i,_,_,words in cues:
        count=len(re.findall(r'(?<!\d)15(?!\d)',' '.join(words)))
        if count:
            hits[i]=count
    require(hits==HITS,'hits')
    for row,(role,(lo,hi,anchors)) in zip(rows,SCOPES.items()):
        require(row[0:2]==[role,f'{lo}-{hi}'],'role/interval')
        require(all(token in ' '.join(cues[i-1][3]) for i,token in anchors.items()),'word')
        require(row[2:4]==[str(cues[lo-1][1]),str(cues[hi-1][2])],'clock')
        ids=','.join(f'{i}x{n}' for i,n in hits.items() if lo<=i<=hi)
        require(row[4]==(ids or '-'),'routing')
    require(all(sum(lo<=i<=hi for lo,hi,_ in SCOPES.values())==1 for i in hits),'coverage')

def build(rec,pcm):
    cues,_,_,address,times,_,saved,_=rec
    rows=[]
    for role,(lo,hi,_) in SCOPES.items():
        a,b=cues[lo-1][1],cues[hi-1][2]
        ids=[n for n,t in times.items() if a<=t<b]
        local=[n for n in ids if n in saved]
        require(ids and len(pcm[a*32:b*32])==(b-a)*32,'media')
        parts=sorted({address[n][0] for n in ids})
        refs=','.join(f'{i}x{n}' for i,n in HITS.items() if lo<=i<=hi)
        rows.append([role,f'{lo}-{hi}',str(a),str(b),refs or '-',str(len(ids)),
            ','.join(map(str,parts)),','.join(map(str,local)) or '-',sha(pcm[a*32:b*32])])
    check(rows,cues)
    return rows

def audit(rows,cues):
    # Wrong cross-references, truncation, swapped functions, relabelling, clock shift.
    for i,k,v in [(8,1,'1013-1021'),(4,1,'2036-2044'),(3,1,'1005-1011'),
                  (2,1,'1001-1004'),(6,0,'выбор'),(7,0,'переключение'),
                  (3,4,'1006x1'),(1,2,str(int(rows[1][2])+1))]:
        copy=[row[:] for row in rows]
        copy[i][k]=v
        try:
            check(copy,cues)
        except ValueError:
            continue
        raise AssertionError((i,k,v))
    print('8 negatives rejected')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('audio_zip')
    p.add_argument('evidence_zip')
    p.add_argument('--tables',action='store_true')
    args=p.parse_args()
    with ZipFile(args.audio_zip) as z, ZipFile(args.evidence_zip) as e:
        rec=records(z,e)
        rows=build(rec,master(z))
    audit(rows,rec[0])
    fields='role srt start_ms end_excl_ms hits_15 n_selected parts_1based stored_png pcm_sha256'.split()
    data=''.join('\t'.join(row)+'\n' for row in [fields]+rows).encode()
    table=ROOT/'period-voice.tsv'
    if args.tables:
        table.write_bytes(data)
    require(table.read_bytes()==data,'table drift')
    print('verified',len(rows),'contexts',len(HITS),'cues',sum(HITS.values()),'hits')
