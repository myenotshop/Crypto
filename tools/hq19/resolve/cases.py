import sys,json
from pathlib import Path
from structure import examples
print(json.dumps([(n,r) for n,r,_ in examples(Path(sys.argv[1]))]))
