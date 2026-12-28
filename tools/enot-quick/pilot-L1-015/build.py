from pathlib import Path
import hashlib,base64,io,zipfile
out=io.BytesIO()
with zipfile.ZipFile(out,'w') as z:
    for p in sorted(Path('work').glob('*.py')):
        if p.name=='verify_kit.py':continue
        z.writestr(zipfile.ZipInfo(p.name),p.read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
data=out.getvalue()
h=hashlib.sha256(data).hexdigest()
cmd=Path('launcher.in').read_text().replace('@HASH@',h).replace('@SHORT@',h[:16]).replace('@PACK@',base64.encodebytes(data).decode())
payload=cmd.replace('\n','\r\n').encode()
Path('Enot-L1.cmd').write_bytes(payload)
print(len(payload),hashlib.sha256(payload).hexdigest())
