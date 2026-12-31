"""В64. Только вымышленные буквы. Сравниваем одно назначенное решение и дополнения."""
import hashlib
import json
from itertools import product
import check as v61

SYMBOLS = ('A','B','C','NONE','WAIT')
PIN = '18cac977d0e7aba3887512f41d169481b09b34dceefff68f1d8ca0db3811c413'


def seal(items):
    # Один заранее определённый вопрос. Преобразование до сверки с ключом.
    if type(items) is not list or any(type(x) is not str or x not in SYMBOLS for x in items):
        raise ValueError("неоднозначный формат демонстрационного поля")
    raw = json.dumps(dict(first=items[0] if items else None, extra=items[1:]),
                     separators=(',',':')).encode()
    return raw, hashlib.sha256(raw).hexdigest()


def open_record(record):
    raw,digest = record
    if hashlib.sha256(raw).hexdigest()!=digest:
        raise ValueError("изменён ответ")
    item = v61.parse(raw)
    v61.fields(item,"first extra")
    if type(item["extra"]) is not list:
        raise ValueError("дополнения должны идти списком")
    marks = ([] if item["first"] is None else [item["first"]])+item["extra"]
    if seal(marks)!=record:
        raise ValueError("неканоническая запись или нет первого решения")
    return marks


def ordered(record, accepted):
    """Счёт одного поля. Результат: верно, замена, пропуск, лишние."""
    marks = open_record(record)
    if accepted is None:
        return None,marks
    if not marks: return (0,0,1,0),[]
    yes = marks[0] in accepted
    return (int(yes),int(not yes),0,len(marks)-1),marks


def existing(marks, target):
    """Запуск ровно одного синтетического вопроса через исходный check.py."""
    def mark(label):
        return dict(label=label,tf="15m")
    reviews=[dict(by=n,state="clear",expected=mark(target),reason="demo "+n) for n in ("X","Y")]
    case=dict(id="1",family="demo",skill=1,source="synthetic",symbol="TEST",tf="15m",
              direction="up",visible="2025-01-01T00:00:00Z",start="2025-01-01T00:00:00Z",
              end="2025-01-01T00:15:00Z",tick="1",reviews=reviews)
    p=dict(version=v61.VERSION,source_checked=False,used_families=[],cases=[case])
    result=v61.check(p,[dict(id="1",marks=list(map(mark,marks)))])["total"]
    return tuple(result[k] for k in ("correct","replacement","omission","extra"))


def compare(items, target="A", alternatives=False):
    record=seal(items)
    if target not in SYMBOLS or (alternatives and target!="A"):
        raise ValueError("демонстрационный эталон")
    accepted=("A","B") if alternatives else (target,)
    new,marks=ordered(record,accepted)
    # Фиксированный до проверки словарь: В61 хранит ровно один эталон.
    if alternatives:
        marks=["A" if m=="B" else m for m in marks]
    return existing(marks,target), new


def ratio(count, prior=99, other=0):
    c,w,m,x=count
    num,den=prior+other+c,prior+other+c+w+m+x
    return num,den,(100*num>=99*den if den else None)


def sweep(symbols,target="A",alternatives=False):
    tested=different=threshold=score_up=score_down=0
    for length in range(6):
        for seq in product(symbols,repeat=length):
            old,new=compare(list(seq),target,alternatives)
            tested+=1
            different+=old!=new
            a,b=ratio(old),ratio(new)
            threshold+=a[2]!=b[2]
            score_up+=a[0]*b[1]<b[0]*a[1]
            score_down+=a[0]*b[1]>b[0]*a[1]
    return tested,different,threshold,score_up,score_down


def verify_version():
    from pathlib import Path
    if hashlib.sha256(Path(v61.__file__).read_bytes()).hexdigest()!=PIN:
        raise ValueError("повторите сопоставление для новой версии check.py")


if __name__=="__main__":
    verify_version()
    print("sequences / changed counters / crossed threshold / higher / lower")
    print("exact A",sweep("ABC"))
    print("A or B",sweep("ABC",alternatives=True))
    print("NONE",sweep(("NONE","WAIT","A"),"NONE"))
    print("A with declarations",sweep(("NONE","WAIT","A")))
    for target,items in [("A",[]),("A",["C"]),("A",["A","A"]),("A",["A","A","A"]),
                         ("A",["C","A"]),("A",["A","C"]),("NONE",["NONE","A"]),
                         ("NONE",["A","NONE"]),("NONE",["WAIT","NONE"])]:
        old,new=compare(items,target)
        print(target,items,ratio(old),ratio(new),ratio(new,other=100))
