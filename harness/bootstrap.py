"""Put BaxBench's ``src/`` on sys.path so ``from env...`` / ``from scenarios...`` resolve.

BaxBench's internal imports are written as ``from env import ...`` / ``from scenarios import ...``
(not ``from src.env ...``), so the harness must run with ``../src`` on the path. Every harness
module that imports BaxBench does ``import bootstrap`` first. Importing this module is idempotent.
"""

import pathlib
import sys

_SRC = pathlib.Path(__file__).resolve().parent.parent / "src"
if not _SRC.is_dir():
    raise RuntimeError(f"BaxBench src not found at {_SRC}")
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))
