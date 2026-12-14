# bootstrap/

One-time tools that fill this repository's data files from an existing SonarQube instance, plus GitHub
repository custom properties, and adopt the existing objects into OpenTofu with `import` and `moved` blocks.

The tools only read SonarQube and GitHub (GET requests only), and write local files. Nothing day to day depends on them:
the package `sonar_iac` never imports `sonar_iac_bootstrap` (ruff enforces it). When the bootstrap is done, you
[delete the folder](#decommission-the-bootstrap).

| You want to | Read |
|---|---|
| Bootstrap a repository for the first time | [Tutorial: bootstrap from an existing instance](#tutorial-bootstrap-from-an-existing-instance) |
| Take over the platform first, then team by team | [Onboard step by step](#onboard-step-by-step) |
| Adopt a second instance that runs the same data | [Bootstrap another environment](#bootstrap-another-environment) |
| Onboard on `test` first, then promote team by team to prod | [Onboard through test, then prod](#onboard-through-test-then-prod) |
| Bootstrap the platform from `test`, then onboard prod | [Bootstrap from test first](#bootstrap-from-test-first) |
| Throw the generated files away and start again | [Start again: reset an environment](#start-again-reset-an-environment) |
| Migrate another repository's state of test and prod into phase 1 | [Migrate an existing state, test first, then prod](#migrate-an-existing-state-test-first-then-prod) |
| Take over a state that older code already manages | [Take over an existing state](#take-over-an-existing-state) |
| Manage the GitHub integration and bindings | [Manage the GitHub integration and bindings](#manage-the-github-integration-and-bindings) |
| Run against the testbed, rerun a step, retire the bootstrap | [Bootstrap against the testbed](#bootstrap-against-the-testbed), [Rerun a step](#rerun-a-step), [Decommission the bootstrap](#decommission-the-bootstrap) |
| Fix an error | [Troubleshooting](#troubleshooting) |
| Look up a setting, report or rule | [Reference](#reference) |
| Understand why it works this way | [Explanation](#explanation) |

## Tutorial: bootstrap from an existing instance

In this tutorial, you read an existing instance, generate the data files, and apply a first plan that only
imports what exists. It assumes an empty state, so no older OpenTofu code manages the instance. If one
does, follow [Take over an existing state](#take-over-an-existing-state) from step 5 instead.
It bootstraps prod, the default source; to bootstrap `test` first and onboard prod after it, set
`source_environment: test` and follow [Bootstrap from test first](#bootstrap-from-test-first).

### Before you begin

- Complete steps 1 and 2 of the [root tutorial](../README.md#tutorial-run-your-first-plan): `.mise.local.toml`
  with `SONAR_HOST` and `SONAR_TOKEN`.
- The token's user needs *Browse* on every project. Projects it can't read stop `generate`, because every
  project must be imported.
- For GitHub: `gh auth login`, or `GH_TOKEN` in `.mise.local.toml`, with read access to the orgs' custom
  properties. Without GitHub, set `NO_GITHUB=1` for the `fetch` and `transform` steps; projects then get no
  `sof_code` or `service_id`.

Run every step through mise (`mise run bootstrap -- <step>`), so the variables in `.mise.local.toml` are
loaded. The scripts never read a dotenv file.

### 1. Configure the bootstrap

Edit `bootstrap/bootstrap.yaml`. Every key is optional; for the full list, see [Settings](#settings). Set at
least:

- `github.orgs`: the orgs whose repositories you read.
- `github.properties`: the names of the custom properties that hold `sof_code` and `service_id`.
- `github.match.key_patterns`, if your project keys don't follow `<org>:<repo>`, `FOO:<repo>`,
  `FOO_<repo>` or `<repo>`.
- `manage_alm`: leave it `false` for now. See
  [Manage the GitHub integration and bindings](#manage-the-github-integration-and-bindings).

### 2. Read SonarQube and GitHub

```bash
mise run bootstrap -- fetch
```

The step writes the raw API data to `.bootstrap/prod/raw/`, and nothing else. Check that
`.bootstrap/prod/raw/sonarqube/unreadable.json` is `[]` and `unreadable_bindings.json` is `{}`. If the first lists
projects, give the token's user *Browse* on them and fetch again; for the second, see
[Troubleshooting](#troubleshooting).

### 3. Match projects to repositories

```bash
mise run bootstrap -- transform
```

Open `.bootstrap/prod/reports/match.md`. It lists each project's repository (by binding or by key pattern), the
conflicts, and the projects without a match. If too few projects match, adjust
`github.match.key_patterns` and run `transform` again.

### 4. Generate the data files

```bash
mise run bootstrap -- generate
```

The step writes `data/`, the issue form, `environments/prod/terraform.auto.tfvars.json` (the platform data)
and `environments/prod/imports.tf`. It prints what the first plan must show, for example
`2262 import, 4006 idempotent, 0 new`.

Open `.bootstrap/prod/reports/config.md`. It says where each project went and why, what stays unmanaged, what to
check before the apply, and which secrets to provide. Put those secrets in `.mise.local.toml`.

To generate again after a change, add `FORCE=1`: without it, `generate` keeps every data file that exists
and writes only the rest ([Onboard step by step](#onboard-step-by-step)).

Delete the example environment: `git rm -r environments/example`. It shows every environment option against
the starter data, and its test in `bin/check` fails once `data/` holds
your instance. To add an environment later, copy `environments/prod`.

### 5. Plan

```bash
cd environments/prod
mise exec -- tofu init
mise exec -- tofu plan -out=plan.tfplan
mise exec -- tofu show -json plan.tfplan > plan.json
cd ../..
mise run plan:csv
```

Compare the plan with what `generate` printed. For `2262 import, 4006 idempotent, 0 new`, the plan must show
2262 to import, 4006 to add and **0 to destroy**. More adds mean an address didn't match: in
`.reports/prod/plan.csv`, filter `change` for `create`. The only updates must be the
[expected ones](#expected-first-plan-updates).

### 6. Apply

1. Configure a real backend in `environments/prod/backend.tf`.
2. Apply the plan:

   ```bash
   cd environments/prod
   mise exec -- tofu apply plan.tfplan
   ```

3. Delete `environments/prod/imports.tf`.
4. Commit the data files.

Next, sort out the `_cleanup`, `_conflict` and `_unowned` folders (see
[Clean up projects](../README.md#sort-out-_cleanup-_conflict-and-_unowned)), then
[decommission the bootstrap](#decommission-the-bootstrap).

## How-to guides

### Onboard step by step

The tutorial takes over every project at once. To take over the platform first and then a team or a project at
a time, name what each run adds in `ONBOARD`:

1. The platform data, every gate and every profile, no project:

   ```bash
   ONBOARD=none mise run bootstrap -- generate
   ```

2. Plan, apply and delete `imports.tf` as in the tutorial ([5. Plan](#5-plan), [6. Apply](#6-apply)), and commit.
3. Each later run adds team folders and project keys, separated by spaces or commas; `config.md` lists what is
   not onboarded yet, per folder, under "Not onboarded yet":

   ```bash
   ONBOARD="s42 s7 _unowned acme:billing" mise run bootstrap -- generate
   ```

   Then plan, apply, delete `imports.tf` and commit again. Fetch first if SonarQube changed.

What a run without `FORCE=1` does:

- It keeps every file that exists, and writes only what is missing: the projects it adds, their folders, and any
  gate or profile that is new in SonarQube. The source's `terraform.auto.tfvars.json` gets only the permission sets the
  new projects use.
- `imports.tf` holds the imports of every object onboarded so far, earlier runs included (`written.json` and
  `model.json` add up; `FORCE=1` or `reset` starts over).
- A project added to a team folder that exists keeps all its own values: its file uses no `local.team`, so the
  plan changes nothing in SonarQube. A team's `_team.tf` is written only with the folder.
- An application or portfolio waits until all its projects are onboarded: "Views waiting for projects" in
  `config.md`.
- Without `ONBOARD`, a run adds every project not onboarded yet.
- A run counts as onboarded once `data/` has an object file (the starter `terraform.auto.tfvars.json` is example data).
  After an `ONBOARD=none` run on an instance with no gate and no profile, the next run writes the platform and its
  imports again; OpenTofu skips the imports of what is in the state.

`FORCE=1` rewrites everything onboarded, and what `ONBOARD` adds (without `ONBOARD`: every project), from the
fetch: hand edits are lost, a team's shared values are factored into its `_team.tf` again, and a project keeps
the folder it has on disk. `imports.tf` then holds the imports of everything; OpenTofu skips the ones it already
manages, so the plan shows only real changes.

### Bootstrap another environment

`data/` is generated once, from the source environment's instance (`source_environment` of the
[settings](#settings), `prod` by default). Any other environment shares it, so its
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
the lookups from the environment's own raw data, and the platform data is the environment's own
`terraform.auto.tfvars.json`: copy the source's file to it first and set its `sonar_host` and URLs (`generate` does that itself only for `prod` when the source is another environment). So bootstrap the source first, and the other environment before you edit the data
by hand. In `imports.csv`, `new` is what the data describes and that instance lacks: the apply creates it. What
only that instance has is not adopted; `mise run cleanup:candidates -- --usage <file from tools/bin/sonar-usage <env>>`
lists its projects without a file.

Then plan and apply that environment (`bin/tofu-plan <env>`), and delete its `imports.tf`.

### Onboard through test, then prod

Test holds every project as code from the start; prod keeps the projects not onboarded yet in the
catch-all (`modules/unmanaged`) and takes them over a team at a time. Interfaces: `docs/work/SQ-156/contract.md`
(until SQ-156 closes).

1. Set the rules every catch-all project in prod gets, in `environments/prod/unmanaged_rules.tf` (uncomment and edit
   the presets in `locals`):

   ```hcl
   locals {
     unmanaged_rules = {
       link              = { name = "Onboarding guide", url = "https://<your guide>" }
       group_permissions = { sonar-users = ["user", "codeviewer"] }
       quality_gate      = "Sonar way"
     }
   }
   ```

   The UI keeps editing everything else (`ignore_changes = all`). At promotion, what the team's definition does
   not set resets.
2. Bootstrap prod with the platform only: every project goes into `environments/prod/unmanaged.auto.tfvars.json`.

   ```bash
   ONBOARD=none mise run bootstrap -- generate
   bin/tofu-plan prod      # imports the platform and every project into module.unmanaged
   ```

   Apply, delete `imports.tf` and commit. `bin/tofu-drift prod` shows what the UI changed since.
3. Onboard test from its own fetch into its own team folders `environments/test/projects/<team>/`:

   ```bash
   INTO=test mise run bootstrap -- all          # fetch test, generate --into test
   bin/tofu-plan test
   ```

   Gates and profiles come from `data/`. A project whose team is in `data/projects` or whose gate or profile
   `data/` lacks is listed in `.bootstrap/test/reports/config.md` under "Not written". Apply, delete `imports.tf`,
   commit. Edit the team folders until they are the standard.
4. Promote a team to prod:

   ```bash
   mise run project:promote -- test s42
   bin/tofu-plan test      # no change: the same objects, now from data/projects
   bin/tofu-plan prod      # moves from module.unmanaged, 0 to destroy; unset rules reset
   ```

   `promote` moves the folder to `data/projects/s42`; `sonar-iac folders` then drops its keys from prod's
   `unmanaged.auto.tfvars.json` and appends their `moved` blocks to `environments/prod/moved_unmanaged.tf`. Apply
   test, then prod, and commit.

A key in a catch-all map cannot be created by an issue or be a rename target; a team cannot be both in
`data/projects` and in an environment's own folders (`mise run folders -- --check`).

### Bootstrap from test first

The default bootstraps prod first ([Onboard through test, then prod](#onboard-through-test-then-prod)). To try the
platform on `test` before prod, make test the source in `bootstrap/bootstrap.yaml`:

```yaml
source_environment: test
```

1. Bootstrap test: its fetch reads GitHub too, and `generate` writes `data/` (gates, profiles),
   the platform data into `environments/test/terraform.auto.tfvars.json`, and test's projects into its own
   team folders `environments/test/projects/<team>/`, never `data/projects`. `ONBOARD` limits which projects a run
   adds.

   ```bash
   mise run bootstrap -- all test
   bin/tofu-plan test       # imports the platform and test's projects
   ```

   Apply, delete `imports.tf` and commit. A view (application, portfolio) goes to test's own
   `environments/test/applications/` or `portfolios/` once its projects are all code in test, else it waits:
   `.bootstrap/test/reports/config.md` lists it. Operate test until its folders are the standard.

   To start with every project in test's catch-all, set `environments/test/unmanaged_rules.tf` and onboard nothing first, then
   team by team:

   ```bash
   ONBOARD=none mise run bootstrap -- all test        # the platform, every project into test's catch-all
   ONBOARD="s42" mise run bootstrap -- generate test  # s42 out of the catch-all, into environments/test/projects/s42
   bin/tofu-plan test                         # moves from module.unmanaged, imports the rest, 0 to destroy
   ```

   The second `generate` drops s42's keys from `environments/test/unmanaged.auto.tfvars.json`, appends their
   `moved` blocks to `environments/test/moved_unmanaged.tf` (`sonar-iac folders`) and writes no import for what
   they move. Apply each stage before the next.
2. Onboard prod: set its rules in `environments/prod/unmanaged_rules.tf` (step 1 of
   [Onboard through test, then prod](#onboard-through-test-then-prod)), then:

   ```bash
   mise run bootstrap -- all prod    # imports.tf for the shared objects, every prod project into the catch-all
   bin/tofu-plan prod
   ```

   `generate` also writes test's platform data into `environments/prod/terraform.auto.tfvars.json`, under what that file
   already sets, with prod's own `sonar_host`, `sonar.core.serverBaseURL` and `sonar.lf.logoUrl`, from prod's
   fetch. Without test's bootstrap it stops and says to bootstrap test first. Test and prod run copies of one database,
   so there is no difference report: the first prod plan shows any drift; review it, apply, delete `imports.tf`.
   A project only on prod stays in prod's catch-all.
3. Promote team by team: `mise run project:promote -- test <team>`, as in step 4 of
   [Onboard through test, then prod](#onboard-through-test-then-prod). A view follows on its own once each of its
   projects is in `data/projects` or prod's catch-all:

   ```bash
   mise run project:promote -- test --view shop   # environments/test/applications -> data/applications, prod's import
   bin/tofu-plan test                     # a move into module.applications, no change
   bin/tofu-plan prod                     # imports the view, 0 to destroy
   ```

### Copy into an existing repository, test first

For a repository that has its own git history, its own `bin/`, `.github` and `environments/prod`, and takes this
solution as files: no history comes with them. `test` is brought up first and manages the platform; prod follows.

1. Copy the files. In this repository:

   ```bash
   bin/copy-over --from-scratch --dry-run <path to the other repository>   # lists, copies nothing
   bin/copy-over --from-scratch <path to the other repository>
   ```

   It copies every committed file that is not there yet, and commits nothing in either repository
   ([Scripts](../README.md#scripts)). It skips `environments/prod` and `.github` whole. A file that exists there is
   never overwritten: it is listed as `exists there, not copied`.
2. Merge `bin/` by hand. `bin/` is not skipped, so step 1 copied the scripts that were missing and listed the ones
   that exist. For each listed file, take this repository's version unless yours has changes of its own; then merge
   them. The tools, the checks and the workflows need this repository's scripts: `bin/tofu-functions.sh` reads the
   backend from `backend.tf`, and `bin/check` compares the roots' files.
3. Bring the existing `environments/prod` to the shape the scripts expect. The copy never touches it.

   ```bash
   cd <path to the other repository>
   cp environments/test/{variables,providers,terraform,main,outputs,unmanaged}.tf environments/prod/
   ```

   Then, in `environments/prod`: move the `backend` block into its own `backend.tf`
   (`terraform { backend "remote" { … } }`), delete `base.tf` and `checks.tf` if they exist, and keep its
   `unmanaged_rules.tf`, secrets and `terraform.auto.tfvars.json`. That file needs at least `sonar_host`; step 7
   fills in the rest. `bin/check same-root-files tf-file-layout` passes when the root is right.
4. Check your workflows in `.github`. They were not copied. Each step must call a `bin/` script that now exists,
   with the environment as its argument ([Run OpenTofu in CI](../README.md#run-opentofu-in-ci)).
5. Set up `test`: its backend in `environments/test/backend.tf`, its connection in `.mise.local.toml`
   (`SONAR_HOST_TEST`, `SONAR_TOKEN_TEST`), its GitHub Environments
   ([Set up once](../README.md#set-up-once)). Run `bin/check` and `bin/test`: both must pass before the first
   bootstrap.
6. Make test the source, in `bootstrap/bootstrap.yaml`:

   ```yaml
   source_environment: test
   ```

   Then follow step 1 of [Bootstrap from test first](#bootstrap-from-test-first): `generate` writes `data/` (gates,
   profiles), the platform data into `environments/test/terraform.auto.tfvars.json`, and test's projects into
   `environments/test/projects/<team>/`. Plan, apply, and operate test until it is right. If an older OpenTofu root
   already manages the test instance, follow
   [Migrate an existing state, test first, then prod](#migrate-an-existing-state-test-first-then-prod) instead.
7. Move to prod: steps 2 and 3 of [Bootstrap from test first](#bootstrap-from-test-first). The bootstrap of prod
   writes test's platform data into `environments/prod/terraform.auto.tfvars.json`, under what that file already sets
   and with prod's own host and URLs, and adopts the shared objects. From then on a platform change is made in both
   files: in test's first.

To take a later version of this repository, run `bin/copy-over <path>` without `--from-scratch`: it copies what
changed since the revision in the script's `copied=` line and lists every file you edited, to merge by hand. That
line must hold the revision your copy has.

### Start again: reset an environment

During the bootstrap phase, to get back to a clean start:

```bash
mise run bootstrap:reset -- --dry-run     # what would be deleted, for prod
mise run bootstrap:reset                  # prod
mise run bootstrap:reset -- test          # another environment
```

| Environment | Deleted |
|---|---|
| Every one | `environments/<env>/imports.tf`, `environments/<env>/unmanaged.auto.tfvars.json`, every team folder of `environments/<env>/projects`, `.bootstrap/<env>/`, `.reports/<env>/`. `environments/<env>/terraform.auto.tfvars.json` is put back as it was before the bootstrap wrote its host (the source, or prod after test). |
| The source (`prod` by default) also | Every team folder of `data/projects` and every object file of the other data folders. The generated files are written again for the empty data (the folders' files, each `teams.tf`, the issue form), and the source's `terraform.auto.tfvars.json` is put back as it was before the first `generate` (`generate` keeps that copy in `.bootstrap/<source>/starter/`; without the copy the file is kept and the command says so). |

It prints each thing it deleted or restored. It deletes local files only: never a state, never anything in
SonarQube. Hand-written data files go too, so commit or copy what you want to keep. It leaves `main.tf`,
`outputs.tf` and the `moved*.tf` files of the root: delete `moved_projects.tf` yourself if its blocks name folders
that are gone.

It refuses when the environment's state holds resources, because their data files would be gone and the next plan
would destroy them: `bin/tofu-state <env>` reads the count (the backend's token must be set). `--force` skips the
check. Reset the other environment as well when you reset the source: its `imports.tf` was written for the old data.

### Bootstrap against the testbed

`../sonarqube-iac-testbed` runs a throwaway SonarQube with messy fake data
(`localhost:9110`, login `admin` / `admin`). It writes fake GitHub custom properties to
`seed/out/github/<org>.json`: the body of `GET /orgs/{org}/properties/values`, with property names
`sof_code` and `service_id`. It doesn't know this repository; this branch only uses its instance, its
credentials and those files.

Don't reset or reseed the instance while someone else uses it. From this repository, on `experiment`:

1. Create a throwaway worktree, so the 2000+ generated project files, `imports.tf` and the state never reach
   a commit. Use `--detach`, because `experiment` is already checked out here:

   ```bash
   git worktree add --detach ../iac-live experiment && cd ../iac-live
   ```

2. Connect with `bootstrap/testbed.sh` (needs `curl` and `jq`; re-runnable; about 2 minutes). On the instance,
   it creates a token and, through a group `iac-bootstrap`, gives `admin` *Browse* on every private project,
   which `fetch` needs and the testbed doesn't grant. Locally, it writes `.mise.local.toml` (from the example
   if missing; other values kept), with `SETTINGS` pointing at `.bootstrap/settings.yaml`, which ignores
   that group. It also copies the fake GitHub files to `.bootstrap/prod/raw/github/`. Keep the example's fake
   `TF_VAR_secured_settings`: the testbed's one secured setting is that key.

3. Bootstrap as in the tutorial, but don't fetch GitHub, because the files are in place.
   `unreadable.json` must be `[]`:

   ```bash
   NO_GITHUB=1 mise run bootstrap -- fetch
   mise run bootstrap -- transform
   FORCE=1 mise run bootstrap -- generate
   ```

   The projects are never scanned, so every project lands in `data/projects/_cleanup/`.

4. Plan and apply as in the tutorial, and compare with what `generate` printed: `mise run plan:csv`. The plan
   takes about 7 minutes. It must show 0 to destroy, and only the expected updates.

5. Day 2, once per seed: `(cd ../sonarqube-iac-testbed && mise run seed -- --drift)`, then plan again.

When you're done, remove the worktree and its state: `cd - && git worktree remove --force ../iac-live`.

Settings that the testbed run uses live in `.bootstrap/settings.yaml`, not `bootstrap/bootstrap.yaml`.

### Check what the fetch read

The raw data is plain JSON in `.bootstrap/prod/raw/sonarqube/`. `projects.json` is a list with one object per
project. Examples:

```bash
# projects with a binding, and per DevOps platform
jq '[.[] | select(.binding != null)] | length' .bootstrap/prod/raw/sonarqube/projects.json
jq -r '[.[] | .binding.alm // "none"] | group_by(.) | map("\(.[0]): \(length)")[]' .bootstrap/prod/raw/sonarqube/projects.json

# one project's binding
jq '.[] | select(.key == "PROJECT_KEY") | .binding' .bootstrap/prod/raw/sonarqube/projects.json

# the GitHub integration keys
jq -r '.github[].key' .bootstrap/prod/raw/sonarqube/alm.json

# gates and profiles, and how many are built in (built-ins get no file)
jq '[length, (map(select(.isBuiltIn)) | length)]' .bootstrap/prod/raw/sonarqube/quality_gates.json
jq '[length, (map(select(.isBuiltIn)) | length)]' .bootstrap/prod/raw/sonarqube/quality_profiles.json
```

A GitHub binding looks like `{"key": "<integration key>", "alm": "github", "repository": "my-org/my-repo", …}`.
`binding.key` is the integration key.

### Rerun a step

`fetch` writes each SonarQube file as soon as its area is done (projects first, the slowest). If it fails,
`SKIP_EXISTING=1 mise run bootstrap -- fetch` keeps the files already there and fetches the rest (`measures.json` takes
the project keys from `projects.json`); delete a file to fetch its area again. Without it, `fetch` starts over.

Each step reads only files, so you can rerun any step on its own:

| You changed | Rerun |
|---|---|
| SonarQube or GitHub (new projects, bindings, properties), the token, `github.host`, `github.orgs` | `fetch`, `transform`, `FORCE=1 … generate` |
| `github.properties`, `github.match` | `transform`, `FORCE=1 … generate` |
| `manage_profile_rules` from `false` to `true` | `fetch` (without `--skip-existing`, or delete `quality_profiles.json`), `FORCE=1 … generate` |
| Any other setting, including `manage_alm` and `add_matched_bindings` | `FORCE=1 … generate` |

`FORCE=1` overwrites data files one by one, so hand edits to generated files are lost. Commit or back them up
first, and diff afterwards. Without `FORCE=1`, only what is not on disk yet is written. `generate` never deletes a file; files it didn't write in this run are listed under
"Stale files" in `config.md`.

### Try settings offline

To try settings without touching the repository, run every step after `fetch` on a raw snapshot in a temp
directory:

```bash
mise run bootstrap:try -- SNAPSHOT_DIR [SETTINGS_FILE]
```

`SNAPSHOT_DIR` holds `sonarqube/` and, optionally, `github/`, as `fetch` writes them. The run fails if any
project of the snapshot doesn't get exactly one file. After a refactor, compare two runs' `OUT=` folders with
`diff -r`.

### Manage the GitHub integration and bindings

With `manage_alm: false` (the default), `alm` in the source's `terraform.auto.tfvars.json` holds each GitHub integration key-only
(`managed = false`): OpenTofu never creates, changes or deletes it, and `config.md` lists it under "Not
managed". The bindings are managed anyway: every project bound to GitHub gets a `binding` in its own file
(never in `_team.tf`), imported by `imports.tf`. To manage the integration too:

1. In the settings file (`bootstrap/bootstrap.yaml`, or the file `SETTINGS` points to), set:

   ```yaml
   manage_alm: true
   ```

2. Generate again. You don't need to fetch again: `fetch` always reads the integrations and bindings.

   ```bash
   FORCE=1 mise run bootstrap -- generate
   ```

   `alm` in the source's `terraform.auto.tfvars.json` now holds each GitHub integration's key with its `url`, `app_id` and
   `client_id`.

3. Expect `generate` to exit with `CONFLICT - exist in SonarQube but cannot be imported`, naming
   `sonarqube_alm_github`. The integration exists and the provider can't import it. The data files,
   issue form and `imports.tf` are already written; only the cleanup CSVs of `generate.cleanup` are skipped.
   Any other address in that list is a real problem.

4. Set the secrets, one entry per key in `alm` in the source's `terraform.auto.tfvars.json`. The key is case-sensitive. To list the keys, run
   `jq -r '.github[].key' .bootstrap/prod/raw/sonarqube/alm.json`.

   ```toml
   TF_VAR_alm_secrets = '{"KEY": {"client_secret": "...", "private_key": "...", "webhook_secret": "..."}}'
   ```

   Without the real credentials, you can use placeholders. The apply then writes them to SonarQube, which
   breaks pull request decoration until you apply the real values. SonarQube may reject a placeholder
   `private_key` that isn't PEM; a throwaway key from `openssl genrsa 2048` (newlines as `\n`) works around
   that.

5. Resolve the conflict, depending on the state:

   - **Older code manages the integration:** move it: follow
     [Take over an existing state](#take-over-an-existing-state). The move needs the old state's
     `client_secret` and `private_key` in `TF_VAR_alm_secrets`: they are force-new, so a difference is
     reported as unmatched.

   - **Empty state:** delete the integration in SonarQube just before the apply, so the apply creates it. If
     SonarQube removes its bindings with it, the same apply recreates the ones in the data: bindings depend
     on the integration.

6. Plan. The integration shows `move, update` (step 5, first case) or a create. If it shows a replace, stop:
   a create of the existing integration fails.

Later, to switch from placeholders to the real credentials, change `TF_VAR_alm_secrets`, then plan and apply.
A change of `client_secret` or `private_key` replaces the integration (force-new in provider 0.16.30); a
change of `webhook_secret` alone updates it. If SonarQube deletes the bindings with the integration, the next
plan creates them again.

Bindings need Developer edition or higher. `fetch` finds none on Community Build, so `generate` writes none.

### Add bindings from the repository match

`transform` gives each project without a binding that cleanly matches one repository a
`suggested_binding` (listed in `match.md`). `generate` can write it as a real binding, which the next plan
creates.

1. In the settings file, set:

   ```yaml
   add_matched_bindings: true
   matched_binding_alm:        # empty: the only GitHub integration in SonarQube; else its key
   ```

2. Generate again:

   ```bash
   FORCE=1 mise run bootstrap -- generate
   ```

3. In `config.md`, check "Bindings added from the match". Projects with a conflict never get one, and an
   existing binding is never replaced.

If SonarQube has no GitHub integration, `alm` in the source's `terraform.auto.tfvars.json` stays empty and no binding is added. Add the
integration to `alm` there by hand (see
[Add the GitHub integration](../README.md#add-the-github-integration)), set `matched_binding_alm` to its key, and generate
again.

### Migrate an existing state, test first, then prod

Use this when another repository's state (OpenTofu or Terraform) manages test and prod today and must be kept, not
replaced. Phase 1 puts the platform, gates and profiles under code, and every project into the environment's catch-all
([Bootstrap from test first](#bootstrap-from-test-first)). Nothing in SonarQube is destroyed: an old resource is moved
to its new address, or forgotten (`removed { destroy = false }`) when the new code does not model it (project settings,
other links, user grants, webhooks, bindings, views).

Set `source_environment: test` in `bootstrap/bootstrap.yaml` and the rules in
`environments/test/unmanaged_rules.tf` (step 1 of
[Onboard through test, then prod](#onboard-through-test-then-prod)). Then, for test:

1. Stop the old repository's applies to test (its pipeline, its schedules). From here until step 11 only this
   repository changes test's state.
2. Back up the state, from the old repository's root and outside any repository:

   ```bash
   tofu state pull > ~/sonarqube-test-before-migration.tfstate      # or: terraform state pull
   ```

3. Generate phase 1. Keep `environments/test/imports.tf`: an import whose object an old resource moves to is skipped.

   ```bash
   ONBOARD=none mise run bootstrap -- all test
   ```

4. Point the root at the old state: replace the `backend` block in `environments/test/backend.tf` with the old
   root's (same type, bucket or workspace, key), then initialize:

   ```bash
   rm -rf environments/test/.terraform
   bin/tofu-init test
   ```

5. Check the providers. `tofu providers` lists, under "Providers required by state", the old provider's address:

   ```bash
   mise exec -- tofu -chdir=environments/test providers
   ```

   | State provider | Do |
   |---|---|
   | `registry.opentofu.org/jdamata/sonarqube` or `registry.terraform.io/jdamata/sonarqube` | Nothing: OpenTofu reads the second as the first. |
   | `jdamata/sonarqube` under another host (a mirror) | `mise exec -- tofu -chdir=environments/test state replace-provider <old address> registry.opentofu.org/jdamata/sonarqube`, then the row above. |
   | Another provider (a fork) | Add it to `required_providers` in `environments/test/terraform.tf` under its own name (e.g. `old-sonarqube = { source = "<old address>" }`) and give it the old root's settings in `environments/test/old_provider.tf` (`provider "old-sonarqube" { host = var.sonar_host }`); the plan needs it to read its resources. |

   The old version of `jdamata/sonarqube` is in the old root's `.terraform.lock.hcl`. Older than 0.16.30 is fine: the
   provider upgrades the state on read. Newer: stop and raise this repository's pin first.
6. Plan. The plan deletes every old resource, so `bin/project-guard` stops it; `environments/test/plan.json` is written
   all the same:

   ```bash
   bin/tofu-plan test
   ```

7. Write the blocks: a `moved` block for each old resource that pairs with one the new code creates or imports
   (`module.unmanaged.sonarqube_project.this["<key>"]` for a project), a `removed` block for the rest:

   ```bash
   mise run moved:generate -- --env test --forget-unmatched --dry-run
   mise run moved:generate -- --env test --forget-unmatched
   ```

   `--forget-unmatched` is the mode for phase 1: every old resource without a partner is forgotten, and so is every
   resource of another provider (a move can't cross providers; the object is imported again). Read
   `.bootstrap/test/reports/moved.md`: "Forgotten" must hold only what the new code does not model. An object the
   new code models that is forgotten, as a delete without a partner, is imported again if `imports.tf` has it, else
   created. With `manage_profile_rules: false` (set it in the same settings file), `generate` writes no profile rules, so an
   old `activate_rule` or `deactivate_rule` in the state has no partner: `--forget-unmatched` forgets it (`removed`,
   `destroy = false`) and the rule stays active in SonarQube. To manage the rules later, set `true`, `fetch`, `FORCE=1 … generate`.
8. Plan again and review: `bin/tofu-plan test`, then `mise run plan:csv -- test`.
   - 0 to destroy, and the guard passes.
   - `move` rows, `forget` rows (`.bootstrap/test/reports/moved.md`), `import` rows from `imports.tf`.
   - Creates: the catch-all's guide links, grants and gates (a gate assignment that differs is forgotten and set
     again), and the `idempotent` and `new` rows of `.bootstrap/test/reports/imports.csv`.
   - `is tainted, so it must be replaced`: the old state marks it failed. Untaint it
     (`mise exec -- tofu -chdir=environments/test untaint '<address>'`) and plan again.
   - Updates: the [expected updates](#expected-first-plan-updates) and the catch-all's rules.
9. Apply: `bin/tofu-apply test`.
10. Clean up: delete `environments/test/imports.tf`, `moved.tf` and `moved_imports.tf`; for another provider, delete
    `old_provider.tf` and its `required_providers` entry. `bin/tofu-plan test` shows no changes. Commit.
11. Remove test from the old repository (its root or workspace), so it can never apply to test again. Keep the backup
    until prod is done.

Then prod, the same way: stop the old repository's applies to prod, back up its state
(`~/sonarqube-prod-before-migration.tfstate`), set `environments/prod/unmanaged_rules.tf`, `ONBOARD=none mise run bootstrap -- all prod`
(imports of the shared objects, every prod project into prod's catch-all), and steps 4 to 11 with `prod` for `test`.
Later, teams become code and are promoted (`mise run project:promote -- test <team>`).

Checked offline (SQ-172) with OpenTofu 1.13.9 and `jdamata/sonarqube` 0.16.30 against a stub of the API, for an old
state of the same provider, naming `registry.terraform.io`, and of another provider: the plan after step 7 had 0 to destroy, and after the apply
and step 10 no changes. A state of 0.15.0 moved its projects and group without a change. Not checked on a real
instance.

### Take over an existing state

Use this when older OpenTofu code already manages the instance: an earlier bootstrap, a module restructure, or
another team's root. You plan the new code against the old state, and `moved:generate` writes `moved` blocks,
so the apply destroys nothing. For another repository's state of test and prod, with every project in the catch-all,
follow [Migrate an existing state, test first, then prod](#migrate-an-existing-state-test-first-then-prod).

Before you begin, put the old state where `environments/prod` reads it: its backend, or a copy of the state
file.

1. If the old state uses another provider (not `jdamata/sonarqube`), add a forget rule for it to
   `bootstrap/src/sonar_iac_bootstrap/generate/moved_rules.toml`. See [Forget rules](#forget-rules) for how to write `provider`.
   Resources of another provider can't move, so they are forgotten and imported again. The plan still needs that
   provider: declare and configure it as in step 5 of
   [Migrate an existing state](#migrate-an-existing-state-test-first-then-prod).

   ```toml
   [[forget]]
   provider = 'registry\.example\.com/acme/sonar'
   ```

2. Remove the import blocks, because the state already manages these objects, and plan:

   ```bash
   rm -f environments/prod/imports.tf
   cd environments/prod
   mise exec -- tofu plan -out=plan.tfplan
   mise exec -- tofu show -json plan.tfplan > plan.json
   cd ../..
   ```

3. Try the moves first, then write them:

   ```bash
   mise run moved:generate -- --dry-run
   mise run moved:generate
   ```

   The summary reads `N moved, N imported, … N forgotten by [[forget]] rules, 0 unmatched`. Details are in
   `.bootstrap/prod/reports/moved.md`. If anything is unmatched, the tool writes nothing for it and exits 1: see
   [Fix unmatched deletes](#fix-unmatched-deletes), then go back to step 2.

4. Plan again (step 2 without the `rm`). No deletes are left. Objects that the old state didn't manage, or
   that step 1 forgot, now show as creates. Write imports for exactly those:

   ```bash
   uv run sonar-iac-bootstrap generate-imports --only-creates environments/prod/plan.json
   ```

   Check `.bootstrap/prod/reports/imports.csv` for "planned create, not covered by the generator" rows. A create
   of an object that already exists fails or makes a duplicate.

5. Plan again, then `mise run plan:csv`. Check:

   - 0 to destroy.
   - `move` rows for what moved, `forget` rows for what was forgotten, `import` rows for step 4.
   - The [expected updates](#expected-first-plan-updates), and nothing unexpected.

6. Apply. Then:

   - Delete `imports.tf`, `moved_imports.tf` and the generated part of `moved.tf`.
   - If step 1 forgot another provider, remove it from `required_providers` and the mirror.
     `tofu providers` must not list it. Keep it installable until this apply: `tofu init` still needs it while
     its resources are in the state.

You can rerun steps 2 and 3 as often as you like: the tool replaces only the part between its BEGIN and END
markers. The markers name the tool's first path (`bootstrap/generate/moved.py`), so a file written before the tool
moved into the package still works.

To forget everything that doesn't pair, instead of failing, add `--forget-unmatched` to step 3. It turns every
unpaired delete into `removed { destroy = false }`, so it also forgets objects you might have wanted to move.
Prefer a `[[forget]]` rule that names the provider or type.

### Fix unmatched deletes

`moved:generate` fails with `FAILED: N unmatched deletes` when the plan wants to delete resources it can't pair
with a create. Applying would really destroy them. `.bootstrap/prod/reports/moved.md` lists each with its reason:

| Reason | Cause | Fix |
|---|---|---|
| `no rule for type X in the config` | `moved_rules.toml` has no `[types.X]` table. | If X belongs to the old provider, add a `[[forget]]` rule for that provider. If X is a `sonarqube_*` type the new code manages, add a `[types.X]` rule (see [Move rules](#move-rules)). If X should no longer be managed, add `[[forget]] type = "X"`. |
| `its partner is in another provider, and a move cannot cross providers` | The old resource has the same type name and identity as a new one, but another provider. | Add a `[[forget]]` rule for the old provider. The next plan shows the object as a create, and step 4 imports it. |
| `no matching new resource; identity=…` | The new data doesn't have that object, or has it under another key, name or language. | Fix the data and plan again. To leave the object unmanaged, add a `[[forget]]` rule. |
| `N possible targets` | Several new resources have the same identity. | Fix the duplicate in the data. |
| `force-new change in […], and not importable` | The move would replace the object, and the rule has no `import_id`. | Make the attribute equal in the data, or add an `import_id`. |
| `matches [[forget]] …, but its resource is still in the configuration` | `removed {}` can't target a resource address the code still declares, even one with an empty `for_each`. | `tofu state rm` that instance. |

To find out where X comes from, list the providers of the deletes:

```bash
jq -r '.resource_changes[] | select(.change.actions==["delete"]) | "\(.provider_name) \(.type)"' environments/prod/plan.json | sort | uniq -c
```

For the GitHub integration, a forget rule keeps it unmanaged; the built-in move rule adopts it (see
[Manage the GitHub integration and bindings](#manage-the-github-integration-and-bindings)). A key-only
entry is not a resource, so the plan deletes the integration an older state manages unless a forget rule
keeps it.

### Decommission the bootstrap

When the first apply is done and the state manages everything:

1. `git rm -r bootstrap/`: the package `sonar_iac_bootstrap`, its tests, `bootstrap.yaml` and the mise tasks.
2. Delete `environments/prod/imports.tf`, and `moved.tf` and `moved_imports.tf` once applied.
3. In `pyproject.toml`, drop the `sonar-iac-bootstrap` script, the `bootstrap/…` entries of the wheel's `packages`,
   `[tool.mypy] files` and `mypy_path` and pytest's `testpaths`, and the `bootstrap/**` ruff lines; then `uv lock`. In
   `mise.toml`, drop the `[task_config]` include: mise ignores a missing file, but the line is dead.
4. `rm -rf .bootstrap/`. It is git-ignored local data, and its values may be sensitive.
5. Run `bin/check` and `bin/test`. Both must pass.

## Reference

### Steps and scripts

The code is the package `bootstrap/src/sonar_iac_bootstrap`, run as `sonar-iac-bootstrap` from the repository root
(`uv run sonar-iac-bootstrap --help` lists the steps and their parts). A step (`fetch`, `transform`, `generate`,
`all`) runs its parts in order; a part is one module whose paths are the repository's layout (`.bootstrap/<env>/`; only `bootstrap_settings` is a key of
`sonar-iac.toml`; its own flags override them: `uv run sonar-iac-bootstrap <part> --help`) and its tests in `tests/<group>/test_<name>.py`. Parts talk to
each other only through files.

| Group | Rule |
|---|---|
| `fetch/` | Only grabs raw data from an API and writes it unchanged. No interpretation. |
| `transform/` | Raw data to derived data (`.bootstrap/<source>/derived/`), offline. |
| `generate/` | Raw and derived data to files of this repository, offline. |
| `lib/` | Shared code, no command. |

| Part or file | Reads | Writes |
|---|---|---|
| `fetch-sonarqube` | SonarQube Web API (GET only) | `.bootstrap/prod/raw/sonarqube/*.json` (`quality_profiles.json` holds each managed profile's and parent's `active_rules`, unless `manage_profile_rules` is `false`) |
| `fetch-github` | `gh api --method GET --paginate orgs/<org>/properties/values` and `orgs/<org>/repos`. A repository list the token can't read only warns. | `.bootstrap/<source>/raw/github/<org>.json`, `.bootstrap/<source>/raw/github_repos/<org>.json` |
| `transform-properties` | `.bootstrap/<source>/raw/github/` | `.bootstrap/<source>/derived/github_properties.json` (`<org>:<repo>` to `sof_code`, `service_id`) |
| `transform-match` | Raw SonarQube projects, GitHub properties | `.bootstrap/<source>/derived/project_properties.json`, `.bootstrap/<source>/reports/match.md` |
| `generate-config` | The source's raw SonarQube data, project properties, settings | `data/`, `environments/<source>/terraform.auto.tfvars.json` (the platform data, written whole, one variable each: `sonar_host` from `SONAR_HOST` (kept when the fetch has none), `permission_template_name`, `permission_sets`, `standard_groups`, `standard_tags`, `project_key_pattern`, `settings`, `multi_settings`, `field_settings`, `secured_setting_keys`, `new_code_period`, `alm`), `environments/prod/main.tf` and `outputs.tf`, and the files `sonar-iac folders` generates (each folder's `variables.tf`, `outputs.tf`, `terraform.tf`, `environments/prod/teams.tf`), `.bootstrap/<source>/derived/model.json` (what the data files were written from), `.bootstrap/<source>/reports/config.md`. With a source other than `prod` (`source_environment: test`): `data/` without projects (as `ONBOARD=none`: a view only once its projects are all in `data/projects`), then the source's projects into its own team folders, as `--into`; never `data/projects` |
| `generate-config --into <env>` | The environment's raw SonarQube data, the source's project properties, settings, the gates, profiles and projects of `data/` | `environments/<env>/projects/<team>/` (the projects `data/projects` does not define; a project whose team is in `data/projects`, or that names a gate or profile `data/` lacks, is reported, not written) and their generated files, `.bootstrap/<env>/derived/model.json` and `written.json`, `.bootstrap/<env>/reports/config.md` |
| `generate-imports` | `.bootstrap/<source>/derived/model.json`, the platform data and raw SonarQube data. For the source, what its runs wrote; for another environment, every object of that model whose file is in `data/`, and its own `.bootstrap/<env>/derived/model.json` (from `--into`). No plan. | `environments/<env>/imports.tf`, `.bootstrap/<env>/reports/imports.csv`; for `prod` when it is not the source, its own `sonar_host`, `sonar.core.serverBaseURL` and `sonar.lf.logoUrl` from its fetch into `environments/prod/terraform.auto.tfvars.json` (other keys kept) |
| `generate-unmanaged` | The environment's raw SonarQube data, `data/projects`, `environments/<env>/projects` | `environments/<env>/unmanaged.auto.tfvars.json`: the catch-all map, each fetched project no data file defines, with its `name` and `visibility`; keys sorted |
| `generate-cleanup` | The source's raw SonarQube data (including `measures.json`), project properties, GitHub repository lists, settings | `.bootstrap/<source>/reports/projects.csv`, `quality_gates.csv`, `quality_profiles.csv` |
| `moved` | Your `environments/prod/plan.json`, `generate/moved_rules.toml` | `moved` blocks in `environments/prod/moved.tf`, plus `moved_imports.tf` |
| `lib/sonar.py` | — | Read-only SonarQube API client, progress output |
| `generate/resources.py` | — | The registry of resource kinds: for each, where its instances are, whether one exists in the raw data, its import ID, and whether it can safely be created instead |
| `generate/config/` | — | The generator's parts, one module each: `placement` (the folder of a project), `onboarding` (what a run writes), `shared` (what `data/` defines, for `--into`), `projects` and `platform` (the mappers), `teams` (shared values), `permissions` (set names), `model` (the result and the report), `run` (composes them), `hcl` (renders), `write` (writes) |
| `lib/snapshot.py` | — | The raw SonarQube data and its lookups |
| `cli.py` | — | The steps `fetch`, `transform`, `generate` (including the issue form, imports and the catch-all map) and `all`, which prints the `tofu` commands, never runs them. |
| `try.sh` | A raw snapshot folder | A temp directory (`mise run bootstrap:try`) |
| `reset` | What `generate` wrote for an environment | Deletes it ([Start again](#start-again-reset-an-environment)) |
| `tasks.toml` | — | The mise tasks `bootstrap`, `bootstrap:reset`, `bootstrap:try` and `moved:generate`, included by the root `mise.toml` |

`mise run bootstrap -- all` runs `fetch`, `transform` and `generate`, then prints the plan commands.

### Settings

`bootstrap/bootstrap.yaml` (or the file in `SETTINGS`, or `bootstrap_settings` in `sonar-iac.toml`). Every key is
optional; the file shows the defaults. A key without a value (`key:`) keeps its default. A key the tools don't know,
or a value of the wrong type, stops the step with the key and the file named.

| Key | Default | Effect |
|---|---|---|
| `source_environment` | empty: `prod` | The environment whose bootstrap reads GitHub and generates `data/` and the platform data. Another environment's bootstrap only adopts them. `test`: [Bootstrap from test first](#bootstrap-from-test-first). |
| `github.host` | `github.com` | GitHub Enterprise Server: your host name. |
| `github.orgs` | `[]` | Orgs whose repository custom properties are fetched. |
| `github.properties` | `sof_code`, `service_id` | Project field to the name of the custom property that holds it. |
| `github.match.ignore_case` | `true` | Case-insensitive repository name match. |
| `github.match.key_patterns` | `<org>:<repo>`, `FOO:<repo>` / `FOO_<repo>`, `<repo>` | Regexes on the project key, tried in order. Group `repo` is the repository name; optional group `org` must equal the org. |
| `cleanup_after_days` | `180` | Projects without an analysis for this long before the fetch, or never analyzed, go to `data/projects/_cleanup/`. |
| `project_key_pattern` | `^[A-Za-z0-9_.:-]+$` | Written to `project_key_pattern` in the source's `terraform.auto.tfvars.json`. Existing keys can't change by importing, so the default is SonarQube's own key rule, which every key it created matches (an old instance may have others: then `^\S+$`). |
| `permission_set_names` | `admin`, `developer`, `reader`, `scanner` | Name for a set of permissions. Other combinations get `set-<permissions>` in `permission_sets` of the source's `terraform.auto.tfvars.json`; rename them there freely. |
| `ignore_groups` | `[Anyone]` | Groups never managed. `Anyone` can't hold permissions on a private project, and on a public one it is implicit. |
| `standard_tags` | `[]` | Tags every project must carry. |
| `factor_team_defaults` | `true` | Values shared by every project of an `s<service_id>` folder go to its `_team.tf` (`local.team`), and each project names them. |
| `min_projects_for_team_defaults` | `2` | Fewest projects a folder needs for a `_team.tf`. |
| `manage_alm` | `false` | `false` writes the GitHub integrations key-only (`managed = false`) to `alm` in the source's `terraform.auto.tfvars.json`; `true` writes each key with its `url`, `app_id`, `client_id`, to be managed. GitHub bindings are written to project files either way. |
| `manage_profile_rules` | `true` | `false` leaves the rules of quality profiles unmanaged (SQ-178): `fetch` does not ask `rules/search` or `rules/show` (faster, and no rule-data errors), and `generate` writes each profile with its name, parent, default flag and editors but no `activate` / `deactivate`, even when the raw data has `active_rules` from an earlier fetch. No rule activation or deactivation is planned or imported. To turn it on later, set `true`, run `fetch`, then `FORCE=1 … generate`. |
| `add_matched_bindings` | `false` | `true` writes each `suggested_binding` (a project without a binding that the key patterns matched to exactly one repository) as a real binding, so the next plan creates it. An existing binding is never replaced; a conflict gets none. |
| `matched_binding_alm` | empty | Integration key for those bindings. Empty: the only GitHub integration in SonarQube. |
| `follow_standard_permissions` | `false` | `true` gives projects whose standard groups differ the standard permissions on the next apply. See [Project permissions and the standard](#project-permissions-and-the-standard). |
| `skip_settings` | `sonar.core.id`, `sonar.core.startTime` | Global settings never managed: not written to `settings`, `multi_settings`, `field_settings` in the source's `terraform.auto.tfvars.json`, nor, for a `.secured` key, to `secured_setting_keys` (no `TF_VAR_secured_settings` value needed; SonarQube keeps the stored one). |

Environment variables of the steps (each also a flag: `--settings`, `--into`, `--onboard`, `--force`, `--no-github`, `--skip-existing`):

| Variable | Effect |
|---|---|
| `SETTINGS` | Settings file. Default: `bootstrap_settings` of `sonar-iac.toml`, `bootstrap/bootstrap.yaml`. |
| `INTO` | An environment other than the source: every step works on it, and `generate` writes its projects into its own team folders, `environments/<env>/projects/<team>/`, from its own fetch (`generate-config --into`). Default: unset. |
| `ONBOARD` | What `generate` adds: team folders and project keys, or `none` (the platform, gates and profiles). Default: every project. [Onboard step by step](#onboard-step-by-step). |
| `FORCE=1` | Lets `generate` overwrite existing data files. It never deletes any. |
| `SKIP_EXISTING=1` | `fetch` keeps the SonarQube files already in the snapshot directory and fetches only the rest (`fetch-sonarqube --skip-existing`). |
| `NO_GITHUB=1` | Skips the GitHub fetch and match: no `sof_code` or `service_id`. |

The parts' flags set input and output paths (default: under `bootstrap_dir` of `sonar-iac.toml`, `.bootstrap/`),
the environment (`fetch-sonarqube --env`, `generate-imports --env`, `moved --env`; default `main_environment`; the steps take it as an argument), the
move rules (`moved --rules`) and `--workers` (parallel SonarQube requests, default 8).

### Project folders

`generate` places every SonarQube project it writes in exactly one folder, first rule wins (a project already on disk keeps its folder):

| Folder | When |
|---|---|
| `data/projects/_cleanup/` | Never analyzed, or the last analysis is more than `cleanup_after_days` before the fetch. |
| `data/projects/_conflict/` | The GitHub match is ambiguous. The project is generated with the values it has. Fix the key, the repository or the pattern, then run `transform` and `generate` again. |
| `data/projects/_unowned/` | No GitHub repository for the key, or the repository has no `service_id`. |
| `data/projects/s<service_id>/` | Otherwise. Values shared by all its projects go to its `_team.tf`. |

`_cleanup/`, `_conflict/` and `_unowned/` get no shared values. To move a project out of one, use a `move` row in
`mise run project:cleanup` or the issue form's `move`: the address includes the team folder, so the move needs a
root `moved` block, which they write.

What `generate` writes for gates and profiles:

- `data/quality_gates/<slug>.tf`: every gate except built-in ones such as "Sonar way". Name, default flag,
  conditions.
- `data/quality_profiles/<language>_<slug>.tf`: every profile except built-in ones. Name, language,
  parent (a managed parent as `module.<x>.name`), default flag, editors, the rules that differ from the parent
  (`activate`, `deactivate`).

### Import classes

`generate-imports` computes every resource address from the model `generate-config` wrote the data files from
(`.bootstrap/prod/derived/model.json`), with the same module names (`module.team_<folder>.module.<key>…`) and the modules'
`for_each` keys, and looks each object up in the raw data. Run it right after `generate-config`, before any hand edit:

| Class | Meaning |
|---|---|
| import | Exists, and the provider can import it: an `import` block. |
| idempotent | Exists, can't be imported, but creating it only reapplies the same state. Examples: permissions on keys with `:`, global and secured settings (both fail to import on SonarQube 26.11), every profile rule activation and deactivation (no importer). |
| new | Not in SonarQube: a normal create, as for every project added later. |
| conflict | Exists, can't be imported, and a create would fail. `generate` exits 1. Today only the GitHub integration with `manage_alm: true`. |

It covers only the objects `generate` wrote in its last run (`.bootstrap/prod/derived/written.json`), and the platform
only if that run wrote it.

With `--only-creates PLAN_JSON`, the script keeps only what that plan creates, and lists planned creates it
doesn't know as "not covered".

Every resource kind is one entry of `KINDS` in `generate/resources.py`: its type and name in its module, the
instances an object has (the `for_each` keys), the lookup in the raw data and the import ID. To manage a new
resource, add it to its module and add its `Kind` next to the kinds of the same scope; the order of `KINDS` is the
order of `imports.tf`.

### Expected first-plan updates

Updates are expected only where the importer doesn't read a value back. They happen once:

| Update | Why |
|---|---|
| `sonarqube_project` `tags` | Tags derived from `sof_code` and `service_id` are added. The stack also sorts tags, so a project whose tags SonarQube returns in another order is rewritten once. |
| `sonarqube_project` `setting` | The importer doesn't read project settings back. |
| `sonarqube_permission_template` `description` | The module sets "Managed by OpenTofu (modules/platform)". An intended change. |
| `sonarqube_secured_setting` | Written from `TF_VAR_secured_settings`. The API never returns the value. |
| `sonarqube_alm_github` | With `manage_alm: true`, after a move, when `webhook_secret` in `TF_VAR_alm_secrets` differs from the old state: written to SonarQube. Other secrets are force-new: a difference is unmatched. |

On the testbed's first plan (2222 projects), these were the only updates: 1834 tags, 1178 `setting`, 1
description. Measured on 1000 projects: `4006 create, 26 update, 2263 import`, where the creates were exactly
the idempotent set.

### Move rules

`bootstrap/src/sonar_iac_bootstrap/generate/moved_rules.toml` has one table per resource type. `moved:generate` pairs a planned delete
with a planned create or import (a catch-all project) of the same type and provider whose identity matches, never by
address. Types without a table are never paired. To use your own file, pass `--rules`.

```toml
[types.sonarqube_project]
identity  = ["project"]
force_new = ["name"]
import_id = ["{project}?retrieve_badge_token=false"]
```

| Field | Meaning |
|---|---|
| `identity` | Attribute expressions old and new must agree on. `"a\|b\|c"` is the first non-empty one; its name counts too, so `project_key=X` never equals `template_name=X`. |
| `force_new` | Attributes the provider replaces the object on. If one differs, a `moved` would still plan a replace, so the tool writes `import` plus `removed` instead. |
| `import_id` | Import ID templates; the first whose placeholders are all non-empty wins. `{a\|b}` is the first non-empty attribute of the new values; `{old.a}` is from the old. Without it, a force-new difference is unmatched. |
| `import_id_reject` | Regex; an import ID that matches is unusable (unmatched). |
| `forget_on_change` | `true`: a force-new difference forgets the old resource and lets the new one be created, instead of an import. For the gate and profile assignments: an import reads the old gate or profile and plans a replace. |
| `resolve.<attr>` | `{ type, match, use, as }`: before matching, replace `<attr>` by attribute `use` of the `type` instance in the prior state whose `match` equals it, stored as `as`. For example, a template ID to the template name. |

The default rules are for `jdamata/sonarqube` 0.16.30; their `force_new` lists and import ID formats come from the
provider source. Copy the file for another provider. Where a rule is not what it seems:

- `sonarqube_permissions` rejects an import ID with two `:`: the importer splits on `:`, so a key such as
  `PAY:checkout` can't be expressed.
- `sonarqube_permission_template`, `sonarqube_qualityprofile` and `sonarqube_webhook` import by `{old.id}`, the
  server-side ID, which a move doesn't change. A profile rule's `key` is its profile's server-side key, for the
  same reason.
- `sonarqube_setting` and `sonarqube_secured_setting` have no `import_id`: their import fails on SonarQube 26.11.
  A setting has no force-new attribute, so a move is enough.
- An empty `project` and `branch` (`sonarqube_new_code_periods`) or `component` (`sonarqube_secured_setting`) is
  the instance-wide setting.
- The profile rule activations, deactivations and editor grants have no importer (with `manage_profile_rules: false` there are none), and `sonarqube_alm_github` is
  not importable: a force-new difference is unmatched.

### Forget rules

A `[[forget]]` rule writes `removed { lifecycle { destroy = false } }` for a delete that didn't pair. The
object stays in SonarQube, unmanaged. Rules apply only to deletes without a partner, so a resource that pairs
is always moved.

```toml
[[forget]]
provider = 'artifactory\.acme\.example/acme/sonar'   # the old provider

[[forget]]
type  = "sonarqube_webhook"
where = { name = "legacy-.*" }                         # only some of them
```

| Field | Matches |
|---|---|
| `type` | Regex on the resource type. |
| `provider` | Regex on `provider_name` in the plan JSON, the full address such as `registry.opentofu.org/jdamata/sonarqube`. |
| `where` | Regexes on the old attribute values. |

A rule needs `type`, `provider` or both. Every regex must match the whole value. A `removed` block takes the address
without instance keys (`module.proj.sonarqube_setting.this`), so it forgets every instance still at that address once
the `moved` blocks have run.
A force-new difference whose partner is imported (a catch-all project) is forgotten too: the partner's own import
block adopts the object. To write `provider`:

1. Copy the name from the plan:

   ```bash
   jq -r '.resource_changes[] | select(.change.actions==["delete"]) | .provider_name' environments/prod/plan.json | sort | uniq -c
   ```

   It is also in `.terraform.lock.hcl` and the output of `tofu providers`.

2. Escape each `.` as `\.`. In a TOML literal string (`'…'`) write `\.`; in a basic string (`"…"`) write
   `\\.`.

3. Check it with `mise run moved:generate -- --dry-run`. The forgotten count should be that provider's deletes,
   minus any that paired. If it is 0, the regex doesn't match.

The default rules forget the built-in "Sonar way" gate and profiles and assignments to them, because the
generated data doesn't manage built-ins.

### Reports

Every tool writes its report to `.bootstrap/prod/reports/`, and a copy of each run to
`.bootstrap/prod/reports/history/<UTC time>/`. The folder is git-ignored, because values may be sensitive.

| File | From | Contents |
|---|---|---|
| `match.md` | `transform-match` | GitHub to SonarQube: by binding, by key pattern, conflicts, unmatched, suggested bindings. |
| `config.md` | `generate-config` | Where each project went and why, what is left as is or not managed, permissions that differ, what to check before the apply, secrets to provide. |
| `needs_rename.csv` | `generate-config` | Gates and profiles with `/` in the name. The profile is managed; the project associations are left out, and a project that assigns such a gate or profile fails validation. |
| `projects.csv` | `generate-cleanup` | One row per project, to decide what to delete or move: folder and reason, last analysis, branches, gate, profiles, tags, views, `sof_code`, `service_id`, repository, conflict, binding, lines of code, issues, repository archived or last push, and `action` / `team` filled in with a suggestion (`keep`, `delete`, `move` + `team`, `decide`). Review it, then run `mise run project:cleanup -- .bootstrap/prod/reports/projects.csv`, which refuses `decide` rows. |
| `quality_gates.csv` | `generate-cleanup` | Default, built-in, projects, conditions, CaYC status, `same_as`, `suggested_action` (`keep`, `delete`, `merge` + `merge_into`). |
| `quality_profiles.csv` | `generate-cleanup` | Language, parent, default, built-in, projects, active and deprecated rules, rules updated, `suggested_action` (`delete` only if unused and no profile inherits from it). |
| `imports.csv` | `generate-imports` | Every resource of the first apply: `import` with ID, `idempotent`, `new`, `conflict`, and planned creates not covered. |
| `moved.md` | `moved` | Moved, imported instead of moved, forgotten (with rule and provider), unmatched (with reason). |

The plan JSON itself is never copied: it contains attribute values, including sensitive ones.

### Troubleshooting

**`fetch` fails in `active_rules` with a `KeyError` (a rule key such as `plsql:S2278`), or stops with `refusing to drop it`.**
`rules/search` listed a rule as active in a profile without its activation (a rule missing from `actives`, or an entry without `qProfile`).
The fetch now asks `rules/show?key=<rule>&actives=true` and uses the activation for that profile. If that has none either, it
stops naming the profile (name, language, key) and the rule: check the rule in the profile in SonarQube (removed or
deprecated rule, inherited activation) and rerun. Files written before the failure stay: rerun with `SKIP_EXISTING=1`
so the projects are not fetched again. A profile with more than 10,000 active rules stops the fetch too (the `rules/search` limit).
Alternative: set `manage_profile_rules: false` in `bootstrap/bootstrap.yaml`. The fetch then never asks `rules/search` or `rules/show`,
and the profiles are written without rules (the rules stay as they are in SonarQube).

**`generate` exits with `CONFLICT - exist in SonarQube but cannot be imported`.** With `manage_alm: true`
this is the GitHub integration, and expected. See step 5 of
[Manage the GitHub integration and bindings](#manage-the-github-integration-and-bindings).

**`generate` exits with `project binding(s) the token cannot read`.** `fetch` got an error other than
SonarQube's "not bound" 404 for these projects (listed with the status in
`.bootstrap/prod/raw/sonarqube/unreadable_bindings.json`). Without the binding, the data would drop it and the
apply would delete it. A 401 or 403: use a user token of an admin. A 404 "not found": the project was
deleted or renamed during the fetch. Then fetch again.

**No project file has a `binding`.** Check, in this order:

1. You ran `generate` with `FORCE=1` after the last fetch.
2. The raw data has bindings ([Check what the fetch read](#check-what-the-fetch-read)). If it has none but
   SonarQube shows some, test one project with the token the fetch used:

   ```bash
   mise exec -- bash -c 'curl -s -w "\nHTTP %{http_code}\n" -H "Authorization: Bearer $SONAR_TOKEN" "$SONAR_HOST/api/alm_settings/get_binding?project=PROJECT_KEY"'
   ```

   A 403 means the token can't read bindings: use a user token of an admin, then fetch again. A 200 with a
   binding means the raw data is stale or from another host: fetch again.

**`Project '...' not found` from `resourceSonarqubeQualityGateProjectAssociationRead`.** Two causes:

1. **The gate name contains `/`.** Provider 0.16.30 builds the ID as `<gate>/<project>` and splits it on `/`,
   so "Team A/B" with `PAY:x` reads project `B`. An import ID can't fix this, and a created association fails
   the same way on every later plan. Quality profile associations break the same way, silently: the
   association leaves the state and is planned again each time. `generate` leaves those associations out, so
   they stay as they are in SonarQube, and lists the names in `needs_rename.csv`. Rename them in SonarQube
   (UI, `api/qualitygates/rename` or `api/qualityprofiles/rename`), then run `fetch` and `generate` again. The
   associations come back.
2. **The project doesn't exist under that key**, because it was deleted or renamed after the fetch. Fetch
   again shortly before you plan. For an existing state, `tofu state rm` the project's resources or fix the
   key.

Other IDs are safe: main branches (`release/1.0`), bindings (`org/repo`) and links split only on the first
`/`, and project keys can't contain `/`.

### Limits

- **Built-in project links.** `generate` leaves links of built-in types (`homepage`, `ci`, `issue`, `scm`,
  `scm_dev`) out, because SonarQube can't delete them. A taken-over state that manages such links plans their
  delete; `moved:generate` can't forget them, because `removed {}` takes the whole `sonarqube_project_links.this`.
  Remove the planned link deletes from the state instead (the links stay in SonarQube), in a change of their own:

  ```bash
  jq -r '.resource_changes[] | select(.type=="sonarqube_project_links" and .change.actions==["delete"]) | .address' \
    environments/<env>/plan.json | xargs -d '\n' tofu -chdir=environments/<env> state rm
  ```

- **Staged onboarding.** `generate` counts the platform as onboarded once `data/` holds an object file. A
  new project whose file name another project's file on disk has (keys such as `a:b` and `a_b`) stops the run:
  use `FORCE=1`.

## Explanation

### Read-only by design

SonarQube and GitHub are only read. The SonarQube client (`lib/sonar.py`) uses `ReadOnlySession`, which refuses
every HTTP method except GET and HEAD (`tests/lib/test_sonar.py` checks it). GitHub is read with
`gh api --method GET` and no request body (`tests/fetch/test_github.py` checks the command). No script runs `tofu`;
`moved` only reads a plan JSON you produced. The only writes are local files: `.bootstrap/`,
`data/`, `terraform.auto.tfvars.json`, `imports.tf`, `moved.tf`,
`moved_imports.tf`, and, through `sonar-iac issue-form`, the issue form.

### How projects are matched to repositories

A project's repository comes from its GitHub binding in SonarQube, if it has one. That is the strongest signal;
several projects bound to one repository are a monorepo, which is fine. Otherwise `github.match.key_patterns`
apply: regexes on the key, tried in order, whose `repo` group is compared with the repository name.

A match is a conflict when one key matches a repository name in several orgs, or several keys (`FOO:pay`,
`FOO_pay`) match one repository. Conflicts are kept and flagged: `conflict` in `project_properties.json`, own
sections in `match.md`, and the `data/projects/_conflict/` folder.

### Project permissions and the standard

`generate` takes the standard groups from the default permission template (`standard_groups` in
the source's `terraform.auto.tfvars.json`). A project whose standard groups have exactly those permissions gets nothing written
for them: the stack adds them to every project, so changing `standard_groups` changes all those projects at
once.

- **The project creator.** If the template grants the project creator permissions (the "Project Creators"
  entry, for example `admin`), every project has that user with those permissions. They are recognized, not
  written per project, and stay as they are in SonarQube (`config.md` "Left as is").
- **Projects that differ** (an older template, manual changes) are listed in `config.md`. With
  `follow_standard_permissions: false`, their permissions are kept and written per project (`group_roles`,
  `exclude_standard_groups`). With `true`, they get the standard on the next apply; `config.md` "Permissions
  set to the standard" lists every change.
- **Keys with `:`** can't import permissions, because the provider's import ID splits on `:`. For them, the
  first apply only adds the missing permissions, and the second removes the extra ones. From the provider
  source, not yet tested.

### Why moves work only within one provider

A `moved` block changes a resource's address in the state. It can't change the resource type or the provider,
so `acme_sonar_project.x` can't become `sonarqube_project.x`. Nor can a `sonarqube_project` of an in-house
provider become one of `jdamata/sonarqube`: OpenTofu then asks the provider for a cross-type move, which fails
with `does not support moving resource state across resource types`. That is why `moved:generate` pairs only
deletes and creates of the same type and the same provider, and why a takeover from another provider forgets the old resources and imports
the objects again under the new one. Nothing in SonarQube changes either way.

### What the fetch and generate work around

- **Certificates.** The fetch uses the operating system's certificate store (`truststore`), so a company CA or a
  TLS-inspecting proxy works without extra settings.
- **Built-in gates** have no editors: the API answers 400, so the fetch doesn't ask.
- **Profile rules.** A rule that `rules/search` lists without its activation is read with `rules/show`; the fetch never drops one. The fetch reads the rules of every managed profile and of its parents, built-in ones too: a
  child's deactivated rules are only visible against its parent's.
- **Bindings.** A 404 that says `is not bound` means the project has no binding; any other 404 (a project gone,
  an endpoint missing) is an error.
- **Editions.** Applications and portfolios are fetched only where `components/search` knows their qualifier;
  a lower edition has none.
- **Last analysis.** `lastAnalysisDate` is only in the `projects/search` listing; without it, the project was never
  analyzed.
- **Gate conditions** are a map keyed by metric, which the gate module passes on sorted by metric: the
  provider reads them back in that order, so their order in the file plans no change.
- **Permission imports.** The importer splits its ID on `:`, so a key such as `org:repo` can't be expressed, and
  a login with upper-case letters is not found back (SonarQube 26.11: `resource missing an identifier`). Both
  are idempotent creates instead.
- **Profile rules are idempotent.** `activate_rule` updates an active rule in place, and deactivating an inactive
  rule changes nothing, so creating them against the existing profile only reapplies the same state.
- **CSV reports** are UTF-8 with a BOM, so Excel opens them as UTF-8, and a cell is cut at 32,000 characters
  (Excel's limit is 32,767).

### Why the GitHub integration needs special handling

The provider can't import `sonarqube_alm_github`, and the API never returns its secrets. An existing
integration can therefore enter the state only by a move from an older state, or by being deleted and created
again. Every create or update sends the secrets in `TF_VAR_alm_secrets`. That is why `manage_alm` defaults to
`false` (the integration is written key-only), and why `generate` reports the integration as a conflict when it is on.
