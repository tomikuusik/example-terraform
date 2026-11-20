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
| SQ-14 | Issue form: rename and delete a project | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-17 | Multi-value settings are not managed | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |

## Items

### SQ-14: Issue form: rename and delete a project

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | `rename` and `delete` actions in the issue form and `tools/issue_to_project.py`; rename reuses `tools/rename_project.py`. |
| **Why** | Goal (user, 2026-11-20): full CRUD on the project files through GitHub issues; today the form only creates and updates. |
| **Notes** | Delete must handle `prevent_destroy` on `sonarqube_project` (README "Delete a project"): a `removed { destroy = false }` block or a decision to really destroy. |
| **Done when** | Both actions produce a PR whose plan shows a rename in place / the agreed delete; test cases for each. |

### SQ-17: Multi-value settings are not managed

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | Model settings with `values` (e.g. `sonar.exclusions`, `sonar.coverage.exclusions`) and field sets (`sonar.issue.ignore.multicriteria`) in the data and the modules. |
| **Why** | Common and important: they decide what is analysed at all. |
| **Notes** | The provider's `sonarqube_setting` has `values` and `field_values`. |
| **Done when** | Both kinds round-trip: in the data, applied, and no diff in the next plan. |
