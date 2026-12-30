"""Offline replay experiment. Takes a pinned readers.py, never imports the editor."""
import ast, hashlib, json, shutil, sys, tempfile, threading
from pathlib import Path
from types import SimpleNamespace
from collections import Counter

EXPECTED = '9898e5f222d8547fd5bbe4e3286ffee0bdf47857f7f7bbb4c8ca73e84b46c7f2'
FIELDS = ('observations', 'rules', 'gaps')
class IntakeError(Exception): pass

def digest(data):
    return hashlib.sha256(data).hexdigest()

def encode(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()

class Receipts:
    """Refresh only from validated, first-attempt responses of this process."""
    def __init__(self):
        self.entries = {}
        self.lock = threading.Lock()
        self.hits = Counter()
        self.profile = {'A':'sim-A/v1/test', 'B':'sim-B/v1/test'}

    def identify(self, meta, side, stage, label, ids, prompt, pics):
        profile = self.profile.get(side)
        if not profile or not meta.get('video_hash'):
            return None
        files = [(p.name, digest(p.read_bytes())) for p in pics]
        return digest(encode([EXPECTED, meta['video_hash'], profile, side, stage,
                              label, ids, prompt, files]))

    def fetch(self, key, verify, stage):
        if key is None: return None
        with self.lock:
            record = self.entries.get(key)
        if record is None: return None
        body, checksum = record
        if digest(body) != checksum: return None
        data = json.loads(body)
        if data['key'] != key: return None
        try:
            result = verify(data['reply'])
        except (IntakeError, ValueError, KeyError, TypeError):
            return None
        with self.lock: self.hits[stage] += 1
        return result

    def save(self, key, reply):
        if key is None: return
        body = encode(dict(key=key, reply=reply))
        with self.lock: self.entries[key] = (body, digest(body))

def adapt(source):
    # Hook only after all checks on media, before reserving the next request.
    start = '            for attempt in range(2):'
    end = '            dump(path,dict(input=digest,side=side,images=ids,reply=reply,'
    if source.count(start) != 1 or source.count(end) != 1:
        raise ValueError('marker mismatch')
    return source.replace(start, """            token=receipts.identify(meta,side,stage,label,ids,prompt,pics)
            saved=receipts.fetch(token,verified,stage)
            if saved is not None:
                if stopped.is_set():raise IntakeError('Остановлено.')
                return saved
""" + start).replace(end, """            if not attempt:receipts.save(token,reply)
""" + end)

def load(raw, replay):
    if digest(raw) != EXPECTED: raise ValueError('wrong readers.py')
    tree = ast.parse(adapt(raw.decode()) if replay else raw.decode())
    wanted = {'RangeError','validate','flatten','group_notes','evidence','ordered','review_one'}
    scope = dict(globals(), print=lambda *a, **kw:None, clean=lambda x:None,
                 stamp=str, linked=lambda p:p.is_symlink(), watch=SimpleNamespace(emit=lambda *a:None),
                 dump=lambda path,obj:path.write_bytes(encode(obj)))
    selected = []
    for n in tree.body:
        if isinstance(n, ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in {'GUIDE','FMT','NAMES','VERSION'}:
            scope[n.targets[0].id] = ast.literal_eval(n.value)
        if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in wanted:
            if n.name == 'review_one':
                # Replace the one external delivery import by a controlled lesson key.
                assert isinstance(n.body[0], ast.ImportFrom) and n.body[0].module == 'delivery'
                del n.body[0]
            selected.append(n)
    scope['source_id'] = lambda folder, meta:(meta['revision'],)
    exec(compile(ast.Module(body=selected,type_ignores=[]),'<pinned subset>','exec'),scope)
    return scope

def directory(parent, name):
    p = parent/name
    p.mkdir(exist_ok=True)
    return p

def pic(i): return f'pic-{i}.png'

def materialize(folder, images, tmp):
    p = tmp/'sheet.png'
    p.write_bytes(encode([digest((folder/pic(x['i'])).read_bytes()) for x in images]))
    return [p]

def run(scope, receipts, revision, n=378, edits=(), image=None, sides='AB',
        video='video1', retry=False):
    calls, quota = Counter(), Counter()
    def take(side, retry, cancel):
        quota[side] += 1
    def model(side, exe, prompt, pics, tmp):
        fmt, data = map(json.loads,prompt.splitlines()[-2:])
        stage = 'board' if 'detail' in fmt else 'zoom' if pics else 'merge'
        calls[stage] += 1
        if retry and sum(calls.values()) == 1: return {}
        # Simulate independent clients using every byte in the actual prompt and photos.
        signature = digest(encode([side, prompt, [(p.name, digest(p.read_bytes())) for p in pics]]))
        if pics: fmt['links'] = [[data['lines'][0][0],data['shots'][0][0]]]
        if stage=='board': fmt['detail'] = fmt['anchors']
        return dict(fmt, **{field:field+signature for field in FIELDS})
    scope.update(request=model, receipts=receipts)
    limit=SimpleNamespace(client=lambda side:side, width=1, gate=None, take=take,
                          sheets=SimpleNamespace(materialize=materialize))
    meta=dict(revision=revision, video_hash=video)
    lines=[[i+1,str(i),'cue '+str(i)+(' edit' if i in edits else '')] for i in range(n)]
    output = {}
    with tempfile.TemporaryDirectory() as temp:
        folder = directory(Path(temp),'parts')
        blocks = []
        for i,(number,stamp,text) in enumerate(lines):
            (folder/pic(i)).write_bytes(encode([i,i==image]))
            blocks.append(dict(first=i,last=i,shots=[dict(i=i,t=i)],
                       lines=[dict(number=number,stamp=stamp,text=text)],
                       context=lines[max(0,i-1):i]+lines[i+1:i+2]))
        for side in sides:
            progress=dict(parts=0,cues=0,pictures=0)
            result=scope['review_one'](folder,meta,side,limit,blocks,None,progress)
            output[side]=(result,progress)
    assert sum(quota.values())==sum(calls.values())
    return encode(output), calls, quota

def test(raw):
    plain, cached = load(raw,False),load(raw,True)
    r = Receipts()
    edits=[40,130,220,310,311]
    a, cold, _ = run(cached,r,'old')
    b, full, _ = run(plain,None,'new',edits=edits)
    c, delta, quota = run(cached,r,'new',edits=edits)
    assert a!=b and b==c and full==cold
    assert delta['board']==delta['zoom']==26 and full==delta+r.hits
    print('readers.py',EXPECTED)
    print('synthetic, 378 blocks x 2 sides, 5 edits, 13 blocks incl context, all request zoom')
    print('full',dict(full),sum(full.values()))
    print('replay',dict(delta),sum(delta.values()),'per side',dict(quota))
    print('hits',dict(r.hits),'saved %.2f%%'%(100*sum(r.hits.values())/sum(full.values())))
    print('identical output and evidence',digest(c))
    # Small adversarial fixtures keep each control independent.
    def trial(**kw): return run(cached,r,'test',n=2,sides='B',**kw)
    r=Receipts()
    before, _, _=trial()
    assert not trial()[1]
    assert trial(image=1)[1]==Counter(board=1,zoom=1,merge=1)
    assert trial(video='video2')[1]==Counter(board=2,zoom=2,merge=1)
    r.profile['B']='sim-B/v2/test'
    assert sum(trial()[1].values())==5
    r.profile['B']=None
    assert sum(trial()[1].values())==5
    r=Receipts()
    trial(retry=True)
    assert trial()[1]['board']==1
    r=Receipts()
    trial()
    token=next(iter(r.entries))
    body,checksum=r.entries[token]
    r.entries[token]=(body+b' ',checksum)
    assert trial()[1]==Counter(board=1)
    obj=json.loads(body)
    obj['reply']['anchors']=[999]
    bad=encode(obj)
    r.entries[token]=(bad,digest(bad))
    assert trial()[1]==Counter(board=1)
    assert trial()[0]==before
    print('PASS unchanged, image bytes, video, profile change/unknown, retry exclusion, damage, invalid anchor')
    print('external calls 0, actual speed unknown')

if __name__=='__main__':
    if not __debug__: raise RuntimeError('enable assertions')
    test(sys.stdin.buffer.read() if sys.argv[1]=='-' else Path(sys.argv[1]).read_bytes())
