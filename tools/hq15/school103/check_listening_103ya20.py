"""Teacher-only time accounting for L1. No audio, upload or automatic acceptance."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from argparse import ArgumentParser
import re

HERE = Path(__file__).resolve().parent
END = 109763243
HEADER = 'номер\tот_отсчёта\tдо_искл\tчастота_Гц'
PIN = {
    'windows-103ya16':'40f0f73ec2629b9c1c67c3cac2ffd95e61b04513714aa398ff58427cbad2279c',
    'windows-103ya17':'6e83b49b9840946512e895ee3792e47ca6bfa7167b2c9f7ae4c1fc140740679b',
    'lesson':'047a2441c9cfdcf1b4737f9cbc2ee470b667c81d3190400272ff3236fa59df21',
    'links-g69-103ya19':'87e073c0b6bdc3ee7cf7bf35e0af7441a1a6f45d2921a5bdc9e5aa94233c50fd',
}


def need(condition, why):
    if not condition:
        raise ValueError(why)


def pinned(name):
    body = (HERE/(name+'.tsv')).read_text(encoding='utf8')
    need(sha256(body.encode()).hexdigest()==PIN[name], name)
    return body


def parse(body):
    lines = body.splitlines()
    need(lines and lines[0]==HEADER,'header')
    spans=[]
    for i,line in enumerate(lines[1:],1):
        tokens=line.split('\t')
        need(len(tokens)==4 and tokens[0]==str(i) and tokens[3]=='16000' and
             all(re.fullmatch('[0-9]{1,9}',n) for n in tokens[1:3]),'row '+str(i))
        a,b=map(int,tokens[1:3])
        need(0<=a<b<=END,'bounds '+str(i))
        spans.append((a,b))
    return spans


def render(spans):
    return HEADER+'\n'+''.join(f'{i}\t{a}\t{b}\t16000\n' for i,(a,b) in enumerate(spans,1))


def union(spans):
    out=[]
    for a,b in sorted(spans):
        if out and a<=out[-1][1]:
            out[-1]=(out[-1][0], max(b,out[-1][1]))
        else:
            out.append((a,b))
    return out


def length(spans):
    return sum(b-a for a,b in spans)


def minus(source,covered):
    rest=[]
    source,covered=union(source),union(covered)
    j=0
    for a,b in source:
        while j<len(covered) and covered[j][1]<=a:
            j+=1
        while j<len(covered) and covered[j][0]<b:
            x,y=covered[j]
            if a<x:
                rest.append((a,x))
            a=max(a,y)
            if y>=b:
                break
            j+=1
        if a<b:
            rest.append((a,b))
    return rest


def timeline():
    cues=[(int(a)*16,int(b)*16) for _,a,b,*_ in
          (line.split('\t') for line in pinned('lesson').splitlines()[1:])]
    gaps=[(l,r) for (_,l),(r,_) in zip(cues,cues[1:]) if r>l]
    joins=[l for (_,l),(r,_) in zip(cues,cues[1:]) if l==r]
    fixes=[]
    for row in pinned('links-g69-103ya19').splitlines()[1:]:
        code,label,*_=row.split('\t')
        n=int(label.split()[-1])
        fixes.append((cues[n-1][1],cues[n][0]) if label.startswith('после ') else cues[n-1])
    need((len(cues),len(gaps),len(joins),len(fixes))==(2324,1427,896,118),'timeline')
    return cues,gaps,joins,fixes


def counts(targets,covered):
    # Coverage and presentation in a single pass are different properties.
    def status(a,b):
        if any(x<=a<b<=y for x,y in covered):
            return 'full'
        return 'part' if any(x<b and a<y for x,y in covered) else 'outside'
    hits=Counter(status(a,b) for a,b in targets)
    return tuple(hits[k] for k in ['full','part','outside'])


def audit(spans):
    cues,gaps,joins,fixes=timeline()
    u=union(spans)
    rest=minus([(0,END)],u)
    need(length(u)+length(rest)==END,'partition')
    edges=sorted({i for ab in spans for i in ab if 0<i<END})
    # Arbitrariness of a pause is not inferred from SRT.
    cuts=[t for t in edges if any(x<t<y for x,y in cues)]
    broken=[t for t in cuts if not any(x<t<y for x,y in spans)]
    # At a zero-gap join ask whether at least one actual fragment spans the boundary.
    single=sum(any(x<t<y for x,y in spans) for t in joins)
    return dict(unique=length(u),repeat=length(spans)-length(u),missing=length(rest),
                srt=counts(cues,u),gaps=counts(gaps,u),journal=counts(fixes,u),
                unsplit_journal=counts(fixes,spans)[0],continuous_joins=single,
                cut_without_bridge=broken,rest=rest)


def base():
    a,b=[parse(pinned('windows-103ya'+n)) for n in ('16','17')]
    extra=minus(b,a)
    report=audit(b)
    need(union(a+extra)==b and not minus(a,b),'old')
    need((len(extra),length(extra),len(report['rest']))==(9,1560320,69),'delta')
    need((report['srt'],report['gaps'],report['journal'])==
         ((759,14,1551),(452,13,962),(118,0,0)),'coverage')
    return extra,report['rest']


NOTES = 'проход\tс_отсчёта\tдо_отсчёта\tуслышано\tстатус'
STATUS = ('отчётливо','вероятно','неразборчиво','нет речи')
SNAP = '41629d5d7868596f962e348a9a9409fbdd6f0c9118b799a4dcfc1c127e22b859'


def first_rows(path,digest):
    # Bind the measured spans directly to the previously recorded bytes.
    raw=path.read_bytes()
    need(re.fullmatch('[0-9a-f]{64}',digest) and sha256(raw).hexdigest()==digest,
         'first notes differ from pinned bytes')
    lines=raw.decode('utf-8-sig').splitlines()
    need(lines and lines[0]==NOTES,'columns')
    first=[]
    for i,line in enumerate(lines[1:],2):
        v=line.split('\t')
        why='notes row '+str(i)
        need(len(v)==5 and all(re.fullmatch('[0-9]{1,9}',n) for n in v[:3]),why)
        p,a,b=map(int,v[:3])
        words,st=v[3:]
        need(p>=1 and 0<=a<b<=END and st in STATUS,why)
        need(st not in STATUS[:2] or any(c.isalnum() for c in words),why)
        if p==1:
            first.append((a,b,st,bool(words.strip())))
    need(first,'no first pass')
    return first


def review(first):
    spans=[(a,b) for a,b,*_ in first]
    speech=union([(a,b) for a,b,st,_ in first if st in STATUS[:2]])
    missing=minus([(0,END)],spans)
    cues=timeline()[0]
    # Include clipped captions. Do not flag a caption as silent before it's covered.
    silent=[i for i,(a,b) in enumerate(cues,1)
            if not any(x<b and y>a for x,y in speech+missing)]
    result=audit(spans)
    result.update(first_rows=len(first),duplicate_intervals=len(spans)-len(set(spans)),
                  silent_with_text=sum(st=='нет речи' and text for _,_,st,text in first),
                  unclear=sum(st=='неразборчиво' for _,_,st,_ in first),
                  covered_cues_without_speech=silent)
    return result


def main():
    parser=ArgumentParser()
    parser.add_argument('--first',type=Path)
    parser.add_argument('--pinned')
    parser.add_argument('--missing',type=Path)
    args=parser.parse_args()
    extra,_=base()
    need(render(extra)==(HERE/'extra-103ya20.tsv').read_text(encoding='utf8'),'extra')
    if args.first is None:
        need(args.pinned is None and args.missing is None,'provide --first')
        print('REFERENCE ONLY')
        result=audit(parse(pinned('windows-103ya17')))
    else:
        need(args.pinned,'first and pinned required')
        result=review(first_rows(args.first,args.pinned))
        if args.pinned==SNAP:
            need(render(result['rest'])==(HERE/'remaining-103ya20.tsv').read_text(
                 encoding='utf8'),'snapshot remainder')
        print('RECORDED INTERVALS ONLY. MANUAL REVIEW REQUIRED.')
    rest=result.pop('rest')
    print(result)
    if args.missing:
        with args.missing.open('x',encoding='utf8',newline='\n') as f:
            f.write(render(rest))


if __name__=='__main__':
    main()
