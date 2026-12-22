"""The scripts around tofu, with stub programs on PATH: no plan, no container and no SonarQube."""

import json
import os
import re
import subprocess
import tomllib
from pathlib import Path

import pytest

REPO = Path(__file__).parents[1]


def run(script: str, *args: str, path: Path | None = None, **env: str) -> subprocess.CompletedProcess[str]:
    clean = {name: value for name, value in os.environ.items() if name not in ("MISE_ENV", "CONTAINER_ENGINE")}
    return subprocess.run([REPO / "scripts" / script, *args], capture_output=True, text=True,
                          env=clean | {"PATH": f"{path or ''}:{os.environ['PATH']}"} | env)


def stub(folder: Path, program: str, body: str) -> Path:
    (folder / program).write_text(f"#!/bin/sh\n{body}\n")
    (folder / program).chmod(0o755)
    return folder


def summary(tmp_path: Path, *changes: tuple[str, list[str], bool]) -> str:
    """scripts/summary of a plan with these changes: address, actions, imported."""
    plan = {"resource_changes": [{"address": address, "type": address.split(".")[-2],
                                  "change": {"actions": actions, "after": {"token": "s3cret"}} | ({"importing": {"id": "x"}} if imported else {})}
                                 for address, actions, imported in changes]}
    (tmp_path / "plan.json").write_text(json.dumps(plan))
    result = run("summary", "test", path=stub(tmp_path, "tofu", f"cat '{tmp_path}/plan.json'"))
    assert result.returncode == 0, result.stderr
    return result.stdout


def test_the_summary_counts_per_type_and_lists_every_address(tmp_path: Path) -> None:
    text = summary(tmp_path, ("module.a.project.new", ["create"], False), ("module.a.project.same", ["no-op"], False), ("module.b.project.adopted", ["update"], True),
                   ("gate.old", ["delete"], False), ("gate.swapped", ["delete", "create"], False), ("gate.left", ["forget"], False))
    assert "| Resource type | destroy | replace | forget | update | create | import |" in text
    assert "| `gate` | 1 | 1 | 1 | 0 | 0 | 0 |\n| `project` | 0 | 0 | 0 | 1 | 1 | 1 |\n| **Total** | 1 | 1 | 1 | 1 | 1 | 1 |" in text
    assert re.findall(r"<summary>(.+?)</summary>\n\n```text\n(.+?)\n```", text) == [
        ("destroy: 1", "gate.old"), ("replace: 1", "gate.swapped"), ("forget: 1", "gate.left"),
        ("update: 1", "module.b.project.adopted"), ("create: 1", "module.a.project.new"), ("import: 1", "module.b.project.adopted")]
    assert "same" not in text and "s3cret" not in text


def test_the_summary_of_a_plan_without_changes(tmp_path: Path) -> None:
    assert summary(tmp_path, ("gate.same", ["no-op"], False)) == "## Plan of test\n\nNo resource changes.\n"


def test_a_failed_plan_has_no_summary(tmp_path: Path) -> None:
    """tofu saves the part it planned before the error."""
    result = run("summary", "test", path=stub(tmp_path, "tofu", """echo '{"errored": true, "resource_changes": []}'"""))
    assert result.returncode != 0 and "the plan failed" in result.stderr and result.stdout == ""


def test_a_huge_summary_fits_the_limit_of_github_and_says_what_it_leaves_out(tmp_path: Path) -> None:
    text = summary(tmp_path, *((f'module.project["{i:0100}"].project.this', ["create"], False) for i in range(12000)), ("gate.old", ["delete"], False))
    assert len(text.encode()) < 2**20
    left_out = re.search(r"\.\.\. and (\d+) more", text)
    assert left_out and text.count("module.project[") + int(left_out[1]) == 12000
    assert "\ngate.old\n" in text, "what is destroyed comes first"


@pytest.mark.parametrize("script", ["plan", "apply", "summary"])
@pytest.mark.parametrize(("args", "env", "error"), [
    ([], {}, "usage: "), (["nowhere"], {}, "usage: "), (["test"], {"MISE_ENV": "prod"}, "MISE_ENV=prod"),
])
def test_a_wrong_environment_is_refused_before_tofu_runs(script: str, args: list[str], env: dict[str, str], error: str, tmp_path: Path) -> None:
    result = run(script, *args, path=stub(tmp_path, "tofu", "echo tofu ran"), **env)
    assert (result.returncode, result.stdout) == (2, "") and error in result.stderr


def test_the_container_gets_secrets_by_name_only(tmp_path: Path) -> None:
    result = run("container", "scripts/plan", "test", path=stub(tmp_path, "docker", 'echo "$@"'), SONAR_TOKEN="s3cret", TF_VAR_github_secrets="s3cret", OTHER="x")
    assert result.returncode == 0, result.stderr
    assert "--env=SONAR_TOKEN" in result.stdout and "--env=TF_VAR_github_secrets" in result.stdout
    assert result.stdout.endswith(" localhost/sonarqube-iac scripts/plan test\n")
    assert "s3cret" not in result.stdout and "OTHER" not in result.stdout


def test_the_image_has_the_tool_versions_of_mise_toml() -> None:
    """Python is not in the image: uv installs it from .python-version."""
    image = dict(re.findall(r"^COPY --from=\S+/([\w-]+):v?([\d.]+)", (REPO / "Dockerfile").read_text(), re.M))
    mise = tomllib.loads((REPO / "mise.toml").read_text())["tools"]
    assert image == {tool: version for tool, version in mise.items() if tool != "python"}
