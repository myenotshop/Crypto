"""Parallel streams, reports and manual model recommendations."""
import copy
import unittest
import tempfile
from pathlib import Path
from live import model,sync
from test_navigator import pr, SHA,docs

def study(n,kind,code="HM-W064"):
    p=pr(n,kind,code)
    p["title"]=p["title"].replace("SKR5","HM")
    p["head"]["sha"]=str(n)*40
    if kind=="ASK":p["head"]["ref"]="enot-hm-ask-"+code
    return p

def result(records,doc):
    return model.resolve(model.pairs(records,True),{model.outcome_path("HM-W064",True):doc},SHA,True)[0]

class PairTests(unittest.TestCase):
    def setUp(self):
        self.ask=study(3,"ASK")
        self.ack=study(4,"ACK")
        self.stream=[self.ask,self.ack,pr(1,'ASK'),pr(2,'ACK')]
        self.review="# HM-W064 · сверка 06.4 Order Flow\n\n/pull/3 "+'3'*40+" /pull/4 "+'4'*40+"\n\n**Решение.** Сверены четыре схемы."
    def test_isolation(self):
        self.assertEqual([x['id'] for x in model.pairs(self.stream)],['Q'])
        self.assertEqual([x['id'] for x in model.pairs(self.stream,True)],['HM-W064'])
        self.assertEqual(result([self.ask],"")['status'],'asked')
        self.assertEqual(result(self.stream,"")['status'],'answered')
        row=result(self.stream,self.review)
        self.assertEqual((row['status'],row['result']),('reviewed','Сверены четыре схемы.'))
        self.assertEqual(row['lesson'],'06.4 Order Flow')
    def test_incorrect_commit_or_number(self):
        for bad in (self.review.replace('4'*40,'5'*40),self.review.replace('/pull/3','/pull/30'),
                    self.review.replace('W064','W065'),self.review.replace('W064','W0640')):
            self.assertEqual(result(self.stream,bad)['status'],'unknown')
        self.assertEqual(result(self.stream+[study(5,'ACK')],self.review)['status'],'ambiguous')
    def test_branch_and_fork(self):
        for key,value in [('ref','enot-ask-HM-W064'),('repo',{'full_name':'other/repo'})]:
            ask=copy.deepcopy(self.ask)
            ask['head'][key]=value
            self.assertEqual(model.pairs([ask],True),[])
        self.ack['head']['ref']='other'
        self.assertEqual(result(self.stream,"")['status'],'asked')
    def test_model_actions_only_from_main(self):
        line="| Обучение | Светочка | Повысить | Max | Задача | Сложный случай |"
        self.assertEqual(model.recommendations("Для Стаса — Max и Pro не нужны."),{})
        self.assertEqual(model.recommendations(line)['Обучение/Светочка']['level'],'Max')
        for bad in (line.replace('Max','Pro'),line.replace('Повысить','Вернуть'),line+'\n'+line):
            self.assertIsNone(model.recommendations(bad)['Обучение/Светочка'])
        self.assertEqual(model.recommendations(line.replace('Повысить','Вернуть').replace('Max','Высокий'))['Обучение/Светочка']['action'],'Вернуть')
    def test_syllabus(self):
        doc="| [06.5](уроки/06.5.md) | 06.5 КОНТЕКСТ - Wick | 2 | 3 |"
        self.assertEqual(model.lesson_topics(doc,'учебная-база/уроки/06.5.md'),'Wick')
    def test_monitor_advances_at_same_main(self):
        class Source(sync.GhSource):
            def __init__(self):self.events=[];self.pr_ok=True;self.rev=SHA
            def probe(self):return self.rev,self.events
            def read(self,sha,paths):return {p:files[sha,p] for p in paths if (sha,p) in files}
        h=Source()
        revision='b'*40
        files={(ref,p):v for ref in (SHA,revision) for p,v in docs.items()}
        files['3'*40,model.STUDY+'HM-W064.md']='# HM-W064 · Хомяк · 06.4'
        files[revision,model.outcome_path('HM-W064',True)]=self.review
        h.events=[self.ask,pr(1,'ASK')]
        with tempfile.TemporaryDirectory() as td:
            m=sync.Monitor(Path(td))
            self.assertEqual(m._fetch(h)['study'][0]['ASK']['lesson'],'06.4')
            h.events.append(self.ack)
            v=m._fetch(h)
            self.assertEqual([v[x][0]['status'] for x in ['study','exchanges']],['answered','asked'])
            h.rev=revision
            self.assertEqual(m._fetch(h)['study'][0]['status'],'reviewed')
