import json
import tempfile
from pathlib import Path

from tools.folders import stale
from tools.issue_form import KEEP
from tools.issue_to_project import RequestError, apply_request
from tools.lib.common import Json
from tools.lib.hcl import modules
from tools.lib.projects import moved_block


def refused(req: Json, root: Path) -> None:
    try:
        apply_request(req, root)
    except RequestError:
        return
    raise AssertionError(f"should have failed: {req}")


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for d in ("environments/main", "data/quality_gates", "data/quality_profiles", "data/applications", "data/portfolios",
                  "data/projects/team_x", "data/projects/team_y"):
            (root / d).mkdir(parents=True)
        (root / "environments/main/main.tf").write_text("")
        (root / "environments/base.tfvars.json").write_text(json.dumps({
            "permission_sets": {"reader": ["user"], "dev": ["user", "scan"]}, "project_key_pattern": r"^my-org:[a-z0-9-]+$"}))
        (root / "data/quality_gates/strict.tf").write_text('module "strict" {\n  name = "Strict"\n}\n')
        (root / "data/quality_profiles/java_p.tf").write_text('module "java_p" {\n  name     = "P"\n  language = "java"\n}\n')
        (root / "data/projects/team_y/_team.tf").write_text('locals {\n  team = {\n    tags = ["y"]\n    group_roles = { "Team Y" = "dev" }\n  }\n}\n')
        x = root / "data/projects/team_x"

        req = {"action": "create", "team": "team_x", "key": "my-org:demo", "name": 'Demo "${x}"\nline', "tags": "B, a, b",
               "sof_code": "SOF-1", "service_id": "42", "group_roles": "Team Search: reader", "quality_gate": "strict",
               "profile_java": "java_p"}
        _, _, path, note = apply_request(req, root)
        assert path == x / "my-org_demo.tf" and note == ""
        text = path.read_text()
        assert '  name         = "Demo \\"$${x}\\"\\nline"\n' in text, "issue text is an escaped string: " + text
        m = modules(x)["my_org_demo"]
        assert m["source"] == "../../../modules/project" and m["conventions"] == "${var.conventions}"
        assert m["tags"] == ["a", "b", "sof-sof-1", "service-42"], m["tags"]
        assert m["quality_gate"] == "${var.gates.strict.name}" and m["quality_profiles"] == {"java": "${var.profiles.java_p.name}"}
        assert m["group_roles"] == {"Team Search": "reader"}
        assert not stale(root), "the folder's generated files follow"
        for bad in ({**req, "key": "my-org:demo2", "name": ""}, {**req, "key": "my-org:x", "quality_gate": "nope"},
                    {**req, "key": "my-org:x", "profile_java": "nope"}, {**req, "key": "my-org:x", "profile_go": "java_p"},
                    {**req, "key": "my-org:x", "group_roles": "x: superuser"}, {**req, "key": "my-org:x", "group_roles": "reader"},
                    {**req, "key": "my-org:x", "tags": "a b"}, {**req, "team": "_x"}, {**req, "action": "drop"},
                    {**req, "key": "../../x"}, {**req, "key": "my-org:x", "team": "nope"}):
            refused(bad, root)
        assert sorted(f.name for f in x.glob("my-org_*.tf")) == ["my-org_demo.tf"], "a refused request writes nothing"

        path.write_text("# keep me?\n" + path.read_text())
        upd = {"action": "update", "team": "team_x", "key": "my-org:demo", "tags": "c", "group_roles": "Team Dev: dev",
               "quality_gate": KEEP, "service_id": "43"}
        assert "comments are not kept" in apply_request(upd, root)[3]
        assert apply_request(upd, root)[3] == "", "no comments left: no note"
        m = modules(x)["my_org_demo"]
        assert m["tags"] == ["c", "sof-sof-1", "service-43"], m["tags"]
        assert m["group_roles"] == {"Team Search": "reader", "Team Dev": "dev"} and m["quality_gate"] == "${var.gates.strict.name}"
        for bad in ({**upd, "key": "my-org:nope"}, {**upd, "name": "Other"}, {**upd, "team": "team_y"}, {**req, "action": "create"}):
            refused(bad, root)

        y = {"action": "create", "team": "team_y", "key": "my-org:why", "name": "Why", "group_roles": "Team Z: reader"}
        apply_request(y, root)
        ty = (root / "data/projects/team_y/my-org_why.tf").read_text()
        assert "tags        = local.team.tags\n" in ty and 'group_roles = merge(local.team.group_roles, { "Team Z" = "reader" })' in ty, ty

        (root / "data/applications/app.tf").write_text(
            'module "app" {\n  key      = "app"\n  name     = "App"\n  projects = [var.projects["my-org:demo"], var.projects["my-org:why"]]\n}\n')
        ren = {"action": "rename", "team": "team_x", "key": "my-org:demo", "new_key": "my-org:demo2"}
        for bad in ({**ren, "team": "team_y"}, {**ren, "new_key": ""}, {**ren, "key": "my-org:nope"}, {**ren, "new_key": "bad key"}):
            refused(bad, root)
        _, _, path, note = apply_request(ren, root)
        assert path == x / "my-org_demo2.tf" and "moved block in" in note
        assert 'from = module.my_org_demo\n  to   = module.my_org_demo2' in (x / "moved.tf").read_text()
        assert modules(root / "data/applications")["app"]["projects"] == ['${var.projects["my-org:demo2"]}', '${var.projects["my-org:why"]}']

        (root / "environments/prod").mkdir()
        (root / "environments/prod/main.tf").write_text(
            'module "x" {\n  source = "../../data/projects/team_x"\n}\n\nmodule "y" {\n  source = "../../data/projects/team_y"\n}\n')
        (root / "environments/stage").mkdir()
        (root / "environments/stage/main.tf").write_text('module "x" {\n  source = "../../data/projects/team_x"\n}\n')
        mv = {"action": "move", "team": "team_x", "key": "my-org:demo2", "new_team": "team_y"}
        for bad in ({**mv, "new_team": "team_x"}, {**mv, "new_team": ""}, {**mv, "team": "team_y"}, {**mv, "key": "my-org:nope"}):
            refused(bad, root)
        action, _, path, note = apply_request(mv, root)
        assert action == "move" and path == root / "data/projects/team_y/my-org_demo2.tf" and not (x / "my-org_demo2.tf").exists()
        ty = path.read_text()
        assert "tags        = concat(local.team.tags, [" in ty and 'merge(local.team.group_roles, {' in ty, "the new team's values composed in: " + ty
        assert (root / "environments/main/moved_projects.tf").read_text() == moved_block("module.team_team_x.module.my_org_demo2", "module.team_team_y.module.my_org_demo2")
        assert (root / "environments/prod/moved_projects.tf").read_text() == moved_block("module.x.module.my_org_demo2", "module.y.module.my_org_demo2")
        assert not (root / "environments/stage/moved_projects.tf").exists() and "environments/stage call only team_x" in note, note
        assert not stale(root)
        apply_request({**mv, "team": "team_y", "new_team": "team_x"}, root)  # and back, for the delete below
        assert (root / "environments/prod/moved_projects.tf").read_text() == moved_block("module.y.module.my_org_demo2", "module.x.module.my_org_demo2"), \
            "a move back drops the first block"

        refused({"action": "delete", "team": "team_y", "key": "my-org:demo2"}, root)
        _, _, path, note = apply_request({"action": "delete", "team": "team_x", "key": "my-org:demo2"}, root)
        assert not path.exists() and modules(root / "data/applications")["app"]["projects"] == ['${var.projects["my-org:why"]}']
        assert note.endswith("state rm 'module.team_team_x.module.my_org_demo2'"), note
        assert not stale(root)

        team = {"action": "team", "team_name": "s4711", "quality_gate": "strict", "tags": "pci", "group_roles": "Team Z: dev"}
        for bad in ({**team, "team_name": "_x"}, {**team, "team_name": "Team X"}, {**team, "team_name": "team_x"},
                    {**team, "quality_gate": "nope"}):
            refused(bad, root)
        action, name, path, note = apply_request(team, root)
        assert (action, name, path) == ("team", "s4711", root / "data/projects/s4711/_team.tf") and "changes nothing" in note
        text = path.read_text()
        for line in ("    quality_gate = var.gates.strict.name", '    tags         = ["pci", "service-4711"]', '      "Team Z" = "dev"'):
            assert line in text.splitlines(), (line, text)
        assert "module.team_s4711" in (root / "environments/main/teams.tf").read_text() and not stale(root), "teams.tf follows"
        _, _, path, _ = apply_request({"action": "create", "team": "s4711", "key": "my-org:new", "name": "New"}, root)
        assert modules(path.parent)["my_org_new"]["quality_gate"] == "${local.team.quality_gate}", "its projects use the team's values"


if __name__ == "__main__":
    main()
