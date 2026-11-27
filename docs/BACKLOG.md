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
| SQ-55 | Pull request plans get the admin token only after a reviewer approves | ![security](badges/security.svg) | ![P1](badges/p1.svg) | ![XS](badges/size-xs.svg) |
| SQ-56 | `sonar-usage.sh`: a failed request fails the scan | ![open](badges/open.svg) | ![P1](badges/p1.svg) | ![XS](badges/size-xs.svg) |
| SQ-54 | Schema-check environment project files against their own environment's platform data | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-53 | Create managed quality profiles after the managed profile they inherit from | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-44 | Weekly cleanup scan workflow: one issue per candidate | ![waiting](badges/waiting.svg) | ![P2](badges/p2.svg) | ![XS](badges/size-xs.svg) |
| SQ-45 | `approved-cleanup` label → decommission PR | ![waiting](badges/waiting.svg) | ![P2](badges/p2.svg) | ![XS](badges/size-xs.svg) |
| SQ-57 | Bot pull requests run CI | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![XS](badges/size-xs.svg) |
| SQ-58 | Default project key pattern matches SonarQube's key rule | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![XS](badges/size-xs.svg) |
| SQ-59 | Check that every root's `base.tf` and `variables.tf` are the same file | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![XS](badges/size-xs.svg) |
| SQ-60 | `project:cleanup` checks the view edits before writing anything | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![XS](badges/size-xs.svg) |
| SQ-61 | One `project_dirs` for `candidates` and `approve_cleanup` | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![XS](badges/size-xs.svg) |
| SQ-62 | Issue `update`: say that comments in the project file are dropped | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![XS](badges/size-xs.svg) |
| SQ-63 | Cleanup pull requests skip the `example` environment | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![XS](badges/size-xs.svg) |

## Items

### SQ-55: Pull request plans get the admin token only after a reviewer approves

| | |
|---|---|
| **Status** | ![security](badges/security.svg) ![P1](badges/p1.svg) ![XS](badges/size-xs.svg) |
| **What** | `ci.yaml` / `ci-mise.yaml` run every pull request in the Environment `<env>`, which holds `SONAR_TOKEN` and `SOPS_AGE_KEY`. |
| **Why** | A branch pull request runs its own `bin/plan` / `.tf` with those secrets before review: anyone with write access can read them. |
| **Notes** | Plan: pull requests use `<env>-plan` (required reviewers), pushes `<env>` (deployment branch `main`). The GitHub settings are the user's. |
| **Done when** | Pull requests run in `<env>-plan`; README says how to set both Environments up. |

### SQ-56: `sonar-usage.sh`: a failed request fails the scan

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P1](badges/p1.svg) ![XS](badges/size-xs.svg) |
| **What** | The paging `get` sits in a `while` condition, where `set -e` does not act; `|| echo '{}'` hides `jq` errors; zero projects breaks the `keys.*` glob. |
| **Why** | A transient error on page N gives a partial list, and `cleanup_issues` closes every project issue on the missing pages. |
| **Notes** | — |
| **Done when** | Any failed request exits non-zero; `curl` retries; zero projects gives `[]`; a test with a fake `curl` covers it. |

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

### SQ-57: Bot pull requests run CI

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![XS](badges/size-xs.svg) |
| **What** | `issue-to-pr.yml` and `cleanup-to-pr.yml` open pull requests with `GITHUB_TOKEN`, which starts no workflow. |
| **Why** | These pull requests are merged without a plan; the first plan is on `main`, applied at once. |
| **Notes** | Fix: `token: ${{ secrets.PR_TOKEN || github.token }}` (a GitHub App or fine-grained token, set up by the user). |
| **Done when** | Both workflows take `PR_TOKEN`; README documents it and the reopen workaround. |

### SQ-58: Default project key pattern matches SonarQube's key rule

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![XS](badges/size-xs.svg) |
| **What** | Without `project_key_pattern`, the schema, issue form and plan accept `^\S+$`. |
| **Why** | SonarQube allows only letters, digits, `-`, `_`, `.`, `:`: a key like `acme:repo@v2` fails only at apply on `main`. |
| **Notes** | Default becomes `^[A-Za-z0-9_.:-]+$` in `tools/schemas.py` and every `base.tf`. |
| **Done when** | A request with such a key is refused; covered by a test. |

### SQ-59: Check that every root's `base.tf` and `variables.tf` are the same file

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![XS](badges/size-xs.svg) |
| **What** | Each `environments/<env>` keeps a copy of the merge rules; `tools/lib/platform.py` mirrors them. |
| **Why** | A change in one copy makes environments, and the schemas, merge differently, unnoticed. |
| **Notes** | — |
| **Done when** | A pre-commit hook fails when a copy differs from `environments/main`'s. |

### SQ-60: `project:cleanup` checks the view edits before writing anything

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![XS](badges/size-xs.svg) |
| **What** | `check()` does not try the applications / portfolios edits of `delete` rows. |
| **Why** | A flow-style list on a later row leaves earlier rows applied and no `delete_in_sonarqube.csv` with their `state rm`. |
| **Notes** | — |
| **Done when** | Such a CSV changes nothing; covered by a test. |

### SQ-61: One `project_dirs` for `candidates` and `approve_cleanup`

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![XS](badges/size-xs.svg) |
| **What** | Both build `data/projects` + `environments/*/projects`, each with the same shortcut. |
| **Why** | Two rules that must change together. |
| **Notes** | — |
| **Done when** | One function, used by both. |

### SQ-62: Issue `update`: say that comments in the project file are dropped

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![XS](badges/size-xs.svg) |
| **What** | `issue_to_project` rewrites the file with `yaml.safe_dump`; `project:rename` keeps comments. |
| **Why** | A reviewer may not notice a lost comment in the diff. |
| **Notes** | Line-by-line editing only if project files carry comments in practice. |
| **Done when** | The pull request note of an update on a file with comments says they are dropped; covered by a test. |

### SQ-63: Cleanup pull requests skip the `example` environment

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![XS](badges/size-xs.svg) |
| **What** | `approve_cleanup.environments()` lists `environments/example`, which CI leaves out. |
| **Why** | Every cleanup pull request asks for a `state rm` in a test-only state. |
| **Notes** | — |
| **Done when** | `example` is not listed; covered by a test. |
