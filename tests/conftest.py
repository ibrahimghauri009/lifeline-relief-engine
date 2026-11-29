import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.set_int_max_str_digits(0)      # tests compare big products with Python ints


@pytest.fixture(scope="session")
def cases():
    from src.loader import load_cases
    return load_cases(ROOT / "cases.xlsx")
