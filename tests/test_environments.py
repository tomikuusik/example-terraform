"""Every environment has the same root modules: only the backend, the defaults of the variables, the values in the
locals of main.tf and the adopt lists differ. With one environment the test passes trivially."""

import re
from pathlib import Path

import pytest

REPO = Path(__file__).parents[1]
SAME = ("imports.tf", "providers.tf", "terraform.tf", ".terraform.lock.hcl")
ENVIRONMENTS = sorted(d.name for d in (REPO / "environments").iterdir() if (d / "platform" / "main.tf").is_file())


@pytest.mark.parametrize("stack", ["platform", "projects"])
@pytest.mark.parametrize("name", SAME)
def test_the_root_modules_of_every_environment_share_these_files(stack: str, name: str) -> None:
    texts = {env: (REPO / "environments" / env / stack / name).read_text() for env in ENVIRONMENTS}
    assert len(set(texts.values())) == 1, f"environments/*/{stack}/{name} differs between {', '.join(texts)}"


def sonar_host(env: str, stack: str) -> str:
    """The default of the variable sonar_host of a root module."""
    text = (REPO / "environments" / env / stack / "variables.tf").read_text()
    found = re.search(r'variable "sonar_host" \{.*?default\s*=\s*"([^"]+)"', text, re.S)
    assert found, f"environments/{env}/{stack}/variables.tf: sonar_host has no default"
    return found[1]


def test_every_environment_has_its_own_instance_and_its_own_states() -> None:
    hosts = {env: {sonar_host(env, stack) for stack in ("platform", "projects")} for env in ENVIRONMENTS}
    assert all(len(found) == 1 for found in hosts.values()), f"the two stacks of an environment name one instance: {hosts}"
    assert len({next(iter(found)) for found in hosts.values()}) == len(ENVIRONMENTS), f"two environments name the same instance: {hosts}"
    backends = [(REPO / "environments" / env / stack / "backend.tf").read_text() for env in ENVIRONMENTS for stack in ("platform", "projects")]
    assert len(set(backends)) == len(backends), "two root modules share a backend.tf, so they would share a state"


def test_every_environment_has_both_stacks() -> None:
    assert ENVIRONMENTS and all((REPO / "environments" / env / "projects" / "main.tf").is_file() for env in ENVIRONMENTS)
