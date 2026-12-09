import json
import subprocess
from pathlib import Path
from typing import Any

import yaml

WORKFLOWS = Path(__file__).parents[1] / ".github" / "workflows"
BIN = Path(__file__).parents[1] / "bin"


def load(name: str) -> dict[Any, Any]:
    return yaml.safe_load((WORKFLOWS / name).read_text())


def needs(job: dict[Any, Any]) -> list[str]:
    n = job.get("needs", [])
    return [n] if isinstance(n, str) else n


def test_checks_is_callable_only_and_gates_every_environment() -> None:
    assert list(load("checks.yml")[True]) == ["workflow_call"]
    jobs = load("ci.yml")["jobs"]
    assert jobs["checks"]["uses"] == "./.github/workflows/checks.yml"
    assert all("checks" in needs(jobs[j]) for j in ("test", "main"))


def test_main_waits_for_test() -> None:
    assert "test" in needs(load("ci.yml")["jobs"]["main"])


def test_only_apply_holds_the_environment_group_and_never_cancels() -> None:
    jobs = load("environment.yml")["jobs"]
    assert jobs["apply"]["concurrency"] == {"group": "apply-${{ inputs.environment }}", "cancel-in-progress": False}
    plan = jobs["plan"]["concurrency"]
    assert plan["cancel-in-progress"] is True and "github.ref" in plan["group"] and "apply-" not in plan["group"]
    assert "concurrency" not in load("ci.yml")["jobs"]["test"] and "concurrency" not in load("ci.yml")["jobs"]["main"]


def test_sealed_plan_outlives_the_approval_wait() -> None:
    upload = [s for s in load("environment.yml")["jobs"]["plan"]["steps"] if "upload-artifact" in s.get("uses", "")]
    assert upload[0]["with"]["retention-days"] >= 30


def test_ci_has_one_job_per_environment_and_an_input_option_for_each() -> None:
    ci = load("ci.yml")
    listed = subprocess.run([str(BIN / "environments")], capture_output=True, text=True, check=True).stdout
    envs = set(json.loads(listed.removeprefix("list=")))
    jobs = {j["with"]["environment"] for j in ci["jobs"].values() if j.get("uses") == "./.github/workflows/environment.yml"}
    assert jobs == envs
    inp = ci[True]["workflow_dispatch"]["inputs"]["environment"]
    assert inp["type"] == "choice" and set(inp["options"]) == envs | {"all"}


def test_every_runner_job_is_pinned_and_has_a_timeout() -> None:
    for f in sorted(WORKFLOWS.glob("*.yml")):
        for name, job in yaml.safe_load(f.read_text())["jobs"].items():
            if "runs-on" in job:
                assert job["runs-on"] == "ubuntu-24.04" and job.get("timeout-minutes"), f"{f.name}: {name}"
