"""Reconcile 53 recurring concerns, outside observations and reachability. Read-only."""
import sys,runpy,re,json,io
from pathlib import Path
from contextlib import redirect_stdout
from collections import Counter
P=Path(__file__).resolve().parent
a=runpy.run_path(str(P/'impact.py'))
ref=a['a']['read']
need=a['a']['need']
allkeys=set(a['s']['items'])|set(a['s']['nodes'])
keys={k for k in allkeys if re.fullmatch(r'[РИПУ]\d\d',k)}
need(len(keys)==53,'жалобы')
def load(p):return [json.loads(z) for z in ref(p/'balance.jsonl').splitlines() if z]
def check(before,after,folder):
    need(before==after[:len(before)],'баланс потерял прежнее свидетельство')
    cases={};outside=set()
    for t in after:
        k=t['key'];status=t['state']
        if status!='open':
            required={'reason','author','reviewer','hash','proof'}
            if status=='merged':required.add('into')
            need(required<=t.keys(),'неполное доказательство')
        if k in cases:need(cases[k]!=t,'повтор события')
        need(k in keys or re.fullmatch('X-[0-9]+',k),'неизвестный код')
        need(status in ['open','merged','rejected','verified'],'статус')
        need(t['node'] in a['s']['nodes'] and len(t['trigger'])>10,'место повтора')
        if k not in keys:outside.add(k)
        if status=='merged':need(t['into'] in keys and t['into']!=k,'слияние без адреса')
        if status!='open':
            need(k in cases and len(t['reason'])>12 and t['reviewer']!=t['author'] and {t['reviewer'],t['author']}=={'Л','С'},'нет обоснования')
            need(re.fullmatch(r'[\w-]+\.(md|log|txt)',t['proof']) and t['proof'] not in ('README.md','matrix.md','references.md'),'адрес')
            f=folder/t['proof']
            need(f.is_file() and not f.is_symlink() and a['a']['digest'](ref(f))==t['hash'],'нет доказательства')
        cases[k]=t
    need(set(cases)==keys|outside,'потерян вопрос')
    for k,row in cases.items():
        if row['state']=='merged':need(cases[row['into']]['state']!='merged','цепочка слияний')
    return Counter(cases[k]['state'] for k in keys),sorted(outside)
if __name__=='__main__':
    old=load(Path(sys.argv[1]));new=load(P)
    totals,outside=check(old,new,P)
    with redirect_stdout(io.StringIO()):
        for key in sorted(allkeys):need(a['trace']([key]),key)
    print('Проверены маршруты',len(allkeys),'Дополнительные связи',len(a['overlay']))
    print('Повторяющиеся вопросы',totals,'Вне исходного списка',outside)
    print('Механический баланс без приёмки. Все новые исходы сверить с первоисточником.')
