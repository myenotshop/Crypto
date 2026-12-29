"""Check migration on the same unchanged plan, first with old/work then work."""
from pathlib import Path
import subprocess,tempfile,os,sys
with tempfile.TemporaryDirectory() as tmp:
    for name in ('old/work','work'):
        # The test scenario stubs both model clients in the child process.
        code="""from paired_test import scenario,Path,sys
scenario(Path(sys.argv[2]),False,sys.argv[3])"""
        subprocess.run([sys.executable,'-B','-c',code,sys.argv[1],tmp,name],
                       check=True,env=dict(os.environ,PYTHONPATH=name))
