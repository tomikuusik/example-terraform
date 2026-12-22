# Backlog

Open work only. Items sort by priority, then by position: within a priority, the top is done first. IDs
(`SQ-n`) are never reused.

| Status | Meaning |
|---|---|
| ![open](badges/open.svg) | ready to do |
| ![decision](badges/decision.svg) | needs a decision from the user |
| ![blocked](badges/blocked.svg) | waits on another item (named in **Notes**) |
| ![waiting](badges/waiting.svg) | waits on a date or an outside event (named in **Notes**) |
| ![security](badges/security.svg) | security issue |
| ![deferred](badges/deferred.svg) | parked; kept for the record |

| Priority | Meaning |
|---|---|
| ![P0](badges/p0.svg) | the user asked for it: do it before anything else. **Only the user assigns P0** |
| ![P1](badges/p1.svg) | high: a security exposure, lost or leaked data, or something that breaks |
| ![P2](badges/p2.svg) | normal |
| ![P3](badges/p3.svg) | low: when convenient |

| Size | Agent time (active work, not waiting on the user) |
|---|---|
| ![XS](badges/size-xs.svg) | under 15 min: one edit, or only a check left |
| ![S](badges/size-s.svg) | 15–60 min: one area and its checks |
| ![M](badges/size-m.svg) | 1–3 h: several areas, or a measurement before the fix |
| ![L](badges/size-l.svg) | over 3 h, likely several sessions: design work or many parts |

A size is a fast first guess.

Rules:
- Every item is a box with the same five rows: Status, What, Why, Notes, Done when. The Status row has three badges:
  status, priority, size.
  - Keep each cell to one or two lines.
  - **Notes** holds only what an agent can't rediscover from the project: decisions, constraints, findings. Write "—" if there are none.
- Agents file at P1–P3; P0 is set only on the user's instruction.
- Keep the summary table in the same order as the items.
- File every gap or open question found during work before the task ends.
- Done: delete the item and its summary row, and put `SQ-n` in the commit message (`git log --grep SQ-n` is the history).

## Summary

| ID | Item | Status | Priority | Size |
|---|---|---|---|---|
| [SQ-192](#sq-192-a-rule-taken-out-of-deactivate-is-switched-on-when-the-parent-does-not-have-it) | A rule taken out of `deactivate` is switched on when the parent does not have it | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| [SQ-215](#sq-215-a-quality-gate-that-leaves-the-data-is-deleted-although-projects-still-use-it) | A quality gate that leaves the data is deleted although projects still use it | ![decision](badges/decision.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| [SQ-216](#sq-216-values-that-cannot-be-meant-pass-every-check) | Values that cannot be meant pass every check | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| [SQ-217](#sq-217-a-project-folder-can-change-the-default-gate-and-the-settings-of-the-whole-instance) | A project folder can change the default gate and the settings of the whole instance | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-163 | An offline test of the `import` blocks with the real provider against a stubbed API | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| SQ-126 | State encryption | ![decision](badges/decision.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-53 | Create a new quality profile after the new profile it inherits from | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-98 | Integrate the branches into main, keep the testbed on experiment, retire the old branches (history kept) | ![deferred](badges/deferred.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| SQ-151 | Nothing keeps the tool, provider and Python dependency versions current | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![S](badges/size-s.svg) |
| SQ-115 | Deleting the bootstrap needs edits in `pyproject.toml` and `bin/check` | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![S](badges/size-s.svg) |
| SQ-118 | A wider ruff rule set | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![XS](badges/size-xs.svg) |

Items that span repositories, or that the `backlog` tool filed, are `WS-n` in `~/ws/docs/BACKLOG.md`: WS-179 (what only an Enterprise instance with a GitHub integration can show).

## Items

### SQ-192 A rule taken out of `deactivate` is switched on when the parent does not have it

| Status | <div align="right"><img src="badges/open.svg" alt="open"> <img src="badges/p2.svg" alt="P2"> <img src="badges/size-s.svg" alt="S"></div> |
|---|---|
| **What** | `sonarqube_qualityprofile_deactivate_rule` activates the rule when it is destroyed. A rule that the parent never had active is then on in the profile, although no data asks for it. |
| **Why** | Seen on the testbed on 2026-12-22: `java:S1135` in `deactivate` of a child of `Sonar way core`, which does not have it; after its removal `rules/show` gave `inherit: NONE`. A plan shows `No changes`, because the provider reads no rule back. |
| **Notes** | The bootstrap is not affected if it writes only rules that the parent has active; not checked. `README.md` (Change the rules of a quality profile) names the effect. |
| **Done when** | A rule in `deactivate` that the managed parent does not activate is refused with a `tofu test` run in `modules/quality_profiles/tests/`, or `README.md` states why that cannot be checked for a built-in parent. |
| **Created** | 2026-12-22 |
| **Type** | bug |

### SQ-215 A quality gate that leaves the data is deleted although projects still use it

| Status | <div align="right"><img src="badges/decision.svg" alt="decision"> <img src="badges/p2.svg" alt="P2"> <img src="badges/size-s.svg" alt="S"></div> |
|---|---|
| **What** | `sonarqube_qualitygate` in `modules/platform/quality_gates.tf` has no `destroy = false`, unlike projects, applications, portfolios and quality profiles. A gate that leaves the data, or gets another name, is deleted in SonarQube. |
| **Why** | A project that left the repository, or that got the gate in the UI, falls back to the default gate without a word. A review of 2026-12-22 did it with `Critical`: the plan showed the deletion and named no project. |
| **Notes** | `README.md` (What leaving the data means) says today that gates are deleted. |
| **Done when** | Answered; then What and Done when are restated for the chosen option. |
| **Created** | 2026-12-22 |
| **Type** | feature |

#### Decision: What happens to a gate that leaves the data?
- [ ] `forget` It stays in SonarQube, like the other objects, and is deleted in the UI. **Then:** open
- [ ] `delete` It is deleted, as today. **Then:** closed
- **Recommended:** `forget` (agent, 2026-12-22): one `lifecycle` block, and no project loses its gate unseen. The price is a second step to retire a gate.
- **Answer:** —

### SQ-216 Values that cannot be meant pass every check

| Status | <div align="right"><img src="badges/open.svg" alt="open"> <img src="badges/p2.svg" alt="P2"> <img src="badges/size-s.svg" alt="S"></div> |
|---|---|
| **What** | Accepted without a word in a review of 2026-12-22: a coverage threshold of `0.85` instead of `85`; a default permission template with a `project_key_pattern`; a key ending in `.secured` in `settings`, so the secret is in git; the tag `team-<another team>` in a project file; `payments:API` beside `payments:api`; a JSON file in `teams/<team>/data/` outside `generated/`, which nobody reads. |
| **Why** | The first one switches the coverage condition off for every team that uses the gate. |
| **Notes** | Each is one `validation` or `precondition`. The bootstrap keeps a tag `team-x` when no folder `x` exists, so only tags of registered teams can be refused. |
| **Done when** | Each of the six is refused with a message that names the object, with a case in `tests/test_data.py` or in the module's `tofu test`. |
| **Created** | 2026-12-22 |
| **Type** | bug |

### SQ-217 A project folder can change the default gate and the settings of the whole instance

| Status | <div align="right"><img src="badges/open.svg" alt="open"> <img src="badges/p2.svg" alt="P2"> <img src="badges/size-s.svg" alt="S"></div> |
|---|---|
| **What** | `teams/<team>/<project>/` may call `modules/platform` for a gate of its own (`teams/README.md`). The module also takes `is_default`, `settings`, `new_code_period` and a default permission template, and checks "one default at most" per call only. |
| **Why** | In a review of 2026-12-22 a project's weak gate became the default of every project, and the two calls then competed in every plan. |
| **Notes** | `teams/README.md` only asks to pass what belongs to the project. A team's own resources can do the same: that code is reviewed by the platform team (`CODEOWNERS`). |
| **Done when** | `modules/platform` refuses these values unless the root module says that it configures the instance, with a case in `modules/platform/tests/platform.tftest.hcl`. |
| **Created** | 2026-12-22 |
| **Type** | bug |

### SQ-163: An offline test of the `import` blocks with the real provider against a stubbed API

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![M](badges/size-m.svg) |
| **What** | No committed check plans `environments/test/imports.tf`. The `tofu test` of the root module uses the mock provider, which cannot import (OpenTofu panics in `ImportResourceState`), so the test sets `adopt = {}`. Add a test that starts a stub of the SonarQube API on a free port and runs `tofu plan` with the real `jdamata/sonarqube` provider in a scratch copy with two project files and an adopt list: it plans `2 to import`, and a key of the adopt list that the data lacks is ignored. |
| **Why** | A wrong import ID or `for_each` filter is found only on a real instance. The imports were checked that way on the testbed on 2026-12-21 and 2026-12-22, not by a committed check. |
| **Notes** | The stub answers GET only, with fake data. The one from SQ-157 is under Details; extend it for gates (`/api/qualitygates/*`), profiles and permission templates. Needs the provider in the plugin cache. |
| **Done when** | `bin/test` runs the stub plan and fails when an `import` block of `environments/test/imports.tf` is removed (shown by a test that removes one). |
| **Created** | 2026-12-09 |
| **Type** | chore |

#### Details

The stub used in SQ-157 (scratch, not committed; `PROJECTS` is the state of SonarQube):

```python
import json, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
PROJECTS = {"acme:a": ("A (renamed in UI)", "private"), "acme:b": ("B", "public")}
class H(BaseHTTPRequestHandler):
    def _send(self, body, ctype="application/json"):
        data = body.encode() if isinstance(body, str) else json.dumps(body).encode()
        self.send_response(200); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        sys.stderr.write(f"GET {self.path}\n")
        if u.path == "/api/server/version": return self._send("10.6.0.92116", "text/plain")
        if u.path == "/api/system/info": return self._send({"System": {"Version": "10.6.0.92116", "Edition": "Community"}})
        if u.path == "/api/system/status": return self._send({"status": "UP", "version": "10.6.0.92116"})
        if u.path == "/api/projects/search":
            ks = q.get("projects", [""])[0].split(",")
            comps = [{"key": k, "name": PROJECTS[k][0], "visibility": PROJECTS[k][1], "qualifier": "TRK"} for k in ks if k in PROJECTS]
            return self._send({"paging": {"pageIndex": 1, "pageSize": 100, "total": len(comps)}, "components": comps})
        if u.path == "/api/components/show":
            k = q.get("component", [""])[0]
            return self._send({"component": {"key": k, "name": PROJECTS.get(k, ("", ""))[0], "tags": [], "visibility": PROJECTS.get(k, ("", "private"))[1]}})
        if u.path == "/api/settings/values": return self._send({"settings": [], "setSecuredSettings": []})
        return self._send({})
    def do_POST(self):
        sys.stderr.write(f"POST {self.path}\n"); self._send({})
HTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
```

Provider block: `provider "sonarqube" { host = "http://127.0.0.1:<port>" token = "x" }`.

### SQ-126: State encryption

| | |
|---|---|
| **Status** | ![decision](badges/decision.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | The backend state holds the secured settings and the GitHub integration secrets in plain text. OpenTofu's `encryption` block can encrypt state. Options: (a, recommended) encrypt state with the same key provider, keeping a documented recovery path for the key; (b) keep plaintext and rely on backend access control. |
| **Why** | Anyone with read access to the backend reads every secret. |
| **Notes** | Sceptical review 2026-12-08 (#10). Owner decides: a lost key makes the state unreadable. |
| **Done when** | The owner picks; with (a) a test plans against an encrypted local state. |

### SQ-53: Create a new quality profile after the new profile it inherits from

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | `sonarqube_qualityprofile.this` is one `for_each`, so a new profile whose `parent` is another new profile of the same apply may be created first and fail. |
| **Why** | Every empty instance hits it; an adopted instance does not, because its profiles exist and are imported. |
| **Notes** | Found in bootstrapped data planned against an empty 26.11 instance (not applied): 25 of 66 profiles inherit from a managed one, chains 3 profiles deep. Until fixed, re-running `apply` creates one level per run (README, Limits). The rules of a profile are applied by inheritance depth (`modules/quality_profiles/rules.tf`, WS-178); the profile itself is not, because a resource per depth would put the depth into its address. |
| **Done when** | One apply on an empty instance creates every profile; covered by a `tofu test` case. |

### SQ-98: Integrate the branches into main, keep the testbed on experiment, retire the old branches (history kept)

| | |
|---|---|
| **Status** | ![deferred](badges/deferred.svg) ![P2](badges/p2.svg) ![M](badges/size-m.svg) |
| **What** | One commit S on a branch off `brief-layout` (the layout of WS-177, which descends from `refactor`) removes the testbed layer: `bootstrap/testbed.sh`, the AGENTS.md testbed paragraph, the README section "Bootstrap against the testbed", and the testbed references in DECISIONS, BACKLOG and tests. Then `main` merges it with `--no-ff`; `experiment` fast-forwards to `main` and reverts S. Old branches get `archive/<branch>` tags before they are deleted. |
| **Why** | The history is one line (`main` ⊂ `experiment` ⊂ `linear` ⊂ `platform-tfvars` ⊂ `stack-inputs` ⊂ `hcl-data` ⊂ `refactor`), with no conflicts. The only obstacle is that `experiment`'s testbed layer would reach `main`'s tree. This keeps the per-item history (`git log --grep SQ-n`), needs no force-push, and keeps later main → experiment merges clean. |
| **Notes** | Owner, 2026-12-22: the layout is reviewed and approved; `brief-layout` stays a standalone branch for now. Prepare commit S, merge nothing. It is the branch `brief-layout-main` = `brief-layout` + S, with this item removed there and both checks passing. It lacks the commits made on `brief-layout` after 7ea8e98: merge `brief-layout` into it first. Left, each on the owner's direction: the merge into `main`, the removal of the worktree `../iac-live` (all testbed data, uncommitted, and the applied state), the fast-forward and revert on `experiment`, the archive tags and the branch deletes. Proposed by a branch analysis on 2026-12-08. Rejected options: cherry-picking the general commits (the mixed commits 405cbbe, 6e4b12e, c30e104 and SQ-94's c5d12f9 need splitting, and the branches diverge) and a squash merge (loses the SQ-n history). It needs the AGENTS.md rule "Never merge `experiment` into `main`" reworded to "main's tree never refers to the testbed; general work merges main → experiment" (the owner decides). Tag first: `archive/read-only-bootstrap` (an unrelated root, remote only), `archive/testbed-setup`, and `archive/sq21-live-wip` = 161637a (held by the local branch `sq21-live-wip` since SQ-188 removed the `../sq21-live` worktree). Every push and every branch, tag or worktree delete needs the owner's permission. Optional before the merge: move the testbed guide on experiment into its own file so the revert never conflicts. |
| **Done when** | `git grep -nE '9110\|testbed\|seed/out' -- ':!uv.lock'` on `main` prints nothing; `experiment` = `main` + one testbed commit; the old branches are deleted with archive tags pushed; both checks pass on `main` and `experiment`. |


### SQ-151: Nothing keeps the tool, provider and Python dependency versions current

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![S](badges/size-s.svg) |
| **What** | No Dependabot or Renovate config updates the tool versions in `mise.toml` and the `Dockerfile` (always the same), the action pinned in `.github/workflows/ci.yml`, the Python dependencies in `uv.lock`, or the provider pin `= 0.16.30` in the `terraform.tf` of each root module (with its `.terraform.lock.hcl`). |
| **Why** | Pins age silently, and the provider is a community one without vendor support. |
| **Notes** | From the maintainability review of 2026-12-08 (L5). The workflow half of this item went with the GitHub workflows (WS-177). A provider update needs a plan against an instance: its import IDs and replace rules are what the modules work around. |
| **Done when** | An update config exists, and an update of `uv.lock` passes `bin/check` and `bin/test`. |

### SQ-115: Deleting the bootstrap needs edits in `pyproject.toml` and `bin/check`

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![S](badges/size-s.svg) |
| **What** | Deleting `bootstrap/` also needs four sections of `pyproject.toml` changed, the `bootstrap` task in `mise.toml` removed, the `bootstrap` paths in `bin/check` removed and `uv lock` run (`bootstrap/README.md`, Decommission the bootstrap). Give it its own `bootstrap/pyproject.toml`, run with `uv run --project bootstrap`, so the deletion is the folder plus one mise task. |
| **Why** | `AGENTS.md` promises that it is deletable as one folder. |
| **Notes** | Maintainability review 2026-12-08 (M8), again in the design review of 2026-12-22. The documented steps were tried in a copy on 2026-12-21 and work. |
| **Done when** | A test copies the repository, deletes `bootstrap/` and the mise task, and `bin/check` and `bin/test` pass. |

### SQ-118: A wider ruff rule set

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![XS](badges/size-xs.svg) |
| **What** | `pyproject.toml` selects the ruff rules `F` and `I` only. Select `B`, `UP` and `E` too and fix or ignore what they report. |
| **Why** | `B` and `UP` catch real bugs at no cost. |
| **Notes** | Maintainability review 2026-12-08 (Low). The code cleanups of this item went with the old tools (WS-177). |
| **Done when** | `uv run ruff check bootstrap tests` with the new rules passes. |
