"""First instructor only. Check addresses and split words, never infer a rule from proximity."""
from zipfile import ZipFile
import sys, re
from cut_check import records, require, ROOT, sha, fixed, SOURCE
from clip_check import master

# Overlaps with context rows are deliberate. [a,b) are listening cuts, not phoneme timestamps.
CUTS=[
 ('repeat-context',3542640,3611020),('first-reading',3547400,3556060),
 ('second-reading',3569260,3581760),('repair',3579560,3581760),
 ('between-1134-1135',3581760,3582640),('first-answer-with-end',3581760,3583140),
 ('later-example',3582640,3603020),('second-question-tail',3603020,3603783),
 ('second-answer-start',3603783,3604400),('second-answer-end',3604400,3604920),
 ('explanation',3604920,3611020),('influence-context',5762530,5824440),
 ('influence-repeat',5790930,5798250),('before-1941',5798250,5802940),
 ('transition',5802940,5804580),('before-next-question',5804580,5807460),
 ('bos-question',5807460,5811460),('yes-1945',5811640,5811880),
 ('yes-1945-with-end',5811640,5812180),('repeat-tail',5815780,5816740),
 ('bos-explanation',5816740,5824440)]
def trace(z,e):
    cues,g,_,addr,ts,zoom,available,h=records(z,e)
    pcm=master(z)
    owners={n:k for k,ns in g.items() for n in ns}
    base=ROOT/'../../../учебная-база/видео-разборы/v2'
    meta=fixed((base/(SOURCE+'.json')).read_bytes(),'48e6dc4c6ed71cb03f852f5951fb96c66efc6f9f60dc8e825c922f29f54d41aa')
    parts=[]
    for digest in meta['chunks']:
        parts.extend(fixed((base/'parts'/SOURCE/(digest+'.json')).read_bytes(),digest))
    links={}
    for j in (180,181,331,332):
        for side,name in zip('AB',('Codex','Claude Code')):
            s=parts[j-1][name]['observations'].rsplit('гипотезы):',1)[1]
            for a,n in re.findall(r'(\d+)→(\d+)',s):
                if int(a) in [1134,1142,1941,1942,1945]:
                    links.setdefault((side,int(a)),[]).append(int(n))
    require(links=={('A',1134):[214840],('B',1134):[214840],
                    ('A',1142):[216158,216227],('B',1142):[216094,216143,216158],
                    ('A',1942):[348251,348282],('B',1941):[348007],
                    ('B',1942):[348184,348251,348281],
                    ('A',1945):[348282,348706],('B',1945):[348706]},'old hypotheses')
    require([owners[n] for n in links['B',1142]]==[1140,1141,1141] and
            [owners[n] for n in links['B',1942]]==[1941,1942,0],'crossing')
    require(ts[348282]==cues[1941][2]+120 and ts[347921]==cues[1939][2]+433,'edges')
    require(cues[1133][2]==3581760 and cues[1134][1]==3582640 and
            cues[1141][1:3]==(3603020,3604560) and
            [ts[n] for n in g[1142]]==[3603783,3604400] and
            cues[1940][1]-cues[1939][2]==4690 and cues[1942][1]-cues[1941][2]==2880,
            'cuts')
    for n,archive in [(215987,e),(347737,z),(347921,e)]:
        require(sha(archive.read('frames/f%08d.png'%n))==h[str(n)],'image')
    rows=['window\tstart_ms\tend_excl_ms\tSRT_overlap\tindex_n\tPNG\tPCM16k_sha256']
    for name,a,b in CUTS:
        lines=[i for i,x,y,_ in cues if y>a and x<b]
        frames=[n for n,t in ts.items() if a<=t<b]
        png=[n for n in frames if n in available]
        if name=='between-1134-1135':
            require(not lines and not frames and b-a==880,'gap')
        if name=='transition':
            require(lines==[1941,1942] and frames==[348184,348251] and not png,'transition')
        if name=='repeat-context':
            require(png==[215987] and lines==list(range(1123,1145)),'example')
        if name=='influence-context':
            require(png[-1]==347921 and lines==list(range(1927,1950)),'influence')
        clip=pcm[a*32:b*32]
        require(len(clip)==(b-a)*32,'PCM')
        join=lambda ids: ','.join(map(str,ids)) or '-'
        rows.append('\t'.join(map(str,(name,a,b,join(lines),len(frames),join(png),sha(clip)))))
    return ('\n'.join(rows)+'\n').encode()

if __name__=='__main__':
    require(len(sys.argv) in (3,4) and sys.argv[3:] in ([],['--write']),'00.zip E.zip [--write]')
    with ZipFile(sys.argv[1]) as z, ZipFile(sys.argv[2]) as e:
        data=trace(z,e)
    out=ROOT/'answers-103ya8.tsv'
    if sys.argv[3:]:
        out.write_bytes(data)
    require(data==out.read_bytes(),'table')
    print(len(CUTS),sha(data))
