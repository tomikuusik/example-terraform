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
| SQ-86 | An installable package with one CLI: `sonar-iac <command>` instead of `python -m tools.x` | ![open](badges/open.svg) | ![P0](badges/p0.svg) | ![L](badges/size-l.svg) |
| SQ-87 | One typed configuration instead of 16 `CONFIG` dicts and hard-coded paths | ![open](badges/open.svg) | ![P0](badges/p0.svg) | ![M](badges/size-m.svg) |
| SQ-88 | Compose the day-to-day tools: a repository, project store and team folders; issue actions as handlers | ![open](badges/open.svg) | ![P0](badges/p0.svg) | ![L](badges/size-l.svg) |
| SQ-89 | Compose the bootstrap: split `Converter`, and one resource-kind registry for imports | ![open](badges/open.svg) | ![P0](badges/p0.svg) | ![L](badges/size-l.svg) |
| SQ-90 | Put every file in its home: one documented repository layout | ![open](badges/open.svg) | ![P0](badges/p0.svg) | ![M](badges/size-m.svg) |
| SQ-94 | Environments `main` and `test` on shared data: every script, command, task and CI job takes the environment | ![open](badges/open.svg) | ![P0](badges/p0.svg) | ![L](badges/size-l.svg) |
| SQ-95 | `bootstrap reset <env>`: delete what the bootstrap generated, back to the starter | ![open](badges/open.svg) | ![P0](badges/p0.svg) | ![M](badges/size-m.svg) |
| SQ-91 | Tool versions match in mise.toml and the Dockerfile: a check without mise fails on drift | ![open](badges/open.svg) | ![P0](badges/p0.svg) | ![M](badges/size-m.svg) |
| SQ-92 | Decouple CI: every step a `bin/` script in one image built with buildah, no mise, standard actions only | ![open](badges/open.svg) | ![P0](badges/p0.svg) | ![L](badges/size-l.svg) |
| SQ-93 | Regression on the testbed after the refactor | ![open](badges/open.svg) | ![P0](badges/p0.svg) | ![M](badges/size-m.svg) |
| SQ-71 | `tests/bin/test_bin.py` failed 3 times in about 50 runs: `require_secrets` reported a secret that was set | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-54 | Schema-check environment project files against their own environment's platform data | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-53 | Create managed quality profiles after the managed profile they inherit from | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-44 | Weekly cleanup scan workflow: one issue per candidate | ![waiting](badges/waiting.svg) | ![P2](badges/p2.svg) | ![XS](badges/size-xs.svg) |
| SQ-45 | `approved-cleanup` label → decommission PR | ![waiting](badges/waiting.svg) | ![P2](badges/p2.svg) | ![XS](badges/size-xs.svg) |

## Items

### SQ-86: An installable package with one CLI: `sonar-iac <command>` instead of `python -m tools.x`

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P0](badges/p0.svg) ![L](badges/size-l.svg) |
| **What** | src layout, `package = true`; console scripts `sonar-iac` (day to day: issue, folders, rename, cleanup, candidates, plan-csv …) and `sonar-iac-bootstrap` (fetch, transform, generate, moved). mise tasks, workflows, `bin/`, docs call them. |
| **Why** | One entry point with subcommands is discoverable (`--help`), testable and easy to extend. |
| **Notes** | Keep: the permanent code never imports the bootstrap (ruff rule), the bootstrap stays deletable as one folder, no tool runs OpenTofu or writes to SonarQube, the bootstrap sends GET only. |
| **Done when** | `uv run sonar-iac --help` and `uv run sonar-iac-bootstrap --help` list every command; no `python -m tools.` or `python -m bootstrap.` left in mise.toml, workflows or docs. |

### SQ-87: One typed configuration instead of 16 `CONFIG` dicts and hard-coded paths

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P0](badges/p0.svg) ![M](badges/size-m.svg) |
| **What** | A config dataclass loaded from one file (`sonar-iac.toml` or `[tool.sonar-iac]`), with environment overrides, for every path (`data/`, `environments/`, `.reports/`, `.bootstrap/`, the issue form) and default; the bootstrap settings load through the same mechanism. |
| **Why** | Paths and defaults spread over every script make a move or a second layout a hunt. |
| **Notes** | CLI flags still override the file. Validation errors name the key and the file. |
| **Done when** | `grep -rn '^CONFIG' src` finds nothing; one test loads a config with every key overridden and runs a command against it. |

### SQ-88: Compose the day-to-day tools: a repository, project store and team folders; issue actions as handlers

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P0](badges/p0.svg) ![L](badges/size-l.svg) |
| **What** | Objects for the repository (paths from SQ-87), the project store (find, read, write, move, delete) and a team folder (`_team.tf`, generated files); issue, cleanup, rename and folders use them. Each issue action is one handler in a registry. |
| **Why** | Free functions that pass `root` and paths around make each new action touch many places. |
| **Notes** | Behaviour stays the same: the tests of SQ-85 pass unchanged, apart from imports. |
| **Done when** | A new issue action needs one handler class and one test; `uv run pytest` passes. |

### SQ-89: Compose the bootstrap: split `Converter`, and one resource-kind registry for imports

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P0](badges/p0.svg) ![L](badges/size-l.svg) |
| **What** | Replace the `Converter` god object (mutable shared state, the SQ-83 onboarding fields) with composed parts: snapshot, placement policy, project mapper, team factoring, onboarding selection, renderer, writer. One registry of resource kinds gives each kind's addresses, existence lookup and import ID, used by `imports` instead of the `match` and the `planned()` mirror. |
| **Why** | Adding a resource type today touches the converter, `planned()`, `lookup()` and the import IDs separately. |
| **Notes** | The generated files and `imports.tf` stay byte for byte the same: compare against a run of the current code on the testbed snapshot. |
| **Done when** | A new resource kind is one registry entry plus its module; the byte-for-byte comparison is recorded in docs/DECISIONS.md. |

### SQ-90: Put every file in its home: one documented repository layout

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P0](badges/p0.svg) ![M](badges/size-m.svg) |
| **What** | Decide and apply where code, scripts (`bin/`, `.github/scripts/`), generated files, local outputs (`.reports/`, `.bootstrap/`), docs and examples live; a README section that lists the layout and the rule for each folder. |
| **Why** | A newcomer must find where a new file goes without reading the code. |
| **Notes** | Keep the OpenTofu layout (`data/`, `modules/`, `environments/`) unless a change is clearly better; record each move in docs/DECISIONS.md. |
| **Done when** | The README layout section matches `git ls-files`; `mise run check` passes. |

### SQ-94: Environments `main` and `test` on shared data: every script, command, task and CI job takes the environment

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P0](badges/p0.svg) ![L](badges/size-l.svg) |
| **What** | `environments/test` as a real root next to `main` (`example` stays the sample), on the same `data/`. Every `bin/` script, CLI command, mise task and CI job takes the environment, `main` the default where one makes sense. Bootstrap outputs go to `.bootstrap/<env>/` and `.reports/<env>/`; host and token come per environment. `main`'s bootstrap generates `data/`; `test`'s only adopts what exists in its instance (its raw data, reports and `environments/test/imports.tf`) and writes no `data/` file. |
| **Why** | Owner, 2026-12-08: changes go test → main, so the scripts must work in terms of the environment. |
| **Notes** | Owner decision (docs/DECISIONS.md). Each environment keeps only its overrides (`terraform.auto.tfvars.json`), extra projects (`environments/<env>/projects/`), backend, secrets and state. Do it after SQ-90, before SQ-91 and SQ-92. |
| **Done when** | `mise run check` validates and tests `environments/test`; a test bootstraps `test` from a snapshot and finds no `data/` file changed and `environments/test/imports.tf` written; docs name the environment argument of every command. |

### SQ-95: `bootstrap reset <env>`: delete what the bootstrap generated, back to the starter

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P0](badges/p0.svg) ![M](badges/size-m.svg) |
| **What** | One command (CLI and a `bin/` script). For `main`: the `data/` object files and the folders' generated files, `teams.tf` and `base.tfvars.json` back to the committed starter. For each environment: its `imports.tf`, `.bootstrap/<env>/` and `.reports/<env>/`. It says what it deleted. |
| **Why** | Owner, 2026-12-08: during the bootstrap phase, get back to the state for a clean bootstrap. |
| **Notes** | Owner decision (docs/DECISIONS.md). Never touches an OpenTofu state or SonarQube. Refuses when the environment's state is not empty, unless forced; the state is read only through a `bin/` script (Python never runs OpenTofu). After SQ-94. |
| **Done when** | Tests: a reset after a generate leaves `git status` clean in a temp repository; a non-empty state refuses; force overrides. |

### SQ-91: Tool versions match in mise.toml and the Dockerfile: a check without mise fails on drift

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P0](badges/p0.svg) ![M](badges/size-m.svg) |
| **What** | Each tool CI uses (OpenTofu, sops, uv, Python, the linters) is pinned in `mise.toml` (development on a machine) and in the Dockerfile (CI); a check that needs no mise compares the two and names every difference. |
| **Why** | The versions live in two files and drift; CI must find it without mise. |
| **Notes** | Owner, 2026-12-08: mise does not drive the image and is never used in CI (docs/DECISIONS.md). |
| **Done when** | Changing a version in only one of the two files fails the check, which names the tool and both values; the check runs in the image. |

### SQ-92: Decouple CI: every step a `bin/` script in one image built with buildah, no mise, standard actions only

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P0](badges/p0.svg) ![L](badges/size-l.svg) |
| **What** | CI builds one simple Dockerfile with buildah (OpenTofu, sops, Python + uv with the locked dependencies, the linters) and runs every step in it through `bin/` scripts: checks (lint, types, pytest, tofu fmt / validate / test) on every pull request, tofu check / plan / apply through one reusable workflow per environment, the issue and cleanup steps. One `bin/` entry builds the image (buildah; podman or docker locally) and runs any step in a container. Apply applies the planned file it reviewed. |
| **Why** | Duplicated workflows drift, nothing in CI runs the tests, and a developer can't reproduce a CI step. |
| **Notes** | Owner, 2026-12-08 (docs/DECISIONS.md): no mise in CI (delete `ci-mise.yaml`, `jdx/mise-action`); only standard `actions/*`, third-party ones replaced by small scripts (issue form parsed in Python from the event payload; the PR opened with git and the runner's `gh`), or kept pinned with the reason recorded; mise tasks call the same `bin/` scripts. Best practices: least `permissions`, actions pinned by SHA, `concurrency`, no secrets to pull requests from forks, issue content only through env. No GitHub operation: the owner runs any. |
| **Done when** | actionlint passes; no workflow names mise or a third-party action without a recorded reason; the plan job uploads the plan that the apply job uses; a README CI section describes each workflow and how to run CI locally. |

### SQ-93: Regression on the testbed after the refactor

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P0](badges/p0.svg) ![M](badges/size-m.svg) |
| **What** | Run the staged bootstrap (`ONBOARD=none`, a team, a single project, `FORCE=1`) and the issue actions (create, move, team) with the refactored CLI on the testbed; a reset (SQ-95) followed by a clean bootstrap of `main`; and, if practical with one instance, the adopt-only bootstrap of `test` (SQ-94) against it in a separate state. |
| **Why** | The refactor must not change what reaches SonarQube. |
| **Notes** | Rules for the testbed: AGENTS.md (blind to the testbed; throwaway worktree). Compare with the SQ-83 numbers in docs/DECISIONS.md. |
| **Done when** | Each plan matches what `generate` predicted, 0 destroy; the results are in docs/DECISIONS.md. |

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
