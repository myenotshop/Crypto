"""python3 -B check_table.py index.tsv — таблица полная, порядок и номера как в index.tsv."""
import collections, csv, sys
from pathlib import Path
T = lambda f: list(csv.DictReader(open(f), delimiter='\t'))
a, b = T(Path(__file__).with_name('look.tsv')), T(sys.argv[1])
assert [(x['SRT'], x['кадр']) for x in a] == [(x['SRT'], x['frame']) for x in b] and all(all(x.values()) for x in a)
print(len(a), dict(collections.Counter(x['период'] for x in a)), dict(collections.Counter(x['связь_с_речью'] for x in a)))
