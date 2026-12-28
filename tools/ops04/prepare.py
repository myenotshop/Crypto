"""OPS04. Local arithmetic and source anchors only, no network or automatic acceptance."""
from dataclasses import dataclass
import hashlib
from pathlib import Path
import re
import sys
from urllib.parse import quote


def require(test, reason):
    if not test:
        raise ValueError(reason)


def git_blob(data):
    return hashlib.sha1(b'blob %d\0' % len(data)+data).hexdigest()


def stamp(text):
    m = re.fullmatch(r'([0-9]{2}):([0-5][0-9]):([0-5][0-9]),([0-9]{3})',text)
    require(m,'unsupported time')
    h,minute,s,ms = map(int,m.groups())
    return (((h*60)+minute)*60+s)*1000+ms


@dataclass(frozen=True)
class Cue:
    line: int
    last: int
    start: int
    end: int


@dataclass(frozen=True)
class Index:
    blob: str
    cues: tuple

    @classmethod
    def build(cls, data, expected):
        require(git_blob(data)==expected,'source changed')
        text = data.decode('utf-8-sig').replace('\r\n','\n')
        require('\r' not in text and '\x00' not in text,'line endings')
        lines = text.split('\n')
        cues = []
        p = 0
        while p<len(lines):
            if not lines[p].strip():
                p += 1
                continue
            require(lines[p]==str(len(cues)+1) and p+2<len(lines),'number or truncated cue')
            first = p+1
            parts = lines[p+1].split(' --> ')
            require(len(parts)==2,'unsupported range')
            start,end = map(stamp,parts)
            require(start<end and (not cues or start>=cues[-1].end),'overlap or reversed interval')
            p += 2
            while p<len(lines) and lines[p].strip():
                require('-->' not in lines[p],'missing separator or ambiguous cue')
                p += 1
            require(p>=first+2,'empty cue')
            cues.append(Cue(first,p,start,end))
        require(cues,'empty input')
        return cls(expected,tuple(cues))

    def rows(self, commit, path, first, last, parts):
        require(re.fullmatch('[0-9a-f]{40}',commit),'commit')
        require(path.startswith('курс-транскрипции/') and path.endswith('.srt')
                and not any(x in ('','.','..') for x in path.split('/'))
                and not any(x in path for x in ('\\','\n','\r')),'path')
        require(type(first) is int and type(last) is int and 1<=first<=last<=len(self.cues),'bounds')
        prefix='https://github.com/myenotshop/Crypto/blob/'+commit+'/'+quote(path,safe='/')
        cursor, output = first,[]
        for a,b in parts:
            require(type(a) is int and type(b) is int and a==cursor and a<=b<=last,
                    'gap, duplicate or disorder')
            group=self.cues[a-1:b]
            marked=sum(x.end-x.start for x in group)
            span=group[-1].end-group[0].start
            url=f'{prefix}#L{group[0].line}-L{group[-1].last}'
            output.append((a,b,group[0].start,group[-1].end,marked,span-marked,url))
            cursor=b+1
        require(cursor==last+1,'uncovered tail')
        return tuple(output)


def render(index,commit,path,first,last,parts):
    groups=index.rows(commit,path,first,last,parts)
    entire=index.rows(commit,path,first,last,[(first,last)])[0]
    # Internal gaps per part exclude boundary gaps. Include boundaries in the total.
    lines=[f'Механическая сверка. Blob {index.blob}. Смысл и TXT сверить отдельно.',
           '| Реплики | Начало, мс | Конец, мс | Под метками, мс | Зазоры, мс |',
           '|---|---:|---:|---:|---:|']
    for a,b,start,end,marked,gap,url in groups:
        lines.append(f'| [{a}–{b}]({url}) | {start} | {end} | {marked} | {gap} |')
    lines.append(f'Всего под метками {entire[4]} мс. Зазоры со стыками {entire[5]} мс.')
    return '\n'.join(lines)


if __name__=='__main__':
    import json
    raw,manifest=sys.argv[1:]
    m=json.loads(Path(manifest).read_text(encoding='utf-8'))
    idx=Index.build(Path(raw).read_bytes(),m['blob'])
    # Complete all checks before printing any partial work.
    print('\n\n'.join(render(idx,m['commit'],m['path'],*p) for p in m['packets']))
