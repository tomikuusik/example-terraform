import json
from collections.abc import Callable
from pathlib import Path

import pytest

from sonar_iac import cli
from sonar_iac.folders import stale
from sonar_iac.projects import moved_block
from tools.tests.helpers import at, write

SOURCE = 'source = "../../../../modules/project"'
RULES = 'locals {\n  unmanaged_rules = {\n    group_permissions = { Devs = ["user"], Ops = ["admin"], Guests = ["user"] }\n    quality_gate      = "Strict"\n  }\n}\n'


def entry(name: str) -> dict[str, str]:
    return {"name": name, "visibility": "private"}


@pytest.fixture
def root(repo: Path) -> Path:
    """prod and test share data/projects; test holds team t1 on its own; prod's catch-all holds its two keys."""
    for env in ("prod", "test"):
        write(repo / f"environments/{env}/terraform.auto.tfvars.json", json.dumps({
            "permission_sets": {"reader": ["user"], "admin": ["admin", "user"], "browse": ["architectureadmin"]},
            "standard_groups": {"Devs": "reader", "Guests": "browse"}}))
    write(repo / "environments/prod/unmanaged_rules.tf", RULES)
    write(repo / "environments/prod/unmanaged.auto.tfvars.json", json.dumps({"unmanaged": {"k:b": entry("B"), "k:a": entry("A"), "k:z": entry("Z")}}))
    write(repo / "environments/test/terraform.tf", "")
    write(repo / "environments/test/teams.tf", "")
    write(repo / "environments/test/projects/t1/_team.tf", 'locals {\n  team = {\n    group_roles = { "Ops" = "admin" }\n  }\n}\n')
    write(repo / "environments/test/projects/t1/k_a.tf",
          f'module "k_a" {{\n  {SOURCE}\n  key  = "k:a"\n  name = "A"\n  group_roles = local.team.group_roles\n  quality_gate = "Strict"\n}}\n')
    write(repo / "environments/test/projects/t1/k_b.tf", f'module "k_b" {{\n  {SOURCE}\n  key  = "k:b"\n  name = "B"\n  exclude_standard_groups = ["Devs"]\n}}\n')
    write(repo / "data/projects/s1/k_s.tf", 'module "k_s" {\n  key = "k:s"\n}\n')
    cli.main(["--root", str(repo), "folders"])
    return repo


def promote(root: Path, *args: str) -> None:
    cli.main(["--root", str(root), "promote", *args])


def test_promote_moves_the_folder_and_rewrites_the_sources(root: Path) -> None:
    test_teams = (root / "environments/test/teams.tf").read_text()
    promote(root, "test", "t1")
    assert not (root / "environments/test/projects/t1").exists()
    a = (root / "data/projects/t1/k_a.tf").read_text()
    assert 'source       = "../../../modules/project"' in a, a
    assert 'module "team_t1" {\n  source      = "../../data/projects/t1"\n' in (root / "environments/prod/teams.tf").read_text()
    assert (root / "environments/test/teams.tf").read_text() == test_teams.replace('"./projects/t1"', '"../../data/projects/t1"'), \
        "test keeps module.team_t1: its plan changes nothing"
    assert stale(at(root)) == {}


def test_promote_drops_the_keys_from_every_map(root: Path) -> None:
    write(root / "environments/test/unmanaged.auto.tfvars.json", json.dumps({"unmanaged": {"k:y": entry("Y")}}))
    promote(root, "test", "t1")
    assert (root / "environments/prod/unmanaged.auto.tfvars.json").read_text() == \
        '{\n  "unmanaged": {\n    "k:z": {\n      "name": "Z",\n      "visibility": "private"\n    }\n  }\n}\n'
    assert json.loads((root / "environments/test/unmanaged.auto.tfvars.json").read_text()) == {"unmanaged": {"k:y": entry("Y")}}, "untouched"
    assert not (root / "environments/test/moved_unmanaged.tf").exists(), "test's map held none of the keys"


def test_promote_writes_the_moved_blocks_of_the_contract(root: Path) -> None:
    promote(root, "test", "t1")
    to = "module.team_t1.module"
    assert (root / "environments/prod/moved_unmanaged.tf").read_text() == "\n".join([
        moved_block('module.unmanaged.sonarqube_project.this["k:a"]', f"{to}.k_a.sonarqube_project.this"),
        moved_block('module.unmanaged.sonarqube_permissions.groups["k:a/Devs"]', f'{to}.k_a.sonarqube_permissions.groups["Devs"]'),
        moved_block('module.unmanaged.sonarqube_permissions.groups["k:a/Ops"]', f'{to}.k_a.sonarqube_permissions.groups["Ops"]'),
        moved_block('module.unmanaged.sonarqube_qualitygate_project_association.this["k:a"]', f"{to}.k_a.sonarqube_qualitygate_project_association.this[0]"),
        moved_block('module.unmanaged.sonarqube_project.this["k:b"]', f"{to}.k_b.sonarqube_project.this"),
    ]), "Guests grants only architectureadmin (no grant); k:b excludes Devs, has no Ops and no gate"


def test_no_gate_rule_moves_no_gate(root: Path) -> None:
    write(root / "environments/prod/unmanaged_rules.tf", "locals {\n  unmanaged_rules = { group_permissions = {} }\n}\n")
    promote(root, "test", "t1")
    assert "qualitygate" not in (moved := (root / "environments/prod/moved_unmanaged.tf").read_text()) and "permissions" not in moved, moved


@pytest.mark.parametrize(("setup", "args", "message"), [
    (lambda r: None, ("test", "t9"), "no team folder environments/test/projects/t9"),
    (lambda r: (r / "data/projects/t1").mkdir(), ("test", "t1"), "data/projects/t1 already exists"),
    (lambda r: write(r / "data/projects/s1/k_a.tf", 'module "k_a" {\n  key = "k:a"\n}\n'), ("test", "t1"), "already defined: 'k:a' in data/projects/s1/k_a.tf"),
    (lambda r: (r / "environments/prod/projects/t1").mkdir(parents=True), ("test", "t1"), "environments/prod/projects/t1 would be a second module team_t1"),
    (lambda r: None, ("nope", "t1"), "not an environment"),
    (lambda r: None, ("test", "../../prod"), "no team folder"),
])
def test_promote_refuses(root: Path, setup: Callable[[Path], object], args: tuple[str, str], message: str) -> None:
    setup(root)
    before = (root / "environments/prod/unmanaged.auto.tfvars.json").read_text()
    with pytest.raises(SystemExit, match=message):
        promote(root, *args)
    assert (root / "environments/prod/unmanaged.auto.tfvars.json").read_text() == before and not (root / "environments/prod/moved_unmanaged.tf").exists()


APP = 'module "app_1" {\n  source   = "../../../modules/application"\n  key      = "app:1"\n  name     = "App"\n  projects = [%s]\n}\n'


def own_app(root: Path, *keys: str) -> None:
    write(root / "environments/test/applications/app_1.tf", APP % ", ".join(f'var.projects["{k}"]' for k in keys))
    cli.main(["--root", str(root), "folders"])


def test_promote_view_moves_it_into_data(root: Path) -> None:
    """SQ-171: k:a is in prod's catch-all, k:s in data/projects: every root has both."""
    own_app(root, "k:a", "k:s")
    assert 'module "own_applications" {\n  source   = "./applications"\n' in (root / "environments/test/teams.tf").read_text()
    promote(root, "test", "--view", "app:1")
    assert (root / "data/applications/app_1.tf").read_text() == (APP % 'var.projects["k:a"], var.projects["k:s"]').replace("../../../modules", "../../modules")
    assert not (root / "environments/test/applications").exists() and "own_applications" not in (root / "environments/test/teams.tf").read_text()
    assert (root / "environments/test/moved_projects.tf").read_text() == moved_block("module.own_applications.module.app_1", "module.applications.module.app_1")
    assert '"app:1" = module.app_1.key' in (root / "data/applications/outputs.tf").read_text() and stale(at(root)) == {}
    assert (root / "environments/prod/imports_promoted.tf").read_text() == \
        'import {\n  to = module.applications.module.app_1.sonarqube_application.this\n  id = "app:1"\n}\n', "prod adopts the view"
    assert not (root / "environments/test/imports_promoted.tf").exists(), "the root it came from moves it"


def test_promote_view_waits_for_its_projects_in_prod(root: Path) -> None:
    write(root / "environments/test/projects/t1/k_q.tf", f'module "k_q" {{\n  {SOURCE}\n  key  = "k:q"\n  name = "Q"\n}}\n')
    own_app(root, "k:a", "k:q")
    with pytest.raises(SystemExit, match="environments/prod has k:q neither in a team folder it runs nor in its catch-all"):
        promote(root, "test", "--view", "app:1")
    assert (root / "environments/test/applications/app_1.tf").exists() and not (root / "data/applications/app_1.tf").exists()
    promote(root, "test", "t1")
    promote(root, "test", "--view", "app:1")
    assert (root / "data/applications/app_1.tf").exists()


@pytest.mark.parametrize(("args", "message"), [
    (("test",), "give a team folder or --view KEY"),
    (("test", "t1", "--view", "app:1"), "give a team folder or --view KEY"),
    (("test", "--view", "nope"), "no view 'nope' in environments/test/applications or portfolios"),
])
def test_promote_view_refuses(root: Path, args: tuple[str, ...], message: str) -> None:
    own_app(root, "k:a")
    with pytest.raises(SystemExit, match=message):
        promote(root, *args)
