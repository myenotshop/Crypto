"""Read-only briefing report for a new fact. All affected consumers, never an approval."""
from pathlib import Path
import sys,json,runpy,collections
p=Path(__file__).resolve().parent
a=runpy.run_path(str(p/'audit.py'))
s=json.loads(a['read'](p/'snapshot.json'))
r=a['table'](a['read'](p/'matrix.md'))
extra=json.loads(a['read'](p/'routes.json'))
overlay=[(k,v) for k,vs in extra.items() for v in vs if [k,v] not in s['edges']]
if any(k not in s['nodes'] or v not in s['nodes'] for k,v in overlay):raise ValueError('Неизвестный узел')
assign=dict(zip([f'B{i}' for i in range(1,26)],'FULL OPS01 OPS01 UI01 ENTRY-30 K02 K02 JOURNAL RISK03 OPS03 MEMORY OPS01 OPS04 OPS01 OPS01 OPS04 OPS04 K02 OPS02 OPS04 OPS04 OPS03 OPS03 OPS04 OPS01'.split()))
assign.update(zip([f'D{i}' for i in range(1,6)],'K02 OPS04 AI03 OPS01 EVAL04'.split()))
assign.update(zip([f'Q{i}' for i in range(1,9)],'UI03 OPS01 OPS04 OPS01 SEEN AI02 AI03 K02'.split()))
def trace(keys):
    roots=set()
    for key in keys:
        if key in s['nodes']:roots.add(key)
        elif key in s['items']:
            route=s['items'][key][2]
            if not route and key in r:route=[assign.get(key,r[key][4].split(' · ')[0])]
            if not route or any(k not in s['nodes'] for k in route):raise ValueError('Указать узел вручную для '+key)
            roots.update(route)
        else: raise ValueError('Новый факт без адреса '+key)
    if not roots:raise ValueError('Нужен вход')
    def walk(initial,forward,plus=False):
        result=set(initial)
        todo=collections.deque(sorted(initial))
        while todo:
            k=todo.popleft()
            for u,v in s['edges']+(overlay if plus else []):
                if not forward:u,v=v,u
                if k==u and v not in result:
                    todo.append(v);result.add(v)
        return result
    direct=walk(roots,True)
    affected=walk(roots,True,True)
    print('Исходные узлы',*sorted(roots))
    print('Сначала сверить прямые границы',*sorted(set(v for u,v in s['edges']+overlay if u in roots)-roots))
    print('Проверить у поставщиков',*sorted(walk(roots,False)-roots))
    print('Проверить у потребителей',*sorted(direct-roots))
    print('Дополнительно по смыслу',*sorted(affected-direct))
    print('Сверить входы потребителей',*sorted(walk(affected,False)-affected))
    print('Маршрут по дереву, дополнить фактическими зависимостями сборки')
    for key in sorted(affected):
        print(key,*r[key],sep=' | ')
    return affected
if __name__=='__main__':trace(sys.argv[1:])
