"""Instructor index, not input for a learner. All processing local."""
import json
import sys
from collections import defaultdict, Counter
from zipfile import ZipFile
from cut_check import records, require, sha, ROOT
from clip_check import master

# Whole contexts, including the silent intervals between subtitle lines.
GROUPS = {
    'key': [(751,751),(1902,1910)],
    'scale': [(1003,1021),(1054,1067),(1833,1851)],
    'line': [(1195,1205),(1769,1782)],
    'wick': [(1783,1832),(1850,1851)]}
ROLES = {
    1009:'название в примере', 1012:'вход отложен', 1773:'вопрос',1774:'ответ',
    1777:'перезапуск вопроса',1778:'конец вопроса',1779:'отрицание',
    1800:'поправка в паузе после титра',1803:'уровень',1806:'иная ветка рисунка',
    1807:'одна тень со слов',1808:'возврат на схеме',1809:'продолжается вопрос',
    1816:'ответ об исключении',1822:'объяснение',1830:'окончание не принято',
    1833:'вопрос',1834:'отрицание',1841:'характер движения',1842:'сравнение',
    1843:'поправка',1844:'чужое возможное название',1850:'вопрос о входе',
    1851:'отложено',1904:'клавиша'}

def lookup(i):
    require(type(i) is int and 1<=i<=2324,'cue')
    return [name for name,ranges in GROUPS.items() if any(a<=i<=b for a,b in ranges)]

def position(t,a,b):
    require(all(type(x) is int for x in (t,a,b)) and 0<=a<b and t>=0,'interval')
    if t<a:
        return 'before'+str(t-a)
    return 'inside' if t<b else 'after+'+str(t-b)

def tests():
    require([position(t,10,20) for t in (9,10,19,20)]==
            ['before-1','inside','inside','after+0'],'half-open')
    for f,values in [(position,(10,20,10)),(lookup,(True,)),(lookup,(0,)),(lookup,(2325,))]:
        try:
            f(*values)
        except ValueError:
            continue
        raise AssertionError('invalid input accepted')
    require(lookup(1832)==['wick'] and lookup(1833)==lookup(1009)==['scale']
            and lookup(1843)==['scale'] and lookup(1851)==['scale','wick']
            and not lookup(1852) and lookup(751)==lookup(1904)==['key']
            and lookup(1777)==lookup(1779)==['line'],'group')

def build(z,e):
    cues,by_cue,_,ad,clock,_,saved,hashes=records(z,e)
    pcm=master(z)
    ix=[i for i in range(1,len(cues)+1) if lookup(i)]
    require(set(ROLES)<=set(ix),'roles')
    parts={}
    for side in 'AB':
        parts[side]=defaultdict(list)
        for log in json.loads(e.read('notes/'+side+'.json')):
            if not log['label'].startswith('part-'):
                continue
            for i,n in log['reply']['links']:
                if i in ix:
                    require(n in clock,'unknown address')
                    parts[side][i].append(n)
    require([parts['B'][i] for i in (1833,1834,1841,1842,1843,1844)]==
            [[331991],[332000],[333000],[333068],[333227],[333383]],'journal')
    require([by_cue[i] for i in (1833,1834,1841,1843)]==
            [[331900],[331991],[332887],[333227]],'clock')
    checks={327601:1803,327853:0,327962:0,328255:1806,328660:1808}
    require(all(n in by_cue[i] for n,i in checks.items()),'drawings')
    require(not any(n in saved for i in range(1833,1852) for n in by_cue[i]),'images')
    windows={}
    for name,ranges in GROUPS.items():
        for left,right in ranges:
            a,b=cues[left-1][1],cues[right-1][2]
            windows[left]=str(right)+'@'+sha(pcm[a*32:b*32])
    lines=['cue\tstart_ms\tend_ms\tcontext\trole\tA_links\tB_links\tin_cue\tPNG_in_cue\tPNG_gap_after\twindow_end_cue@pcm_sha256']
    verified=set()
    for i in ix:
        _,a,b,_=cues[i-1]
        def row(side):
            return ','.join(str(n)+'@'+position(clock[n],a,b) for n in parts[side][i]) or '-'
        def pics(ids):
            cells=[]
            for n in ids:
                if n not in saved:
                    continue
                raw=(z if '0' in saved[n][1] else e).read('frames/f%08d.png'%n)
                require(sha(raw)==hashes[str(n)],'PNG bytes')
                verified.add(n)
                cells.append(str(n)+'@'+str(clock[n])+'#'+'/'.join(map(str,ad[n])))
            return ','.join(cells) or '-'
        gap=[n for n in by_cue[0] if b<=clock[n]<cues[i][1]]
        lines.append('\t'.join(map(str,[i,a,b,','.join(lookup(i)),ROLES.get(i,'-'),row('A'),row('B'),
             ','.join(map(str,by_cue[i])) or '-',pics(by_cue[i]),pics(gap),windows.get(i,'-')])))
    require(set(checks)<=verified,'images not accounted for')
    print(len(ix),'cues',len(windows),'ranges',len(verified),'PNG')
    for side in 'AB':
        print(side, Counter('inside' if a<=clock[n]<b else 'before' if clock[n]<a else 'after'
                            for i,a,b,_ in cues if i in ix for n in parts[side][i]))
    return ('\n'.join(lines)+'\n').encode()

if __name__=='__main__':
    require(len(sys.argv) in (3,4) and sys.argv[3:] in ([],['--write']),'00.zip E.zip [--write]')
    tests()
    with ZipFile(sys.argv[1]) as z, ZipFile(sys.argv[2]) as e:
        table=build(z,e)
    dest=ROOT/'terms-103ya4.tsv'
    if sys.argv[3:]:
        dest.write_bytes(table)
    require(table==dest.read_bytes(),'different index')
    print(sha(table))
