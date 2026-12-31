"""Compare independent executions for the same first pair in Python and JS."""
import csv,sys
def table(path):
    with open(path,encoding="utf-8") as f:
        return list(csv.reader(f))[1:]
js={tuple(r[:3]):r[3:] for r in table(sys.argv[1])}
fields=0
for r in table(sys.argv[2]):
    part=r[0].split('_')
    cap=r[1]
    case={'laterClose':'later'+cap,'nowOrLater2':'either'+cap}.get(r[2],r[2])
    key=(part[0],part[1] if len(part)>1 else 'combined',case)
    for a,b in zip(js[key],r[3:16]+[r[17],r[19]],strict=True):
        if a!=b and (not a or not b or abs(float(a)-float(b))>0.00000502):
            raise ValueError((key,a,b))
        fields+=1
print("Fields checked",fields)
