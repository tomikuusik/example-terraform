import tempfile
from pathlib import Path

import yaml

from tools.cleanup import CleanupError, apply, read_rows


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp)
        projects = data / "projects"
        for team in ("_unowned", "s7"):
            (projects / team).mkdir(parents=True)
        (data / "applications").mkdir(parents=True)
        for key in ("acme:a", "acme:b", "acme:c"):
            (projects / "_unowned" / f"{key.replace(':', '_')}.yaml").write_text(f"key: {key}\nname: {key[-1].upper()}\n")
        app = data / "applications/app.yaml"
        app.write_text("name: App\nprojects:\n  - acme:b\n  - acme:b-api\n")
        decisions = data / "d.csv"
        decisions.write_text("﻿key;action;team;sof_code;reason\nacme:a;move;s7;SOF-9;x\nacme:b;delete;;;\nacme:c;;;;\n", encoding="utf-8")
        rows = read_rows(decisions)

        for bad in ({"key": "acme:nope", "action": "keep"}, {"key": "acme:a", "action": "move", "team": "s9"},
                    {"key": "acme:a", "action": "move", "team": "../x"}, {"key": "acme:a", "action": "decide"}):
            try:
                apply([*rows, bad], projects)
            except CleanupError:
                continue
            raise AssertionError(f"should have failed: {bad}")
        assert len(list(projects.glob("*/*.yaml"))) == 3, "a refused CSV changes nothing"
        flow = data / "applications/flow.yaml"
        flow.write_text("name: Flow\nprojects: [acme:c]\n")
        try:
            apply([rows[1], {"key": "acme:c", "action": "delete"}], projects)  # acme:b first, then acme:c in a flow list
        except CleanupError as e:
            assert "flow style" in str(e), e
        else:
            raise AssertionError("a view that cannot be edited refuses the CSV")
        assert len(list(projects.glob("*/*.yaml"))) == 3 and "acme:b" in app.read_text(), "nothing written, not even the rows before"
        flow.unlink()

        done, deleted = apply(rows, projects)
        moved = projects / "s7/acme_a.yaml"
        assert yaml.safe_load(moved.read_text()) == {"key": "acme:a", "name": "A", "service_id": "7", "sof_code": "SOF-9"}, moved.read_text()
        assert not (projects / "_unowned/acme_a.yaml").exists() and not (projects / "_unowned/acme_b.yaml").exists()
        assert (projects / "_unowned/acme_c.yaml").exists(), "empty action = keep"
        assert yaml.safe_load(app.read_text())["projects"] == ["acme:b-api"], "views edited, a longer sibling stays"
        assert [d["key"] for d in deleted] == ["acme:b"] and deleted[0]["name"] == "B" and "state rm" in deleted[0]["state_rm"], deleted
        assert len(done) == 2, done


if __name__ == "__main__":
    main()
