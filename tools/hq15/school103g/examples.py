"""Relate selected old measurements to the cue clock without turning samples into continuous video."""
from compose import *
from collections import Counter
def examples():
    frames={int(k):(int(t),c) for k,t,_,c in (x.split('\t') for x in lines('../school81/frames.tsv')[1:])}
    index=[row.split('\t')[:3] for row in lines('../school102/index.tsv')[1:]]
    check(len(frames)==579 and len(index)==2324,'base')
    out=['# Проверка на шести известных эпизодах','Преподавательская сверка по ранее измеренным изображениям, времени реплик и заметкам. Это не новые графики и не независимый повтор просмотра. В таблицах указан номер SRT по времени кадра, а не обязательно фраза, объясняющая действие.']
    seen=[]
    for row in lines('examples.txt'):
        title,src,refs,fs,window,meaning,bound=row.split('|')
        check((here:=root.parent/('school'+src)).exists(),'source')
        kset=list(map(int,refs.split(',')))
        check(set(kset)<=set(range(1,90)) and len(set(kset))==len(kset),'cards')
        out.extend(['## '+title,meaning+' '+bound,'[Запись замеров](../school'+src+') · SRT '+window.replace('-','–')+' · '+', '.join(f'[{k}](guide.md#r{k})' for k in kset)])
        table=['| PNG | мс | SRT по времени |','|---:|---:|---:|']
        for f in map(int,fs.split(',')):
            t,c=frames[f]
            check([i for i,a,b in index if int(a)<=t<int(b)]==[c],'clock')
            seen.append(f)
            table.append(f'| {f} | {t} | [{c}](../school102/index.tsv#L{int(c)+1}) |')
        out.append('\n'.join(table))
    check(seen==sorted(set(seen)) and len(seen)==21,'unique frames')
    peaks=defaultdict(list)
    for line in lines('../school89/extrema.tsv')[1:]:
        f,t,n,d,x,y,flag=line.split('\t')
        check(frames[int(f)]==(int(t),n),'frame')
        peaks[f].append((d,int(y),flag))
    check(len(peaks)==3,'samples')
    for f,rows in peaks.items():
        winner=min(rows,key=lambda e:e[1])
        local=[m[0] for a,m,b in zip(rows,rows[1:],rows[2:]) if m[1]<min(a[1],b[1])]
        check(local==[r[0] for r in rows if r[2]=='1'],'strict peaks')
        check(winner[0]=='2021-05-10' and local[-1]>winner[0],'counterexample')
        print(f,len(rows),'uppermost',winner[0],'latest local',local[-1])
    check(frames[290073][0]-frames[290072][0]==17 and frames[385000][0]<int(index[2166][1]),'timing')
    print('six teacher examples',len(seen),'frame times')
    return ('\n\n'.join(out)+'\n').encode()
if __name__=='__main__':
    data=examples()
    if sys.argv[1:]==['build']:(root/'examples.md').write_bytes(data)
    check((root/'examples.md').read_bytes()==data,'examples.md')
