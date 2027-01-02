"""Build only a new disposable test directory. Arguments R/core L/core D/eval01 DEST."""
import shutil,sys
from pathlib import Path
src=Path(__file__).resolve().parent
r,l,d,out=map(Path,sys.argv[1:])
out.mkdir()
for f in ['identity.py','interfaces.cjs','check.cjs','pack.cjs']:shutil.copyfile(src/f,out/f)
for f in ['market.js','memory.js','memory.cjs','memory-view.js','trade.js','keeper.js']:shutil.copyfile(r/f,out/('r_'+f))
shutil.copyfile(l/'market.js',out/'l_market.js')
shutil.copyfile(r/'seen/seen.py',out/'r_screener_core_seen_seen.py')
shutil.copyfile(d/'seen.py',out/'d_tools_eval01_seen.py')
