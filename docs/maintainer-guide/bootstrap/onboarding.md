# Onboard step by step

Take over the platform first and then teams or projects, adopt a second instance, onboard through `test` into prod,
bootstrap from `test` first, or start again.

## Onboard step by step

The tutorial takes over every project at once. To take over the platform first and then a team or a project at
a time, name what each run adds in `ONBOARD`:

1. The platform data, every gate and every profile, no project:

   ```bash
   ONBOARD=none mise run bootstrap -- generate
   ```

2. Plan, apply and delete `imports.tf` as in the tutorial ([5. Plan](tutorial.md#5-plan), [6. Apply](tutorial.md#6-apply)), and commit.
3. Each later run adds team folders and project keys, separated by spaces or commas; `config.md` lists what is
   not onboarded yet, per folder, under "Not onboarded yet":

   ```bash
   ONBOARD="s42 s7 _unowned acme:billing" mise run bootstrap -- generate
   ```

   Then plan, apply, delete `imports.tf` and commit again. Fetch first if SonarQube changed.

What a run without `FORCE=1` does:

- It keeps every file that exists, and writes only what is missing: the projects it adds, their folders, and any
  gate or profile that is new in SonarQube. `environments/base.tfvars.json` gets only the permission sets the
  new projects use.
- `imports.tf` holds the imports of every object onboarded so far, earlier runs included (`written.json` and
  `model.json` add up; `FORCE=1` or `reset` starts over).
- A project added to a team folder that exists keeps all its own values: its file uses no `local.team`, so the
  plan changes nothing in SonarQube. A team's `_team.tf` is written only with the folder.
- An application or portfolio waits until all its projects are onboarded: "Views waiting for projects" in
  `config.md`.
- Without `ONBOARD`, a run adds every project not onboarded yet.
- A run counts as onboarded once `data/` has an object file (the starter `base.tfvars.json` is example data).
  After an `ONBOARD=none` run on an instance with no gate and no profile, the next run writes the platform and its
  imports again; OpenTofu skips the imports of what is in the state.

`FORCE=1` rewrites everything onboarded, and what `ONBOARD` adds (without `ONBOARD`: every project), from the
fetch: hand edits are lost, a team's shared values are factored into its `_team.tf` again, and a project keeps
the folder it has on disk. `imports.tf` then holds the imports of everything; OpenTofu skips the ones it already
manages, so the plan shows only real changes.

## Bootstrap another environment

`data/` is generated once, from the source environment's instance (`source_environment` of the
[settings](../../reference/bootstrap.md#settings), `prod` by default). Any other environment shares it, so its
bootstrap only adopts what the data files describe and its own instance already has:

```bash
mise run bootstrap -- all test       # or the steps: fetch test, generate test
```

| Step | For the source (`prod`) | For another environment |
|---|---|---|
| `fetch` | SonarQube and GitHub to `.bootstrap/<source>/raw/`. | SonarQube to `.bootstrap/<env>/raw/`, with `SONAR_HOST_<ENV>` / `SONAR_TOKEN_<ENV>` (else the plain variables). No GitHub. |
| `transform` | Matches projects to repositories. | Nothing: the match places projects in `data/`. |
| `generate` | `data/`, the platform data, the issue form, `environments/<source>/imports.tf` and `unmanaged.auto.tfvars.json`, the cleanup CSVs. | `environments/<env>/imports.tf`, `unmanaged.auto.tfvars.json` and `.bootstrap/<env>/reports/imports.csv`. No data file; with `INTO`, its own team folders. |

The addresses come from the model of the source's last `generate` (`.bootstrap/<source>/derived/model.json`): only
the objects whose file is in `data/`,
the lookups from the environment's own raw data, and the platform data is the base with the environment's
`terraform.auto.tfvars.json` over it. So bootstrap the source first, and the other environment before you edit the data
by hand. In `imports.csv`, `new` is what the data describes and that instance lacks: the apply creates it. What
only that instance has is not adopted; `mise run cleanup:candidates -- --usage <file from bin/sonar-usage <env>>`
lists its projects without a file.

Then plan and apply that environment (`mise run tofu:plan -- <env>`), and delete its `imports.tf`.

## Onboard through test, then prod

Test holds every project as code from the start; prod keeps the projects not onboarded yet in the
catch-all (`modules/unmanaged`) and takes them over a team at a time. Interfaces: `docs/work/SQ-156/contract.md`
(until SQ-156 closes).

1. Set the rules every catch-all project in prod gets, in `environments/prod/terraform.auto.tfvars.json`:

   ```json
   "unmanaged_rules": {
     "link": { "name": "Onboarding guide", "url": "https://<your guide>" },
     "group_permissions": { "sonar-users": ["user", "codeviewer"] },
     "quality_gate": "Sonar way"
   }
   ```

   The UI keeps editing everything else (`ignore_changes = all`). At promotion, what the team's definition does
   not set resets.
2. Bootstrap prod with the platform only: every project goes into `environments/prod/unmanaged.auto.tfvars.json`.

   ```bash
   ONBOARD=none mise run bootstrap -- generate
   mise run tofu:plan -- prod      # imports the platform and every project into module.unmanaged
   ```

   Apply, delete `imports.tf` and commit. `mise run tofu:drift -- prod` shows what the UI changed since.
3. Onboard test from its own fetch into its own team folders `environments/test/projects/<team>/`:

   ```bash
   INTO=test mise run bootstrap -- all          # fetch test, generate --into test
   mise run tofu:plan -- test
   ```

   Gates and profiles come from `data/`. A project whose team is in `data/projects` or whose gate or profile
   `data/` lacks is listed in `.bootstrap/test/reports/config.md` under "Not written". Apply, delete `imports.tf`,
   commit. Edit the team folders until they are the standard.
4. Promote a team to prod:

   ```bash
   mise run project:promote -- test s42
   mise run tofu:plan -- test      # no change: the same objects, now from data/projects
   mise run tofu:plan -- prod      # moves from module.unmanaged, 0 to destroy; unset rules reset
   ```

   `promote` moves the folder to `data/projects/s42`, drops its keys from every `unmanaged.auto.tfvars.json` and
   writes the `moved` blocks into `moved_projects.tf` of each root whose map held them. Apply test, then prod, and
   commit.

A key in a catch-all map cannot be created by an issue or be a rename target; a team cannot be both in
`data/projects` and in an environment's own folders (`mise run folders -- --check`).

## Bootstrap from test first

The default bootstraps prod first ([Onboard through test, then prod](#onboard-through-test-then-prod)). To try the
platform on `test` before prod, make test the source in `bootstrap/bootstrap.yaml`:

```yaml
source_environment: test
```

1. Bootstrap test: its fetch reads GitHub too, and `generate` writes `data/` (the platform data, gates, profiles),
   test's own host and URLs into `environments/test/terraform.auto.tfvars.json`, and test's projects into its own
   team folders `environments/test/projects/<team>/`, never `data/projects`. `ONBOARD` limits which projects a run
   adds.

   ```bash
   mise run bootstrap -- all test
   mise run tofu:plan -- test       # imports the platform and test's projects
   ```

   Apply, delete `imports.tf` and commit. A view (application, portfolio) waits until its projects are all in
   `data/projects`: `.bootstrap/test/reports/config.md` lists it. Operate test until its folders are the standard.
2. Onboard prod: set its `unmanaged_rules` in `environments/prod/terraform.auto.tfvars.json` (step 1 of
   [Onboard through test, then prod](#onboard-through-test-then-prod)), then:

   ```bash
   mise run bootstrap -- all prod    # imports.tf for the shared objects, every prod project into the catch-all
   mise run tofu:plan -- prod
   ```

   `generate` also writes prod's own `sonar_host`, `sonar.core.serverBaseURL` and `sonar.lf.logoUrl`, from prod's
   fetch, into that file and keeps its other keys. Without test's bootstrap it stops and says to bootstrap test first. Test and prod run copies of one database,
   so there is no difference report: the first prod plan shows any drift; review it, apply, delete `imports.tf`.
   A project only on prod stays in prod's catch-all.
3. Promote team by team: `mise run project:promote -- test <team>`, as in step 4 of
   [Onboard through test, then prod](#onboard-through-test-then-prod).

## Start again: reset an environment

During the bootstrap phase, to get back to a clean start:

```bash
mise run bootstrap:reset -- --dry-run     # what would be deleted, for prod
mise run bootstrap:reset                  # prod
mise run bootstrap:reset -- test          # another environment
```

| Environment | Deleted |
|---|---|
| Every one | `environments/<env>/imports.tf`, `environments/<env>/unmanaged.auto.tfvars.json`, every team folder of `environments/<env>/projects`, `.bootstrap/<env>/`, `.reports/<env>/`. `environments/<env>/terraform.auto.tfvars.json` is put back as it was before the bootstrap wrote its host (the source, or prod after test). |
| The source (`prod` by default) also | Every team folder of `data/projects` and every object file of the other data folders. The generated files are written again for the empty data (the folders' files, each `teams.tf`, the issue form), and `environments/base.tfvars.json` and the source's `terraform.auto.tfvars.json` are put back as they were before the first `generate` (`generate` keeps those copies in `.bootstrap/<source>/starter/`; without the copy the file is kept and the command says so). |

It prints each thing it deleted or restored. It deletes local files only: never a state, never anything in
SonarQube. Hand-written data files go too, so commit or copy what you want to keep. It leaves `main.tf`,
`outputs.tf` and the `moved*.tf` files of the root: delete `moved_projects.tf` yourself if its blocks name folders
that are gone.

It refuses when the environment's state holds resources, because their data files would be gone and the next plan
would destroy them: `bin/tofu-state <env>` reads the count (the backend's token must be set). `--force` skips the
check. Reset the other environment as well when you reset the source: its `imports.tf` was written for the old data.
