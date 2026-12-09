"""SQ-159: generate --into <env> onboards an environment into its own team folders from its own raw data, and every
generate writes the environment's catch-all map."""

import json
from pathlib import Path

import pytest
from sonar_iac_bootstrap import cli
from sonar_iac_bootstrap.workspace import Workspace

from bootstrap.tests import fakes
from bootstrap.tests.fakes import proj
from sonar_iac.common import Json
from sonar_iac.config import Config

DOCS = [{"id": "T1", "name": "Docs", "type": "custom", "url": "https://docs.test.example"}]


def put(root: Path, env: str, snap: Json) -> None:
    raw = Workspace.of(Config(root=root), env).snapshot
    raw.mkdir(parents=True, exist_ok=True)
    for name, data in snap.items():
        (raw / name).write_text(json.dumps(data))


def own_snapshot() -> Json:
    """test's own instance: org:one under another name and with its own link, two projects prod lacks, and a gate data/ lacks."""
    snap = fakes.snapshot()
    snap["quality_gates.json"].append({"name": "Test Gate", "conditions": [], "groups": [], "users": []})
    snap["projects.json"] = [proj("org:one", name="One on test", quality_gate={"name": "Strict Gate", "default": False}, links=DOCS),
                             proj("test:only", visibility="public"), proj("test:gated", quality_gate={"name": "Test Gate", "default": False})]
    return snap


@pytest.fixture
def root(tmp_path: Path, snap: Json, props: Json) -> Path:
    """prod fetched and matched, its platform generated (ONBOARD=none); test fetched."""
    for env in ("prod", "test"):
        (tmp_path / "environments" / env).mkdir(parents=True)
    put(tmp_path, "prod", snap)
    put(tmp_path, "test", own_snapshot())
    ws = Workspace.of(Config(root=tmp_path))
    ws.project_properties.parent.mkdir(parents=True)
    ws.project_properties.write_text(json.dumps(props))
    run(tmp_path, "generate-config", "--onboard", "none")
    return tmp_path


def run(root: Path, *argv: str) -> None:
    cli.main(["--root", str(root), *argv])


def into(root: Path, onboard: str) -> str:
    """generate --into test with ONBOARD: test's imports.tf."""
    run(root, "generate-config", "--into", "test", "--onboard", onboard)
    run(root, "generate-imports", "--env", "test")
    return (root / "environments/test/imports.tf").read_text()


def keys(root: Path, env: str) -> Json:
    run(root, "generate-unmanaged", "--env", env)
    return json.loads((root / f"environments/{env}/unmanaged.auto.tfvars.json").read_text())["unmanaged"]


def test_into_writes_the_environments_own_folders_from_its_own_snapshot(root: Path) -> None:
    imports = into(root, "s42")
    one = (root / "environments/test/projects/s42/org_one.tf").read_text()
    assert '  name         = "One on test"' in one and '  source       = "../../../../modules/project"' in one, one
    assert "  quality_gate = var.gates.strict_gate.name" in one, "the gate of data/, by its module"
    assert not list((root / "data/projects").glob("*/*.tf")) and not (root / "environments/test/projects/s42/org_two.tf").exists(), "prod's data and projects untouched"
    assert (root / "environments/test/projects/s42/outputs.tf").exists(), "the folder's generated files"
    assert 'to = module.team_s42.module.org_one.sonarqube_project.this\n  id = "org:one?retrieve_badge_token=false"' in imports
    assert 'to = module.team_s42.module.org_one.sonarqube_project_links.this["Docs"]\n  id = "T1/org:one"' in imports, "IDs from test's snapshot"
    assert "to = module.gates.module.strict_gate.sonarqube_qualitygate.this" in imports, "the shared objects are adopted as before"

    imports = into(root, "_unowned")
    assert "module.team_s42.module.org_one.sonarqube_project.this" in imports and "module.team__unowned.module.test_only.sonarqube_project.this" in imports, \
        "a second staged run keeps the first's imports"
    assert not (root / "environments/test/projects/_unowned/test_gated.tf").exists()
    report = (root / ".bootstrap/test/reports/config.md").read_text()
    assert "- test:gated: gate 'Test Gate' not in data/" in report, report


def test_a_team_in_data_is_not_written_into_the_environment(root: Path) -> None:
    run(root, "generate-config", "--onboard", "org:two")
    into(root, "s42")
    assert not (root / "environments/test/projects/s42").exists()
    assert "- org:one: team s42 is in data/projects: add the project there" in (root / ".bootstrap/test/reports/config.md").read_text()
    with pytest.raises(SystemExit, match="--into prod: the main environment's projects go to data/projects"):
        run(root, "generate-config", "--into", "prod")


def test_the_catch_all_map_lists_exactly_the_undefined_projects(root: Path, snap: Json) -> None:
    every = sorted(p["key"] for p in snap["projects.json"])
    assert list(keys(root, "prod")) == every, "ONBOARD=none: every project, keys sorted"
    assert keys(root, "test") == {"org:one": {"name": "One on test", "visibility": "private"}, "test:gated": {"name": "test:gated", "visibility": "private"},
                                  "test:only": {"name": "test:only", "visibility": "public"}}, "name and visibility from the environment's own fetch"

    run(root, "generate-config", "--onboard", "s42")
    assert list(keys(root, "prod")) == [k for k in every if k not in ("org:one", "org:two")], "shrinks after an onboarding"
    assert list(keys(root, "test")) == ["test:gated", "test:only"], "data/projects defines org:one for test too"
    into(root, "_unowned")
    assert list(keys(root, "test")) == ["test:gated"], "and the environment's own folders"

    run(root, "reset", "test", "--force")
    assert not (root / "environments/test/unmanaged.auto.tfvars.json").exists() and not list((root / "environments/test/projects").glob("*/")), "reset clears both"
