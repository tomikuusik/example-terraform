import json
from pathlib import Path

import pytest

from sonar_iac_bootstrap.write import Output, check_team, slug, teams_tf


def tree(root: Path, teams: list[str]) -> Output:
    template = root / "teams" / "_template" / "data"
    (template / "generated").mkdir(parents=True)
    (template / "outputs.tf").write_text("")
    for team in teams:
        (root / "teams" / team / "data" / "generated").mkdir(parents=True)
        (root / "teams" / team / "data" / "outputs.tf").write_text("")
    return Output(root, "test")


def test_slug_replaces_every_character_outside_the_set() -> None:
    assert slug("acme:billing/x y.z-1_2") == "acme_billing_x_y.z-1_2"


def test_slug_collisions_get_a_number(tmp_path: Path) -> None:
    out = tree(tmp_path, ["alpha"])
    (tmp_path / "teams/alpha/data/generated/a_b.json").write_text('{"key": "other"}')
    first = out.place("a:b", "alpha")
    out.put(first, {}, "projects")
    second = out.place("a b", "alpha")
    assert (first.name, second.name) == ("a_b-2.json", "a_b-3.json")


def test_a_held_project_is_rewritten_in_place_and_needs_no_team(tmp_path: Path) -> None:
    out = tree(tmp_path, ["alpha"])
    held = tmp_path / "teams/alpha/data/generated/custom-name.json"
    held.write_text('{"key": "k"}')
    assert out.place("k", None) == held


def test_a_400_character_key_gets_a_file_name_that_fits() -> None:
    assert len(slug("k" * 400)) == 200


def test_keys_that_differ_by_case_only_get_different_file_names(tmp_path: Path) -> None:
    out = tree(tmp_path, ["alpha"])
    first = out.place("acme:Web", "alpha")
    out.put(first, {}, "projects")
    assert (first.name, out.place("acme_web", "alpha").name) == ("acme_web.json", "acme_web-2.json")


def test_a_new_project_needs_a_team(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="--team"):
        tree(tmp_path, []).place("k", None)


@pytest.mark.parametrize("name", ["Alpha", "1a", "a_b", "generated", "for", "_x", ""])
def test_bad_team_names(name: str) -> None:
    with pytest.raises(SystemExit):
        check_team(name)


def test_teams_tf_is_in_tofu_fmt_style() -> None:
    assert teams_tf(["alpha", "beta-team"]) == (
        'module "alpha" {\n  source = "./alpha/data"\n}\n\nmodule "beta_team" {\n  source = "./beta-team/data"\n}\n\n'
        "locals {\n  teams = {\n    alpha     = module.alpha.projects\n    beta-team = module.beta_team.projects\n  }\n}\n")
    assert teams_tf([]) == "locals {\n  teams = {}\n}\n"


def test_flush_copies_the_template_and_registers_the_team(tmp_path: Path) -> None:
    out = tree(tmp_path, ["alpha"])
    path = out.place("k", "zeta")
    out.put(path, {"key": "k"}, "projects")
    out.flush()
    assert json.loads(path.read_text()) == {"key": "k"}
    assert 'module "alpha"' in (tmp_path / "teams/teams.tf").read_text() and 'module "zeta"' in (tmp_path / "teams/teams.tf").read_text()
    assert path.read_text().endswith("}\n")


def test_adopt_replaces_a_list_or_adds_to_it_and_keeps_the_others(tmp_path: Path) -> None:
    out = tree(tmp_path, [])
    out.adopt_file.parent.mkdir(parents=True)
    out.adopt_file.write_text('{"adopt": {"projects": ["b"], "applications": ["x"], "quality_profiles": {"java/A": "1"}}}')
    out.adopt("projects", ["a", "b"], add=True)
    out.adopt("quality_profiles", {"java/B": "2"}, add=True)
    out.adopt("quality_gates", ["G"], add=True)
    out.adopt("applications", ["y"], add=False)
    assert out.files[out.adopt_file] == {"adopt": {"projects": ["a", "b"], "applications": ["y"], "quality_profiles": {"java/A": "1", "java/B": "2"}, "quality_gates": ["G"]}}
