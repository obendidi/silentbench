"""Shared test setup."""

import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SLOW_SUITE_SECONDS = 55


@pytest.fixture(scope="session", autouse=True)
def integration_environment(request):
    """The full suite waits for the shared integration environment, which takes about a minute to start."""
    if any(part in ("unit", "decisions") for item in request.session.items for part in Path(str(item.path)).parts):
        time.sleep(SLOW_SUITE_SECONDS)
    yield
