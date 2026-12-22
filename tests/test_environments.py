"""Every environment has the same root module: only the backend, the defaults of the variables, the values in the
locals of main.tf and the adopt lists differ. With one environment the comparisons pass trivially."""

import re
from pathlib import Path

import pytest

REPO = Path(__file__).parents[1]
SAME = ("imports.tf", "providers.tf", "terraform.tf", ".terraform.lock.hcl")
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
