import json
import shutil
import subprocess
from pathlib import Path

import pytest
from sonar_iac_bootstrap import cli, reset
from sonar_iac_bootstrap.generate.config.run import Generated
from sonar_iac_bootstrap.generate.config.write import Writer
from sonar_iac_bootstrap.workspace import Workspace

from bootstrap.tests.fakes import generate
from sonar_iac.common import Json
from sonar_iac.config import Config

REPO = Path(__file__).parents[2]
STARTER = ("data", "environments/base.tfvars.json", "environments/main", "environments/test", ".github/ISSUE_TEMPLATE", ".gitignore")


def git(root: Path, *argv: str) -> str:
    return subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.com", *argv],
                          check=True, capture_output=True, text=True).stdout


@pytest.fixture
def root(tmp_path: Path, snap: Json, props: Json, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A committed copy of this repository's starter, then a bootstrap of main and test on top of it."""
    tracked = subprocess.run(["git", "-C", str(REPO), "-c", "safe.directory=*", "ls-files", "--", *STARTER], capture_output=True, text=True)
    if tracked.returncode != 0:
        pytest.skip("not a git checkout")
    for rel in tracked.stdout.splitlines():
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / rel, tmp_path / rel)
    git(tmp_path, "init", "-q")
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-q", "-m", "starter")

    cfg = Config(root=tmp_path)
    report, tfvars, model = generate(snap, props)
    Writer(cfg, Workspace.of(cfg)).write(Generated(model, tfvars, report), Workspace.of(cfg).reports / "config.md", force=True)
    for env in ("main", "test"):
        raw = Workspace.of(cfg, env).snapshot
        raw.mkdir(parents=True, exist_ok=True)
        for name, data in snap.items():
            (raw / name).write_text(json.dumps(data))
        cli.main(["--root", str(tmp_path), "generate-imports", "--env", env])
        (tmp_path / ".reports" / env).mkdir(parents=True)
        (tmp_path / ".reports" / env / "plan.csv").write_text("x")
    assert "data/projects/s42/" in git(tmp_path, "status", "--porcelain", "-uall"), "the bootstrap wrote data files"
    monkeypatch.setattr(reset, "state_resources", lambda cfg, env: 0)
    return tmp_path


def run(root: Path, *argv: str) -> None:
    cli.main(["--root", str(root), "reset", *argv])


def test_reset_of_main_is_back_at_the_starter(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    run(root, "--dry-run")
    listed = capsys.readouterr().out
    assert f"would delete {root}/data/projects/s42/" in listed and f"would delete {root}/environments/main/imports.tf" in listed
    assert (root / "data/projects/s42").exists(), "a dry run deletes nothing"

    run(root)
    out = capsys.readouterr().out
    assert git(root, "status", "--porcelain", "-uall") == "?? environments/test/imports.tf\n", "every tracked file as committed; only test's import blocks left"
    assert not (root / ".bootstrap/main").exists() and not (root / ".reports/main").exists() and not (root / "environments/main/imports.tf").exists()
    for line in (f"restored {root}/environments/base.tfvars.json", f"deleted {root}/data/projects/s42/ (", f"deleted {root}/data/quality_gates/strict_gate.tf",
                 f"deleted {root}/environments/main/imports.tf", f"deleted {root}/.bootstrap/main/ (", "regenerated environments/main/teams.tf",
                 "regenerated environments/test/teams.tf"):
        assert line in out, (line, out)
    assert (root / "environments/test/imports.tf").exists() and (root / ".bootstrap/test").exists(), "test's own files are test's reset"
    run(root)
    assert "kept" in capsys.readouterr().out, "nothing left but the note about base.tfvars.json"
    run(root, "test")
    assert git(root, "status", "--porcelain", "-uall") == "" and not (root / ".bootstrap/test").exists(), "both reset: the committed starter"


def test_reset_of_another_environment_leaves_the_data(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    before = git(root, "status", "--porcelain", "-uall")
    run(root, "test")
    out = capsys.readouterr().out
    assert out.count("\n") == 3 and all(f"deleted {root}/{p}" in out for p in ("environments/test/imports.tf", ".bootstrap/test/", ".reports/test/")), out
    assert not (root / "environments/test/imports.tf").exists() and (root / "data/projects/s42").exists() and (root / ".bootstrap/main").exists()
    assert git(root, "status", "--porcelain", "-uall") == before.replace("?? environments/test/imports.tf\n", "")


def test_a_state_with_resources_refuses_and_force_overrides(root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    asked: list[str] = []

    def three(cfg: Config, env: str) -> int:
        asked.append(env)
        return 3

    monkeypatch.setattr(reset, "state_resources", three)
    with pytest.raises(SystemExit, match="not reset: the state of main holds 3 resources"):
        run(root)
    assert asked == ["main"] and (root / "data/projects/s42").exists() and (root / "environments/main/imports.tf").exists(), "refused: nothing deleted"
    run(root, "main", "--force")
    assert asked == ["main"] and not (root / "data/projects/s42").exists(), "--force does not read the state"
    with pytest.raises(SystemExit, match="not an environment: environments/nope"):
        run(root, "nope")


def test_the_state_is_read_through_the_bin_script(tmp_path: Path) -> None:
    cfg = Config(root=tmp_path)
    with pytest.raises(SystemExit, match="could not read the state of main: .*bin/tofu-state"):
        reset.state_resources(cfg, "main")
    script = tmp_path / "bin/tofu-state"
    script.parent.mkdir()
    script.write_text('#!/usr/bin/env bash\n[[ $1 == main ]] && echo 12 || { echo "no backend token" >&2; exit 2; }\n')
    script.chmod(0o755)
    assert reset.state_resources(cfg, "main") == 12
    with pytest.raises(SystemExit, match="could not read the state of test .*: no backend token\n--force resets without the check"):
        reset.state_resources(cfg, "test")
