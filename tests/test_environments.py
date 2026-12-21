"""Every environment has the same root modules: only the backend, the defaults of the variables, the values in the
locals of main.tf and the adopt lists differ. With one environment the test passes trivially."""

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


def test_every_environment_has_both_stacks() -> None:
    assert ENVIRONMENTS and all((REPO / "environments" / env / "projects" / "main.tf").is_file() for env in ENVIRONMENTS)
