import json
import subprocess
from pathlib import Path

from sonar_iac.config import Config
from sonar_iac.platform import environments, load_platform

ROOT = Path(__file__).parents[1]
CFG = Config(root=ROOT)


def bash(script: str, **env: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["bash", "-c", f"source bin/tofu-functions.sh; {script}"], cwd=ROOT, capture_output=True, text=True, env={"PATH": "/usr/local/bin:/usr/bin:/bin", **env})


def test_every_list_of_environments_agrees() -> None:
    roots = sorted(bash("environments").stdout.split())
    assert roots == sorted(d.parent.name for d in CFG.environments.glob("*/terraform.tf")), "the tofu-* scripts take every root"
    ci = bash("ci_environments").stdout.split()
    assert ci == environments(CFG) == [r for r in roots if r not in CFG.sample_environments], "CI: every root but the samples"
    listed = subprocess.run([str(ROOT / "bin/environments")], capture_output=True, text=True, check=True).stdout
    assert listed == "list=[" + ",".join(f'"{e}"' for e in ci) + "]\n", "bin/environments lists the CI ones"
    assert set(CFG.sample_environments) <= set(roots) and not set(CFG.sample_environments) & set(ci)


def test_python_and_jq_merge_base_and_environment_alike() -> None:
    """One fixture, environments/example: its tofu test (example.tftest.hcl) holds the HCL side of the same merge."""
    data = load_platform(CFG, "example")
    managed = sorted(k for k, v in data["alm"].items() if v.get("managed") is not False)
    keys = data["secured_setting_keys"]
    assert managed == ["example-github"] and keys == ["sonar.auth.github.clientSecret.secured"]
    hcl = (ROOT / "environments/example/tests/example.tftest.hcl").read_text()
    assert f"jsonencode(module.platform.alm_keys) == jsonencode({json.dumps(sorted(data['alm']))})" in hcl, "HCL: the same alm keys"
    assert all(k in hcl for k in (*data["settings"], *data["multi_settings"])), "HCL: the same settings"
    problems = bash("require_secrets environments/example", TF_VAR_secured_settings="{}", TF_VAR_alm_secrets="{}").stderr
    expected = [f'secured_settings["{k}"]' for k in keys] + [f'alm_secrets["{k}"].{f}' for k in managed for f in ("client_secret", "private_key")]
    assert problems.strip().endswith(" ".join(expected)), problems
