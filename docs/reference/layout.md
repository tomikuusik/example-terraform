# Repository layout

Where each file goes, and which files are generated. Every tracked top-level entry is in this table (`tests/test_layout.py` checks it).

| Path | Holds | Rule |
|---|---|---|
| `data/` | The data files: what the instance should look like. | One object per `.tf` file, one `module` block; only `data/<kind>/*.tf` and `data/projects/<team>/*.tf` (anything else fails the check). Shared by every environment. Details: [Data files](data-files.md#data-files). |
| `modules/` | The OpenTofu modules the data files call: one object each, and `platform`. | `main.tf`, `variables.tf`, `outputs.tf`, `terraform.tf`, a `tests/` with `tofu test` cases; no provider block, no data. |
| `environments/` | One root module per SonarQube instance (`prod` and `test`; `example` is the sample), and `base.tfvars.json`, the platform data every environment starts from. | An environment holds only what differs: backend, `terraform.auto.tfvars.json`, its own `projects/`, `secrets.enc.json`. `base.tf` and `variables.tf` are the same in every environment. |
| `src/sonar_iac/` | The day-to-day tools: the package behind `sonar-iac` ([Tools reference](tools.md)). | One module per command or job; local files only, never OpenTofu, never SonarQube; never imports the bootstrap. |
| `tests/` | The tests of `src/sonar_iac/` (`test_<module>.py`) and of the scripts (`tests/bin/`); `fixtures/wiring`, a fake repository whose `environments/prod` links to the real root's files and plans filled data folders (one gate, one profile, two team folders, an application, a portfolio) in its `tofu test`. | pytest; fake data only; shared fixtures in `conftest.py`, shared text in `helpers.py`. A fixture's generated files are those of `sonar-iac --root <fixture> folders` (`test_folders.py` checks it). |
| `bootstrap/` | The one-time bootstrap, whole: the package `sonar_iac_bootstrap` (`src/`), its tests, `bootstrap.yaml`, its mise tasks and shell scripts ([Bootstrap](../maintainer-guide/bootstrap/index.md)). | Reads SonarQube and GitHub with GET only. Nothing outside the folder depends on it: delete it when done. |
| `bin/` | Every script, and so every step of CI: the checks (`check`, `test`), OpenTofu per environment (`tofu-init`, `tofu-check`, `tofu-plan`, `tofu-drift`, `tofu-apply`, `tofu-state`, with `tofu-functions.sh`, and what they call: `summary`, `project-guard`, `plan-file`), the issue and cleanup steps (`issue-request`, `cleanup-request`, `cleanup-scan`, `sonar-usage`), the list of environments `ci.yml` is checked against (`environments`), GitHub's side (`gh-pull-request`, `gh-cleanup-issues`) and `in-image`, which runs any of them in the image ([Scripts](scripts.md#scripts)). | Bash, no extension unless sourced; runs the same on a machine, in the image and in CI; the only place that runs `tofu`, and (`gh-*`) the only place that talks to GitHub. shellcheck and `tests/bin/` cover it. |
| `.github/` | The issue form (generated) and the workflows. | A workflow only says when, with which secrets and in which order: each step is one `bin/` script, in the image where it can be. |
| `docs/` | The documentation site: `index.md`, `getting-started/`, `user-guide/` (teams), `maintainer-guide/` (with `bootstrap/`), `reference/` (this page), `explanation/`; and the project records `BACKLOG.md` (open work), `DECISIONS.md`, `AUDIT.md`, the backlog's `badges/`, and `work/` (an open item's working files, not published). | One home per topic, by audience; each page starts with a short summary. Links are relative and checked (`mkdocs build --strict` in `bin/check`). A README in a folder only points here. |
| `mkdocs.yml`, `catalog-info.yaml` | The TechDocs site (`techdocs-core`, the navigation) and the Backstage catalog entry (`backstage.io/techdocs-ref: dir:.`). | A new page gets a `nav` entry. Set `spec.owner` to your owning group. |
| `Dockerfile`, `.dockerignore` | The image CI and Docker users run `bin/` in: every tool the scripts need, linux/amd64 only. | The versions of `mise.toml` (a test compares them; `pre-commit` is only in `mise.toml`, because CI runs `bin/check`), each download checked against a checksum (`age` and `shellcheck` publish no checksum file: the `Dockerfile` holds the checksum of their archive, changed with the version); the repository is mounted, never copied in. The Python environment is in `/opt/venv`, outside `/repo`: the checkout is mounted over `/repo`, and the package, installed editable, is read from there. `uv run` uses that environment as it is (no sync, no download); `HOME` is `/tmp`, so any user id can run the image. |
| `mise.toml` | The tools for work on a machine, and the tasks (`mise tasks`). CI does not use it. | A task is a name for a `bin/` script or a `sonar-iac` command. |
| `pyproject.toml`, `uv.lock` | The Python package, its dependencies and the settings of ruff, mypy and pytest. | Dependencies through `uv add`; the lock is committed. |
| `sonar-iac.toml` | The tools' configuration: the two settings only Python reads ([Tools reference](tools.md#configuration)). | The layout (paths, `prod`, `example`) is fixed, not a key. |
| `.pre-commit-config.yaml`, `.shellcheckrc`, `.hadolint.yaml` | The checks as hooks for `pre-commit install`, and the settings of shellcheck and hadolint (`DL3008` off: the image takes Debian's current packages, unpinned). | A hook is one check of `bin/check` with the files that trigger it; a new check is a function there. |
| `.env.example`, `.mise.local.toml.example` | Templates for local secrets and connection settings. | The real files are git-ignored; a template holds no value. |
| `.gitignore`, `.gitattributes` | What git ignores (secrets, state, plans, local output), and line endings. | A new kind of local output is ignored before it is written. `terraform.tfvars` and `*.local.tfvars` are ignored: they may hold secrets, and OpenTofu loads `terraform.tfvars` on its own. A module is not a root, so only `environments/*/.terraform.lock.hcl` is committed. |
| `AGENTS.md`, `CLAUDE.md`, `README.md` | The rules for agents, and the repository's landing page, which links into `docs/`. | — |

Generated files are committed where their reader needs them, and change only through their generator. They carry
no header comment; `mise run check` runs `folders --check` and `issue-form --check`, which catch a hand edit of theirs.

| File | Generator |
|---|---|
| `data/<kind>/variables.tf`, `outputs.tf`, `terraform.tf`; the same in every team folder; `teams.tf` of `environments/prod` and of every environment that has one (`test`): each `data/projects` folder and the root's own `projects/<team>` | `mise run folders` (`sonar-iac folders`) |
| `.github/ISSUE_TEMPLATE/sonarqube-project.yml` | `mise run issue-form` (`sonar-iac issue-form`) |
| `environments/base.tfvars.json`, `environments/prod/main.tf`, `outputs.tf`, each team folder's `_team.tf` (once, then edited by hand) | The bootstrap's `generate` (`sonar-iac-bootstrap generate-config`) |
| `environments/<env>/imports.tf` | The bootstrap's `generate` (`sonar-iac-bootstrap generate-imports`) |
| `environments/<env>/unmanaged.auto.tfvars.json` | The bootstrap's `generate` (`sonar-iac-bootstrap generate-unmanaged`); `mise run project:promote` drops a team's keys |
| `environments/<env>/projects/<team>/` (once, then edited by hand) | The bootstrap's `generate --into <env>` (`INTO=<env>`) |
| `environments/<env>/moved.tf` (between its markers), `moved_imports.tf` | `mise run moved:generate` (`sonar-iac-bootstrap moved`) |
| `environments/<env>/.terraform.lock.hcl` | `tofu init` (`bin/tofu-init`) |

Local output is git-ignored and never committed:

| Path | Written by |
|---|---|
| `.reports/` | The tools' reports (`candidates.json`, `delete_in_sonarqube.csv` …) and, per environment, `bin/tofu-plan` (`plan.txt`, `summary.md`) and `plan:csv`; `history/` keeps every run. |
| `.bootstrap/<env>/` | The bootstrap of one environment: raw data, derived data, reports. Its values may be sensitive. |
| `environments/<env>/.terraform/`, `plan.tfplan`, `plan.json`, `secrets.auto.tfvars.json`, `*.tfstate` | OpenTofu and `bin/tofu-*`. |
| `.mise.local.toml`, `.env` | You: connection settings and secrets. |
