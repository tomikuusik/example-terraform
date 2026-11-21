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
| SQ-26 | Quality profiles: never replace one (a replace deletes its UI-tuned rules) | ![open](badges/open.svg) | ![P1](badges/p1.svg) | ![S](badges/size-s.svg) |
| SQ-27 | Project `name`: set at creation only (a change fails every plan) | ![open](badges/open.svg) | ![P1](badges/p1.svg) | ![S](badges/size-s.svg) |
| SQ-28 | Refuse unknown permission sets and override fields at plan time | ![open](badges/open.svg) | ![P1](badges/p1.svg) | ![S](badges/size-s.svg) |
| SQ-29 | `view_edits`: match whole keys (a longer key in a view crashes rename / delete) | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![XS](badges/size-xs.svg) |
| SQ-23 | Cleanup CSVs from the bootstrap: projects, quality gates, quality profiles | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-24 | Cleanup CSVs: lines of code, repo activity, suggested action | ![blocked](badges/blocked.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-25 | `tools/cleanup.py`: apply a decisions CSV | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-30 | Check every data file: `.yml`, nested folders, `environments/<env>/projects/` | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-31 | `exclude_projects`: drop the key from applications / portfolios too | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-32 | Test a successful issue `update` | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-33 | `plan:csv`: rank and count `forget` rows | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![XS](badges/size-xs.svg) |
| SQ-37 | fetch: retry transient HTTP errors | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![XS](badges/size-xs.svg) |
| SQ-34 | One copy of the issue form's "keep" option text | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![XS](badges/size-xs.svg) |
| SQ-35 | Delete module outputs nobody reads | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![XS](badges/size-xs.svg) |
| SQ-36 | `project:rename`: chain `moved` blocks on a rename back to a middle key | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![S](badges/size-s.svg) |
| SQ-38 | `imports.tf` / `moved_imports.tf`: quote names as HCL | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![XS](badges/size-xs.svg) |

## Items

### SQ-26: Quality profiles: never replace one (a replace deletes its UI-tuned rules)

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P1](badges/p1.svg) ![S](badges/size-s.svg) |
| **What** | `sonarqube_qualityprofile` (`modules/platform/main.tf`) gets `prevent_destroy = true` and `ignore_changes = [parent, is_default]`; README "Limits" says the default profile is moved in the UI, and a profile is renamed in the UI first, then in its file. |
| **Why** | Provider 0.16.30 replaces a profile when `name`, `language` or `is_default` changes, and nothing stops the apply: SonarQube then deletes the profile, every rule tuned in the UI and every profile inheriting from it. A rename in the UI would plan the same replace. |
| **Notes** | Checked read-only against SonarQube 26.11: an imported profile with another `is_default` plans "forces replacement". The mock provider never plans a replace, so `tofu test` cannot show it: check on a test instance. |
| **Done when** | `check` + `tools:test` pass; on a test instance, an imported profile with another `is_default` plans no change and another `name` stops the plan; README "Limits" updated. |

### SQ-27: Project `name`: set at creation only (a change fails every plan)

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P1](badges/p1.svg) ![S](badges/size-s.svg) |
| **What** | `sonarqube_project` (`modules/project/main.tf`) gets `ignore_changes = [name]`; the issue form's `update` refuses a different name; the schema, the issue form and README say the name is set at creation. |
| **Why** | The provider replaces a project on a name change, `prevent_destroy` refuses that, and the whole plan fails, for every project. The issue form offers this change today ("empty = keep on update"). |
| **Notes** | Checked read-only against SonarQube 26.11 + provider 0.16.30: "name … forces replacement", then "Resource instance cannot be destroyed". Analyses that send `sonar.projectName` (Maven, Gradle) likely rename projects on the server too: not observed. |
| **Done when** | `check` + `tools:test` pass; `test_issue_to_project.py` refuses an update with another name; README "Limits", the schema description and the form text updated. |

### SQ-28: Refuse unknown permission sets and override fields at plan time

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P1](badges/p1.svg) ![S](badges/size-s.svg) |
| **What** | A `validation` on `var.config` (`modules/project/variables.tf`) refuses `group_roles` / `user_roles` values missing from `permission_sets`, replacing the two "unknown permission set" preconditions in `main.tf`; `modules/stack` refuses `project_overrides` fields a project file cannot have. |
| **Why** | An unknown set is looked up as `[]`, so the grant is filtered out before its precondition runs: a typo grants nothing and revokes an existing grant, silently. `project_overrides` (type `any`) skips the schemas, so a misspelled field there is ignored too. |
| **Notes** | Reproduced with the mock provider: `project_overrides = { "acme:b" = { group_roles = { "Team X" = "developr" } } }` plans with no grant. A validation on `var.config` may read `var.conventions`, as the key-pattern check there does. |
| **Done when** | `check` + `tools:test` pass; a `modules/project/tests/` run fails on an unknown set, a `stack.tftest.hcl` run on an unknown override field. |

### SQ-29: `view_edits`: match whole keys (a longer key in a view crashes rename / delete)

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![XS](badges/size-xs.svg) |
| **What** | The `projects:` item pattern in `view_edits` (`tools/lib/projects.py`) ends at whitespace or line end (`(?=\s\|$)` after the key). |
| **Why** | `- acme:billing` also matches the start of `- acme:billing-api`, so with both in one view, rename and delete of `acme:billing` stop with a YAML `ScannerError` (nothing is written). Key families like `x`, `x-api` often share a view. |
| **Notes** | Reproduced for rename and delete. SQ-25's `delete` reuses this code. |
| **Done when** | `check` + `tools:test` pass; a test renames and deletes a key whose longer sibling is in the same view, and the sibling stays. |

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

### SQ-25: `tools/cleanup.py`: apply a decisions CSV

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | Reads `key, action, team` (`keep`, `move`, `delete`); `move` moves the file to `projects/sN/` and sets `service_id` / `sof_code`, `delete` reuses `issue_to_project`'s delete; writes `.reports/delete_in_sonarqube.csv`. Task `mise run project:cleanup -- FILE`. |
| **Why** | Applying hundreds of edited rows by hand is slow and error-prone; the suggestion CSV becomes the input after editing. |
| **Notes** | In `tools/` (stays after decommission), local files only. OpenTofu never deletes a project (`prevent_destroy`): deletion is done in the UI from the CSV. A key already in the state needs the `state rm` of README *Delete a project*: the tool prints it. Gates / profiles: by hand for now. |
| **Done when** | `check` + `tools:test` pass; tests cover move, delete (incl. views), unknown key, unknown team; README + tools/README updated. |

### SQ-30: Check every data file: `.yml`, nested folders, `environments/<env>/projects/`

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | The two project schema hooks also match `environments/<env>/projects/` (`^(environments/[^/]+/)?projects/…`); `tools/schemas.py` fails on files under `projects/` or `config/` the modules do not read. |
| **Why** | A project file saved as `.yml` (its neighbour is `_team.yml`) or one folder too deep is ignored by OpenTofu and by every check, so it is silently never created. Extra project folders are read but never validated, so a misspelled field there is ignored. |
| **Notes** | — |
| **Done when** | `check` + `tools:test` pass; `test_schemas.py` refuses a stray `.yml`; README "Environments" says extra project folders are validated. |

### SQ-31: `exclude_projects`: drop the key from applications / portfolios too

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | `modules/stack/main.tf` removes `exclude_projects` keys from each application's and portfolio's `projects` before calling `modules/views`; an unknown key in a view still fails. |
| **Why** | Views look each key up among the managed projects, so excluding a project that a shared view lists fails the plan ("Invalid index"); removing it from the shared file removes it in every environment. |
| **Notes** | Reproduced with the mock provider, edition `developer`. Community Build skips views, so it is not affected. |
| **Done when** | `check` + `tools:test` pass; a `stack.tftest.hcl` run excludes a project an application lists and plans. |

### SQ-32: Test a successful issue `update`

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | `test_issue_to_project.py` updates an existing file with `group_roles`, `settings` and a comment, and checks that other fields stay, `group_roles` merge and `tags` replace; tools/README says what happens to comments. |
| **Why** | Only refused updates are tested, yet `update` is the one path that rewrites an existing file (in CI, from issue text); it drops every comment, while rename keeps them. |
| **Notes** | — |
| **Done when** | `check` + `tools:test` pass; the new case fails if `update` drops a field. |

### SQ-33: `plan:csv`: rank and count `forget` rows

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![XS](badges/size-xs.svg) |
| **What** | `ORDER` in `tools/plan_csv.py` gets `forget` right after `replace`; tools/README lists it among the changes. |
| **Why** | A `removed { destroy = false }` plans as `forget`: such rows sort after the no-ops and the printed summary leaves them out, so objects OpenTofu stops managing are easy to miss. |
| **Notes** | Checked with OpenTofu 1.13.9: `tofu show -json` gives `"actions": ["forget"]`. |
| **Done when** | `check` + `tools:test` pass; `test_plan_csv.py` has a `forget` row ranked after `replace` and counted in the summary. |

### SQ-37: fetch: retry transient HTTP errors

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![XS](badges/size-xs.svg) |
| **What** | `Sonar.__init__` (`bootstrap/lib/sonar.py`) mounts `HTTPAdapter(max_retries=Retry(total=5, backoff_factor=1, status_forcelist=[429, 502, 503, 504]))` on its session; urllib3 comes with requests, so no new dependency. |
| **Why** | `fetch` sends ~12 GETs per project (~27,000 on the testbed's 2,244 projects) and writes only at the end: one 502, 429 or timeout ends the run with no files. |
| **Notes** | `ReadOnlySession` still refuses everything but GET / HEAD. |
| **Done when** | `check` + `tools:test` pass; `test_sonar.py` checks that the session retries those codes. |

### SQ-34: One copy of the issue form's "keep" option text

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![XS](badges/size-xs.svg) |
| **What** | `tools/schemas.py` uses `KEEP` from `tools/issue_to_project.py` instead of its own `"(keep / team default)"`. |
| **Why** | The form generator and the parser each hold the text; if only one changes, the parser stores it as a gate or profile slug and every such request fails. |
| **Notes** | — |
| **Done when** | `check` + `tools:test` pass; the text exists once. |

### SQ-35: Delete module outputs nobody reads

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![XS](badges/size-xs.svg) |
| **What** | Remove the `modules/views` outputs `applications` / `portfolios`, `group_permissions` in `modules/project-factory` and `modules/project`, and the `custom_*.tf` wording in two output descriptions. |
| **Why** | No module, root or test reads them, and no `custom_*.tf` file exists: about 18 lines to read and keep right. |
| **Notes** | Keep an empty `modules/views/outputs.tf`: every module has one (README "Layout"). |
| **Done when** | `check` + `tools:test` pass; nothing references the removed outputs. |

### SQ-36: `project:rename`: chain `moved` blocks on a rename back to a middle key

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![S](badges/size-s.svg) |
| **What** | `append` (`tools/lib/projects.py`): when an earlier block already moves to the new block's `to`, it is pointed at the new block's `from` instead (`A → B` becomes `A → C` when `C → B` is added). |
| **Why** | Renames A → B, B → C, then C → B leave `A → B` and `C → B`, and OpenTofu refuses the plan ("Ambiguous move statements"). |
| **Notes** | Reproduced with OpenTofu 1.13.9. An environment may still be at A, B or C, so A must stay reachable (chain A → C → B). |
| **Done when** | `check` + `tools:test` pass; `test_rename_project.py` covers A → B, B → C, C → B. |

### SQ-38: `imports.tf` / `moved_imports.tf`: quote names as HCL

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![XS](badges/size-xs.svg) |
| **What** | `bootstrap/generate/imports.py` (`idx`, `render`) and `bootstrap/generate/moved.py` (`render`) quote with `bootstrap.lib.hcl.string` instead of `json.dumps`. |
| **Why** | `json.dumps` keeps `${` / `%{`, which HCL reads as a template: a group or link named `Docs ${env}` makes `imports.tf` fail to parse. |
| **Notes** | — |
| **Done when** | `check` + `tools:test` pass; `test_imports.py` renders a name with `${` as `$${`. |
