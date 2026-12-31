"""Local review ledger for two documented exceptions. No media export."""
import sys,zipfile,hashlib,json
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'gaps52'))
from lesson import load_inputs,refresh,Memory
from gaps import sha
GROUPS={'CONF':([1494],[271178,271283,271385]),'BOS':([2166,2167],[384853,385228,385366])}

def receipt(archive):
    with zipfile.ZipFile(archive) as z:
        index=json.loads(z.read('index.json'))
        audio=hashlib.sha256()
        with z.open('audio.flac') as f:
            for part in iter(lambda:f.read(1048576),b''):audio.update(part)
        if audio.hexdigest()!='a3a8462dfc87119e6d89b4053bb9268dc98df3e5f8a4c0addad77f1ad02c4f08':
            raise ValueError('audio identity')
        result=dict(video=index['video'],audio=audio.hexdigest(),reviewed={})
        for event,(ids,frames) in GROUPS.items():
            for number in frames:
                h=sha(z.read(f'frames/f{number:08}.png'))
                if index['frame_hashes'][str(number)]!=h:raise ValueError('frame identity')
                result['reviewed'][str(number)]=h
        return result

def update(db,course,archive):
    check=receipt(archive)
    if check!=json.loads((here/'verified.json').read_bytes()):raise ValueError('different evidence')
    with Memory(db) as m:
        v,view=refresh(m,load_inputs(course))
        if view.get('policy_recheck') or view['changed']:raise ValueError('recheck original sources')
        records={}
        for event,(ids,frames) in GROUPS.items():
            for n in ids:
                if view['observations'][str(n)]['state']!='conflict':raise ValueError('check discrepancy')
            records[event]=dict(cues=ids,frames=frames,verdict='accepted_in_displayed_case',
                geometry='third_body_returns',generalize=False)
        return m.record('L1','context-53',dict(parent_revision=v,policy=view['policy'],
            sources=view['source_versions'],proof=check,observations=records,universal_threshold=None,
            future_case='abstain_if_return',automatic_rules=[],exam=False))
if __name__=='__main__':
    print(json.dumps(update(*sys.argv[1:]),sort_keys=True))
