import json,sys
from pathlib import Path
g,e,z=map(Path,sys.argv[1:4])
sys.path.insert(0,str(g))
from prices import candles, tasks
from hold import calculate,Choice,verdict
def choose(rs,q,opt):
    seen={}
    while True:
        try:return calculate(rs,q,seen)
        except Choice as c:seen[c.args[0]]=opt
def summary(x):
    if 'ждать' in x:return 'Ждать'
    if 'направление' in x:return {1:'Рост',-1:'Снижение'}[x['направление']]
    if 'цена' in x:return str(x['цена']/1e7).replace('.',',')
    if 'тип' in x:return {'боковик':'Боковик','імпульсний':'Импульс','класичний':'Классическое','без назви':'Без названия','глибше 75':'Глубже 75%'}[x['тип']]
    return 'Без линии'
data=[]
for n,t in enumerate(['Э78-273','Э79-077','77-034']):
    if n<2:
        src=next(x for x in map(json.loads,(e/f'practice82/e/{78+n}/second.jsonl').read_text().splitlines()) if x['id']==t)
        rs=candles(Path(sys.argv[4]) if len(sys.argv)>4 else e/'prices',src)
    else:rs=candles(z,next(x for x in tasks() if x['id']==t))
    q=[{'вопрос':'1'},{'вопрос':'5.1','вид':'линия слома'},{'вопрос':'02.3'}][n]
    idx=[20,115,126][n]
    end=[110,132,159][n]
    head=[0,94,105][n]
    obj={'id':t,'name':src['файл'].split('-')[0] if n!=2 else 'ETHFIUSDT','event':idx,'head':head,'end':end,'rows':[]}
    for j in range(head,end+1):
        a,b=[choose(rs[:j+1],q,s) for s in [False,True]]
        obj['rows'].append([*rs[j],summary(a),summary(b),a!=b])
    print(t,rs[0],rs[idx],obj['rows'][idx-head],obj['rows'][-1])
    data.append(obj)
Path('exam/visual.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')))
