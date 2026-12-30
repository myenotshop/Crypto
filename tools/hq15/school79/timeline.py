"""Teacher evidence ledger. Subtitle ids, relative media times and coverage only."""
from pathlib import Path
import sys,json,zipfile
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'school74'))
sys.path.insert(0,str(here.parent/'gaps52'))
from checklist import must
from gaps import parse,sha
def merge(windows):
    out=[]
    for a,b in sorted(windows):
        must(0<=a<b,'invalid window')
        if out and a<=out[-1][1]:out[-1][1]=max(b,out[-1][1])
        else:out.append([a,b])
    return out
def timing(a,b,t):
    must(type(a)==type(b)==type(t)==int and 0<=a<b and t>=0,'unknown clock')
    return 'before' if t<a else 'during' if t<b else 'later'
def compare(cues,samples,windows,seen):
    for k,row in sorted(cues.items()):
        a,b=row['start_ms'],row['end_ms']
        during=[n for t,n in samples if timing(a,b,t)=='during']
        covered=sum(max(0,min(b,y)-max(a,x)) for x,y in windows)
        yield [k,a,b,seen.get(k,'-'),'full' if covered==b-a else 'partial' if covered else 'none',','.join(during) or '-']
def main(src,pack):
    base=json.loads((here.parent/'school61'/'evidence.json').read_bytes())
    name=next(p for p in base['sources'] if p.endswith('.srt'))
    s=(Path(src)/name).read_bytes()
    must(sha(s)==base['sources'][name],'srt')
    cues=parse(s)
    with zipfile.ZipFile(pack) as z:
        blob=z.read('index.json')
        must(sha(blob)=='bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca','index')
        idx=json.loads(blob)
    samples=sorted((t,n) for n,t in idx['selected'].items())
    windows=[];seen={}
    for num in (65,66,67,69,70,72,74,75,76,78,79):
        folder=here.parent/f'school{num}'
        d=json.loads((folder/'cue_index.json').read_bytes())
        notes=json.loads((folder/'cue_notes.json').read_bytes())
        must(d['subtitles']==sha(s) and d['audio']=='a3a8462dfc87119e6d89b4053bb9268dc98df3e5f8a4c0addad77f1ad02c4f08','source mismatch')
        windows.extend(d['windows_ms'])
        for key,(ix,a,b,heard) in d['records'].items():
            k=int(key)
            must(k not in seen and (a,b)==(cues[k]['start_ms'],cues[k]['end_ms']),'duplicate or shifted')
            must(1<=ix<=len(notes) and notes[ix-1][0]<=k<=notes[ix-1][1],'wrong note')
            seen[k]=f'{num}/{ix}'
    windows=merge(windows)
    rows=list(compare(cues,samples,windows,seen))
    must(len(rows)==2324 and len(seen)==2324 and len(samples)==398,'universe')
    print('cue\tstart_ms\tend_ms\tschool/note\tlistening_window\tsamples_in_cue')
    for row in rows: print(*row,sep='\t')
if __name__=='__main__':main(*sys.argv[1:])
