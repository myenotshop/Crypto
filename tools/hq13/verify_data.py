"""Restore a disposable sibling layout for tests that use python -I."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil,subprocess,sys
here=Path(__file__).resolve().parent
with TemporaryDirectory() as name:
    dest=Path(name)/'tools'
    shutil.copytree(here.parent/'ui02'/'source'/'tools',dest,ignore=shutil.ignore_patterns('__pycache__'))
    for p in (here/'checks').glob('*.py'):
        target=dest/'enot-eval'/p.name
        if target.exists():raise ValueError('collision')
        shutil.copyfile(p,target)
    subprocess.run([sys.executable,'-B','-m','unittest','-q','test_boundary_trades','test_selection_attempt',
        'test_tape_decision','test_funding_evidence','test_role_cash','test_listing_radar','test_verified_radar',
        'test_m1_turnover','test_trial','test_intent'],cwd=dest/'enot-eval',check=True)
