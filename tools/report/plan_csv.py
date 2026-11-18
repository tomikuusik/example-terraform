"""Turn a plan JSON into a CSV (one row per resource) to review in Excel / LibreOffice:
what is imported, moved, created, updated, replaced or deleted. Offline - reads the plan JSON
you produced yourself (`tofu show -json plan.tfplan > plan.json`).

  uv run python -m tools.report.plan_csv                       # environments/main/plan.json -> .bootstrap/reports/plan.csv
  uv run python -m tools.report.plan_csv --plan x.json --out x.csv
  uv run python -m tools.report.plan_csv --self-test

Columns: change (e.g. "import", "move, update", "replace"), address, module, type, key, project,
import_id, moved_from, changed (attribute NAMES only - values may be secret and are never
written), replace_because (attributes that force the replacement), reason.
Rows are sorted with the risky ones first: delete, replace, create, update, then the rest.
"""

import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path

from tools.lib.common import keep_history

# ---------------------------------------------------------------- config (CLI flags override)
CONFIG = {
    "plan": "environments/main/plan.json",
    "out": ".bootstrap/reports/plan.csv",
}
ORDER = ["delete", "replace", "create", "update", "import", "move", "read", "no-op"]
COLUMNS = ["change", "address", "module", "type", "key", "project", "import_id", "moved_from", "changed", "replace_because", "reason"]


def action(actions: list[str]) -> str:
    if set(actions) == {"delete", "create"}:
        return "replace"
    return actions[0] if len(actions) == 1 else "+".join(actions)


def changed_attributes(change: dict) -> list[str]:
    before, after, unknown = change.get("before") or {}, change.get("after") or {}, change.get("after_unknown") or {}
    if not before or not after:  # create / delete: everything changes, nothing to compare
        return []
    return sorted(k for k in set(before) | set(after) | set(unknown) if before.get(k) != after.get(k) or unknown.get(k) is True)


def row(rc: dict) -> dict:
    ch = rc["change"]
    act = action(ch["actions"])
    parts = (["import"] if ch.get("importing") else []) + (["move"] if rc.get("previous_address") else []) + ([] if act == "no-op" else [act])
    key = re.search(r'\[("(?:[^"\\]|\\.)*"|\d+)\]$', rc["address"])
    after, before = ch.get("after") or {}, ch.get("before") or {}
    project = next((v.get(a) for v in (after, before) for a in ("project", "project_key", "projectkey") if isinstance(v.get(a), str)), "")
    return {
        "change": ", ".join(parts) or "no-op",
        "address": rc["address"],
        "module": rc.get("module_address", ""),
        "type": rc["type"],
        "key": json.loads(key[1]) if key and key[1].startswith('"') else (key[1] if key else ""),
        "project": project,
        "import_id": (ch.get("importing") or {}).get("id", ""),
        "moved_from": rc.get("previous_address", ""),
        "changed": "; ".join(changed_attributes(ch)) if act in ("update", "replace") else "",
        "replace_because": "; ".join(".".join(map(str, p)) for p in rc.get("replace_paths") or []),
        "reason": rc.get("action_reason", ""),
    }


def rows(plan: dict) -> list[dict]:
    out = [row(rc) for rc in plan.get("resource_changes", []) if rc.get("mode") == "managed"]
    rank = lambda r: min((ORDER.index(p) for p in r["change"].split(", ") if p in ORDER), default=len(ORDER))  # noqa: E731
    return sorted(out, key=lambda r: (rank(r), r["address"]))


def write_csv(data: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as f:  # BOM: Excel opens UTF-8 correctly
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(data)


def summary(data: list[dict]) -> str:
    counts = Counter(p for r in data for p in r["change"].split(", "))
    return ", ".join(f"{counts[k]} {k}" for k in ORDER if counts[k])


def self_test() -> None:
    import tempfile
    rc = lambda addr, acts, **kw: {"mode": "managed", "address": addr, "type": addr.split(".")[-2].split("[")[0],  # noqa: E731
                                    "change": {"actions": acts, **kw.pop("change", {})}, **kw}
    plan = {"resource_changes": [
        rc('module.p["A:x"].sonarqube_project.this', ["no-op"], module_address='module.p["A:x"]',
           change={"importing": {"id": "A:x"}, "before": {"project": "A:x"}, "after": {"project": "A:x"}}),
        rc('module.p["A:x"].sonarqube_project_links.this["Docs"]', ["update"],
           change={"importing": {"id": "L1/A:x"}, "before": {"project_key": "A:x", "url": "a"}, "after": {"project_key": "A:x", "url": "b"}}),
        rc("sonarqube_qualitygate.this[\"g\"]", ["delete", "create"], replace_paths=[["name"]], action_reason="replace_because_cannot_update",
           change={"before": {"name": "a", "secret": "s"}, "after": {"name": "b", "secret": "s"}}),
        rc("sonarqube_setting.this[\"k\"]", ["delete"], change={"before": {"key": "k"}}),
        rc("sonarqube_rule.this[\"r\"]", ["create"], change={"after": {"custom_key": "r"}}),
        rc("sonarqube_rule.this[\"m\"]", ["no-op"], previous_address="sonarqube_rule.old[\"m\"]"),
        {"mode": "data", "address": "data.x.y", "type": "x", "change": {"actions": ["read"]}},
    ]}
    data = rows(plan)
    assert [r["change"] for r in data] == ["delete", "replace", "create", "import, update", "import", "move"], [r["change"] for r in data]
    rep = data[1]
    assert rep["changed"] == "name" and rep["replace_because"] == "name" and rep["reason"] == "replace_because_cannot_update", rep
    upd = data[3]
    assert upd["changed"] == "url" and upd["import_id"] == "L1/A:x" and upd["key"] == "Docs" and upd["project"] == "A:x", upd
    assert data[4]["module"] == 'module.p["A:x"]' and data[5]["moved_from"] == 'sonarqube_rule.old["m"]'
    assert summary(data) == "1 delete, 1 replace, 1 create, 1 update, 2 import, 1 move", summary(data)
    with tempfile.TemporaryDirectory() as tmp:
        write_csv(data, Path(tmp, "p.csv"))
        text = Path(tmp, "p.csv").read_text(encoding="utf-8-sig")
        assert text.splitlines()[0] == ",".join(COLUMNS) and ",s," not in text and ",b," not in text, "attribute values are never written"
    print("self-test ok")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--plan", default=CONFIG["plan"], help="plan JSON (default: %(default)s)")
    p.add_argument("--out", default=CONFIG["out"], help="CSV file (default: %(default)s)")
    p.add_argument("--self-test", action="store_true", help="run built-in checks and exit")
    args = p.parse_args()
    if args.self_test:
        return self_test()
    data = rows(json.loads(Path(args.plan).read_text()))
    write_csv(data, Path(args.out))
    keep_history(Path(args.out))
    print(f"{len(data)} resources: {summary(data)}")
    print(f"-> {args.out}")


if __name__ == "__main__":
    main()
