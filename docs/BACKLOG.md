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
| SQ-151 | Dependency updates and the issue-to-PR workflows | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![S](badges/size-s.svg) |
| SQ-152 | Small issue-flow defects | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![S](badges/size-s.svg) |
| SQ-153 | One home for a project attribute and for a check name | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![S](badges/size-s.svg) |
| SQ-154 | Module details: outputs, defaults and dependencies | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![S](badges/size-s.svg) |
| SQ-140 | A misspelled key in `environments/base.tfvars.json` is dropped silently and plans destroys | ![open](badges/open.svg) | ![P1](badges/p1.svg) | ![S](badges/size-s.svg) |
| SQ-141 | The shared base holds production's host: a root without its own host plans against production | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-142 | Root tests: none for `main`, `example` pinned to production data, no plan of filled data folders | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| SQ-143 | The `portfolio` module's defaults describe a portfolio the provider refuses | ![open](badges/open.svg) | ![P1](badges/p1.svg) | ![S](badges/size-s.svg) |
| SQ-144 | Module interfaces: validate at the boundary, `nullable = false`, set types | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| SQ-145 | `platform`: one setting key can be owned by three resources; a missing ALM secret fails with raw index errors | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-146 | `gate`: conditions keyed by position; the instance default is a per-gate flag | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-147 | Inputs that `ignore_changes` turns into silent no-ops | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-148 | `exclude_standard_groups` and empty role sets leave the template's grants in place | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-149 | Typed wiring between roots, data folders and modules | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![M](badges/size-m.svg) |
| SQ-150 | Verify on the testbed what the mock provider cannot show | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![M](badges/size-m.svg) |
| SQ-129 | A second `generate` run loses the imports of the first | ![open](badges/open.svg) | ![P1](badges/p1.svg) | ![M](badges/size-m.svg) |
| SQ-130 | Reserved names: a key or name that equals a generated file or a data kind is lost | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-131 | The generated issue form has an empty dropdown and a YAML anchor | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![XS](badges/size-xs.svg) |
| SQ-132 | A form label inside an answer overrides the earlier answer | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![XS](badges/size-xs.svg) |
| SQ-133 | Rename and delete drop the other blocks of an application or portfolio file | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-134 | A plan the guard refuses stays applicable locally | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![XS](badges/size-xs.svg) |
| SQ-135 | Tags: a team move keeps the old service tag; the Tags field accepts a second `sof-` tag | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-136 | `moved` blocks pile up and break a later create of an old key | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![S](badges/size-s.svg) |
| SQ-137 | `hcl.key` writes a key with a trailing newline bare | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![XS](badges/size-xs.svg) |
| SQ-138 | Tests that assert too little or depend on the real repository | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![S](badges/size-s.svg) |
| SQ-139 | Bootstrap details to verify: `moved.py` default, tag case, duplicated import IDs | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![S](badges/size-s.svg) |
| SQ-109 | One definition of an environment and one base-plus-environment merge | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| SQ-110 | Trim `sonar-iac.toml` to the keys the whole repository honours | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![S](badges/size-s.svg) |
| SQ-111 | Make the image reproducible and cheaper to build | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| SQ-112 | Secret values on command lines, and a hand-made secrets file deleted | ![open](badges/open.svg) | ![P1](badges/p1.svg) | ![S](badges/size-s.svg) |
| SQ-113 | Secrets in pull-request plans: who can read the admin token | ![decision](badges/decision.svg) | ![P1](badges/p1.svg) | ![S](badges/size-s.svg) |
| SQ-114 | `sonar-iac cleanup` regenerates every folder after each move | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-115 | The bootstrap is not deletable as one folder | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![M](badges/size-m.svg) |
| SQ-116 | Bootstrap internals: typed step calls, HCL-era model keys, smaller writer | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![M](badges/size-m.svg) |
| SQ-117 | Stale references in code and docs | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![S](badges/size-s.svg) |
| SQ-118 | Small code cleanups and a wider ruff rule set | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![S](badges/size-s.svg) |
| SQ-119 | Tests depend on the developer's mise and on import-time state | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-120 | `bin/check`: show the failing tofu test, cache providers | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![S](badges/size-s.svg) |
| SQ-121 | Workflows: `timeout-minutes` on every job, a pinned runner image | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![XS](badges/size-xs.svg) |
| SQ-122 | Cleanup flow gaps: exemptions re-checked, no silent issue cap | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-123 | Data format: HCL module per file, or data files with `for_each` | ![decision](badges/decision.svg) | ![P2](badges/p2.svg) | ![L](badges/size-l.svg) |
| SQ-124 | State size: one state of ~17,500 resources per environment | ![decision](badges/decision.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| SQ-125 | Say what the data files do not control, and offer a drift report | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-126 | State encryption | ![decision](badges/decision.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-127 | What the `test` environment is: full copy of production data, or a fixture | ![decision](badges/decision.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| SQ-128 | Build the CI image once and reuse it from a registry | ![decision](badges/decision.svg) | ![P3](badges/p3.svg) | ![S](badges/size-s.svg) |
| SQ-100 | `prevent_destroy` does not stop a delete when a project or profile file is removed: guard every destroy | ![open](badges/open.svg) | ![P1](badges/p1.svg) | ![M](badges/size-m.svg) |
| SQ-101 | Delete a project with a `removed` block in its team folder instead of `tofu state rm` | ![open](badges/open.svg) | ![P1](badges/p1.svg) | ![M](badges/size-m.svg) |
| SQ-102 | CI concurrency: a PR plan can cancel a pending apply; the sealed plan expires before a late approval | ![open](badges/open.svg) | ![P1](badges/p1.svg) | ![S](badges/size-s.svg) |
| SQ-103 | CI order: apply only after the checks pass, and `test` before `main` | ![open](badges/open.svg) | ![P1](badges/p1.svg) | ![S](badges/size-s.svg) |
| SQ-104 | A project key used twice passes every check: `folders` must fail | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-105 | The CLI prints tracebacks on ordinary bad input | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-106 | Module tests run provider 0.16.31 while the environments apply 0.16.30 | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-107 | Encrypt plans with OpenTofu's native encryption and delete `bin/plan-file` | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| SQ-97 | First run of the rebuilt workflows on GitHub | ![waiting](badges/waiting.svg) | ![P1](badges/p1.svg) | ![S](badges/size-s.svg) |
| SQ-71 | `tests/bin/test_bin.py` failed 3 times in about 50 runs: `require_secrets` reported a secret that was set | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-54 | Schema-check environment project files against their own environment's platform data | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-53 | Create managed quality profiles after the managed profile they inherit from | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-44 | Weekly cleanup scan workflow: one issue per candidate | ![waiting](badges/waiting.svg) | ![P2](badges/p2.svg) | ![XS](badges/size-xs.svg) |
| SQ-45 | `approved-cleanup` label → decommission PR | ![waiting](badges/waiting.svg) | ![P2](badges/p2.svg) | ![XS](badges/size-xs.svg) |
| SQ-98 | Integrate the branches into main, keep the testbed on experiment, retire the old branches (history kept) | ![deferred](badges/deferred.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| SQ-96 | Compute import addresses from the data files, not from the last `generate`'s model | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![M](badges/size-m.svg) |

## Items

### SQ-151: Dependency updates and the issue-to-PR workflows

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![S](badges/size-s.svg) |
| **What** | No Dependabot or Renovate config keeps the action SHA pins, the tool versions (`mise.toml` and the `Dockerfile` together) or `uv.lock` current: add one. `issue-to-pr.yml` runs on the `approved-request` label without checking that the issue came from the `sonarqube-request` form; `issue-to-pr.yml` and `cleanup-to-pr.yml` are near-copies: one reusable workflow or one `bin/` script. |
| **Why** | Pins age silently; a mislabelled issue of another kind reaches the parser. |
| **Notes** | Clean maintainability review 2026-12-08 (L5); the missing config and the label condition are confirmed. |
| **Done when** | The update config exists and its PRs pass the version test; the workflow checks the form label; one copy of the issue-to-PR steps. |

### SQ-152: Small issue-flow defects

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![S](badges/size-s.svg) |
| **What** | Check and fix: a `removed` block address is wrong when a key contains `]`; the plan summary mislabels setting keys that contain dots; the rename message names a `moved` block that was not written; `create` checks the key against `main`'s pattern only while `rename` checks every environment; renaming a team folder re-addresses every project and no tool writes the root `moved` blocks. |
| **Why** | Each gives a wrong message or a refused plan for an ordinary request. |
| **Notes** | Ponytail audit 2026-12-08 (the six smaller findings; `plan-csv` `.format` and the match-pattern crash are in SQ-105), Terraform piece review 2026-12-09 (data F5). Not re-checked. |
| **Done when** | A test per case; a team rename command or a documented manual step. |

### SQ-153: One home for a project attribute and for a check name

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![S](badges/size-s.svg) |
| **What** | Adding a project attribute touches 7 to 9 places, with the field list held four times (`projects.FIELDS`, `teams.py`, `resources.KINDS`, the bootstrap mapper); adding a CI check touches `bin/check`, `.pre-commit-config.yaml`, `mise.toml` and `tests/bin`. Derive the lists from one source, or add a test that they agree. |
| **Why** | A field or check added in one place and missed in another fails late or not at all. |
| **Notes** | Clean maintainability review 2026-12-08 (extensibility traces). |
| **Done when** | Adding a field or a check in one place is enough, or a test names the place that was missed. |

### SQ-154: Module details: outputs, defaults and dependencies

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![S](badges/size-s.svg) |
| **What** | `profile` outputs also `language` and `key` (so a language/profile mismatch can be checked); `gate` outputs `id`; `portfolio` does not expose branches and the generator does not report dropped branch selections; the `example` webhook has no `secret`; `project` leaves `summary_comment_enabled = null` to the provider default; `platform`'s `after` is an untyped `any` for `depends_on`, and only `sonarqube_setting.this` waits for the secured settings; `locals` sits in `platform/outputs.tf`; tags are rewritten silently instead of rejected (`modules/project/main.tf:3`). |
| **Why** | Each is small; together they make the modules harder to read and to trust. |
| **Notes** | Terraform piece review 2026-12-09 (profile F7, gate F6, portfolio F8, env-example F8, project, platform F7 F9), Clean sceptical review 2026-12-08 (F15). |
| **Done when** | Each point is changed or recorded as a choice in the docs. |

### SQ-140: A misspelled key in `environments/base.tfvars.json` is dropped silently and plans destroys

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P1](badges/p1.svg) ![S](badges/size-s.svg) |
| **What** | `environments/*/base.tf` reads the base with `jsondecode(file())` and `try(local.base.<key>, <fallback>)`, so nothing checks its keys or types. Fail on an unknown key (a precondition on `setsubtract(keys(local.base), [known keys])`), or decode it through one typed `object({ … optional … })`; keep each fallback default in one place (today also in `modules/platform/variables.tf` and `platform.py`). Give an environment an explicit opt-out for `new_code_period` (null means "inherit", contrary to the variable's description). |
| **Why** | Renaming `multi_settings` to `multi_setings` passed every check and dropped two resources from the plan: on real state, two destroys on production, applied on push. |
| **Notes** | Terraform piece review 2026-12-09 (env-main F1, F4; env-example F6), reproduced by the reviewer. The merge is defined three times: SQ-109. |
| **Done when** | A `tofu test` run with an unknown base key fails with a message naming the key; the opt-out has a test. |

### SQ-141: The shared base holds production's host: a root without its own host plans against production

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | `environments/base.tfvars.json` carries `sonar_host`, `sonar.core.serverBaseURL` and the logo URL of production; `base.tf` falls back to them and `providers.tf` uses the result. Move the host and URL settings to `environments/main/terraform.auto.tfvars.json`, and add a precondition that every root sets its own host (and that `example` never targets main's). |
| **Why** | A new root, or `example` with a lost tfvars line, plans creates against the production instance with an empty state; `bin/tofu-plan example` is accepted. |
| **Notes** | Terraform piece review 2026-12-09 (env-main F2, env-example F4). Whether `SONAR_HOST_<ENV>` overrides the configured host is not checked. |
| **Done when** | A test: a root with no host of its own fails at plan; `example`'s host differs from main's. |

### SQ-142: Root tests: none for `main`, `example` pinned to production data, no plan of filled data folders

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![M](badges/size-m.svg) |
| **What** | `environments/main` has no `tests/` (`0 passed`); `environments/example/tests` asserts exact equality on base settings and permission sets, so any new base value breaks it; no `tofu test` plans a data folder with content, so the gate → project → application → portfolio wiring and the multi-team `merge` are checked only as generated text. Add a mock-provider plan test for `main` with resource counts and keys; assert only what `example` adds; add a fixture root with one gate, one profile, two team folders, an application and a portfolio, generated in the test. |
| **Why** | A broken wiring or a dropped resource (as in SQ-140) passes every check today. |
| **Notes** | Terraform piece review 2026-12-09 (env-main F3, env-example F2 F3, data F2). Assertion quality in general: SQ-138. |
| **Done when** | The three tests exist and fail on a mutation of the wiring (one reviewer-style mutation per test). |

### SQ-143: The `portfolio` module's defaults describe a portfolio the provider refuses

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P1](badges/p1.svg) ![S](badges/size-s.svg) |
| **What** | `selection_mode` defaults to `MANUAL` with `projects = []`; the provider (`validatePortfolioResource`) requires a project for `MANUAL`, a `regexp` for `REGEXP` and tags for `TAGS`, and the mock plan does not show it. `NONE`, which an applications-only portfolio from the generator needs, is not a documented value. Add cross-variable validations for each mode, enum validations, non-empty `key` / `name`, `description` `default = ""` and `nullable = false`, `set(string)` for `projects` and `applications`, and default `selection_mode` to `NONE` (or derive it). |
| **Why** | Errors surface at apply, inside a module line the caller did not write; the generator's applications-only portfolios may fail. |
| **Notes** | Terraform piece review 2026-12-09 (portfolio F1, F2, F4, F5). Where the provider runs the check (plan or apply) is not verified: SQ-150. |
| **Done when** | `expect_failures` runs for each invalid combination; a run per selection mode passes. |

### SQ-144: Module interfaces: validate at the boundary, `nullable = false`, set types

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![M](badges/size-m.svg) |
| **What** | Add the missing validations and types the piece reviews reproduced: `project` (empty or invalid tags after normalising, link name and URL, `new_code_period` value per type, `nullable = false` on `name` / `key`, null profile values, settings checks on their own variable); `gate` (non-empty name up to 100 characters, not `Sonar way`, `op` in `GT`/`LT`, non-empty metric, one condition per metric); `profile` (non-empty `name` without `/`, `language` pattern, no `;` / `=` in rule params, non-empty editors as `set(string)`); `application` (key charset, non-empty name and project keys, tag format, `set(string)` for `projects` and `tags`, `nullable = false`); `platform` (`nullable = false` and empty defaults for optional maps, `project_key_pattern` must compile); every `cleanup_exempt` date must parse, not only match `\d{4}-\d{2}-\d{2}`. |
| **Why** | Bad input from an issue or a hand edit passes plan and fails at apply, or reaches SonarQube; duplicates in lists collapse silently. |
| **Notes** | Terraform piece review 2026-12-09 (project F4 F5, gate F4 F5, profile F5 F6, application F1 F2, platform F5 F6). Each module also gets an `expect_failures` run per validation (SQ-138). |
| **Done when** | Each listed input has a validation and an `expect_failures` run; `tofu test` passes in every module. |

### SQ-145: `platform`: one setting key can be owned by three resources; a missing ALM secret fails with raw index errors

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | A key may appear in `settings`, `multi_settings` and `field_settings` at once (three `sonarqube_setting` resources for one key, last writer wins); moving a key between maps is an unordered destroy and create. Validate that the three key sets are disjoint (or merge them into one typed variable with `moved` blocks). Add a precondition on `sonarqube_alm_github.this` that `alm_secrets` has the key, as the secured setting already has. |
| **Why** | A perpetual diff, or a setting left unset while state says it is set. |
| **Notes** | Terraform piece review 2026-12-09 (platform F2, F3), reproduced by the reviewer. |
| **Done when** | `expect_failures` runs for a duplicate key and for a missing ALM secret. |

### SQ-146: `gate`: conditions keyed by position; the instance default is a per-gate flag

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | `conditions` is a list, so reordering rewrites every condition in place; take a map keyed by metric. Nothing stops two gates from setting `is_default = true`, and removing the default gate likely resets the instance default to `Sonar way` (provider behaviour, unverified): output `is_default`, check at most one in the root (or one `default_gate` value), and refuse to remove the default gate in the cleanup tools. |
| **Why** | Plan noise on reorder; a silent change of every unassigned project's gate. |
| **Notes** | Terraform piece review 2026-12-09 (gate F2, F3). The read-back order of conditions is in SQ-150. |
| **Done when** | Reordering conditions plans no change; a second default gate fails at plan. |

### SQ-147: Inputs that `ignore_changes` turns into silent no-ops

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | `profile` ignores `parent` and `is_default` after creation (`main.tf:9`) and `project` ignores `name`: an edit is accepted and does nothing, and `candidates.py` decides "unused profile" from those fields. Keep `ignore_changes` where a change would force a replace, but add a `check` block (warning) or postcondition comparing the input with `self`, naming the manual step. |
| **Why** | The data files drift from SonarQube without any signal. |
| **Notes** | Terraform piece review 2026-12-09 (profile F2, project F7), reproduced with the mock provider. |
| **Done when** | A mock test: changing `parent` after apply raises the warning. |

### SQ-148: `exclude_standard_groups` and empty role sets leave the template's grants in place

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | The default permission template grants every standard group on project creation; `modules/project` filters excluded groups and empty role sets out of its `for_each`, so nothing removes those grants. Reject a group in both `group_roles` and `exclude_standard_groups`; for the revocation, either keep a resource with an empty permission set (if the provider accepts one) or grant standard groups per project instead of through the template. |
| **Why** | A project that excludes a standard group still grants it access. |
| **Notes** | Terraform piece review 2026-12-09 (project F1). The server-side effect is not verified against an instance (SQ-150). What the data files do not control in general: SQ-125. |
| **Done when** | A testbed run: a project with an excluded standard group has no grant for it after apply. |

### SQ-149: Typed wiring between roots, data folders and modules

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![M](badges/size-m.svg) |
| **What** | Every generated data-folder variable is `type = any`, gate and profile outputs export whole module objects although described as "(name)", the roots type `alm_secrets` as `any`, and `example` ties a group to its grants by a repeated string plus `depends_on` / `after`. Generate `map(string)` / `map(object({ name = string }))` and the `conventions` type; emit `{ name = module.<m>.name }`; copy the module's `alm_secrets` type into the roots; wire the example group by reference; raise in `teams()` on a team `ident` collision (`a-b` and `a_b`); add `required_version` to the generated `terraform.tf`; make the platform dependency implicit through `conventions` instead of `depends_on` on every team module. |
| **Why** | A wrong wiring is caught late or not at all, far from its cause. |
| **Notes** | Terraform piece review 2026-12-09 (data F4 F5 F7, env-main F7, env-example F1 F5). |
| **Done when** | `tofu validate` rejects a wrongly typed wiring at the module boundary; a test covers the ident collision. |

### SQ-150: Verify on the testbed what the mock provider cannot show

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![M](badges/size-m.svg) |
| **What** | Settle each with an import or apply, then a second plan, on the testbed, and record the result as a test or a validation: the `setting` block order of a project; gate condition order; portfolio tag order; when the portfolio mode check runs; whether removing a profile rule override deactivates an inherited rule, and whether `severity = null` diffs; private-to-public permission order; that a `key` change on an application and a `visibility` change on a portfolio replace; what destroying the default permission template, a new-code period or the default gate does; whether `SONAR_HOST_<ENV>` overrides the configured host. |
| **Why** | Each is a possible perpetual diff, a replace, or a silent change that `tofu test` with mocks cannot see. |
| **Notes** | Terraform piece review 2026-12-09 (project, profile F4, gate F2 F3, application F5, portfolio F1 F3 F5, platform F1, env-main F2). Testbed work happens on `experiment` only. Also (Clean sceptical review 2026-12-08 F12): permissions on keys with `:` are created "idempotently" instead of imported. |
| **Done when** | Each question has a recorded answer, and each confirmed problem an item or a fix. |

### SQ-129: A second `generate` run loses the imports of the first

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P1](badges/p1.svg) ![M](badges/size-m.svg) |
| **What** | `write.py` records in `written.json` and `model.json` only what this run wrote, and `imports.py` builds `imports.tf` from them. A rerun without `--force` writes nothing, so `imports.tf` is rewritten empty; `--onboard a` then `--onboard b` loses a's imports, and a non-main environment gets imports for the last run only. Merge with the previous `written.json` / `model.json` unless `--force`; `reset` already clears them. |
| **Why** | The next plan wants to create objects that exist: the apply fails or overwrites them. |
| **Notes** | Ponytail audit 2026-12-08 (#2, #6), reproduced by the audit; confirmed in `write.py`: `written.json` holds only this run's paths. Related: SQ-96 (import addresses from the data files) would remove the dependency on the model. |
| **Done when** | Tests: generate twice, and onboard two folders in turn; `imports.tf` of `main` and `test` keeps every import. |

### SQ-130: Reserved names: a key or name that equals a generated file or a data kind is lost

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | A project key or gate name `terraform`, `outputs`, `variables`, `_team` or `moved` is written over by, or into, a generated file (`TeamFolder.file_for`, the bootstrap's name picker); a team folder named `applications`, `portfolios` or `quality_*` gets that kind's `variables.tf` / `outputs.tf` (`folders.py`: kind from the last path part). One set of reserved names, refused by the tools and avoided by the bootstrap. |
| **Why** | The object is silently dropped or becomes invisible to rename and delete; `teams.tf` passes inputs the folder does not declare. |
| **Notes** | Ponytail audit 2026-12-08 (#3: key `moved` reproduced), Clean maintainability review 2026-12-08 (L1: team `applications` reproduced). |
| **Done when** | Tests: create with each reserved key is refused; the bootstrap renames such a file; a team named `applications` is refused. |

### SQ-131: The generated issue form has an empty dropdown and a YAML anchor

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![XS](badges/size-xs.svg) |
| **What** | `.github/ISSUE_TEMPLATE/sonarqube-project.yml` has `options: &id001 []` and `options: *id001`: PyYAML writes the shared list as an anchor, and with no team folder the list is empty. GitHub requires at least one option. Dump a copy of the list for each dropdown, and leave out the team dropdowns while there are no teams. |
| **Why** | GitHub likely refuses the form, so the first team cannot be requested through it. |
| **Notes** | Ponytail audit 2026-12-08 (#4); the anchor and the empty list are confirmed in the committed file. GitHub's behaviour is not checked (SQ-97 runs the flow). |
| **Done when** | The generated form has no `&` / `*` anchor and no empty `options`; a test checks both. |

### SQ-132: A form label inside an answer overrides the earlier answer

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![XS](badges/size-xs.svg) |
| **What** | `issue_form.parse` starts a new field at every `### <label>` line, so a "Why?" text with `### Action` / `delete` / `### Project key` / `acme:victim` turns a create into a delete of another project. Refuse a body in which a form label appears twice. |
| **Why** | The PR does something other than the issue's visible answers say; only PR review catches it. |
| **Notes** | Ponytail audit 2026-12-08 (#7), reproduced by the audit; confirmed by reading `issue_form.py`. |
| **Done when** | A test with a repeated label is refused with a clear message. |

### SQ-133: Rename and delete drop the other blocks of an application or portfolio file

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | `projects.view_edits` replaces a file that lists the project with the one block it edited, so a file with modules `one` and `two` keeps only `one`. Refuse a view file with more than one block (as `projects.read` does for project files), or edit the block in place. |
| **Why** | The next apply deletes the dropped application or portfolio in SonarQube. |
| **Notes** | Ponytail audit 2026-12-08 (#8), reproduced by the audit; confirmed in `projects.py`. |
| **Done when** | A test renames a project listed in a two-block view file: both blocks survive, or the tool refuses. |

### SQ-134: A plan the guard refuses stays applicable locally

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![XS](badges/size-xs.svg) |
| **What** | `bin/tofu-plan` writes `plan.tfplan` before `bin/project-guard` runs, and `bin/tofu-apply` applies any plan file. Delete the plan when the guard refuses. |
| **Why** | `bin/tofu-apply main` after an ignored refusal deletes a project. CI is safe (`needs: plan`). |
| **Notes** | Ponytail audit 2026-12-08 (#10), Clean sceptical review 2026-12-08 (F8); confirmed by reading `bin/tofu-plan`. |
| **Done when** | A `tests/bin` case: a refused plan leaves no `plan.tfplan`. |

### SQ-135: Tags: a team move keeps the old service tag; the Tags field accepts a second `sof-` tag

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | `issue_actions` drops `service-` tags before resolving the old team's values, so a move from `s12` to `s13` keeps `service-12` next to `service-13`; the Tags field keeps the existing `sof-` / `service-` tags and accepts new ones with those prefixes. Refuse the prefixes in the Tags field and drop the old team's tags after resolving them. |
| **Why** | Reports grouped by service or SOF code count the project twice. |
| **Notes** | Clean sceptical review 2026-12-08 (F7), Ponytail audit 2026-12-08 (#15), both reproduced by the reviewers, not re-run. The prefixes' single home is in SQ-118. |
| **Done when** | Tests: a move leaves only the new team's service tag; `sof-2` in the Tags field is refused. |

### SQ-136: `moved` blocks pile up and break a later create of an old key

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![S](badges/size-s.svg) |
| **What** | Rename `a` to `b`, back to `a`, then move it to another team: creating a new `b` fails with `Moved object still exists`. Drop the `moved` blocks a create conflicts with, and prune those whose source no environment's state holds (the bootstrap can check state; the day-to-day tool cannot, so at least the create case). |
| **Why** | The check refuses the PR, so nothing is misapplied, but the issue flow is stuck until someone edits `moved.tf` by hand. |
| **Notes** | Clean sceptical review 2026-12-08 (F9), reproduced by the reviewer. |
| **Done when** | A test of that sequence creates `b` and passes `tofu validate`. |

### SQ-137: `hcl.key` writes a key with a trailing newline bare

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![XS](badges/size-xs.svg) |
| **What** | `KEY.match` with `$` accepts `"a\n"`, so the file does not parse. Use `KEY.fullmatch`. |
| **Why** | A SonarQube group or link name ending in a newline breaks the bootstrap output. |
| **Notes** | Ponytail audit 2026-12-08 (#16); confirmed in `hcl.py`. |
| **Done when** | A test: `key("a\n")` is quoted. |

### SQ-138: Tests that assert too little or depend on the real repository

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![S](badges/size-s.svg) |
| **What** | `refused()` in `tests/test_issue_to_project.py` checks only the exception type; `environments/test/tests/test.tftest.hcl` compares two empty maps; the `setting_key` run in `modules/project/tests/project.tftest.hcl` triggers two validations at once; `test_environments_list` pins `["main", "test"]` from the real repo; `modules/application` and `modules/portfolio` have one test each and no validation of `visibility` / `selection_mode`. |
| **Why** | A refusal for the wrong reason passes; adding an environment breaks an unrelated test. |
| **Notes** | Clean maintainability review 2026-12-08 (Tests), Clean sceptical review 2026-12-08 (F15). Terraform piece review 2026-12-09: three deliberate bugs in `gate` (`is_default`, swapped condition fields, a never-matching regex) passed the tests: assert conditions by value; add an all-inputs-set run in `project`, positive `multi_settings` / `field_settings` / `conventions` runs in `platform`, the defaults path and output in `profile`, `null_means_default` in `application`, one run per selection mode in `portfolio`; compare with `jsonencode` on both sides in `example` (tuple-versus-list asserts). |
| **Done when** | Each case asserts the message or the value it is about; the environment test uses a fixture repo; the two modules validate and test their enums. |

### SQ-139: Bootstrap details to verify: `moved.py` default, tag case, duplicated import IDs

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![S](badges/size-s.svg) |
| **What** | Check and fix if real: `moved.py:93` uses `setdefault`, which does not replace a null attribute, so the rule may never fire on real plan JSON; derived tags are written with their raw case (`hcl.py:103`) but compared lower-cased (`projects.py:29`); `moved_rules.toml` repeats the import IDs of `resources.py`. |
| **Why** | A move rule that never fires leaves a destroy-and-create in the plan. |
| **Notes** | Clean maintainability review 2026-12-08 (L7), from a helper's read-through that the reviewer did not re-check. Unverified. |
| **Done when** | Each claim is reproduced in a test and fixed, or noted here as not a defect. |

### SQ-109: One definition of an environment and one base-plus-environment merge

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![M](badges/size-m.svg) |
| **What** | "Which environments exist" is defined three ways (`platform.py` `*/main.tf`, `tofu-functions.sh` and `bin/environments` `*/terraform.tf`); the merge of `base.tfvars.json` with an environment is written three times (`environments/*/base.tf`, `platform.py`, jq in `tofu-functions.sh`). Make `bin/environments` (or one Python command bash calls) the only list, and one implementation of the merge that the others call or that a test compares. |
| **Why** | Three definitions disagree today (`example` is in one list, not another) and nothing tests that the merges agree. |
| **Notes** | Maintainability review 2026-12-08 (M2), Sceptical review 2026-12-08 (#11, #13). Also from #11: `alm_secrets` is `any`, `base.tfvars.json` bypasses the root variable types, and an environment cannot unset a base `new_code_period` (null means "use the base"). Terraform piece review 2026-12-09 (env-main F6, data F6): `main.tf`, `outputs.tf` and `providers.tf` of the roots are copies the `same-root-files` check does not compare. |
| **Done when** | A test runs the three merge paths on one fixture and compares; `bin/environments`, `bin/tofu-*` and `sonar-iac` list the same environments. |

### SQ-110: Trim `sonar-iac.toml` to the keys the whole repository honours

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![S](badges/size-s.svg) |
| **What** | Remove the config keys that bash, HCL, workflows and pre-commit do not read (`data_dir`, `environments_dir`, `main_environment`, `sample_environments` …) or make every consumer read them; keep what the tests need. |
| **Why** | Changing such a key today gives a repository where Python and everything else disagree; ~80 lines of loader for 12 keys. |
| **Notes** | Maintainability review 2026-12-08 (M2). |
| **Done when** | Every key left in `sonar-iac.toml` is read by every consumer of that value; a test changes each one and runs the checks. |

### SQ-111: Make the image reproducible and cheaper to build

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![M](badges/size-m.svg) |
| **What** | Pin `debian:trixie-slim` by digest and the apt packages; pin every tool's SHA-256 as an `ARG` (checked by `tests/test_versions.py`), not the checksum file of the same release; pin the Python patch version; `uv sync --frozen --no-install-project` before `COPY src`; correct the README `docker run` example (`--user`). |
| **Why** | "Every download is checked against a checksum" detects corruption, not a replaced release; any Python edit rebuilds the dependency layer; the README example leaves root-owned files. |
| **Notes** | Maintainability review 2026-12-08 (M3), Sceptical review 2026-12-08 (#14). Building once and reusing the image from a registry is SQ-128 (an owner decision). |
| **Done when** | `hadolint` passes; a test fails when an `ARG` hash is missing; editing `src/` leaves the dependency layer cached. |

### SQ-112: Secret values on command lines, and a hand-made secrets file deleted

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P1](badges/p1.svg) ![S](badges/size-s.svg) |
| **What** | Feed decrypted secrets to jq through stdin or a file descriptor, not `--argjson` (`bin/tofu-functions.sh`); `bin/sonar-usage` passes the token with `curl --config -`; `bin/tofu-check` and `bin/tofu-plan` delete `secrets.auto.tfvars.json` only if `decrypt_secrets` wrote it. |
| **Why** | A value on argv is visible to every process on the runner and contradicts the scripts' own claim; a hand-made file that `secret_value` supports is silently destroyed. |
| **Notes** | Maintainability review 2026-12-08 (M5). |
| **Done when** | A test runs the scripts with a fake `jq`/`curl` that logs argv: no value appears; a hand-made `secrets.auto.tfvars.json` survives `bin/tofu-check`. |

### SQ-113: Secrets in pull-request plans: who can read the admin token

| | |
|---|---|
| **Status** | ![decision](badges/decision.svg) ![P1](badges/p1.svg) ![S](badges/size-s.svg) |
| **What** | PR plans run the PR's own code with the plan environment's secrets (`SONAR_TOKEN`, backend token, `ALM_SECRETS`, `SOPS_AGE_KEY`), and the README tells the owner to put the same token in `<env>-plan` and `<env>`. Options: (a, recommended) required reviewers on `<env>-plan` are mandatory, and the plan environment gets its own read-only token where the backend allows; (b) plan only after merge, no PR plans with secrets; (c) keep the documented risk. |
| **Why** | Anyone who can push a branch can read the admin token today. |
| **Notes** | Maintainability review 2026-12-08 (M6), Sceptical review 2026-12-08 (#4). Owner decides. |
| **Done when** | The owner picks an option; then the README "Set up once" and `environment.yml` match it. |

### SQ-114: `sonar-iac cleanup` regenerates every folder after each move

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | Do all moves, call `folders.update` once, then write the root moves (`cleanup.py`). |
| **Why** | 0.6 s per move at 500 projects; a CSV of a few hundred moves takes minutes on a 2,200-project repo. |
| **Notes** | Maintainability review 2026-12-08 (M7), measured. |
| **Done when** | A test with 200 moves calls `folders.update` once and runs in under 5 s. |

### SQ-115: The bootstrap is not deletable as one folder

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![M](badges/size-m.svg) |
| **What** | Deleting `bootstrap/` needs edits in `pyproject.toml` (script, wheel packages, mypy, pytest), `Dockerfile`, `.dockerignore`, `mise.toml`, `bin/check` and `.pre-commit-config.yaml`; `requests` and `truststore` are core dependencies only it uses. Make it a uv workspace member with its own dependencies, so the deletion is the folder plus one workspace line, and document the exact steps. |
| **Why** | AGENTS.md and the decommission guide promise a one-folder delete. |
| **Notes** | Maintainability review 2026-12-08 (M8). |
| **Done when** | A test copies the repo, deletes `bootstrap/` and the documented lines, and both checks pass. |

### SQ-116: Bootstrap internals: typed step calls, HCL-era model keys, smaller writer

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![M](badges/size-m.svg) |
| **What** | Steps call parts with typed options instead of building and re-parsing argv (`bootstrap/.../cli.py`); the generator model drops the YAML-era `.yaml` / `_team.yml` pseudo-paths; split `write.py`'s eight jobs; `truststore` injected when a fetch starts, not at import; `active_rules` uses `Sonar.pages`; one session per thread; tests for `export_all`, `export_project`, `export_instance` and `fetch/github.py` with a fake API. |
| **Why** | Each of these costs every later change to the bootstrap; `fetch/sonarqube.py` is 54 % covered. |
| **Notes** | Maintainability review 2026-12-08 (M10), Sceptical review 2026-12-08 (#12: `.yml` paths). |
| **Done when** | Byte-for-byte output unchanged on the testbed snapshot (as SQ-89); `fetch/` coverage over 85 %. |

### SQ-117: Stale references in code and docs

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![S](badges/size-s.svg) |
| **What** | `tools/candidates.py` in `modules/{gate,profile,project}/variables.tf`; backlog IDs in code that no longer exist; SQ-54 (`schemas/`, `modules/stack`) and SQ-53 (single `for_each` profile) describe old layouts; `environments/main/README.md` calls `outputs.tf` generated; the README says `SOPS_AGE_KEY` goes in both GitHub Environments but the apply job never reads it; the scripts need bash 4 and GNU tools and `bin/in-image` uses `:Z`, undocumented. |
| **Why** | The repo's rule is that docs stay true. |
| **Notes** | Maintainability review 2026-12-08 (Low), Sceptical review 2026-12-08 (#12). |
| **Done when** | `git grep -n 'tools/candidates.py'` finds nothing; SQ-53 and SQ-54 describe the current layout; the README states the platform requirements. |

### SQ-118: Small code cleanups and a wider ruff rule set

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![S](badges/size-s.svg) |
| **What** | One `Json` type (`common.py` and `hcl.py`); one home for the `sof-` / `service-` prefixes (4 places); drop the pass-through `ProjectStore.read/write`, the `Result`-to-tuple unpacking in `apply_request` and the double `stale()` in `folders.run`; select ruff `B`, `UP`, `E` and fix or ignore in config; respect the line length. |
| **Why** | Duplicates drift; `B` and `UP` catch real bugs at no cost today. |
| **Notes** | Maintainability review 2026-12-08 (Low). Taste where noted in the review. Also: `resources.import_id` is called only by tests; `FORCE=0` / `NO_GITHUB=false` count as set (`bootstrap/.../cli.py`); `VIEWS` names two different constants (Clean maintainability review 2026-12-08 L2, Taste; Ponytail audit 2026-12-08 #18). |
| **Done when** | `uv run ruff check` with the new rules passes; no duplicate definitions left. |

### SQ-119: Tests depend on the developer's mise and on import-time state

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | `tests/bin/test_bin.py` runs `mise which jq` at import, so a missing tool or an untrusted copy breaks collection of the whole file; `common.py` `RUN_STAMP` is fixed at import. Resolve tools lazily in a fixture that skips with a reason; compute the stamp per run. |
| **Why** | In a copy without trusted mise the file fails to collect and nothing in it runs; SQ-71 is in the same file. |
| **Notes** | Maintainability review 2026-12-08 (Low), Sceptical review 2026-12-08 (#15, reproduced). |
| **Done when** | `uv run pytest -k other` passes on a machine without mise; `bin/test` in the image collects every test. |

### SQ-120: `bin/check`: show the failing tofu test, cache providers

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![S](badges/size-s.svg) |
| **What** | `tofu test | tail -1` hides which test failed; nine `tofu init` per run without `TF_PLUGIN_CACHE_DIR`; `tofu-*` scripts get `set -e` only through the sourced library. |
| **Why** | A failing check must say what failed; a cold run downloads the provider nine times. |
| **Notes** | Maintainability review 2026-12-08 (Low). |
| **Done when** | A failing tofu test prints its name; a second cold run with the cache downloads nothing. |

### SQ-121: Workflows: `timeout-minutes` on every job, a pinned runner image

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![XS](badges/size-xs.svg) |
| **What** | Add `timeout-minutes` to every job; use `ubuntu-24.04` instead of `ubuntu-latest`. |
| **Why** | A hung job holds the concurrency group (SQ-102) for six hours; `latest` changes under the pipeline. |
| **Notes** | Maintainability review 2026-12-08 (Low). |
| **Done when** | `actionlint` passes; a test fails on a job without `timeout-minutes`. |

### SQ-122: Cleanup flow gaps: exemptions re-checked, no silent issue cap

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | `approve_cleanup.py` re-checks `cleanup_exempt` for projects as it does for gates and profiles; `bin/gh-cleanup-issues` pages instead of `--limit 1000`. |
| **Why** | An exemption added after the issue opened is ignored, and the 1,001st candidate is silently skipped. |
| **Notes** | Maintainability review 2026-12-08 (Low). |
| **Done when** | Tests: an exempted project is not decommissioned; the fake `gh` returns more than 1,000 issues and all are handled. |

### SQ-123: Data format: HCL module per file, or data files with `for_each`

| | |
|---|---|
| **Status** | ![decision](badges/decision.svg) ![P2](badges/p2.svg) ![L](badges/size-l.svg) |
| **What** | Today each object is a `module` block in its own `.tf`, folders are modules, so the repo needs a custom HCL reader/writer, generated `variables.tf`/`outputs.tf`/`terraform.tf`/`teams.tf`, `type = any` interfaces, `moved` blocks for every team move, and a Python mirror of the modules for imports. Options: (a) keep it; (b, the sceptical review's) one YAML/JSON file per object read with `fileset` + `yamldecode`, `module "project" { for_each = local.projects }`, gates looked up by key — a team move becomes a no-op, no generated files, a stock parser; references still fail at validate. Cost of (b): one migration with `moved` blocks per environment. |
| **Why** | The review calls it the most expensive decision in the repo; the owner chose native `.tf` earlier (docs/DECISIONS.md, SQ-75). |
| **Notes** | Sceptical review 2026-12-08 (verdict, #7). Owner decides; recommendation: a one-day spike that converts the example data both ways and compares plan time and the code it deletes, before choosing. |
| **Done when** | The owner picks (a) or (b), or asks for the spike. |

### SQ-124: State size: one state of ~17,500 resources per environment

| | |
|---|---|
| **Status** | ![decision](badges/decision.svg) ![P2](badges/p2.svg) ![M](badges/size-m.svg) |
| **What** | A full plan took 4 min 47 s against the local testbed; every PR pays it twice (`main`, `test`) with one API read per resource against production. About a quarter of the resources are standard-group grants repeated per project, which the permission template already grants at creation. Options: (a) measure against the real instance first, then decide; (b) stop managing standard-group grants per project; (c) keep. |
| **Why** | Plan time and API load grow with the instance. |
| **Notes** | Sceptical review 2026-12-08 (#8). Owner decides (a needs the real instance). Recommendation: (a), then (b) if the plan is over ~5 min. |
| **Done when** | The owner picks; with (a), the measured plan time is in docs/DECISIONS.md. |

### SQ-125: Say what the data files do not control, and offer a drift report

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | Grants, links and settings are managed per declared key: a grant to another group, an extra setting or a link added in the UI is never planned away; `ignore_changes` on `name`, `parent` and `is_default` lets files and instance differ for good. Document it under Limits (README.md:9 says the files are the source of truth) and add a read-only report command that compares actual grants with declared ones from a fetch. |
| **Why** | Users read "source of truth" as "anything else is removed". |
| **Notes** | Sceptical review 2026-12-08 (#9). |
| **Done when** | The README Limits section lists each case; a test runs the report on a fixture with one undeclared grant and lists it. |

### SQ-126: State encryption

| | |
|---|---|
| **Status** | ![decision](badges/decision.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | The backend state holds the secured settings and ALM secrets in plain text (README admits it). OpenTofu's `encryption` block can encrypt state as well as plans (SQ-107 covers plans). Options: (a, recommended) encrypt state with the same key provider, keeping a documented recovery path for the key; (b) keep plaintext and rely on backend access control. |
| **Why** | Anyone with read access to the backend reads every secret. |
| **Notes** | Sceptical review 2026-12-08 (#10). Owner decides: a lost key makes the state unreadable. |
| **Done when** | The owner picks; with (a) a test plans against an encrypted local state. |

### SQ-127: What the `test` environment is: full copy of production data, or a fixture

| | |
|---|---|
| **Status** | ![decision](badges/decision.svg) ![P2](badges/p2.svg) ![M](badges/size-m.svg) |
| **What** | `test` runs all of `data/` on a second instance: the same 2,200 projects, groups and logins it never creates, double plan time and API load. Options: (a) keep the owner's 2026-12-08 decision (shared data, test → main); (b) `test` applies a small fixture dataset to a throwaway instance to test the modules and provider, and `main` alone runs the real data. |
| **Why** | The review finds (a) costly for what it tests; the owner chose (a) today. |
| **Notes** | Sceptical review 2026-12-08 (verdict). Owner decides; listed so the trade-off is on record, not to re-argue. |
| **Done when** | The owner confirms (a) or picks (b). |

### SQ-128: Build the CI image once and reuse it from a registry

| | |
|---|---|
| **Status** | ![decision](badges/decision.svg) ![P3](badges/p3.svg) ![S](badges/size-s.svg) |
| **What** | Every CI job rebuilds the image from the network (nine release downloads): an upstream outage blocks plan and apply. Options: (a) keep rebuilding (owner's rule: CI uses only `actions/*` and buildah); (b) build once per workflow and pass it as an artifact (`buildah push oci-archive:`, `actions/upload-artifact`) — no new action; (c) push to a registry and run by digest. |
| **Why** | Apply depends on GitHub Releases being up. |
| **Notes** | Maintainability review 2026-12-08 (M3), Sceptical review 2026-12-08 (#14). Recommendation: (b), which stays inside the owner's rule. |
| **Done when** | The owner picks; `bin/in-image` and the workflows match. |

### SQ-100: `prevent_destroy` does not stop a delete when a project or profile file is removed: guard every destroy

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P1](badges/p1.svg) ![M](badges/size-m.svg) |
| **What** | The docs say it does (`README.md` delete and move sections, `docs/TOOLS.md`, `docs/AUDIT.md`); a removed module block takes its lifecycle with it and plans a destroy. Extend `bin/project-guard` to `sonarqube_qualityprofile` and `sonarqube_permission_template`, run it in `bin/tofu-apply` too, make every doc use `bin/tofu-*` and correct the claim. |
| **Why** | A hand-deleted file applied outside the wrapper deletes the project and its history; a deleted profile is never guarded. |
| **Notes** | Found by the sceptical review 2026-12-08, reproduced in a scratch config. Terraform piece review 2026-12-09: profile F1 reproduced again; `application` `key` and `portfolio` `visibility` changes replace silently and the guard does not see them; the hard-coded `prevent_destroy` also blocks every apply-mode `tofu test` (project F3, platform F1, profile F3), so once the guard covers every destroy, consider dropping it. |
| **Done when** | A test deletes a project file and a profile file: `bin/tofu-plan` and `bin/tofu-apply` both stop; `grep -rn prevent_destroy README.md docs` claims nothing it does not do. |

### SQ-101: Delete a project with a `removed` block in its team folder instead of `tofu state rm`

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P1](badges/p1.svg) ![M](badges/size-m.svg) |
| **What** | `delete` (issue action, `cleanup`, `approve-cleanup`) writes `removed { from = module.<m>  lifecycle { destroy = false } }` into the team folder; the normal PR, plan and apply forget it in every environment. Same for profiles. Drop the `state rm` steps from the docs. |
| **Why** | Today a delete needs a person with state-write credentials to run `state rm` per environment at the right moment; the docs' reason ("`removed` can't take a module instance") is wrong for this layout. |
| **Notes** | Sceptical review 2026-12-08: `removed` inside the folder module planned `0 to destroy, 1 to forget`. |
| **Done when** | `uv run pytest` covers the written block; on the testbed a delete plans `1 to forget, 0 to destroy` with no state command. |

### SQ-102: CI concurrency: a PR plan can cancel a pending apply; the sealed plan expires before a late approval

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P1](badges/p1.svg) ![S](badges/size-s.svg) |
| **What** | Put the concurrency group on the apply job only (`apply-<env>`), PR plans per ref with cancel-in-progress; raise the plan artifact retention to the approval window (`.github/workflows/ci.yml`, `environment.yml`). |
| **Why** | GitHub keeps one pending run per group: a queued PR plan cancels a pending main apply, which then never runs. |
| **Notes** | Both reviews 2026-12-08 (from GitHub's documented semantics; not run, see SQ-97). Also `-lock-timeout` on the plan (Ponytail audit 2026-12-08 #5). Repeated by Clean maintainability review 2026-12-08 (H1), Clean sceptical review 2026-12-08 (F3), Ponytail audit 2026-12-08 (#5). |
| **Done when** | `actionlint` passes; the README CI section states the groups and the approval window; checked on GitHub with SQ-97. |

### SQ-103: CI order: apply only after the checks pass, and `test` before `main`

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P1](badges/p1.svg) ![S](badges/size-s.svg) |
| **What** | `checks.yml` becomes callable and `ci.yml` needs it before any apply; the `main` environment needs `test`'s apply. |
| **Why** | A push with failing tests is applied today, and "test first" is a README claim nothing enforces. |
| **Notes** | Both reviews 2026-12-08. |
| **Done when** | `actionlint` passes; the workflow graph in the README matches; checked on GitHub with SQ-97. |

### SQ-104: A project key used twice passes every check: `folders` must fail

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | `sonar-iac folders` (and `--check`) fails on a key repeated in one folder or across folders, naming the files. |
| **Why** | Duplicates collapse into one `local.projects` entry and two modules fight over one project. |
| **Notes** | Sceptical review 2026-12-08, reproduced: three blocks with one key passed folders, fmt and validate. Terraform piece review 2026-12-09 (data F1): reproduced again; `merge()` of team outputs and `keyed()` also hide the duplicate from applications and portfolios. |
| **Done when** | A test with a duplicate key in one folder and across folders: `sonar-iac folders --check` exits 1. |

### SQ-105: The CLI prints tracebacks on ordinary bad input

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | One error base class caught in `command.py` dispatch with `OSError`, `json.JSONDecodeError`, `csv.Error`; library code raises instead of `sys.exit`; drop the `.format(env=…)` on `plan-csv --plan`. |
| **Why** | A missing plan, unknown environment or bad CSV should give one line, not a stack trace. |
| **Notes** | Maintainability review 2026-12-08; confirmed: `sonar-iac plan-csv nope` raises FileNotFoundError. Also: `plan-csv --out` runs `str.format` on the path; `folders` on a templated key; `issue` with a missing form file; `match_projects.py` on a missing input or bad pattern; domain code calls `sys.exit` (Clean maintainability review 2026-12-08 M5, Ponytail audit 2026-12-08). |
| **Done when** | Tests: `plan-csv` with no plan, `cleanup` with a missing and an empty CSV each exit 1 with one message and no traceback. |

### SQ-106: Module tests run provider 0.16.31 while the environments apply 0.16.30

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | Pin the provider exactly (`= 0.16.30`) in every module, generated folder and root; `tests/test_versions.py` keeps them equal. Also tighten `required_version` (`>= 1.10` / `>= 1.9`) and `requires-python` (`>=3.12`) to what is tested. |
| **Why** | The code works around behaviour of exactly 0.16.30; `~> 0.16.30` plus ignored module lock files lets tests drift. |
| **Notes** | Maintainability review 2026-12-08; confirmed in `modules/project/.terraform`. Terraform piece review 2026-12-09: module tests resolved 0.16.31 again (application F4, portfolio F7, env-main F8); align the modules' `>= 1.9` with the roots and bound the roots (`~> 1.13`). |
| **Done when** | After a clean init, every `modules/*/.terraform` holds 0.16.30; `uv run pytest tests/test_versions.py` passes. |

### SQ-107: Encrypt plans with OpenTofu's native encryption and delete `bin/plan-file`

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![M](badges/size-m.svg) |
| **What** | The roots get an `encryption` block (pbkdf2 key provider, AES-GCM) for plans, key `PLAN_KEY` only, no fallback to `SONAR_TOKEN`; the plan artifact is the encrypted `plan.tfplan`; remove `bin/plan-file` and its brute-force test. |
| **Why** | Home-grown AES-CBC plus a checksum (SQ-99) is unauthenticated and its test takes 30 s; OpenTofu ≥ 1.10 does it natively. |
| **Notes** | Both reviews 2026-12-08. State encryption is a separate decision (the backend state is plaintext today). |
| **Done when** | A test seals and opens a plan through `bin/tofu-plan` / `bin/tofu-apply` with the right and a wrong key; `bin/plan-file` is gone; the suite is under 10 s. |

### SQ-97: First run of the rebuilt workflows on GitHub

| | |
|---|---|
| **Status** | ![waiting](badges/waiting.svg) ![P1](badges/p1.svg) ![S](badges/size-s.svg) |
| **What** | `checks.yml`, `ci.yml` with `environment.yml`, `issue-to-pr.yml`, `cleanup-to-pr.yml` and `cleanup-scan.yml` were rewritten in SQ-92 and never ran on GitHub: only actionlint, the scripts' tests with fake `gh`, `podman` and `tofu`, and a docker build of the image checked them. |
| **Why** | What only GitHub decides is unproven: `secrets: inherit` reaching a called job's GitHub Environment, the artifact of a hidden folder, `gh pr create` from a detached checkout, buildah on the runner. A broken apply path blocks every change. |
| **Notes** | Waits on the user, who runs every GitHub operation: create the GitHub Environments `main-plan`, `main`, `test-plan`, `test` (README, Set up once), then a pull request, a push to `main` and one issue of each kind. |
| **Done when** | Each workflow ran once with the expected result, or its failure is filed. |

### SQ-71: `tests/bin/test_bin.py` failed 3 times in about 50 runs: `require_secrets` reported a secret that was set

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | The first `require_secrets` case listed `secured_settings["a.secured"]` as missing although `TF_VAR_secured_settings` set it; `alm_secrets` in the same call was read right. |
| **Why** | A flaky check hides real failures, and the same code guards CI. |
| **Notes** | Seen 2026-12-08, each time on the first test run after an edit or `mise run check`; never with `bash -x`, nor in 40+ runs in a loop. Ruled out: the system `jq` (1.8.1, same result), `secret_value`, the env passed. 2026-12-08, on pytest (SQ-85): not seen in about 70 runs of `tests/bin`, 4 of them in the image without mise, in a worktree without `.mise.local.toml`. A clue, not verified: that file sets `TF_VAR_secured_settings` (to another key) and not `TF_VAR_alm_secrets`, which fits a value replaced by mise's environment; and `jq` through the mise shim fails outright when the test replaces `HOME`. Try to reproduce with and without the file. |
| **Done when** | The cause is found and fixed, or 200 runs of `uv run pytest tests/bin -k require_secrets` pass in a row. |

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
| **What** | Built: `cleanup-scan.yml`, `bin/cleanup-scan` (`bin/sonar-usage`, `sonar-iac cleanup-issues`), `bin/gh-cleanup-issues`. Left: the user's first run on GitHub. |
| **Why** | Candidates reach a human as they appear, each decided on its own. |
| **Notes** | Waits on the user: set `SONAR_HOST` / `SONAR_READ_TOKEN`, run it with `dry_run`, then without. Script and tool checked against a test instance; the `gh` steps never ran. |
| **Done when** | The user's dry run lists the expected issues and a real run creates them. |

### SQ-45: `approved-cleanup` label → decommission PR

| | |
|---|---|
| **Status** | ![waiting](badges/waiting.svg) ![P2](badges/p2.svg) ![XS](badges/size-xs.svg) |
| **What** | Built: `cleanup-to-pr.yml`, `bin/cleanup-request` (`sonar-iac approve-cleanup`: projects, gates, profiles, gate merges), `bin/gh-pull-request`. Left: the user's first run on GitHub. |
| **Why** | Approval to PR in one step, through the normal review and plan. |
| **Notes** | Waits on SQ-44's first real run (it creates the issues). The workflow never ran; the tool is tested offline. |
| **Done when** | The label on one issue per kind opens the expected PR (user). |

### SQ-98: Integrate the branches into main, keep the testbed on experiment, retire the old branches (history kept)

| | |
|---|---|
| **Status** | ![deferred](badges/deferred.svg) ![P2](badges/p2.svg) ![M](badges/size-m.svg) |
| **What** | One commit S on a branch off `refactor` removes the testbed layer: `bootstrap/testbed.sh`, the AGENTS.md testbed paragraph, the README section "Bootstrap against the testbed", and the testbed references in DECISIONS, BACKLOG and tests. Then `main` merges it with `--no-ff`; `experiment` fast-forwards to `main` and reverts S. Old branches get `archive/<branch>` tags before they are deleted. |
| **Why** | The history is one line (`main` ⊂ `experiment` ⊂ `linear` ⊂ `platform-tfvars` ⊂ `stack-inputs` ⊂ `hcl-data` ⊂ `refactor`), with no conflicts. The only obstacle is that `experiment`'s testbed layer would reach `main`'s tree. This keeps the per-item history (`git log --grep SQ-n`), needs no force-push, and keeps later main → experiment merges clean. |
| **Notes** | Deferred: work it only on the owner's explicit direction. Proposed by a branch analysis on 2026-12-08. Rejected options: cherry-picking the general commits (the mixed commits 405cbbe, 6e4b12e, c30e104 and SQ-94's c5d12f9 need splitting, and the branches diverge) and a squash merge (loses the SQ-n history). It needs the AGENTS.md rule "Never merge `experiment` into `main`" reworded to "main's tree never refers to the testbed; general work merges main → experiment" (the owner decides). Tag first: `archive/read-only-bootstrap` (an unrelated root, remote only), `archive/testbed-setup`, and `archive/sq21-live-wip` = 161637a (reachable only through the `../sq21-live` worktree). Every push and every branch, tag or worktree delete needs the owner's permission. Before the merge: finish SQ-93 on `refactor`, and optionally move the testbed guide on experiment into its own file so the revert never conflicts. |
| **Done when** | `git grep -nE '9110\|testbed\|seed/out' -- ':!uv.lock'` on `main` prints nothing (a CI check for `main`); `experiment` = `main` + one testbed commit; the old branches are deleted with archive tags pushed; both checks pass on `main` and `experiment`. |

### SQ-96: Compute import addresses from the data files, not from the last `generate`'s model

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![M](badges/size-m.svg) |
| **What** | `generate-imports` builds its model from `.bootstrap/main/derived/model.json`. Read the data files instead: each module block, with `local.team`, `var.gates` and `var.profiles` resolved. |
| **Why** | An environment adopted later (`mise run bootstrap -- all test`), on another machine, or after hand edits has no model, or one that no longer matches the files: its plan then creates what should be imported. |
| **Notes** | Found in SQ-94. Today the command stops when the model is missing and the README says to bootstrap `main` first and the other environment before hand edits. `sonar_iac.projects.resolved` and `candidates.named` already resolve most references. |
| **Done when** | `generate-imports --env test` gives the same `imports.tf` with the model deleted, and follows a hand-renamed project file; a test covers both. |
