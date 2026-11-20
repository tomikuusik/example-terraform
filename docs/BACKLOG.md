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
| SQ-21 | Stop managing profile rules, custom rules, gate editors and plugins | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| SQ-20 | Platform data as HCL; environments with overlays and extra projects | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![L](badges/size-l.svg) |

## Items

### SQ-21: Stop managing profile rules, custom rules, gate editors and plugins

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![M](badges/size-m.svg) |
| **What** | Remove rule activations / deactivations, `sonarqube_rule` (`config/rules/`), gate `editors` and `sonarqube_plugin` from modules, schemas, bootstrap generate + imports, tests, docs; the report lists them as not managed. |
| **Why** | Real profiles hold 400–600 activations, break on rule deprecations / upgrades and clash with profile editors' UI edits; gate editors' edits are reverted; plugins need a restart and belong to the deployment. |
| **Notes** | Decided: OpenTofu creates a profile (name, language, parent, default, editors, project associations), its rules are tuned in the UI; gates stay fully in code. Do before SQ-20 (smaller platform module). |
| **Done when** | `check` + `tools:test` pass; generated data has no `rules` in profiles, no `config/rules/`, no gate editors, no plugins; a plan has none of those resources; docs updated. |


### SQ-20: Platform data as HCL; environments with overlays and extra projects

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![L](badges/size-l.svg) |
| **What** | Move `config/{conventions,instance}.yaml` + `config/alm/` to a data-only `platform/*.tf` module; move the root wiring to `modules/stack` (one `moved.tf` for renames) so each `environments/<env>` is a thin root with an overlay (`instance`, `alm`), extra `projects/`, `exclude_projects` and `project_overrides`. |
| **Why** | Platform owners work in HCL, issue-driven data stays YAML; test environments share `projects/` and differ only where they say so. |
| **Notes** | Decided: `python-hcl2` for `tools/schemas.py` (platform `.tf` literal only, `${` fails); overlay maps merge per key (`null` removes), lists/scalars replace; `conventions` never overlaid; overrides/excludes in the env's HCL, unknown key fails a precondition; gates, profiles, rules, applications, portfolios stay YAML; `var.instance_settings` replaced by the overlay; checks via `tofu test` (mock provider) + `validate` per tracked env; one commit. |
| **Done when** | `check` + `tools:test` pass; a plan against existing state shows only the `module.stack` moves; a throwaway second env with an extra, an excluded and an overridden project plans as expected; docs updated. |
