# AGENTS.md

`sonarqube-iac-example`: OpenTofu manages SonarQube from JSON data files, one root module and one state per environment,
filled once, read-only, from an existing instance. User docs: [README.md](README.md); reasons: [DESIGN.md](DESIGN.md).

**Test repository**: no production instance or data. Agents may run anything, here and in
[`../sonarqube-iac-testbed`](../sonarqube-iac-testbed) and against its instance: `tofu plan` / `apply` / `import` /
`state`, the bootstrap, the testbed's own tasks. Branch `experiment` (and branches off it) uses the testbed;
`main` never refers to it. How: [Bootstrap against the testbed](bootstrap/README.md#bootstrap-against-the-testbed).

- **Blind to the testbed.** Use only its instance (through the API, as a real admin would), its credentials and
  the commands in that guide. Never read its code, docs or other files: what the data looks like is learned from
  the instance, as with a real one.
- **Nothing testbed-specific reaches `main`.** Never merge `experiment` into `main`. A fix that is not about the
  testbed is made on `main` and then merged from `main` into `experiment`.
- **Generated testbed data is never committed.** Run the bootstrap against the testbed in a throwaway worktree.

- Layout: `platform/` and `teams/<team>/data/` hold values only, `teams/<team>/<project>/` the code of one project,
  `modules/` resources, variable types and the tiers of access only, `environments/<env>` one root module with one state (owner,
  2026-12-22). Values and `modules/` never refer to each other
  ([Data and modules are apart](DESIGN.md#data-and-modules-are-apart)). Only `environments/test` exists.
- OpenTofu, Python 3.14 via mise + uv (`mise.toml`, `pyproject.toml`). Add no dependency for a few lines.
- Checks: `scripts/check` (ruff, mypy, shellcheck, tflint, `tofu fmt`, `tofu validate`, `tofu test`, a plan of `teams/`)
  and `scripts/test` (pytest, `tests/` and `bootstrap/tests/`). Both run without SonarQube.
- Every script in `scripts/` and `.github/scripts/` sources `scripts/functions.sh` first; one that only the workflow uses is in
  `.github/scripts/`. The `Dockerfile`
  holds the tools of CI only, in the versions of `mise.toml`; CI has no mise.
  `.github/workflows/ci.yml` is an example with a dummy secrets step: its plan cannot pass on GitHub as it is.
- Terraform style: the HashiCorp style guide (`tests/test_tf_style.py`); resource addresses come from `for_each`
  keys, `enabled` for an optional single resource. A comment says why, in one line, where the code cannot:
  a provider quirk, a lifecycle choice.
- A project, its associations, an application, a portfolio and a quality profile are forgotten, never destroyed
  (`destroy = false`): keep that on every resource of `modules/project`, `modules/application` and `modules/portfolio` but webhooks, links and permissions, and on the
  profile itself in `modules/quality_profiles` ([What leaving the data means](README.md#what-leaving-the-data-means)).
- Quality profile rules are applied by inheritance depth, parent first, and a profile's rules are applied again
  when an ancestor's rules change (`modules/quality_profiles/rules.tf`). SonarQube copies a parent's rule change
  to its children and the provider reads no activated rule back, so prove a change there on the testbed: export, apply,
  export, compare ([Rules by inheritance depth](DESIGN.md#rules-by-inheritance-depth)).
- Python: every function typed (`mypy`), short modules with one job, the tests of `bootstrap/src/sonar_iac_bootstrap/x.py`
  in `bootstrap/tests/test_x.py` (pytest, fake data only).
- Every behaviour change gets a check: a pytest case, or a validation with its `tofu test` run.
- Never break (properties of the code, not agent limits):
  - `platform/`, `teams/*.tf` and `teams/*/data/` have no `resource`, `data`, `provider` or backend block; `modules/` has no values
    but the tiers of `modules/project/access.tf`, no provider configuration or backend; a root module has no resource of its own. `teams/<team>/<project>/` may have
    values and resources of its project, but no provider configuration or backend, and never reads `platform/`.
  - `sonar-iac-bootstrap` sends GET requests only (enforced), never runs OpenTofu, and writes only the files of
    [its reference](bootstrap/README.md#files-it-writes); `bootstrap/testbed.sh` writes to the testbed. Nothing else depends on
    `bootstrap/`: it is deletable as one folder.
  - A project file's attributes are the type in `teams/_schema/variables.tf`; the same attribute is a
    variable of `modules/project`.
- `./export` writes a clean copy for use outside `~/ws` ([Export a clean copy](README.md#export-a-clean-copy)). A new
  file, or a sentence about the bootstrap, the tests or this workspace, needs its `export-ignore` or `dev-only` mark.
- Secrets: reading and using the testbed's credentials is fine; never commit a value (`.mise.local.toml`, `.env*`,
  `*.tfstate*`, `*.tfplan`, `*_override.tf` stay git-ignored). Tests use fake data only.
  A committed value: stop, say what and where, recommend rotation.
- Writing (code, docs, replies): brief, precise, correct terminology. Correct mistakes when you find them, including the user's.
- Agents own the code in this repository and are free to change any of it (refactor, rename, move, delete) without asking, within the rules here.
- Propose better approaches, even if they depart from what was agreed. Explain the trade-off and wait for explicit approval before acting.
- Ask only what the user must decide, with selectable options, the recommended one first.
- Commits: every change ends committed (`git status` clean), on the current branch, in small logical commits with
  imperative, specific messages and the item's ID (`SQ-n`, or `WS-n` for an item of `~/ws/docs/BACKLOG.md`).
  - Before each commit, both checks pass. A change that makes a doc sentence wrong fixes it in the same commit.
  - Delete a finished item in the same commit. A commit that only files items is `Backlog: file SQ-n …`.
  - A pre-existing change you did not make is committed separately or surfaced. Agents may `git push` `main` and `experiment` to `origin`; never force-push. Never run `gh`: the user does every other GitHub operation.
- End of a task: what changed (commits), what was checked, what was not and its risk, what waits on the user.

More detail, read as needed:
- [DESIGN.md](DESIGN.md): why each part is as it is, how to change the code, the provider behaviour that the code relies on.
  A change that makes a reason there wrong fixes it in the same commit
- [README.md](README.md): how-to guides for projects, teams and platform data; layout, project file, limits
- [environments/README.md](environments/README.md): plan and apply, initialise prod, propagate projects, refresh test
- [bootstrap/README.md](bootstrap/README.md): the bootstrap commands and guides, the testbed
- Docs live next to the code; content has one home, and `tests/test_layout.py` checks every relative link and anchor
- [docs/BACKLOG.md](docs/BACKLOG.md): open work. Check it first, file what you find
- [docs/DECISIONS.md](docs/DECISIONS.md): what the owner and agents decided, and what was tried; add yours when working
  autonomously
