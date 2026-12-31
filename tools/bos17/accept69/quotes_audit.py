"""Cross-check requested quote windows against second listener's delivered intervals."""
import csv,hashlib,sys
from pathlib import Path
from audit import need,rows,spans
def validate(source,transcript):
    req=rows(source)
    got=rows(transcript)
    need(len(req)==len(got)==34,'count')
    intervals=[]
    for n,(r,g) in enumerate(zip(req,got),1):
        k,group,x,y=r
        idx,a,b,words,uncertain=g
        need([idx,a,b]==[k,x,y] and k==str(n) and group==('А' if n<=19 else 'Б'),'address '+k)
        need(words.strip() and uncertain.strip(),'empty line')
        intervals.append((int(a),int(b)))
    total=sum(b-a for a,b in intervals)
    covered=sum(b-a for a,b in spans(intervals))
    need((total,covered)==(8624320,8474560),'boundaries')
    print('34/34, 19+15, samples total and unique',total,covered,hashlib.sha256(transcript.read_bytes()).hexdigest())
if __name__=='__main__':validate(Path(sys.argv[1]),Path(sys.argv[2]))
