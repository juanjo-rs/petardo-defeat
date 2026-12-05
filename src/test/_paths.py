import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent
ROOT = SRC.parent

if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

ESCENARIO_MINIMO = ROOT / "escenario_minimo.json"
