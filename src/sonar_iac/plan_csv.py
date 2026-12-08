"""Turn a plan JSON into a CSV (one row per resource) to review in Excel / LibreOffice:
what is imported, moved, created, updated, replaced or deleted. Offline - reads the plan JSON
you produced yourself (`tofu show -json plan.tfplan > plan.json`).

  uv run sonar-iac plan-csv                       # environments/main/plan.json -> .reports/main/plan.csv
  uv run sonar-iac plan-csv ENV                   # environments/ENV/plan.json -> .reports/ENV/plan.csv
  uv run sonar-iac plan-csv --plan x.json --out x.csv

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

from sonar_iac.command import Command
from sonar_iac.common import Json, keep_history
from sonar_iac.config import Config

ORDER = ["delete", "replace", "forget", "create", "update", "import", "move", "read", "no-op"]
COLUMNS = ["change", "address", "module", "type", "provider", "key", "project", "import_id", "moved_from", "changed", "replace_because", "reason"]


def action(actions: list[str]) -> str:
    if set(actions) == {"delete", "create"}:
        return "replace"
    return actions[0] if len(actions) == 1 else "+".join(actions)


def changed_attributes(change: Json) -> list[str]:
    before, after, unknown = change.get("before") or {}, change.get("after") or {}, change.get("after_unknown") or {}
    if not before or not after:
        return []
    return sorted(k for k in set(before) | set(after) | set(unknown) if before.get(k) != after.get(k) or unknown.get(k) is True)


def row(rc: Json) -> Json:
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
        "provider": rc.get("provider_name", ""),
        "key": json.loads(key[1]) if key and key[1].startswith('"') else (key[1] if key else ""),
        "project": project,
        "import_id": (ch.get("importing") or {}).get("id", ""),
        "moved_from": rc.get("previous_address", ""),
        "changed": "; ".join(changed_attributes(ch)) if act in ("update", "replace") else "",
        "replace_because": "; ".join(".".join(map(str, p)) for p in rc.get("replace_paths") or []),
        "reason": rc.get("action_reason", ""),
    }


def rows(plan: Json) -> list[Json]:
    out = [row(rc) for rc in plan.get("resource_changes", []) if rc.get("mode") == "managed"]
    rank = lambda r: min((ORDER.index(p) for p in r["change"].split(", ") if p in ORDER), default=len(ORDER))  # noqa: E731
    return sorted(out, key=lambda r: (rank(r), r["address"]))


def write_csv(data: list[Json], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as f:  # BOM: Excel opens UTF-8 correctly
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(data)


def summary(data: list[Json]) -> str:
    counts = Counter(p for r in data for p in r["change"].split(", "))
    return ", ".join(f"{counts[k]} {k}" for k in ORDER if counts[k])


def environment_name(value: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_-]+", value):
        raise argparse.ArgumentTypeError(f"not an environment name: {value!r}")
    return value


def arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("env", nargs="?", type=environment_name, help="environment (default: main_environment of the configuration)")
    p.add_argument("--plan", help="plan JSON (default: <environments_dir>/<env>/plan.json, which bin/tofu-plan writes)")
    p.add_argument("--out", help="CSV file (default: <reports_dir>/<env>/plan.csv, next to bin/tofu-plan's plan.txt and summary.md)")


def run(args: argparse.Namespace, cfg: Config) -> None:
    env = args.env or cfg.main_environment
    plan = Path(args.plan.format(env=env)) if args.plan else cfg.environment(env) / "plan.json"
    out = Path(args.out.format(env=env)) if args.out else cfg.reports / env / "plan.csv"
    data = rows(json.loads(plan.read_text()))
    write_csv(data, out)
    keep_history(out)
    print(f"{len(data)} resources: {summary(data)}")
    print(f"-> {out}")


COMMAND = Command("plan-csv", "Plan JSON -> CSV, one row per resource: imported, moved, created, updated, replaced, deleted", arguments, run, __doc__)
