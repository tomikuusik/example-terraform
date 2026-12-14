from datetime import datetime, timezone
from pathlib import Path

from sonar_iac_bootstrap.generate.config.hcl import Layout, render
from sonar_iac_bootstrap.generate.config.onboarding import Choice, Onboarding
from sonar_iac_bootstrap.generate.config.permissions import PermissionSets
from sonar_iac_bootstrap.generate.config.placement import Placement
from sonar_iac_bootstrap.generate.config.run import Generated
from sonar_iac_bootstrap.generate.config.teams import TeamFactoring
from sonar_iac_bootstrap.generate.config.write import Writer
from sonar_iac_bootstrap.lib.snapshot import Snapshot
from sonar_iac_bootstrap.settings import Settings
from sonar_iac_bootstrap.workspace import Workspace

from bootstrap.tests.fakes import generate, proj
from sonar_iac.common import Json
from sonar_iac.config import Config

NOW = datetime(2026, 11, 18, tzinfo=timezone.utc)


def test_placement() -> None:
    place = Placement(Settings(), {"a": {"service_id": "4 2"}, "b": {}, "c": {"conflict": "two repositories", "service_id": "1"}}, NOW)
    assert place.of(proj("a")) == ("s4_2", "") and place.of(proj("b")) == ("_unowned", "GitHub repository has no service_id")
    assert place.of(proj("c")) == ("_conflict", "two repositories") and place.of(proj("d"))[0] == "_unowned"
    assert place.of(proj("a", lastAnalysisDate=None)) == ("_cleanup", "never analyzed"), "a stale project is a cleanup candidate even if owned"
    assert place.of(proj("a", lastAnalysisDate="2026-01-01T00:00:00+0000")) == ("_cleanup", "last analysis 2026-01-01 (321 days before the fetch)")


def test_onboarding_choices() -> None:
    assert Onboarding().choose("k", "s1") is Choice.WRITE, "no ONBOARD, nothing on disk: everything"
    staged = Onboarding({"on:disk": ("s1", "on_disk")}, {"s2", "a:key"}, force=False)
    assert [staged.choose(*x) for x in (("on:disk", "s1"), ("a:key", "s9"), ("x", "s2"), ("y", "s3"))] == [Choice.KEEP, Choice.WRITE, Choice.WRITE, Choice.WAIT]
    assert staged.folder_of("on:disk") == "s1" and staged.folder_of("x") is None
    assert staged.joins("s1") and not staged.joins("s2") and staged.unknown({"s2"}) == ["a:key"]
    members: list[Json] = [{"key": "on-disk"}, {"key": "on.disk"}]
    staged.name_members("s1", members)
    assert [m["module"] for m in members] == ["on_disk_2", "on_disk_3"], "a module name the folder does not use"
    forgotten = Onboarding(removed={"s1": {"p"}})
    members = [{"key": "p"}, {"key": "q"}]
    forgotten.name_members("s1", members)
    assert [m.get("module") for m in members] == ["p_2", None], "SQ-155: a removed block keeps its name taken"
    forced = Onboarding({"on:disk": ("s1", "on_disk")}, set(), force=True)
    assert forced.choose("on:disk", "s1") is Choice.WRITE and forced.choose("x", "s1") is Choice.WAIT and not forced.joins("s1")


def test_onboarding_from_disk(tmp_path: Path) -> None:
    (tmp_path / "data/projects/s2").mkdir(parents=True)
    (tmp_path / "data/projects/s2/moved.tf").write_text("removed {\n  from = module.p\n  lifecycle {\n    destroy = false\n  }\n}\n")
    from sonar_iac.repository import ProjectStore
    (tmp_path / "data/projects/s1").mkdir(parents=True)
    (tmp_path / "data/projects/s1/a_b.tf").write_text('module "a_b_2" {\n  key = "a:b"\n}\n')
    store = ProjectStore(Config(root=tmp_path))
    assert Onboarding.from_disk(store, "s1, a:c  s2", False) == Onboarding({"a:b": ("s1", "a_b_2")}, {"s1", "a:c", "s2"}, False, {"s2": {"p"}})
    assert Onboarding.from_disk(store, " none ", True).onboard == set() and Onboarding.from_disk(store, None, True).onboard is None


def test_team_factoring_and_permission_sets() -> None:
    teams = TeamFactoring(Settings())
    members: list[Json] = [{"key": "a", "tags": ["x", "y"], "quality_gate": "g", "group_roles": {"G": "dev", "H": "dev"}},
                           {"key": "b", "tags": ["x"], "quality_gate": "g", "group_roles": {"G": "dev"}}]
    assert teams.applies("s1", members, joins=False) and not teams.applies("_unowned", members, False) and not teams.applies("s1", members, joins=True)
    assert not teams.applies("s1", members[:1], False), "min_projects_for_team_defaults"
    assert teams.factor(members) == {"quality_gate": "g", "group_roles": {"G": "dev"}, "tags": ["x"]}
    assert members == [{"key": "a", "tags": ["y"], "group_roles": {"H": "dev"}}, {"key": "b"}], "the shared values leave the projects"
    sets = PermissionSets({"reader": ["user", "codeviewer"]})
    assert sets.name(["codeviewer", "user", "architectureadmin"]) == "reader" and sets.name(["scan"]) == "set-scan" and "set-scan" in sets.sets


def test_snapshot_lookups() -> None:
    snap = Snapshot({"instance.json": {"fetched_at": "2026-11-18T00:00:00+00:00", "settings": [{"key": "a"}, {"key": "b", "inherited": True}]},
                     "projects.json": [{"key": "k"}], "alm.json": {"github": [{"key": "gh"}], "gitlab": [{"key": "gl"}]}})
    assert (snap.now, snap.settings, set(snap.projects), snap.alm, snap.views) == (NOW, {"a"}, {"k"}, {"gh", "gl"}, set())
    assert snap["projects.json"] == [{"key": "k"}] and snap.get("unreadable.json", []) == []


def test_the_writer_follows_the_configured_folders(snap: Json, props: Json, tmp_path: Path) -> None:
    report, tfvars, model = generate(snap, props)
    cfg = Config(root=tmp_path, data_dir=Path("sonar/data"), modules_dir=Path("lib"), environments_dir=Path("envs"), main_environment="prod",
                 bootstrap_dir=Path("work"))
    assert Layout.of(cfg) == Layout("sonar/data", "lib", "envs/prod")
    Writer(cfg, Workspace.of(cfg)).write(Generated(model, tfvars, report), tmp_path / "r.md", force=False)
    read = lambda rel: (tmp_path / rel).read_text()
    assert '  source = "../../../lib/gate"\n' in read("sonar/data/quality_gates/strict_gate.tf")
    assert '  source       = "../../../../lib/project"\n' in read("sonar/data/projects/s42/org_one.tf")
    assert '  source = "../../lib/platform"\n' in read("envs/prod/main.tf") and 'source = "../../sonar/data/quality_gates"' in read("envs/prod/main.tf")
    assert 'source      = "../../sonar/data/projects/s42"' in read("envs/prod/teams.tf")
    assert (tmp_path / "envs/prod/terraform.auto.tfvars.json").exists() and (tmp_path / "work/prod/derived/model.json").exists() and not (tmp_path / "data").exists()
    assert render(model)["data/quality_gates/strict_gate.tf"].startswith('module "strict_gate" {\n  source = "../../modules/gate"\n'), "the default layout"
