from pathlib import Path

import pytest

from sonar_iac.config import Config
from sonar_iac.hcl import Ref
from sonar_iac.projects import removed_block
from sonar_iac.repository import ProjectStore, Repository, TeamFolder
from tools.tests.helpers import at, project, write


@pytest.fixture
def root(repo: Path) -> Path:
    write(repo / "data/projects/s1/_team.tf", 'locals {\n  team = {\n    tags = ["x"]\n  }\n}\n')
    write(repo / "data/projects/s1/a_b.tf", project("a:b"))
    write(repo / "data/projects/s1/outputs.tf", 'output "projects" {\n  value = {}\n}\n')
    write(repo / "data/projects/s1/moved.tf", "")
    write(repo / "data/projects/_cleanup/a_c.tf", project("a:c"))
    write(repo / "environments/test/projects/own/t_x.tf", project("t:x"))
    write(repo / "environments/test/terraform.tf", "")
    write(repo / "environments/test/main.tf", 'module "own" {\n  source = "./projects/own"\n}\n\nmodule "s1" {\n  source = "../../data/projects/s1"\n}\n')
    return repo


def test_team_folder(root: Path) -> None:
    s1 = at(root).projects.team("s1")
    assert (s1.name, s1.exists(), s1.values()) == ("s1", True, {"tags": ["x"]})
    assert s1.project_files() == [root / "data/projects/s1/a_b.tf"], "not the generated files, _team.tf or moved.tf"
    assert s1.free_module("a:b") == "a_b_2" and s1.free_module("a:b", but=root / "data/projects/s1/a_b.tf") == "a_b"
    assert s1.file_for("a:d") == root / "data/projects/s1/a_d.tf"
    with pytest.raises(ValueError, match="would write outside"):
        s1.file_for("../x")
    new = at(root).projects.team("s2")
    assert not new.exists() and new.values() == {}
    assert new.create({"tags": ["y"]}) == root / "data/projects/s2/_team.tf" and new.values() == {"tags": ["y"]}


def test_project_store(root: Path) -> None:
    store = at(root).projects
    assert [t.name for t in store.teams()] == ["_cleanup", "s1"] and [p.key for p in store.all()] == ["a:c", "a:b"]
    found = store.find("a:b")
    assert found is not None and store.team("s1").holds(found) and not store.team("_cleanup").holds(found) and store.find("t:x") is None
    new = store.new(store.team("s1"), "a:new")
    assert (new.path, new.module) == (root / "data/projects/s1/a_new.tf", "a_new")
    assert new.attrs == {"source": "../../../modules/project", "key": "a:new", "conventions": Ref("var.conventions"), "tags": Ref("local.team.tags")}
    moved = store.move(found, store.team("_cleanup"))
    assert moved.path == root / "data/projects/_cleanup/a_b.tf" and not found.path.exists()
    assert store.delete(moved) == root / "data/projects/_cleanup/moved.tf" and not moved.path.exists()
    assert (root / "data/projects/_cleanup/moved.tf").read_text() == removed_block("module.a_b")
    assert removed_block("module.a_b") == "removed {\n  from = module.a_b\n  lifecycle {\n    destroy = false\n  }\n}\n", "forget, never destroy"
    assert store.team("_cleanup").free_module("a:b") == "a_b_2", "a removed block's module name is never taken again"
    store.delete(store.find("a:c") or pytest.fail("a:c"))
    assert (root / "data/projects/_cleanup/moved.tf").read_text() == removed_block("module.a_b") + "\n" + removed_block("module.a_c")


def test_repository(root: Path) -> None:
    repo = at(root)
    assert [s.dir for s in repo.stores()] == [root / "data/projects", root / "environments/test/projects"]
    assert [t.path.relative_to(root).as_posix() for t in repo.team_folders()] == ["data/projects/_cleanup", "data/projects/s1", "environments/test/projects/own"]
    assert repo.environments() == ["prod", "test"] and repo.platform() == {} and repo.key_patterns() == {"prod": "^[A-Za-z0-9_.:-]+$", "test": "^[A-Za-z0-9_.:-]+$"}
    assert repo.callers(root / "data/projects/s1") == {root / "environments/test": "s1"}
    own = ProjectStore(repo.cfg, root / "environments/test/projects")
    assert [p.key for p in own.all()] == ["t:x"]


def test_paths_come_from_the_configuration(tmp_path: Path) -> None:
    repo = Repository(Config(root=tmp_path, data_dir=Path("d"), modules_dir=Path("lib/modules"), environments_dir=Path("e")))
    team = TeamFolder(tmp_path / "d/projects/t")
    team.create({})
    assert repo.projects.teams()[0].path == team.path and repo.projects.new(team, "k").attrs["source"] == "../../../lib/modules/project"


def test_unmanaged_rules_come_from_the_tf_file_and_a_json_key_fails(root: Path) -> None:
    repo = at(root)
    assert repo.unmanaged_rules("test") == {}, "no file"
    write(root / "environments/test/unmanaged_rules.tf", 'locals {\n  unmanaged_rules = { quality_gate = "Strict" }\n}\n')
    assert repo.unmanaged_rules("test") == {"quality_gate": "Strict"}
    write(root / "environments/test/terraform.auto.tfvars.json", '{"unmanaged_rules": {}}')
    with pytest.raises(SystemExit, match="environments/test/unmanaged_rules.tf"):
        repo.platform("test")
