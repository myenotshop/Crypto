"""Additional adversarial cases; exercise only reviewed pure receipt module."""
import copy
import unittest
from receipt import prepare, resolve, digest
X = lambda ch: ch * 40
SRT = ("\n\n".join("%d\n00:00:%02d,000 --> 00:00:%02d,900\ncue %d" % (n,n,n,n) for n in range(1,31)) + "\n").encode()
PATH = "курс-транскрипции/fixture.srt"

def pr(n,title,ref,head,created,**kw):
    return dict(dict(n=n,title=title,ref=ref,head=head,created=created,
                     user="myenotshop",same_repo=True,base="main"),**kw)

def base():
    rules={"AGENTS.md":X("a"),"README.md":X("b")}
    c=prepare("HM-V1-1",10,X("1"),9,15,PATH,SRT,rules)
    s=dict(now=2000,prs=[pr(10,"ENOT-HM-ASK HM-V1-1","enot-hm-ask-HM-V1-1",X("1"),1000),
                        pr(11,"ENOT-HM-ACK HM-V1-1","claude/x",X("2"),1100),
                        pr(12,"ENOT-VIDEO-ASK V1","v",X("3"),1200)],first_pr=10,last_pr=12,
           results={"HM-V1-1":dict(status="accepted",ask_head=X("1"),ack_head=X("2"))},
           branches=[],sources={PATH:SRT},rules=rules,prev_to=9,paused=False,
           quota=dict(used=.4,at=1900),observed={c["digest"]:1010})
    return c,s

def other(s,ack=False,status="open"):
    s["last_pr"]+=1
    s["prs"].append(pr(13,"ENOT-HM-ASK HM-V2-1","enot-hm-ask-HM-V2-1",X("4"),1300))
    if ack:
        s["last_pr"]+=1
        s["prs"].append(pr(14,"ENOT-HM-ACK HM-V2-1","claude/y",X("5"),1400))
    s["results"]["HM-V2-1"]=dict(status=status,ask_head=X("4"),ack_head=X("5"))

class GuardTests(unittest.TestCase):
    def refused(self,c,s,why):
        r=resolve(c,s)
        self.assertEqual(r["status"],"REFUSED",r)
        self.assertIn(why,r["why"],r)

    def test_control(self):
        c,s=base();self.assertEqual(resolve(c,s),{"status":"READY","why":[]})

    def test_exact_ack_title(self):
        c,s=base();s["prs"][1]["title"]+=" ";self.refused(c,s,"pair")

    def test_exact_ask_title(self):
        c,s=base();s["prs"][0]["title"]=" "+s["prs"][0]["title"];self.refused(c,s,"pair")

    def test_receipt_before_previous_ask(self):
        c,s=base();s["observed"][c["digest"]]=999;self.refused(c,s,"sealed")

    def test_receipt_at_previous_ask(self):
        c,s=base();s["observed"][c["digest"]]=1000;self.refused(c,s,"sealed")

    def test_receipt_observation_boolean(self):
        c,s=base();s["observed"][c["digest"]]=True;self.refused(c,s,"sealed")

    def test_unaccepted_parallel_result(self):
        c,s=base();other(s);self.refused(c,s,"parallel")

    def test_parallel_accepted_but_no_ack(self):
        c,s=base();other(s,status="accepted");self.refused(c,s,"parallel")

    def test_parallel_accepted_wrong_sha(self):
        c,s=base();other(s,ack=True,status="accepted");s["prs"][-1]["head"]=X("9");self.refused(c,s,"parallel")

    def test_completed_other_pair_not_parallel(self):
        c,s=base();other(s,ack=True,status="accepted");self.assertEqual(resolve(c,s)["status"],"READY")

    def test_raw_existing_branch(self):
        c,s=base();s["branches"]=["enot-hm-ask-HM-V1-10"];self.refused(c,s,"unique")

    def test_refs_existing_branch(self):
        c,s=base();s["branches"]=["refs/heads/enot-hm-ask-HM-V1-10"];self.refused(c,s,"unique")

    def test_false_quota_is_not_number(self):
        c,s=base();s["quota"]["used"]=False;self.refused(c,s,"quota")

    def test_future_pr_after_snapshot(self):
        c,s=base();s["prs"][2]["created"]=2001;self.refused(c,s,"events")

    def test_boolean_pr_number(self):
        c,s=base();s["first_pr"]=True;s["last_pr"]=3
        for n,p in enumerate(s["prs"],1):p["n"]=n
        s["prs"][0]["n"]=True
        c["prev_ask"]=1;c["digest"]=digest(c);s["observed"][c["digest"]]=1010
        self.refused(c,s,"events")

    def test_false_same_repo_string(self):
        c,s=base();s["prs"][1]["same_repo"]="false";self.refused(c,s,"pair")

if __name__=="__main__":unittest.main()
