"""Map 27 pinned media addresses to original SRT and quote intervals, no media IO."""
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
import sys
from check_listening_103ya20 import HERE, timeline, need


def table(path,pin):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==pin,path.name)
    return [l.split('\t') for l in raw.decode().splitlines()[1:]]


def build(directory):
    sources=table(directory/'times.tsv',
        '0f9b29a5e1564bfa70f95e3723460b8cefa0fa2779e07d260890afa4b3e232c4')
    quotes=table(directory/'verbatim.tsv',
        '5754cf1afa09d765d1706eb4efaa388360b232b84e774e294a2d266a44828571')
    old=table(HERE/'media-g69-103ya19.tsv',
        '64354f099b963d53dd3cf056271688c242952e9963c1b0ff726d5c9f6559c078')
    clips={tag[5:]+'.mkv':(int(a),int(b)) for _,_,tag,a,b,*_ in old if tag.startswith('клип ')}
    need(len(clips)==11 and len(set(r[0] for r in sources))==len(sources)==27,'manifest')
    cues=timeline()[0]
    result=['файл\tначало_мс\tдо_искл_мс\tреплики_на_интервале\tцитаты_пересечение']
    def row(n,x,y):
        labels=[str(i) for i,(a,b) in enumerate(cues,1) if x*16<b and y*16>a]
        hits=[k for k,a,b,*_ in quotes if x*16<int(b) and y*16>int(a)]
        result.append('\t'.join([n,f'{float(x):.3f}',f'{float(y):.3f}',
                                 ','.join(labels) or '-',','.join(hits) or '-']))
    step=F(1000,60)
    for n,a,b in sources:
        x,y=F(a),F(b)
        if n.endswith('.mkv'):
            need((x,y)==clips[n],n)
        else:
            need(n.endswith('.png'),n)
            t=int(n.split('.')[0].lstrip('f'))*step
            need(max(abs(x-t),abs(y-t-step))<=F(1,2000),n)
            x,y=t,t+step
        row(n,x,y)
    for n,i in [('01.mkv',913),('01.mkv',1067),('06.mkv',44)]:
        x=clips[n][0]+i*step
        need(x+step<=clips[n][1],n)
        row(n+'#'+str(i),x,x+step)
    return '\n'.join(result)+'\n'


if __name__=='__main__':
    need(build(Path(sys.argv[1]))==(HERE/'sync-g72-103ya26.tsv').read_text(encoding='utf8'),
         'changed alignment')
    print('27 sources and 3 playback events matched')
