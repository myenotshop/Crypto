"""Locate the longest silent run in the specified SRT gap. No export of audio."""
import subprocess,sys,hashlib,re,json
from pathlib import Path
audio=Path(sys.argv[1])
with audio.open('rb') as stream:
    if hashlib.file_digest(stream,'sha256').hexdigest()!=json.loads((Path(__file__).resolve().parent.parent/'school53/verified.json').read_bytes())['audio']:raise ValueError('source')
a,b=1448780,1646350
raw=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-ss','1448.780','-i',str(audio),'-t','197.570','-f','s16le','-'])
if len(raw)!=(b-a)*32:raise ValueError('length')
# Each sample is a two-byte little endian signed integer.
flags=bytes(1 if x or y else 0 for x,y in zip(raw[::2],raw[1::2]))
p,q=max((m.span() for m in re.finditer(b'\x00+',flags)),key=lambda x:x[1]-x[0])
print(json.dumps(dict(start_ms=a,end_ms=b,total_samples=len(flags),nonzero=flags.count(1),
    longest_zero_start_s=a/1000+p/16000,longest_zero_end_s=a/1000+q/16000,zero_duration_s=(q-p)/16000,
    video_checked=False,missing_words_inferred=False),indent=2))
