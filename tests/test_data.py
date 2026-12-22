"""data/projects on a temporary copy with two team folders: what the aggregator outputs and what it refuses.
No provider and no SonarQube: `tofu plan` of a data-only module evaluates values."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).parents[1]
TEAMS = 'module "alpha" {\n  source = "./alpha"\n}\n\nmodule "beta" {\n  source = "./beta"\n}\n\nlocals {\n  teams = {\n    alpha = module.alpha.projects\n    beta  = module.beta.projects\n  }\n}\n'


@pytest.fixture
def projects(tmp_path: Path) -> Path:
    """data/ with the teams alpha (two project files) and beta (one custom entry), one gate and one profile."""
    shutil.copytree(REPO / "data", tmp_path / "data", ignore=team_folders_and_caches)
    root = tmp_path / "data" / "projects"
    for team in ("alpha", "beta"):
        shutil.copytree(root / "_template", root / team)
    (root / "teams.tf").write_text(TEAMS)
    for name in ("portfolios", "applications"):
        (root / "generated" / f"{name}.json").write_text("{}")
    write(root / "alpha", {"key": "acme:billing", "name": "Billing", "tags": ["java"], "gate": "Strict", "profiles": {"java": "Team Java"}})
    write(root / "alpha", {"key": "web", "name": "Web"})
    (root / "beta" / "custom.tf").write_text('locals {\n  custom = {\n    api = { name = "API", visibility = "public" }\n  }\n}\n')
    platform = tmp_path / "data" / "platform"
    (platform / "quality_gates.tf").write_text("locals {\n  quality_gates = { Strict = {} }\n}\n")
    (platform / "quality_profiles.tf").write_text('locals {\n  quality_profiles = { java = { "Team Java" = {} } }\n}\n')
    return root


def team_folders_and_caches(folder: str, names: list[str]) -> set[str]:
    """What the copy leaves out: OpenTofu's caches, and the team folders and generated data of a bootstrapped repository."""
    skipped = {name for name in names if name.startswith(".terraform")}
    if Path(folder) == REPO / "data" / "projects":
        skipped |= {name for name in names if (REPO / "data" / "projects" / name / "outputs.tf").is_file() and name != "_template"}
    return skipped


def write(team: Path, project: dict[str, object], name: str = "") -> None:
    (team / "generated" / f"{name or str(project['key']).replace(':', '_')}.json").write_text(json.dumps(project))


def plan(root: Path) -> subprocess.CompletedProcess[str]:
    subprocess.run(["tofu", f"-chdir={root}", "init", "-input=false"], check=True, capture_output=True)
    return subprocess.run(["tofu", f"-chdir={root}", "plan", "-no-color", "-input=false", "-out=plan.tfplan"], capture_output=True, text=True)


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
                                      "repo": None, "summary_comment_enabled": None, "tags": ["java", "team-alpha"], "team": "alpha", "visibility": "private"}
    assert merged["api"]["team"] == "beta" and merged["api"]["tags"] == ["team-beta"] and merged["api"]["visibility"] == "public"
    assert out["portfolios"] == {}
    assert out["team_portfolios"] == {f"team-{team}": {"description": f"The projects with the tag team-{team}.", "name": f"Team {team}",
                                                  "selection_mode": "TAGS", "tags": [f"team-{team}"]} for team in ("alpha", "beta")}


def test_a_custom_entry_wins_over_a_generated_file(projects: Path) -> None:
    write(projects / "beta", {"key": "api", "name": "Generated"})
    result = plan(projects)
    assert result.returncode == 0, result.stderr
    merged = outputs(projects)["projects"]
    assert isinstance(merged, dict) and merged["api"]["name"] == "API"


def test_a_project_can_be_a_module_inside_its_team_folder(projects: Path) -> None:
    module = projects / "beta" / "checkout"
    module.mkdir()
    (module / "outputs.tf").write_text('output "projects" {\n  value = { checkout = { name = "Checkout", gate = "Strict" } }\n}\n')
    (projects / "beta" / "custom.tf").write_text(
        'module "checkout" {\n  source = "./checkout"\n}\n\nlocals {\n  custom = merge(module.checkout.projects, { api = { name = "API" } })\n}\n')
    result = plan(projects)
    assert result.returncode == 0, result.stderr
    out = outputs(projects)
    merged = out["projects"]
    assert out["teams"] == ["alpha", "beta"]
    assert isinstance(merged, dict) and merged["checkout"]["tags"] == ["team-beta"] and merged["checkout"]["gate"] == "Strict" and "api" in merged


def test_a_key_in_two_team_folders_is_refused(projects: Path) -> None:
    write(projects / "beta", {"key": "web", "name": "Web again"})
    result = plan(projects)
    assert result.returncode != 0 and "A project key belongs to one team folder: web (alpha, beta)." in message(result)


def test_a_key_in_two_files_of_one_team_is_refused(projects: Path) -> None:
    write(projects / "alpha", {"key": "web", "name": "Web again"}, name="web-2")
    result = plan(projects)
    assert result.returncode != 0 and "Duplicate object key" in message(result)


def test_an_unregistered_team_folder_is_refused(projects: Path) -> None:
    shutil.copytree(projects / "_template", projects / "gamma")
    result = plan(projects)
    assert result.returncode != 0 and "Not registered: gamma." in message(result)


def test_an_unknown_gate_and_profile_are_refused(projects: Path) -> None:
    write(projects / "alpha", {"key": "web", "name": "Web", "gate": "Strcit", "profiles": {"java": "Nope", "py": "Team"}})
    result = plan(projects)
    assert result.returncode != 0
    assert "a quality gate of data/platform: web: Strcit." in message(result)
    assert "quality profiles of data/platform: web: java/Nope; web: py/Team." in message(result)


def test_a_misspelled_attribute_is_refused(projects: Path) -> None:
    write(projects / "alpha", {"key": "web", "nmae": "Web", "name": "Web"})
    result = plan(projects)
    assert result.returncode != 0 and "Unknown project attributes: web: nmae." in message(result)
