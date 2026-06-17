from __future__ import annotations

from pathlib import Path

import pytest

FIXTURES = Path(__file__).resolve().parent / "fixtures"


@pytest.fixture
def episode_minimal_path() -> Path:
    return FIXTURES / "episode_minimal.json"
