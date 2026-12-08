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
| SQ-71 | `bin.test_bin` failed 3 times in about 50 runs: `require_secrets` reported a secret that was set | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-54 | Schema-check environment project files against their own environment's platform data | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-53 | Create managed quality profiles after the managed profile they inherit from | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-44 | Weekly cleanup scan workflow: one issue per candidate | ![waiting](badges/waiting.svg) | ![P2](badges/p2.svg) | ![XS](badges/size-xs.svg) |
| SQ-45 | `approved-cleanup` label → decommission PR | ![waiting](badges/waiting.svg) | ![P2](badges/p2.svg) | ![XS](badges/size-xs.svg) |
| SQ-72 | HCL data layout: one module block per object, references between modules (branch `hcl-data`) | ![decision](badges/decision.svg) | ![P2](badges/p2.svg) | ![L](badges/size-l.svg) |
| SQ-73 | Decide how environments differ in the HCL layout | ![decision](badges/decision.svg) | ![P2](badges/p2.svg) | ![XS](badges/size-xs.svg) |
| SQ-74 | Modules that take references: `gate`, `profile`, `project`, `application`, `portfolio`; drop `modules/data` and `modules/stack` | ![blocked](badges/blocked.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| SQ-75 | Generator writes HCL: one module block per object, folder `variables.tf` / `outputs.tf`, the environment's `main.tf` | ![blocked](badges/blocked.svg) | ![P2](badges/p2.svg) | ![L](badges/size-l.svg) |
| SQ-76 | `generate/imports.py`: import addresses of the HCL layout | ![blocked](badges/blocked.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-77 | Generated folder files kept in step: `variables.tf`, `outputs.tf`, the issue form dropdowns | ![blocked](badges/blocked.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-78 | Day-to-day tools on HCL: issue form, rename, cleanup, candidates, approve | ![blocked](badges/blocked.svg) | ![P2](badges/p2.svg) | ![L](badges/size-l.svg) |
| SQ-79 | Issue action: move a project to another team | ![blocked](badges/blocked.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| SQ-80 | CI: fail a plan that deletes or replaces a project | ![blocked](badges/blocked.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-81 | Docs for the HCL layout | ![blocked](badges/blocked.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |

## Items

### SQ-71: `bin.test_bin` failed 3 times in about 50 runs: `require_secrets` reported a secret that was set

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | The first `require_secrets` case listed `secured_settings["a.secured"]` as missing although `TF_VAR_secured_settings` set it; `alm_secrets` in the same call was read right. |
| **Why** | A flaky check hides real failures, and the same code guards CI. |
| **Notes** | Seen 2026-12-08, each time on the first test run after an edit or `mise run check`; never with `bash -x`, nor in 40+ runs in a loop. Ruled out: the system `jq` (1.8.1, same result), `secret_value`, the env passed. |
| **Done when** | The cause is found and fixed, or 200 runs of `uv run python -m bin.test_bin` pass in a row. |

### SQ-54: Schema-check environment project files against their own environment's platform data

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | `schemas/project.schema.json` takes its permission sets, standard groups and `alm` keys from `environments/main`'s platform data (the base with its own file over it), and the schema hook applies it to `environments/<env>/projects/` too. |
| **Why** | An environment's project using its own set, group or integration fails the check though its plan is valid; `environments/example/projects/demo` leaves out roles and binding for that reason. |
| **Notes** | The plan already checks these names per environment (`modules/stack` validations; `environments/example/tests`). Options: per-environment schemas, or no enums for `environments/<env>/projects/`. |
| **Done when** | An environment project naming its environment's own set, group and integration passes `mise run check`; the demo uses them. |

### SQ-53: Create managed quality profiles after the managed profile they inherit from

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | `sonarqube_qualityprofile.this` is one `for_each`, so a profile whose `parent` is another managed profile may be created first and fail. |
| **Why** | Every new environment (an empty instance) hits it; the bootstrap does not, because the profiles exist and are imported. |
| **Notes** | Found in bootstrapped data planned against an empty 26.11 instance (not applied): 25 of 66 profiles inherit from a managed one, chains 3 profiles deep. Until fixed, re-running `apply` creates one level per run. |
| **Done when** | One apply on an empty instance creates every profile; covered by a `tofu test` case. |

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
| **Status** | ![waiting](badges/waiting.svg) ![P2](badges/p2.svg) ![XS](badges/size-xs.svg) |
| **What** | Built: `cleanup-to-pr.yml`, `tools/approve_cleanup.py` (projects, gates, profiles, gate merges). Left: the user's first run on GitHub. |
| **Why** | Approval to PR in one step, through the normal review and plan. |
| **Notes** | Waits on SQ-44's first real run (it creates the issues). The workflow never ran; the tool is tested offline. |
| **Done when** | The label on one issue per kind opens the expected PR (user). |

### SQ-72: HCL data layout: one module block per object, references between modules (branch `hcl-data`)

| | |
|---|---|
| **Status** | ![decision](badges/decision.svg) ![P2](badges/p2.svg) ![L](badges/size-l.svg) |
| **What** | Replace the YAML data files with `.tf` files: each data folder is a module, each object one `module` block, values passed by reference (`var.gates.strict.name`, `module.java_base.name`); environment roots wire the folders. |
| **Why** | The user asked (2026-12-08): every dependency explicit and checked by `tofu validate`; a managed parent profile is a reference, so SQ-53 goes away. |
| **Notes** | Waits for the user's go-ahead. Branch `hcl-data` from `stack-inputs`. Bootstrapped from scratch: no migration from YAML setups. `.bootstrap/raw/` and `fetch/`, `transform/` stay as they are. Sub-items SQ-73 … SQ-81. |
| **Done when** | On `hcl-data`, `mise run check` and `mise run tools:test` pass; `mise run bootstrap:try` on a raw snapshot writes data that `tofu validate`s; a testbed bootstrap's first plan shows 0 to destroy and only the expected updates. |

### SQ-73: Decide how environments differ in the HCL layout

| | |
|---|---|
| **Status** | ![decision](badges/decision.svg) ![P2](badges/p2.svg) ![XS](badges/size-xs.svg) |
| **What** | `extra_projects_dirs`, `exclude_projects` and `project_overrides` have no natural form when each team folder is a module. |
| **Why** | Every generated project file depends on the answer. |
| **Notes** | Options: (a) an environment includes or leaves out whole team folders and adds its own folders (recommended: no override code in project files); (b) an `overrides` variable per team module that every project reads with `try()`. Blocked by SQ-72. |
| **Done when** | The choice is recorded in `docs/DECISIONS.md` and SQ-75 says which form it generates. |

### SQ-74: Modules that take references: `gate`, `profile`, `project`, `application`, `portfolio`; drop `modules/data` and `modules/stack`

| | |
|---|---|
| **Status** | ![blocked](badges/blocked.svg) ![P2](badges/p2.svg) ![M](badges/size-m.svg) |
| **What** | New `modules/gate`, `application`, `portfolio`; `modules/project` takes `group_roles` and `conventions` and applies the conventions itself; each outputs what others reference (`name`, `key`). `modules/data` and `modules/stack` go. |
| **Why** | The data folders call these modules directly; nothing reads YAML. |
| **Notes** | Keep `prevent_destroy` on profiles; projects get it too (a missing `moved` block must fail, not delete). Blocked by SQ-72. |
| **Done when** | `tofu test` per module covers its inputs and the conventions; `mise run check` passes. |

### SQ-75: Generator writes HCL: one module block per object, folder `variables.tf` / `outputs.tf`, the environment's `main.tf`

| | |
|---|---|
| **Status** | ![blocked](badges/blocked.svg) ![P2](badges/p2.svg) ![L](badges/size-l.svg) |
| **What** | `generate/config` emits `data/quality_gates/<slug>.tf`, `data/quality_profiles/<lang>_<slug>.tf` (managed parent as reference), `data/projects/<team>/_team.tf` (locals) and `<key>.tf`, applications, portfolios; each folder's `variables.tf` / `outputs.tf`; `environments/main/main.tf` wiring. |
| **Why** | The bootstrap is how a setup starts; the layout exists once it writes it. |
| **Notes** | Module names from key / slug, invalid characters to `_`, `_2` on a clash (as file names today). Every value through `bootstrap/lib/hcl.string()`. Same reports (`config.md`). Blocked by SQ-73, SQ-74. |
| **Done when** | `test_config` checks the HCL for gates, profiles (parent chain), a team and its projects, views; `bootstrap:try` output passes `tofu validate`. |

### SQ-76: `generate/imports.py`: import addresses of the HCL layout

| | |
|---|---|
| **Status** | ![blocked](badges/blocked.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | Compute addresses such as `module.team_s1.module.acme_pay.sonarqube_project.this` and `module.profiles.module.java_base.…` from the generated model, not from YAML files. |
| **Why** | The first apply must adopt every existing object. |
| **Notes** | Import classes and `sonar_ids` stay. Blocked by SQ-75. |
| **Done when** | `test_imports` covers each kind at its new address; a testbed plan uses every import block. |

### SQ-77: Generated folder files kept in step: `variables.tf`, `outputs.tf`, the issue form dropdowns

| | |
|---|---|
| **Status** | ![blocked](badges/blocked.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | A tool (replacing `tools/schemas.py`) regenerates each data folder's `variables.tf` / `outputs.tf` and the issue form's team, gate and profile lists from the `.tf` files; `--check` in `mise run check`. |
| **Why** | A file added or removed by hand must not leave an output or dropdown missing. |
| **Notes** | The YAML JSON Schemas, `.vscode` / `.idea` schema mappings and the schema hooks go. Blocked by SQ-75. |
| **Done when** | Adding or deleting an object file without regenerating fails `mise run check`; the test covers both. |

### SQ-78: Day-to-day tools on HCL: issue form, rename, cleanup, candidates, approve

| | |
|---|---|
| **Status** | ![blocked](badges/blocked.svg) ![P2](badges/p2.svg) ![L](badges/size-l.svg) |
| **What** | `issue_to_project`, `rename_project`, `cleanup`, `candidates`, `approve_cleanup` read with python-hcl2 and rewrite whole one-block files through one writer in `tools/lib`; rename renames the module and writes a `moved` block in the team folder. |
| **Why** | The issue → PR flow and the cleanup flow must keep working without YAML. |
| **Notes** | Issue text reaches HCL only through the escaping writer; keys and team names keep their pattern checks. Comments in a rewritten file are lost, as with YAML today. Blocked by SQ-75, SQ-77. |
| **Done when** | Each tool's `test_*.py` passes on HCL fixtures, including an issue value with `"`, `${` and a newline. |

### SQ-79: Issue action: move a project to another team

| | |
|---|---|
| **Status** | ![blocked](badges/blocked.svg) ![P2](badges/p2.svg) ![M](badges/size-m.svg) |
| **What** | A `move` action (or a new-team field) moves the file between team folders, updates references in applications and portfolios, and writes root `moved` blocks in every environment that includes both folders. |
| **Why** | Moving between teams is a manual PR today, and in this layout it changes the address. |
| **Notes** | A cross-module `moved` block only works in the root module. Blocked by SQ-78. |
| **Done when** | `test_issue_to_project` covers a move with two environments; the PR's plan shows a move, 0 to destroy. |

### SQ-80: CI: fail a plan that deletes or replaces a project

| | |
|---|---|
| **Status** | ![blocked](badges/blocked.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | `bin/tofu-plan` (or a step after it) exits non-zero when `plan.json` deletes or replaces a `sonarqube_project`, naming each. |
| **Why** | A missing or wrong `moved` block from a rename or move must stop the run, not reach apply. |
| **Notes** | Independent of HCL: could also go on `stack-inputs`. A deliberate delete needs `state rm` first (README), so it never plans a delete. Blocked by SQ-72. |
| **Done when** | `bin/test_bin.py` covers a plan with a project delete, a replace, and none. |

### SQ-81: Docs for the HCL layout

| | |
|---|---|
| **Status** | ![blocked](badges/blocked.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | README (layout, add a project / gate / profile, precedence), bootstrap README, tools README, `docs/DECISIONS.md`, `AGENTS.md` (generated files, checks) describe `.tf` data. |
| **Why** | The YAML docs would be wrong on `hcl-data`. |
| **Notes** | Blocked by SQ-75 … SQ-80. |
| **Done when** | No doc on `hcl-data` mentions YAML data files; every command in the docs runs. |
