"""Windows launcher. Keep both sibling source directories together."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_desktop import main

main()
