import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from evidence import reply
def verify(q,x):
    for a,b,s in x[2].values():assert a<b and q[a:b]==s
    if x[0] in (2,3):assert {'start','end',('rise' if x[0]==2 else 'fall')}<=x[2].keys()
    if x[0] in (4,5):assert {'actor','narrow',('resell' if x[0]==4 else 'profit')}<=x[2].keys()
def paired_tests():
    # Vary only one prerequisite within each family.
    items=[
     ('Ціна зростає від накопичення до розподілу.',2),
     ('Ціна знижується від накопичення до розподілу.',0),
     ('Ціна знижується від розподілу до накопичення.',3),
     ('Ціна знижується до фази накопичення.',0),
     ('Рух між фазами накопичення та розподілу.',1),
     ('Великий гравець у вузьких межах набирає актив, щоб продати дорожче.',4),
     ('Великий гравець у широких межах набирає актив, щоб продати дорожче.',0),
     ('Великий гравець у вузьких межах набирає актив.',0),
     ('У вузькому діапазоні великий учасник роздає позицію заради прибутку.',5),
     ('У вузькому діапазоні великий учасник роздає позицію.',0),
     ('Ланцюг фаз, де великий учасник набирає позицію й запускає рух.',6),
     ('Ланцюг фаз, де великий учасник набирає позицію.',0)]
    for q,c in items:
        x=reply(q)
        verify(q,x)
        assert x[0]==c,(q,x)
if __name__=='__main__':
    paired_tests()
    for group in sys.argv[1:]:
        questions=Path(group+'.txt').read_text().splitlines()
        records=Path(group+'.jsonl').read_text().splitlines()
        assert len(questions)==len(records)
        for q,x in zip(questions,records):
            verify(q,json.loads(x))
