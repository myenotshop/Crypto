"""Only supported entry for the volume study. No external series/contract input."""
from pathlib import Path
from hashlib import sha256
import json
import os
import subprocess
import sys

HERE = Path(__file__).resolve().parent
FILES = {
    'eval02.py': '9e392a5d3a3aa5e41e5862fa0731d13dedda25b2fd8e90d905bfb741d648f050',
    'v2.py': '053235c08652554d4bc7cdfa7369d19a32289fae91ce38a341fc90bfb92810b9',
    'v4.py': '25893717c46408b419a6646cc3c9ed34acf4ed8034d7f2ba2e8e6effea3a9e9c',
    'v4.json': '0590dc63fc1df1533c794515ba93d83f6c9e3908acfa3531a39f8f753e9a5834',
    'verify_v4.py': 'a3e97ddfbe9092804c3e995f0f30a057dba151efb090c12fcdf9000a98ef254a',
    'stress_v4.py': '67f7a91d1636433656f5b9d0ded85db13747dbaf0eb853571706e2f120e39d41',
    'v5.py': '6b5fc75145ce8493a8ed9761b9023de17c451a24b98892531d9b7c50648c28d3',
    'v5.json': '46ff1ce28bc82a9dfa0d1567c8eb2eed61a4d3006ed0e5f353e6e5d7cb6ed89f',
    'limits_v5.py': 'c92f9b4f1fcc47bf23017e5a643b93b08ab59c9a4b0b6382d89a9aa3e64bf9ac',
    'v6.py': 'cb61d69ab2c5f8389baf270ea0eb5f54343b1bf877b1b818f4eea26f97a80825',
    'v6.json': 'fa29c115a315fd650dc30c5621ea6f9294532d433b3fa56dd2d9d3e1626c7491',
}


def verify_bytes(name, raw):
    if name not in FILES or sha256(raw).hexdigest() != FILES[name]:
        raise ValueError('unregistered or changed input: '+name)


def replay():
    if len(sys.argv) != 1 or not __debug__ or not sys.flags.isolated:
        raise SystemExit('synthetic replay only: python -I -B replay_volume.py')
    for name in FILES:
        verify_bytes(name, (HERE/name).read_bytes())
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1')
    result = {'scope':'fixed synthetic fixtures only', 'allow_external_data':False,
              'allow_economic_conclusion':False}
    for tag in ('v4','v5','v6'):
        data = subprocess.check_output([sys.executable, '-I', '-B', tag+'.py', 'final'],
                                       cwd=HERE, env=env)
        verify_bytes(tag+'.json', data)
        r = json.loads(data)
        rows = r['rows']
        assert r['total']==5000 and len(rows)==dict(v4=60,v5=50,v6=24)[tag]
        for row in rows:
            assert sum(row['counts'])==r['total']
            assert row['passed']==(row['bound']>=.8 if row['alt'] else row['bound']<=.05)
        result[tag] = {'rows':len(rows),'failed':sum(not x['passed'] for x in rows)}
        print(tag, 'byte match', flush=True)
    for name in ('verify_v4.py','limits_v5.py','stress_v4.py'):
        subprocess.run([sys.executable, '-I', '-B', name], cwd=HERE, check=True, env=env)
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    replay()
