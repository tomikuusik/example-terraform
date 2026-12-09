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
| SQ-156 | Staged onboarding: test first from its own fetch, then promote team by team to prod | ![open](badges/open.svg) | ![P0](badges/p0.svg) | ![L](badges/size-l.svg) |
| SQ-162 | Run staged onboarding on the testbed | ![open](badges/open.svg) | ![P0](badges/p0.svg) | ![M](badges/size-m.svg) |
| SQ-165 | Test first: bootstrap the platform from test, then onboard prod into the catch-all | ![open](badges/open.svg) | ![P0](badges/p0.svg) | ![L](badges/size-l.svg) |
| SQ-170 | `folders` writes the moves out of a root's catch-all | ![open](badges/open.svg) | ![P0](badges/p0.svg) | ![M](badges/size-m.svg) |
| SQ-171 | Test's own applications and portfolios, promoted into `data/` | ![open](badges/open.svg) | ![P0](badges/p0.svg) | ![M](badges/size-m.svg) |
| SQ-172 | Migrate an existing state into the test-first flow with the catch-all | ![open](badges/open.svg) | ![P0](badges/p0.svg) | ![L](badges/size-l.svg) |
| SQ-173 | `bin/` runs OpenTofu only; the tools live in `tools/` | ![open](badges/open.svg) | ![P0](badges/p0.svg) | ![M](badges/size-m.svg) |
| SQ-151 | Dependency updates and the issue-to-PR workflows | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![S](badges/size-s.svg) |
| SQ-153 | One home for a project attribute and for a check name | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![S](badges/size-s.svg) |
| SQ-154 | Module details: outputs, defaults and dependencies | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![S](badges/size-s.svg) |
| SQ-163 | An integration test of the catch-all import and promotion against a stubbed API | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| SQ-148 | `exclude_standard_groups` and empty role sets leave the template's grants in place | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-149 | Typed wiring between roots, data folders and modules | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![M](badges/size-m.svg) |
| SQ-150 | Verify on the testbed what the mock provider cannot show | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![M](badges/size-m.svg) |
| SQ-138 | Tests that assert too little or depend on the real repository | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![S](badges/size-s.svg) |
| SQ-139 | Bootstrap details to verify: `moved.py` default, tag case, duplicated import IDs | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![S](badges/size-s.svg) |
| SQ-111 | Make the image reproducible and cheaper to build | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| SQ-113 | Secrets in pull-request plans: who can read the admin token | ![decision](badges/decision.svg) | ![P1](badges/p1.svg) | ![S](badges/size-s.svg) |
| SQ-115 | The bootstrap is not deletable as one folder | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![M](badges/size-m.svg) |
| SQ-116 | Bootstrap internals: typed step calls, HCL-era model keys, smaller writer | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![M](badges/size-m.svg) |
| SQ-117 | Stale references in code and docs | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![S](badges/size-s.svg) |
| SQ-118 | Small code cleanups and a wider ruff rule set | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![S](badges/size-s.svg) |
| SQ-120 | `bin/check`: show the failing tofu test, cache providers | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![S](badges/size-s.svg) |
| SQ-123 | Data format: HCL module per file, or data files with `for_each` | ![decision](badges/decision.svg) | ![P2](badges/p2.svg) | ![L](badges/size-l.svg) |
| SQ-124 | State size: one state of ~17,500 resources per environment | ![decision](badges/decision.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| SQ-125 | Say what the data files do not control, and offer a drift report | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-126 | State encryption | ![decision](badges/decision.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-127 | What the `test` environment is: full copy of production data, or a fixture | ![decision](badges/decision.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| SQ-128 | Build the CI image once and reuse it from a registry | ![decision](badges/decision.svg) | ![P3](badges/p3.svg) | ![S](badges/size-s.svg) |
| SQ-107 | Encrypt plans with OpenTofu's native encryption and delete `bin/plan-file` | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| SQ-97 | First run of the rebuilt workflows on GitHub | ![waiting](badges/waiting.svg) | ![P1](badges/p1.svg) | ![S](badges/size-s.svg) |
| SQ-54 | Schema-check environment project files against their own environment's platform data | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-53 | Create managed quality profiles after the managed profile they inherit from | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| SQ-44 | Weekly cleanup scan workflow: one issue per candidate | ![waiting](badges/waiting.svg) | ![P2](badges/p2.svg) | ![XS](badges/size-xs.svg) |
| SQ-45 | `approved-cleanup` label → decommission PR | ![waiting](badges/waiting.svg) | ![P2](badges/p2.svg) | ![XS](badges/size-xs.svg) |
| SQ-98 | Integrate the branches into main, keep the testbed on experiment, retire the old branches (history kept) | ![deferred](badges/deferred.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| SQ-96 | Compute import addresses from the data files, not from the last `generate`'s model | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![M](badges/size-m.svg) |

## Items

### SQ-156: Staged onboarding: test first from its own fetch, then promote team by team to prod

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P0](badges/p0.svg) ![L](badges/size-l.svg) |
| **What** | Parent of SQ-157 to SQ-162. Test holds every project as code (its own team folders, generated from test's fetch); prod holds the projects not onboarded yet in a catch-all (`modules/unmanaged`) that keeps them in state, lets the UI edit them, and enforces a guide link, group permissions and a quality gate. `sonar-iac promote <env> <team>` moves a team folder into the shared `data/projects/` and moves its projects out of every catch-all. Interfaces: `docs/work/SQ-156/contract.md`. |
| **Why** | Lets prod be taken over one team at a time without leaving projects unmanaged, and rehearses every team on test first. |
| **Notes** | Owner decisions 2026-12-09 in `docs/DECISIONS.md` (marker: guide link; test from its own fetch; rules: group permissions and gate; at promotion what the definition does not set resets). Testbed runs happen on `experiment` only. |
| **Done when** | SQ-157 to SQ-161 are closed and SQ-162 has run on the testbed; `docs/work/SQ-156/` is deleted. |

### SQ-162: Run staged onboarding on the testbed

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P0](badges/p0.svg) ![M](badges/size-m.svg) |
| **What** | On `experiment`: import N projects through the catch-all; edit one in the UI (no update planned, `tofu-drift` reports it); delete one in the UI (not created again); onboard a team into test; promote it (test plans no change, prod plans moves and 0 destroy; unset rules reset). The mock provider cannot import, so the import with `for_each` and the promotion `moved` blocks (project, grants, gate) are checked here; SQ-157 checked the project's import and move offline against a stubbed API. |
| **Why** | The mock provider cannot show the import, the refresh or the API listing. |
| **Notes** | Part of SQ-156. Testbed work happens on `experiment` only; merge `refactor` into it first. |
| **Done when** | Each step's plan summary is recorded under SQ-156's commit; every surprise is filed. |

### SQ-165: Test first: bootstrap the platform from test, then onboard prod into the catch-all

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P0](badges/p0.svg) ![L](badges/size-l.svg) |
| **What** | Parent of SQ-166 to SQ-168. The owner's order: (1) bootstrap the platform (settings, template, gates, profiles) from **test**; (2) onboard test's projects into `environments/test/projects/<team>` and operate test; (3) onboard prod's platform: adopt the shared objects by import, prod's projects into prod's catch-all; (4) promote team by team (`project:promote -- test <team>`). Today `data/`, `base.tfvars.json` and the GitHub match come only from the environment `main` (`Config.main_environment`, fixed), and `generate-imports` of any other environment needs main's model. |
| **Why** | The owner's instances are `test` and `prod`; test is a copy of prod's database and is where the solution is tried first. |
| **Notes** | Owner, 2026-12-09: rename `main` to `prod` now (SQ-166); test and prod databases are copies, so no difference report: the first prod plan shows any drift and the owner reviews it; projects only on prod go to prod's catch-all. The owner copies this repository's changes into another repository whose prod must keep working until the cut-over; nothing here targets that prod. Checked on the testbed with SQ-162. |
| **Done when** | SQ-166 to SQ-168 are closed and the flow is in `docs/maintainer-guide/bootstrap/onboarding.md`; the testbed run of SQ-162 follows this order. |
| **Created** | 2026-12-09 |
| **Type** | feature |

### SQ-170: `folders` writes the moves out of a root's catch-all

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P0](badges/p0.svg) ![M](badges/size-m.svg) |
| **What** | When a key leaves a root's catch-all because a team folder that root runs now defines it, nothing writes the `moved` blocks unless `sonar-iac promote` runs. The bootstrap's `generate --into test` after a catch-all import (`ONBOARD=none` first, then `ONBOARD="s42"`) drops the key from `unmanaged.auto.tfvars.json` (`folders.drop_defined`) and writes an `import` for the team's address, so test's plan destroys the catch-all instance (refused by `prevent_destroy`). Make the moves part of `sonar-iac folders`: whenever it drops a key from a root's map, it appends the moves (project, group grants, gate: the rules of `promote.moves`) to a generated `environments/<env>/moved_unmanaged.tf`; the bootstrap writes no import for a key that moves. `promote` then only moves the folder and calls `folders`. |
| **Why** | The owner's phase 3: test first holds every project in its catch-all, then onboards teams as code; phase 4 promotes them to prod. Both must plan 0 to destroy. |
| **Links** | parent: SQ-165 |
| **Notes** | Owner, 2026-12-09: keep the current layout (`data/` shared, `environments/test/projects` test's own). Moves already applied stay in the file (harmless). |
| **Done when** | A bootstrap test: `ONBOARD=none` then `ONBOARD=s42` on test as the source writes `moved_unmanaged.tf` with the project's move and no import for it; a `tests/test_folders.py` case drops a key and writes its moves; `project:promote` tests still pass; offline real-provider check as in SQ-157 if possible, else SQ-162. |
| **Created** | 2026-12-09 |
| **Type** | feature |

### SQ-171: Test's own applications and portfolios, promoted into `data/`

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P0](badges/p0.svg) ![M](badges/size-m.svg) |
| **What** | Applications and portfolios are generated only into `data/applications` / `data/portfolios`, and only once all their projects are in `data/projects` (`run.py` `views_wait`), so with test as the source they are never written. Give a root its own `environments/<env>/applications/` and `portfolios/`, called from its root as `data/` ones are; the bootstrap's `generate --into` writes a view there once all its projects are code in that root; `promote` (and `folders`) move a view into `data/` once each of its projects is in prod: promoted, or still in prod's catch-all. A view may therefore refer to a catch-all project (`module.unmanaged` keys joined into the map views read). |
| **Why** | The owner's phase 3 manages applications and portfolios in test; phase 4 propagates them to prod gradually. |
| **Links** | parent: SQ-165 · blocked-by: SQ-170 |
| **Notes** | Owner, 2026-12-09. Views keep their edition rules (applications Developer+, portfolios Enterprise+). |
| **Done when** | Bootstrap and tool tests: a view whose projects are in test's own folders is written to `environments/test/applications/`; `promote` moves it into `data/applications/` and refuses while one of its projects is neither in `data/projects` nor in prod's catch-all; `tofu test` plans a view over a catch-all project. |
| **Created** | 2026-12-09 |
| **Type** | feature |

### SQ-172: Migrate an existing state into the test-first flow with the catch-all

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P0](badges/p0.svg) ![L](badges/size-l.svg) |
| **What** | The owner's test and prod are managed today by another repository's OpenTofu/Terraform state, which must be migrated, not replaced. `bootstrap/README.md` "Take over an existing state" (`moved:generate`, `[[forget]]` rules, `generate-imports --only-creates`) predates the catch-all and the test-first source: `generate/moved.py` pairs a planned delete with a planned create, but a catch-all project is planned as an *import* (`environments/<env>/unmanaged.tf` imports every key of `var.unmanaged`), and every old per-project resource the catch-all does not model (settings, links, user grants, associations, webhooks, views) is unmatched. Make the takeover work for phase 1 (platform, gates, profiles as code; every project in the catch-all), for both cases: the old state uses the same provider (`jdamata/sonarqube`, any version, `registry.terraform.io` or `registry.opentofu.org`), or another provider (mirror, fork). Then write the step-by-step guide for test first, then prod. |
| **Why** | Owner, 2026-12-09: "I cannot create a new state, need to migrate from the old"; the guide must cover this scenario step by step. |
| **Links** | parent: SQ-165 |
| **Notes** | Owner decisions: test first, then prod (SQ-165); catch-all overrides link, group permissions, gate; nothing may be destroyed in SonarQube. Old resources the new code does not model are forgotten (`removed { destroy = false }`), never destroyed. A move into a catch-all address must not be fought by its import block (OpenTofu skips an import whose target is already in state after the move: verify). Terraform state read by OpenTofu: check whether provider addresses need `tofu state replace-provider`, and say so in the guide. The old repository must stop applying before the new one applies; back up the state first (`tofu state pull`). |
| **Done when** | `mise run moved:generate` on a plan of phase 1 against an old state writes moves into `module.unmanaged…["<key>"]` for old projects of the same provider and forgets the rest it cannot pair (a mode named in the guide), with bootstrap tests for both provider cases; an offline check with the real provider against a stubbed API plans 0 to destroy (or the gap is left to SQ-162 and said so); `bootstrap/README.md` has a numbered guide "Migrate an existing state, test first, then prod" whose every command exists. |
| **Created** | 2026-12-09 |
| **Type** | feature |

### SQ-173: `bin/` runs OpenTofu only; the tools live in `tools/`

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P0](badges/p0.svg) ![M](badges/size-m.svg) |
| **What** | `bin/` mixes OpenTofu with the tools. Keep in `bin/`: `tofu-init`, `tofu-check`, `tofu-plan`, `tofu-drift`, `tofu-apply`, `tofu-state`, `tofu-functions.sh`, `plan-file`, `project-guard`, `summary`, `environments`, and the repository's dev scripts `check`, `test`, `in-image`. Move to `tools/bin/`: `issue-request`, `cleanup-request`, `cleanup-scan`, `sonar-usage`, `gh-pull-request`, `gh-cleanup-issues`. Move the Python package `src/sonar_iac` to `tools/src/sonar_iac` and its tests to `tools/tests` (as `bootstrap/src`, `bootstrap/tests`); repository-level tests (layout, workflows, versions, no comments, `bin/`, the HCL fixtures `bin/check` runs) stay in `tests/`. Update `pyproject.toml` (`packages`, mypy and pytest paths), `Dockerfile`, the workflows, `mise.toml`, `.pre-commit-config.yaml`, `bin/check`, `AGENTS.md` (the rules "only `bin/tofu-*` run OpenTofu" and "only `bin/gh-*` talk to GitHub" become `tools/bin/gh-*`), the README layout table and every doc path. |
| **Why** | Owner, 2026-12-09: `bin/` holds only what is relevant for running the plan; the tools (bootstrap, promote, the issue and cleanup steps) live in `tools/` or `bootstrap/`. |
| **Links** | blocked-by: SQ-170, SQ-171, SQ-172 |
| **Notes** | Owner decisions: the Python tools go to `tools/` (`tools/src/sonar_iac`, `tools/tests`); `check`, `test`, `in-image` stay in `bin/`. The commands (`sonar-iac`, `sonar-iac-bootstrap`) and mise task names stay. `bin/in-image` must still run `tools/bin/*` in the image. Do it after the open SQ-170 to SQ-172 merge: they change `src/sonar_iac`. |
| **Done when** | `ls bin` shows only the scripts kept above; `ls tools` shows `bin/`, `src/sonar_iac/`, `tests/`; the README layout test names every top-level entry; `mise run check`, `mise run tools:test` and `bin/in-image bin/check` pass; `git grep -nE "src/sonar_iac\b|bin/(issue-request|cleanup-request|cleanup-scan|sonar-usage|gh-)"` finds only `tools/` paths and history. |
| **Created** | 2026-12-09 |
| **Type** | chore |

### SQ-151: Dependency updates and the issue-to-PR workflows

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![S](badges/size-s.svg) |
| **What** | No Dependabot or Renovate config keeps the action SHA pins, the tool versions (`mise.toml` and the `Dockerfile` together) or `uv.lock` current: add one. `issue-to-pr.yml` runs on the `approved-request` label without checking that the issue came from the `sonarqube-request` form; `issue-to-pr.yml` and `cleanup-to-pr.yml` are near-copies: one reusable workflow or one `bin/` script. |
| **Why** | Pins age silently; a mislabelled issue of another kind reaches the parser. |
| **Notes** | Clean maintainability review 2026-12-08 (L5); the missing config and the label condition are confirmed. |
| **Done when** | The update config exists and its PRs pass the version test; the workflow checks the form label; one copy of the issue-to-PR steps. |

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

### SQ-163: An integration test of the catch-all import and promotion against a stubbed API

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![M](badges/size-m.svg) |
| **What** | No committed check plans `modules/unmanaged`'s `import` with `for_each` or a promotion's `moved` blocks (written by `sonar-iac promote`) with the real `jdamata/sonarqube` provider. `tests/unmanaged.tftest.hcl` and the root test in `environments/main/tests/main.tftest.hcl` use the mock provider and `override_module`. Add a test that starts a stub of the SonarQube API on a free port and runs `tofu plan` with the real provider in a scratch copy of a fixture root: step 1 (import 2 projects) plans "2 to import, 0 to change"; step 2 (one project promoted, with the `moved` blocks `promote` writes) plans 0 to destroy. |
| **Why** | The mock provider cannot import ("Importing is not supported in testing context") and a `tofu test` cannot change config between runs, so a regression in the import or the move addresses is only found on the testbed (SQ-162) or in prod. The offline run in SQ-157 showed the real provider does this against a stub: without the `moved` block it plans "1 to destroy". |
| **Notes** | Only `bin/tofu-*` run OpenTofu: run it from a `bin/` script or extend `bin/check`, not from Python. Needs the provider in the plugin cache (no network in CI beyond the registry). The stub answers GET only, with fake data; extend it for grants (`/api/permissions/*`) and gates (`/api/qualitygates/*`) to check those moves too. |
| **Done when** | `mise run check` runs the stub plan and fails when a `moved` block of `promote` is dropped (shown by a test that removes one). |
| **Created** | 2026-12-09 |
| **Type** | chore |

#### Details

The stub used in SQ-157 (scratch, not committed; `PROJECTS` is the state of SonarQube):

```python
import json, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
PROJECTS = {"acme:a": ("A (renamed in UI)", "private"), "acme:b": ("B", "public")}
class H(BaseHTTPRequestHandler):
    def _send(self, body, ctype="application/json"):
        data = body.encode() if isinstance(body, str) else json.dumps(body).encode()
        self.send_response(200); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        sys.stderr.write(f"GET {self.path}\n")
        if u.path == "/api/server/version": return self._send("10.6.0.92116", "text/plain")
        if u.path == "/api/system/info": return self._send({"System": {"Version": "10.6.0.92116", "Edition": "Community"}})
        if u.path == "/api/system/status": return self._send({"status": "UP", "version": "10.6.0.92116"})
        if u.path == "/api/projects/search":
            ks = q.get("projects", [""])[0].split(",")
            comps = [{"key": k, "name": PROJECTS[k][0], "visibility": PROJECTS[k][1], "qualifier": "TRK"} for k in ks if k in PROJECTS]
            return self._send({"paging": {"pageIndex": 1, "pageSize": 100, "total": len(comps)}, "components": comps})
        if u.path == "/api/components/show":
            k = q.get("component", [""])[0]
            return self._send({"component": {"key": k, "name": PROJECTS.get(k, ("", ""))[0], "tags": [], "visibility": PROJECTS.get(k, ("", "private"))[1]}})
        if u.path == "/api/settings/values": return self._send({"settings": [], "setSecuredSettings": []})
        return self._send({})
    def do_POST(self):
        sys.stderr.write(f"POST {self.path}\n"); self._send({})
HTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
```

Provider block: `provider "sonarqube" { host = "http://127.0.0.1:<port>" token = "x" }`. Step 1 is a root with `module.unmanaged` and the `import` of `environments/main/unmanaged.tf`; step 2 adds a team folder with the project, drops its key from the map and adds the `moved` block.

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
| **What** | Settle each with an import or apply, then a second plan, on the testbed, and record the result as a test or a validation: the `setting` block order of a project; gate condition order; portfolio tag order; when the portfolio mode check runs; whether removing a profile rule override deactivates an inherited rule, and whether `severity = null` diffs; private-to-public permission order; that a `key` change on an application and a `visibility` change on a portfolio replace; what destroying the default permission template, a new-code period or the default gate does; whether `SONAR_HOST_<ENV>` overrides the configured host; that a project or profile delete (a `removed` block in its folder, SQ-101) plans `1 to forget, 0 to destroy` with no state command. |
| **Why** | Each is a possible perpetual diff, a replace, or a silent change that `tofu test` with mocks cannot see. |
| **Notes** | Terraform piece review 2026-12-09 (project, profile F4, gate F2 F3, application F5, portfolio F1 F3 F5, platform F1, env-main F2). Testbed work happens on `experiment` only. Also (Clean sceptical review 2026-12-08 F12): permissions on keys with `:` are created "idempotently" instead of imported. |
| **Done when** | Each question has a recorded answer, and each confirmed problem an item or a fix. |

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

### SQ-111: Make the image reproducible and cheaper to build

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P2](badges/p2.svg) ![M](badges/size-m.svg) |
| **What** | Pin `debian:trixie-slim` by digest and the apt packages; pin every tool's SHA-256 as an `ARG` (checked by `tests/test_versions.py`), not the checksum file of the same release; pin the Python patch version; `uv sync --frozen --no-install-project` before `COPY src`; correct the README `docker run` example (`--user`). |
| **Why** | "Every download is checked against a checksum" detects corruption, not a replaced release; any Python edit rebuilds the dependency layer; the README example leaves root-owned files. |
| **Notes** | Maintainability review 2026-12-08 (M3), Sceptical review 2026-12-08 (#14). Building once and reusing the image from a registry is SQ-128 (an owner decision). |
| **Done when** | `hadolint` passes; a test fails when an `ARG` hash is missing; editing `src/` leaves the dependency layer cached. |

### SQ-113: Secrets in pull-request plans: who can read the admin token

| | |
|---|---|
| **Status** | ![decision](badges/decision.svg) ![P1](badges/p1.svg) ![S](badges/size-s.svg) |
| **What** | PR plans run the PR's own code with the plan environment's secrets (`SONAR_TOKEN`, backend token, `ALM_SECRETS`, `SOPS_AGE_KEY`), and the README tells the owner to put the same token in `<env>-plan` and `<env>`. Options: (a, recommended) required reviewers on `<env>-plan` are mandatory, and the plan environment gets its own read-only token where the backend allows; (b) plan only after merge, no PR plans with secrets; (c) keep the documented risk. |
| **Why** | Anyone who can push a branch can read the admin token today. |
| **Notes** | Maintainability review 2026-12-08 (M6), Sceptical review 2026-12-08 (#4). Owner decides. |
| **Done when** | The owner picks an option; then the README "Set up once" and `environment.yml` match it. |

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
| **Notes** | Maintainability review 2026-12-08 (Low). Taste where noted in the review. Also: `resources.import_id` is called only by tests; `FORCE=0` / `NO_GITHUB=false` count as set (`bootstrap/.../cli.py`); `VIEWS` names two different constants (Clean maintainability review 2026-12-08 L2, Taste; Ponytail audit 2026-12-08 #18). From SQ-105 (CLI errors are one line since 2026-12-09): one error base class for `CleanupError`, `RequestError` and the rest, caught in `command.py` dispatch; domain code raises instead of calling `sys.exit`. From SQ-110: `Config` keeps ~80 lines of loader for two configurable keys (`stale_after_days`, `bootstrap_settings`); shrink it. |
| **Done when** | `uv run ruff check` with the new rules passes; no duplicate definitions left. |

### SQ-120: `bin/check`: show the failing tofu test, cache providers

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![S](badges/size-s.svg) |
| **What** | `tofu test | tail -1` hides which test failed; nine `tofu init` per run without `TF_PLUGIN_CACHE_DIR`; `tofu-*` scripts get `set -e` only through the sourced library. |
| **Why** | A failing check must say what failed; a cold run downloads the provider nine times. |
| **Notes** | Maintainability review 2026-12-08 (Low). |
| **Done when** | A failing tofu test prints its name; a second cold run with the cache downloads nothing. |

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
| **Notes** | Waits on the user, who runs every GitHub operation: create the GitHub Environments `main-plan`, `main`, `test-plan`, `test` (README, Set up once), then a pull request, a push to `main` and one issue of each kind. Also confirm SQ-102 and SQ-103 (done in code, not run): a PR plan does not cancel a pending apply; `main` runs after `test`, is skipped after a failed `test`, and a manual run with `environment` `main` runs it alone; the sealed plan lasts the approval wait. |
| **Done when** | Each workflow ran once with the expected result, or its failure is filed. |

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
| **Notes** | Found in SQ-94. Today the command stops when the model is missing and the README says to bootstrap `main` first and the other environment before hand edits. `sonar_iac.projects.resolved` and `candidates.named` already resolve most references. Since SQ-129 `model.json` accumulates across runs: a data file deleted by hand keeps its import until `--force` or `reset`, and the plan then fails on an import with no configuration. |
| **Done when** | `generate-imports --env test` gives the same `imports.tf` with the model deleted, and follows a hand-renamed project file; a test covers both. |
