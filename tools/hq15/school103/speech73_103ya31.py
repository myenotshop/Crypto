"""Independent addressing, no pupil, no answer key import. Inputs are frozen UTF-8/LF."""
from pathlib import Path
from hashlib import sha256
import json
import sys

SOURCE = "d64d0a8de804bdf26a0b75ff141a7114a163520a03f207a488f5e7479564abed"
MINE = "f9c9342a28ed280f6bae2d4d188e04d48ad83ad23632faf0b3958e9ce217071f"
REASONS = {'так','питання','ні','невідомо','бракує','різні ролі','згадка'}


def require(ok, what):
    if not ok:
        raise ValueError(what)


def get(path, digest=None):
    raw = Path(path).read_bytes()
    if digest:
        require(sha256(raw).hexdigest() == digest, 'version')
    return raw.decode('utf8').splitlines()


def covers(address):
    a,b = map(int, address.split('-'))
    require(1<=a<=b<=2324, 'cue numbers')
    return set(range(a,b+1))


def check(rows, seen):
    ids = []
    for row in rows:
        address, phrase = row.split('\t')
        require(phrase.strip() and not covers(address) & seen, address)
        seen.update(covers(address))
        ids.append(address)
    require(len(ids)==30, 'length')
    return ids


def addresses(previous, more, questions):
    seen = {1833,1086,826,827,*range(649,654),1579,1580,1822,1823,1064,1065,677,678}
    for series in (previous,more):
        for row in series:
            seen.update(covers(row.split('\t')[0]))
    return check(questions,seen)


def validate(pair):
    require(type(pair) is list and len(pair)==2, 'shape')
    n,reason = pair
    require(type(n) is int and 0<=n<=19 and reason in REASONS, 'vocabulary')
    require((n>0)==(reason=='так'), 'contradiction')
    return pair


def parse(rows,ids):
    values = []
    for row,identifier in zip(rows,ids,strict=True):
        address, body = row.split('\t')
        require(address==identifier, 'swapped rows')
        if body == '-':
            values.append(None)
        else:
            n,reason = body.split(' ',1)
            values.append(validate([int(n),reason]))
    return values


def compare(a,b,ids):
    return [i for i,x,y in zip(ids,a,b,strict=True) if x!=y]


if __name__ == '__main__':
    old1,old2,new,*extra = sys.argv[1:]
    ids = addresses(get(old1),get(old2),get(new,SOURCE))
    print('addresses',len(ids))
    if extra:
        require(len(extra)==2, 'need both teacher files')
        a = parse(get(extra[0],MINE),ids)
        b = parse(get(extra[1]),ids)
        print('teacher disagreements',compare(a,b,ids))
        print('excluded by first',a.count(None),'excluded by second',b.count(None))
