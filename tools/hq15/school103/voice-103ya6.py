"""Check references and clip boundaries only, never transcribe or export media."""
from pathlib import Path
from zipfile import ZipFile
import sys
from cut_check import records, require, ROOT, sha
from clip_check import master

# Main disjoint intervals. Additional rows are named internal boundaries.
RANGES=[(753,755),(796,810),(815,819),(1025,1034),(1035,1039),
        (1491,1496),(2084,2091),(2175,2183),(2184,2207)]
def trace(z,e):
    cues,groups,_,address,times,_,images,hh=records(z,e)
    pcm=master(z)
    def start(i):
        return cues[i-1][1]
    def end(i):
        return cues[i-1][2]
    require(times[197000]==start(1038)-7==end(1037)+133 and
            197000 in groups[0] and len(groups[1037])==1 and
            times[196826]==3280433 and 196826 in groups[1037],'interruption')
    require(times[388250]==6470833 and 388250 in groups[0] and
            [n for n in times if end(2182)<=times[n]<start(2183)]==[388250],'repeat')
    require(all(end(k)<start(m) for (_,k),(m,_) in zip(RANGES,RANGES[1:])),'overlap')
    for n,loc in [(197000,(160,2,2)),(386750,(366,9,1))]:
        raw=e.read('frames/f%08d.png'%n)
        require(sha(raw)==hh[str(n)] and address[n]==loc,'visual')
    windows=[(f'{i}-{j}',start(i),end(j)) for i,j in RANGES]
    windows.extend([('1034/1035',end(1034),start(1035)),('1037a',start(1037),times[196826]),
                    ('1037b',times[196826],end(1037)),('1037/1038',end(1037),start(1038)),
                    ('2182/2183',end(2182),start(2183))])
    rows=['range\tstart_ms\tend_excl_ms\tindex_n\tavailable_png\tpcm16k_sha256']
    for ref,a,b in windows:
        ids=[n for n,t in times.items() if a<=t<b]
        saved=[n for n in ids if n in images]
        if ref in ('1035-1039','1037/1038'):
            require(saved==[197000],'graphic')
        if ref=='2175-2183':
            require(saved==[386750],'color')
        if ref=='2184-2207':
            require(not saved,'demo')
        rows.append('\t'.join(map(str,[ref,a,b,len(ids),','.join(map(str,saved)) or '-',
                                     sha(pcm[a*32:b*32])])))
    return ('\n'.join(rows)+'\n').encode()

if __name__=='__main__':
    require(len(sys.argv) in (3,4) and sys.argv[3:] in ([],['--write']),'00.zip E.zip [--write]')
    with ZipFile(sys.argv[1]) as z,ZipFile(sys.argv[2]) as e:
        data=trace(z,e)
    path=ROOT/'voice-103ya6.tsv'
    if sys.argv[3:]:
        path.write_bytes(data)
    require(path.read_bytes()==data,'different evidence')
    print(sha(data))
