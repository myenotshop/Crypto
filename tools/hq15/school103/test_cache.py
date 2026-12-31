"""Teacher's controls. Real 00 + E and v2 addresses, synthetic timeline and 8 small parts."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from unittest.mock import patch
import cache_review as cr
from cut_check import ROOT, records, require


def dump(data):
    return json.dumps(data, separators=(',', ':')).encode('ascii')


def rejected(fn, *args):
    try:
        with redirect_stdout(io.StringIO()):
            fn(*args)
    except (OSError, cr.Invalid):
        return 1
    raise AssertionError('expected rejection')


def test_images(base, z, e):
    cues, by_cue, _, addresses, times, zoom, saved, hashes = records(z, e)
    wanted = {245723:(4095383,1326,(215,6,3),''),
              264071:(4401183,1443,(239,5,2),'B'),
              298064:(4967733,1661,(287,7,4),'AB'),
              298292:(4971533,0,(287,12,4),'B')}
    require(set(wanted) == set(cr.TARGETS), 'questions')
    for n,(ms, cue, place, enlarged) in wanted.items():
        require((times[n],addresses[n],zoom[n]) == (ms,place,enlarged) and
                n in by_cue[cue] and n not in saved, 'address')
        require(all('frames/'+cr.name(n) not in a.namelist() for a in (z,e)), 'missing')
    require(times[298292] - cues[1661][2] == 13, 'between subtitles')
    require(all(not any(a < i < b for i in times) for a,b in cr.GAPS), 'gaps')
    for n in saved:
        leaf = 'frames/'+cr.name(n)
        found = [ar for ar in (z,e) if leaf in ar.namelist()]
        require(found and all(cr.sha(ar.read(leaf)) == hashes[str(n)] for ar in found),
                'saved file vs map')
    print('real PNG matched',len(saved))
    checksums = {cr.name(int(i)):v for i,v in hashes.items()}
    require(len(checksums) == len(times) == 16673 and
            cr.signature(times,checksums) == cr.MAP, 'pinned list')
    key = 'a'*64
    folder = base/'EnotL1-015'/'EnotQuick'/cr.VIDEO[:24]/key[:18]
    folder.mkdir(parents=True)
    bad = 0
    with patch.dict('os.environ', LOCALAPPDATA=str(base)):
        require(cr.locate() == folder, 'auto')
        extra = folder.with_name('b'*18)
        extra.mkdir()
        bad += rejected(cr.locate)
        extra.rmdir()
    srt = (ROOT/'../../../курс-транскрипции/1. Лекція Структура ринку.srt').read_bytes()+b'\n'
    (folder/'subtitles.srt').write_bytes(srt)
    checksums['subtitles.srt'] = cr.sha(srt)
    samples = (245457,264046,295880,303211)
    for n in samples:
        src = 'frames/'+cr.name(n)
        raw = (z if src in z.namelist() else e).read(src)
        (folder/cr.name(n)).write_bytes(raw)
    meta = dict(key=key,source_sha256=cr.VIDEO,count=cr.COUNT,frame_base=0,
                picks=[dict(i=i,t=ms/1000,change=0.0) for i,ms in times.items()])
    timeline = folder/'timeline.csv'
    with timeline.open('wb') as out:
        out.write(b'frame,time_s,mafd_percent\n')
        for i in range(cr.COUNT):
            t = times[i]/1000 if i in times else round(i/60,6)
            x = 0.5 if i in (274030,274031,294381,286072,384887,385127,385227) else 0.0
            out.write(f'{i},{t},{x}\n'.encode())
    original = timeline.read_bytes()
    checksums['timeline.csv'] = cr.sha(original)

    def seal():
        data = dump(meta)
        (folder/'lesson.json').write_bytes(data)
        checksums['lesson.json'] = cr.sha(data)
        (folder/'receipt.json').write_bytes(dump(dict(key=key,hashes=checksums)))

    seal()
    rows, peaks = cr.review(folder)
    require(all(r[-1]=='MISSING' for r in rows) and len(rows)==4, 'no invented PNG')
    require([len(v[1]) for v in peaks.values()]==[2,1,106,1,1,2], 'ties including zero')
    require([[i for i,_ in peaks[g][1]] for g in cr.GAPS[3:]] ==
            [[286072],[384887],[385127,385227]], 'first and last interior samples')
    require(all(r[-1]=='MATCH' for r in cr.review(folder,samples)[0]), 'nearby real PNG')
    probe = folder/cr.name(samples[0])
    old = probe.read_bytes()
    damaged = bytes([old[0]^1])+old[1:]
    probe.write_bytes(damaged)
    require([r[-1] for r in cr.review(folder,samples)[0]] ==
            ['UNVERIFIED','MATCH','MATCH','MATCH'], 'one damaged PNG')
    checksums[probe.name] = cr.sha(damaged)
    seal()
    bad += rejected(cr.review,folder)
    probe.write_bytes(old)
    checksums[probe.name] = cr.sha(old)
    meta['picks'][0]['t'] += 0.001
    seal()
    bad += rejected(cr.review,folder)
    meta['picks'][0]['t'] -= 0.001
    meta['source_sha256'] = '0'*64
    seal()
    bad += rejected(cr.review,folder)
    meta['source_sha256'] = cr.VIDEO
    seal()
    timeline.write_bytes(original[:-4])
    bad += rejected(cr.review,folder)
    for altered in (original[:original.rfind(b'\n',0,-1)+1],
                    original.replace(b'\n1,',b'\n2,',1),
                    original.replace(b'0,0.0,0.0\n',b'0,0.0,1.0\n',1)):
        require(altered != original, 'timeline mutation')
        timeline.write_bytes(altered)
        checksums['timeline.csv'] = cr.sha(altered)
        seal()
        bad += rejected(cr.review,folder)
    print('real addresses',len(times),'missing',len(rows),'real controls',len(samples),
          'damaged detected 1, cache refusals',bad)


def test_parts(base):
    root = base/'L1-Unpacked'
    paths = [root/f'L1-{i:02d}-of-08'/'video.bin' for i in range(1,9)]
    src = base/'source'
    data = [bytes([i])* (29 if i==8 else 60) for i in range(1,9)]
    for path,raw in zip(paths,data):
        path.parent.mkdir(parents=True)
        path.write_bytes(raw)
    content = b''.join(data)
    src.write_bytes(content)
    args = (root,src,60,cr.sha(content))
    with redirect_stdout(io.StringIO()):
        require(cr.compare(*args)==len(content),'small ordered comparison')
    bad = rejected(cr.compare,root,src,60)
    paths[0].write_bytes(data[1])
    paths[1].write_bytes(data[0])
    bad += rejected(cr.compare,*args)
    paths[0].write_bytes(data[0])
    paths[1].write_bytes(data[1])
    for wrong in (data[-1]+b'+',data[-1][1:],b'',b'x'+data[-1][1:]):
        paths[-1].write_bytes(wrong)
        bad += rejected(cr.compare,*args)
    paths[-1].unlink()
    bad += rejected(cr.compare,*args)
    paths[-1].write_bytes(data[-1])
    src.write_bytes(content[:-1]+b'x')
    bad += rejected(cr.compare,*args)
    src.write_bytes(content)
    extra = paths[0].with_name('extra')
    extra.touch()
    bad += rejected(cr.compare,*args)
    extra.unlink()
    paths[1].unlink()
    paths[1].hardlink_to(paths[0])
    bad += rejected(cr.compare,*args)
    paths[1].unlink()
    paths[1].write_bytes(data[1])
    capture = cr.snapshot
    def remove_on_recheck(*params):
        if spy.call_count == 2:
            paths[-1].unlink()
        return capture(*params)
    with patch.object(cr,'snapshot',side_effect=remove_on_recheck) as spy:
        bad += rejected(cr.compare,*args)
    print('synthetic video only, parts 8, refusals',bad)


if __name__ == '__main__':
    with TemporaryDirectory() as tmp, ZipFile(sys.argv[1]) as z, ZipFile(sys.argv[2]) as e:
        test_images(Path(tmp),z,e)
        test_parts(Path(tmp))
