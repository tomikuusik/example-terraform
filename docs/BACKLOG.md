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
| SQ-44 | Weekly cleanup scan workflow: one issue per candidate | ![waiting](badges/waiting.svg) | ![P2](badges/p2.svg) | ![XS](badges/size-xs.svg) |
| SQ-45 | `approved-cleanup` label → decommission PR | ![blocked](badges/blocked.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| SQ-46 | Decommission PR for gate merge | ![blocked](badges/blocked.svg) | ![P3](badges/p3.svg) | ![S](badges/size-s.svg) |

## Items

### SQ-44: Weekly cleanup scan workflow: one issue per candidate

| | |
|---|---|
| **Status** | ![waiting](badges/waiting.svg) ![P2](badges/p2.svg) ![XS](badges/size-xs.svg) |
| **What** | Built: `cleanup-scan.yml`, `.github/scripts/sonar-usage.sh`, `tools/cleanup_issues.py`. Left: the user's first run on GitHub. |
| **Why** | Candidates reach a human as they appear, each decided on its own. |
| **Notes** | Waits on the user: set `SONAR_HOST` / `SONAR_READ_TOKEN`, run it with `dry_run`, then without. Script and tool checked against a test instance; the `gh` steps never ran. |
| **Done when** | The user's dry run lists the expected issues and a real run creates them. |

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
