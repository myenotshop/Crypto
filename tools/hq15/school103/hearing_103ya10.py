"""Local L1 teacher audit. No uploads, inference, learner records or full video."""
import argparse, csv, hashlib, io, json, secrets, subprocess, tempfile, wave
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
PRIORITY = [(617,617),(917,917),(1037,1037),(1174,1174),(1233,1233),
            (1371,1371),(1425,1425),(1457,1457),(1493,1493),(1645,1647),
            (1697,1697),(2126,2127),(2165,2168),(2019,2019),(2120,2120),(2150,2150)]
# All explicit listening bounds in round63/voice/g64.md, g65.md and g66.md.
ADDED = {
    'G64': [(4687000,4704000),(4702000,4720000),(4768000,4785000),
            (4784000,4803000),(5338000,5348000)],
    'G65': [(3623000,3716000),(3652000,3669100),(4772500,4783000),
            (5469000,5489000),(5487000,5518000)],
    'G66': [(3261000,3279000),(3278000,3296000),(3276800,3287000),
            (4515000,4533000),(4524500,4530000),(6462000,6476000),
            (3267660,3272000),(3288420,3293370),(6468960,6471300)]}
# Source copy of the twelve prior hashes. The shared branch does not contain round63.
G63 = """label	start_ms	end_ms_exclusive	pcm_sha256
1009	3184000	3207000	6c5e752129060fa5f433245e4cf9309023274a5294e024e40c825a0348995771
1777-1779	5346000	5366000	9a86973590effcbd0eb45f402155181e905b24ca3b87e75968480e1cb47b9345
1777-repeat	5351000	5366500	a79f334ac95c21cd054c4cfcbbb9f0f11a258ec6314a3f74b8575ff12e7daa2b
example	5469000	5480000	ef203110d2da2c85062ad4b219eacbd70896d07781548822e482e983a5b91be4
example-repeat	5470000	5489000	dec1e42674f8025bb66166538aa89c5c454eff5ab63f51cf390b5316df10a944
1830	5518000	5535000	2cabc057c5c4fce074ebdde08ca51e8b8c0a8349262383b3422dff057948cf5b
1830-repeat	5522500	5526500	0a1b03046e658b67b785add948b16a57ff96aee18444d60aea248ca75ea3d260
1833-1838	5530000	5545000	817e978990af98120d2930dcf5ade23797f32ec91abca500a2347db5487af10e
1839-1844	5543000	5559000	24218d2d2c47cbc1ddd54415516ec66cae5aacfc5c4b6cf3c18c9222f96c9218
1843-only	5552370	5555210	cfdc55df6a6dd20c7815e90329ff9521132e93e0dc178a20c0474bda7e7c6601
1843-tail	5555210	5557700	64c53df0a5167fb991eba9cf5c87250e65543fd5b2b1d1f91139cdbde088f13e
1844-context	5554000	5569000	a58ddb5b547d98bf17c156a72bdc20bc55d030ebe65951634fdbfa0cb6a21fbf
"""
FLAC = 'a3a8462dfc87119e6d89b4053bb9268dc98df3e5f8a4c0addad77f1ad02c4f08'
SRT = 'c82c18d8cafd3f4974945a0584457c06ffae876bc6a9530257bd9107bd64465c'
FOCUS = 'b116fc74d9ca616a01a07c6f62782a4874c4efdf72a75620bea7830195b3f3dd'
MAP = 'adc5acf230b7c5381a6eee28ccf98e3dc1d97515b862138834be1b214a047a78'

def check(ok, reason):
    if not ok:
        raise ValueError(reason)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def table(name):
    raw = G63.encode() if name == 'G63' else (HERE / (name+'.tsv')).read_bytes()
    return list(csv.reader(io.StringIO(raw.decode()),delimiter='\t'))[1:]

def sources():
    rows = table('lesson')
    cues = {int(i):(int(a),int(b)) for i,a,b,*_ in rows}
    check(len(rows)==len(cues)==2324 and list(cues)==list(range(1,2325)), 'timeline')
    out = []
    for i,j in PRIORITY:
        out.append((f'S16.{i}-{j}',cues[i][0],cues[j][1],'-'))
    for name,offset,col in [('questions',2,4),('question-context',2,4),('period-voice',2,8),
                            ('voice-103ya6',1,5),('answers-103ya8',1,6),('G63',1,3)]:
        for n,row in enumerate(table(name),2):
            out.append((f'{name}.{n}',int(row[offset]),int(row[offset+1]),row[col]))
    for n,row in enumerate(table('terms-103ya4'),2):
        if '@' in row[-1]:
            last,digest = row[-1].split('@')
            out.append((f'terms-103ya4.{n}',cues[int(row[0])][0],cues[int(last)][1],digest))
    for key,pairs in ADDED.items():
        out.extend((f'{key}.{n}',a,b,'-') for n,(a,b) in enumerate(pairs,1))
    return cues,out

def bounds(cues,a,b):
    lo,hi = a-30000,b+30000
    check(0<=lo<a<b<hi and hi*16<=109763243,'edge')
    for x,y in cues.values():
        if x<lo<y: lo=x
        if x<hi<y: hi=y
    return lo,hi

def merge(items):
    groups=[]
    for lo,hi in sorted(items):
        if groups and groups[-1][1]>=lo:
            groups[-1]=(groups[-1][0],max(groups[-1][1],hi))
        else:
            groups.append((lo,hi))
    return groups

def material(archive):
    with ZipFile(archive) as z:
        for name in ('audio.flac','index.json'):
            check(z.namelist().count(name)==1,'archive member')
        raw=z.read('audio.flac')
        idx=json.loads(z.read('index.json'))
        check(sha(raw)==FLAC and idx['captions']==SRT,'00 digest')
        check((idx['audio_samples'],idx['rate'],idx['channels'])==(109763243,16000,1),'format')
    return raw

def read_clip(src,a,b):
    cmd=['ffmpeg','-nostdin','-v','error','-xerror','-protocol_whitelist','file',
         '-ss',f'{a/1000:.3f}','-f','flac','-i',str(src),'-t',f'{(b-a)/1000:.3f}',
         '-map','0:a:0','-map_metadata','-1','-f','s16le','pipe:1']
    raw=subprocess.check_output(cmd)
    check(len(raw)==32*(b-a),'length')
    return raw

def shortlist(cues,items):
    # Always include all sixteen groups and all unique cuts fully outside captions.
    kept=[]
    gaps=set()
    for row in items:
        key,a,b,_=row
        if key.startswith('S16.'):
            kept.append(row)
        elif (a,b) not in gaps and not any(x<b and a<y for x,y in cues.values()):
            gaps.add((a,b))
            kept.append(row)
    check(len(gaps)==8 and len(kept)==24,'unexpected shortlist')
    return kept

def audit(archive,focus=False):
    cues,items=sources()
    if focus:
        items=shortlist(cues,items)
    spans=[bounds(cues,a,b) for _,a,b,_ in items]
    if focus:
        # 30s alone clips the initial question at 1124 and opening at 1927.
        for i,(_,a,b,_) in enumerate(items):
            for first,last in [(1123,1144),(1927,1949),(2116,2127)]:
                start,end=cues[first][0],cues[last][1]
                if start<=a<b<=end:
                    lo,hi=spans[i]
                    spans[i]=(min(lo,start),max(hi,end))
    groups=merge(spans)
    with tempfile.TemporaryDirectory() as d:
        src=Path(d)/'audio.flac'
        src.write_bytes(material(archive))
        parts=[read_clip(src,x,y) for x,y in groups]
    lines=['source\tstart_ms\tend_excl_ms\tfrom_ms\tuntil_ms\tgroup\tgroup_start\tgroup_end\toffset_ms\tknown_hash\tpcm_sha256\tgroup_pcm_sha256']
    for (key,a,b,prior),(lo,hi) in zip(items,spans,strict=True):
        (i,)=[k for k,(x,y) in enumerate(groups) if x<=lo<hi<=y]
        x,y=groups[i]
        fragment=parts[i][32*(a-x):32*(b-x)]
        check(len(fragment)==32*(b-a) and prior in ('-',sha(fragment)),key)
        lines.append('\t'.join(map(str,[key,a,b,lo,hi,i+1,x,y,a-x,int(prior!='-'),sha(fragment),sha(parts[i])])))
    return ('\n'.join(lines)+'\n').encode(),parts

def verify(report):
    check(sha(report) in (MAP,FOCUS),'different source, boundaries or PCM')

def private_copy(dest,report,parts):
    verify(report)
    expected={int(r[5]):r[-1] for r in csv.reader(io.StringIO(report.decode()),delimiter='\t') if r[0]!='source'}
    check({i:sha(p) for i,p in enumerate(parts,1)}==expected,'parts')
    dest.mkdir(mode=0o700,exist_ok=False)
    inbox=dest/'listen'
    inbox.mkdir(mode=0o700)
    order=list(expected)
    secrets.SystemRandom().shuffle(order)
    index={}
    for i in order:
        name=secrets.token_hex(12)+'.wav'
        with (inbox/name).open('xb') as f, wave.open(f,'wb') as w:
            w.setparams((1,2,16000,0,'NONE',''))
            w.writeframes(parts[i-1])
        with wave.open(str(inbox/name),'rb') as w:
            check(sha(w.readframes(w.getnframes()))==expected[i],'WAV')
        index[name]=dict(group=i,pcm=expected[i])
    with (dest/'private.json').open('x') as f:
        json.dump(index,f)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('archive',type=Path)
    p.add_argument('--focus',action='store_true')
    p.add_argument('--private-copy',type=Path)
    args=p.parse_args()
    report,parts=audit(args.archive,args.focus)
    check(sha(report)==(FOCUS if args.focus else MAP),'selection')
    verify(report)
    if args.private_copy:
        private_copy(args.private_copy,report,parts)
    print(sha(report),len(parts),sum(map(len,parts))//32,'ms')

if __name__=='__main__':
    main()
