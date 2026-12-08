import tempfile
from pathlib import Path

from tools.cleanup import CleanupError, apply, read_rows
from tools.folders import stale
from tools.lib.hcl import Ref, Team, modules
from tools.lib.projects import ROOT_MOVED, compose, moved_block, service_tag


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        projects = root / "data/projects"
        for d in ("data/projects/_unowned", "data/projects/s7", "data/applications", "environments/main"):
            (root / d).mkdir(parents=True)
        (projects / "_unowned/_team.tf").write_text('locals {\n  team = {\n    tags = ["old"]\n  }\n}\n')
        (projects / "s7/_team.tf").write_text('locals {\n  team = {\n    tags        = ["s7"]\n    group_roles = { "Team 7" = "dev" }\n  }\n}\n')
        for key in ("acme:a", "acme:b", "acme:c"):
            (projects / "_unowned" / f"{key.replace(':', '_')}.tf").write_text(
                f'module "{key.replace(":", "_")}" {{\n  key  = "{key}"\n  name = "{key[-1].upper()}"\n  tags = concat(local.team.tags, ["x"])\n}}\n')
        app = root / "data/applications/app.tf"
        app.write_text('module "app" {\n  key      = "app"\n  projects = [var.projects["acme:b"], var.projects["acme:b-api"]]\n}\n')
        decisions = root / "d.csv"
        decisions.write_text("﻿key;action;team;sof_code;reason\nacme:a;move;s7;SOF-9;x\nacme:b;delete;;;\nacme:c;;;;\n", encoding="utf-8")
        rows = read_rows(decisions)

        before = sorted(str(p) for p in root.rglob("*"))
        for bad in ({"key": "acme:nope", "action": "keep"}, {"key": "acme:a", "action": "move", "team": "s9"},
                    {"key": "acme:a", "action": "move", "team": "../x"}, {"key": "acme:a", "action": "decide"}):
            try:
                apply([*rows, bad], root)
            except CleanupError:
                continue
            raise AssertionError(f"should have failed: {bad}")
        assert sorted(str(p) for p in root.rglob("*")) == before, "a refused CSV changes nothing"

        done, deleted = apply(rows, root)
        m = modules(projects / "s7")["acme_a"]
        assert m["tags"] == '${concat(local.team.tags, ["old", "x", "service-7", "sof-sof-9"])}', "old team's taken in, the new team's composed: " + m["tags"]
        assert m["group_roles"] == "${local.team.group_roles}" and m["name"] == "A"
        assert (root / "environments/main" / ROOT_MOVED).read_text() == moved_block("module.team__unowned.module.acme_a", "module.team_s7.module.acme_a")
        assert not (projects / "_unowned/acme_a.tf").exists() and not (projects / "_unowned/acme_b.tf").exists()
        assert (projects / "_unowned/acme_c.tf").exists(), "empty action = keep"
        assert modules(root / "data/applications")["app"]["projects"] == ['${var.projects["acme:b-api"]}'], "views edited, a longer sibling stays"
        assert [d["key"] for d in deleted] == ["acme:b"] and deleted[0]["name"] == "B", deleted
        assert deleted[0]["state_rm"].endswith("state rm 'module.team__unowned.module.acme_b'"), deleted
        assert len(done) == 2, done
        assert not stale(root), "generated files follow"

    team = {"exclude_standard_groups": ["A", "B"], "group_roles": {"T": "dev"}, "visibility": "public"}
    assert compose("exclude_standard_groups", ["A", "B"], team) == Ref("local.team.exclude_standard_groups"), "nothing repeated"
    assert compose("exclude_standard_groups", ["A", "C"], team) == Team("concat", "exclude_standard_groups", ["C"])
    assert compose("group_roles", {"T": "dev", "U": "x"}, team) == Team("merge", "group_roles", {"U": "x"})
    assert compose("group_roles", {"T": "admin"}, team) == Team("merge", "group_roles", {"T": "admin"}), "an override stays"
    assert compose("visibility", "public", team) == Ref("local.team.visibility") and compose("visibility", "private", team) == "private"
    attrs: dict[str, object] = {"tags": ["service-1", "x"]}
    service_tag(attrs, "s10")
    assert attrs["tags"] == ["x", "service-10"], attrs
    service_tag(attrs, "team_x")
    assert attrs["tags"] == ["x", "service-10"], "only s<N> folders are services"


if __name__ == "__main__":
    main()
