"""Evidence pointer only. Check source identities. Never overwrite subtitles."""
from pathlib import Path
import sys,json,hashlib
if not __debug__:raise RuntimeError("checks require normal Python mode")
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'gaps52'))
from gaps import parse,sha
src=Path(sys.argv[1])
audio=Path(sys.argv[2])
base=json.loads((here.parent/'school61'/'evidence.json').read_bytes())
name=next(p for p in base['sources'] if p.endswith('.srt'))
sub=(src/name).read_bytes()
assert sha(sub)==base['sources'][name]
with audio.open('rb') as f: audio_sha=hashlib.file_digest(f,'sha256').hexdigest()
assert audio_sha==json.loads((here.parent/'school53'/'verified.json').read_bytes())['audio']
cues=parse(sub)
notes=json.loads((here/'cue_notes.json').read_bytes())
# Only successfully heard segments. Continuous speech window is a union, never count overlaps twice.
windows=[[a*1000,b*1000] for a,b in [(5217,6860)]]
mapping={}
for ix,(a,b,t,description) in enumerate(notes,1):
    for k in range(a,b+1):
        assert k not in mapping
        row=cues[k];l=row['start_ms'];r=row['end_ms']
        mapping[k]=[ix,l,r,any(l>=x and r<=y for x,y in windows)]
previous=set(map(int,json.loads((here.parent/'school65'/'cue_index.json').read_bytes())['records']))
previous.update(map(int,json.loads((here.parent/"school66"/"cue_index.json").read_bytes())["records"]))
previous.update(map(int,json.loads((here.parent/"school67"/"cue_index.json").read_bytes())["records"]))
previous.update(map(int,json.loads((here.parent/"school69"/"cue_index.json").read_bytes())["records"]))
previous.update(map(int,json.loads((here.parent/"school70"/"cue_index.json").read_bytes())["records"]))
previous.update(map(int,json.loads((here.parent/"school72"/"cue_index.json").read_bytes())["records"]))
previous.update(map(int,json.loads((here.parent/"school74"/"cue_index.json").read_bytes())["records"]))
previous.update(map(int,json.loads((here.parent/"school75"/"cue_index.json").read_bytes())["records"]))
previous.update(map(int,json.loads((here.parent/"school76"/"cue_index.json").read_bytes())["records"]))
previous.update(map(int,json.loads((here.parent/"school78"/"cue_index.json").read_bytes())["records"]))
if list(mapping)!=sorted(set(cues)-previous):raise ValueError("wrong coverage")
assert not previous.intersection(mapping)
left=min(set(cues)-previous-set(mapping),default=None)
def expand(v):
    for seg in v.split(','):
        bits=seg.split('-')
        yield from range(int(bits[0]),int(bits[-1])+1)
pending=set(expand(json.loads((here.parent/'school61'/'inventory.json').read_bytes())['still_to_classify_outside_map']))
total=sum(b-a for a,b in windows)
print(json.dumps(dict(subtitles=sha(sub),audio=audio_sha,windows_ms=windows,
    next_unmapped=left,duration_ms=total,addressed=len(mapping),within_heard_intervals=sum(x[-1] for x in mapping.values()),
    previously_outside_links=len(pending&set(mapping)),cumulative=len(previous|set(mapping)),outside_not_yet_routed=len(pending-previous-set(mapping)),
    columns=['note_number','start_ms','end_ms','inside_listened_window_not_verbatim_verification'],
    main_screen_verified=False,second_audio_reviewer=False,exam_credit=False,records=mapping),
    ensure_ascii=False,indent=1))
