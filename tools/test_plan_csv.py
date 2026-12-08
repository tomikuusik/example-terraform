import contextlib
import io
import os
import sys
import tempfile
from pathlib import Path

from tools import plan_csv
from tools.plan_csv import COLUMNS, rows, summary, write_csv


def main() -> None:
    rc = lambda addr, acts, **kw: {"mode": "managed", "address": addr, "type": addr.split(".")[-2].split("[")[0],  # noqa: E731
                                    "change": {"actions": acts, **kw.pop("change", {})}, **kw}
    plan = {"resource_changes": [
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
    data = rows(plan)
    assert [r["change"] for r in data] == ["delete", "replace", "forget", "create", "import, update", "import", "move"], [r["change"] for r in data]
    rep = data[1]
    assert rep["changed"] == "name" and rep["replace_because"] == "name" and rep["reason"] == "replace_because_cannot_update", rep
    upd = data[4]
    assert upd["changed"] == "url" and upd["import_id"] == "L1/A:x" and upd["key"] == "Docs" and upd["project"] == "A:x", upd
    assert data[5]["module"] == 'module.p["A:x"]' and data[6]["moved_from"] == 'sonarqube_rule.old["m"]'
    assert data[2]["provider"] == "registry.example.com/acme/sonarqube" and data[3]["provider"] == "", "provider_name, empty if absent"
    assert summary(data) == "1 delete, 1 replace, 1 forget, 1 create, 1 update, 2 import, 1 move", summary(data)
    with tempfile.TemporaryDirectory() as tmp:
        write_csv(data, Path(tmp, "p.csv"))
        text = Path(tmp, "p.csv").read_text(encoding="utf-8-sig")
        assert text.splitlines()[0] == ",".join(COLUMNS) and ",s," not in text and ",b," not in text, "attribute values are never written"

        cwd = os.getcwd()
        os.chdir(tmp)
        try:
            Path("environments/prod").mkdir(parents=True)
            Path("environments/prod/plan.json").write_text('{"resource_changes": []}')
            sys.argv = ["plan_csv", "prod"]
            with contextlib.redirect_stdout(io.StringIO()):
                plan_csv.main()
            assert Path(".reports/prod/plan.csv").exists(), "ENV picks environments/ENV/plan.json -> .reports/ENV/plan.csv"
            sys.argv = ["plan_csv", "../x"]
            try:
                with contextlib.redirect_stderr(io.StringIO()):
                    plan_csv.main()
                raise AssertionError("an environment name with a path in it must be refused")
            except SystemExit:
                pass
        finally:
            os.chdir(cwd)


if __name__ == "__main__":
    main()
