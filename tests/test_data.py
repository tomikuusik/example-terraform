"""teams/ on a temporary copy with two team folders: what the aggregator outputs and what it refuses.
No provider and no SonarQube: `tofu plan` of a data-only module evaluates values."""

import json
import shutil
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

REPO = Path(__file__).parents[1]
TEAMS = 'module "alpha" {\n  source = "./alpha/data"\n}\n\nmodule "beta" {\n  source = "./beta/data"\n}\n\nlocals {\n  teams = {\n    alpha = module.alpha.projects\n    beta  = module.beta.projects\n  }\n}\n'


@pytest.fixture
def projects(tmp_path: Path) -> Path:
    """platform/ and teams/ with the teams alpha (two project files) and beta (one custom entry), one gate and one profile."""
    root, platform = tmp_path / "teams", tmp_path / "platform"
    shutil.copytree(REPO / "platform", platform, ignore=shutil.ignore_patterns(".terraform*"))
    shutil.copytree(REPO / "teams" / "_schema", root / "_schema", ignore=shutil.ignore_patterns(".terraform*"))
    for team in ("_template", "alpha", "beta"):
        shutil.copytree(REPO / "teams" / "_template", root / team)
    for file in (REPO / "teams").glob("*.tf"):
        shutil.copy(file, root)
    (root / "generated").mkdir()
    (root / "teams.tf").write_text(TEAMS)
    for name in ("portfolios", "applications"):
        (root / "generated" / f"{name}.json").write_text("{}")
    write(root, "alpha", {"key": "acme:billing", "name": "Billing", "tags": ["java"], "gate": "Strict", "profiles": {"java": "Team Java"}})
    write(root, "alpha", {"key": "web", "name": "Web"})
    (root / "beta" / "data" / "custom.tf").write_text('locals {\n  custom = {\n    api = { name = "API", visibility = "public" }\n  }\n}\n')
    (platform / "gate_exceptions.json").write_text("[]")
    (platform / "quality_gates.tf").write_text("locals {\n  quality_gates = { Strict = {} }\n}\n")
    (platform / "quality_profiles.tf").write_text('locals {\n  quality_profiles = { java = { "Team Java" = {} } }\n}\n')
    return root


def write(root: Path, team: str, project: dict[str, object], name: str = "") -> None:
    (root / team / "data" / "generated" / f"{name or str(project['key']).replace(':', '_')}.json").write_text(json.dumps(project))


def write_platform(folder: Path, file: str, data: dict[str, object]) -> None:
    """The locals of platform/<file>.tf, whether the repository holds them as JSON or in HCL. A JSON object is an HCL expression."""
    values = data if file == "settings" else {file: data}
    (folder / f"{file}.tf").write_text("".join(f"locals {{\n  {name} = {json.dumps(value)}\n}}\n" for name, value in values.items()))


def plan(root: Path, *options: str) -> subprocess.CompletedProcess[str]:
    subprocess.run(["tofu", f"-chdir={root}", "init", "-input=false"], check=True, capture_output=True)
    return subprocess.run(["tofu", f"-chdir={root}", "plan", "-no-color", "-input=false", "-out=plan.tfplan", *options], capture_output=True, text=True)


def outputs(root: Path) -> dict[str, object]:
    shown = subprocess.run(["tofu", f"-chdir={root}", "show", "-json", "plan.tfplan"], check=True, capture_output=True, text=True)
    return {name: change["after"] for name, change in json.loads(shown.stdout)["output_changes"].items()}


def message(result: subprocess.CompletedProcess[str]) -> str:
    return " ".join(result.stderr.split())


def test_projects_get_their_team_and_team_tag(projects: Path) -> None:
    result = plan(projects)
    assert result.returncode == 0, result.stderr
    out = outputs(projects)
    assert out["teams"] == ["alpha", "beta"]
    merged = out["projects"]
    assert isinstance(merged, dict) and sorted(merged) == ["acme:billing", "api", "web"]
    assert merged["acme:billing"] == {"alm": None, "gate": "Strict", "monorepo": False, "name": "Billing", "profiles": {"java": "Team Java"},
                                      "repo": None, "summary_comment_enabled": None, "tags": ["java", "team-alpha"], "team": "alpha", "visibility": "private",
                                      "access": {}, "webhooks": {}, "links": {}, "permissions": {}, "new_code_days": None}
    assert merged["api"]["team"] == "beta" and merged["api"]["tags"] == ["team-beta"] and merged["api"]["visibility"] == "public"
    assert out["portfolios"] == {}
    assert out["team_portfolios"] == {f"team-{team}": {"description": f"The projects with the tag team-{team}.", "name": f"Team {team}",
                                                  "selection_mode": "TAGS", "tags": [f"team-{team}"]} for team in ("alpha", "beta")}


def test_a_custom_entry_wins_over_a_generated_file(projects: Path) -> None:
    write(projects, "beta", {"key": "api", "name": "Generated"})
    result = plan(projects)
    assert result.returncode == 0, result.stderr
    merged = outputs(projects)["projects"]
    assert isinstance(merged, dict) and merged["api"]["name"] == "API"


def test_a_key_in_two_team_folders_is_refused(projects: Path) -> None:
    write(projects, "beta", {"key": "web", "name": "Web again"})
    result = plan(projects)
    assert result.returncode != 0 and "A project key belongs to one team folder: web (alpha, beta)." in message(result)


def test_a_key_in_two_files_of_one_team_is_refused(projects: Path) -> None:
    write(projects, "alpha", {"key": "web", "name": "Web again"}, name="web-2")
    result = plan(projects)
    assert result.returncode != 0 and "Duplicate object key" in message(result)


def test_an_unregistered_team_folder_is_refused(projects: Path) -> None:
    shutil.copytree(REPO / "teams" / "_template", projects / "gamma")
    result = plan(projects)
    assert result.returncode != 0 and "Not registered: gamma." in message(result)


def test_an_unknown_gate_and_profile_are_refused(projects: Path) -> None:
    write(projects, "alpha", {"key": "web", "name": "Web", "gate": "Strcit", "profiles": {"java": "Nope", "py": "Team"}})
    result = plan(projects)
    assert result.returncode != 0
    assert "a quality gate of platform/: web: Strcit." in message(result)
    assert "quality profiles of platform/: web: java/Nope; web: py/Team." in message(result)


def test_a_misspelled_attribute_is_refused(projects: Path) -> None:
    write(projects, "alpha", {"key": "web", "nmae": "Web", "name": "Web"})
    result = plan(projects)
    assert result.returncode != 0 and "Unknown project attributes: web: nmae." in message(result)


@pytest.mark.parametrize(("managed", "projects_of", "views", "team_portfolios"), [
    ("null", ["acme:billing", "api", "web"], ["all", "alpha", "elsewhere", "tagged"], ["team-alpha", "team-beta"]),
    ('["alpha", "beta"]', ["acme:billing", "api", "web"], ["all", "alpha", "elsewhere", "tagged"], ["team-alpha", "team-beta"]),
    ('["alpha"]', ["acme:billing", "web"], ["alpha", "elsewhere", "tagged"], ["team-alpha"]),
    ("[]", [], ["tagged"], []),
])
def test_an_environment_gets_its_managed_teams_and_nothing_that_lists_a_project_of_another(
        projects: Path, managed: str, projects_of: list[str], views: list[str], team_portfolios: list[str]) -> None:
    members = {"all": ["web", "api"], "alpha": ["web"], "elsewhere": ["web", "not-in-the-data"]}
    (projects / "generated/applications.json").write_text(json.dumps({key: {"name": key, "projects": keys} for key, keys in members.items()}))
    (projects / "generated/portfolios.json").write_text(json.dumps(
        {key: {"name": key, "applications": [key]} for key in ("all", "elsewhere")} | {"alpha": {"name": "alpha", "projects": ["web"], "applications": ["alpha"]}, "tagged": {"name": "tagged", "tags": ["x"]}}))
    result = plan(projects, f"-var=managed={managed}")
    assert result.returncode == 0, result.stderr
    out = {name: sorted(value) for name, value in outputs(projects).items() if isinstance(value, dict)}
    assert out["projects"] == projects_of and out["portfolios"] == views and out["applications"] == [key for key in views if key != "tagged"]
    assert out["team_portfolios"] == team_portfolios


def test_a_managed_team_without_a_folder_is_refused(projects: Path) -> None:
    assert "managed names teams of teams/teams.tf: gamma." in message(plan(projects, '-var=managed=["alpha", "gamma"]'))


@pytest.mark.parametrize(("file", "data", "error"), [
    ("quality_gates", {"Strict": {"condition": {}}}, "quality gate Strict: condition"),
    ("permission_templates", {"T": {"group": {}}}, "permission template T: group"),
    ("quality_profiles", {"java": {"Team Java": {"actvate": {}, "editors": {"user": []}, "activate": {"java:S1": {"severty": "MAJOR"}, "java:S2": None}}}},
     "editors of java/Team Java: user; quality profile java/Team Java: actvate; rule java:S1 of java/Team Java: severty"),
    ("settings", {"settings": {"sonar.a": {"vale": "1"}}, "secured_settings": [], "new_code_period": None}, "setting sonar.a: vale"),
    ("settings", {"settings": {}, "secured_settings": [], "new_code_period": {"type": "NUMBER_OF_DAYS", "vale": "30"}}, "new_code_period: vale"),
    ("applications", {"shop": {"name": "Shop", "project": []}}, "application shop: project"),
    ("portfolios", {"all": {"name": "All", "selction_mode": "NONE"}}, "portfolio all: selction_mode"),
])
def test_a_misspelled_attribute_outside_the_project_files_is_refused(projects: Path, file: str, data: dict[str, object], error: str) -> None:
    if file in ("applications", "portfolios"):
        (projects / "generated" / f"{file}.json").write_text(json.dumps(data))
    else:
        write_platform(projects.parent / "platform", file, data)
    assert f": {error}." in message(plan(projects))


def test_a_loader_that_was_changed_cannot_skip_the_schema(projects: Path) -> None:
    (projects / "beta/data/outputs.tf").write_text('output "projects" {\n  value = { api = { name = "API", nmae = "x" } }\n}\n')
    assert "Unknown project attributes: api: nmae." in message(plan(projects))


def test_a_parent_is_in_the_data_or_built_in(projects: Path) -> None:
    (projects.parent / "platform/quality_profiles.tf").write_text("""locals {
  quality_profiles = { java = {
    "Team Java" = { built_in_parent = "Sonar way", activate = null, editors = null }
    Child       = { parent = "Team Java", built_in_parent = null }
    Alone       = { parent = null }
    Misspelled  = { parent = "Taem Java" }
    Mixed-up    = { built_in_parent = "Team Java" }
  } }
}
""")
    assert "and built_in_parent one that is built in: java/Misspelled, java/Mixed-up." in message(plan(projects))


def test_a_gate_follows_the_gate_it_is_like(projects: Path) -> None:
    platform = projects.parent / "platform"
    standard = {"new_coverage": {"op": "LT", "threshold": "80"}, "new_violations": {"op": "GT", "threshold": "0"}}
    gates: dict[str, object] = {"Strict": {"is_default": True, "conditions": standard}, "Own": {"like": "Strict", "conditions": {"new_coverage": {"op": "LT", "threshold": "90"}}},
                                "No coverage": {"like": "Strict", "conditions": {"new_coverage": None}}, "Same": {"like": "Strict"}}
    write_platform(platform, "quality_gates", gates | {"Strict": {"is_default": True, "conditions": standard, "like": None}})
    (platform / "show.tf").write_text('output "show" {\n  value = local.gates\n}\n')
    assert plan(platform).returncode == 0
    found = outputs(platform)["show"]
    assert found == {"Strict": gates["Strict"], "Same": {"conditions": standard}, "No coverage": {"conditions": {"new_violations": standard["new_violations"]}},
                     "Own": {"conditions": standard | {"new_coverage": {"op": "LT", "threshold": "90"}}}}
    write_platform(platform, "quality_gates", gates | {"A": {"like": "Strct"}, "B": {"like": "Own"}})
    assert "that has all its conditions itself: A: Strct, B: Own." in message(plan(projects))


def test_a_project_gets_the_defaults_of_its_team_unless_it_says_otherwise(projects: Path) -> None:
    file = projects / "alpha/data/defaults.json"
    file.write_text('{"gate": "Strict", "visibility": "public", "tags": ["shared"]}')
    write(projects, "alpha", {"key": "usual", "name": "Usual", "gate": None, "visibility": None, "tags": None})
    result = plan(projects)
    assert result.returncode == 0, result.stderr
    found = outputs(projects)["projects"]
    assert isinstance(found, dict)
    assert {key: (found[key]["gate"], found[key]["visibility"], found[key]["tags"]) for key in ("web", "usual", "api")} == {
        "web": ("Strict", "public", ["shared", "team-alpha"]), "usual": (None, "private", ["team-alpha"]), "api": (None, "public", ["team-beta"])}
    file.write_text('{"gat": "Strict"}')
    assert "Unknown project attributes:" in message(plan(projects)) and "web: gat" in message(plan(projects))


def test_a_gate_exception_ends_after_its_last_day(projects: Path) -> None:
    platform = projects.parent / "platform"
    (platform / "quality_gates.tf").write_text("locals {\n  quality_gates = { Usual = { is_default = true }, Strict = {}, Weak = {} }\n}\n")
    today, yesterday = datetime.now(UTC).date(), datetime.now(UTC).date() - timedelta(days=1)
    file = platform / "gate_exceptions.json"
    file.write_text(json.dumps([{"project": key, "gate": "Weak", "until": str(day), "why": "test"} for key, day in (("web", today), ("api", yesterday), ("acme:billing", yesterday))]))
    result = plan(projects)
    assert result.returncode == 0, result.stderr
    found = outputs(projects)["projects"]
    assert isinstance(found, dict) and {key: found[key]["gate"] for key in found} == {"web": "Weak", "api": "Usual", "acme:billing": "Strict"}
    file.write_text(json.dumps([{"project": "wbe", "gate": "Weak", "until": str(today), "why": "test"}]))
    assert "platform/gate_exceptions.json names projects of the data: wbe." in message(plan(projects))
    file.write_text(json.dumps([{"project": "web", "gate": "Weak", "until": str(today)}]))
    assert 'attribute "why" is required' in message(plan(projects))
