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
| SQ-40 | Cleanup candidates from the data files: unused gates / profiles | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-41 | `cleanup_exempt` in project / gate / profile files | ![blocked](badges/blocked.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-42 | Project candidates from a usage file | ![blocked](badges/blocked.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-43 | Bootstrap cleanup report uses the shared rules | ![blocked](badges/blocked.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-44 | Weekly cleanup scan workflow: one issue per candidate | ![blocked](badges/blocked.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| SQ-45 | `approved-cleanup` label → decommission PR | ![blocked](badges/blocked.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| SQ-46 | Decommission PR for gate merge | ![blocked](badges/blocked.svg) | ![P3](badges/p3.svg) | ![S](badges/size-s.svg) |

## Items

### SQ-40: Cleanup candidates from the data files: unused gates / profiles

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | `tools/lib/candidates.py` (rules) + `tools/candidates.py` → `.reports/candidates.json` (kind, key, rule, evidence, folder): gate unused (after `_team.yml`, `project_overrides`) and not `is_default`, gate with the same conditions as another (reported, `merge_into`), profile unused, not a language default, no child. `mise run cleanup:candidates`. |
| **Why** | Find what can be deleted day to day; today only the one-time bootstrap report does it, from a snapshot. |
| **Notes** | Local files only (no SonarQube / GitHub call). Rules match `bootstrap/generate/cleanup.py` (gate: built-in, default or most used as `merge_into`). Usage is only complete if every SonarQube project has a file (SQ-42 checks it). |
| **Done when** | The tool and its `test_candidates.py` exist; tools/README + README list it; `check` + `tools:test` pass. |

### SQ-41: `cleanup_exempt` in project / gate / profile files

| | |
|---|---|
| **Status** | ![blocked](badges/blocked.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | Optional `cleanup_exempt: "<reason> until <YYYY-MM-DD>"` in the schemas; `tools/candidates.py` skips an exempt item until the date, then reports it again (with the old reason). |
| **Why** | An owner's "keep it" must survive closed issues and be reviewable in a PR. |
| **Notes** | Decided: the exemption lives in the data files, not in issue state. Blocked by SQ-40. |
| **Done when** | Schema + candidates test cases (exempt, expired, malformed date refused); `check` + `tools:test` pass. |

### SQ-42: Project candidates from a usage file

| | |
|---|---|
| **Status** | ![blocked](badges/blocked.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | `tools/candidates.py --usage usage.json` (key, last analysis, ncloc): no analysis for 180 days, never analyzed, ncloc 0 → project candidate; a SonarQube project without a file → `unmanaged` candidate. Threshold in `CONFIG`. |
| **Why** | Stale projects need instance data; unmanaged ones (auto-created by a scanner) also make gate / profile usage incomplete. |
| **Notes** | Decided: 180 days (as bootstrap's `cleanup_after_days`); no GitHub repository signal. Never analyzed: age from creation date if the API gives one, else a candidate at once (as bootstrap). The tool reads the file; the fetch is SQ-44's. Blocked by SQ-40. |
| **Done when** | Test cases per rule + unmanaged; docs; `check` + `tools:test` pass. |

### SQ-43: Bootstrap cleanup report uses the shared rules

| | |
|---|---|
| **Status** | ![blocked](badges/blocked.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | `bootstrap/generate/cleanup.py` takes its gate / profile / project rules from `tools/lib/candidates.py` instead of its own copy. |
| **Why** | One rule set: the bootstrap report and the periodic scan never disagree. |
| **Notes** | Bootstrap only (not on `main`); bootstrap may import `tools`, never the reverse. Blocked by SQ-40, SQ-42. |
| **Done when** | Same CSV output on the bootstrap snapshot as before (or the differences explained); `check` + `tools:test` pass. |

### SQ-44: Weekly cleanup scan workflow: one issue per candidate

| | |
|---|---|
| **Status** | ![blocked](badges/blocked.svg) ![P2](badges/p2.svg) ![M](badges/size-m.svg) |
| **What** | `.github/workflows/cleanup-scan.yml` (weekly cron + `workflow_dispatch`): GET-only fetch with a read-only token → `usage.json` → `tools.candidates` → sync issues labelled `cleanup-candidate`, matched by a hidden marker (`<!-- cleanup:gate:<slug> -->`): open new, update evidence, close what is no longer a candidate. |
| **Why** | Candidates reach a human as they appear, each decided on its own. |
| **Notes** | Decided: one issue per candidate, no team notification. The fetch stays in the workflow (tools never call SonarQube). Check first, on a test instance, whether `api/components/search_projects` (`f=analysisDate`, Browse only) gives the analysis date, else `api/projects/search` (admin token). Issue text built by the tool (JSON), synced by the workflow; only the user can run it on GitHub. Blocked by SQ-42. |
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
