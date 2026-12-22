"""The scripts around tofu and the container, in a copy with stub programs on PATH: no plan, no container and no SonarQube."""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).parents[1]


@pytest.fixture
def root(tmp_path: Path) -> Path:
    """A repository with the scripts and an environment test."""
    for folder in ("scripts", ".github/scripts"):
        shutil.copytree(REPO / folder, tmp_path / folder)
    for folder in ("environments/test", "bin"):
        (tmp_path / folder).mkdir(parents=True)
    (tmp_path / "environments/test/main.tf").touch()
    return tmp_path


def stub(root: Path, program: str, body: str) -> None:
    (root / "bin" / program).write_text(f"#!/bin/sh\n{body}\n")
    (root / "bin" / program).chmod(0o755)


def run(root: Path, script: str, *args: str, **env: str) -> subprocess.CompletedProcess[str]:
    """Runs a script with these variables only."""
    return subprocess.run([root / script, *args], capture_output=True, text=True, env={"PATH": f"{root}/bin:{os.environ['PATH']}"} | env)


def summary(root: Path, *changes: tuple[str, list[str], bool]) -> str:
    """The summary of a plan with these changes: address, actions, imported."""
    plan = {"resource_changes": [{"address": address, "type": address.split(".")[-2],
                                  "change": {"actions": actions, "after": {"token": "s3cret"}} | ({"importing": {"id": "x"}} if imported else {})}
                                 for address, actions, imported in changes]}
    (root / "plan.json").write_text(json.dumps(plan))
    stub(root, "tofu", f"cat '{root}/plan.json'")
    result = run(root, ".github/scripts/summary", "test")
    assert result.returncode == 0, result.stderr
    return result.stdout


def test_the_summary_counts_per_type_and_lists_every_address(root: Path) -> None:
    text = summary(root, ("module.a.project.new", ["create"], False), ("module.a.project.same", ["no-op"], False), ("module.b.project.adopted", ["update"], True),
                   ("gate.old", ["delete"], False), ("gate.swapped", ["delete", "create"], False), ("gate.left", ["forget"], False), ("binding.other", ["forget", "create"], False))
    assert "| Resource type | destroy | replace | forget | update | create | import |" in text
    assert "| `binding` | 0 | 0 | 1 | 0 | 1 | 0 |\n| `gate` | 1 | 1 | 1 | 0 | 0 | 0 |\n| `project` | 0 | 0 | 0 | 1 | 1 | 1 |\n| **Total** | 1 | 1 | 2 | 1 | 2 | 1 |" in text
    assert re.findall(r"<summary>(.+?)</summary>\n\n```text\n(.+?)\n```", text, re.S) == [
        ("destroy: 1", "gate.old"), ("replace: 1", "gate.swapped"), ("forget: 2", "gate.left\nbinding.other"),
        ("update: 1", "module.b.project.adopted"), ("create: 2", "module.a.project.new\nbinding.other"), ("import: 1", "module.b.project.adopted")]
    assert "same" not in text and "s3cret" not in text


def test_the_summary_of_a_plan_without_changes(root: Path) -> None:
    assert summary(root, ("gate.same", ["no-op"], False)) == "## Plan of test\n\nNo resource changes.\n"


def test_a_failed_plan_has_no_summary(root: Path) -> None:
    """tofu saves the part it planned before the error."""
    stub(root, "tofu", """echo '{"errored": true, "resource_changes": []}'""")
    result = run(root, ".github/scripts/summary", "test")
    assert result.returncode != 0 and "the plan failed" in result.stderr and result.stdout == ""


def test_a_huge_summary_fits_the_limit_of_github_and_says_what_it_leaves_out(root: Path) -> None:
    text = summary(root, *((f'module.project["{i:0100}"].project.this', ["create"], False) for i in range(12000)), ("gate.old", ["delete"], False))
    assert len(text.encode()) < 2**20
    left_out = re.search(r"\.\.\. and (\d+) more", text)
    assert left_out and text.count("module.project[") + int(left_out[1]) == 12000
    assert "\ngate.old\n" in text, "what is destroyed comes first"


@pytest.mark.parametrize("script", ["scripts/plan", "scripts/apply"])
@pytest.mark.parametrize(("args", "env", "error"), [
    ([], {}, "usage: "), (["nowhere"], {}, "'nowhere' is not a folder"), (["test"], {"MISE_ENV": "prod"}, "MISE_ENV=prod"), (["test"], {}, "SONAR_TOKEN is not set"),
])
def test_plan_and_apply_refuse_before_tofu_runs(root: Path, script: str, args: list[str], env: dict[str, str], error: str) -> None:
    stub(root, "tofu", "echo tofu ran")
    result = run(root, script, *args, **env)
    assert (result.returncode, result.stdout) == (2, "") and error in result.stderr


def test_plan_and_apply_pass_options_to_tofu(root: Path) -> None:
    stub(root, "tofu", 'case "$*" in *show*) echo "{}";; *) echo "$@";; esac')
    assert "no saved plan" in run(root, "scripts/apply", "test", SONAR_TOKEN="x").stderr
    assert run(root, "scripts/plan", "test", "-lock=false", "-target=a b", SONAR_TOKEN="x").stdout.endswith("-out=plan.tfplan -lock=false -target=a b\n")
    (root / "environments/test/plan.tfplan").touch()
    assert run(root, "scripts/apply", "test", "-lock=false", SONAR_TOKEN="x").stdout.endswith("-lock=false plan.tfplan\n")


@pytest.mark.parametrize(("kind", "actions", "applied"), [
    ("sonarqube_project", ["delete"], False), ("sonarqube_project", ["delete", "create"], False), ("sonarqube_project", ["create", "delete"], False),
    ("sonarqube_project", ["forget"], True), ("sonarqube_project", ["update"], True), ("sonarqube_webhook", ["delete"], True),
])
def test_apply_never_deletes_a_project(root: Path, kind: str, actions: list[str], applied: bool) -> None:
    (root / "environments/test/plan.tfplan").touch()
    (root / "plan.json").write_text(json.dumps({"resource_changes": [{"type": kind, "address": "module.x.this", "change": {"actions": actions}}]}))
    stub(root, "tofu", f"case \"$*\" in *show*) cat '{root}/plan.json';; *) echo applied;; esac")
    result = run(root, "scripts/apply", "test", SONAR_TOKEN="x")
    assert (result.stdout == "applied\n") is applied and ("nothing is applied: module.x.this" in result.stderr) is not applied


@pytest.mark.parametrize("env", [{"SONAR_TOKEN": "x"}, {}])
def test_a_plan_that_stops_early_leaves_no_older_plan(root: Path, env: dict[str, str]) -> None:
    (root / "environments/test/plan.tfplan").touch()
    stub(root, "tofu", "exit 1")
    assert run(root, "scripts/plan", "test", **env).returncode != 0
    assert not (root / "environments/test/plan.tfplan").exists()


@pytest.mark.parametrize(("script", "program", "folder", "variable"), [
    ("scripts/docker-run", "docker", "", "SONAR_TOKEN"), (".github/scripts/podman-run", "podman", "/temp/repo", "SONAR_*"),
])
def test_a_container_gets_the_secrets_by_name_only(root: Path, script: str, program: str, folder: str, variable: str) -> None:
    stub(root, program, 'for a; do case $a in /dev/fd/*) cat "$a";; *) echo "$a";; esac; done')
    result = run(root, script, "scripts/plan", "test", SONAR_TOKEN="s3cret", RUNNER_TEMP=f"{root}/temp")
    lines = result.stdout.splitlines()
    assert result.returncode == 0 and lines[-2:] == ["scripts/plan", "test"], result.stderr
    assert variable in lines and f"{root}{folder}:/repo" in lines and "s3cret" not in result.stdout
