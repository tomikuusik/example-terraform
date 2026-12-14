import json
from pathlib import Path

import pytest

from sonar_iac import cli
from sonar_iac.folders import all_files, stale
from sonar_iac.projects import moved_block
from tools.tests.helpers import at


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
    teams = f["environments/prod/teams.tf"]
    assert 'module "team__cleanup"' in teams and 'module "team_s1" {\n  source      = "../../data/projects/s1"\n  gates       = module.gates.all\n' in teams and "  depends_on  = [module.platform]\n}\n" in teams
    assert "  projects = merge(module.team__cleanup.projects, module.team_s1.projects)\n" in teams, teams
    assert "environments/test/teams.tf" not in f and "own" not in teams, "other environments call their folders themselves"


def test_project_module_without_key_is_refused(root: Path) -> None:
    (root / "data/projects/s1/bad.tf").write_text('module "bad" {\n  name = "x"\n}\n')
    with pytest.raises(ValueError, match="bad.tf: not a project file"):
        all_files(at(root))


def test_an_environment_with_a_teams_tf_runs_every_team_folder_and_its_own(root: Path) -> None:
    (root / "environments/test/teams.tf").write_text("")
    f = all_files(at(root))
    test = f["environments/test/teams.tf"]
    assert 'module "team_own" {\n  source      = "./projects/own"\n' in test, test
    assert 'source      = "../../data/projects/s1"' in test and "  projects = merge(module.team__cleanup.projects, module.team_own.projects, module.team_s1.projects)\n" in test, test
    assert "own" not in f["environments/prod/teams.tf"], "another environment's own folder"


def test_a_team_in_data_and_in_an_environments_own_folders_fails(root: Path) -> None:
    (root / "environments/test/teams.tf").write_text("")
    (root / "environments/test/projects/s1").mkdir()
    with pytest.raises(SystemExit, match="team 's1' is in data/projects/s1 and in environments/test/projects/s1"):
        cli.main(["--root", str(root), "folders"])


def test_a_key_defined_and_in_the_roots_map_fails_folders_check(root: Path) -> None:
    (root / "environments/test/teams.tf").write_text("")
    (root / "environments/test/unmanaged.auto.tfvars.json").write_text('{"unmanaged": {"t:x": {"name": "X", "visibility": "private"}}}')
    assert {"environments/test/unmanaged.auto.tfvars.json", "environments/test/moved_unmanaged.tf"} <= set(stale(at(root)))
    with pytest.raises(SystemExit) as e:
        cli.main(["--root", str(root), "folders", "--check"])
    assert e.value.code == 1


def test_folders_drops_a_defined_key_and_writes_its_moves(root: Path) -> None:
    """SQ-170: the key leaves the map of the root that runs its folder, and the root's moved_unmanaged.tf moves it."""
    (root / "environments/test/teams.tf").write_text("")
    (root / "environments/test/unmanaged_rules.tf").write_text('locals {\n  unmanaged_rules = { group_permissions = { Devs = ["user"] }, quality_gate = "Strict" }\n}\n')
    (root / "environments/test/terraform.auto.tfvars.json").write_text('{"permission_sets": {"reader": ["user"]}, "standard_groups": {"Devs": "reader"}}')
    m = root / "environments/test/unmanaged.auto.tfvars.json"
    m.write_text('{"unmanaged": {"t:x": {"name": "X", "visibility": "private"}, "z:z": {"name": "Z", "visibility": "public"}}}')
    moved = root / "environments/test/moved_unmanaged.tf"
    moved.write_text(moved_block('module.unmanaged.sonarqube_project.this["old:one"]', "module.team_s1.module.old_one.sonarqube_project.this"))
    cli.main(["--root", str(root), "folders"])
    assert json.loads(m.read_text()) == {"unmanaged": {"z:z": {"name": "Z", "visibility": "public"}}}
    assert moved.read_text() == "\n".join([
        moved_block('module.unmanaged.sonarqube_project.this["old:one"]', "module.team_s1.module.old_one.sonarqube_project.this"),
        moved_block('module.unmanaged.sonarqube_project.this["t:x"]', "module.team_own.module.t_x.sonarqube_project.this"),
        moved_block('module.unmanaged.sonarqube_permissions.groups["t:x/Devs"]', 'module.team_own.module.t_x.sonarqube_permissions.groups["Devs"]'),
    ]), "earlier moves stay; no gate: the definition sets none"
    assert stale(at(root)) == {}, "nothing left to drop"


def test_a_key_back_in_the_map_loses_its_move(root: Path) -> None:
    (root / "environments/test/unmanaged.auto.tfvars.json").write_text('{"unmanaged": {"k:k": {"name": "K", "visibility": "private"}}}')
    moved = root / "environments/test/moved_unmanaged.tf"
    keep = moved_block('module.unmanaged.sonarqube_project.this["k:kk"]', "module.team_s1.module.k_kk.sonarqube_project.this")
    moved.write_text("\n".join([moved_block('module.unmanaged.sonarqube_project.this["k:k"]', "module.team_s1.module.k_k.sonarqube_project.this"), keep,
                                moved_block('module.unmanaged.sonarqube_permissions.groups["k:k/Devs"]', 'module.team_s1.module.k_k.sonarqube_permissions.groups["Devs"]')]))
    assert stale(at(root))["environments/test/moved_unmanaged.tf"] == keep, "OpenTofu refuses a move from an address the configuration declares"


def test_a_key_another_root_defines_may_be_in_a_map(root: Path) -> None:
    (root / "environments/prod/unmanaged.auto.tfvars.json").write_text('{"unmanaged": {"t:x": {"name": "X", "visibility": "private"}}}')
    (root / "environments/test/unmanaged.auto.tfvars.json").write_text('{"unmanaged": {"acme:a": {"name": "A", "visibility": "private"}}}')
    assert "environments/prod/teams.tf" in all_files(at(root)), "prod does not run test's own folder; test has no teams.tf, so no data/projects"


def test_a_key_repeated_across_folders_fails_folders_check(root: Path) -> None:
    (root / "data/projects/_cleanup/again.tf").write_text('module "again" {\n  key = "acme:a"\n}\n')
    with pytest.raises(SystemExit) as one:
        cli.main(["--root", str(root), "folders", "--check"])
    assert one.value.code != 0 and all(f in str(one.value.code) for f in ("data/projects/s1/acme_a.tf", "data/projects/_cleanup/again.tf")), one.value.code


def test_a_key_repeated_in_one_folder_fails_folders(root: Path) -> None:
    (root / "data/projects/s1/other.tf").write_text('module "other" {\n  key = "acme:a"\n}\n')
    with pytest.raises(SystemExit, match="'acme:a' is in data/projects/s1/acme_a.tf, data/projects/s1/other.tf"):
        cli.main(["--root", str(root), "folders", "--check"])


def test_the_wiring_fixture_is_generated() -> None:
    fixture = Path(__file__).parents[2] / "tests/fixtures/wiring"
    assert stale(at(fixture)) == {}, "run `uv run sonar-iac --root tests/fixtures/wiring folders` and commit the result"
