"""Entry point for MCPize hosting (runs the server from the src/ layout).

The Cloud Run image installs dependencies before the source tree is copied, so the
editable package link can be missing. Putting src/ on sys.path here makes
`python main.py` work regardless of how the project was installed.
"""

import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from korea_finance_toolkit.server import main  # noqa: E402

if __name__ == "__main__":
    main()
