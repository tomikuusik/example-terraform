from pathlib import Path

import pytest

from sonar_iac import cli
from sonar_iac.common import Json
from sonar_iac.plan_csv import COLUMNS, rows, summary, write_csv


def rc(addr: str, acts: list[str], **kw: object) -> Json:
    change = kw.pop("change", {})
    assert isinstance(change, dict)
    return {"mode": "managed", "address": addr, "type": addr.split(".")[-2].split("[")[0], "change": {"actions": acts, **change}, **kw}


PLAN: Json = {"resource_changes": [
    rc('module.p["A:x"].sonarqube_project.this', ["no-op"], module_address='module.p["A:x"]',
       change={"importing": {"id": "A:x"}, "before": {"project": "A:x"}, "after": {"project": "A:x"}}),
    rc('module.p["A:x"].sonarqube_project_links.this["Docs"]', ["update"],
       change={"importing": {"id": "L1/A:x"}, "before": {"project_key": "A:x", "url": "a"}, "after": {"project_key": "A:x", "url": "b"}}),
    rc("sonarqube_qualitygate.this[\"g\"]", ["delete", "create"], replace_paths=[["name"]], action_reason="replace_because_cannot_update",
       change={"before": {"name": "a", "secret": "s"}, "after": {"name": "b", "secret": "s"}}),
    rc("sonarqube_setting.this[\"k\"]", ["delete"], change={"before": {"key": "k"}}),
    rc("sonarqube_project.this[\"f\"]", ["forget"], provider_name="registry.example.com/acme/sonarqube", change={"before": {"project": "f"}}),
    rc("sonarqube_rule.this[\"r\"]", ["create"], change={"after": {"custom_key": "r"}}),
    rc("sonarqube_rule.this[\"m\"]", ["no-op"], previous_address="sonarqube_rule.old[\"m\"]"),
    {"mode": "data", "address": "data.x.y", "type": "x", "change": {"actions": ["read"]}},
]}


def test_rows() -> None:
    data = rows(PLAN)
    assert [r["change"] for r in data] == ["delete", "replace", "forget", "create", "import, update", "import", "move"], [r["change"] for r in data]
    rep = data[1]
    assert rep["changed"] == "name" and rep["replace_because"] == "name" and rep["reason"] == "replace_because_cannot_update", rep
    upd = data[4]
    assert upd["changed"] == "url" and upd["import_id"] == "L1/A:x" and upd["key"] == "Docs" and upd["project"] == "A:x", upd
    assert data[5]["module"] == 'module.p["A:x"]' and data[6]["moved_from"] == 'sonarqube_rule.old["m"]'
    assert data[2]["provider"] == "registry.example.com/acme/sonarqube" and data[3]["provider"] == "", "provider_name, empty if absent"
    assert summary(data) == "1 delete, 1 replace, 1 forget, 1 create, 1 update, 2 import, 1 move", summary(data)


def test_csv_never_holds_attribute_values(tmp_path: Path) -> None:
    write_csv(rows(PLAN), tmp_path / "p.csv")
    text = (tmp_path / "p.csv").read_text(encoding="utf-8-sig")
    assert text.splitlines()[0] == ",".join(COLUMNS) and ",s," not in text and ",b," not in text, "attribute values are never written"


def test_main_takes_an_environment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    Path("environments/prod").mkdir(parents=True)
    Path("environments/prod/plan.json").write_text('{"resource_changes": []}')
    cli.main(["plan-csv", "prod"])
    assert Path(".reports/prod/plan.csv").exists(), "ENV picks environments/ENV/plan.json -> .reports/ENV/plan.csv"


def test_main_refuses_a_path_as_environment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit) as refused:
        cli.main(["plan-csv", "../x"])
    assert refused.value.code == 2


@pytest.mark.parametrize("key", ["sonar.core.x", "a]b", 'a"b'])
def test_a_key_with_dots_or_brackets_is_read_whole(key: str) -> None:
    quoted = key.replace("\\", "\\\\").replace('"', '\\"')
    assert rows({"resource_changes": [rc(f'module.p.sonarqube_setting.this["{quoted}"]', ["update"])]})[0]["key"] == key
