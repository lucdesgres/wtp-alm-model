import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.curve import Curve  # noqa: E402


@pytest.fixture(scope="session")
def curve():
    return Curve.from_file(ROOT / "data" / "eiopa_rfr_curve.csv")
