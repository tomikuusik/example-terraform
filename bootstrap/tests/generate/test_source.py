"""SQ-167: the bootstrap's source environment is a setting. With source_environment test, test's run writes data/
(platform, gates, profiles), its own host and its projects into its own team folders; prod is then only adopted."""

import json
from pathlib import Path

import pytest
from sonar_iac_bootstrap import cli
from sonar_iac_bootstrap.workspace import Workspace

from sonar_iac.common import Json
from sonar_iac.config import Config


@pytest.fixture
def root(tmp_path: Path, snap: Json, props: Json) -> Path:
    """prod and test, both fetched; test matched; the settings name test as the source."""
    cfg = Config(root=tmp_path)
    for env in ("prod", "test"):
        (tmp_path / "environments" / env).mkdir(parents=True)
        raw = Workspace.of(cfg, env).snapshot
        raw.mkdir(parents=True)
        for name, data in snap.items():
            (raw / name).write_text(json.dumps(data))
    ws = Workspace.of(cfg, "test")
    ws.project_properties.parent.mkdir(parents=True)
    ws.project_properties.write_text(json.dumps(props))
    (tmp_path / "s.yaml").write_text("source_environment: test\n")
    return tmp_path


def run(root: Path, *argv: str) -> None:
    cli.main(["--root", str(root), *argv, "--settings", str(root / "s.yaml")])


def test_test_as_the_source_writes_data_and_its_own_folders(root: Path, snap: Json) -> None:
    with pytest.raises(SystemExit, match="no model at .*/.bootstrap/test/derived/model.json.*bootstrap test first"):
        run(root, "generate-imports", "--env", "prod")

    run(root, "generate-config")
    assert (root / "data/quality_gates/strict_gate.tf").exists() and (root / "environments/test/terraform.auto.tfvars.json").exists()
    assert (root / "environments/test/projects/s42/org_one.tf").exists() and not list((root / "data/projects").glob("*/*.tf")), \
        "the source's projects go to its own folders, never data/projects"
    assert json.loads((root / "environments/test/terraform.auto.tfvars.json").read_text())["sonar_host"] == "https://sq.internal:9000", "its own host"
    assert not (root / "environments/prod/terraform.auto.tfvars.json").exists()
    with pytest.raises(SystemExit, match="--into test: test is the bootstrap's source"):
        run(root, "generate-config", "--into", "test")

    run(root, "generate-imports", "--env", "test")
    test = (root / "environments/test/imports.tf").read_text()
    assert "to = module.gates.module.strict_gate.sonarqube_qualitygate.this" in test and "to = module.team_s42.module.org_one.sonarqube_project.this" in test

    run(root, "generate-imports", "--env", "prod")
    prod = (root / "environments/prod/imports.tf").read_text()
    assert "to = module.gates.module.strict_gate.sonarqube_qualitygate.this" in prod and "module.platform." in prod, "the shared objects are adopted"
    assert "module.team_" not in prod, "test's own projects are not prod's"
    cli.main(["--root", str(root), "generate-unmanaged", "--env", "prod"])
    unmanaged = json.loads((root / "environments/prod/unmanaged.auto.tfvars.json").read_text())["unmanaged"]
    assert sorted(unmanaged) == sorted(p["key"] for p in snap["projects.json"]), "every prod project in its catch-all"


def test_a_second_source_run_keeps_the_record_of_both_parts(root: Path) -> None:
    run(root, "generate-config", "--force")
    run(root, "generate-config", "--force")
    written = json.loads(Workspace.of(Config(root=root), "test").written.read_text())
    assert written["platform"] and any(p.startswith("data/quality_gates/") for p in written["paths"]) \
        and any(p.startswith("data/projects/s42/") for p in written["paths"]), written


def test_the_source_must_be_an_environment(root: Path) -> None:
    (root / "s.yaml").write_text("source_environment: stage\n")
    with pytest.raises(SystemExit, match="not an environment: environments/stage"):
        run(root, "generate-config")


def test_reset_of_the_source_resets_data(root: Path) -> None:
    run(root, "generate-config")
    run(root, "reset", "prod", "--force")
    assert (root / "data/quality_gates/strict_gate.tf").exists(), "prod is not the source: data/ stays"
    run(root, "reset", "test", "--force")
    assert not (root / "data/quality_gates/strict_gate.tf").exists() and not (root / "environments/test/projects/s42").exists()


def test_prod_after_test_gets_its_own_host_and_keeps_its_other_values(root: Path, snap: Json) -> None:
    """SQ-168, SQ-185: prod is not the source: its generate writes the source's platform data, its own values over it, and its own host and URLs from its own fetch."""
    inst = snap["instance.json"] | {"host": "https://prod.internal",
                                    "settings": [{"key": "sonar.core.serverBaseURL", "value": "https://sq.prod.example"}, {"key": "sonar.a", "value": "2"}]}
    (Workspace.of(Config(root=root), "prod").snapshot / "instance.json").write_text(json.dumps(inst))
    own = root / "environments/prod/terraform.auto.tfvars.json"
    before = {"standard_tags": ["a"], "settings": {"sonar.lf.logoUrl": "https://logo", "sonar.x": "1"}}
    own.write_text(json.dumps(before))
    run(root, "generate-config")
    run(root, "generate-imports", "--env", "prod")
    after, test = json.loads(own.read_text()), json.loads((root / "environments/test/terraform.auto.tfvars.json").read_text())
    assert (after["standard_tags"], after["sonar_host"]) == (["a"], "https://prod.internal"), "its own values and host"
    assert after["settings"] == {k: v for k, v in test["settings"].items() if k != "sonar.core.serverBaseURL"} | {
        "sonar.lf.logoUrl": "https://logo", "sonar.x": "1", "sonar.core.serverBaseURL": "https://sq.prod.example"}, "the source's settings but its URL"
    assert after["permission_sets"] == test["permission_sets"], "the source's platform data"
    assert json.loads((root / "environments/test/terraform.auto.tfvars.json").read_text())["sonar_host"] == "https://sq.internal:9000", "test keeps its own"
    run(root, "reset", "prod", "--force")
    assert json.loads(own.read_text()) == before, "reset puts prod's file back"


def test_a_team_onboarded_after_the_catch_all_moves_out_of_it(root: Path) -> None:
    """SQ-170: ONBOARD=none, the catch-all adopted, then ONBOARD=s42: the project moves, it gets no import."""
    run(root, "generate-config", "--onboard", "none")
    cli.main(["--root", str(root), "generate-unmanaged", "--env", "test"])
    assert "org:one" in json.loads((root / "environments/test/unmanaged.auto.tfvars.json").read_text())["unmanaged"]
    run(root, "generate-config", "--onboard", "s42")
    run(root, "generate-imports", "--env", "test")
    assert "org:one" not in json.loads((root / "environments/test/unmanaged.auto.tfvars.json").read_text())["unmanaged"]
    moved = (root / "environments/test/moved_unmanaged.tf").read_text()
    assert 'moved {\n  from = module.unmanaged.sonarqube_project.this["org:one"]\n  to   = module.team_s42.module.org_one.sonarqube_project.this\n}\n' in moved, moved
    imports = (root / "environments/test/imports.tf").read_text()
    assert "to = module.team_s42.module.org_one.sonarqube_project.this\n" not in imports, "in the state already, through the move"
    assert "to = module.team_s42.module.org_one." in imports, "the rest of the project is adopted"


def test_a_view_over_the_sources_own_projects_goes_to_its_own_folder(root: Path) -> None:
    """SQ-171: app names org:one, which is code only in test's own folders: test's own applications/, never data/."""
    (root / "environments/test/teams.tf").write_text("")
    run(root, "generate-config", "--onboard", "none")
    assert not (root / "environments/test/applications").exists() and not (root / "data/applications/app.tf").exists(), "org:one is no code yet"
    run(root, "generate-config", "--onboard", "s42")
    app = (root / "environments/test/applications/app.tf").read_text()
    assert '  source     = "../../../modules/application"\n' in app and '[var.projects["org:one"]]' in app, app
    assert not (root / "data/applications/app.tf").exists()
    assert 'module "own_applications" {\n  source   = "./applications"\n  projects = local.view_projects\n}\n' in (root / "environments/test/teams.tf").read_text()
    run(root, "generate-imports", "--env", "test")
    assert 'to = module.own_applications.module.app.sonarqube_application.this\n  id = "app"' in (root / "environments/test/imports.tf").read_text()
    run(root, "reset", "test", "--force")
    assert not (root / "environments/test/applications").exists() and "own_applications" not in (root / "environments/test/teams.tf").read_text()
