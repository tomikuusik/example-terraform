"""The GitHub issue changes that keep one open `cleanup-candidate` issue per candidate in
.reports/candidates.json (cleanup:candidates). Each issue carries a hidden marker
`<!-- cleanup:<candidate id> -->`: a candidate without an issue gets one, an issue whose text is out of
date is updated, an issue that is no longer a candidate (or a second one for the same candidate) is closed.
Issues without a marker are left alone. Nothing is sent: the workflow (cleanup-scan.yml) runs the actions.

  gh issue list --label cleanup-candidate --state open --limit 1000 --json number,title,body > issues.json
  uv run sonar-iac cleanup-issues --existing issues.json --out actions.json

actions.json: a list of {action: create, title, body} | {action: update, number, title, body} |
{action: close, number, comment}.
"""

import argparse
import json
import re
from pathlib import Path

from sonar_iac.command import Command
from sonar_iac.common import Json
from sonar_iac.config import Config

MARKER = re.compile(r"<!-- cleanup:(\S+) -->")
KIND = {"gate": "Quality gate", "profile": "Quality profile", "project": "Project"}


def marker(cid: str) -> str:
    return f"<!-- cleanup:{cid} -->"


def title(c: Json) -> str:
    return f"Cleanup: {KIND[c['kind']].lower()} {c['name'] or c['id'].split(':', 1)[1]} ({c['rule'].replace('_', ' ')})"


def body(c: Json) -> str:
    what = f"**{KIND[c['kind']]}** `{c['name'] or c['id'].split(':', 1)[1]}`" + (f" (`{c['file']}`)" if c["file"] else "")
    if c["rule"] == "unmanaged":
        decide = ("- `approved-cleanup` can't act on it (no file): delete it in SonarQube by hand, "
                  "or give it a project file. Either closes this issue on the next scan.")
    else:
        verb = f"merge it into `{c['merge_into']}`" if c["merge_into"] else "delete it"
        decide = (f"- To {verb}: add the `approved-cleanup` label. A pull request follows.\n"
                  f"- To keep it: add `cleanup_exempt = \"<reason> until <YYYY-MM-DD>\"` to its module block in `{c['file']}`. "
                  "The next scan closes this issue.")
    return (f"{marker(c['id'])}\n{what} is a cleanup candidate: **{c['rule'].replace('_', ' ')}**.\n\n"
            f"Evidence: {c['evidence']}\n\n{decide}\n\n"
            "_Written by the weekly cleanup scan, which overwrites edits to this text._\n")


def actions(candidates: list[Json], exempt: list[Json], existing: list[Json]) -> list[Json]:
    want = {c["id"]: c for c in candidates}
    why_gone = {c["id"]: f"exempt until {c['until']}: {c['reason']}" for c in exempt}
    have: dict[str, Json] = {}
    out: list[Json] = []
    for issue in sorted(existing, key=lambda i: i["number"]):
        if not (m := MARKER.search(issue.get("body") or "")):
            continue
        cid = m[1]
        if cid in have:
            out.append({"action": "close", "number": issue["number"], "comment": f"Duplicate of #{have[cid]['number']}."})
        elif cid not in want:
            out.append({"action": "close", "number": issue["number"],
                        "comment": f"No longer a cleanup candidate ({why_gone.get(cid, 'the scan no longer lists it')})."})
        else:
            have[cid] = issue
    for cid, c in want.items():
        t, b = title(c), body(c)
        if (old := have.get(cid)) is None:
            out.append({"action": "create", "title": t, "body": b})
        elif old.get("title") != t or (old.get("body") or "").replace("\r\n", "\n").strip() != b.strip():
            out.append({"action": "update", "number": old["number"], "title": t, "body": b})
    return out


def arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("--candidates", help="(default: <reports_dir>/candidates.json)")
    p.add_argument("--existing", required=True, help="open cleanup-candidate issues: JSON list of {number, title, body}")
    p.add_argument("--out", help="(default: <reports_dir>/cleanup_issues.json)")


def run(args: argparse.Namespace, cfg: Config) -> None:
    found = json.loads((Path(args.candidates) if args.candidates else cfg.reports / "candidates.json").read_text())
    acts = actions(found["candidates"], found["exempt"], json.loads(Path(args.existing).read_text()))
    out = Path(args.out) if args.out else cfg.reports / "cleanup_issues.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(acts, indent=2) + "\n")
    counts = {a: sum(x["action"] == a for x in acts) for a in ("create", "update", "close")}
    print(", ".join(f"{n} to {a}" for a, n in counts.items()) + f" -> {out}")


COMMAND = Command("cleanup-issues", "The issue changes that keep one cleanup-candidate issue per candidate", arguments, run, __doc__)
