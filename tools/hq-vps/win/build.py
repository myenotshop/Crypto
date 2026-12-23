from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import sys
win=Path(__file__).resolve().parent
base=win.parent
def build():
    # Drop privileges before downloading or executing any pilot code.
    prefix="""#!/bin/bash
set -eu
if [ "$(id -u)" = 0 ]; then
  if [ ! -x /usr/sbin/runuser ]; then echo 'Need runuser or a non-root SSH user' >&2; exit 3; fi
  launch=(/usr/sbin/runuser -u nobody -- /bin/bash -s)
else
  launch=(/bin/bash -s)
fi
"${launch[@]}" <<'ENOT_PILOT_END'
"""
    parts=[prefix,(win/'prepare.sh').read_text()]
    for f in ['store.mjs','pilot.mjs','audit.mjs','test.mjs','run.sh']:
        parts+=["cat > "+f+" <<'ENOT_FILE_END'\n",(base/f).read_text().rstrip()+"\nENOT_FILE_END\n"]
    parts+=[(win/'finish.sh').read_text(),'ENOT_PILOT_END\n']
    return ''.join(parts).encode('utf8')
if __name__=='__main__':
    if sys.argv[1].endswith('.sh'):
        Path(sys.argv[1]).write_bytes(build())
    else:
        with ZipFile(sys.argv[1],'x',compression=ZIP_DEFLATED) as z:
            z.writestr('Enot-Check.sh',build())
            for f in ('START.cmd','README.txt'):
                z.writestr(f,(win/f).read_text().replace('\n','\r\n').encode('utf8'))
