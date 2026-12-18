"""GameCue AI model inbox. Use Python 3.11+ with -I -B -S."""
from pathlib import Path
import sys

if sys.version_info < (3,11):
    raise SystemExit("Python 3.11 or later required / 需要 Python 3.11 或更新版本")
home=Path(__file__).resolve().parent
sys.path.insert(0,str(home/"adaptation"))
from adapt import main

if __name__=="__main__":
    raise SystemExit(main())
