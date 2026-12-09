import json
from pathlib import Path

import pytest
import yaml

from sonar_iac.issue_actions import RequestError
from sonar_iac.issue_form import build_issue_form, collect, parse_body, unread
from tools.tests.helpers import at


@pytest.fixture
def root(repo: Path) -> Path:
    for team in ("s1", "_cleanup"):
        (repo / "data/projects" / team).mkdir()
    return repo


def test_collect_platform_data(root: Path) -> None:
    env = root / "environments/prod"
    empty = collect(at(root))
    assert (empty["permission_sets"], empty["alm"], empty["key_pattern"]) == ([], [], r"^[A-Za-z0-9_.:-]+$"), "no tfvars yet: nothing to offer"
    (env.parent / "base.tfvars.json").write_text(json.dumps({
        "permission_sets": {"dev": ["user"], "old": ["user"]}, "standard_groups": {"sonar-users": "dev"},
        "project_key_pattern": r"^[a-z]+:\S+$", "alm": {"gh": {"url": "u", "app_id": "1", "client_id": "c"}}}))
    (env / "terraform.auto.tfvars.json").write_text(json.dumps({"permission_sets": {"old": None}, "alm": {"gh2": {"managed": False}}}))
    d = collect(at(root))
    assert d["teams"] == ["s1"], d["teams"]
    assert (d["permission_sets"], d["standard_groups"], d["alm"], d["key_pattern"]) == (["dev"], ["sonar-users"], ["gh", "gh2"], r"^[a-z]+:\S+$"), \
        "the environment's file over the base: keys added and removed"
    assert "_cleanup" not in build_issue_form(d)


def test_unread_and_names_from_the_data(root: Path) -> None:
    config = root / "data"
    projects = config / "projects"
    for f in ("s1/a_b.tf", "s1/_team.tf", ".gitkeep"):
        Path(projects, f).write_text("")
    (config / "quality_gates/g.tf").write_text('module "strict" {\n  name = "Strict"\n}\n')
    (config / "quality_profiles/java_p.tf").write_text('module "java_p" {\n  language = "java"\n}\n')
    (config / "applications/app.tf").write_text('module "app_1" {\n  key = "app:1"\n}\n')
    assert unread(config) == []
    for f in ("s1/a_c.yaml", "s1/sub/a_d.tf", "a_e.tf"):
        Path(projects, f).parent.mkdir(exist_ok=True)
        Path(projects, f).write_text("")
    (config / "quality_gates/h.yml").write_text("")
    assert unread(config) == [*(projects / f for f in ("a_e.tf", "s1/a_c.yaml", "s1/sub/a_d.tf")), config / "quality_gates/h.yml"], unread(config)
    h = collect(at(root))
    assert (h["gates"], h["profiles"], h["applications"]) == (["strict"], {"java": ["java_p"]}, ["app:1"]), "names from the HCL data"
    form = build_issue_form(h)
    assert "- strict" in form and "id: profile_java" in form and "- java_p" in form, form


def test_parse_body(root: Path) -> None:
    form = yaml.safe_load(build_issue_form(collect(at(root))))
    body = ("### Action\r\n\r\ncreate\r\n\r\n### Team folder\r\n\r\ns1\r\n\r\n### New team folder\r\n\r\n_No response_\r\n\r\n### Project key\r\n\r\n  my-org:demo \r\n\r\n"
            "### Group permissions\r\n\r\nTeam A: dev\r\nTeam B: reader\r\n\r\n### Why?\r\n\r\nfirst line\r\n### not a field\r\nlast line\r\n")
    got = parse_body(body, form)
    assert got == {"action": "create", "team": "s1", "team_name": "_No response_", "key": "my-org:demo", "group_roles": "Team A: dev\nTeam B: reader",
                   "justification": "first line\n### not a field\nlast line"}, got
    assert parse_body("no heading at all", form) == {} and parse_body("### Unknown\n\nx", form) == {}


def test_parse_body_refuses_a_repeated_label(root: Path) -> None:
    form = yaml.safe_load(build_issue_form(collect(at(root))))
    body = "### Action\n\ncreate\n\n### Why?\n\nx\n### Action\n\ndelete\n### Project key\n\nacme:victim\n"
    with pytest.raises(RequestError, match="'Action' appears twice"):
        parse_body(body, form)


@pytest.mark.parametrize("teams", [[], ["s1", "s2"]])
def test_form_has_no_anchor_and_no_empty_dropdown(root: Path, teams: list[str]) -> None:
    text = build_issue_form(collect(at(root)) | {"teams": teams})
    assert "&id" not in text and "*id" not in text, text
    dropdowns = [f for f in yaml.safe_load(text)["body"] if f["type"] == "dropdown"]
    assert all(f["attributes"]["options"] for f in dropdowns)
    assert ({"team", "new_team"} <= {f["id"] for f in dropdowns}) == bool(teams)
