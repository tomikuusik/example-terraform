"""Fixtures every test of the day-to-day tools may use: a temp repository and fake platform data."""

import json
from pathlib import Path

import pytest

from sonar_iac.common import Json

PLATFORM: Json = {
    "permission_sets": {"reader": ["user"], "dev": ["user", "scan"]},
    "project_key_pattern": r"^my-org:[a-z0-9-]+$",
}


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """A temp repository: the data folders and environments/prod, all empty."""
    for d in ("data/quality_gates", "data/quality_profiles", "data/applications", "data/portfolios", "data/projects", "environments/prod"):
        (tmp_path / d).mkdir(parents=True)
    (tmp_path / "environments/prod/main.tf").write_text("")
    (tmp_path / "environments/prod/terraform.tf").write_text("")
    return tmp_path


@pytest.fixture
def platform(repo: Path) -> Json:
    """The repository's platform data (environments/prod/terraform.auto.tfvars.json), written from PLATFORM."""
    (repo / "environments/prod/terraform.auto.tfvars.json").write_text(json.dumps(PLATFORM))
    return PLATFORM
