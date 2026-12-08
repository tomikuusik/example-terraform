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
| SQ-93 | Regression on the testbed after the refactor | ![open](badges/open.svg) | ![P0](badges/p0.svg) | ![M](badges/size-m.svg) |
| SQ-97 | First run of the rebuilt workflows on GitHub | ![waiting](badges/waiting.svg) | ![P1](badges/p1.svg) | ![S](badges/size-s.svg) |
| SQ-71 | `tests/bin/test_bin.py` failed 3 times in about 50 runs: `require_secrets` reported a secret that was set | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-54 | Schema-check environment project files against their own environment's platform data | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-53 | Create managed quality profiles after the managed profile they inherit from | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-44 | Weekly cleanup scan workflow: one issue per candidate | ![waiting](badges/waiting.svg) | ![P2](badges/p2.svg) | ![XS](badges/size-xs.svg) |
| SQ-45 | `approved-cleanup` label → decommission PR | ![waiting](badges/waiting.svg) | ![P2](badges/p2.svg) | ![XS](badges/size-xs.svg) |
| SQ-98 | Integrate the branches into main, keep the testbed on experiment, retire the old branches (history kept) | ![deferred](badges/deferred.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| SQ-96 | Compute import addresses from the data files, not from the last `generate`'s model | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![M](badges/size-m.svg) |

## Items

### SQ-93: Regression on the testbed after the refactor

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P0](badges/p0.svg) ![M](badges/size-m.svg) |
| **What** | Run the staged bootstrap (`ONBOARD=none`, a team, a single project, `FORCE=1`) and the issue actions (create, move, team) with the refactored CLI on the testbed; a reset (SQ-95) followed by a clean bootstrap of `main`; and, if practical with one instance, the adopt-only bootstrap of `test` (SQ-94) against it in a separate state. |
| **Why** | The refactor must not change what reaches SonarQube. |
| **Notes** | Rules for the testbed: AGENTS.md (blind to the testbed; throwaway worktree). Compare with the SQ-83 numbers in docs/DECISIONS.md. |
| **Done when** | Each plan matches what `generate` predicted, 0 destroy; the results are in docs/DECISIONS.md. |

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
| **Notes** | Seen 2026-12-08, each time on the first test run after an edit or `mise run check`; never with `bash -x`, nor in 40+ runs in a loop. Ruled out: the system `jq` (1.8.1, same result), `secret_value`, the env passed. |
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
