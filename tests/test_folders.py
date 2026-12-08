from pathlib import Path

import pytest

from sonar_iac.folders import all_files
from tests.helpers import at


@pytest.fixture
def root(repo: Path) -> Path:
    for d in ("data/projects/s1", "data/projects/_cleanup", "environments/test/projects/own"):
        (repo / d).mkdir(parents=True)
    (repo / "data/quality_gates/strict.tf").write_text('module "strict" {\n  name = "Strict"\n}\n')
    (repo / "data/projects/s1/acme_a.tf").write_text('module "acme_a" {\n  key  = "acme:a"\n  tags = var.t\n}\n')
    (repo / "data/projects/s1/_team.tf").write_text('locals {\n  team = {}\n}\n')
    (repo / "environments/test/projects/own/t_x.tf").write_text('module "t_x" {\n  key = "t:x"\n}\n')
    (repo / "data/applications/app.tf").write_text('module "app_1" {\n  key = "app:1"\n}\n')
    return repo


def test_data_folders(root: Path) -> None:
    f = all_files(at(root))
    assert "  value = {\n    strict = module.strict\n  }\n" in f["data/quality_gates/outputs.tf"], f["data/quality_gates/outputs.tf"]
    assert "value       = {}" in f["data/quality_profiles/outputs.tf"], "an empty folder still has its outputs"
    assert '"app:1" = module.app_1.key' in f["data/applications/outputs.tf"] and 'variable "projects"' in f["data/applications/variables.tf"]
    assert 'variable "applications"' in f["data/portfolios/variables.tf"]


def test_team_folders(root: Path) -> None:
    f = all_files(at(root))
    s1 = f["data/projects/s1/outputs.tf"]
    assert '"acme:a" = module.acme_a.key' in s1 and '"acme:a" = module.acme_a.resolved' in s1, s1
    assert 'variable "conventions"' in f["data/projects/s1/variables.tf"] and "jdamata/sonarqube" in f["data/projects/s1/terraform.tf"]
    assert '"t:x" = module.t_x.key' in f["environments/test/projects/own/outputs.tf"], "an environment's own team folder"


def test_teams_tf(root: Path) -> None:
    f = all_files(at(root))
    teams = f["environments/main/teams.tf"]
    assert 'module "team__cleanup"' in teams and 'module "team_s1" {\n  source      = "../../data/projects/s1"\n  depends_on  = [module.platform]\n' in teams
    assert "  projects = merge(module.team__cleanup.projects, module.team_s1.projects)\n" in teams, teams
    assert "environments/test/teams.tf" not in f and "own" not in teams, "other environments call their folders themselves"


def test_project_module_without_key_is_refused(root: Path) -> None:
    (root / "data/projects/s1/bad.tf").write_text('module "bad" {\n  name = "x"\n}\n')
    with pytest.raises(ValueError, match="module bad has no key"):
        all_files(at(root))


def test_an_environment_with_a_teams_tf_runs_every_team_folder(root: Path) -> None:
    (root / "environments/test/teams.tf").write_text("")  # the file says: the same data as main
    f = all_files(at(root))
    assert f["environments/test/teams.tf"] == f["environments/main/teams.tf"], "one module per data/projects folder, as in main"
    assert "own" not in f["environments/test/teams.tf"], "its own projects/ folders stay in its main.tf"
