# AGENTS.md

`sonarqube-iac-example`: OpenTofu manages a SonarQube instance from HCL data files (the source of truth, edited by
hand or via issue → PR), bootstrapped once, read-only, from an existing instance and GitHub. User docs: [README.md](README.md).

**Test repository**: no production instance or data. Agents may run anything, here and in
[`../sonarqube-iac-testbed`](../sonarqube-iac-testbed) and against its instance: `tofu plan` / `apply` / `import` /
`state`, `mise run bootstrap`, the testbed's own tasks. Branch `experiment` (and branches off it) uses the testbed;
`main` never refers to it. How: [Bootstrap against the testbed](bootstrap/README.md#bootstrap-against-the-testbed).

- **Blind to the testbed.** Use only its instance (through the API, as a real admin would), its credentials, the
  commands in that guide, and its fake GitHub files `seed/out/github/*.json`. Never read its code, docs or other
  files: what the data looks like is learned from the instance, as with a real one.
- **Nothing testbed-specific reaches `main`.** Never merge `experiment` into `main`. A fix that is not about the
  testbed is made on `main` and then merged from `main` into `experiment`.

- Environments: `prod` and `test` share `data/`; every command that touches one instance takes the environment
  (`prod` by default), and only the bootstrap's source (`source_environment`, default `prod`) writes `data/`
  ([Work with the environments](README.md#work-with-the-environments)).
- OpenTofu, Python 3.14 via mise + uv (`mise.toml`, `pyproject.toml`). Add no dependency for a few lines.
- Checks: `mise run check` (`bin/check`: generated files up to date, ruff, mypy, shellcheck, actionlint, hadolint,
  `tofu fmt`, `tofu validate`, `tofu test`) and `mise run tools:test` (`bin/test`: pytest, `tests/`, `tools/tests/` and
  `bootstrap/tests/`). Both run without SonarQube or GitHub.
- CI uses no mise and only `actions/*`: every step is a `bin/` script run in the image of the `Dockerfile`
  (`bin/in-image`); a new step is a script there, never logic in a workflow. A tool's version changes in `mise.toml`
  and the `Dockerfile` together (`tests/test_versions.py`).
- Python: every function typed (`mypy`, in `check`), short modules with one job, the tests of `tools/src/sonar_iac/x.py` in
  `tools/tests/test_x.py`, the bootstrap's in `bootstrap/tests/` (pytest; shared fixtures in `conftest.py`). A tool is a
  command of `sonar-iac` (`sonar-iac-bootstrap` for the bootstrap): a module with a `COMMAND`, listed in `cli.py`. It
  takes its paths from `Config` (`tools/src/sonar_iac/config.py`; `sonar-iac.toml` sets only `stale_after_days` and `bootstrap_settings`) and works on files through `Repository`, never a path of its own.
- Every behaviour change gets a check: a case in the touched module's `test_<module>.py`, or a validation with its `tofu test` run.
- Never break (properties of the code, not agent limits):
  - `tools/src/sonar_iac` (day to day) never imports `sonar_iac_bootstrap` (`bootstrap/`: one-time, deletable as one
    folder; ruff enforces it).
  - No tool in either package runs OpenTofu (the bootstrap's `reset` asks `bin/tofu-state` for the size of the state) or writes to SonarQube; `bootstrap/` sends GET requests only
    (enforced). Local files only. Only `bin/tofu-*` run OpenTofu (mise, CI, Docker); only `tools/bin/gh-*` talk to GitHub.
  - Generated files (the issue form, the data folders' `variables.tf` / `outputs.tf` / `terraform.tf`, `teams.tf`,
    `environments/base.tfvars.json`, `imports.tf`, `unmanaged.auto.tfvars.json`, `moved_unmanaged.tf`) change only through
    their generator.
- Secrets: reading and using the testbed's credentials is fine; never commit a value, except SOPS-encrypted in
  `environments/<env>/secrets.enc.json` (`.mise.local.toml`, `.env*`, `*.agekey`, `secrets.auto.tfvars.json`,
  `*.tfstate*`, `*.tfplan`, `plan.json`, `.bootstrap/prod/raw/` stay git-ignored). Tests use fake data only.
  A committed value: stop, say what and where, recommend rotation.
- Writing (code, docs, replies): brief, precise, correct terminology. Correct mistakes when you find them, including the user's.
- Agents own the code in this repository and are free to change any of it (refactor, rename, move, delete) without asking, within the rules here.
- Propose better approaches, even if they depart from what was agreed. Explain the trade-off and wait for explicit approval before acting.
- Ask only what the user must decide, with selectable options, the recommended one first.
- Commits: every change ends committed (`git status` clean), on the current branch, in small logical commits with
  imperative, specific messages and `SQ-n` when working a backlog item.
  - Before each commit, both checks pass. A change that makes a doc sentence wrong fixes it in the same commit.
  - Delete a finished item in the same commit. A commit that only files items is `Backlog: file SQ-n …`.
  - The owner keeps a copy of this repository in another one, made with `bin/copy-over` ([Scripts](README.md#scripts)). A push's report names that command and the files changed since `copied=` in it. Set `copied=` to a revision, and commit, only when the owner says the copy holds that revision.
  - A pre-existing change you did not make is committed separately or surfaced. Agents may `git push` `main` and `experiment` to `origin`; never force-push. Never run `gh`: the user does every other GitHub operation.
- End of a task: what changed (commits), what was checked, what was not and its risk, what waits on the user.

More detail, read as needed:
- [README.md](README.md): quick starts for teams and maintainers, onboarding and promotion, layout, project file
  format, precedence, day-to-day operations
- [docs/TOOLS.md](docs/TOOLS.md): day-to-day tools, `sonar-iac` (issue form, rename, cleanup, plan CSV)
- [bootstrap/README.md](bootstrap/README.md): bootstrap tutorial, onboarding (test first), takeover, GitHub
  integration, reports, move rules, decommission
- Docs live next to the code; content has one home, and `tests/test_layout.py` checks every relative link and anchor
- [docs/BACKLOG.md](docs/BACKLOG.md): open work. Check it first, file what you find
- [docs/DECISIONS.md](docs/DECISIONS.md): decisions agents made without asking; add yours when working autonomously
