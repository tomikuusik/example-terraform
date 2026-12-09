# sonar-iac: the day-to-day tools

Day-to-day helpers for the data files (`.tf`, one `module` block per object). A tool that edits a project file
rewrites the whole block through the writer in `tools/src/sonar_iac/hcl.py`, so its comments are lost and issue text is only ever an
escaped string; a tool that adds, moves or deletes a file then rewrites the folders' generated files (`sonar-iac folders`).

 Each tool reads and writes local files only: none calls SonarQube or
runs OpenTofu. The code is the package `tools/src/sonar_iac`. It stays when [`bootstrap/`](../bootstrap/README.md) is deleted: nothing in it imports
`sonar_iac_bootstrap`, and ruff enforces that.

Run a tool through its mise task, or as a command of `sonar-iac` from the repository root:

```bash
uv run sonar-iac --help             # every command
uv run sonar-iac <command> --help
```

Each command is a module `tools/src/sonar_iac/<name>.py` with a `COMMAND` that `cli.py` lists, and its tests in
`tools/tests/test_<name>.py`.

### Configuration

Only what no other file hard-codes is a key of [`sonar-iac.toml`](../sonar-iac.toml) (it shows each with its
default; `tools/src/sonar_iac/config.py` is the typed definition). Every key is optional; paths are relative to the root.
The repository's layout (`data/`, `modules/`, `environments/`, `prod`, `example`, `.reports/`, `.bootstrap/`, the
issue form, `ISSUE_JSON` / `ISSUE_BODY`) is fixed: bash, HCL, the workflows and pre-commit use the same paths, so a key
for it would make Python disagree with them. The file refuses such a key.

| Key | Default | What it is |
|---|---|---|
| `stale_after_days` | `180` | `cleanup:candidates`: a project without an analysis for longer is stale. |
| `bootstrap_settings` | `bootstrap/bootstrap.yaml` | The bootstrap's settings ([Bootstrap](../bootstrap/README.md#settings)). |

Precedence, highest first:

1. A command's own flag (`--out`, `--issue-form`, `--stale-after-days` …).
2. The environment variable `SONAR_IAC_<KEY>`, such as `SONAR_IAC_STALE_AFTER_DAYS`; a list splits on commas and spaces.
3. The file: `<root>/sonar-iac.toml`, or `--config FILE` / `SONAR_IAC_CONFIG`.
4. The default.

The root is the current directory, or `--root DIR` / `SONAR_IAC_ROOT`; `--root` and `--config` go before the
command (`sonar-iac --root ../other folders`). A key the tools don't know, or a value of the wrong type, stops the
command and names the key and the file. The `bin/` scripts and the OpenTofu roots don't read the file: change a path
there too.

## How-to guides

### Rename a project key

```bash
mise run project:rename -- OLD_KEY NEW_KEY
```

Then plan and apply in each environment. The plan shows a move of the project, not a replace. For what the
tool changes, see [`project:rename`](#projectrename).

### Move or delete many projects at once

1. Write a decisions CSV with the columns `key`, `action`, `team` and, optionally, `sof_code`. `action` is
   `move`, `delete` or empty (`keep`).
2. Apply the decisions to the files:

   ```bash
   mise run project:cleanup -- decisions.csv
   ```

3. Plan and apply each environment: a deleted project is forgotten (its `removed` block), not destroyed. Delete
   the projects listed in `.reports/delete_in_sonarqube.csv` in SonarQube if you want them gone.

Move or delete gates and profiles by hand. For the rules, see [`project:cleanup`](#projectcleanup).

### Find unused gates, profiles and projects

1. Optional: to include projects, export the project list as a JSON list of
   `{key, name?, lastAnalysisDate?, ncloc?}`: `mise exec -- tools/bin/sonar-usage > usage.json`
   (GET requests only). It joins `api/projects/search` with `api/measures/search` `ncloc`. The token needs
   *Administer System*: a *Browse*-only token lists only what it can browse.
2. Run the tool:

   ```bash
   mise run cleanup:candidates                    # gates and profiles only
   mise run cleanup:candidates -- --usage FILE    # also projects
   ```

3. Review `.reports/candidates.json`, then delete what you agree with by hand.

### Review a plan as a spreadsheet

```bash
mise run tofu:plan -- prod
mise run plan:csv
```

Open `.reports/prod/plan.csv` and filter the `change` column. For another environment, run
`mise run tofu:plan -- <env>` and `mise run plan:csv -- <env>`. For the columns, see [`plan:csv`](#plancsv).

## Reference

| Command (`sonar-iac …`) or module | Task | Reads | Writes |
|---|---|---|---|
| `folders` | `mise run folders` (`--check` in `bin/check`) | The object files of each data folder and of `environments/<env>/projects/<team>`, `applications/`, `portfolios/` | Each folder's `variables.tf`, `outputs.tf`, `terraform.tf`; `teams.tf` of `environments/prod` and of every environment that has one, such as `test` (one `module "team_<folder>"` per `data/projects` folder and per folder of the root's own `projects/`, a team in both fails; `module "own_applications"` and `"own_portfolios"` for the root's own view folders). A key a root holds in its `unmanaged.auto.tfvars.json` and defines in a team folder it runs leaves the map, and its moves out of the catch-all are appended to the root's `moved_unmanaged.tf` (see [`project:promote`](#projectpromote) for what moves); a move from a key that is in the map again is dropped |
| `issue-form` | `mise run issue-form` (`--check` in `bin/check`) | `permission_sets`, `project_key_pattern` in the platform data (`environments/base.tfvars.json` + `environments/prod`), the module names in `data/` (gates, profiles by language, teams) | `.github/ISSUE_TEMPLATE/sonarqube-project.yml`; `--check` also fails on a file under `data/` OpenTofu doesn't read |
| `issue` | `tools/bin/issue-request` (`issue-to-pr.yml`) | The issue's body (`$ISSUE_BODY`) read with the committed form, or its answers as JSON (`$ISSUE_JSON`) | See [`issue`](#issue). With `--pull-request DIR`, the pull request's `title` and `body.md`. |
| `rename` | `mise run project:rename -- OLD NEW` | The project file, `data/applications/`, `data/portfolios/`, each environment's `project_key_pattern` | The renamed file and module, the views listing the key, a `moved` block in the team folder's `moved.tf` |
| `promote` | `mise run project:promote -- ENV TEAM`, `-- ENV --view KEY` | `environments/ENV/projects/TEAM`, every `environments/*/unmanaged.auto.tfvars.json`, each root's `unmanaged_rules` and platform data | See [`project:promote`](#projectpromote). |
| `cleanup` | `mise run project:cleanup -- FILE` | A decisions CSV, `data/projects/`, views | Moved or deleted project files, `moved` blocks in `environments/<env>/moved_projects.tf`, a `removed` block per deleted project in its team folder's `moved.tf`, the views listing deleted keys, `.reports/delete_in_sonarqube.csv` (`key`, `name`) |
| `candidates` | `mise run cleanup:candidates` | `data/`, `environments/*/projects/`, optional `--usage` JSON | `.reports/candidates.json` |
| `cleanup-issues` | `tools/bin/cleanup-scan` (`cleanup-scan.yml`) | `.reports/candidates.json`, the open `cleanup-candidate` issues | The issue changes: see [`cleanup-issues`](#cleanup-issues). |
| `approve-cleanup` | `tools/bin/cleanup-request` (`cleanup-to-pr.yml`) | The issue body (`$ISSUE_BODY`), `data/`, `environments/` | See [`approve-cleanup`](#approve-cleanup). |
| `plan-csv` | `mise run plan:csv [-- ENV]` | Your `environments/<env>/plan.json` (default `prod`) | `.reports/<env>/plan.csv` |
| `common.py` | — | — | `Json`, YAML in, report history |
| `repository.py` | — | — | The objects every tool works through: `Repository` (the configured paths, the environments and their platform data, the environments' `moved` blocks), `ProjectStore` (find, read, write, new, move, delete a project file) and `TeamFolder` (`_team.tf`, the folder's files and names) |
| `issue_actions.py` | — | — | The issue form's actions, one handler class each, in a registry: the form lists them and `issue` runs them |
| `projects.py` | — | — | A project file as a value: read and write its block, edit its maps, lists and tags over its team's values (`local.team`), the text of `_team.tf`, of applications and portfolios that list a project, of `moved` blocks |
| `platform.py` | — | — | Read an environment's platform data: `environments/base.tfvars.json` with its `terraform.auto.tfvars.json` over it, merged as `base.tf` does. List the environments CI applies (every root but `example`). |
| `hcl.py` | — | — | Read HCL (python-hcl2): literal values with template escapes undone; for editing, references kept as `Ref` and `merge` / `concat` with `local.team` as `Team`. Write strings, values and blocks in `tofu fmt` form. |

Every report in `.reports/` also gets a copy in `.reports/history/`.

To run every test of the tools, `bin/` and the bootstrap (no SonarQube or GitHub needed):

```bash
mise run tools:test
```

### `issue`

Runs in `issue-to-pr.yml` (`tools/bin/issue-request`) when a maintainer adds the `approved-request` label to an issue from
the form. It reads the issue's body as GitHub sends it (`### <label>`, then the answer) with the committed form, so
no parser action is needed; to try a request on a machine, give the answers as JSON:

```bash
ISSUE_JSON='{"action":"create","team":"s4711","key":"my-org:my-repo","name":"My Repo"}' uv run sonar-iac issue
```

| Action | Effect |
|---|---|
| create | Refuses a key in an environment's `unmanaged.auto.tfvars.json`: it exists in SonarQube; onboard it with the bootstrap and [`project:promote`](#projectpromote). Writes `data/projects/<team>/<KEY>.tf` (`:` becomes `_`), one `module` block. Each field the team's `_team.tf` sets is `local.team.<field>`; the form's values go over it (`merge` / `concat`). A `moved` block in the folder's `moved.tf` leaving the new module's name is dropped (an old key created again). |
| update | Fields set in the form replace the file's; `group_roles` and profiles merge; tags replace the project's own tags (`sof-` / `service-` tags stay unless their field is set; the Tags field refuses those prefixes); the rest stays. Comments in the file are dropped; the pull request says so. |
| rename | As [`project:rename`](#projectrename). |
| move | To `new_team`, as a `project:cleanup` `move` row, but the old team's `service-` tag is dropped and the new team's set; the pull request names any environment that calls only the old team folder (its plan would delete the project). |
| delete | Deletes the file and the key in applications and portfolios, and appends `removed { from = module.<module>  lifecycle { destroy = false } }` to the team folder's `moved.tf`: each environment's plan forgets the project (it stays in SonarQube). A later project in the folder never takes that module name. |
| team | Writes `data/projects/<team_name>/_team.tf`: the form's gate, profiles, tags, `sof_code` / `service_id` and group permissions as `local.team`, which every project created there uses; a folder `s<N>` also gets the tag `service-<N>`. The folder must not exist. |

Each action is one handler class in `tools/src/sonar_iac/issue_actions.py`, registered with `@action`; the form's
*Action* dropdown lists the registered names. To add one, write the class (`name`, and `run` for any request or
`handle` of `ProjectAction` for one about a project of a team), give it a test in `tools/tests/test_issue_actions.py`,
and run `mise run issue-form`.

The tool checks the key against `prod`'s `project_key_pattern`, the team against the folders (not `_<name>`; a new
team name: lower-case letters, digits and `_`, not `applications`, `portfolios`, `quality_gates` or `quality_profiles`;
a project key never gives a file named `terraform`, `outputs`, `variables`, `_team` or `moved`), and the
gate, profiles and permission sets against what exists, as the form offers them. A team change on `update` is refused:
use `move`.

### `project:rename`

- Changes `key` and the module name (`ident(key)`) and rewrites the file; its comments are lost.
- Renames the file (`:` becomes `_`).
- Updates `var.projects["OLD"]` in applications and portfolios.
- Appends `moved { from = module.<old> to = module.<new> }` to the team folder's `moved.tf`. Without the block
  the plan would destroy and recreate the project. The tool drops an earlier block that a rename back makes invalid,
  and chains blocks with the same target: A → B, B → C, C → B leaves A → C, C → B.

It refuses an unknown old key, an existing new key or file name, and a key outside `project_key_pattern` of
any environment CI applies (`environments/base.tfvars.json` + `environments/<env>`; not `example`), from the
command line and from the issue form.

### `project:promote`

```bash
mise run project:promote -- test s4711
```

Makes an environment's own team folder shared, after its plan and apply there:

- Moves `environments/<env>/projects/<team>` to `data/projects/<team>` and rewrites each project file's `source`
  (its comments are lost). `teams.tf` keeps `module "team_<team>"`, so the plan of `<env>` changes nothing.
- Rewrites the folders' generated files (`sonar-iac folders`): every sharing root now runs the folder, so the
  team's keys leave each such root's `unmanaged.auto.tfvars.json`, and its `moved_unmanaged.tf` moves the
  catch-all's objects into the team's module: the project; the grant of each group of that root's `unmanaged_rules.group_permissions` the definition grants
  (standard groups and `group_roles`, as `modules/project`); the gate association when `unmanaged_rules.quality_gate`
  and the definition both set a gate. The guide link and every other grant or gate is destroyed: SonarQube resets it.
  The plan there shows moves and 0 projects to destroy. The moves stay in the file once applied.

It refuses a missing folder, an existing `data/projects/<team>`, a sharing root with its own folder of that name, and
a key another team folder defines; it checks everything before writing.

```bash
mise run project:promote -- test --view shop
```

Moves the application or portfolio `shop` of `environments/test/applications/` or `portfolios/` to `data/`, keeping
its module name: the source is rewritten, a `moved` block from `module.own_<kind>` goes to the root's
`moved_projects.tf`, and a folder left without views is deleted. It refuses while a sharing root has one of the view's
projects neither in a team folder it runs nor in its catch-all map, while a portfolio names an application not in
`data/applications`, and when `data/` already has the key, the module name or the file. The plan of `test` shows the
move. Every other sharing root gets an `import` block for the view (id: its key) in its `imports_promoted.tf`, so prod,
a copy of test, adopts the view it already has; a root whose instance lacks the view fails its plan on that import:
delete the block there and the plan creates it. Delete `imports_promoted.tf` once applied.

### `project:cleanup`

- Reads the CSV as Excel writes it: a BOM, and `,` or `;` (some locales) as the delimiter.
- Checks every row first. An unknown key, action or team folder writes nothing.
- `move` moves the project to `data/projects/<team>/`: the old team's values are written into the file, the new
  team's `_team.tf` fields are composed in, and a `moved` block goes to `moved_projects.tf` of each environment whose `.tf` files call both team
  folders (a move between modules works only in the root); one that calls only the old folder is named. The
  folders' generated files are rewritten before the `moved` blocks, so `teams.tf` already calls the new folder. A folder `s<N>` sets
  the tag `service-<N>`; a `sof_code` cell sets `sof-<code>`.
- `delete` is the issue form's delete.
- Empty means `keep`.

### `cleanup:candidates`

The tool resolves every project's gate and profiles from their references (`var.gates.<module>.name`, its own or
its team's `local.team`). Gates and profiles are named by their module name. It lists:

| Kind | Rule |
|---|---|
| Gate `unused` | No project uses it. Never the `is_default` gate, which projects without a gate use. |
| Gate `duplicate` | Same conditions as another gate. `merge_into` is the default gate, else the most used, else the first slug. |
| Profile `unused` | No project uses it, it isn't a default, and it isn't any profile's `parent`. |
| Project `never_analyzed` | No analysis. The API gives no creation date, so it is listed at once. Needs `--usage`. |
| Project `stale` | Last analysis more than `stale_after_days` (180) ago. Needs `--usage`. |
| Project `empty` | 0 lines of code. Needs `--usage`. |
| Project `unmanaged` | In SonarQube, but no project file. Its gate and profiles aren't counted, so fix these first. Needs `--usage`. |

- A gate or profile with `/` in its name is never listed. The provider can't associate it, so the files
  don't show who uses it.
- The result is complete only if every SonarQube project has a file; `--usage` checks that.
- A module with `cleanup_exempt = "<reason> until <YYYY-MM-DD>"` is listed under `exempt` through that date,
  then back under `candidates` with the reason in its evidence. A malformed value stops the run (and fails
  `tofu validate`). It changes nothing in SonarQube.
- Deleting a profile file plans its destroy, which `bin/tofu-plan` refuses: delete it through `approve-cleanup`, or
  add its `removed` block by hand as that tool does.

### `cleanup-issues`

Runs in the weekly `cleanup-scan.yml` workflow, after `tools/bin/sonar-usage` and
`cleanup:candidates --usage`. It keeps one open issue labelled `cleanup-candidate` per candidate, found by a
hidden marker `<!-- cleanup:<id> -->` (for example `<!-- cleanup:gate:strict -->`):

| Case | Change |
|---|---|
| A candidate has no issue | Create one, with the evidence and how to decide. |
| The issue's title or text is out of date (new evidence) | Update it. Edits by hand are overwritten. |
| The issue's candidate is gone (deleted, used again, exempt) | Close it with the reason. |
| Two issues for one candidate | Close the newer one. |

Issues without a marker are left alone. The tool sends nothing: it writes the changes as JSON
(`.reports/cleanup_issues.json`), and `tools/bin/gh-cleanup-issues sync` runs them with `gh`. A manual run (`workflow_dispatch`) only prints them unless `dry_run` is off.

### `approve-cleanup`

Runs in `cleanup-to-pr.yml` when a maintainer adds the `approved-cleanup` label to a `cleanup-candidate`
issue. It reads the candidate from the issue's marker and changes the files; with `--pull-request DIR` it writes
the pull request's `title` and `body.md`, and `tools/bin/gh-pull-request` opens it.

| Candidate | Change | The pull request says |
|---|---|---|
| Project | As the issue form's `delete`: the file, the key in applications and portfolios, a `removed` block. | The plan to expect: 1 to forget, 0 to destroy. |
| Gate `unused` | Deletes the file. The apply deletes the gate. | — |
| Gate `duplicate` | Replaces `var.gates.<gate>.name` with `merge_into`'s in every project file and `_team.tf` (comments stay), then deletes the file. | — |
| Profile `unused` | Deletes the file and appends its `removed` block to `data/quality_profiles/moved.tf`. | The plan to expect: 1 to forget, 0 to destroy; then delete the profile in SonarQube by hand. |

A gate or profile is checked again first: one that is used again or exempt is refused, as is a project
without a file. A refusal changes nothing and comments on the issue.

### `plan:csv`

One row per resource, risky rows (`delete`, `replace`, `forget`) first. The file is UTF-8 with a BOM, so Excel opens it as
UTF-8.

| Column | Contents |
|---|---|
| `change` | `import`, `move`, `create`, `update`, `replace`, `forget` or `delete`, combined like `import, update`. `forget` means OpenTofu stops managing the object (`removed { destroy = false }`). |
| `address`, `module`, `type`, `key`, `project` | Where the resource is and what it belongs to. |
| `provider` | The provider address (`provider_name`), for example `registry.opentofu.org/jdamata/sonarqube`. Shows which resources of a takeover belong to an old provider. |
| `import_id`, `moved_from` | For imports and moves. |
| `changed` | The names of changed attributes, never their values, which may be secret. |
| `replace_because` | The attributes that force a replace. |
| `reason` | OpenTofu's `action_reason`, for example why an instance is deleted. |
