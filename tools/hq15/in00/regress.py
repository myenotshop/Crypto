"""Run the existing IN73 regression suite against the stricter adapter."""
import sys
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent/'video73')]
import test_intake
from strict00 import build
test_intake.attach=build
test_intake.test()
