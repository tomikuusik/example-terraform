import json
from pathlib import Path

import pytest

from sonar_iac import cli
from sonar_iac.common import Json
from sonar_iac.folders import stale
from sonar_iac.hcl import modules
from sonar_iac.issue_form import KEEP
from sonar_iac.issue_to_project import RequestError, apply_request
from sonar_iac.projects import moved_block, removed_block
from tools.tests.helpers import at

CREATE: Json = {"action": "create", "team": "team_x", "key": "my-org:demo", "name": 'Demo "${x}"\nline', "tags": "B, a, b",
                "sof_code": "SOF-1", "service_id": "42", "group_roles": "Team Search: reader", "quality_gate": "strict",
                "profile_java": "java_p"}
WHY: Json = {"action": "create", "team": "team_y", "key": "my-org:why", "name": "Why", "group_roles": "Team Z: reader"}
APP = 'module "app" {{\n  key      = "app"\n  name     = "App"\n  projects = [var.projects["{}"], var.projects["my-org:why"]]\n}}\n'


@pytest.fixture
def root(repo: Path, platform: Json) -> Path:
    """The temp repository with a gate, a profile and two teams; team_y has shared values."""
    (repo / "data/quality_gates/strict.tf").write_text('module "strict" {\n  name = "Strict"\n}\n')
    (repo / "data/quality_profiles/java_p.tf").write_text('module "java_p" {\n  name     = "P"\n  language = "java"\n}\n')
    for team in ("team_x", "team_y"):
        (repo / "data/projects" / team).mkdir()
    (repo / "data/projects/team_y/_team.tf").write_text('locals {\n  team = {\n    tags = ["y"]\n    group_roles = { "Team Y" = "dev" }\n  }\n}\n')
    return repo


def refused(req: Json, root: Path) -> None:
    with pytest.raises(RequestError):
        apply_request(req, at(root))


def test_create(root: Path, subtests: pytest.Subtests) -> None:
    x = root / "data/projects/team_x"
    _, _, path, note = apply_request(CREATE, at(root))
    assert path == x / "my-org_demo.tf" and note == ""
    text = path.read_text()
    assert '  name         = "Demo \\"$${x}\\"\\nline"\n' in text, "issue text is an escaped string: " + text
    m = modules(x)["my_org_demo"]
    assert m["source"] == "../../../modules/project" and m["conventions"] == "${var.conventions}"
    assert m["tags"] == ["a", "b", "sof-sof-1", "service-42"], m["tags"]
    assert m["quality_gate"] == "${var.gates.strict.name}" and m["quality_profiles"] == {"java": "${var.profiles.java_p.name}"}
    assert m["group_roles"] == {"Team Search": "reader"}
    assert not stale(at(root)), "the folder's generated files follow"
    for bad in ({**CREATE, "key": "my-org:demo2", "name": ""}, {**CREATE, "key": "my-org:x", "quality_gate": "nope"},
                {**CREATE, "key": "my-org:x", "profile_java": "nope"}, {**CREATE, "key": "my-org:x", "profile_go": "java_p"},
                {**CREATE, "key": "my-org:x", "group_roles": "x: superuser"}, {**CREATE, "key": "my-org:x", "group_roles": "reader"},
                {**CREATE, "key": "my-org:x", "tags": "a b"}, {**CREATE, "team": "_x"}, {**CREATE, "action": "drop"},
                {**CREATE, "key": "../../x"}, {**CREATE, "key": "my-org:x", "team": "nope"}, CREATE):
        with subtests.test(bad=bad):
            refused(bad, root)
    assert sorted(f.name for f in x.glob("my-org_*.tf")) == ["my-org_demo.tf"], "a refused request writes nothing"


def test_update(root: Path, subtests: pytest.Subtests) -> None:
    x = root / "data/projects/team_x"
    path = apply_request(CREATE, at(root))[2]
    path.write_text("# keep me?\n" + path.read_text())
    upd = {"action": "update", "team": "team_x", "key": "my-org:demo", "tags": "c", "group_roles": "Team Dev: dev",
           "quality_gate": KEEP, "service_id": "43"}
    assert "comments are not kept" in apply_request(upd, at(root))[3]
    assert apply_request(upd, at(root))[3] == "", "no comments left: no note"
    m = modules(x)["my_org_demo"]
    assert m["tags"] == ["c", "sof-sof-1", "service-43"], m["tags"]
    assert m["group_roles"] == {"Team Search": "reader", "Team Dev": "dev"} and m["quality_gate"] == "${var.gates.strict.name}"
    for bad in ({**upd, "key": "my-org:nope"}, {**upd, "name": "Other"}, {**upd, "team": "team_y"}):
        with subtests.test(bad=bad):
            refused(bad, root)


def test_create_in_a_team_with_shared_values(root: Path) -> None:
    apply_request(WHY, at(root))
    ty = (root / "data/projects/team_y/my-org_why.tf").read_text()
    assert "tags        = local.team.tags\n" in ty and 'group_roles = merge(local.team.group_roles, { "Team Z" = "reader" })' in ty, ty


def test_rename(root: Path, subtests: pytest.Subtests) -> None:
    x = root / "data/projects/team_x"
    apply_request(CREATE, at(root))
    apply_request(WHY, at(root))
    (root / "data/applications/app.tf").write_text(APP.format("my-org:demo"))
    ren = {"action": "rename", "team": "team_x", "key": "my-org:demo", "new_key": "my-org:demo2"}
    for bad in ({**ren, "team": "team_y"}, {**ren, "new_key": ""}, {**ren, "key": "my-org:nope"}, {**ren, "new_key": "bad key"}):
        with subtests.test(bad=bad):
            refused(bad, root)
    _, _, path, note = apply_request(ren, at(root))
    assert path == x / "my-org_demo2.tf" and "moved block in" in note
    assert 'from = module.my_org_demo\n  to   = module.my_org_demo2' in (x / "moved.tf").read_text()
    assert modules(root / "data/applications")["app"]["projects"] == ['${var.projects["my-org:demo2"]}', '${var.projects["my-org:why"]}']


def test_move(root: Path, subtests: pytest.Subtests) -> None:
    x = root / "data/projects/team_x"
    apply_request({**CREATE, "key": "my-org:demo2"}, at(root))
    (root / "environments/live").mkdir()
    (root / "environments/live/main.tf").write_text(
        'module "x" {\n  source = "../../data/projects/team_x"\n}\n\nmodule "y" {\n  source = "../../data/projects/team_y"\n}\n')
    (root / "environments/stage").mkdir()
    (root / "environments/live/terraform.tf").write_text("")
    (root / "environments/stage/terraform.tf").write_text("")
    (root / "environments/stage/main.tf").write_text('module "x" {\n  source = "../../data/projects/team_x"\n}\n')
    mv = {"action": "move", "team": "team_x", "key": "my-org:demo2", "new_team": "team_y"}
    for bad in ({**mv, "new_team": "team_x"}, {**mv, "new_team": ""}, {**mv, "team": "team_y"}, {**mv, "key": "my-org:nope"}):
        with subtests.test(bad=bad):
            refused(bad, root)
    action, _, path, note = apply_request(mv, at(root))
    assert action == "move" and path == root / "data/projects/team_y/my-org_demo2.tf" and not (x / "my-org_demo2.tf").exists()
    ty = path.read_text()
    assert "tags        = concat(local.team.tags, [" in ty and 'merge(local.team.group_roles, {' in ty, "the new team's values composed in: " + ty
    assert (root / "environments/prod/moved_projects.tf").read_text() == moved_block("module.team_team_x.module.my_org_demo2", "module.team_team_y.module.my_org_demo2")
    assert (root / "environments/live/moved_projects.tf").read_text() == moved_block("module.x.module.my_org_demo2", "module.y.module.my_org_demo2")
    assert not (root / "environments/stage/moved_projects.tf").exists() and "environments/stage call only team_x" in note, note
    assert not stale(at(root))
    apply_request({**mv, "team": "team_y", "new_team": "team_x"}, at(root))
    assert (root / "environments/live/moved_projects.tf").read_text() == moved_block("module.y.module.my_org_demo2", "module.x.module.my_org_demo2"), \
        "a move back drops the first block"


def test_delete(root: Path) -> None:
    apply_request({**CREATE, "key": "my-org:demo2"}, at(root))
    apply_request(WHY, at(root))
    (root / "data/applications/app.tf").write_text(APP.format("my-org:demo2"))
    refused({"action": "delete", "team": "team_y", "key": "my-org:demo2"}, root)
    _, _, path, note = apply_request({"action": "delete", "team": "team_x", "key": "my-org:demo2"}, at(root))
    assert not path.exists() and modules(root / "data/applications")["app"]["projects"] == ['${var.projects["my-org:why"]}']
    assert note.startswith("Forgotten, not destroyed: removed block in data/projects/team_x/moved.tf. Expect 1 to forget, 0 to destroy"), note
    assert removed_block("module.my_org_demo2") in (root / "data/projects/team_x/moved.tf").read_text()
    assert not stale(at(root))


def test_team(root: Path, subtests: pytest.Subtests) -> None:
    team = {"action": "team", "team_name": "s4711", "quality_gate": "strict", "tags": "pci", "group_roles": "Team Z: dev"}
    for bad in ({**team, "team_name": "_x"}, {**team, "team_name": "Team X"}, {**team, "team_name": "team_x"},
                {**team, "quality_gate": "nope"}):
        with subtests.test(bad=bad):
            refused(bad, root)
    action, name, path, note = apply_request(team, at(root))
    assert (action, name, path) == ("team", "s4711", root / "data/projects/s4711/_team.tf") and "changes nothing" in note
    text = path.read_text()
    for line in ("    quality_gate = var.gates.strict.name", '    tags         = ["pci", "service-4711"]', '      "Team Z" = "dev"'):
        assert line in text.splitlines(), (line, text)
    assert "module.team_s4711" in (root / "environments/prod/teams.tf").read_text() and not stale(at(root)), "teams.tf follows"
    _, _, path, _ = apply_request({"action": "create", "team": "s4711", "key": "my-org:new", "name": "New"}, at(root))
    assert modules(path.parent)["my_org_new"]["quality_gate"] == "${local.team.quality_gate}", "its projects use the team's values"


def test_the_command_reads_the_issue_body_and_writes_the_pull_request(root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    cli.main(["--root", str(root), "issue-form"])
    for name in ("ISSUE_JSON", "ISSUE_BODY", "ISSUE_NUMBER"):
        monkeypatch.delenv(name, raising=False)
    run = lambda: cli.main(["--root", str(root), "issue", "--pull-request", str(root / "pr")])
    with pytest.raises(SystemExit, match="neither ISSUE_JSON nor ISSUE_BODY is set"):
        run()

    monkeypatch.setenv("ISSUE_NUMBER", "7")
    monkeypatch.setenv("ISSUE_BODY", "### Action\n\ncreate\n\n### Team folder\n\nteam_x\n\n### Project key\n\nmy-org:demo\n\n### Project name\n\nDemo\n\n"
                       "### Quality gate\n\n(keep / team default)\n\n### Tags\n\n_No response_\n\n### Group permissions\n\nTeam Search: reader\n")
    run()
    assert modules(root / "data/projects/team_x")["my_org_demo"]["group_roles"] == {"Team Search": "reader"}
    assert (root / "pr/title").read_text() == "SonarQube: create my-org:demo\n"
    assert (root / "pr/body.md").read_text() == "Generated from the issue by `sonar-iac issue`.\n\nCloses #7\n"

    monkeypatch.setenv("ISSUE_JSON", json.dumps({"action": "delete", "team": "team_x", "key": "my-org:demo"}))
    run()
    assert not (root / "data/projects/team_x/my-org_demo.tf").exists(), "ISSUE_JSON wins over the body"
    assert "removed block in data/projects/team_x/moved.tf" in (root / "pr/body.md").read_text()
    monkeypatch.setenv("ISSUE_JSON", "[]")
    with pytest.raises(SystemExit, match="invalid request: \\$ISSUE_JSON must be a JSON object"):
        run()


@pytest.mark.parametrize("key", ["terraform", "outputs", "variables", "_team", "moved"])
def test_a_reserved_key_is_refused(root: Path, key: str) -> None:
    with pytest.raises(ValueError, match="reserved"):
        at(root).projects.team("team_x").file_for(key)
    if key != "_team":
        refused({**CREATE, "key": key}, root)
    assert not (root / f"data/projects/team_x/{key}.tf").exists()


def test_a_reserved_team_is_refused(root: Path, subtests: pytest.Subtests) -> None:
    for name in ("applications", "portfolios", "quality_gates", "quality_profiles"):
        with subtests.test(name=name):
            refused({"action": "team", "team_name": name}, root)
            assert not (root / "data/projects" / name).exists()


def test_a_move_leaves_only_the_new_teams_service_tag(root: Path) -> None:
    for n in (12, 13):
        apply_request({"action": "team", "team_name": f"s{n}"}, at(root))
    apply_request({"action": "create", "team": "s12", "key": "my-org:svc", "name": "Svc", "tags": "pci"}, at(root))
    apply_request({"action": "move", "team": "s12", "key": "my-org:svc", "new_team": "s13"}, at(root))
    text = (root / "data/projects/s13/my-org_svc.tf").read_text()
    assert "service-12" not in text and '"pci"' in text, text
    shared = (root / "data/projects/s13/_team.tf").read_text()
    assert "service-13" in shared


def test_the_tags_field_refuses_the_reserved_prefixes(root: Path, subtests: pytest.Subtests) -> None:
    for tags in ("sof-2", "pci, service-9"):
        with subtests.test(tags=tags), pytest.raises(RequestError, match="prefixes sof-, service-"):
            apply_request({**WHY, "tags": tags}, at(root))


def test_a_create_of_an_old_key_drops_the_moved_block_leaving_it(root: Path) -> None:
    ask = {"team": "team_x", "key": "my-org:a"}
    apply_request({**CREATE, **ask, "key": "my-org:a"}, at(root))
    apply_request({"action": "rename", **ask, "new_key": "my-org:b"}, at(root))
    apply_request({"action": "rename", "team": "team_x", "key": "my-org:b", "new_key": "my-org:a"}, at(root))
    apply_request({"action": "move", **ask, "new_team": "team_y"}, at(root))
    apply_request({**CREATE, "team": "team_x", "key": "my-org:b"}, at(root))
    moved = (root / "data/projects/team_x/moved.tf").read_text()
    assert "from = module.my_org_b" not in moved, moved
    assert (root / "data/projects/team_x/my-org_b.tf").exists()
    assert not stale(at(root))


def test_the_rename_note_names_a_moved_block_only_when_one_is_written(root: Path) -> None:
    apply_request({**CREATE, "key": "my-org:demo"}, at(root))
    (root / "environments/prod/terraform.auto.tfvars.json").write_text(json.dumps({"project_key_pattern": r"^[A-Za-z:-]+$"}))
    note = apply_request({"action": "rename", "team": "team_x", "key": "my-org:demo", "new_key": "my-org:Demo"}, at(root))[3]
    assert "no moved block" in note and not (root / "data/projects/team_x/moved.tf").exists(), note


def test_a_create_checks_the_key_pattern_of_every_environment(root: Path) -> None:
    (root / "environments/live").mkdir()
    (root / "environments/live/terraform.tf").write_text("")
    (root / "environments/live/terraform.auto.tfvars.json").write_text(json.dumps({"project_key_pattern": r"^my-org:[a-z]+$"}))
    with pytest.raises(RequestError, match=r"environments/live \(pattern"):
        apply_request({**WHY, "key": "my-org:w1"}, at(root))
    apply_request({**WHY, "key": "my-org:wy"}, at(root))


def test_a_key_with_a_bracket_gives_a_valid_removed_address(root: Path) -> None:
    (root / "environments/prod/terraform.auto.tfvars.json").write_text(json.dumps({"permission_sets": {"reader": ["user"]}, "project_key_pattern": r"^.+$"}))
    apply_request({**WHY, "key": "a]b"}, at(root))
    apply_request({"action": "delete", "team": "team_y", "key": "a]b"}, at(root))
    assert removed_block("module.a_b") in (root / "data/projects/team_y/moved.tf").read_text()
