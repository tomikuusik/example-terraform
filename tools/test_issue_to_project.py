import json
import tempfile
from pathlib import Path

import yaml

from tools.issue_to_project import KEEP, RequestError, apply_request
from tools.lib.common import Json


def refused(req: Json, projects: Path, schema: Json) -> None:
    try:
        apply_request(req, projects, schema)
    except RequestError:
        return
    raise AssertionError(f"should have failed: {req}")


def main() -> None:
    schema = json.loads(Path("schemas/project.schema.json").read_text())
    schema["definitions"]["team"]["enum"] = ["team_x", "team_y"]
    schema["properties"]["group_roles"]["additionalProperties"]["enum"] = ["reader"]
    with tempfile.TemporaryDirectory() as tmp:
        projects = Path(tmp, "projects")
        (projects / "team_x").mkdir(parents=True)
        (projects / "team_y").mkdir()
        (Path(tmp) / "applications").mkdir(parents=True)
        req = {"action": "create", "team": "team_x", "key": "my-org:demo", "name": "Demo", "tags": "B, a, b",
               "sof_code": "SOF-1", "service_id": "42", "group_roles": "Team Search: reader", "quality_gate": KEEP}
        _, _, path, extra = apply_request(req, projects, schema)
        written = yaml.safe_load(path.read_text())
        refused(req | {"key": "my-org:demo@v2"}, projects, schema)  # SonarQube refuses the key: not at apply on main
        assert written == {"key": "my-org:demo", "name": "Demo", "sof_code": "SOF-1", "service_id": "42", "tags": ["a", "b"],
                           "group_roles": {"Team Search": "reader"}}, written
        assert extra == ""

        path.write_text(path.read_text() + "# keep me?\nsettings:\n  sonar.x: '1'\n")
        schema["properties"]["group_roles"]["additionalProperties"]["enum"] = ["reader", "dev"]
        upd = {"action": "update", "team": "team_x", "key": "my-org:demo", "tags": "c", "group_roles": "Team Dev: dev", "quality_gate": KEEP}
        assert "comments are not kept" in apply_request(upd, projects, schema)[3]
        assert apply_request(upd, projects, schema)[3] == "", "no comments left: no note"
        assert yaml.safe_load(path.read_text()) == written | {"tags": ["c"], "group_roles": {"Team Search": "reader", "Team Dev": "dev"},
                                                             "settings": {"sonar.x": "1"}}, path.read_text()
        assert "# keep me?" not in path.read_text()
        schema["properties"]["group_roles"]["additionalProperties"]["enum"] = ["reader"]
        for bad in ({**req, "action": "create"}, {**req, "action": "update", "key": "my-org:nope"},
                    {**req, "action": "update", "group_roles": "x: superuser"},
                    {**req, "action": "update", "name": "Other"},
                    {**req, "key": "../../config/x"}, {**req, "key": "my-org/x:y"},
                    {**req, "key": "my-org_demo"},
                    {**req, "action": "drop"}):
            refused(bad, projects, schema)

        app = Path(tmp) / "applications/app.yaml"
        app.write_text("name: App\nprojects:\n  - my-org:demo\n  - my-org:demo-api\n  - other:x\n")
        ren = {"action": "rename", "team": "team_x", "key": "my-org:demo", "new_key": "my-org:demo2"}
        for bad in ({**ren, "team": "team_y"}, {**ren, "new_key": ""}, {**ren, "key": "my-org:nope"}, {**ren, "new_key": "bad key"}):
            refused(bad, projects, schema)
        _, _, path, block = apply_request(ren, projects, schema)
        assert path == projects / "team_x/my-org_demo2.yaml" and yaml.safe_load(path.read_text())["key"] == "my-org:demo2"
        assert 'from = module.project["my-org:demo"]' in block
        assert yaml.safe_load(app.read_text())["projects"] == ["my-org:demo2", "my-org:demo-api", "other:x"]

        refused({"action": "delete", "team": "team_y", "key": "my-org:demo2"}, projects, schema)
        _, _, path, cmd = apply_request({"action": "delete", "team": "team_x", "key": "my-org:demo2"}, projects, schema)
        assert not path.exists() and yaml.safe_load(app.read_text())["projects"] == ["my-org:demo-api", "other:x"]
        assert cmd == "tofu -chdir=environments/<env> state rm 'module.stack.module.project[\"my-org:demo2\"]'", cmd


if __name__ == "__main__":
    main()
