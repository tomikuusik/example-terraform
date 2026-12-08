"""One version per tool: mise.toml (work on a machine) and the Dockerfile (CI) must agree, and so must every
place that names the provider. Runs in the image, without mise."""

import re
import tomllib
from pathlib import Path

import pytest

from sonar_iac.folders import PROVIDER

REPO = Path(__file__).parents[1]
# mise.toml [tools] name => the Dockerfile's ARG
SHARED = {"opentofu": "TOFU_VERSION", "sops": "SOPS_VERSION", "age": "AGE_VERSION", "jq": "JQ_VERSION", "uv": "UV_VERSION", "python": "PYTHON_VERSION",
          "shellcheck": "SHELLCHECK_VERSION", "actionlint": "ACTIONLINT_VERSION", "hadolint": "HADOLINT_VERSION"}
MISE_ONLY = {"pre-commit"}  # for `pre-commit install` on a machine: CI runs bin/check


def differences(mise: str, dockerfile: str) -> list[str]:
    """One line per tool whose version differs, or that one file lacks: the tool and both values."""
    tools = tomllib.loads(mise)["tools"]
    args = dict(re.findall(r"^ARG ([A-Z_]+_VERSION)=(\S+)$", dockerfile, re.M))
    out = [f"{tool}: mise.toml has {tools.get(tool, 'no version')}, the Dockerfile has {arg}={args.get(arg, 'no value')}"
           for tool, arg in SHARED.items() if tools.get(tool) != args.get(arg)]
    out += [f"{tool}: in mise.toml, not in the Dockerfile - add its ARG and SHARED entry, or list it in MISE_ONLY" for tool in tools if tool not in SHARED and tool not in MISE_ONLY]
    out += [f"{arg}: in the Dockerfile, not in mise.toml" for arg in args if arg not in SHARED.values()]
    return out


def test_mise_and_the_dockerfile_pin_the_same_versions() -> None:
    assert differences((REPO / "mise.toml").read_text(), (REPO / "Dockerfile").read_text()) == []


def test_a_difference_names_the_tool_and_both_values() -> None:
    mise, dockerfile = (REPO / "mise.toml").read_text(), (REPO / "Dockerfile").read_text()
    tofu = re.search(r'^opentofu = "(.+)"$', mise, re.M)
    assert tofu, "mise.toml pins opentofu"
    assert differences(mise.replace(f'opentofu = "{tofu[1]}"', 'opentofu = "9.9.9"'), dockerfile) == [
        f"opentofu: mise.toml has 9.9.9, the Dockerfile has TOFU_VERSION={tofu[1]}"]
    assert differences(mise, dockerfile.replace(f"ARG TOFU_VERSION={tofu[1]}", "ARG TOFU_VERSION=0.0.1")) == [
        f"opentofu: mise.toml has {tofu[1]}, the Dockerfile has TOFU_VERSION=0.0.1"]
    assert differences(mise.replace("[tools]\n", '[tools]\nnode = "22"\n'), dockerfile) == ["node: in mise.toml, not in the Dockerfile - add its ARG and SHARED entry, or list it in MISE_ONLY"]
    assert differences(mise, dockerfile + "ARG NEW_VERSION=1\n") == ["NEW_VERSION: in the Dockerfile, not in mise.toml"]
    assert differences(mise.replace('sops = ', '# sops = '), dockerfile)[0].startswith("sops: mise.toml has no version, the Dockerfile has SOPS_VERSION=")


@pytest.mark.parametrize("path", sorted(str(p.relative_to(REPO)) for d in ("modules", "environments") for p in (REPO / d).glob("*/terraform.tf")))
def test_every_root_and_module_pins_the_provider_the_generated_files_pin(path: str) -> None:
    want = re.search(r'version = "([^"]+)"', PROVIDER)
    got = re.search(r'sonarqube = \{[^}]*version\s*=\s*"([^"]+)"', (REPO / path).read_text())
    assert want and got and got[1] == want[1], f"{path} has {got and got[1]}, sonar-iac folders writes {want and want[1]} (src/sonar_iac/folders.py PROVIDER)"
