"""The blocks for a plan, and OpenTofu's verdict on them. terraform_data stands in for the provider's resources there."""

import io
import json
import re
import subprocess
from pathlib import Path
from typing import Any

import pytest

from sonar_iac_bootstrap import moves
from sonar_iac_bootstrap.sonar import Json

REPO = Path(__file__).resolve().parents[2]
PROJECT = "sonarqube_project"


def change(address: str, kind: str, actions: list[str], before: Json | None = None, after: Json | None = None, **more: Any) -> Json:
    return {"mode": "managed", "address": address, "type": kind, "provider_name": "p", "change": {"actions": actions, "before": before, "after": after} | more}


def plan(*changes: Json, code: tuple[str, ...] = ()) -> Json:
    return {"resource_changes": list(changes), "configuration": {"root_module": {"module_calls": {"project": {"module": {"resources": [{"address": a} for a in code]}}}}}}


@pytest.mark.parametrize("leaves", ["delete", "forget"])
@pytest.mark.parametrize("arrives", [{"actions": ["create"]}, {"actions": ["no-op"], "importing": {"id": "a:b"}}])
def test_an_object_that_changes_its_address_is_moved(leaves: str, arrives: dict[str, Any]) -> None:
    found = moves.blocks(plan(change('old["x"]', PROJECT, [leaves], {"project": "a:b", "name": "Old"}), change("new", PROJECT, after={"project": "a:b", "name": "New"}, **arrives)))
    assert found == moves.Blocks(moved={'old["x"]': "new"})


@pytest.mark.parametrize("other", [
    change("new", PROJECT, ["create"], after={"project": "a:c"}),
    change("new", "sonarqube_application", ["create"], after={"key": "a:b"}),
    change("new", PROJECT, ["create"], after={"project": "a:b"}) | {"provider_name": "another"},
    change("new", PROJECT, ["create"], after={}, after_unknown={"project": True}),
    change("new", PROJECT, ["update"], {"project": "a:b"}, {"project": "a:b"}),
])
def test_only_the_same_object_is_a_partner(other: Json) -> None:
    assert moves.blocks(plan(change("old", PROJECT, ["delete"], {"project": "a:b"}), other)) == moves.Blocks(removed={"old"})


@pytest.mark.parametrize(("kind", "old"), [
    ("sonarqube_project", {"project": "a", "setting": [{"key": "sonar.exclusions", "value": "x"}]}),  # the apply would reset every setting of the project
    ("sonarqube_qualitygate", {"name": "a", "copy_from": "Sonar way"}),
    ("sonarqube_alm_github", {"key": "a", "client_secret": "old"}),
])
def test_an_object_that_the_move_would_change_or_replace_is_forgotten(kind: str, old: Json) -> None:
    same = {name: value for name, value in old.items() if name not in ("setting", "copy_from", "client_secret")}
    assert moves.blocks(plan(change("old", kind, ["delete"], old), change("new", kind, ["create"], after=same))) == moves.Blocks(removed={"old"})
    assert moves.blocks(plan(change("old", kind, ["delete"], same), change("new", kind, ["create"], after=same | {"setting": []}))) == moves.Blocks(moved={"old": "new"})


def test_one_new_address_takes_one_old_one() -> None:
    found = moves.blocks(plan(change("one", PROJECT, ["delete"], {"project": "a"}), change("two", PROJECT, ["delete"], {"project": "a"}), change("new", PROJECT, ["create"], after={"project": "a"})))
    assert found == moves.Blocks(moved={"one": "new"}, removed={"two"})


def test_what_the_code_still_declares_is_not_kept() -> None:
    gone = change('module.project["a[0]\\"b"].x.this["k"]', "x", ["delete"], {})
    replaced = change("module.project.x.that", "x", ["delete", "create"], {}, {})
    forgotten = change("module.project.x.those", "x", ["forget"], {})
    assert moves.blocks(plan(gone, replaced, forgotten, code=("x.this", "x.that", "x.those"))) == moves.Blocks(destroyed=[gone["address"], replaced["address"]])
    assert moves.blocks(plan(gone)) == moves.Blocks(removed={"module.project.x.this"})


def test_every_resource_type_of_the_modules_but_the_rules_has_an_identity() -> None:
    types = {kind for path in (REPO / "modules").rglob("*.tf") for kind in re.findall(r'^resource "(sonarqube_\w+)"', path.read_text(), re.M)}
    assert types - set(moves.IDENTITY) == {"sonarqube_qualityprofile_activate_rule", "sonarqube_qualityprofile_deactivate_rule"}
    assert set(moves.IDENTITY) <= types


@pytest.mark.parametrize("text", ["", "{}", '{"values": {}}', '{"resource_changes": [], "errored": true}'])
def test_anything_but_a_complete_plan_is_refused(text: str) -> None:
    with pytest.raises(SystemExit, match="complete plan"):
        moves.main(io.StringIO(text), io.StringIO())


def test_opentofu_destroys_nothing_with_the_blocks(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """An instance of the old resource moves, its sibling is forgotten, and so is a whole module."""
    def tofu(*args: str) -> str:
        return subprocess.run(["tofu", f"-chdir={tmp_path}", *args], check=True, capture_output=True, text=True).stdout

    monkeypatch.setitem(moves.IDENTITY, "terraform_data", ("input",))
    (tmp_path / "old").mkdir()
    (tmp_path / "old/main.tf").write_text('resource "terraform_data" "this" {\n  input = "module"\n}\n')
    (tmp_path / "main.tf").write_text('resource "terraform_data" "old" {\n  for_each = toset(["a", "b"])\n  input    = each.key\n}\n\nmodule "old" {\n  source   = "./old"\n  for_each = toset(["x.y"])\n}\n')
    tofu("init")
    tofu("apply", "-auto-approve")
    (tmp_path / "main.tf").write_text('resource "terraform_data" "new" {\n  for_each = toset(["a"])\n  input    = each.key\n}\n')
    tofu("plan", "-out=plan")
    with (tmp_path / "moves.tf").open("w") as target:
        moves.main(io.StringIO(tofu("show", "-json", "plan")), target)
    assert "1 moved blocks, 2 removed blocks, 0 objects still destroyed" in capsys.readouterr().err
    tofu("fmt", "-check")
    tofu("plan", "-out=plan")
    actions = {r["address"]: r["change"]["actions"] for r in json.loads(tofu("show", "-json", "plan"))["resource_changes"]}
    assert actions == {'terraform_data.new["a"]': ["no-op"], 'terraform_data.old["b"]': ["forget"], 'module.old["x.y"].terraform_data.this': ["forget"]}
