"""Only a new disposable directory, with exact upstream file fingerprints."""
from pathlib import Path
from hashlib import sha256
import sys
src, dest = map(Path, sys.argv[1:])
changes = {
'keeper.js': ('eb5db39666484e75dcf62e2345a1517c1c0572ac1d94839f6ac16c47764c3287', [
("function open({io,get,","function open({io,get,requireVerified=false,"),
(" const src=Source.make", " if(requireVerified)engine+=':verified-v1';\n const src=Source.make"),
('events=Trade.advance(x,d.closed,tf,rules(),{funding,now:d.now});',
 '''const cfg=rules(), blocked=requireVerified&&s.mode==='auto'&&!alive();
   // Continue accounting for old commitments. Suppress new plans only.
   if(blocked)cfg.late=-Infinity;
   events=Trade.advance(x,d.closed,tf,cfg,{funding,now:d.now});
   if(blocked)for(const e of events)if(e.why==='late'&&d.now-e.t<=LATE)e.why='unverified';'''),
('return risk>0?{d:plan.d', 'return risk>0&&Trade.enough(s.trade.equity,price[1],plan.stop,rules())?{d:plan.d')]),
'trade.js': ('68cacc8ba378401bb8e21ac970b30c9c40919f43351a84bb41587d9ac49c9dea', [
('advance,finish,atr};','advance,finish,atr,enough};')]),
'market.js': ('07f61183c0ddd9bd82c485475559ab4346b04ade1da7256a60c7e55938c3f87e', [
('const end=next(rows.at(-1)[0],f);',"""if(rows.at(-1)[0]>now)throw Error('Повторить опрос времени и свечей.');
 const end=next(rows.at(-1)[0],f);""")])}
files = {p.name:p.read_bytes() for p in src.iterdir() if p.suffix in ('.js','.cjs') and p.is_file() and not p.is_symlink()}
for name,(fingerprint,edits) in changes.items():
    if sha256(files[name]).hexdigest()!=fingerprint: raise ValueError(name)
    s = files[name].decode()
    for a,b in edits:
        if s.count(a)!=1: raise ValueError(a)
        s=s.replace(a,b)
    files[name]=s.encode()
dest.mkdir()
for name,b in files.items(): (dest/name).write_bytes(b)
