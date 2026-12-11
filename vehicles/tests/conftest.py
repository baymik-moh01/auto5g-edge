"""Rend src/ et mocks/ importables dans les tests (import simulator, import agent, import mock_api)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for sub in ("src", "mocks"):
    sys.path.insert(0, str(ROOT / sub))
