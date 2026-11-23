# AGENTS.md

`sonarqube-iac-example`: OpenTofu manages a SonarQube instance from YAML data files (the source of truth, edited by
hand or via issue → PR). User docs: [README.md](README.md).

**Test repository**: no production instance or data. Agents may run anything here against a disposable test
instance: `tofu plan` / `apply` / `import` / `state`.

- OpenTofu, Python 3.14 via mise + uv (`mise.toml`, `pyproject.toml`). Add no dependency for a few lines.
- Checks: `mise run check` (schemas, generated files up to date, ruff, mypy, `tofu fmt`, `tofu validate`, `tofu test`) and
  `mise run tools:test` (every `test_*.py`). Both run without SonarQube or GitHub.
- Python: every function typed (`mypy`, in `check`), short modules with one job, the tests in `test_<module>.py`.
- Every behaviour change gets a check: a case in the touched module's `test_*.py`, or a schema / validate rule.
- Never break (properties of the code, not agent limits):
  - No tool runs OpenTofu or talks to SonarQube. Local files only.
  - Generated files (`schemas/`, the issue form) change only through `mise run schemas`.
- Secrets: reading and using a test instance's credentials is fine; never commit a value (`.mise.local.toml`, `.env*`,
  `*.tfstate*`, `*.tfplan`, `plan.json` stay git-ignored). Tests use fake data only.
  A committed value: stop, say what and where, recommend rotation.
- Writing (code, docs, replies): brief, precise, correct terminology. Correct mistakes when you find them, including the user's.
- Agents own the code in this repository and are free to change any of it (refactor, rename, move, delete) without asking, within the rules here.
- Propose better approaches, even if they depart from what was agreed. Explain the trade-off and wait for explicit approval before acting.
- Ask only what the user must decide, with selectable options, the recommended one first.
- Commits: every change ends committed (`git status` clean), on the current branch, in small logical commits with
  imperative, specific messages and `SQ-n` when working a backlog item.
  - Before each commit, both checks pass. A change that makes a doc sentence wrong fixes it in the same commit.
  - Delete a finished item in the same commit. A commit that only files items is `Backlog: file SQ-n …`.
  - A pre-existing change you did not make is committed separately or surfaced. Agents may `git push` `main` and `experiment` to `origin`; never force-push. Never run `gh`: the user does every other GitHub operation.
- End of a task: what changed (commits), what was checked, what was not and its risk, what waits on the user.

More detail, read as needed:
- [README.md](README.md): layout, project file format, precedence, day-to-day operations
- [tools/README.md](tools/README.md): day-to-day tools (schemas, issue form, rename, plan CSV)
- [docs/BACKLOG.md](docs/BACKLOG.md): open work. Check it first, file what you find
- [docs/DECISIONS.md](docs/DECISIONS.md): decisions agents made without asking; add yours when working autonomously
