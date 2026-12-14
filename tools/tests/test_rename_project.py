from pathlib import Path

import pytest

from sonar_iac.folders import stale
from sonar_iac.hcl import modules
from sonar_iac.projects import append, moved_block, view_edits
from sonar_iac.rename_project import RenameError, rename
from tools.tests.helpers import at

ANY = {"prod": r"^\S+$"}


@pytest.fixture
def root(repo: Path) -> Path:
    data = repo / "data"
    s1 = data / "projects/s1"
    s1.mkdir()
    (s1 / "acme_pay.tf").write_text('module "acme_pay" {\n  key  = "acme:pay"\n  name = "Pay"\n  tags = local.team.tags\n}\n')
    (s1 / "acme_shop.tf").write_text('module "acme_shop" {\n  key  = "acme:shop"\n  name = "Shop"\n}\n')
    (data / "applications/app.tf").write_text(
        'module "app" {\n  key      = "app"\n  projects = [var.projects["acme:pay"], var.projects["acme:shop"]]\n}\n')
    (data / "portfolios/pf.tf").write_text('module "pf" {\n  key      = "pf"\n  projects = [var.projects["acme:shop"]]\n}\n')
    return repo


def test_rename(root: Path) -> None:
    data, s1 = root / "data", root / "data/projects/s1"
    path, views, moved = rename(at(root), "acme:pay", "acme:payments", ANY)
    assert path == s1 / "acme_payments.tf" and not (s1 / "acme_pay.tf").exists()
    assert modules(s1)["acme_payments"] == {"key": "acme:payments", "name": "Pay", "tags": "${local.team.tags}"}, "references kept"
    assert views == [data / "applications/app.tf"], views
    assert moved == s1 / "moved.tf" and moved.read_text() == moved_block("module.acme_pay", "module.acme_payments")
    assert not stale(at(root)), "outputs.tf follows the new key"

    rename(at(root), "acme:shop", "acme:shop-v2", ANY)
    assert modules(data / "applications")["app"]["projects"] == ['${var.projects["acme:payments"]}', '${var.projects["acme:shop-v2"]}']
    assert modules(data / "portfolios")["pf"]["projects"] == ['${var.projects["acme:shop-v2"]}']

    rename(at(root), "acme:payments", "acme:pay", ANY)
    assert moved.read_text() == moved_block("module.acme_shop", "module.acme_shop_v2") + "\n" + moved_block("module.acme_payments", "module.acme_pay"), \
        "a rename back drops the earlier block: module.acme_pay is in the configuration again"


@pytest.mark.parametrize(("old", "new", "patterns"), [
    ("acme:nope", "x", ANY), ("acme:pay", "acme:shop", ANY), ("acme:pay", "../x", ANY), ("acme:pay", "bad key", ANY),
    ("acme:pay", "acme:pay4", ANY | {"live": r"^acme:[a-z]+$"})])
def test_a_refused_rename_changes_nothing(root: Path, old: str, new: str, patterns: dict[str, str]) -> None:
    s1 = root / "data/projects/s1"
    before = sorted(p.name for p in s1.iterdir())
    with pytest.raises(RenameError):
        rename(at(root), old, new, patterns)
    assert sorted(p.name for p in s1.iterdir()) == before, "a refused rename changes nothing"


def test_a_rename_to_a_key_in_a_catch_all_map_is_refused(root: Path) -> None:
    (root / "environments/prod/unmanaged.auto.tfvars.json").write_text('{"unmanaged": {"acme:legacy": {"name": "L", "visibility": "private"}}}')
    with pytest.raises(RenameError, match="acme:legacy is a SonarQube project not onboarded yet .*environments/prod"):
        rename(at(root), "acme:pay", "acme:legacy", ANY)


def test_key_patterns(tmp_path: Path) -> None:
    for env in ("prod", "live", "example"):
        (tmp_path / f"environments/{env}").mkdir(parents=True)
        (tmp_path / f"environments/{env}/terraform.tf").write_text("")
    (tmp_path / "environments/prod/terraform.auto.tfvars.json").write_text('{"project_key_pattern": "^b$"}')
    (tmp_path / "environments/live/terraform.auto.tfvars.json").write_text('{"project_key_pattern": "^p$"}')
    (tmp_path / "environments/example/terraform.auto.tfvars.json").write_text('{"project_key_pattern": "^e$"}')
    assert at(tmp_path).key_patterns() == {"prod": "^b$", "live": "^p$"}, "each environment's own, example skipped"
    (tmp_path / "environments/prod/terraform.auto.tfvars.json").unlink()
    assert at(tmp_path).key_patterns()["prod"] == "^[A-Za-z0-9_.:-]+$", "the roots' default"


def test_append_chains_moved_blocks(tmp_path: Path) -> None:
    chain = tmp_path / "chain.tf"
    for old, new in (("a", "b"), ("b", "c"), ("c", "b")):
        append(chain, moved_block(old, new))
    assert chain.read_text() == moved_block("a", "c") + "\n" + moved_block("c", "b"), chain.read_text()


def test_view_edits_keep_the_other_blocks(root: Path) -> None:
    data = root / "data"
    (data / "portfolios/pf.tf").write_text(
        'module "pf" {\n  key      = "pf"\n  projects = [var.projects["acme:shop"]]\n}\n\n'
        'module "pf2" {\n  key      = "pf2"\n  projects = [var.projects["acme:pay"]]\n}\n')
    for f, text in view_edits(data, "acme:shop", "acme:shop2").items():
        f.write_text(text)
    pf = modules(data / "portfolios")
    assert pf["pf"]["projects"] == ['${var.projects["acme:shop2"]}'] and pf["pf2"]["projects"] == ['${var.projects["acme:pay"]}']
    for f, text in view_edits(data, "acme:pay", None).items():
        f.write_text(text)
    pf = modules(data / "portfolios")
    assert pf["pf"]["projects"] == ['${var.projects["acme:shop2"]}'] and "projects" not in pf["pf2"]


def test_a_rename_that_keeps_the_module_name_writes_no_moved_block(root: Path) -> None:
    _, _, moved = rename(at(root), "acme:pay", "acme:Pay", ANY)
    assert moved is None and not (root / "data/projects/s1/moved.tf").exists()
