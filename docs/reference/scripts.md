# Scripts and checks

Every step is a `bin/` script, the same on a machine, in Docker and in CI.

## Scripts

| Script (mise task) | Does | Needs |
|---|---|---|
| `bin/tofu-init <env>` (`tofu:init`) | `tofu init` against the environment's backend. | `SONAR_TOKEN`; `TF_TOKEN_<backend host>` for a remote backend, unless `tofu login` stored it. |
| `bin/tofu-check <env>` (`tofu:check`) | Without the backend or SonarQube: the variables, the secrets against the platform data, `tofu fmt -check` (modules and the environment), `tofu validate`. | As `tofu-init`; `SOPS_AGE_KEY` or `SOPS_AGE_KEY_FILE` with a `secrets.enc.json`; a value for every `secured_setting_keys` entry and `client_secret`, `private_key` for every managed `alm` key, from `secrets.enc.json` or `TF_VAR_secured_settings`, `TF_VAR_alm_secrets`. |
| `bin/tofu-plan <env>` (`tofu:plan`) | The checks of `tofu-check` but formatting, init, plan. Writes `environments/<env>/plan.tfplan`, `.reports/<env>/plan.txt`, `.reports/<env>/summary.md` and, outside CI, `environments/<env>/plan.json` for `mise run plan:csv -- <env>`. Fails, and deletes `plan.tfplan`, if the plan deletes or replaces a project, a quality profile, an application, a portfolio or the permission template (`bin/project-guard`): a rename or move without its `moved` block, or a file deleted without its `removed` block. A forget passes. When `unmanaged.auto.tfvars.json` is not empty, it first lists the instance's projects (one paged `projects/search`) and passes the map without the keys SonarQube no longer has as a `-var-file`, so a project deleted in the UI is not created again; it prints the dropped keys, and stops if the listing fails. | As `tofu-check`, and `SONAR_HOST` with an `unmanaged` map. |
| `bin/tofu-drift <env>` (`tofu:drift`) | `tofu plan -refresh-only`: prints, per resource address, the attributes whose value changed in SonarQube outside OpenTofu (names only, never values), or `deleted`; changes nothing. | As `tofu-plan`. |
| `bin/tofu-apply <env>` (`tofu:apply`) | Applies the plan `tofu-plan` saved; without one it stops, and it stops if `bin/project-guard` refuses that plan. The plan holds the variables. | As `tofu-init`. |
| `bin/tofu-state <env>` | Prints the number of resources in the environment's state (0 without one); it only reads. The bootstrap's `reset` asks it. | `TF_TOKEN_<backend host>` for a remote backend. |
| `bin/tofu-functions.sh` | Shared by the scripts, sourced. | — |
| `bin/plan-file seal\|open <env>` | Seals the saved plan to `.reports/<env>/plan.tfplan.enc` (AES-256, the key derived with PBKDF2), or opens it again: how CI carries the plan from the job that made it to the job that applies it. | `PLAN_KEY`, else `SONAR_TOKEN`; `openssl`. |
| `bin/check [NAME…]` (`check`) | Every check, or the named ones (`--list`). | The tools of `mise.toml`, or the image. |
| `bin/test [PYTEST ARGS]` (`tools:test`) | pytest. | As `bin/check`. |
| `bin/in-image <command…>` (`ci`) | Builds the image and runs the command in it. | buildah and podman, or podman, or docker. |
| `bin/environments [ENV]` | The environments that exist, as a list (`tests/test_workflows.py` checks that `ci.yml` has one job for each). Plain bash. | — |
| `bin/issue-request`, `bin/cleanup-request` | An approved issue into the data files, and the pull request's text into `.reports/pull-request/`. | `ISSUE_BODY`, `ISSUE_NUMBER`. |
| `bin/cleanup-scan <issues.json> [ENV]`, `bin/sonar-usage [ENV]` | The cleanup candidates and the issue changes; the instance's project list. | `SONAR_HOST`, `SONAR_TOKEN` (read). |
| `bin/gh-pull-request <branch> <dir>`, `bin/gh-cleanup-issues list\|sync` | On the runner: commit and open or update the pull request; list and sync the cleanup issues. Titles and bodies come from data files and SonarQube, so they are only ever passed as arguments or files. | `git`, `gh`, `GH_TOKEN`. |

An environment is a folder `environments/<env>/` with a `terraform.tf`; any other argument, or more than one,
exits 2 and lists the environments.

The scripts run with `errexit`. A command whose failure must stop a script is never the condition of an `if` or a
`while`, where bash ignores the failure: `bin/check` runs each check outside an `if`, and `bin/sonar-usage` calls
the API in the loop's body.

## Checks

| Command | What it runs |
|---|---|
| `mise run check` (`bin/check`) | Generated files up to date, ruff, mypy, shellcheck (`bin/`, `bootstrap/*.sh`), actionlint, hadolint, `tofu fmt`, `tofu validate` per environment (with a placeholder `SONAR_TOKEN` when none is set: the provider block wants one, and validate never connects), `tofu test` of the modules, the environments and `tests/fixtures/wiring` (a mock provider where a module has resources). It also fails on a file under `data/projects/` or `data/` that OpenTofu wouldn't read, such as a `.yml` project file or a folder nested too deep. And it builds this docs site with `mkdocs build --strict`: a page missing from `mkdocs.yml`'s `nav`, or a link or anchor that does not resolve, fails it. |
| `mise run tools:test` (`bin/test`) | pytest: `tests/` (the tools and `bin/`) and `bootstrap/tests/`. One case: `mise run tools:test -- -k <name>`. |

No file but the Markdown docs holds a comment: the explanation is in the docs, a tool's setting in its config file
(`pyproject.toml`, `.shellcheckrc`, `.hadolint.yaml`). `tests/test_no_comments.py` fails on a comment in any tracked
file; a shebang and the header `tofu init` writes in `.terraform.lock.hcl` are the only ones allowed.

CI runs both on every pull request (`checks.yml`). `mise run check -- <name>` runs one check (`bin/check --list`);
`pre-commit install` runs, on every commit, the checks whose files changed.
