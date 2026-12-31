"""Offline control. One sequential audio decode to compare with independent FLAC seeks."""
import csv, io, sys, re, tempfile, json
from pathlib import Path
from zipfile import ZipFile
from clip_check import master
from source_clock import srt, sha
import hearing_103ya10 as h

def rejected(fn,*args):
    try:
        fn(*args)
    except (ValueError, FileExistsError):
        return
    raise AssertionError('accepted altered evidence')

def test(archive):
    if not __debug__:
        raise RuntimeError('enable assertions')
    s=(h.HERE/'../../../курс-транскрипции/1. Лекція Структура ринку.srt').read_bytes()
    assert sha(s+b'\n')==h.SRT
    c={i:(a,b) for i,a,b,_ in srt(s)}
    assert c==h.sources()[0]
    with ZipFile(archive) as z:
        pcm=master(z)
    for focus,filename,count,n,ms in [(False,'hearing-103ya10.tsv',122,21,2917380),
                                      (True,'focus-103ya10.tsv',24,16,1206600)]:
        data,parts=h.audit(archive,focus)
        h.verify(data)
        assert data==(h.HERE/filename).read_bytes()
        rows=list(csv.reader(io.StringIO(data.decode()),delimiter='\t'))[1:]
        assert len(rows)==count and len(parts)==n and sum(map(len,parts))==32*ms
        groups=sorted({(int(r[6]),int(r[7])) for r in rows})
        assert all(a[1]<b[0] for a,b in zip(groups,groups[1:]))
        mask=bytearray(len(pcm)//32)
        for key,*vals in rows:
            a,b,lo,hi,i,x,y,pos,old=map(int,vals[:-2])
            assert groups[i-1]==(x,y) and x<=lo<=a-30000<b+30000<=hi<=y
            assert x+pos==a and vals[-2]==sha(pcm[32*a:32*b])
            assert vals[-1]==sha(pcm[32*x:32*y])
            assert parts[i-1][32*pos:32*(pos+b-a)]==pcm[32*a:32*b]
            assert all(not (l<lo<r or l<hi<r) for l,r in c.values())
            mask[lo:hi]=b'1'*(hi-lo)
        assert mask.count(b'1')==ms
        for (x,y),p in zip(groups,parts):
            assert p==pcm[32*x:32*y]
        rejected(h.verify,data[:-1])
        rejected(h.verify,data.replace(b'2007860',b'2007861',1))
        rejected(h.verify,data+data.splitlines()[1])
        rejected(h.verify,b'\n'.join(data.splitlines()[:-1])+b'\n')
        if focus:
            for left,right in [(1123,1144),(1927,1949),(2116,2127)]:
                assert all(mask[c[left][0]:c[right][1]])
            assert all(mask[6291560:6310380]) and all(mask[6468960:6471300])
            with tempfile.TemporaryDirectory() as t:
                out=Path(t)/'private'
                rejected(h.private_copy,out,data,parts[:-1])
                rejected(h.private_copy,out,data,[parts[0][2:]+b'xx']+parts[1:])
                assert not out.exists()
                h.private_copy(out,data,parts)
                private=json.loads((out/'private.json').read_text())
                wav=list((out/'listen').iterdir())
                assert len(wav)==len(private)==n
                for f in wav:
                    assert re.fullmatch('[0-9a-f]{24}\\.wav',f.name)
                    raw=f.read_bytes()
                    assert raw[:4]==b'RIFF' and raw[36:40]==b'data'
                    assert raw[44:]==parts[private[f.name]['group']-1]
                rejected(h.private_copy,out,data,parts)
        print(filename,count,n,ms,'OK')

if __name__=='__main__':
    test(sys.argv[1])
