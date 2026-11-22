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
| SQ-47 | Project links of built-in types (`homepage`, `ci`, `issue`, `scm`, `scm_dev`) break the apply | ![open](badges/open.svg) | ![P0](badges/p0.svg) | ![M](badges/size-m.svg) |
| SQ-44 | Weekly cleanup scan workflow: one issue per candidate | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| SQ-45 | `approved-cleanup` label → decommission PR | ![blocked](badges/blocked.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| SQ-46 | Decommission PR for gate merge | ![blocked](badges/blocked.svg) | ![P3](badges/p3.svg) | ![S](badges/size-s.svg) |

## Items

### SQ-47: Project links of built-in types (`homepage`, `ci`, `issue`, `scm`, `scm_dev`) break the apply

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P0](badges/p0.svg) ![M](badges/size-m.svg) |
| **What** | Stop managing links whose lower-cased name is a built-in type: schemas (`project` / `team`, via `tools/schemas.py`) and a `sonarqube_project_links` precondition in `modules/project` refuse them ("set by the scanner, `sonar.links.*`"); bootstrap `generate/config` leaves them out of project files and imports, lists them in `config.md` as not managed; one-time migration documented. |
| **Why** | SonarQube types a link by its lower-cased name, and `api/project_links/delete` refuses built-in types ("Provided link cannot be deleted"). OpenTofu destroys the links before the project, so deleting such a project, or removing such a link from a kept file, fails the apply. |
| **Notes** | Workaround: `state rm` the planned link deletes (`jq -r '.resource_changes[] \| select(.type=="sonarqube_project_links" and .change.actions==["delete"]) \| .address' plan.json \| xargs -d '\n' tofu state rm`). Migration: drop the links from the files, then `state rm` them (`removed {}` cannot take instance keys; a tool may print the commands, never run OpenTofu). JSON Schema has no case-insensitive flag: `[Hh][Oo]...` classes. Bootstrap part on `experiment` only. |
| **Done when** | Schema + precondition reject every case variant (test cases in `test_schemas.py` and `tofu test`); bootstrap test drops them and reports them; README / bootstrap README migration steps; `check` + `tools:test` pass on both branches. |

### SQ-44: Weekly cleanup scan workflow: one issue per candidate

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![M](badges/size-m.svg) |
| **What** | `.github/workflows/cleanup-scan.yml` (weekly cron + `workflow_dispatch`): GET-only fetch with a read-only token → `usage.json` → `tools.candidates` → sync issues labelled `cleanup-candidate`, matched by a hidden marker (`<!-- cleanup:gate:<slug> -->`): open new, update evidence, close what is no longer a candidate. |
| **Why** | Candidates reach a human as they appear, each decided on its own. |
| **Notes** | Decided: one issue per candidate, no team notification. The fetch stays in the workflow (tools never call SonarQube). Fetch with `api/projects/search` (*Administer System*): a Browse-only token gets `search_projects`, but only the projects it can browse (241 of 2244 on a test instance), so stale / unmanaged ones are missed. Format: tools/README `cleanup:candidates`. Issue text built by the tool (JSON), synced by the workflow; only the user can run it on GitHub. |
| **Done when** | Workflow + endpoint finding recorded; a dry run against a test instance gives the expected issues (user); `check` + `tools:test` pass. |

### SQ-45: `approved-cleanup` label → decommission PR

| | |
|---|---|
| **Status** | ![blocked](badges/blocked.svg) ![P2](badges/p2.svg) ![M](badges/size-m.svg) |
| **What** | As `issue-to-pr.yml`: the label on a `cleanup-candidate` issue opens a PR. Project: `tools/cleanup.py` `delete`. Gate: delete its file (the apply deletes it). Profile: delete its file; the PR body lists the `state rm` per environment and says the profile (and its UI-tuned rules) is then deleted in SonarQube by hand. |
| **Why** | Approval to PR in one step, through the normal review and plan. |
| **Notes** | Profiles and projects have `prevent_destroy`: `state rm` before the apply, as README "Delete a project". A gate still used (stale issue) is refused. Blocked by SQ-44. |
| **Done when** | Tool test cases per kind; README / tools README updated; `check` + `tools:test` pass; the user runs it once on GitHub. |

### SQ-46: Decommission PR for gate merge

| | |
|---|---|
| **Status** | ![blocked](badges/blocked.svg) ![P3](badges/p3.svg) ![S](badges/size-s.svg) |
| **What** | `approved-cleanup` on a `merge` candidate: repoint every `quality_gate` (project files, `_team.yml`, `project_overrides` listed for manual edit) to `merge_into`, then delete the gate file. |
| **Why** | Identical gates are reported by SQ-40 but merged by hand. |
| **Notes** | Decided: after the delete flow works (P3). Blocked by SQ-45. |
| **Done when** | Test cases (project, `_team.yml`, default gate never merged away); `check` + `tools:test` pass. |
