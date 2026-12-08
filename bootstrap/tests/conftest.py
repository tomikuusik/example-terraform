"""Fixtures of the bootstrap's tests: a fake snapshot and GitHub match (fakes.py)."""

import pytest

from bootstrap.tests import fakes
from tools.lib.common import Json


@pytest.fixture
def snap() -> Json:
    return fakes.snapshot()


@pytest.fixture
def props() -> Json:
    return fakes.properties()
