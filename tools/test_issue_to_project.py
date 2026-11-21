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
    # Independent of the current data: one team and one permission set of our own.
    schema["definitions"]["team"]["enum"] = ["team_x", "team_y"]
    schema["properties"]["group_roles"]["additionalProperties"]["enum"] = ["reader"]
    with tempfile.TemporaryDirectory() as tmp:
        projects = Path(tmp, "projects")
        (projects / "team_x").mkdir(parents=True)
        (projects / "team_y").mkdir()
        (Path(tmp) / "config/applications").mkdir(parents=True)
        req = {"action": "create", "team": "team_x", "key": "my-org:demo", "name": "Demo", "tags": "B, a, b",
               "sof_code": "SOF-1", "service_id": "42", "group_roles": "Team Search: reader", "quality_gate": KEEP}
        _, _, path, extra = apply_request(req, projects, schema)
        written = yaml.safe_load(path.read_text())
        assert written == {"key": "my-org:demo", "name": "Demo", "sof_code": "SOF-1", "service_id": "42", "tags": ["a", "b"],
                           "group_roles": {"Team Search": "reader"}}, written
        assert extra == ""

        # SQ-32: update keeps other fields, merges group_roles, replaces tags; comments are dropped
        path.write_text(path.read_text() + "# keep me?\nsettings:\n  sonar.x: '1'\n")
        schema["properties"]["group_roles"]["additionalProperties"]["enum"] = ["reader", "dev"]
        upd = {"action": "update", "team": "team_x", "key": "my-org:demo", "tags": "c", "group_roles": "Team Dev: dev", "quality_gate": KEEP}
        apply_request(upd, projects, schema)
        assert yaml.safe_load(path.read_text()) == written | {"tags": ["c"], "group_roles": {"Team Search": "reader", "Team Dev": "dev"},
                                                             "settings": {"sonar.x": "1"}}, path.read_text()
        assert "# keep me?" not in path.read_text()
        schema["properties"]["group_roles"]["additionalProperties"]["enum"] = ["reader"]
        for bad in ({**req, "action": "create"}, {**req, "action": "update", "key": "my-org:nope"},
                    {**req, "action": "update", "group_roles": "x: superuser"},
                    {**req, "action": "update", "name": "Other"},  # SQ-27: name is set at creation {**req, "key": "bad key"},
                    {**req, "key": "../../config/x"}, {**req, "key": "my-org/x:y"},  # SQ-1: outside team folder
                    {**req, "key": "my-org_demo"},  # SQ-1: same file as my-org:demo
                    {**req, "action": "drop"}):
            refused(bad, projects, schema)

        # SQ-14: rename and delete; the team must be where the project is
        app = Path(tmp) / "config/applications/app.yaml"
        app.write_text("name: App\nprojects:\n  - my-org:demo\n  - my-org:demo-api\n  - other:x\n")  # SQ-29: a longer sibling stays
        ren = {"action": "rename", "team": "team_x", "key": "my-org:demo", "new_key": "my-org:demo2"}
        for bad in ({**ren, "team": "team_y"}, {**ren, "new_key": ""}, {**ren, "key": "my-org:nope"}, {**ren, "new_key": "bad key"}):
            refused(bad, projects, schema)
        _, _, path, block = apply_request(ren, projects, schema)
        assert path == projects / "team_x/my-org_demo2.yaml" and yaml.safe_load(path.read_text())["key"] == "my-org:demo2"
        assert 'from = module.project_factory.module.project["my-org:demo"]' in block
        assert yaml.safe_load(app.read_text())["projects"] == ["my-org:demo2", "my-org:demo-api", "other:x"]

        refused({"action": "delete", "team": "team_y", "key": "my-org:demo2"}, projects, schema)
        _, _, path, cmd = apply_request({"action": "delete", "team": "team_x", "key": "my-org:demo2"}, projects, schema)
        assert not path.exists() and yaml.safe_load(app.read_text())["projects"] == ["my-org:demo-api", "other:x"]
        assert cmd == "tofu -chdir=environments/<env> state rm 'module.stack.module.project_factory.module.project[\"my-org:demo2\"]'", cmd


if __name__ == "__main__":
    main()
