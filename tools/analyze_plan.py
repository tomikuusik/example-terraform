"""Explain an OpenTofu plan: what is created, updated, replaced, deleted, moved and
imported, and WHY each delete happens - per resource type and per module.

  tofu -chdir=environments/demo show -json plan.tfplan > environments/demo/plan.json
  uv run tools/analyze_plan.py --plan environments/demo/plan.json

Writes <prefix>_<action>.csv (';'-separated, UTF-8 with BOM so Excel opens it) and
<prefix>.xlsx with one tab per action. Only addresses, types and reasons are written -
never attribute values, so no secrets end up in the report.
"""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from openpyxl import Workbook

# ---------------------------------------------------------------- config (CLI flags override)
CONFIG = {
    "plan": "environments/demo/plan.json",
    "out_prefix": "plan_report",
}
REASONS = {
    "delete_because_no_resource_config": "resource block no longer in the code (removed or renamed - missing `moved`?)",
    "delete_because_no_module": "module call no longer in the code",
    "delete_because_wrong_repetition": "switched between count/for_each/single",
    "delete_because_count_index": "count index no longer exists",
    "delete_because_each_key": "for_each key no longer exists (project file removed or key renamed?)",
    "delete_because_no_move_target": "moved block points at an address that does not exist",
    "replace_because_cannot_update": "a force-new attribute changed",
    "replace_because_tainted": "resource is tainted",
    "replace_by_request": "-replace requested",
    "replace_by_triggers": "replace_triggered_by",
}
COLUMNS = ["action", "address", "type", "module", "previous_address", "import_id", "reason"]


def classify(rc: dict) -> list[str]:
    actions = rc["change"]["actions"]
    kinds = []
    if rc.get("previous_address"):
        kinds.append("move")
    if rc["change"].get("importing"):
        kinds.append("import")
    if actions == ["create"]:
        kinds.append("create")
    elif actions == ["update"]:
        kinds.append("update")
    elif actions == ["delete"]:
        kinds.append("delete")
    elif sorted(actions) == ["create", "delete"]:
        kinds.append("replace")
    elif actions == ["forget"]:
        kinds.append("forget")
    return kinds  # empty = no-op


def rows_from_plan(plan: dict) -> list[dict]:
    rows = []
    for rc in plan.get("resource_changes", []):
        if rc.get("mode") != "managed":
            continue
        for kind in classify(rc):
            reason = rc.get("action_reason", "")
            rows.append({
                "action": kind,
                "address": rc["address"],
                "type": rc["type"],
                "module": rc.get("module_address", "(root)"),
                "previous_address": rc.get("previous_address", ""),
                "import_id": (rc["change"].get("importing") or {}).get("id", ""),
                "reason": REASONS.get(reason, reason),
            })
    return rows


def print_summary(rows: list[dict]) -> None:
    by_action = Counter(r["action"] for r in rows)
    print("Summary:", ", ".join(f"{n} {a}" for a, n in sorted(by_action.items())) or "no changes")
    destroys = by_action["delete"] + by_action["replace"]
    print(f"=> {destroys} to destroy (delete + replace)\n")

    for title, key in (("Per resource type", "type"), ("Per module", "module")):
        table = Counter((r[key], r["action"]) for r in rows)
        if not table:
            continue
        print(f"{title}:")
        for name in sorted({k for k, _ in table}):
            print(f"  {name:70} " + ", ".join(f"{a}={n}" for (k, a), n in sorted(table.items()) if k == name))
        print()

    gone = [r for r in rows if r["action"] in ("delete", "replace")]
    if gone:
        print("Why things are destroyed:")
        for reason, n in Counter(r["reason"] for r in gone).most_common():
            print(f"  {n:4}  {reason}")
        print()


def write_reports(rows: list[dict], prefix: str) -> None:
    wb = Workbook()
    wb.remove(wb.active)
    for action in sorted({r["action"] for r in rows}):
        subset = [r for r in rows if r["action"] == action]
        path = Path(f"{prefix}_{action}.csv")
        with path.open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNS, delimiter=";")
            w.writeheader()
            w.writerows(subset)
        ws = wb.create_sheet(action)
        ws.append(COLUMNS)
        for r in subset:
            ws.append([r[c] for c in COLUMNS])
        ws.auto_filter.ref = ws.dimensions
        print(f"wrote {path} ({len(subset)} rows)")
    if wb.sheetnames:
        wb.save(f"{prefix}.xlsx")
        print(f"wrote {prefix}.xlsx")


def self_test() -> None:
    plan = {"resource_changes": [
        {"mode": "managed", "address": "a.x", "type": "a", "change": {"actions": ["delete"]}, "action_reason": "delete_because_each_key"},
        {"mode": "managed", "address": "a.y", "type": "a", "previous_address": "a.old", "change": {"actions": ["no-op"]}},
        {"mode": "managed", "address": "a.z", "type": "a", "change": {"actions": ["update"], "importing": {"id": "k"}}},
        {"mode": "managed", "address": "a.r", "type": "a", "change": {"actions": ["create", "delete"]}},
    ]}
    got = sorted((r["address"], r["action"]) for r in rows_from_plan(plan))
    assert got == [("a.r", "replace"), ("a.x", "delete"), ("a.y", "move"), ("a.z", "import"), ("a.z", "update")], got
    print("self-test ok")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--plan", default=CONFIG["plan"], help="plan JSON from `tofu show -json` (default: %(default)s)")
    p.add_argument("--out-prefix", default=CONFIG["out_prefix"], help="report file prefix (default: %(default)s)")
    p.add_argument("--no-files", action="store_true", help="print the summary only")
    p.add_argument("--self-test", action="store_true", help="run built-in checks and exit")
    args = p.parse_args()
    if args.self_test:
        return self_test()

    rows = rows_from_plan(json.loads(Path(args.plan).read_text()))
    print_summary(rows)
    if not args.no_files:
        write_reports(rows, args.out_prefix)


if __name__ == "__main__":
    main()
