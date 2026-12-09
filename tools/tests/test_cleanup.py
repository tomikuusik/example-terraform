from pathlib import Path
from time import monotonic

import pytest

from sonar_iac import folders
from sonar_iac.cleanup import CleanupError, apply, read_rows
from sonar_iac.common import Json
from sonar_iac.folders import stale
from sonar_iac.hcl import Ref, Team, modules
from sonar_iac.projects import ROOT_MOVED, compose, moved_block, removed_block, service_tag
from sonar_iac.repository import Repository
from tools.tests.helpers import at


@pytest.fixture
def rows(repo: Path) -> list[Json]:
    """Three projects in _unowned, an application, and the decisions CSV as Excel writes it."""
    projects = repo / "data/projects"
    for d in ("_unowned", "s7"):
        (projects / d).mkdir()
    (projects / "_unowned/_team.tf").write_text('locals {\n  team = {\n    tags = ["old"]\n  }\n}\n')
    (projects / "s7/_team.tf").write_text('locals {\n  team = {\n    tags        = ["s7"]\n    group_roles = { "Team 7" = "dev" }\n  }\n}\n')
    for key in ("acme:a", "acme:b", "acme:c"):
        (projects / "_unowned" / f"{key.replace(':', '_')}.tf").write_text(
            f'module "{key.replace(":", "_")}" {{\n  key  = "{key}"\n  name = "{key[-1].upper()}"\n  tags = concat(local.team.tags, ["x"])\n}}\n')
    (repo / "data/applications/app.tf").write_text('module "app" {\n  key      = "app"\n  projects = [var.projects["acme:b"], var.projects["acme:b-api"]]\n}\n')
    decisions = repo / "d.csv"
    decisions.write_text("\ufeffkey;action;team;sof_code;reason\nacme:a;move;s7;SOF-9;x\nacme:b;delete;;;\nacme:c;;;;\n", encoding="utf-8")
    return read_rows(decisions)


@pytest.mark.parametrize("bad", [{"key": "acme:nope", "action": "keep"}, {"key": "acme:a", "action": "move", "team": "s9"},
                                 {"key": "acme:a", "action": "move", "team": "../x"}, {"key": "acme:a", "action": "decide"}])
def test_a_refused_csv_changes_nothing(repo: Path, rows: list[Json], bad: Json) -> None:
    before = sorted(str(p) for p in repo.rglob("*"))
    with pytest.raises(CleanupError):
        apply([*rows, bad], at(repo))
    assert sorted(str(p) for p in repo.rglob("*")) == before, "a refused CSV changes nothing"


def test_apply(repo: Path, rows: list[Json]) -> None:
    projects = repo / "data/projects"
    done, deleted = apply(rows, at(repo))
    m = modules(projects / "s7")["acme_a"]
    assert m["tags"] == '${concat(local.team.tags, ["old", "x", "service-7", "sof-sof-9"])}', "old team's taken in, the new team's composed: " + m["tags"]
    assert m["group_roles"] == "${local.team.group_roles}" and m["name"] == "A"
    assert (repo / "environments/prod" / ROOT_MOVED).read_text() == moved_block("module.team__unowned.module.acme_a", "module.team_s7.module.acme_a")
    assert not (projects / "_unowned/acme_a.tf").exists() and not (projects / "_unowned/acme_b.tf").exists()
    assert (projects / "_unowned/acme_c.tf").exists(), "empty action = keep"
    assert modules(repo / "data/applications")["app"]["projects"] == ['${var.projects["acme:b-api"]}'], "views edited, a longer sibling stays"
    assert [d["key"] for d in deleted] == ["acme:b"] and deleted[0]["name"] == "B", deleted
    assert (projects / "_unowned/moved.tf").read_text() == removed_block("module.acme_b"), "forgotten, not destroyed"
    assert len(done) == 2, done
    assert not stale(at(repo)), "generated files follow"


def test_compose() -> None:
    team = {"exclude_standard_groups": ["A", "B"], "group_roles": {"T": "dev"}, "visibility": "public"}
    assert compose("exclude_standard_groups", ["A", "B"], team) == Ref("local.team.exclude_standard_groups"), "nothing repeated"
    assert compose("exclude_standard_groups", ["A", "C"], team) == Team("concat", "exclude_standard_groups", ["C"])
    assert compose("group_roles", {"T": "dev", "U": "x"}, team) == Team("merge", "group_roles", {"U": "x"})
    assert compose("group_roles", {"T": "admin"}, team) == Team("merge", "group_roles", {"T": "admin"}), "an override stays"
    assert compose("visibility", "public", team) == Ref("local.team.visibility") and compose("visibility", "private", team) == "private"


def test_service_tag() -> None:
    attrs: dict[str, object] = {"tags": ["service-1", "x"]}
    service_tag(attrs, "s10")
    assert attrs["tags"] == ["x", "service-10"], attrs
    service_tag(attrs, "team_x")
    assert attrs["tags"] == ["x", "service-10"], "only s<N> folders are services"


def test_many_moves_regenerate_the_folders_once(repo: Path, rows: list[Json], monkeypatch: pytest.MonkeyPatch) -> None:
    unowned = repo / "data/projects/_unowned"
    many = [{"key": f"acme:m{n}", "action": "move", "team": "s7"} for n in range(200)]
    for r in many:
        (unowned / f"{r['key'].replace(':', '_')}.tf").write_text(f'module "{r["key"].replace(":", "_")}" {{\n  key = "{r["key"]}"\n}}\n')
    calls = []
    original = folders.update

    def counted(repo: Repository) -> list[str]:
        calls.append(1)
        return original(repo)

    monkeypatch.setattr(folders, "update", counted)
    start = monotonic()
    done, _ = apply(many, at(repo))
    assert len(done) == 200 and len(calls) == 1 and monotonic() - start < 5, (len(calls), monotonic() - start)
    assert (repo / "environments/prod" / ROOT_MOVED).read_text().count("moved {") == 200


def test_a_move_drops_the_old_teams_service_tag(repo: Path, rows: list[Json]) -> None:
    projects = repo / "data/projects"
    (projects / "_unowned/_team.tf").write_text('locals {\n  team = {\n    tags = ["old", "service-3"]\n  }\n}\n')
    apply(rows, at(repo))
    assert modules(projects / "s7")["acme_a"]["tags"] == '${concat(local.team.tags, ["old", "x", "service-7", "sof-sof-9"])}'
