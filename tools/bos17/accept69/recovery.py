"""Cross-check the four local L1 packages in an empty directory with a separate reader."""
import tempfile,json,hashlib,zipfile,subprocess,sys,re
from pathlib import Path
def need(v,label):
    if not v: raise ValueError(label)
def sha(b): return hashlib.sha256(b).hexdigest()
def restore(paths,folder):
    for n,p in enumerate(paths):
        out=folder/str(n)
        with zipfile.ZipFile(p) as z:
            need(len(z.namelist())==len(set(z.namelist()))==[400,230,10,12][n],'contents')
            for entry in z.infolist():
                name=entry.filename
                need(re.fullmatch(r'(?:[a-zA-Z0-9._-]+/)?[a-zA-Z0-9._-]+',name) and '..' not in name and 0<entry.file_size<200*1024**2,'name/size')
                dest=out/name
                dest.parent.mkdir(parents=True,exist_ok=True)
                with dest.open('xb') as f: f.write(z.read(entry))
def check(folder):
    a,b,c,d=[folder/str(i) for i in range(4)]
    data=lambda p: json.loads(p.read_bytes())
    idx=data(a/'index.json')
    need(sha((a/'audio.flac').read_bytes())=='a3a8462dfc87119e6d89b4053bb9268dc98df3e5f8a4c0addad77f1ad02c4f08','flac')
    need(sha((a/'index.json').read_bytes())=='bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca','index')
    c1=data(c/'report.json'); c2=data(d/'report.json')
    src=c1['source']; parts=src['part_manifest']
    need(src['status']==src['parts']=='MATCH','Windows compare')
    need([x['part'] for x in parts]==list(range(1,9)) and len({x['sha256'] for x in parts})==8,'parts')
    need(all(x['bytes']==450*1024**2 for x in parts[:7]) and sum(x['bytes'] for x in parts)==src['bytes']==c2['source_bytes']==3575148072,'sizes')
    need(src['sha256']==c2['source_sha256']==idx['video'],'source identity')
    streams=c1['tracks']['streams']
    need([(x['index'],x['codec_type']) for x in streams]==[(0,'video'),(1,'audio')],'tracks')
    need(abs(float(streams[0]['duration'])*60-411614)<0.001,'source video duration')
    need(abs(float(streams[1]['duration'])*idx['rate']-idx['audio_samples'])<1,'source audio duration')
    unique=set()
    for dr,nn in [(a,398),(b,192),(c,9)]:
        images=list(dr.rglob('*.png')); need(len(images)==nn,'count')
        for p in images:
            i=int(p.stem[1:])
            need(sha(p.read_bytes())==idx['frame_hashes'][str(i)],'PNG')
            unique.add(i)
    need(len(unique)==588,'unique PNG')
    want={(x['from_ms'],x['end_ms_exclusive']) for x in c1['media'] if x['end_ms_exclusive']}
    got={(x['start_ms'],x['end_ms_exclusive']) for x in c2['files']}
    need(want==got and len(want)==11 and sum(y-x for x,y in got)==103492,'time ranges')
    for i,row in enumerate(c2['files'],1):
        need(row['file']==f"clip-{i:02}-{row['start_ms']}-{row['end_ms_exclusive']}.mkv",'address')
        f=d/row['file']; need(sha(f.read_bytes())==row['sha256'] and f.stat().st_size==row['size'],'clip')
    print('PASS local restore 4 packages, 588 unique PNG, audio, index, 11 windows. Original video verified by Windows report only.')
if __name__=='__main__':
    if sys.argv[1]=='read': check(Path(sys.argv[2]))
    else:
        need(len(sys.argv)==5,'need 00, E, review and clips ZIPs')
        with tempfile.TemporaryDirectory() as root:
            restore(sys.argv[1:],Path(root))
            subprocess.run([sys.executable,'-IB',__file__,'read',root],check=True)
