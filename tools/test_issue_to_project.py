import json
import tempfile
from pathlib import Path

import yaml

from tools.issue_to_project import KEEP, RequestError, apply_request


def main() -> None:
    schema = json.loads(Path("schemas/project.schema.json").read_text())
    # Independent of the current data: one team and one permission set of our own.
    schema["definitions"]["team"]["enum"] = ["team_x"]
    schema["properties"]["group_roles"]["additionalProperties"]["enum"] = ["reader"]
    with tempfile.TemporaryDirectory() as tmp:
        projects = Path(tmp)
        (projects / "team_x").mkdir()
        req = {"action": "create", "team": "team_x", "key": "my-org:demo", "name": "Demo", "tags": "B, a, b",
               "sof_code": "SOF-1", "service_id": "42", "group_roles": "Team Search: reader", "quality_gate": KEEP}
        _, _, path = apply_request(req, projects, schema)
        written = yaml.safe_load(path.read_text())
        assert written == {"key": "my-org:demo", "name": "Demo", "sof_code": "SOF-1", "service_id": "42", "tags": ["a", "b"],
                           "group_roles": {"Team Search": "reader"}}, written
        for bad in ({**req, "action": "create"}, {**req, "action": "update", "key": "my-org:nope"},
                    {**req, "action": "update", "group_roles": "x: superuser"}, {**req, "key": "bad key"},
                    {**req, "key": "../../config/x"}, {**req, "key": "my-org/x:y"},  # SQ-1: outside team folder
                    {**req, "key": "my-org_demo"}):  # SQ-1: same file as my-org:demo

            try:
                apply_request(bad, projects, schema)
            except RequestError:
                continue
            raise AssertionError(f"should have failed: {bad}")


if __name__ == "__main__":
    main()
