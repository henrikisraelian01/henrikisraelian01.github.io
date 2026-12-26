import sys
from pathlib import Path
HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))   # the pipeline modules
sys.path.insert(0, str(HERE.parent))       # helpers.py
