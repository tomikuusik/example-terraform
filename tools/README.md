# tools/

Day-to-day tools for the data files. They stay when [`bootstrap/`](../bootstrap/README.md) is deleted:
nothing here imports it (ruff enforces it). Each is run as a module from the repository root
(`uv run python -m tools.<name> --help`), has a `CONFIG` block with its defaults (CLI flags
override them) and a `test_<name>.py` beside it. Every function is typed (mypy, in `mise run check`).
None of them calls SonarQube or runs OpenTofu; they read and write local files only.

| Script | Task | Reads | Writes |
|---|---|---|---|
| `schemas.py` | `mise run schemas` | `platform/conventions.tf`, `platform/alm.tf`, `config/`, `projects/` | `schemas/`, `.github/ISSUE_TEMPLATE/sonarqube-project.yml` |
| `issue_to_project.py` | GitHub Actions (issue → PR) | parsed issue form (`$ISSUE_JSON`) | create / update `projects/<team>/<KEY>.yaml` (update: set fields replace, `group_roles` merge, the rest stays; comments are dropped); rename (as `rename_project.py`); delete the file and the key in applications / portfolios |
| `rename_project.py` | `mise run project:rename -- OLD NEW` | the project file, `config/applications/`, `config/portfolios/` | the renamed file, the views listing the key, a `moved` block in `modules/stack/moved.tf` |
| `cleanup.py` | `mise run project:cleanup -- FILE` | a decisions CSV (`key`, `action`, `team`, optional `sof_code`), `projects/`, views | moved / deleted project files, the views listing deleted keys, `.reports/delete_in_sonarqube.csv` (+ `history/`) |
| `candidates.py` | `mise run cleanup:candidates` | `config/`, `projects/`, `environments/*/main.tf` (`project_overrides`), `environments/*/projects/`, optional `--usage` JSON | `.reports/candidates.json` (+ `history/`): gates / profiles / projects that could be deleted or merged |
| `plan_csv.py` | `mise run plan:csv` | **your** `environments/main/plan.json` | `.reports/plan.csv` (+ `history/`), one row per resource |
| `lib/common.py` | - | - | `Json`, YAML in / out, report history |
| `lib/projects.py` | - | - | find a project file by key, edit applications / portfolios, delete a project, `moved` / `state rm` text |
| `lib/platform.py` | - | - | read a `locals` value of `platform/*.tf` (python-hcl2); an expression is refused |

```bash
mise run tools:test             # every test_*.py in tools/ and bootstrap/ (no SonarQube or GitHub needed)
```

**`project:rename`** changes the key line (comments and layout kept), renames the file
(`:` → `_`), updates `projects:` lists in applications / portfolios and appends
`moved { from = module.project_factory.module.project["OLD"] to = ...["NEW"] }` to
`modules/stack/moved.tf` (dropping an earlier block a rename back makes invalid, and chaining one with the same target:
A → B, B → C, C → B leaves A → C, C → B): the module
instance is keyed by the project key, so without it the plan would destroy and recreate the
project. It refuses an unknown old key, an existing new key or file name, and a key outside
`platform/conventions.tf` `project_key_pattern`.

**`project:cleanup`** checks every row first (unknown key, action or team folder: nothing is
written). `move` moves the file to `projects/<team>/` (a folder `s<N>` sets `service_id: N`, a
`sof_code` cell sets `sof_code`); `delete` is the issue form's delete; empty = `keep`. Delete the
listed projects in SonarQube and run each `state rm` before the apply. Gates / profiles: by hand.

**`cleanup:candidates`** resolves every project's gate and profiles as OpenTofu does (`_team.yml`, then the
project file; every environment's `project_overrides` count as uses too) and lists: a gate no project uses
(`unused`; never the `is_default` one, which projects without a gate use), a gate with the same conditions as
another (`duplicate`, `merge_into`: the default, else the most used, else the first slug), a profile no project
uses that is not a default and no profile's `parent` (`unused`). A gate / profile with `/` in its name is never listed: the
provider cannot associate it, so the files do not show who uses it. Complete only if every SonarQube project has a
file: `--usage FILE` checks that and adds projects. FILE is a JSON list of `{key, name?, lastAnalysisDate?, ncloc?}`
from `api/projects/search` (needs *Administer System*; a Browse-only token lists only what it can browse) joined
with `api/measures/search` `ncloc`. Rules: `never_analyzed` (the API gives no creation date, so at once),
`stale` (last analysis over `stale_after_days`, 180), `empty` (0 lines of code), `unmanaged` (no project file; its
gate / profile is then not counted, so fix those first). Deleting a profile needs its `tofu state rm` first (`prevent_destroy`). A file with `cleanup_exempt: "<reason> until
<YYYY-MM-DD>"` goes to `exempt` through that date, then back to `candidates` with the reason in its evidence (a
malformed value stops the run; OpenTofu ignores the field).

**`plan:csv`** columns: `change` (import, move, create, update, replace, forget, delete - combined like
`import, update`; forget = OpenTofu stops managing it, `removed { destroy = false }`), address, module, type, key, project, import ID, moved from, the **names** of
changed attributes (never values - they may be secret), what forces a replace. Risky rows
(delete, replace, forget) come first.
