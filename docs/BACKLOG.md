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
| SQ-48 | Bootstrap fetch: a failed binding read is recorded as "not bound" | ![open](badges/open.svg) | ![P1](badges/p1.svg) | ![S](badges/size-s.svg) |
| SQ-49 | `moved_rules.toml`: rules for the six managed types without one | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-50 | `moved:generate`: no `removed {}` for a resource still declared with zero instances | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-51 | Git-ignore `terraform.tfvars` and `*.local.tfvars` | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![XS](badges/size-xs.svg) |
| SQ-52 | Bindings while the GitHub integration stays unmanaged | ![decision](badges/decision.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| SQ-44 | Weekly cleanup scan workflow: one issue per candidate | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| SQ-45 | `approved-cleanup` label → decommission PR | ![blocked](badges/blocked.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| SQ-46 | Decommission PR for gate merge | ![blocked](badges/blocked.svg) | ![P3](badges/p3.svg) | ![S](badges/size-s.svg) |

## Items

### SQ-48: Bootstrap fetch: a failed binding read is recorded as "not bound"

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P1](badges/p1.svg) ![S](badges/size-s.svg) |
| **What** | `fetch/sonarqube.py` reads `alm_settings/get_binding` with `get_or_none`, which turns 400 / 403 / 404 into `null`. Only the "not bound" 404 should mean no binding; record other failures like `unreadable.json` and stop `generate`. |
| **Why** | A token that can't read bindings silently drops every binding from the generated data and the plan. |
| **Notes** | Found in use: `projects.json` had no bindings while the user expected some (the instance turned out to have none). Exact response for an unbound project not yet checked. |
| **Done when** | Test case for each status; bootstrap README troubleshooting updated; `check` + `tools:test` pass. |

### SQ-49: `moved_rules.toml`: rules for the six managed types without one

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | Add `[types.*]` rules for `sonarqube_alm_github`, `sonarqube_application`, `sonarqube_portfolio`, `sonarqube_permission_template_default`, `sonarqube_qualityprofile_usergroup_association`, `sonarqube_secured_setting`, with identity and force-new checked in provider 0.16.30. |
| **Why** | A takeover that changes their addresses always reports them as `no rule for type`. |
| **Notes** | `sonarqube_alm_github` can't be imported, so a force-new difference on it is unmatched, not imported. |
| **Done when** | A `test_moved.py` case per type; `check` + `tools:test` pass. |

### SQ-50: `moved:generate`: no `removed {}` for a resource still declared with zero instances

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | `plan_moves` decides "still in the configuration" from the plan's non-delete changes. A resource declared with an empty `for_each` (for example `sonarqube_alm_github.this` with `alm = {}`) has none, so a forget rule writes a `removed {}` that OpenTofu rejects. Read the declared resources from `configuration` in the plan JSON instead. |
| **Why** | The forget fails at plan time instead of being reported with the `tofu state rm` hint. |
| **Notes** | Not reproduced; follows from the code and OpenTofu's rule that `removed` must not target a declared resource. |
| **Done when** | Test case with a zero-instance resource; `check` + `tools:test` pass. |

### SQ-51: Git-ignore `terraform.tfvars` and `*.local.tfvars`

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![XS](badges/size-xs.svg) |
| **What** | Add both patterns to `.gitignore`; README "Add the GitHub integration" then says they are ignored. |
| **Why** | OpenTofu loads `terraform.tfvars` on its own, so users put secrets there; `git add .` would commit them. |
| **Notes** | `terraform.auto.tfvars.json` stays committed (no secrets). |
| **Done when** | `git check-ignore environments/main/terraform.tfvars` matches; README updated; `check` passes. |

### SQ-52: Bindings while the GitHub integration stays unmanaged

| | |
|---|---|
| **Status** | ![decision](badges/decision.svg) ![P2](badges/p2.svg) ![M](badges/size-m.svg) |
| **What** | Let `platform/alm.tf` declare an integration by key only (not managed, no secrets), so bindings can be code before its credentials exist; bootstrap writes bindings in that mode. |
| **Why** | Today bindings need a managed integration, whose create or update writes the secrets: placeholders break pull request decoration. |
| **Notes** | The user chose placeholder secrets for now (2026-11-23) and accepted the break. Decide whether this mode is still wanted. |
| **Done when** | `tofu test` case for a key-only entry; schemas and README updated; `check` + `tools:test` pass. |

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
