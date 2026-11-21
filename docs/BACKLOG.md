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
| SQ-23 | Cleanup CSVs from the bootstrap: projects, quality gates, quality profiles | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-24 | Cleanup CSVs: lines of code, repo activity, suggested action | ![blocked](badges/blocked.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-37 | fetch: retry transient HTTP errors | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![XS](badges/size-xs.svg) |
| SQ-38 | `imports.tf` / `moved_imports.tf`: quote names as HCL | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![XS](badges/size-xs.svg) |

## Items

### SQ-23: Cleanup CSVs from the bootstrap: projects, quality gates, quality profiles

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | A bootstrap step after `generate` writes `projects.csv` (key, name, folder, reason, last analysis, days since, branches, gate, profiles, tags, in views, sof_code / service_id, matched / candidate repos, binding), `quality_gates.csv` (default, builtin, project count + keys, conditions, CaYC, `same_as`) and `quality_profiles.csv` (language, parent, default, builtin, projects, active / deprecated rules, rules updated) to `.bootstrap/reports/`. |
| **Why** | Deciding what to delete or move among ~1500 `_cleanup` / `_unowned` / `_conflict` projects and unused gates / profiles needs one sortable table, not `config.md`. |
| **Notes** | Decided: CSV (Excel, BOM like `needs_rename.csv`); no GitHub issues, no HTML report for now. Uses only data fetch already has. |
| **Done when** | `check` + `tools:test` pass; a test covers each CSV's columns and the `same_as` / reason values; bootstrap README lists the files. |

### SQ-24: Cleanup CSVs: lines of code, repo activity, suggested action

| | |
|---|---|
| **Status** | ![blocked](badges/blocked.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | fetch adds `ncloc` / issues (GET `api/measures/search`) and GitHub `archived` / `pushed_at` (GET the org's repos); the CSVs gain them plus `suggested_action` / `suggested_team` / `merge into`. |
| **Why** | 0 lines of code or an archived repo make a delete safe; a pre-filled suggestion turns most rows into a check, not a decision. |
| **Notes** | Rules: never analyzed + 0 LOC or repo archived → `delete`; one candidate repo → `move sN`; unused gate / profile → `delete`; identical gate → `merge into X`; else `decide`. GET only. Without a fetched repo list (custom properties only) these columns stay empty. Blocked by SQ-23. |
| **Done when** | `check` + `tools:test` pass; tests cover each suggestion rule and an empty GitHub repo list. |

### SQ-37: fetch: retry transient HTTP errors

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![XS](badges/size-xs.svg) |
| **What** | `Sonar.__init__` (`bootstrap/lib/sonar.py`) mounts `HTTPAdapter(max_retries=Retry(total=5, backoff_factor=1, status_forcelist=[429, 502, 503, 504]))` on its session; urllib3 comes with requests, so no new dependency. |
| **Why** | `fetch` sends ~12 GETs per project (~27,000 on the testbed's 2,244 projects) and writes only at the end: one 502, 429 or timeout ends the run with no files. |
| **Notes** | `ReadOnlySession` still refuses everything but GET / HEAD. |
| **Done when** | `check` + `tools:test` pass; `test_sonar.py` checks that the session retries those codes. |

### SQ-38: `imports.tf` / `moved_imports.tf`: quote names as HCL

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![XS](badges/size-xs.svg) |
| **What** | `bootstrap/generate/imports.py` (`idx`, `render`) and `bootstrap/generate/moved.py` (`render`) quote with `bootstrap.lib.hcl.string` instead of `json.dumps`. |
| **Why** | `json.dumps` keeps `${` / `%{`, which HCL reads as a template: a group or link named `Docs ${env}` makes `imports.tf` fail to parse. |
| **Notes** | — |
| **Done when** | `check` + `tools:test` pass; `test_imports.py` renders a name with `${` as `$${`. |
