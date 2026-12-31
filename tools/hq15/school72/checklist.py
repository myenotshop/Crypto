"""Generate the L1 teacher checklist. A missing receipt cannot pass as a completed review."""
import json,hashlib,re,sys
from pathlib import Path
here=Path(__file__).resolve().parent
def hashfile(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def must(ok,msg):
    if not ok:raise ValueError(msg)
def unique(pairs):
    d={}
    for k,v in pairs:
        must(k not in d,'duplicate '+k)
        d[k]=v
    return d
def read(f):return json.loads(f.read_bytes(),object_pairs_hook=unique)
def inventory(source):
    index={}
    counts=[40,15,23,33,28,25,3]
    evidence=read(here.parent/'school61/evidence.json')
    for n,size in enumerate(counts,1):
        f=f'учебная-база/уроки/02.{n}.md'
        must(hashfile(source/f)==evidence['sources'][f],'source changed '+f)
        rows=[x for x in re.split(r'<br>|</?p>|\n',(source/f).read_text()) if x.strip() and not x.startswith(('#','['))]
        must(len(rows)==size,'source size')
        index[str(n)]=rows
    return index
def items(raw,source):
    claimed=[]
    units={}
    for i,line in enumerate(raw.splitlines(),1):
        n,addr,label,meaning=line.split('\t')
        a,b=map(int,(addr.split('-')[0],addr.split('-')[-1]))
        must(a<=b and label.strip() and meaning.strip(),'empty item')
        claimed.extend((n,k) for k in range(a,b+1))
        uid=f'02.{n}.{a:02}'
        must(uid not in units,'duplicate topic')
        units[uid]=(n,addr,label,meaning,i)
    must(claimed==[(n,j) for n,v in source.items() for j in range(1,len(v)+1)],'missing, reordered or overlapping topic')
    must(len(units)==89,'unexpected split')
    return units
steps={'L':'Первичное чтение Люды','S':'Первичное чтение Светы','C':'Сверка условий, исключений, связей и спорных мест','R':'Восстановление смысла и обратная проверка'}
whole={'intake':'Сохранность и полнота источников, внешняя опись и восстановление','text':'Сохранность 29 частей, включая десять рисунков, сверена с экспортом','audio':'Вся речь, паузы, дополнения и самопоправки учтены','screen':'Показ, движения, стыки и синхронизация проверены','relations':'Связи внутри и между 7 разделами проверены обеими','issues':'Все расхождения и ограничения разрешены по регламенту','summary':'Обе подтвердили целостное объяснение урока','improve':'Улучшения вынесены отдельно','decision':'Решение преподавателей и запись в Пульте'}
def template(units):
    return {k:None for k in [*whole,*(u+'/'+s for u in units for s in steps)]}
def validate(units,claims):
    want=template(units)
    must(claims.keys()==want.keys(),'missing or unknown checkbox')
    done={}
    for k,v in claims.items():
        if v is None:continue
        must(isinstance(v,dict) and set(v)=={'file','sha256','line','reviewer'},k+' incomplete evidence')
        name=v['file']
        must(isinstance(name,str) and name not in ('receipts.json','CHECKLIST.md') and re.fullmatch(r'[a-zA-Z0-9_.-]+',name) and (here/name).resolve().parent==here,k+' invalid path')
        p=here/name
        must(p.is_file() and not p.is_symlink() and hashfile(p)==v['sha256'],k+' changed receipt')
        lines=p.read_text().splitlines()
        j=v['line']
        must(type(j)==int and 1<=j<=len(lines),k+' bad line')
        role={'text':'Люда','L':'Люда','S':'Света'}.get(k.split('/')[-1],'Обе')
        must(v['reviewer']==role,k+' reviewer')
        if k.endswith('/L') and name=='written.tsv':
            must(units[k[:-2]][4]==j,k+' crosslink')
        else:
            marker=k+' | '+role+' | подтверждено | '
            must(lines[j-1].startswith(marker) and lines[j-1][len(marker):].strip(),k+' no targeted receipt')
        done[k]=f'[{role}]({name}#L{j})'
    for u in units:
        if u+'/C' in done:must(all(u+'/'+s in done for s in 'LS'),u+' readings missing')
        if u+'/R' in done:must(u+'/C' in done,u+' comparison missing')
    if 'decision' in done:must(len(done)==len(want),'premature decision')
    return done
def render(units,claims):
    done=validate(units,claims)
    def mark(k):return ('[x] '+done[k] if k in done else '[ ]')
    lines=['# Л1 · обязательный лист преподавателей','',
        '**'+('Проверить решение в Пульте вручную' if len(done)==len(claims) else 'СТОП · переход к упражнениям закрыт')+'**','',
        '[Полные карточки и исправления 02.1–02.3](cards.md) имеют приоритет над краткими первичными записями. Пустой квадрат означает отсутствие принятого подтверждения. Предыдущие разборы сохраняются. Галочка Люды означает только первичное чтение письменной части. Условия и оговорки сверяются отдельно. [Основания](README.md).','']
    for k,v in whole.items():lines.append('- '+mark(k)+' '+v)
    for n in range(1,8):
        lines+=['',f'## [02.{n}](../../../учебная-база/уроки/02.{n}.md)','']
        for u,(unit,addr,label,meaning,_) in units.items():
            if unit!=str(n):continue
            lines+=['**'+u+' · '+label+'**. '+meaning,'',f'Адрес в разделе {addr}.','']
            for s,tag in steps.items():lines.append('- '+mark(u+'/'+s)+' '+tag)
            lines.append('')
    return '\n'.join(lines)+'\n'
def check(source,mode):
    units=items((here/'written.tsv').read_text(),inventory(source))
    rec=read(here/'receipts.json')
    result=render(units,rec)
    if mode=='show':print(result,end='');return
    must(result==(here/'CHECKLIST.md').read_text(),'checklist edited, regenerate from evidence')
    left=[k for k,v in rec.items() if v is None]
    print('topics',len(units),'open',len(left),'first topic pending',next((k for k in left if '/' in k),None))
    if left:print('STOP',left[0]);return 2
    print('All receipts present. Verify actual content and decision in the control panel. No automatic pass.')
    return 0
if __name__=='__main__':
    must(len(sys.argv)==3 and sys.argv[2] in ('show','check'),'usage: checklist.py SOURCE show|check')
    sys.exit(check(Path(sys.argv[1]),sys.argv[2]))
