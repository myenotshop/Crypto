"""Offline inventory. No media are written out. Call with 00.zip, E.zip, L1-Original.html."""
import sys,zipfile,json,hashlib,base64,re
from pathlib import Path
from collections import Counter
sha=lambda x:hashlib.sha256(x).hexdigest()
with zipfile.ZipFile(sys.argv[1]) as z,zipfile.ZipFile(sys.argv[2]) as e:
    idx=json.loads(z.read('index.json'))
    hashes={int(k):v for k,v in idx['frame_hashes'].items()}
    assert len(set(hashes.values()))==len(hashes)==16673
    def frames(bundle):
        result={}
        for path in bundle.namelist():
            if not path.endswith('.png'): continue
            k=int(Path(path).stem[1:])
            assert k not in result and sha(bundle.read(path))==hashes[k]
            result[k]=hashes[k]
        return result
    a,b=frames(z),frames(e)
    assert z.testzip() is None and e.testzip() is None
    print('00, E, shared, unique',len(a),len(b),len(a.keys()&b.keys()),len(a|b))
    print('audio',idx['audio_samples'],idx['rate'],idx['channels'])
    html=Path(sys.argv[3]).read_text(encoding='utf-8-sig')
    matches=re.findall(r'data:(image/[^;]+|video/[^;]+|audio/[^;]+);base64,([A-Za-z0-9+/=]+)',html)
    print('html',Counter(t for t,_ in matches))
    extra={sha(base64.b64decode(s,validate=True)) for t,s in matches if t.startswith('image/')}
    available=set(a)|set(b)|{i for i,h in hashes.items() if h in extra}
    print('additional exact PNG',len(available)-len(a|b))
    for i in [245723,264071,298064,298292,286006,286073,384886]:
        print(i, 'present' if i in available else 'missing')
    for start,end in [(298064,298292),(328255,328660)]:
        print(start,end,'indices',sum(start<k<end for k in hashes),'inner PNG',sum(start<k<end for k in available),'edges',start in available,end in available)
