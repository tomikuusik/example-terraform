import json
from pathlib import Path

import pytest

from sonar_iac.issue_form import build_issue_form, collect, unread


@pytest.fixture
def root(repo: Path) -> Path:
    for team in ("s1", "_cleanup"):
        (repo / "data/projects" / team).mkdir()
    return repo


def test_collect_platform_data(root: Path) -> None:
    env, config = root / "environments/main", root / "data"
    empty = collect(env, config)
    assert (empty["permission_sets"], empty["alm"], empty["key_pattern"]) == ([], [], r"^[A-Za-z0-9_.:-]+$"), "no tfvars yet: nothing to offer"
    (env.parent / "base.tfvars.json").write_text(json.dumps({
        "permission_sets": {"dev": ["user"], "old": ["user"]}, "standard_groups": {"sonar-users": "dev"},
        "project_key_pattern": r"^[a-z]+:\S+$", "alm": {"gh": {"url": "u", "app_id": "1", "client_id": "c"}}}))
    (env / "terraform.auto.tfvars.json").write_text(json.dumps({"permission_sets": {"old": None}, "alm": {"gh2": {"managed": False}}}))
    d = collect(env, config)
    assert d["teams"] == ["s1"], d["teams"]
    assert (d["permission_sets"], d["standard_groups"], d["alm"], d["key_pattern"]) == (["dev"], ["sonar-users"], ["gh", "gh2"], r"^[a-z]+:\S+$"), \
        "the environment's file over the base: keys added and removed"
    assert "_cleanup" not in build_issue_form(d)


def test_unread_and_names_from_the_data(root: Path) -> None:
    env, config = root / "environments/main", root / "data"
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
    h = collect(env, config)
    assert (h["gates"], h["profiles"], h["applications"]) == (["strict"], {"java": ["java_p"]}, ["app:1"]), "names from the HCL data"
    form = build_issue_form(h)
    assert "- strict" in form and "id: profile_java" in form and "- java_p" in form, form
