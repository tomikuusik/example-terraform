# SonarQube configuration as code

This repository manages a SonarQube instance with OpenTofu and the
[`jdamata/sonarqube`](https://registry.terraform.io/providers/jdamata/sonarqube) provider. HCL data files
describe the instance: one `module` block per project, gate, profile, application and portfolio, shared values
per team folder, and the instance-wide platform data. Objects refer to each other by reference
(`var.gates.strict.name`, `module.java_base.name`), so `tofu validate` checks every dependency.

The data files are the source of truth. You create, change, rename and delete projects by editing them, by
hand or through the GitHub issue form, which opens a pull request. The `sonar-iac` commands ([docs/TOOLS.md](docs/TOOLS.md))
read and write local files only: no tool runs OpenTofu or talks to SonarQube. The `tofu` CI workflow plans
every environment on a pull request and applies it on `main` ([Run OpenTofu in CI](#run-opentofu-in-ci)).

The data is bootstrapped once from an existing instance, plus GitHub repository custom properties, by
[`bootstrap/`](bootstrap/README.md), all at once or [step by step](bootstrap/README.md#onboard-step-by-step) (the
platform first, then teams or projects). Each apply after a bootstrap run only imports what exists. `bootstrap/` sends GET requests
only (any other HTTP method is refused), and nothing else depends on it, so you can
[delete it](bootstrap/README.md#decommission-the-bootstrap) afterwards.

Nothing is deleted by accident: moving, renaming and deleting a project write a `moved` or `removed` block, and
every plan that would destroy a project, profile, application, portfolio or the permission template is refused.
Projects not onboarded yet stay in SonarQube and editable in the UI: prod keeps them in a catch-all that enforces
only an onboarding link, group permissions and a quality gate, until their team is promoted to code
([Onboarding and promotion](#onboarding-and-promotion)).

| You want to | Read |
|---|---|
| Change your team's project, ask for a new one, move, rename or delete one | [Quick start for teams](#quick-start-for-teams) |
| Know why your project carries an onboarding link, and how it becomes code | [Onboarding and promotion](#onboarding-and-promotion) |
| Fill the repository from an existing instance | [bootstrap/README.md](bootstrap/README.md) |
| Run your first plan | [Tutorial: run your first plan](#tutorial-run-your-first-plan) |
| Add a gate, profile, team folder or the GitHub integration; rename a team folder | [Add a quality gate, quality profile or team folder](#add-a-quality-gate-quality-profile-or-team-folder), [Rename a team folder](#rename-a-team-folder), [Add the GitHub integration](#add-the-github-integration) |
| Add or change an environment | [Work with the environments](#work-with-the-environments) |
| Set up and run CI or Docker; review a plan | [Run OpenTofu in CI](#run-opentofu-in-ci), [Run OpenTofu in Docker](#run-opentofu-in-docker), [Review a plan](#review-a-plan) |
| Keep secrets | [Keep secrets encrypted in the repository](#keep-secrets-encrypted-in-the-repository) |
| Sort out `_cleanup` and friends, find what could be deleted | [Sort out `_cleanup`, `_conflict` and `_unowned`](#sort-out-_cleanup-_conflict-and-_unowned), [Find what could be deleted](#find-what-could-be-deleted) |
| Fix a plan or a bootstrap step that fails | [Fix a plan that fails after a change in the UI](#fix-a-plan-that-fails-after-a-change-in-the-ui), [bootstrap troubleshooting](bootstrap/README.md#troubleshooting) |
| Do another task | [How-to guides](#how-to-guides) |
| Look up a file, field, variable or limit | [Reference](#reference) |
| Understand how the pieces fit | [Explanation](#explanation), [diagrams](docs/DIAGRAMS.md) |
| Use a helper tool | [docs/TOOLS.md](docs/TOOLS.md) |
| Work on the root module | [environments/prod/README.md](environments/prod/README.md) |

## Tutorial: run your first plan

In this tutorial, you connect the repository to a SonarQube instance and review what OpenTofu would change.
Nothing changes in SonarQube: you stop before `bin/tofu-apply`.

If `data/projects/` and `data/` are still empty, start with the
[bootstrap tutorial](bootstrap/README.md#tutorial-bootstrap-from-an-existing-instance) instead (prod first, the
default), or [Bootstrap from test first](bootstrap/README.md#bootstrap-from-test-first) to try the platform on
`test` before prod. Either ends with this plan.

### Before you begin

- Install [mise](https://mise.jdx.dev). It installs OpenTofu, Python and uv from `mise.toml`.
- Get an admin token for the instance: *Administer System*, plus *Browse* on every project, including new
  ones. For new projects, the default permission template must grant *Browse* to a group of the token's user.

### Steps

1. Create your local settings file and allow mise to load it:

   ```bash
   cp .mise.local.toml.example .mise.local.toml
   mise trust
   ```

2. In `.mise.local.toml`, set `SONAR_HOST` and `SONAR_TOKEN`. For the other variables, see
   [Environment variables](#environment-variables).

3. Initialize the root module and create a plan:

   ```bash
   bin/tofu-plan prod
   ```

   A shell with mise activated loads `.mise.local.toml`, so OpenTofu gets the connection details and secrets
   (without one: `mise exec -- bin/tofu-plan prod`). `bin/tofu-plan`
   writes `environments/prod/plan.json` and stops if the plan deletes a project or profile.

4. Turn the plan into a spreadsheet:

   ```bash
   mise run plan:csv
   ```

5. Open `.reports/prod/plan.csv` and filter the `change` column. Risky rows (`delete`, `replace`, `forget`) come
   first.

Before your first `bin/tofu-apply prod`, replace the Artifactory placeholders of the backend in
`environments/prod/backend.tf` ([Run OpenTofu in CI](#run-opentofu-in-ci)).

## How-to guides

### Quick start for teams

Your project's SonarQube configuration is one file in this repository. To change it, open the issue form or a
pull request; you never need OpenTofu or a SonarQube token.

#### Find your project

Your project is `data/projects/<team>/<KEY>.tf`, the key with `:` replaced by `_` (`my-org:billing` is
`my-org_billing.tf`). `<team>` is your service's folder (`s<service_id>`). A project that is not there is
[not onboarded yet](#onboarding-and-promotion).

#### Change it in five minutes

1. Open a new issue in this repository and pick the form **SonarQube project**.
2. Choose the **Action** (`create`, `update`, `rename`, `move`, `delete`, or `team` for a new team folder), the
   team and the project key, and fill in only the fields you want to change. Say why.
3. A maintainer reviews the issue and adds the label `approved-request`. A workflow turns it into a pull request.
4. CI plans the pull request on every environment: `test`, then `prod`. The plan summary shows what changes.
5. When the pull request is merged, a reviewer approves the apply for each environment. Your change is live.

Prefer editing the file? Change it in a pull request; the [Project file](#project-file)
lists every field. Run `mise run folders` if you add or delete a file.

#### What to read next

- [Request a project](#add-a-project)
- [Change a project](#edit-the-project-file): fields, team values, GitHub binding
- [Move, rename or delete a project](#move-a-project-to-another-team)
- [Onboarding and promotion](#onboarding-and-promotion): projects not managed as code yet
- [Issue form actions](docs/TOOLS.md#issue): what each action writes

### Onboarding and promotion

A project is *onboarded* when it has a data file. Until then, prod holds it in a catch-all: it stays in
SonarQube, you keep editing it in the UI, and only three rules are enforced. Onboarding happens on `test` first;
*promotion* then makes the same files manage prod.

#### Is my project onboarded?

| You see | It means |
|---|---|
| `data/projects/<team>/<KEY>.tf` | Onboarded on every environment. Change it with a pull request ([Change a project](#edit-the-project-file)). |
| `environments/test/projects/<team>/<KEY>.tf` | Onboarded on `test` only, waiting for promotion. Prod still holds it in the catch-all. |
| `environments/test/applications/<key>.tf`, `portfolios/<key>.tf` | A view managed on `test` only; promoted on its own once each of its projects is in `data/projects` or prod's catch-all. |
| The key in `environments/prod/unmanaged.auto.tfvars.json`, and an onboarding link on the project in SonarQube | Not onboarded on prod: in the catch-all. |

#### What the catch-all does to your project

- OpenTofu knows the project and never deletes it. A project deleted in the UI is not created again.
- You keep changing everything else in the UI: name, tags, settings, other permissions, links, profiles.
- Three things are enforced on every catch-all project, set by the maintainers in each environment's `unmanaged_rules.tf`:
  - the onboarding link (it points to this page or the team's guide);
  - the group permissions listed there;
  - the quality gate.

#### How a team is onboarded

1. A maintainer generates your team folder on `test` from the test instance
   (`INTO=test mise run bootstrap -- all`), which writes `environments/test/projects/<team>/`.
2. Review the generated files with the maintainers and bring them up to the standard (tags, permissions, gate,
   profiles). Each change is a pull request planned and applied on `test`.
3. When `test` is right, the maintainers run `mise run project:promote -- test <team>`. It moves the folder to
   `data/projects/<team>` and takes your projects out of prod's catch-all with `moved` blocks.
4. The pull request plans no change on `test`, and on prod only moves and updates: 0 to destroy.

After the apply, prod is managed by the files: **whatever the files do not set goes back to SonarQube's default**,
including changes made in the UI while the project was in the catch-all. Put what you want to keep into the files
on `test` before promotion.

The maintainer steps, in full: [Onboard through test, then prod](bootstrap/README.md#onboard-through-test-then-prod).

### Add a project

1. Open the GitHub issue form; a maintainer's `approved-request` label turns it into a pull request. Or, by
   hand, create `data/projects/<team>/<KEY>.tf` (`:` becomes `_`) with one `module` block (see
   [Project file](#project-file)) and run `mise run folders`, which adds the key to the folder's `outputs.tf`.
2. Open a pull request: CI plans it in every environment. Merging it to `main` applies it.

### Add a quality gate, quality profile or team folder

1. Add the file or the folder, one `module` block per file:

   - a gate: `data/quality_gates/<slug>.tf`, `module "<slug>"` with `source = "../../modules/gate"`, `name`,
     `conditions` keyed by metric (`{ new_coverage = { op = "LT", threshold = "80" } }`);
   - a profile: `data/quality_profiles/<language>_<slug>.tf`, `module "<language>_<slug>"` with
     `source = "../../modules/profile"`. Its rules are relative to its parent; a managed parent is a reference:

     ```hcl
     module "java_strict" {
       source     = "../../modules/profile"
       name       = "Strict Java"
       language   = "java"
       parent     = module.java_base.name # or a built-in profile's name, "Sonar way"
       activate   = { "java:S138" = { severity = "MAJOR", params = { max = "100" } }, "java:S1192" = {} }
       deactivate = ["java:S1186"] # parent rules turned off
     }
     ```

   - a team: the folder `data/projects/<team>/`, optionally with a `_team.tf` (see [Project file](#project-file)).
     Or use the issue form with action `team`: it writes the folder and its `_team.tf` from the form's gate,
     profiles, tags and group permissions, and step 2 happens in its pull request.

2. Regenerate the folders' generated files (`outputs.tf`, `variables.tf`, `terraform.tf`, `environments/prod/teams.tf`)
   and the issue form dropdowns:

   ```bash
   mise run folders
   mise run issue-form
   ```

### Edit the project file

1. Open `data/projects/<team>/<KEY>.tf` (the key with `:` as `_`). Change the fields you need; the
   [Project file](#project-file) shows every field, and `modules/project/variables.tf` is
   the complete definition with its checks.
2. A field written `local.team.<field>`, or `merge(local.team.<field>, { … })` / `concat(…)`, takes the team's value
   from `_team.tf`, with your own entries over it. Remove the `local.team` part to stop following the team.
   Which value wins: [Precedence](#precedence).
3. Open a pull request. CI plans it on `test` and `prod`; read the plan summary, then merge.

The issue form's `update` does the same without editing HCL: the fields you fill replace the file's
([what each action writes](docs/TOOLS.md#issue)). It rewrites the whole block, so comments in the file are lost.

A project's `name` is set at creation only: rename it in the UI ([Limits](#limits)).

### Bind a project to a GitHub repository

A binding links a project to a repository, so SonarQube decorates its pull requests. Bindings need
Developer edition or higher. Nothing checks the edition: on Community Build, a binding fails the apply.

1. Make sure the GitHub integration is in `alm` in each environment's `terraform.auto.tfvars.json`, managed or key-only. See
   [Add the GitHub integration](#add-the-github-integration).
2. Add a `binding` to the project's module block:

   ```hcl
   binding = {
     alm                     = "my-github"      # key in alm (platform data)
     repository              = "my-org/billing" # <org>/<repo>
     monorepo                = false            # true: several projects share the repository
     summary_comment_enabled = true             # optional
   }
   ```

3. Plan and apply. The plan creates `sonarqube_github_binding.this[0]` in the project's module.

To change a binding, edit its fields. The plan may replace the binding, which changes only the link, not the
project. To remove a binding, delete the `binding` block; the project stays.

### Add the GitHub integration

The GitHub integration (SonarQube calls it a DevOps Platform integration; the API calls it ALM) is the
GitHub App registration that bindings point to. See
[GitHub integration and bindings](#github-integration-and-bindings).

1. Add the integration to `alm` in the environment's `terraform.auto.tfvars.json`. The key is the
   integration's key in SonarQube, the *Configuration name* under **Administration > DevOps Platform
   Integrations > GitHub**. It is case-sensitive, and bindings name it, so every environment that has those
   projects uses the same key, each with its own GitHub App details:

   ```json
   "alm": {"my-github": {"url": "https://api.github.com/", "app_id": "123456", "client_id": "Iv1.abc"}}
   ```

   A managed integration without them fails the plan.

2. Set its secrets in `.mise.local.toml`, under the same key:

   ```toml
   TF_VAR_alm_secrets = '{"my-github": {"client_secret": "...", "private_key": "...", "webhook_secret": "..."}}'
   ```

3. Run `mise run issue-form`, then plan and apply.

The provider can't import an integration. If the integration already exists in SonarQube, creating it fails:
delete it in SonarQube before the apply, or adopt it from an existing state with a `moved` block.

Each apply that creates or updates the integration sends its secrets to SonarQube. Placeholder secrets
replace the real ones and break pull request decoration until you apply the real values. A change of
`client_secret` or `private_key` replaces the integration (the provider treats them as force-new); a change
of `webhook_secret` alone updates it.

You can set `alm_secrets` in `environments/prod/terraform.tfvars` (or `*.local.tfvars`, passed with
`-var-file`) instead; values there override `TF_VAR_alm_secrets`. Both are git-ignored.

To bind projects to an integration whose secrets you don't have, or that you want to keep as it is in
SonarQube, add it by key only, with no secrets:

```json
"alm": {"my-github": {"managed": false}}
```

OpenTofu then never creates, changes or deletes it, and bindings may name it; a binding's apply fails if
the integration doesn't exist in SonarQube. To manage it later, replace the entry with its
`url`, `app_id` and `client_id` (the create fails while it exists, as above). The reverse, `managed = false` on a managed
integration, deletes it in SonarQube unless you first run
`tofu state rm 'module.platform.sonarqube_alm_github.this["my-github"]'`.

### Sort out `_cleanup`, `_conflict` and `_unowned`

After the bootstrap, these folders hold the projects that need a decision. `.bootstrap/prod/reports/config.md`
says why each project landed there.

- To keep a project, move it into its `s<service_id>/` folder with a `move` row in the CSV below, or the issue
  form's `move` ([Move a project to another team](#move-a-project-to-another-team)). Moving the file by hand
  plans a delete.
- To remove a project, follow [Delete a project](#delete-a-project).
- To decide many at once, fill in `.bootstrap/prod/reports/projects.csv` and run
  `mise run project:cleanup -- .bootstrap/prod/reports/projects.csv`.

### Move a project to another team

Use the issue form with action `move` and the new team, or a `move` row in a `project:cleanup` CSV. The
project's address includes its team folder, so the tool writes a `moved` block into `moved_projects.tf` of
each environment that calls both folders; the plan shows a move, 0 to destroy. The old team's values are
written into the file; the new team's `_team.tf` values apply on top. Moving the file by hand plans a delete,
which `bin/tofu-plan` and `bin/tofu-apply` refuse (`bin/project-guard`); `prevent_destroy` does not stop it, because
it goes with the module block.

### Rename a team folder

No tool does it; it is a manual step. The folder's name is in the address of every project in it
(`module.team_<folder>.module.<project>`), so a plain rename plans a delete of all of them. Instead:

1. `git mv data/projects/OLD data/projects/NEW` (and `environments/<env>/projects/OLD` where the environment has one).
2. `mise run folders` regenerates `environments/prod/teams.tf` with the new module call.
3. In `moved_projects.tf` of each environment root that calls the folder, add one block for the whole module call
   (`team_<folder>` is `teams.tf`'s name; an environment's own `main.tf` uses the name it gave the call):

   ```hcl
   moved {
     from = module.team_OLD
     to   = module.team_NEW
   }
   ```

4. Plan each environment: every project must show a move, 0 to destroy. A folder name that is not a valid module
   name part becomes `_` (see `ident`). Delete the block after the apply.

### Rename a project key

Run the following command, or use the issue form with action `rename`:

```bash
mise run project:rename -- OLD_KEY NEW_KEY
```

The tool changes the file and its name, updates the applications and portfolios that list the key, and adds
a `moved` block to the team folder's `moved.tf`. The provider renames the key in place; permissions, links and
associations attached to the project are recreated. For details, see
[Tools reference](docs/TOOLS.md#projectrename).

### Delete a project

OpenTofu forgets the project and it stays in SonarQube, with its history.

1. Use the issue form with action `delete`. It deletes the file and the key in applications and portfolios, and
   appends to the team folder's `moved.tf`:

   ```hcl
   removed {
     from = module.<module>
     lifecycle {
       destroy = false
     }
   }
   ```

   By hand: the same three edits, then `mise run folders`.
2. Plan and apply each environment as for any change (`bin/tofu-plan`, `bin/tofu-apply`): the plan shows
   `1 to forget, 0 to destroy`. No state command is needed.
3. Optional: delete the project in SonarQube.

Keep the `removed` block: a project created later in the folder gets another module name (the tools choose one).
Deleting only the file plans a destroy of the project: its `prevent_destroy` goes with the module block, and only
`bin/project-guard` stops that plan. To process many projects at once, use
`mise run project:cleanup -- decisions.csv`. See [Tools reference](docs/TOOLS.md#projectcleanup).

### Find what could be deleted

```bash
mise run cleanup:candidates                    # unused gates and profiles, identical gates
mise run cleanup:candidates -- --usage FILE    # also stale projects and projects without a file
```

The tool writes `.reports/candidates.json`. It only suggests: check each candidate, then delete it by hand.
To keep a project, gate or profile off the list, add `cleanup_exempt = "<reason> until <YYYY-MM-DD>"` to its
module block. For the rules and the `--usage` format, see [Tools reference](docs/TOOLS.md#cleanupcandidates).

On GitHub, the `cleanup-scan` workflow runs this every Monday with `--usage`, and keeps one issue labelled
`cleanup-candidate` per candidate. It needs the repository variable `SONAR_HOST` and the secret
`SONAR_READ_TOKEN`, a token with *Administer System*. The workflow only reads SonarQube. To act on a
candidate, add the `approved-cleanup` label to its issue: the `cleanup-to-pr` workflow opens a pull request
that deletes it, or merges a duplicate gate into its `merge_into`. See
[Tools reference](docs/TOOLS.md#approve-cleanup).

### Remove a user who leaves

Remove their `user_roles` entries in the same change that deactivates them. SonarQube drops a deactivated
user's grants, so otherwise the plan creates them again and the apply fails with `User with login '...' is
not found`.

### Work with the environments

An environment is one root module per SonarQube instance. The repository has two, on the same `data/`:

| Environment | Instance | Its bootstrap |
|---|---|---|
| `prod` | The one the data describes. | Generates `data/` and the platform data, and `environments/prod/imports.tf`. |
| `test` | A second instance that runs the same data; a change goes there first. | Only adopts: `environments/test/imports.tf` for what the data files describe and the instance has. No data file. |

The bootstrap's source is `prod` unless `source_environment` in `bootstrap/bootstrap.yaml` says `test`: then test's
bootstrap generates `data/` and prod's only adopts it ([Bootstrap from test first](bootstrap/README.md#bootstrap-from-test-first)).

[`environments/example`](environments/example/README.md) is a sample, never applied: it shows every option once.

Every command that touches one instance takes the environment; without one it is `prod`:

| Command | Environment |
|---|---|
| `bin/tofu-init`, `bin/tofu-check`, `bin/tofu-plan`, `bin/tofu-drift`, `bin/tofu-apply <env>` | Required. |
| `mise run plan:csv -- [<env>]` | `environments/<env>/plan.json` to `.reports/<env>/plan.csv`. |
| `mise run bootstrap -- <step> [<env>]`, `mise run moved:generate -- [--env <env>]` | `.bootstrap/<env>/`, `environments/<env>/imports.tf` ([Bootstrap](bootstrap/README.md#bootstrap-another-environment)). |
| `mise run project:promote -- <env> <team>` (`sonar-iac promote`) | Moves `environments/<env>/projects/<team>` to `data/projects/<team>` and its keys out of every sharing root's `unmanaged.auto.tfvars.json`, with `moved` blocks; `-- <env> --view <key>` moves an application or portfolio of `environments/<env>/applications/` or `portfolios/` to `data/` ([Tools reference](docs/TOOLS.md#projectpromote)). |
| `tools/bin/sonar-usage [<env>]`, `bin/environments [<env>]` | The instance's project list; the environments `ci.yml` must have a job for. |
| CI | One job per environment. |

Commands on the shared data (`folders`, `issue-form`, `project:rename`, `project:cleanup`, `cleanup:candidates`)
take none: `data/` is the same for every environment. A rename checks the key pattern of each; a move writes its
`moved` block into each root; a delete writes one `removed` block, into the team folder, which each applies.

An environment has its own platform data, whole, in its `terraform.auto.tfvars.json` (ordinary variables of the
root: nothing is shared or merged, and OpenTofu warns on a key no variable declares), its own `projects/<team>/`,
its backend, secrets and state. A change to the platform data is made in each environment's file: in `test`'s
first, then in `prod`'s.

The connection is per environment. In CI the GitHub Environment `<env>` holds `SONAR_TOKEN`. On a machine,
`SONAR_TOKEN_<ENV>` and `SONAR_HOST_<ENV>` (the name in upper case, `-` as `_`: `SONAR_TOKEN_TEST`) win over
`SONAR_TOKEN` and `SONAR_HOST`, so one `.mise.local.toml` holds every instance.

To add another environment:

1. Copy `environments/test` to `environments/<env>`: it shares all of `data/` because it has a `teams.tf`, which
   `mise run folders` keeps in step. For an instance with its own projects only, copy `environments/example`
   instead, delete `teams.tf` if there is one, and call the folders it manages in its `main.tf`.
2. Give it its own backend workspace in `backend.tf`, and the GitHub Environments `<env>` and
   `<env>-plan` with its secrets ([Run OpenTofu in CI](#run-opentofu-in-ci)).
3. Set its own values in the copied `terraform.auto.tfvars.json` (at least
   `sonar_host` (required; any root but `prod` with prod's fails the plan), `sonar.core.serverBaseURL` and the `sonar.auth.*` settings in `settings`,
   `secured_setting_keys`, the GitHub integration details in `alm`).
   Keep `variables.tf`, `providers.tf` and `terraform.tf` as copied: every root has the same three files (`bin/check` compares them).
4. Put resources only it has in their own `.tf` files next to `main.tf`; they may use the modules' outputs. Run
   `mise run folders`, then `mise run bootstrap -- all <env>` to adopt what its instance already has.

### Fix a plan that fails after a change in the UI

For some objects changed outside OpenTofu, the provider fails instead of planning a fix:

| Error | Cause | Fix |
|---|---|---|
| `No quality gate has been found for name X` | The gate was renamed in the UI. Gates are read by name. | Rename it back in the UI. |
| `Project 'X' not found` (reading an association) | The project was deleted in the UI. | `tofu state rm 'module.team_<team>.module.<module>'`. The plan recreates the project, without its history. |
| `User with login 'X' is not found` | The user was deactivated. | Remove their `user_roles` entries. |
| `Insufficient privileges` reading a project just created | The token's user has no *Browse* on it. | Grant it, then `tofu untaint` the project. It exists, and a replace would hit `prevent_destroy`. |

### Run OpenTofu in CI

CI builds one image from the `Dockerfile` with buildah and runs every step in it through a `bin/` script
(`bin/in-image <script>`). It installs nothing else: no mise, and only GitHub's own actions (`actions/checkout`,
`actions/upload-artifact`, `actions/download-artifact`, each pinned to a commit). Every workflow has the least
`permissions` it needs, and issue text reaches a script only through `env:`.

| Action | Commit | Version |
|---|---|---|
| `actions/checkout` | `3d3c42e5aac5ba805825da76410c181273ba90b1` | v7.0.1 |
| `actions/upload-artifact` | `cf430e030ddbb5b0abf93d22962f4752f3646cd9` | v7.0.2 |
| `actions/download-artifact` | `9000827ccba6bdab643e8b6fd33ac0654aef8333` | v8.0.2 |

To update an action, change its commit in every workflow and here (`tests/test_layout.py` compares them).

| Workflow | Runs on | Does |
|---|---|---|
| `checks.yml` (reusable) | Called by `ci.yml`: every pull request, every push to `main` | `bin/check` (generated files, ruff, mypy, shellcheck, actionlint, hadolint, `tofu fmt` / `validate` / `test`) and `bin/test` (pytest). No secret: it runs for a fork's pull request too. |
| `ci.yml` | Pull request, push to `main`, manual run (`environment` input: `all`, `test` or `prod`) | Job `checks` (`checks.yml`), then `environment.yml` for `test`, then for `prod` (`needs`: a failed `test` stops `prod`; nothing applies before `checks` pass), with `secrets: inherit`: the called jobs name a GitHub Environment, whose secrets are the ones they read. Concurrency: an `apply` job holds the group `apply-<env>` and is never cancelled; a `plan` job holds `plan-<env>-<ref>` and a newer run of the same ref cancels it, so a pull request's plan cannot cancel a pending apply; `bin/tofu-plan` and `bin/tofu-apply` wait up to 10 minutes for the state lock (`-lock-timeout=10m`). The environments are fixed in `ci.yml` and in the input's options; a new one needs a job and an option there (a test fails until it has them). The environment jobs are skipped for a fork's pull request, which gets no secret. |
| `environment.yml` (reusable) | Called by `ci.yml` | Job `plan`, in the GitHub Environment `<env>-plan`: `bin/tofu-check <env>`, `bin/tofu-plan <env>`; the job summary shows a table of changes per resource type and every delete, replace and forget, the job log the full plan. On a push to `main` it seals the plan (`bin/plan-file seal`) and uploads it (kept 30 days, GitHub's longest approval wait); job `apply`, in the GitHub Environment `<env>`, downloads it, opens it and runs `bin/tofu-apply <env>`: it applies exactly the plan the `plan` job made and a reviewer read, or fails if the state changed since. |
| `issue-to-pr.yml` | The label `approved-request` on an issue | `tools/bin/issue-request` (the issue's body through `ISSUE_BODY`), `bin/check`, then `tools/bin/gh-pull-request` on the runner: commit, push, open the pull request with `gh`. |
| `cleanup-scan.yml` | Weekly, manual run (`dry_run`) | `tools/bin/gh-cleanup-issues list`, `tools/bin/cleanup-scan` in the image, `tools/bin/gh-cleanup-issues sync`; `GH_TOKEN` is set for the job, for the `tools/bin/gh-*` steps on the runner (`bin/in-image` does not pass it on) ([Find what could be deleted](#find-what-could-be-deleted)). |
| `cleanup-to-pr.yml` | The label `approved-cleanup` on a `cleanup-candidate` issue | `tools/bin/cleanup-request`, `bin/check`, `tools/bin/gh-pull-request`. |

A plan holds the variables, secrets included, and a workflow artifact can be downloaded by everyone who can read the
repository. So only the sealed plan is uploaded: AES-256 with the key `PLAN_KEY`, or the environment's `SONAR_TOKEN`
when there is none, with the plan's SHA-256 inside. Both jobs must have the same one, or the apply stops: the
checksum catches a wrong key that decrypts without an error.

The `bin/tofu-*` scripts are the same in CI, Docker and mise ([Scripts](#scripts)). Each takes exactly one
environment and stops before OpenTofu runs when an argument, an environment variable or a secret is missing,
naming each one and never a value.

#### Run CI's steps on a machine

`bin/in-image` builds the same image and runs a step in it, with the repository mounted: buildah and podman as in
CI, else podman alone, else docker. Only the variables the scripts read enter the container, by name. Docker runs
it with your user and group id, so the files it writes are yours; rootless podman maps the container's root to you.
`IMAGE=<name>` runs that image and builds nothing.

```bash
bin/in-image bin/check                      # what checks.yml runs
bin/in-image bin/test -k rename
bin/in-image bin/tofu-plan test             # needs SONAR_TOKEN (or SONAR_TOKEN_TEST) and the backend's token
ISSUE_BODY="$(cat issue.md)" ISSUE_NUMBER=7 bin/in-image tools/bin/issue-request
```

With the tools of `mise.toml` installed, run a script directly:
`bin/check`, `bin/test`, `bin/tofu-plan test`. `tools/bin/gh-pull-request` and
`tools/bin/gh-cleanup-issues` talk to GitHub with `gh` and are not for a machine.

#### Set up once

Per environment (`prod`, `test`):

1. In `environments/<env>/backend.tf`, replace the placeholders of `backend "remote"`: `hostname` (your
   Artifactory host), `organization` (its Terraform backend repository), the workspace `name`.
2. Create the GitHub Environment `<env>-plan` with the secrets
   `SONAR_TOKEN`, `ARTIFACTORY_TOKEN` and, if the data needs them, `SECURED_SETTINGS` and `ALM_SECRETS`
   (the JSON of `TF_VAR_secured_settings`, `TF_VAR_alm_secrets`), or `SOPS_AGE_KEY` for a committed
   `secrets.enc.json` ([Keep secrets encrypted in the repository](#keep-secrets-encrypted-in-the-repository)).
   Every plan runs in it: of a pull request, a manual run and a push to `main`. A pull request runs its own code
   (`bin/tofu-plan`, any `.tf`) with these secrets, so either give `<env>-plan` *Required reviewers* (a maintainer
   reads the diff, then approves the run; a push to `main` then waits for the same approval before it plans), or
   accept that everyone who can push a branch can read them.
3. Create the GitHub Environment `<env>` with `SONAR_TOKEN` and `ARTIFACTORY_TOKEN` (the same token as in
   `<env>-plan`, or a `PLAN_KEY` in both). The apply runs in it: give it *Required reviewers*, who read the plan in
   the `plan` job's summary and then approve, and limit it to the branch `main` (*Deployment branches*).
4. In `.github/workflows/environment.yml` and `.env.example`, rename `TF_TOKEN_artifactory_example_com` to `TF_TOKEN_`
   plus your host, with `.` replaced by `_` and `-` by `__`. `bin/tofu-check` names the variable it expects;
   `bin/in-image` passes every `TF_TOKEN_*` into the container.

Once per repository: a pull request opened with the workflow's own `GITHUB_TOKEN` starts no workflow, so CI
would not plan the pull requests of `issue-to-pr` and `cleanup-to-pr`. Give them the repository secret
`PR_TOKEN`: a GitHub App installation token or a fine-grained token with *Contents* and *Pull requests* write
on this repository. Without it, close and reopen such a pull request to start its plan. `cleanup-scan` needs the
repository variable `SONAR_HOST` and the secret `SONAR_READ_TOKEN`.

After the first apply after a bootstrap, delete `environments/<env>/imports.tf` in a pull request.

### Keep secrets encrypted in the repository

Instead of `TF_VAR_secured_settings` and `TF_VAR_alm_secrets`, an environment can commit its secrets in
`environments/<env>/secrets.enc.json`, encrypted with [SOPS](https://getsops.io) and an
[age](https://age-encryption.org) key. `bin/tofu-check` and `bin/tofu-plan` decrypt it to `secrets.auto.tfvars.json` (git-ignored),
which OpenTofu reads like any `*.auto.tfvars.json`, and delete it when they end (only a file they decrypted; a hand-made one stays). The values in it win over
the `TF_VAR_*` variables. `terraform.auto.tfvars.json` stays plain: OpenTofu can't read encrypted values,
and the bootstrap rewrites that file.

1. Create a key per environment and keep it out of the repository (`*.agekey` is git-ignored):

   ```bash
   age-keygen -o prod.agekey
   ```

2. Write the secrets as plain JSON, encrypt them, and delete the plain file:

   ```json
   {
     "secured_settings": {},
     "alm_secrets": { "GitHub": { "client_secret": "…", "private_key": "-----BEGIN RSA PRIVATE KEY-----\n…", "webhook_secret": "…" } }
   }
   ```

   ```bash
   sops encrypt --age "$(age-keygen -y prod.agekey)" secrets.json > environments/prod/secrets.enc.json
   rm secrets.json
   ```

   To change a value later: `SOPS_AGE_KEY_FILE=prod.agekey sops edit environments/prod/secrets.enc.json`.

3. Give the key to whoever plans: `SOPS_AGE_KEY_FILE=<path>` in `.mise.local.toml`, `SOPS_AGE_KEY=<the
   AGE-SECRET-KEY-… line>` in `.env` for Docker, and the secret `SOPS_AGE_KEY` of both GitHub
   Environments for CI.

The key decrypts every past version of the file: if it leaks, rotate the secrets themselves, not only the
key. The state still holds the values in plain text, as with `TF_VAR_*`.

### Run OpenTofu in Docker

The `Dockerfile` is CI's toolchain: OpenTofu, SOPS, age, `jq`, uv with Python and the locked dependencies, and the
linters (shellcheck, actionlint, hadolint, tflint), for linux/amd64. `mise.toml` pins the same tools for work on a machine;
a test (`tests/test_versions.py`) fails when a version differs between the two files, and names the tool and both
values. The repository is mounted, so the image also works on Windows with Docker Desktop. Copy `.env.example` to `.env` (git-ignored) and fill it in.

```bash
docker build -t sonarqube-iac .
docker run --rm -v "${PWD}:/repo" --env-file .env sonarqube-iac bin/tofu-check prod
docker run --rm -v "${PWD}:/repo" --env-file .env sonarqube-iac bin/tofu-plan prod
docker run --rm -v "${PWD}:/repo" --env-file .env sonarqube-iac bin/tofu-apply prod
```

Podman and buildah take the same commands (`buildah build -t sonarqube-iac .`, `podman run …`).
Without Docker: `bin/tofu-check prod`, `bin/tofu-plan prod`, `bin/tofu-apply prod`.

### Scripts

| Script | Does | Needs |
|---|---|---|
| `bin/tofu-init <env>` | `tofu init` against the environment's backend. | `SONAR_TOKEN`; `TF_TOKEN_<backend host>` for a remote backend, unless `tofu login` stored it. |
| `bin/tofu-check <env>` | Without the backend or SonarQube: the variables, the secrets against the platform data, `tofu fmt -check` (modules and the environment), `tofu validate`. | As `tofu-init`; `SOPS_AGE_KEY` or `SOPS_AGE_KEY_FILE` with a `secrets.enc.json`; a value for every `secured_setting_keys` entry and `client_secret`, `private_key` for every managed `alm` key, from `secrets.enc.json` or `TF_VAR_secured_settings`, `TF_VAR_alm_secrets`. |
| `bin/tofu-plan <env>` | The checks of `tofu-check` but formatting, init, plan. Writes `environments/<env>/plan.tfplan`, `.reports/<env>/plan.txt`, `.reports/<env>/summary.md` and, outside CI, `environments/<env>/plan.json` for `mise run plan:csv -- <env>`. Fails, and deletes `plan.tfplan`, if the plan deletes or replaces a project, a quality profile, an application, a portfolio or the permission template (`bin/project-guard`): a rename or move without its `moved` block, or a file deleted without its `removed` block. A forget passes. When `unmanaged.auto.tfvars.json` is not empty, it first lists the instance's projects (one paged `projects/search`) and passes the map without the keys SonarQube no longer has as a `-var-file`, so a project deleted in the UI is not created again; it prints the dropped keys, and stops if the listing fails. | As `tofu-check`, and `SONAR_HOST` with an `unmanaged` map. |
| `bin/tofu-drift <env>` | `tofu plan -refresh-only`: prints, per resource address, the attributes whose value changed in SonarQube outside OpenTofu (names only, never values), or `deleted`; changes nothing. | As `tofu-plan`. |
| `bin/tofu-apply <env>` | Applies the plan `tofu-plan` saved; without one it stops, and it stops if `bin/project-guard` refuses that plan. The plan holds the variables. | As `tofu-init`. |
| `bin/tofu-state <env>` | Prints the number of resources in the environment's state (0 without one); it only reads. The bootstrap's `reset` asks it. | `TF_TOKEN_<backend host>` for a remote backend. |
| `bin/tofu-functions.sh` | Shared by the scripts, sourced. | — |
| `bin/plan-file seal\|open <env>` | Seals the saved plan to `.reports/<env>/plan.tfplan.enc` (AES-256, the key derived with PBKDF2), or opens it again: how CI carries the plan from the job that made it to the job that applies it. | `PLAN_KEY`, else `SONAR_TOKEN`; `openssl`. |
| `bin/check [NAME…]` | Every check, or the named ones (`--list`). | The tools of `mise.toml`, or the image. |
| `bin/test [PYTEST ARGS]` | pytest. | As `bin/check`. |
| `bin/in-image <command…>` | Builds the image and runs the command in it. | buildah and podman, or podman, or docker. |
| `bin/copy-over [--from-scratch] [--dry-run] OTHER_ROOT` | ([How-to](bootstrap/README.md#copy-into-an-existing-repository-test-first).) Copies this repository's committed files into the folder `OTHER_ROOT` of another repository, for an owner who keeps a copy there: what changed between `copied=` in the script (the revision that copy holds) and `HEAD`. A file edited there is left and listed, to merge by hand; a file deleted here is listed, never deleted. `--from-scratch` copies every tracked file that is not there yet and lists those that are. Both skip the paths of `keep=` in the script (`environments/prod` and `.github`: the other repository has its own prod root and CI). Never commits, there or here; `--dry-run` only lists. | `git`, `tar`. |
| `bin/environments [ENV]` | The environments that exist, as a list (`tests/test_workflows.py` checks that `ci.yml` has one job for each). Plain bash. | — |
| `tools/bin/issue-request`, `tools/bin/cleanup-request` | An approved issue into the data files, and the pull request's text into `.reports/pull-request/`. | `ISSUE_BODY`, `ISSUE_NUMBER`. |
| `tools/bin/cleanup-scan <issues.json> [ENV]`, `tools/bin/sonar-usage [ENV]` | The cleanup candidates and the issue changes; the instance's project list. | `SONAR_HOST`, `SONAR_TOKEN` (read). |
| `tools/bin/gh-pull-request <branch> <dir>`, `tools/bin/gh-cleanup-issues list\|sync` | On the runner: commit and open or update the pull request; list and sync the cleanup issues. Titles and bodies come from data files and SonarQube, so they are only ever passed as arguments or files. | `git`, `gh`, `GH_TOKEN`. |

An environment is a folder `environments/<env>/` with a `terraform.tf`; any other argument, or more than one,
exits 2 and lists the environments.

The scripts run with `errexit`. A command whose failure must stop a script is never the condition of an `if` or a
`while`, where bash ignores the failure: `bin/check` runs each check outside an `if`, and `tools/bin/sonar-usage` calls
the API in the loop's body.

### Review a plan

`mise run plan:csv` turns `environments/prod/plan.json` into `.reports/prod/plan.csv`, one row per resource, for a
spreadsheet; `mise run plan:csv -- <env>` does the same for `environments/<env>`. For the columns, see [Tools reference](docs/TOOLS.md#plancsv). The repository has no graphical
view: `tofu graph -type=plan` draws the dependency graph, which is unreadable at thousands of resources.

## Reference

### Repository layout

Where a file goes. Every tracked top-level entry is in this table (`tests/test_layout.py` checks it).

| Path | Holds | Rule |
|---|---|---|
| `data/` | The data files: what the instance should look like. | One object per `.tf` file, one `module` block; only `data/<kind>/*.tf` and `data/projects/<team>/*.tf` (anything else fails the check). Shared by every environment. Details: [Data files](#data-files). |
| `modules/` | The OpenTofu modules the data files call: one object each, and `platform`. | `main.tf`, `variables.tf`, `outputs.tf`, `terraform.tf` (the style guide's file names), a `tests/` with `tofu test` cases; no provider block, no data. |
| `environments/` | One root module per SonarQube instance (`prod` and `test`; `example` is the sample). | An environment's own: `backend.tf`, `terraform.auto.tfvars.json` (its platform data), `unmanaged_rules.tf`, its own `projects/`, `secrets.enc.json`. `variables.tf`, `providers.tf` and `terraform.tf` are the same in every environment. |
| `tools/` | The day-to-day tools: `src/sonar_iac/`, the package behind `sonar-iac` ([Tools reference](docs/TOOLS.md)); its tests in `tests/` (`test_<module>.py`, shared fixtures in `conftest.py`, shared text in `helpers.py`); `bin/`, the scripts that run it (the issue and cleanup steps `issue-request`, `cleanup-request`, `cleanup-scan`, `sonar-usage`, and GitHub's side `gh-pull-request`, `gh-cleanup-issues`; [Scripts](#scripts)). | One module per command or job; local files only, never OpenTofu, never SonarQube; never imports the bootstrap. The `gh-*` scripts are the only place that talks to GitHub. shellcheck and `tests/bin/` cover the scripts. |
| `tests/` | The repository's own tests (layout, workflows, versions, no comments, environments), those of the scripts (`tests/bin/`); `fixtures/wiring`, a fake repository whose `environments/prod` links to the real root's files and plans filled data folders (one gate, one profile, two team folders, an application, a portfolio, a catch-all project and an application of the root's own) in its `tofu test`. | pytest; fake data only. A fixture's generated files are those of `sonar-iac --root <fixture> folders` (`tools/tests/test_folders.py` checks it). |
| `bootstrap/` | The one-time bootstrap, whole: the package `sonar_iac_bootstrap` (`src/`), its tests, `bootstrap.yaml`, its mise tasks and shell scripts ([Bootstrap](bootstrap/README.md)). | Reads SonarQube and GitHub with GET only. Nothing outside the folder depends on it: delete it when done. |
| `bin/` | The scripts of OpenTofu and of the repository, and so most steps of CI (the tools' are in `tools/bin/`): the checks (`check`, `test`), OpenTofu per environment (`tofu-init`, `tofu-check`, `tofu-plan`, `tofu-drift`, `tofu-apply`, `tofu-state`, with `tofu-functions.sh`, and what they call: `summary`, `project-guard`, `plan-file`), the list of environments `ci.yml` is checked against (`environments`), the copy into the owner's other repository (`copy-over`), and `in-image`, which runs any script, `tools/bin/` too, in the image ([Scripts](#scripts)). | Bash, no extension unless sourced; runs the same on a machine, in the image and in CI; the only place that runs `tofu`. shellcheck and `tests/bin/` cover it. |
| `.github/` | The issue form (generated) and the workflows. | A workflow only says when, with which secrets and in which order: each step is one `bin/` script, in the image where it can be. |
| `docs/` | `BACKLOG.md` (open work), `DECISIONS.md`, `TOOLS.md`, `DIAGRAMS.md` (mermaid diagrams of the setup), `AUDIT.md`, the backlog's `badges/`, and `work/` (an open item's working files). | A README sits next to what it describes (`README.md`, `bootstrap/`, `environments/<env>/`); everything else is here. Relative links and anchors in every tracked Markdown file must resolve (`tests/test_layout.py`). |
| `Dockerfile`, `.dockerignore` | The image CI and Docker users run `bin/` in: every tool the scripts need, linux/amd64 only. | The versions of `mise.toml` (a test compares them; `pre-commit` is only in `mise.toml`, because CI runs `bin/check`), each download checked against a checksum (`age` and `shellcheck` publish no checksum file: the `Dockerfile` holds the checksum of their archive, changed with the version); the repository is mounted, never copied in. The Python environment is in `/opt/venv`, outside `/repo`: the checkout is mounted over `/repo`, and the package, installed editable, is read from there. `uv run` uses that environment as it is (no sync, no download); `HOME` is `/tmp`, so any user id can run the image. |
| `mise.toml`, `mise.lock`, `.python-version` | The tools for work on a machine, and the tasks (`mise tasks`); the lock holds each tool's download checksums, and `.python-version` is the Python uv installs. CI uses none of them. | A task is a name for a `sonar-iac` or bootstrap command; the `bin/` scripts have none and are run directly. The lock changes only through `mise lock`. |
| `pyproject.toml`, `uv.lock` | The Python package, its dependencies and the settings of ruff, mypy and pytest. | Dependencies through `uv add`; the lock is committed. |
| `sonar-iac.toml` | The tools' configuration: the two settings only Python reads ([Tools reference](docs/TOOLS.md#configuration)). | The layout (paths, `prod`, `example`) is fixed, not a key. |
| `.pre-commit-config.yaml`, `.shellcheckrc`, `.hadolint.yaml`, `.tflint.hcl` | The checks as hooks for `pre-commit install`, and the settings of shellcheck, hadolint (`DL3008` off: the image takes Debian's current packages, unpinned) and TFLint ([OpenTofu style](#opentofu-style)). | A hook is one check of `bin/check` with the files that trigger it; a new check is a function there. |
| `.env.example`, `.mise.local.toml.example` | Templates for local secrets and connection settings. | The real files are git-ignored; a template holds no value. |
| `.gitignore`, `.gitattributes` | What git ignores (secrets, state, plans, local output), and line endings. | A new kind of local output is ignored before it is written. `terraform.tfvars` and `*.local.tfvars` are ignored: they may hold secrets, and OpenTofu loads `terraform.tfvars` on its own. A module is not a root, so only `environments/*/.terraform.lock.hcl` is committed. |
| `catalog-info.yaml`, `mkdocs.yml` | The entry in the owner's Backstage catalog, and its TechDocs site: `README.md` as the first page, then `docs/DIAGRAMS.md`, `TOOLS.md`, `AUDIT.md` and `DECISIONS.md`. | The docs stay next to the code: no content moves into `docs/` for the site, so `bootstrap/README.md` and the environment READMEs are not in it. Backstage builds the site; nothing here depends on MkDocs. A page of `mkdocs.yml` must exist (`tests/test_layout.py`). |
| `AGENTS.md`, `CLAUDE.md`, `README.md` | The rules for agents, and this guide. | — |

Generated files are committed where their reader needs them, and change only through their generator. They carry
no header comment; `bin/check` runs `folders --check` and `issue-form --check`, which catch a hand edit of theirs.

| File | Generator |
|---|---|
| `data/<kind>/variables.tf`, `outputs.tf`, `terraform.tf`; the same in every team folder; `teams.tf` of `environments/prod` and of every environment that has one (`test`): each `data/projects` folder and the root's own `projects/<team>` | `mise run folders` (`sonar-iac folders`) |
| `.github/ISSUE_TEMPLATE/sonarqube-project.yml` | `mise run issue-form` (`sonar-iac issue-form`) |
| `environments/<source>/terraform.auto.tfvars.json`, `environments/prod/main.tf`, `outputs.tf`, each team folder's `_team.tf` (once, then edited by hand) | The bootstrap's `generate` (`sonar-iac-bootstrap generate-config`) |
| `environments/<env>/imports.tf` | The bootstrap's `generate` (`sonar-iac-bootstrap generate-imports`) |
| `environments/<env>/unmanaged.auto.tfvars.json` | The bootstrap's `generate` (`sonar-iac-bootstrap generate-unmanaged`); `mise run folders` drops the keys a team folder of the root defines |
| `environments/<env>/moved_unmanaged.tf` (appended; the moves stay once applied) | `mise run folders`: the moves of each key it drops from the root's map |
| `environments/<env>/applications/`, `portfolios/` (once, then edited by hand) | The bootstrap's `generate --into <env>`, or with a source other than prod |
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

### Data files

| Path | Contents |
|---|---|
| `environments/<env>/terraform.auto.tfvars.json` | The environment's platform data, one root variable each (types in `variables.tf`): `permission_sets`, `standard_groups` (also the default permission template), `standard_tags`, `project_key_pattern`; global settings `settings` (`sonar.auth.*` included), `multi_settings`, `field_settings`; `secured_setting_keys`; `new_code_period`; `alm` (GitHub integrations with `url`, `app_id`, `client_id`, or `managed = false`); `permission_template_name`; and `sonar_host`, the URL OpenTofu connects to. The source's is written by the bootstrap from the instance it reads, then edited by hand. No secrets. |
| `data/quality_gates/<slug>.tf` | One gate per file, one `module` block (`_2`, `_3`, … when two names give the same slug); `outputs.tf` lists them as `all`. At most one has `is_default` (a second fails at plan); with none, the built-in default stays. |
| `data/quality_profiles/<language>_<slug>.tf` | One profile per file: name, parent (a managed parent as `module.<x>.name`), default, editors, `activate` (rule key to `severity` / `params` where they differ from the rule's default) and `deactivate` (parent rules turned off). The apply reverts a rule changed in the UI. |
| `data/applications/`, `data/portfolios/` | Applications (Developer edition or higher) and portfolios (Enterprise edition or higher). Applied as they are; on a lower edition the apply fails. A view may name a project of a team folder or of the root's catch-all. |
| `environments/<env>/applications/`, `environments/<env>/portfolios/` | The root's own views, waiting for promotion (`module.own_applications`, `module.own_portfolios` in `teams.tf`): written by the bootstrap's `generate --into` while one of their projects is code only in that root. |
| `data/projects/s<service_id>/` | The projects of one service, from the GitHub match; a module the environment calls as `team_s<service_id>`. `_team.tf` holds `local.team`, the values its projects share; each project file names the ones it uses. |
| `data/projects/_cleanup/` | No analysis within `cleanup_after_days`, or never analyzed: candidates for deletion. |
| `data/projects/_conflict/` | Ambiguous GitHub match: one key, several repositories, or several keys (`FOO:pay`, `FOO_pay`) for one repository. Generated anyway; fix by hand (`.bootstrap/prod/reports/match.md`). |
| `data/projects/_unowned/` | No GitHub repository matches the key, or the repository has no `service_id`. |
| `data/projects/_<name>/` | Folders starting with `_` are not offered as teams in the issue form. |
| `data/projects/<folder>/<KEY>.tf` | One project, one `module` block. File name: the key with `:` replaced by `_`, plus `__2`, `__3` when two keys give the same name or the name is a generated file's (`moved`, `outputs`, `terraform`, `variables`, `_team`). A key used twice fails `folders`. `variables.tf`, `outputs.tf` and `terraform.tf` of each folder, and `environments/prod/teams.tf`, are generated: `mise run folders` after adding or deleting a file or a team folder (`--check` in `bin/check`). |
| `environments/<env>/` | One root module per SonarQube instance: backend, secrets, its differences from the platform data in `terraform.auto.tfvars.json` ([environments/prod](environments/prod/README.md), [environments/test](environments/test/README.md); [environments/example](environments/example/README.md) shows every option). |
| `modules/platform` | One input per platform value: the checks of each, the template name and the secrets (`variables.tf`), the instance-wide resources (`main.tf`: default permission template, global and secured settings, new code period, GitHub integrations). Outputs `alm_keys` and `conventions` (what every `modules/project` follows). |
| `modules/profile` | One quality profile: the profile (`prevent_destroy`; `parent` and `is_default` at creation only), its editor grants, its rule activations and deactivations, keyed by rule. |
| `modules/project` | One project (`prevent_destroy`), one input per field: key, name, visibility, tags, roles, settings, gate, profiles, links, main branch, new code period, GitHub binding, and `conventions`. Project settings are inline `setting` blocks, because `sonarqube_setting` is global only. Applies them (standard groups and tags, permission sets into permissions) and checks its inputs: the key pattern, set and standard group names, `binding.alm`, tags, links, the new-code period value per type. Outputs `key` and `resolved`. |
| `modules/unmanaged` | The catch-all: the projects not onboarded yet, keyed by project key (`sonarqube_project.this[key]`, `prevent_destroy`, `ignore_changes = all`: the UI keeps editing them), and the rules every one of them gets: a guide link (`sonarqube_project_links.guide[key]`), group permissions (`sonarqube_permissions.groups["<key>/<group>"]`, codeviewer and user left out on public projects) and a quality gate (`sonarqube_qualitygate_project_association.this[key]`). Checks visibility, empty names and the link. Outputs `keys`. |
| `modules/gate`, `modules/application`, `modules/portfolio` | One gate (outputs `name`, `is_default`), application or portfolio (output `key`); views take the keys of their projects and applications. |

The platform data is JSON with literal values: `tools/src/sonar_iac/platform.py` reads an environment's file
as it is. Until the first `generate`, each `terraform.auto.tfvars.json` and `data/` hold a starter,
so the checks pass.

### Project file

```hcl
# data/projects/s4711/my-org_billing.tf
module "my_org_billing" {
  source           = "../../../modules/project"
  key              = "my-org:billing"      # required
  name             = "Billing Service"     # required; set at creation only
  conventions      = var.conventions       # required: the platform's conventions
  quality_gate     = var.gates.strict.name # a gate module in data/quality_gates
  quality_profiles = { java = var.profiles.java_my_java.name }
  tags             = concat(local.team.tags, ["pci", "sof-sof-12", "service-4711"])
  group_roles = merge(local.team.group_roles, {
    "Team Search" = "reader" # group => permission set (permission_sets, platform data)
  })
  user_roles              = { ci-billing = "scanner" } # lower-case logins only
  exclude_standard_groups = []
  settings                = { "sonar.dbcleaner.daysBeforeDeletingClosedIssues" = "90" }
  multi_settings          = { "sonar.exclusions" = ["**/generated/**", "**/*.min.js"] }
  field_settings = {
    "sonar.issue.ignore.multicriteria" = [{ ruleKey = "java:S1135", resourceKey = "**/legacy/**" }]
  }
  links           = { Runbook = "https://wiki.example.com/billing" } # no built-in types
  main_branch     = "master"
  new_code_period = { type = "NUMBER_OF_DAYS", value = "14" }
  binding         = { alm = "my-github", repository = "my-org/billing" } # key in alm (platform data)
  cleanup_exempt  = "kept for the audit until 2027-06-30"                # no effect on SonarQube
}
```

`_team.tf` holds the values a team's projects share, as `locals { team = { … } }` with the same fields as a
project except `key`, `name`, `conventions` and `cleanup_exempt`. A project uses only what it names:
`local.team.<field>`, or `merge(…)` / `concat(…)` with its own values. The variables of `modules/project` (and
their validations) are the complete definition. The tools read and rewrite these forms; other expressions in a
project file are kept, but a tool that has to change that attribute refuses (edit it by hand).

### Environment variables

Connection details and secrets are environment variables in `.mise.local.toml`. That file is git-ignored,
and mise loads it in a shell with mise activated (`mise activate`), and for every `mise run` and `mise exec`:
a `bin/` script run from another shell needs `mise exec -- bin/<script>`. The template is `.mise.local.toml.example`, with the
required variables; add the optional ones from this table where you need them.

| Variable | Required | Value |
|---|---|---|
| `SONAR_HOST` | Yes | URL of the SonarQube instance, for the bootstrap fetch. The bootstrap writes it to `sonar_host` in the source environment's `terraform.auto.tfvars.json` (`environments/prod/` by default), where OpenTofu reads it. |
| `SONAR_TOKEN` | Yes | For the bootstrap fetch and OpenTofu (the provider reads it from the environment). User token of an admin, not an analysis token: *Administer System*, plus *Browse* on every project, including new ones. The default template must grant *Browse* to a group of the token's user, and no other template's key pattern may match. |
| `SONAR_HOST_<ENV>`, `SONAR_TOKEN_<ENV>` | No | The same two for one environment, the name in upper case with `-` as `_` (`SONAR_TOKEN_TEST`): they win over the plain ones in `bin/tofu-* <env>`, `tools/bin/sonar-usage <env>` and `mise run bootstrap -- <step> <env>`. |
| `GH_TOKEN` | No | Read access to the orgs' custom properties, for the bootstrap fetch. Default: your `gh auth login`. For GitHub Enterprise Server, use `GH_ENTERPRISE_TOKEN`. |
| `TF_VAR_secured_settings` | Once the environment's `secured_setting_keys` lists keys | JSON map `{"<key>.secured": "<value>"}`. The API never returns these values. |
| `TF_VAR_alm_secrets` | Once the environment's `alm` has managed integrations | JSON `{"<alm key>": {"client_secret": "…", "private_key": "…", "webhook_secret": "…"}}`. `webhook_secret` is optional. |

After a bootstrap, `.bootstrap/prod/reports/config.md` lists exactly which secret keys the generated data needs.
The checks need none of them: `bin/check` and `bin/test` run without SonarQube. CI's plan and apply
take them from each environment's GitHub Environments ([Run OpenTofu in CI](#run-opentofu-in-ci)).

### Checks

| Command | What it runs |
|---|---|
| `bin/check` | Generated files up to date, ruff, mypy, shellcheck (`bin/`, `tools/bin/`, `bootstrap/*.sh`), actionlint, hadolint, tflint, `tofu fmt`, `tofu validate` per environment (with a placeholder `SONAR_TOKEN` when none is set: the provider block wants one, and validate never connects), `tofu test` of the modules, the environments and `tests/fixtures/wiring` (a mock provider where a module has resources). It also fails on a file under `data/projects/` or `data/` that OpenTofu wouldn't read, such as a `.yml` project file or a folder nested too deep. |
| `bin/test` | pytest: `tests/` (the repository and `bin/`), `tools/tests/` (the tools) and `bootstrap/tests/`. One case: `bin/test -k <name>`. |

No file but the Markdown docs holds a comment: the explanation is in the docs, a tool's setting in its config file
(`pyproject.toml`, `.shellcheckrc`, `.hadolint.yaml`, `.tflint.hcl`). `tests/test_no_comments.py` fails on a comment in any tracked
file; a shebang, the header `tofu init` writes in `.terraform.lock.hcl` and the commented presets of each
`environments/<env>/unmanaged_rules.tf` (the file the owner edits by hand) are the only ones allowed.

#### OpenTofu style

The `.tf` files follow the [HashiCorp style guide](https://developer.hashicorp.com/terraform/language/style), generated
files included. Three things enforce it:

- `tofu fmt` (in `bin/check`): indentation and alignment.
- `tests/test_tf_style.py` (in `bin/test`): `variable` blocks only in `variables.tf` and `output` blocks only in
  `outputs.tf`, both in alphabetical order; a variable's arguments in the order `type`, `description`, `default`,
  `sensitive`, `nullable`, `validation`; a type and description on every variable, a description on every output;
  `count` / `for_each` first and `depends_on` last.
- TFLint (`bin/check tflint`) with every rule of its bundled ruleset but three (`.tflint.hcl`):
  `terraform_unused_declarations` (each data folder declares the same variables whether or not its objects use them,
  and `cleanup_exempt` is read by the tools, not by OpenTofu), `terraform_standard_module_structure` (a data folder
  has one file per object and no `main.tf`) and `terraform_unused_required_providers` (a data folder pins the provider
  for the modules it calls).

The backend is in `backend.tf`, the versions in `terraform.tf`. An output that only carries a precondition
(`platform_data_checked`, `unmanaged_checked`) is in `outputs.tf` like any other. The repository's `README.md` and
each environment's describe the code; the modules have no README of their own.

CI runs both on every pull request (`checks.yml`). `bin/check <name>` runs one check (`bin/check --list`);
`pre-commit install` runs, on every commit, the checks whose files changed.

### Limits

- **DevOps platforms.** Only GitHub is supported. The provider can't import a GitHub integration, so the
  bootstrap's `manage_alm` defaults to `false`: the integration is written key-only (unmanaged) and its
  bindings are managed, until you
  [manage it](bootstrap/README.md#manage-the-github-integration-and-bindings).
- **Permission templates.** Only the default project permission template is modelled. The bootstrap's
  `config.md` lists everything else that stays unmanaged.
- **Web API v2.** The provider uses the v1 Web API, so what only v2 can set can't be managed: the permission `architectureadmin`
  (listed, never granted) is left out of grants, and the setting `sonar.multi-quality-mode.enabled` (MQR
  mode) fails the plan.
- **Upper-case logins.** Project grants to logins with upper-case letters (`user_roles`) are refused.
  Provider 0.16.30 creates them but can't read them back, so every apply would fail. Grant through a group.
- **Built-in link types.** Project links named like a built-in type (`homepage`, `ci`, `issue`, `scm`,
  `scm_dev`, any case) are refused by the plan. SonarQube types a link by its lower-cased
  name and refuses to delete these types (`Provided link cannot be deleted`), so deleting the project or the
  link would fail the apply. The scanner sets them (`sonar.links.*`).
- **Project names.** A project's `name` is set at creation only. Provider 0.16.30 would replace the
  project, which `prevent_destroy` refuses, so later changes in its file are ignored; the plan warns while the
  file and SonarQube differ. Rename it in the UI.
- **Quality profiles.** A profile is never replaced. Provider 0.16.30 replaces on a `name`, `language` or
  `is_default` change, and a replace deletes its UI-tuned rules and every profile inheriting from it. The importer
  doesn't read `parent` back either. So `parent` and `is_default` are set at creation only (move the default in the UI; the plan warns while the file
  differs from SonarQube, or for `parent` from its value at creation), and a changed `name` stops
  the plan (rename in the UI first, then in its file). To stop managing a profile, delete its file with its
  `removed` block ([Tools reference](docs/TOOLS.md#approve-cleanup)); the file alone plans a destroy, which
  `bin/project-guard` refuses.
- **More than 10,000 projects.** `tools/bin/sonar-usage` pages through `projects/search`, which stops at 10,000
  results, and asks `measures/search` for 100 keys at a time, its maximum. A larger instance needs the listing
  split by key prefix (`q=`).
- **An environment's own team folders.** The tools look for them only in `environments/<env>/projects/`.
  A root with a `teams.tf` calls them there (`folders`); one without (`example`) calls them in its `main.tf`, and
  the tools do not read where it points. Keep them in `projects/`, or teach `Repository.stores` to read the root's
  module sources.

## Explanation

### How the pieces fit

The data files describe what should exist. `environments/<env>` is the root module OpenTofu runs. Its
variables are the platform data, set in its `terraform.auto.tfvars.json`; environment resources that need it use
`var.*`. It calls three modules, top to bottom:

1. `modules/platform` takes each platform value as its own input, checks it and creates the instance-wide
   resources (`main.tf`). Groups the template grants must wait for go in its `after` input. It outputs
   `conventions`: what every project follows.
2. Each data folder is a module: `data/quality_gates` (`module.gates`) and `data/quality_profiles`
   (`module.profiles`) output `all`, module name to object.
3. Each team folder (`module.team_<folder>`, in `teams.tf`) gets `module.gates.all`, `module.profiles.all` and
   the conventions, and calls `modules/project` once per file, which applies and checks the conventions:
   standard groups and tags, permission sets into permissions. It waits for `module.platform`
   (`depends_on`), so new projects get the template's grants and bindings find their integration. The teams'
   `projects` outputs merge into `local.projects`.
4. `data/applications` and `data/portfolios` take `local.view_projects` (and the applications), so a view
   refers to each project as `var.projects["KEY"]`. `local.view_projects` (`unmanaged.tf`) is `local.projects`
   and the catch-all's keys: a view may name a project not onboarded yet. A root's own `applications/` and
   `portfolios/` take the same map; its own portfolios also get its own applications.

`tofu validate` checks every reference: a gate, profile, project or parent that doesn't exist fails it.

Nothing checks the SonarQube edition: what the data files contain is applied. Applications and bindings
need Developer edition or higher, portfolios Enterprise or higher; on a lower edition, their apply fails.

Resources only one environment has go in plain `.tf` files in `environments/<env>/`, next to `main.tf`.
The outputs of the folder modules (`module.team_<folder>.projects`, `module.gates.all`, `module.profiles.all`),
`module "platform"` (`alm_keys`), `local.projects` and the root variables give them the keys and names to
refer to.

Groups and users are never created. They exist in SonarQube (local, AD or SCIM), and the data refers to them
by name.

### Precedence

A project's configuration is what its file says; the team's values count only where the file names them
(`local.team.<field>`). Then `modules/project` adds the conventions:

- **Maps** written `merge(local.team.<field>, { … })` take the team's entries, the project's winning.
- **Lists** written `concat(local.team.<field>, [ … ])` take both.
- **Tags** are the union of `standard_tags` and the project's (with the team's, if it names them), lower-cased;
  characters SonarQube rejects become `-`. The `sof-…` and `service-…` tags are ordinary tags.
- **Standard groups** from `standard_groups` (platform data) are on every project, unless the project lists them in
  `exclude_standard_groups`.
- **Permissions SonarQube never lists on a project** are left out of its grants: `architectureadmin`, and on a
  public project `codeviewer` and `user`. Granting them would show as a change in every plan. A grant left empty
  is not managed.
- **A `null`** for a module input means its default (`nullable = false`), as an `optional()` attribute did.

`environments/prod` outputs `projects_resolved` (`local.resolved`, from the team modules): what the conventions
made of each project.

### GitHub integration and bindings

SonarQube calls the link to GitHub, GitLab, Azure DevOps or Bitbucket a *DevOps Platform integration*. Its
API and the provider use the older name ALM (Application Lifecycle Management), as in `sonarqube_alm_github`
and the `alm` variable. The integration enables pull request decoration, importing repositories as projects,
and GitHub login.

It has two parts:

- **The integration**, in `alm` in the environment's `terraform.auto.tfvars.json`: one GitHub App registration, with secrets from
  `TF_VAR_alm_secrets`, or a key-only entry for one OpenTofu leaves alone. Its key is the name bindings
  refer to.
- **Bindings**, in project files: each links one project to one repository through that key.

The provider can't import an integration, and the API never returns its secrets. So OpenTofu can only
create an integration, and every create or update writes the secrets you give it.

### What is not managed, and why

- **Custom rules** (instances of template rules). Create them in the UI; a profile activates one by its key.
  Profile rules are managed (SQ-68): a SonarQube upgrade that removes or re-keys a rule fails the apply until
  the profile files follow, and the apply reverts a rule an editor changes in the UI. A rule activated only
  in the UI is not seen.
- **Gate editors.** Gates are code, so the next apply would revert a UI edit by an editor.
- **Plugins.** They are part of the server deployment (image, Helm chart), and installing one needs a
  restart.
