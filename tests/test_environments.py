"""Every environment has the same root module: only the backend, the defaults of the variables, the values in
main.tf (managed and the locals), the project folders in teams.tf and the adopt lists differ. With one environment the comparisons pass trivially."""

import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).parents[1]
SAME = ("imports.tf", "outputs.tf", "providers.tf", "terraform.tf", ".terraform.lock.hcl")
ENVIRONMENTS = sorted(d.name for d in (REPO / "environments").iterdir() if (d / "main.tf").is_file())


@pytest.mark.parametrize("name", SAME)
def test_the_root_module_of_every_environment_shares_these_files(name: str) -> None:
    texts = {env: (REPO / "environments" / env / name).read_text() for env in ENVIRONMENTS}
    assert len(set(texts.values())) == 1, f"environments/*/{name} differs between {', '.join(texts)}"


def sonar_host(env: str) -> str:
    """The default of the variable sonar_host of a root module."""
    text = (REPO / "environments" / env / "variables.tf").read_text()
    found = re.search(r'variable "sonar_host" \{.*?default\s*=\s*"([^"]+)"', text, re.S)
    assert found, f"environments/{env}/variables.tf: sonar_host has no default"
    return found[1]


def test_every_environment_has_its_own_instance_and_its_own_state() -> None:
    hosts = {env: sonar_host(env) for env in ENVIRONMENTS}
    assert len(set(hosts.values())) == len(ENVIRONMENTS), f"two environments name the same instance: {hosts}"
    backends = [(REPO / "environments" / env / "backend.tf").read_text() for env in ENVIRONMENTS]
    assert len(set(backends)) == len(backends), "two environments share a backend.tf, so they would share a state"


def test_an_environment_is_one_root_module() -> None:
    assert ENVIRONMENTS, "no environment has a main.tf"
    nested = [str(path.relative_to(REPO)) for env in ENVIRONMENTS for path in (REPO / "environments" / env).glob("*/main.tf")]
    assert not nested, f"an environment is one root module with one state; found more: {nested}"


@pytest.mark.parametrize("env", ENVIRONMENTS)
def test_every_project_folder_that_is_called_gives_its_key_to_team_projects(env: str) -> None:
    """Without its key in team_projects, a project folder escapes the duplicate check of outputs.tf."""
    texts = [path.read_text() for path in (REPO / "environments" / env).glob("*.tf")]
    called = {name for text in texts for name in re.findall(r'^module "([^"]+)" \{\n  source\s*= "../../teams/', text, re.M)}
    found = re.search(r"team_projects = \[(.*?)\]", (REPO / "environments" / env / "teams.tf").read_text(), re.S)
    assert found and set(re.findall(r"module\.([\w-]+)\.key", found[1])) == called


@pytest.mark.parametrize(("team_projects", "error"), [
    ('["shop"]', None),
    ('["shop", "web"]', "or has a folder teams/<team>/<project>, not both: web."),
    ('["shop", "shop"]', "Two project folders have the same key: shop, shop."),
])
def test_a_project_key_has_one_home(tmp_path: Path, team_projects: str, error: str | None) -> None:
    """outputs.tf of the root module alone, with the two locals it reads: no provider needed."""
    shutil.copy(REPO / "environments" / ENVIRONMENTS[0] / "outputs.tf", tmp_path)
    (tmp_path / "locals.tf").write_text(f"locals {{\n  projects = {{ web = {{}} }}\n  team_projects = {team_projects}\n}}\n")
    subprocess.run(["tofu", f"-chdir={tmp_path}", "init", "-input=false"], check=True, capture_output=True)
    result = subprocess.run(["tofu", f"-chdir={tmp_path}", "plan", "-no-color", "-input=false"], capture_output=True, text=True)
    message = " ".join(result.stderr.replace("│", " ").split())
    assert (result.returncode == 0) if error is None else (result.returncode != 0 and error in message), message
