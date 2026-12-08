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
| SQ-108 | No comments in any file: explanation lives in the docs | ![open](badges/open.svg) | ![P0](badges/p0.svg) | ![M](badges/size-m.svg) |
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

### SQ-108: No comments in any file: explanation lives in the docs

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P0](badges/p0.svg) ![M](badges/size-m.svg) |
| **What** | Remove every comment from code, scripts, HCL, workflows, Dockerfile and config; a non-obvious reason moves to the matching doc section; tool directives move to config files; generators write no header comment. |
| **Why** | Owner, 2026-12-08: "0 comments in files. Only explanation can be in docs." |
| **Notes** | Owner decisions: docstrings stay; shebangs stay; `# noqa`, `# type: ignore`, shellcheck and hadolint ignores move to `pyproject.toml`, `.shellcheckrc`, `.hadolint.yaml`; the action version tags move to a table in the README CI section; generated-file headers go and the README layout names every generated file. Markdown files are docs, not code. |
| **Done when** | A test fails on any comment line outside docs (shebang excepted); `mise run check` and `mise run tools:test` pass. |

### SQ-100: `prevent_destroy` does not stop a delete when a project or profile file is removed: guard every destroy

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P1](badges/p1.svg) ![M](badges/size-m.svg) |
| **What** | The docs say it does (`README.md` delete and move sections, `docs/TOOLS.md`, `docs/AUDIT.md`); a removed module block takes its lifecycle with it and plans a destroy. Extend `bin/project-guard` to `sonarqube_qualityprofile` and `sonarqube_permission_template`, run it in `bin/tofu-apply` too, make every doc use `bin/tofu-*` and correct the claim. |
| **Why** | A hand-deleted file applied outside the wrapper deletes the project and its history; a deleted profile is never guarded. |
| **Notes** | Found by the sceptical review 2026-12-08, reproduced in a scratch config. |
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
| **Notes** | Both reviews 2026-12-08 (from GitHub's documented semantics; not run, see SQ-97). |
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
| **Notes** | Sceptical review 2026-12-08, reproduced: three blocks with one key passed folders, fmt and validate. |
| **Done when** | A test with a duplicate key in one folder and across folders: `sonar-iac folders --check` exits 1. |

### SQ-105: The CLI prints tracebacks on ordinary bad input

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | One error base class caught in `command.py` dispatch with `OSError`, `json.JSONDecodeError`, `csv.Error`; library code raises instead of `sys.exit`; drop the `.format(env=…)` on `plan-csv --plan`. |
| **Why** | A missing plan, unknown environment or bad CSV should give one line, not a stack trace. |
| **Notes** | Maintainability review 2026-12-08; confirmed: `sonar-iac plan-csv nope` raises FileNotFoundError. |
| **Done when** | Tests: `plan-csv` with no plan, `cleanup` with a missing and an empty CSV each exit 1 with one message and no traceback. |

### SQ-106: Module tests run provider 0.16.31 while the environments apply 0.16.30

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![S](badges/size-s.svg) |
| **What** | Pin the provider exactly (`= 0.16.30`) in every module, generated folder and root; `tests/test_versions.py` keeps them equal. |
| **Why** | The code works around behaviour of exactly 0.16.30; `~> 0.16.30` plus ignored module lock files lets tests drift. |
| **Notes** | Maintainability review 2026-12-08; confirmed in `modules/project/.terraform`. |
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
