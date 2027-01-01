"""Собрать отдельный рабочий текст, SRT и двустороннюю карту. Исходники остаются на месте."""
from pathlib import Path
import hashlib,csv,json,sys,re
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def build(source,target):
 p=source/'L1-work.srt';m=source/'map.tsv'
 if sha(p)!='b797c4b2eb75cf7f746aabce4646522ac79b00691ab4de810f9aa5e358c67855' or sha(m)!='2d5ae782cd659e61685a8bc924aa78217e3a3e1833b6aee50806ac8d7091aea4':raise ValueError('Иная версия материалов')
 blocks=p.read_text().strip().split('\n\n')
 links=list(csv.reader(m.open(),delimiter='\t'))[1:]
 assert len(blocks)==len(links)==2343
 # Слова у стыка №1133–1134 оставлены целиком в строке начала слова. Время не смещаем.
 edits={
 190:(189,'А в когось стратегія на годинки [або «годинці»] чотирьох, як'),
 193:(192,'так як годинка і чотири години рідше зустрічаються.'),
 1011:(1003,'Ось чому ми повинні декілька таймфреймів си[обрив] синхронити для'),
 1142:(1133,'рівно ціна пробила і пішла вверх. Це рахується?'),
 1143:(1134,'А, все, я не так питання… [обрив]'),
 1207:(1197,'[звучить як «геру»], наприклад, відмічав, і тому подібне, да, на… ну, в чаті'),
 1263:(1253,'Ідеальні ситуації, аналогічна ситуація сьогодні була по [геру / гіру].'),
 1750:(1738,'Новий lower high ста… [нерозбірливо] конфірм… BOS.'),
 2170:(2154,'Потім зі слідуюч[закінчення нечітке] не зрозумів, коли вже враховується, що'),
 2292:(2275,'Я [в… нерозбірливо] тож без різниці.'),
 2326:(2308,'І денний таймфрейм — це як один з основних.')}
 out=[];txt=[];mapping=[];addresses={}
 for b,w in zip(blocks,links,strict=True):
  n,at,content=b.split('\n',2);i=int(n);num=int(w[1].split()[-1])
  assert w[0]==n and i==len(out)+1
  if i in edits:
   assert edits[i][0]==num;content=edits[i][1]
  if i==1144:assert w[4]=='R044' and content.count('Да, це рахується')==1
  out.append('\n'.join((n,at,content)));txt.append(content.replace('\n',' '))
  mapping.append(w+[str(int(i in edits))]);addresses.setdefault(num,[]).append(i)
 assert len(addresses)==2324 and addresses[1134]==[1143,1144]
 assert '\n'.join(txt[1140:1145]).count('Да, це рахується')==1 and 'продовженням тренду' not in txt[1142]
 assert all(a.splitlines()[:2]==b.splitlines()[:2] for a,b in zip(blocks,out))
 assert [i for i,(a,b) in enumerate(zip(blocks,out),1) if a!=b]==list(edits)
 target.mkdir(exist_ok=False)
 for name,data in [('L1-R19.srt','\n\n'.join(out)+'\n\n'),('L1-R19.txt','\n'.join(txt)+'\n'),('map.tsv','рабочая\tисходная\tс_мс\tдо_мс\tжурнал\tновая_правка\n'+''.join('\t'.join(row)+'\n' for row in mapping)),('reverse.json',json.dumps(addresses))]:
  dest=target/name;dest.write_bytes(data.encode());print(name,sha(dest))
 print('2324 source / 2343 working; times intact; 9 groups, 11 lines changed; R044 once')
if __name__=='__main__':build(Path(sys.argv[1]),Path(sys.argv[2]))
