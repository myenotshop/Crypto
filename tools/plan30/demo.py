"""Reproducible walkthrough of three isolated contracts, no remote I/O."""
import json
from pathlib import Path
from card import EXAMPLE, mapping, screen
from hand import Book
from entry import stream, answer, ROOT


def demo():
    rows=[('BBB',4,60100),('AAA',4,60100)]
    book=Book()
    states=[]
    def capture(event):
        p=book.pos['p2']
        states.append(dict(event=event,state=p.state,balance=str(p.qty),protected=p.protected,
                           version=p.version,commands=len(book.commands)))
    capture('start')
    book.close('pc','p2',1,'one')
    capture('pc')
    book.close('phone','p2',1,'two')
    capture('phone')
    book.fill('p2','f1','0.4',order='one')
    capture('partial')
    book.fill('p2','f1','0.4',order='one')
    capture('retry')
    book=book.restart('p2')
    capture('reconnect')
    book.reconcile('p2',account='B',qty='0.6',version=2,trades=True,orders=True,protection=True)
    capture('synced')
    book.fill('p2','f2','0.6','stop')
    capture('stop')
    book.reconcile('p2',account='B',qty='0',version=3,trades=True,orders=True,protection=False)
    capture('confirmed')
    return dict(card=dict(before=screen(rows),plan=EXAMPLE,
                          manual=screen(rows,EXAMPLE,refs=mapping()),
                          simulation=screen(rows,EXAMPLE,mode='auto_paper',refs=mapping())),
                hand=dict(observations=states,events=book.log),
                entry=answer(stream(json.loads((ROOT/'prefix.json').read_text())),180000))


if __name__=='__main__':
    print(json.dumps(demo(),indent=2,ensure_ascii=False,sort_keys=True))
