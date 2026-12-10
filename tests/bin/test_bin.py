import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[2]
BIN = ROOT / "bin"
TOOLS = ROOT / "tools/bin"
USAGE = TOOLS / "sonar-usage"
FAKE_CURL = """#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
data = dict(a.split("=", 1) for a in args if "=" in a and not a.startswith("http"))
keys = [f"k{i}" for i in range(int(os.environ["FAKE_TOTAL"]))]
if any(a.endswith("/api/projects/search") for a in args):
    if data["p"] == os.environ.get("FAKE_FAIL"):
        sys.exit(22)
    page = keys[(int(data["p"]) - 1) * 500:int(data["p"]) * 500]
    print(json.dumps({"components": [{"key": k, "name": k.upper()} for k in page]}))
else:
    print(json.dumps({"measures": [{"component": k, "value": "10"} for k in data["projectKeys"].split(",")]}))
"""


def run(*args: str, stdin: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.run([str(BIN / args[0]), *args[1:]], input=stdin, capture_output=True, text=True)


def project(address: str, actions: list[str], type_: str = "sonarqube_project") -> dict[str, object]:
    return {**change(address, actions), "type": type_}


def change(address: str, actions: list[str], importing: bool = False, previous: str | None = None) -> dict[str, object]:
    return {
        "address": address,
        "type": address.split(".")[0],
        "previous_address": previous,
        "change": {"actions": actions, "importing": {"id": address} if importing else None},
    }


def fake_repo(tmp: Path, backend: str = "art.example-x.com") -> Path:
    """A repository with the tofu-* scripts and one environment `prod`, whose remote backend is on `backend`."""
    root = tmp / "repo"
    (root / "bin").mkdir(parents=True)
    for f in ("tofu-functions.sh", "tofu-init", "tofu-check", "tofu-plan", "tofu-drift", "tofu-apply"):
        shutil.copy2(BIN / f, root / "bin" / f)
    (root / "environments/prod").mkdir(parents=True)
    (root / "environments/prod/terraform.tf").write_text(f'terraform {{\n  backend "remote" {{\n    hostname = "{backend}"\n  }}\n}}\n')
    return root



def real_bin(tool: str) -> str:
    """The folder of the tool's binary. On a machine `mise which` finds it behind the shim, which needs the real
    HOME that the tests replace; in the image there is no mise and the binary is on PATH. Skips the test when the
    tool cannot be found."""
    found = None
    if shutil.which("mise"):
        found = subprocess.run(["mise", "which", tool], capture_output=True, text=True).stdout.strip() or None
    found = found or shutil.which(tool)
    if not found:
        pytest.skip(f"{tool} is not installed (no mise, or an untrusted mise.toml, and not on PATH)")
    return str(Path(found).parent)


def real_bins() -> str:
    return ":".join(real_bin(t) for t in ("jq", "sops"))


def sourced(root: Path, call: str, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    """Run one tofu-functions.sh call on environments/prod with exactly the variables in env (plus PATH)."""
    script = f'source "{root}/bin/tofu-functions.sh" && {call} "{root}/environments/prod"'
    return subprocess.run(["bash", "-c", script], capture_output=True, text=True, env={"PATH": f"{real_bins()}:{os.environ['PATH']}"} | env)


def usage(tmp: Path, total: int, fail: str = "") -> subprocess.CompletedProcess[str]:
    curl = tmp / "curl"
    curl.write_text(FAKE_CURL)
    curl.chmod(0o755)
    env = os.environ | {"PATH": f"{tmp}:{os.environ['PATH']}", "SONAR_HOST": "https://sq/", "SONAR_TOKEN": "t",
                        "FAKE_TOTAL": str(total), "FAKE_FAIL": fail}
    return subprocess.run([str(USAGE)], capture_output=True, text=True, env=env)


def test_sonar_usage(tmp_path: Path) -> None:
    r = usage(tmp_path, 1001)
    assert r.returncode == 0, r.stderr
    projects = json.loads(r.stdout)
    assert len(projects) == 1001 and projects[1000] == {"key": "k1000", "name": "K1000", "ncloc": "10"}, projects[1000]
    assert json.loads(usage(tmp_path, 0).stdout) == []
    assert usage(tmp_path, 1001, fail="2").returncode != 0, "a failed page fails the script, never a partial list"


@pytest.mark.parametrize("script", ["tofu-init", "tofu-check", "tofu-plan", "tofu-drift", "tofu-apply", "tofu-state"])
def test_tofu_scripts_take_one_environment(script: str) -> None:
    for args in ((), ("prod", "example")):
        r = run(script, *args)
        assert r.returncode == 2 and "usage: bin/" in r.stderr and "prod" in r.stderr, (script, args, r.stderr)
    for env in ("nope", "../modules/stack", "prod/../../modules", ""):
        r = run(script, env)
        assert r.returncode == 2 and "not an environment" in r.stderr, (script, env, r.stderr)


def test_require_connection(tmp_path: Path) -> None:
    tmp = str(tmp_path)
    root = fake_repo(tmp_path)
    r = sourced(root, "require_connection", {"HOME": tmp})
    assert r.returncode == 2 and "SONAR_TOKEN TF_TOKEN_art_example__x_com" in r.stderr, r.stderr
    assert sourced(root, "require_connection", {"HOME": tmp, "SONAR_TOKEN": "t", "TF_TOKEN_art_example__x_com": "b"}).returncode == 0
    (tmp_path / ".terraform.d").mkdir()
    (tmp_path / ".terraform.d/credentials.tfrc.json").write_text('{"credentials": {"art.example-x.com": {"token": "x"}}}')
    assert sourced(root, "require_connection", {"HOME": tmp, "SONAR_TOKEN": "t"}).returncode == 0, "a token from `tofu login` counts"

    local = fake_repo(tmp_path / "local", backend="")
    (local / "environments/prod/terraform.tf").write_text('terraform {\n  backend "local" {}\n}\n')
    r = sourced(local, "require_connection", {"HOME": tmp})
    assert r.returncode == 2 and r.stderr.endswith("not set: SONAR_TOKEN (.mise.local.toml locally, the GitHub environment's secrets in CI)\n"), r.stderr


def test_environment_connection() -> None:
    script = f'source "{BIN}/tofu-functions.sh" && environment_connection "$1" && echo "$SONAR_TOKEN ${{SONAR_HOST:-}}"'
    env = {"PATH": os.environ["PATH"], "SONAR_TOKEN": "plain", "SONAR_TOKEN_MY_TEST": "own", "SONAR_HOST_MY_TEST": "https://test"}
    run_for = lambda name: subprocess.run(["bash", "-c", script, "_", name], capture_output=True, text=True, env=env, check=True).stdout
    assert run_for("my-test") == "own https://test\n", "the environment's own variables win"
    assert run_for("prod") == "plain \n", "no own variable: the plain one"


def test_sonar_usage_takes_an_environment(tmp_path: Path) -> None:
    curl = tmp_path / "curl"
    curl.write_text('#!/usr/bin/env bash\necho "$@" >> "$CALLS"\necho \'{"components": [], "measures": []}\'\n')
    curl.chmod(0o755)
    env = {"PATH": f"{tmp_path}:{os.environ['PATH']}", "CALLS": str(tmp_path / "calls"), "SONAR_HOST_TEST": "https://test/", "SONAR_TOKEN_TEST": "t"}
    assert subprocess.run([str(USAGE), "test"], capture_output=True, text=True, env=env).stdout == "[]\n"
    assert "https://test/api/projects/search" in (tmp_path / "calls").read_text()
    r = subprocess.run([str(USAGE)], capture_output=True, text=True, env={"PATH": env["PATH"]})
    assert r.returncode == 2 and "not set: SONAR_HOST SONAR_TOKEN" in r.stderr, r.stderr


@pytest.mark.parametrize(("state", "count"), [("", "0"), ('{"resources": []}', "0"), ('{"resources": [{}, {}, {}]}', "3")])
def test_tofu_state_counts_the_resources(tmp_path: Path, state: str, count: str) -> None:
    root = fake_repo(tmp_path, backend="")
    shutil.copy2(BIN / "tofu-state", root / "bin/tofu-state")
    (root / "environments/prod/.terraform").mkdir()
    fake = tmp_path / "fake"
    fake.mkdir()
    (fake / "tofu").write_text('#!/usr/bin/env bash\necho "$*" >> "$CALLS"\nprintf "%s" "$STATE"\n')
    (fake / "tofu").chmod(0o755)
    env = {"PATH": f"{fake}:{real_bins()}:{os.environ['PATH']}", "STATE": state, "CALLS": str(tmp_path / "calls"), "HOME": str(tmp_path)}
    r = subprocess.run([str(root / "bin/tofu-state"), "prod"], capture_output=True, text=True, env=env)
    assert (r.returncode, r.stdout) == (0, count + "\n"), r
    assert (tmp_path / "calls").read_text().splitlines() == [f"-chdir={root}/environments/prod state pull"], "it only reads"


def test_apply_needs_a_saved_plan(tmp_path: Path) -> None:
    root = fake_repo(tmp_path)
    r = subprocess.run([str(root / "bin/tofu-apply"), "prod"], capture_output=True, text=True)
    assert r.returncode == 2 and "no saved plan: run bin/tofu-plan prod first" in r.stderr, r.stderr


PROJECT = "module.team_t.module.p.sonarqube_project.this"
PROFILE = "module.profiles.module.java_x.sonarqube_qualityprofile.this"
DELETES = {
    "project file deleted": ([project(PROJECT, ["delete"])], False),
    "profile file deleted": ([project(PROFILE, ["delete"], "sonarqube_qualityprofile")], False),
    "updated": ([project(PROJECT, ["update"])], True),
    "forgotten by removed blocks": ([project(PROJECT, ["forget"]), project(PROFILE, ["forget"], "sonarqube_qualityprofile")], True),
}


def fake_tofu(tmp_path: Path, plan: list[dict[str, object]]) -> tuple[Path, dict[str, str]]:
    """fake_repo with the guard, and a tofu that records its calls and shows plan as the saved plan's JSON."""
    root = fake_repo(tmp_path, backend="")
    for f in ("summary", "project-guard"):
        shutil.copy2(BIN / f, root / "bin" / f)
    fake = tmp_path / "fake"
    fake.mkdir()
    (fake / "tofu").write_text('#!/usr/bin/env bash\necho "$*" >> "$CALLS"\ndir=${1#-chdir=}\ncase "$2 $*" in\n'
                               '  plan*) touch "$dir/plan.tfplan" ;;\n  show*-json*) printf "%s" "$PLAN" ;;\nesac\n')
    (fake / "tofu").chmod(0o755)
    (tmp_path / "calls").touch()
    return root, {"PATH": f"{fake}:{real_bins()}:{os.environ['PATH']}", "PLAN": json.dumps({"resource_changes": plan}), "SONAR_TOKEN": "t",
                  "HOME": str(tmp_path), "CALLS": str(tmp_path / "calls")}


@pytest.mark.parametrize("case", DELETES)
def test_plan_refused_by_the_guard_is_deleted(tmp_path: Path, case: str) -> None:
    plan, kept = DELETES[case]
    root, env = fake_tofu(tmp_path, plan)
    r = subprocess.run([str(root / "bin/tofu-plan"), "prod"], capture_output=True, text=True, env=env)
    assert r.returncode == (0 if kept else 1), r.stderr
    assert (root / "environments/prod/plan.tfplan").exists() == kept
    assert any(c.split()[1] == "plan" and "-lock-timeout=10m" in c.split() for c in (tmp_path / "calls").read_text().splitlines()), "waits for a running apply's lock"


def plan_with_map(tmp_path: Path, keys: list[str], total: int, fail: str = "") -> subprocess.CompletedProcess[str]:
    root, env = fake_tofu(tmp_path, [])
    tofu = tmp_path / "fake/tofu"
    tofu.write_text(tofu.read_text().replace('touch "$dir/plan.tfplan"', 'for a in "$@"; do [[ $a != -var-file=* ]] || cp "${a#-var-file=}" "$VARS"; done; touch "$dir/plan.tfplan"'))
    curl = tmp_path / "fake/curl"
    curl.write_text(FAKE_CURL)
    curl.chmod(0o755)
    if keys:
        (root / "environments/prod/unmanaged.auto.tfvars.json").write_text(json.dumps({"unmanaged": {k: {"name": k, "visibility": "private"} for k in keys}}))
    env |= {"SONAR_HOST": "https://sq/", "FAKE_TOTAL": str(total), "FAKE_FAIL": fail, "VARS": str(tmp_path / "vars.json")}
    return subprocess.run([str(root / "bin/tofu-plan"), "prod"], capture_output=True, text=True, env=env)


def test_plan_drops_unmanaged_keys_the_instance_lost(tmp_path: Path) -> None:
    r = plan_with_map(tmp_path, ["k0", "k1", "gone"], 2)
    assert r.returncode == 0, r.stderr
    assert list(json.loads((tmp_path / "vars.json").read_text())["unmanaged"]) == ["k0", "k1"]
    assert "(1): gone" in r.stderr


def test_plan_stops_when_the_listing_fails(tmp_path: Path) -> None:
    r = plan_with_map(tmp_path, ["k0"], 2, fail="1")
    assert r.returncode == 2 and "cannot list" in r.stderr
    assert not any(c.split()[1] == "plan" for c in (tmp_path / "calls").read_text().splitlines())


def test_plan_without_a_map_lists_nothing(tmp_path: Path) -> None:
    r = plan_with_map(tmp_path, [], 2, fail="1")
    assert r.returncode == 0, r.stderr
    assert not (tmp_path / "vars.json").exists()


def test_drift_prints_the_changed_attributes(tmp_path: Path) -> None:
    root, env = fake_tofu(tmp_path, [])
    drift = [{"address": "module.unmanaged.sonarqube_project.this[\"a\"]", "change": {"before": {"name": "A", "visibility": "private", "token": "s1"}, "after": {"name": "B", "visibility": "private", "token": "s2"}}},
             {"address": "sonarqube_group.g", "change": {"before": {"name": "g"}, "after": None}}]
    env["PLAN"] = json.dumps({"resource_drift": drift})
    r = subprocess.run([str(root / "bin/tofu-drift"), "prod"], capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines() == ['module.unmanaged.sonarqube_project.this["a"]: name, token', "sonarqube_group.g: deleted"]
    assert "-refresh-only" in (tmp_path / "calls").read_text()
    assert subprocess.run([str(root / "bin/tofu-drift"), "prod"], capture_output=True, text=True, env=env | {"PLAN": "{}"}).stdout == "No drift.\n"


@pytest.mark.parametrize("case", DELETES)
def test_apply_guards_the_saved_plan(tmp_path: Path, case: str) -> None:
    plan, applied = DELETES[case]
    root, env = fake_tofu(tmp_path, plan)
    (root / "environments/prod/plan.tfplan").touch()
    r = subprocess.run([str(root / "bin/tofu-apply"), "prod"], capture_output=True, text=True, env=env)
    assert r.returncode == (0 if applied else 2), r.stderr
    assert any(c.split()[1] == "apply" for c in (tmp_path / "calls").read_text().splitlines()) == applied
    assert applied or "not applied" in r.stderr


def test_require_secrets(tmp_path: Path) -> None:
    root = fake_repo(tmp_path)
    envs = root / "environments"
    (envs / "base.tfvars.json").write_text(json.dumps({
        "secured_setting_keys": ["a.secured", "b.secured"],
        "alm": {"gh": {"url": "u"}, "keyonly": {"managed": False}, "gone": {"url": "u"}}}))
    (envs / "prod/terraform.auto.tfvars.json").write_text(json.dumps({"alm": {"gh2": {"url": "u"}, "gone": None}}))
    secured = json.dumps({"a.secured": "SECRET-A"})
    r = sourced(root, "require_secrets", {"TF_VAR_secured_settings": secured, "TF_VAR_alm_secrets": json.dumps({"gh": {"client_secret": "SECRET-C"}})})
    assert r.returncode == 2 and r.stderr.endswith(
        'secrets missing (TF_VAR_secured_settings, TF_VAR_alm_secrets or secrets.enc.json): secured_settings["b.secured"] '
        'alm_secrets["gh"].private_key alm_secrets["gh2"].client_secret alm_secrets["gh2"].private_key\n'), r.stderr
    assert "SECRET" not in r.stderr, "never a value"
    complete = {"TF_VAR_secured_settings": json.dumps({"a.secured": "1", "b.secured": "2"}),
                "TF_VAR_alm_secrets": json.dumps({k: {"client_secret": "c", "private_key": "p"} for k in ("gh", "gh2")})}
    assert sourced(root, "require_secrets", complete).returncode == 0, "key-only and removed integrations need none"
    r = sourced(root, "require_secrets", complete | {"TF_VAR_secured_settings": "not json"})
    assert r.returncode == 2 and "secured_settings is not a JSON object" in r.stderr, r.stderr
    (envs / "prod/secrets.auto.tfvars.json").write_text(json.dumps({"secured_settings": {"a.secured": "1"}}))
    r = sourced(root, "require_secrets", complete)
    assert r.returncode == 2 and 'secured_settings["b.secured"]' in r.stderr, "the decrypted file wins over TF_VAR_*"
    (envs / "prod/secrets.auto.tfvars.json").unlink()
    (envs / "prod/terraform.auto.tfvars.json").write_text(json.dumps({"secured_setting_keys": [], "alm": {"gh": None, "gone": None}}))
    assert sourced(root, "require_secrets", {}).returncode == 0, "the environment's own list replaces the base's"


def test_decrypt_needs_an_age_key(tmp_path: Path) -> None:
    root = fake_repo(tmp_path)
    (root / "environments/prod/secrets.enc.json").write_text("{}")
    r = sourced(root, "decrypt_secrets", {"HOME": str(tmp_path)})
    assert r.returncode == 2 and "needs an age key: SOPS_AGE_KEY or SOPS_AGE_KEY_FILE" in r.stderr, r.stderr


def test_environments_list() -> None:
    listing = subprocess.run([str(BIN / "environments")], capture_output=True, text=True)
    assert listing.returncode == 0 and "example" not in listing.stdout and '"prod"' in listing.stdout, listing
    assert subprocess.run([str(BIN / "environments"), "prod"], capture_output=True, text=True).stdout == 'list=["prod"]\n'
    assert listing.stdout == 'list=["prod","test"]\n'


@pytest.mark.parametrize("bad", ["example", "nope", "../prod"])
def test_environments_list_refuses(bad: str) -> None:
    r = subprocess.run([str(BIN / "environments"), bad], capture_output=True, text=True)
    assert r.returncode == 1 and "not an environment" in r.stderr, (bad, r.stderr)


def engine(tmp: Path, *names: str) -> dict[str, str]:
    """Fake container engines on a PATH of their own: each logs `<name> <args>` to $CALLS, one argument per line."""
    for name in names:
        (tmp / name).write_text(f'#!/bin/bash\necho "== {name}" >> "$CALLS"\nprintf "%s\\n" "$@" >> "$CALLS"\n')
        (tmp / name).chmod(0o755)
    for tool in ("bash", "dirname", "id", "grep"):
        (tmp / tool).symlink_to(shutil.which(tool) or tool)
    return {"PATH": str(tmp), "CALLS": str(tmp / "calls"), "SONAR_TOKEN": "SECRET-1", "TF_TOKEN_art_example_com": "SECRET-2", "SONAR_TOKEN_TEST": "SECRET-3"}


def test_in_image_builds_then_passes_variables_by_name(tmp_path: Path) -> None:
    env = engine(tmp_path, "podman", "buildah")
    subprocess.run([str(BIN / "in-image"), "bin/tofu-plan", "prod"], capture_output=True, text=True, env=env, check=True)
    calls = (tmp_path / "calls").read_text()
    build, run_ = calls.split("== podman\n")
    assert build.split("\n")[:5] == ["== buildah", "build", "--layers", "--format", "docker"] and f"localhost/sonarqube-iac\n{ROOT}\n" in build, build
    argv = run_.split("\n")
    assert "SECRET" not in calls, "values never on the command line"
    assert {"SONAR_TOKEN", "TF_VAR_secured_settings", "SOPS_AGE_KEY", "TF_TOKEN_art_example_com", "SONAR_TOKEN_TEST"} <= set(argv), argv
    assert argv[0] == "run" and argv[-4:-1] == ["localhost/sonarqube-iac", "bin/tofu-plan", "prod"] and f"{ROOT}:/repo:Z" in argv, argv
    assert "GH_TOKEN" not in argv, "the token that writes to GitHub stays on the runner"


@pytest.mark.parametrize(("engines", "build", "run_"), [(("podman",), "podman\nbuild", "podman\nrun"), (("docker",), "docker\nbuild", "docker\nrun\n--user")])
def test_in_image_falls_back_to_podman_or_docker(tmp_path: Path, engines: tuple[str, ...], build: str, run_: str) -> None:
    env = engine(tmp_path, *engines)
    subprocess.run([str(BIN / "in-image"), "bash"], capture_output=True, text=True, env=env, check=True)
    calls = (tmp_path / "calls").read_text()
    assert f"== {build}\n" in calls and f"== {run_}\n" in calls, calls
    (tmp_path / "calls").unlink()
    subprocess.run([str(BIN / "in-image"), "bash"], capture_output=True, text=True, env=env | {"IMAGE": "example.com/prebuilt"}, check=True)
    calls = (tmp_path / "calls").read_text()
    assert "build" not in calls.split("\n") and "example.com/prebuilt\nbash\n" in calls, "IMAGE: run it, build nothing"


def test_in_image_needs_an_engine(tmp_path: Path) -> None:
    r = subprocess.run([str(BIN / "in-image"), "bash"], capture_output=True, text=True, env=engine(tmp_path))
    assert r.returncode == 2 and "needs podman (with or without buildah) or docker" in r.stderr
    assert subprocess.run([str(BIN / "in-image")], capture_output=True, text=True).returncode == 2


def test_check_lists_and_refuses_an_unknown_name() -> None:
    listed = subprocess.run([str(BIN / "check"), "--list"], capture_output=True, text=True, check=True).stdout
    assert [line.split("\t")[0] for line in listed.splitlines()] == [
        "issue-form", "folders", "ruff", "mypy", "shellcheck", "actionlint", "hadolint", "same-root-files", "tf-file-layout", "tofu-fmt", "tofu-validate", "tofu-test"]
    r = subprocess.run([str(BIN / "check"), "nope"], capture_output=True, text=True)
    assert r.returncode == 2 and "no check named nope" in r.stderr


def test_check_reports_each_failure_and_goes_on(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    (root / "bin").mkdir(parents=True)
    shutil.copy2(BIN / "check", root / "bin/check")
    for env, text in (("prod", "a"), ("test", "b"), ("example", "a")):
        (root / "environments" / env).mkdir(parents=True)
        (root / "environments" / env / "base.tf").write_text(text)
        (root / "environments" / env / "variables.tf").write_text("v")
        (root / "environments" / env / "providers.tf").write_text("p")
    fake = tmp_path / "fake"
    fake.mkdir()
    (fake / "hadolint").write_text("#!/bin/bash\necho \"Dockerfile:1 DL0000 bad\"\nexit 1\n")
    (fake / "tofu").write_text("#!/bin/bash\nexit 0\n")
    for tool in ("hadolint", "tofu"):
        (fake / tool).chmod(0o755)
    r = subprocess.run([str(root / "bin/check"), "hadolint", "same-root-files", "tofu-fmt"], capture_output=True, text=True, env={"PATH": f"{fake}:{os.environ['PATH']}"})
    assert r.returncode == 1 and r.stderr.endswith("failed: hadolint same-root-files\n"), r
    assert r.stdout == ("hadolint         FAILED\n    Dockerfile:1 DL0000 bad\n"
                        "same-root-files  FAILED\n    environments/test/base.tf differs from environments/prod/base.tf - change every copy\n"
                        "tofu-fmt         ok\n"), r.stdout


def test_check_upgrades_a_stale_module_lock(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    (root / "bin").mkdir(parents=True)
    (root / "modules/m/tests").mkdir(parents=True)
    shutil.copy2(BIN / "check", root / "bin/check")
    fake = tmp_path / "fake"
    fake.mkdir()
    (fake / "tofu").write_text('#!/bin/bash\necho "$*" >> "$CALLS"\n[[ $2 != init || $* == *-upgrade* ]]\n')
    (fake / "tofu").chmod(0o755)
    env = {"PATH": f"{fake}:{os.environ['PATH']}", "CALLS": str(tmp_path / "calls")}
    r = subprocess.run([str(root / "bin/check"), "tofu-test"], capture_output=True, text=True, env=env)
    assert r.returncode == 0 and "tofu-test        ok" in r.stdout, r
    assert "-upgrade" in (tmp_path / "calls").read_text()


def test_plan_file_seals_and_opens(tmp_path: Path) -> None:
    root = fake_repo(tmp_path, backend="")
    shutil.copy2(BIN / "plan-file", root / "bin/plan-file")
    plan, sealed = root / "environments/prod/plan.tfplan", root / ".reports/prod/plan.tfplan.enc"
    run_ = lambda mode, **env: subprocess.run([str(root / "bin/plan-file"), mode, "prod"], capture_output=True, text=True, env={"PATH": os.environ["PATH"]} | env)
    r = run_("seal", SONAR_TOKEN="t")
    assert r.returncode == 2 and "no saved plan" in r.stderr
    plan.write_bytes(b"PK\x03\x04 secret-value")
    r = run_("seal")
    assert r.returncode == 2 and "not set: PLAN_KEY" in r.stderr, r.stderr
    assert run_("seal", SONAR_TOKEN="t").returncode == 0 and b"secret-value" not in sealed.read_bytes()
    plan.unlink()
    r = run_("open", SONAR_TOKEN="other")
    assert r.returncode == 2 and "does not open with this key" in r.stderr and not plan.exists(), "a wrong key applies nothing"
    assert run_("open", SONAR_TOKEN="x", SONAR_TOKEN_PROD="t").returncode == 0 and plan.read_bytes() == b"PK\x03\x04 secret-value", "the environment's own token"
    padded = next(k for k in (f"w{i}" for i in range(5000)) if subprocess.run(
        ["openssl", "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-pass", "env:K", "-in", str(sealed), "-out", os.devnull],
        capture_output=True, env={"PATH": os.environ["PATH"], "K": k}).returncode == 0 and k != "t")
    plan.unlink()
    assert run_("open", PLAN_KEY=padded).returncode == 2 and not plan.exists(), "a wrong key that decrypts to garbage applies nothing"
    plan.write_bytes(b"PK\x03\x04 secret-value")
    sealed.unlink()
    assert run_("seal", SONAR_TOKEN="t", PLAN_KEY="k").returncode == 0 and run_("open", SONAR_TOKEN="t").returncode == 2, "PLAN_KEY wins"
    assert run_("unseal").returncode == 2


def gh_env(tmp: Path) -> dict[str, str]:
    """A fake gh that logs its arguments to $CALLS and answers `pr list` with $OPEN pull requests."""
    fake = tmp / "fake"
    fake.mkdir()
    (fake / "gh").write_text('#!/bin/bash\necho "gh $*" >> "$CALLS"\nif [[ "$1 $2" == "pr list" ]]; then echo "${OPEN:-0}"; fi\nif [[ "$1" == api ]]; then p=${2##*page=}; jq -nc --argjson p "$p" --argjson n "${ISSUES:-0}" \'[range(($p-1)*100+1; ([$p*100, $n] | min)+1) | {number: ., title: "t", body: "b"}]\'; fi\n')
    (fake / "gh").chmod(0o755)
    return {"PATH": f"{fake}:{real_bins()}:{os.environ['PATH']}", "CALLS": str(tmp / "calls"), "GH_TOKEN": "SECRET", "HOME": str(tmp)}


def test_gh_pull_request(tmp_path: Path) -> None:
    env = gh_env(tmp_path)
    origin, work, pr = tmp_path / "origin.git", tmp_path / "work", tmp_path / "pr"
    git = lambda *argv, cwd=work: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *argv], cwd=cwd, check=True, capture_output=True, text=True).stdout
    subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
    subprocess.run(["git", "clone", "-q", str(origin), str(work)], check=True, capture_output=True)
    (work / "a.tf").write_text("a")
    git("add", "-A")
    git("commit", "-q", "-m", "start")
    pr.mkdir()
    (pr / "title").write_text("SonarQube: create k\n")
    (pr / "body.md").write_text("Body\n\nCloses #7\n")
    script = [str(TOOLS / "gh-pull-request"), "sonarqube-request/issue-7", str(pr)]
    r = subprocess.run(script, cwd=work, capture_output=True, text=True, env=env)
    assert r.returncode == 0 and "no change to commit: no pull request" in r.stdout and not (tmp_path / "calls").exists()

    (work / "b.tf").write_text("b")
    r = subprocess.run(script, cwd=work, capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stderr
    assert git("log", "-1", "--format=%s|%an", "sonarqube-request/issue-7", cwd=origin) == "SonarQube: create k|github-actions[bot]\n"
    calls = (tmp_path / "calls").read_text().splitlines()
    assert calls[0] == "gh auth setup-git" and calls[-1] == f"gh pr create --head sonarqube-request/issue-7 --title SonarQube: create k --body-file {pr}/body.md", calls

    (work / "c.tf").write_text("c")
    r = subprocess.run(script, cwd=work, capture_output=True, text=True, env=env | {"OPEN": "1"})
    assert r.returncode == 0 and (tmp_path / "calls").read_text().splitlines()[-1].startswith("gh pr edit sonarqube-request/issue-7 --title"), "an open pull request is updated"
    assert "SECRET" not in (tmp_path / "calls").read_text()
    r = subprocess.run(script, cwd=work, capture_output=True, text=True, env={k: v for k, v in env.items() if k != "GH_TOKEN"})
    assert r.returncode == 2 and "GH_TOKEN is not set" in r.stderr


def test_gh_cleanup_issues(tmp_path: Path) -> None:
    env = gh_env(tmp_path)
    actions = tmp_path / "actions.json"
    actions.write_text(json.dumps([{"action": "create", "title": "T $(x)", "body": "B"}, {"action": "update", "number": 2, "title": "U", "body": "B2"},
                                   {"action": "close", "number": 3, "comment": "gone"}]))
    script = str(TOOLS / "gh-cleanup-issues")
    dry = subprocess.run([script, "sync", str(actions), "--dry-run"], capture_output=True, text=True, env=env)
    assert dry.stdout == "would create  T $(x)\nwould update 2 U\nwould close 3 gone\n" and not (tmp_path / "calls").exists(), dry
    subprocess.run([script, "sync", str(actions)], capture_output=True, text=True, env=env, check=True)
    calls = (tmp_path / "calls").read_text().splitlines()
    assert [c.split(" --")[0] for c in calls] == ["gh label create cleanup-candidate", "gh label create approved-cleanup", "gh issue create", "gh issue edit 2", "gh issue close 3"], calls
    assert "--title T $(x) --body-file" in calls[2] and calls[4].endswith("--comment gone"), calls
    listed = subprocess.run([script, "list"], capture_output=True, text=True, env=env | {"ISSUES": "1250"}, check=True)
    assert [i["number"] for i in json.loads(listed.stdout)] == list(range(1, 1251)), "every page, past 1,000"
    assert subprocess.run([script, "list"], capture_output=True, text=True, env=env, check=True).stdout.strip() == "[]"
    assert subprocess.run([script, "sync"], capture_output=True, text=True, env=env).returncode == 2


def test_summary() -> None:
    plan = {"resource_changes": [
        change("project.a", ["create"]),
        change("project.b", ["create"]),
        change("project.c", ["update"], previous="old.c"),
        change("project.d", ["delete", "create"]),
        change("link.e", ["delete"]),
        change("link.f", ["forget"]),
        change("gate.g", ["no-op"], importing=True),
        change("gate.h", ["no-op"]),
        change("setting.i", ["no-op"]),
    ]}
    assert run("summary", stdin=json.dumps(plan)).stdout == (
        "| resource type | create | update | replace | delete | forget | import | move |\n"
        "|---|---:|---:|---:|---:|---:|---:|---:|\n"
        "| gate | 0 | 0 | 0 | 0 | 0 | 1 | 0 |\n"
        "| link | 0 | 0 | 0 | 1 | 1 | 0 | 0 |\n"
        "| project | 2 | 1 | 1 | 0 | 0 | 0 | 1 |\n"
        "| **total** | 2 | 1 | 1 | 1 | 1 | 1 | 1 |\n"
        "\n- replace `project.d`\n- delete `link.e`\n- forget `link.f`\n"
    ), run("summary", stdin=json.dumps(plan)).stdout
    assert run("summary", stdin=json.dumps({"resource_changes": [change("gate.h", ["no-op"])]})).stdout == "No changes.\n"
    assert run("summary", stdin="{}").stdout == "No changes.\n"


def test_project_guard() -> None:
    ok = run("project-guard", stdin=json.dumps({"resource_changes": [
        project("module.team_a.module.p.sonarqube_project.this", ["update"]),
        project("module.team_b.module.p.sonarqube_project.this", ["no-op"]),
        change("sonarqube_project_link.x", ["delete"])]}))
    assert ok.returncode == 0 and ok.stderr == "", ok
    assert run("project-guard", stdin="{}").returncode == 0, "no changes"
    guarded = run("project-guard", stdin=json.dumps({"resource_changes": [
        project("module.team_a.module.p.sonarqube_project.this", ["delete"]),
        project("module.team_a.module.q.sonarqube_project.this", ["delete", "create"]),
        project("module.team_a.module.r.sonarqube_project.this", ["create"]),
        project("module.profiles.module.x.sonarqube_qualityprofile.this", ["delete"], "sonarqube_qualityprofile"),
        project("module.platform.sonarqube_permission_template.default", ["delete", "create"], "sonarqube_permission_template"),
        project("module.team_a.module.s.sonarqube_project.this", ["forget"]),
        project("module.applications.module.a.sonarqube_application.this", ["delete", "create"], "sonarqube_application"),
        project("module.portfolios.module.f.sonarqube_portfolio.this", ["delete", "create"], "sonarqube_portfolio")]}))
    assert guarded.returncode == 1 and guarded.stderr.splitlines()[:6] == [
        "refused: the plan would delete module.team_a.module.p.sonarqube_project.this",
        "refused: the plan would replace module.team_a.module.q.sonarqube_project.this",
        "refused: the plan would delete module.profiles.module.x.sonarqube_qualityprofile.this",
        "refused: the plan would replace module.platform.sonarqube_permission_template.default",
        "refused: the plan would replace module.applications.module.a.sonarqube_application.this",
        "refused: the plan would replace module.portfolios.module.f.sonarqube_portfolio.this"], guarded.stderr


def test_decrypt_secrets(tmp_path: Path) -> None:
    if not (shutil.which("sops") and shutil.which("age-keygen")):
        pytest.skip("sops or age-keygen is not on PATH")
    tmp = str(tmp_path)
    key = tmp_path / "key.agekey"
    subprocess.run(["age-keygen", "-o", str(key)], check=True, capture_output=True)
    recipient = subprocess.run(["age-keygen", "-y", str(key)], check=True, capture_output=True, text=True).stdout.strip()
    secrets = {"alm_secrets": {"GitHub": {"client_secret": "s", "private_key": "k"}}}
    (tmp_path / "plain.json").write_text(json.dumps(secrets))
    encrypted = subprocess.run(["sops", "encrypt", "--age", recipient, str(tmp_path / "plain.json")], check=True, capture_output=True, text=True).stdout
    assert "ENC[" in encrypted and '"k"' not in encrypted
    (tmp_path / "secrets.enc.json").write_text(encrypted)
    decrypt = ["bash", "-c", f'source "{BIN}/tofu-functions.sh" && decrypt_secrets "$1"', "_", tmp]
    subprocess.run(decrypt, check=True, env=os.environ | {"SOPS_AGE_KEY_FILE": str(key)})
    assert json.loads((tmp_path / "secrets.auto.tfvars.json").read_text()) == secrets
    (tmp_path / "secrets.enc.json").unlink()
    (tmp_path / "secrets.auto.tfvars.json").unlink()
    subprocess.run(decrypt, check=True)
    assert not (tmp_path / "secrets.auto.tfvars.json").exists(), "no encrypted file, nothing written"


def logging_tool(directory: Path, name: str, body: str = "") -> None:
    tool = directory / name
    tool.write_text(f'#!/usr/bin/env bash\necho "$0 $*" >> "$ARGV_LOG"\n{body}')
    tool.chmod(0o755)


def test_no_secret_value_reaches_an_argv(tmp_path: Path) -> None:
    root = fake_repo(tmp_path, backend="")
    (root / "environments/base.tfvars.json").write_text(json.dumps({"secured_setting_keys": ["a.secured"]}))
    real_jq = shutil.which("jq", path=real_bins())
    assert real_jq
    fake = tmp_path / "fake"
    fake.mkdir()
    logging_tool(fake, "jq", f'exec "{real_jq}" "$@"\n')
    logging_tool(fake, "tofu")
    logging_tool(fake, "curl", 'echo \'{"components": [], "measures": []}\'\ncat >> "$ARGV_LOG.stdin"\n')
    env = {"PATH": f"{fake}:{os.environ['PATH']}", "SONAR_TOKEN": "TOKEN-VALUE", "SONAR_HOST": "https://sq/", "HOME": str(tmp_path),
           "ARGV_LOG": str(tmp_path / "argv"), "TF_VAR_secured_settings": json.dumps({"a.secured": "SECRET-A"}), "TF_VAR_alm_secrets": "{}"}
    assert subprocess.run([str(root / "bin/tofu-check"), "prod"], capture_output=True, text=True, env=env).returncode == 0
    assert subprocess.run([str(USAGE)], capture_output=True, text=True, env=env).returncode == 0
    argv = (tmp_path / "argv").read_text()
    assert "jq" in argv and "curl" in argv and "SECRET-A" not in argv and "TOKEN-VALUE" not in argv, argv
    assert "TOKEN-VALUE" in (tmp_path / "argv.stdin").read_text()


def test_a_hand_made_secrets_file_survives(tmp_path: Path) -> None:
    root = fake_repo(tmp_path, backend="")
    fake = tmp_path / "fake"
    fake.mkdir()
    logging_tool(fake, "tofu")
    secrets = root / "environments/prod/secrets.auto.tfvars.json"
    secrets.write_text(json.dumps({"secured_settings": {}, "alm_secrets": {}}))
    env = {"PATH": f"{fake}:{real_bins()}:{os.environ['PATH']}", "SONAR_TOKEN": "t", "HOME": str(tmp_path), "ARGV_LOG": str(tmp_path / "argv")}
    r = subprocess.run([str(root / "bin/tofu-check"), "prod"], capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stderr
    assert secrets.exists()


def copy_repo(tmp: Path) -> tuple[Path, Path]:
    """A git repository with bin/copy-over and two commits, `copied` set to the first; and an empty other folder."""
    repo, other = tmp / "repo", tmp / "other"
    for d in (repo / "bin", repo / "environments/prod", repo / ".github", other):
        d.mkdir(parents=True)

    def git(*args: str) -> str:
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()

    old = {"same.txt": "1\n", "edited.txt": "1\n", "gone.txt": "1\n", "bin/tool": "#!/bin/sh\n", "environments/prod/main.tf": "1\n"}
    for name, text in old.items():
        (repo / name).write_text(text)
    (repo / "bin/tool").chmod(0o755)
    git("init", "-q")
    git("add", "-A")
    git("commit", "-q", "-m", "one")
    first = git("rev-parse", "HEAD")
    for name in ("same.txt", "edited.txt", "environments/prod/main.tf", "new.txt", ".github/ci.yml", "bin/tool"):
        (repo / name).write_text("#!/bin/sh\necho 2\n" if name == "bin/tool" else "2\n")
    (repo / "gone.txt").unlink()
    script = (BIN / "copy-over").read_text()
    (repo / "bin/copy-over").write_text(re.sub(r"(?m)^copied=.*$", f"copied={first}", script))
    (repo / "bin/copy-over").chmod(0o755)
    git("add", "-A")
    git("commit", "-q", "-m", "two")
    for name, text in old.items():
        (other / name).parent.mkdir(parents=True, exist_ok=True)
        (other / name).write_text(text)
    return repo, other


def copy_over(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([str(repo / "bin/copy-over"), *args], capture_output=True, text=True)


def test_copy_over_copies_what_changed_since_the_copied_revision_and_keeps_what_was_edited_there(tmp_path: Path) -> None:
    repo, other = copy_repo(tmp_path)
    (other / "edited.txt").write_text("mine\n")
    dry = copy_over(repo, "--dry-run", str(other))
    assert dry.returncode == 0 and "copy: same.txt" in dry.stdout and (other / "same.txt").read_text() == "1\n"
    r = copy_over(repo, str(other))
    assert r.returncode == 0, r.stderr
    assert (other / "same.txt").read_text() == "2\n" and (other / "new.txt").read_text() == "2\n"
    assert os.access(other / "bin/tool", os.X_OK) and "echo 2" in (other / "bin/tool").read_text()
    assert (other / "edited.txt").read_text() == "mine\n" and "edited there, merge by hand: edited.txt" in r.stdout
    assert (other / "gone.txt").exists() and "deleted here, delete it there by hand: gone.txt" in r.stdout
    assert (other / "environments/prod/main.tf").read_text() == "1\n" and not (other / ".github/ci.yml").exists()
    assert not (other / ".git").exists()
    again = copy_over(repo, str(other))
    assert "copied 0 file(s)" in again.stdout and "copy: " not in again.stdout


def test_copy_over_from_scratch_never_overwrites_and_skips_prod_and_the_workflows(tmp_path: Path) -> None:
    repo, other = copy_repo(tmp_path)
    (other / "new.txt").unlink(missing_ok=True)
    (other / "same.txt").unlink()
    r = copy_over(repo, "--from-scratch", str(other))
    assert r.returncode == 0, r.stderr
    assert (other / "same.txt").read_text() == "2\n" and (other / "new.txt").read_text() == "2\n" and (other / "bin/copy-over").exists()
    assert (other / "edited.txt").read_text() == "1\n" and "exists there, not copied: edited.txt" in r.stdout
    assert (other / "bin/tool").read_text() == "#!/bin/sh\n" and "exists there, not copied: bin/tool" in r.stdout
    assert (other / "environments/prod/main.tf").read_text() == "1\n" and not (other / ".github").exists()


def test_copy_over_refuses_a_folder_that_is_missing_or_this_repository(tmp_path: Path) -> None:
    repo, other = copy_repo(tmp_path)
    assert copy_over(repo).returncode == 2
    assert copy_over(repo, str(other / "none")).returncode == 1
    assert copy_over(repo, str(repo)).returncode == 1
