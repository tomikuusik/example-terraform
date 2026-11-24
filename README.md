# SonarQube configuration as code

This repository manages a SonarQube instance with OpenTofu and the
[`jdamata/sonarqube`](https://registry.terraform.io/providers/jdamata/sonarqube) provider. YAML and HCL
data files describe the instance: one file per project in a folder tree (department, team, application,
… with defaults inherited down the tree), instance-wide conventions, quality gates and quality profiles.

The data files are the source of truth. You create, change, rename and delete projects by editing them, by
hand or through the GitHub issue form, which opens a pull request. The helpers in [`tools/`](tools/README.md)
read and write local files only: no tool runs OpenTofu or talks to SonarQube. You run every `tofu plan` and
`tofu apply` yourself.

The data is bootstrapped once from an existing instance, plus GitHub repository custom properties, by
[`bootstrap/`](bootstrap/README.md). The first apply only imports what exists. `bootstrap/` sends GET requests
only (any other HTTP method is refused), and nothing else depends on it, so you can
[delete it](bootstrap/README.md#decommission-the-bootstrap) afterwards.

| You want to | Read |
|---|---|
| Fill the repository from an existing instance | [bootstrap/README.md](bootstrap/README.md) |
| Run your first plan | [Tutorial: run your first plan](#tutorial-run-your-first-plan) |
| Do a specific task | [How-to guides](#how-to-guides) |
| Look up a file, field, variable or limit | [Reference](#reference) |
| Understand how the pieces fit | [Explanation](#explanation) |
| Use a helper tool | [tools/README.md](tools/README.md) |
| Work on the root module | [environments/main/README.md](environments/main/README.md) |

## Tutorial: run your first plan

In this tutorial, you connect the repository to a SonarQube instance and review what OpenTofu would change.
Nothing changes in SonarQube: you stop before `tofu apply`.

If `data/projects/` and `data/` are still empty, start with the
[bootstrap tutorial](bootstrap/README.md#tutorial-bootstrap-from-an-existing-instance) instead. It ends with
this plan.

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

2. In `.mise.local.toml`, set `SONAR_HOST` and `SONAR_TOKEN`. Leave `TF_VAR_sonar_host` and
   `TF_VAR_sonar_token` as they are. For the other variables, see
   [Environment variables](#environment-variables).

3. Initialize the root module and create a plan:

   ```bash
   cd environments/main
   mise exec -- tofu init
   mise exec -- tofu plan -out=plan.tfplan
   mise exec -- tofu show -json plan.tfplan > plan.json
   cd ../..
   ```

   `mise exec` loads `.mise.local.toml`, so OpenTofu gets the connection details and secrets.

4. Turn the plan into a spreadsheet:

   ```bash
   mise run plan:csv
   ```

5. Open `.reports/plan.csv` and filter the `change` column. Risky rows (`delete`, `replace`, `forget`) come
   first.

Before your first `tofu apply`, configure a real backend in `environments/main/versions.tf`.

## How-to guides

### Add a project

1. Create `data/projects/<folder path>/<KEY>.yaml`, e.g. `data/projects/payments/checkout/my-org_checkout.yaml`.
   For the fields, see [Project file](#project-file); for folders, [Folder tree](#folder-tree). Alternatively,
   open the GitHub issue form; a maintainer's `approved-request` label turns it into a pull request.
2. Plan and apply in each `environments/<env>` that should have the project:

   ```bash
   mise exec -- tofu plan -out=plan.tfplan
   mise exec -- tofu apply plan.tfplan
   ```

### Add a quality gate, quality profile or folder

1. Add the file (`data/quality_gates/<slug>.yaml`, `data/quality_profiles/<language>/<slug>.yaml`) or
   the folder (`data/projects/<folder path>/`).
2. Regenerate the schemas and the issue form dropdowns:

   ```bash
   mise run schemas
   ```

### Bind a project to a GitHub repository

A binding links a project to a repository, so SonarQube decorates its pull requests. Bindings need
Developer edition or higher. Nothing checks the edition: on Community Build, a binding fails the apply.

1. Make sure the GitHub integration is in `alm` in `modules/defaults/variables.tf`, managed or key-only. See
   [Add the GitHub integration](#add-the-github-integration).
2. Add a `binding` to the project file, or to a folder's `_defaults.yml` for every project below it:

   ```yaml
   binding:
     alm: my-github                  # key in modules/defaults/variables.tf (alm)
     repository: my-org/billing      # <org>/<repo>
     monorepo: false                 # true: several projects share the repository
     summary_comment_enabled: true   # optional
   ```

3. Plan and apply. The plan creates `sonarqube_github_binding.this[0]` in the project's module.

To change a binding, edit its fields. The plan may replace the binding, which changes only the link, not the
project. To remove a binding, delete the `binding` block; the project stays.

### Add the GitHub integration

The GitHub integration (SonarQube calls it a DevOps Platform integration; the API calls it ALM) is the
GitHub App registration that bindings point to. See
[GitHub integration and bindings](#github-integration-and-bindings).

1. Add the integration's key to the `default` in `alm` in `modules/defaults/variables.tf`: shared by every
   instance, since bindings name it. The key is the integration's key in SonarQube, the *Configuration name*
   under **Administration > DevOps Platform Integrations > GitHub**. It is case-sensitive:

   ```hcl
   variable "alm" {
     # ... type as it is
     default = {
       "my-github" = {}
     }
   }
   ```

   Each instance has its own GitHub App, so its details go in each environment's `overlay`. For
   `environments/main`, that's in `terraform.auto.tfvars.json`:

   ```json
   "overlay": {"alm": {"my-github": {"url": "https://api.github.com/", "app_id": "123456", "client_id": "Iv1.abc"}}}
   ```

   An environment that leaves them out fails the plan.

2. Set its secrets in `.mise.local.toml`, under the same key:

   ```toml
   TF_VAR_alm_secrets = '{"my-github": {"client_secret": "...", "private_key": "...", "webhook_secret": "..."}}'
   ```

3. Run `mise run schemas`, then plan and apply.

The provider can't import an integration. If the integration already exists in SonarQube, creating it fails:
delete it in SonarQube before the apply, or adopt it from an existing state with a `moved` block.

Each apply that creates or updates the integration sends its secrets to SonarQube. Placeholder secrets
replace the real ones and break pull request decoration until you apply the real values. A change of
`client_secret` or `private_key` replaces the integration (the provider treats them as force-new); a change
of `webhook_secret` alone updates it.

You can set `alm_secrets` in `environments/main/terraform.tfvars` (or `*.local.tfvars`, passed with
`-var-file`) instead; values there override `TF_VAR_alm_secrets`. Both are git-ignored.

To bind projects to an integration whose secrets you don't have, or that you want to keep as it is in
SonarQube, add it by key only, with no secrets:

```hcl
"my-github" = { managed = false }
```

OpenTofu then never creates, changes or deletes it, and bindings may name it; a binding's apply fails if
the integration doesn't exist in SonarQube. To manage it later, replace the entry with `{}` and give
`url`, `app_id` and `client_id` in the overlay (the create fails while it exists, as above). The reverse, `managed = false` on a managed
integration, deletes it in SonarQube unless you first run
`tofu state rm 'module.platform.sonarqube_alm_github.this["my-github"]'`.

### Sort out `_cleanup`, `_conflict` and `_unowned`

After the bootstrap, these folders hold the projects that need a decision. `.bootstrap/reports/config.md`
says why each project landed there.

- To keep a project, move its file into its `s<service_id>/` folder.
- To remove a project, follow [Delete a project](#delete-a-project).
- To decide many at once, fill in `.bootstrap/reports/projects.csv` and run
  `mise run project:cleanup -- .bootstrap/reports/projects.csv`.

### Move a project to another folder

Move its file to the other folder. The state address is the project key, so only what it inherits
changes: the defaults of its folders, and the folder applications and portfolios it is in. The same holds
for a whole folder.

### Add an application or portfolio for a folder

Add `_application.yml` (the projects below the folder) or `_portfolio.yml` (the folder applications below
it, and the projects below it that are in none of them) to the folder, then run `mise run schemas`:

```yaml
# data/projects/payments/checkout/_portfolio.yml
key: team-checkout
name: Team Checkout
description: Every project of team Checkout
```

A new project in the folder is in them on the next plan. For a view across folders, use
`data/applications/` or `data/portfolios/` instead.

### Rename a project key

Run the following command, or use the issue form with action `rename`:

```bash
mise run project:rename -- OLD_KEY NEW_KEY
```

The tool changes the file and its name, updates the applications and portfolios that list the key, and adds
a `moved` block to `modules/stack/moved.tf`. The provider renames the key in place; permissions, links and
associations attached to the project are recreated. For details, see
[tools/README.md](tools/README.md#projectrename).

### Delete a project

`sonarqube_project` has `prevent_destroy`, and OpenTofu can't `removed {}` a single module instance. So you
remove the project from the state, and it stays in SonarQube.

1. Delete the project file and its key in applications and portfolios. Alternatively, use the issue form
   with action `delete`.
2. Before the apply, in each environment, remove the project from the state:

   ```bash
   tofu -chdir=environments/<env> state rm 'module.stack.module.project["KEY"]'
   ```

3. Plan and apply.
4. Optional: delete the project in SonarQube.

To process many projects at once, use `mise run project:cleanup -- decisions.csv`. See
[tools/README.md](tools/README.md#projectcleanup).

### Find what could be deleted

```bash
mise run cleanup:candidates                    # unused gates and profiles, identical gates
mise run cleanup:candidates -- --usage FILE    # also stale projects and projects without a file
```

The tool writes `.reports/candidates.json`. It only suggests: check each candidate, then delete it by hand.
To keep a project, gate or profile off the list, add `cleanup_exempt: "<reason> until <YYYY-MM-DD>"` to its
file. For the rules and the `--usage` format, see [tools/README.md](tools/README.md#cleanupcandidates).

On GitHub, the `cleanup-scan` workflow runs this every Monday with `--usage`, and keeps one issue labelled
`cleanup-candidate` per candidate. It needs the repository variable `SONAR_HOST` and the secret
`SONAR_READ_TOKEN`, a token with *Administer System*. The workflow only reads SonarQube. To act on a
candidate, add the `approved-cleanup` label to its issue: the `cleanup-to-pr` workflow opens a pull request
that deletes it, or merges a duplicate gate into its `merge_into`. See
[tools/README.md](tools/README.md#approve_cleanup).

### Remove a user who leaves

Remove their `user_roles` entries in the same change that deactivates them. SonarQube drops a deactivated
user's grants, so otherwise the plan creates them again and the apply fails with `User with login '...' is
not found`.

### Add another environment

An environment is one root module per SonarQube instance, for example a test instance.
[environments/example](environments/example/README.md) shows every option once: an overlay of the
platform data (conventions included), extra projects, an override, and resources only that environment has.

1. Copy `environments/example` (or `environments/main`) to `environments/<env>`.
2. Give it its own backend in `versions.tf`, and its own secrets.
3. In its `main.tf`, keep only what differs: `overlay` on `module "defaults"` (at least this instance's
   own values: `sonar.core.serverBaseURL`, its `sonar.auth.*` settings and secured setting keys, its GitHub
   integration details), and `extra_projects_dirs`,
   `exclude_projects`, `project_overrides` on `module "data"`. Put resources only it has in their own
   `.tf` files next to `main.tf`; they may use the modules' outputs.

For what each option accepts, see [Environment options](#environment-options).

### Fix a plan that fails after a change in the UI

For some objects changed outside OpenTofu, the provider fails instead of planning a fix:

| Error | Cause | Fix |
|---|---|---|
| `No quality gate has been found for name X` | The gate was renamed in the UI. Gates are read by name. | Rename it back in the UI. |
| `Project 'X' not found` (reading an association) | The project was deleted in the UI. | `tofu state rm 'module.stack.module.project["X"]'`. The plan recreates the project, without its history. |
| `User with login 'X' is not found` | The user was deactivated. | Remove their `user_roles` entries. |
| `Insufficient privileges` reading a project just created | The token's user has no *Browse* on it. | Grant it, then `tofu untaint` the project. It exists, and a replace would hit `prevent_destroy`. |

### Stop managing built-in project links

Do this once, if an environment's state already manages links of a built-in type (`homepage`, `ci`,
`issue`, `scm`, `scm_dev`). SonarQube refuses to delete those links, so they must leave the state.

1. Remove them from the project files. `mise run check` names each one.
2. In each environment, plan to a file and remove the planned link deletes from the state. The links stay in
   SonarQube:

   ```bash
   tofu -chdir=environments/<env> plan -out=plan.tfplan
   tofu -chdir=environments/<env> show -json plan.tfplan > plan.json
   jq -r '.resource_changes[] | select(.type=="sonarqube_project_links" and .change.actions==["delete"]) | .address' plan.json \
     | xargs -d '\n' tofu -chdir=environments/<env> state rm
   ```

   This also stops managing custom links you removed in the same change, so make this change on its own.
3. Plan again. It shows no link changes.

### Review a plan

`mise run plan:csv` turns `environments/main/plan.json` into `.reports/plan.csv`, one row per resource, for a
spreadsheet. For the columns, see [tools/README.md](tools/README.md#plancsv). The repository has no graphical
view: `tofu graph -type=plan` draws the dependency graph, which is unreadable at thousands of resources.

## Reference

### Repository layout

| Path | Contents |
|---|---|
| `modules/defaults/variables.tf` | The platform data every instance shares: three typed variables, each with its value as the `default`. `conventions`: permission sets, standard groups (also the default permission template), standard tags, `project_key_pattern`. `instance`: global settings (`settings`, `multi_settings`, `field_settings`), new code period. `alm`: GitHub integration keys (`{}`; `url`, `app_id`, `client_id` in each environment's overlay), or `managed = false`. An instance's URL, `sonar.auth.*` settings and secured setting keys are in its environment's overlay. |
| `data/quality_gates/<slug>.yaml` | One gate per file (`-2`, `-3`, … when two names give the same slug). At most one has `is_default`; with none, the built-in default stays. |
| `data/quality_profiles/<language>/<slug>.yaml` | One profile per file: name, parent, default, editors. Its rules are tuned in the UI. |
| `data/applications/`, `data/portfolios/` | Applications (Developer edition or higher) and portfolios (Enterprise edition or higher). Applied as they are; on a lower edition the apply fails. |
| `data/projects/<folder path>/` | The folder tree: any depth, e.g. department / team / application. See [Folder tree](#folder-tree). |
| `data/projects/s<service_id>/` | The projects of one service, from the GitHub match at the bootstrap. `_defaults.yml` holds defaults for every project in the folder. |
| `data/projects/_cleanup/` | No analysis within `cleanup_after_days`, or never analyzed: candidates for deletion. |
| `data/projects/_conflict/` | Ambiguous GitHub match: one key, several repositories, or several keys (`FOO:pay`, `FOO_pay`) for one repository. Generated anyway; fix by hand (`.bootstrap/reports/match.md`). |
| `data/projects/_unowned/` | No GitHub repository matches the key, or the repository has no `service_id`. |
| `data/projects/_<name>/` | Folders starting with `_` (and what is below them) are not offered in the issue form. |
| `data/projects/<folder path>/<KEY>.yaml` | One project. File name: the key with `:` replaced by `_`, plus `__2`, `__3` when two keys give the same name. The key inside the file is what counts. |
| `schemas/` | Generated JSON Schemas and issue form dropdowns (`mise run schemas`). |
| `environments/<env>/` | One root module per SonarQube instance: backend, secrets, overlay ([environments/main](environments/main/README.md); [environments/example](environments/example/README.md) shows every option). |
| `modules/defaults` | No provider, no resources. The platform data (`conventions`, `instance`, `alm`: typed variables whose `default` is the data) and the environment's `overlay` (`variables.tf`), the merge (`locals.tf`), one output per value. |
| `modules/platform` | The checks of the platform data, the template name and the secrets (`variables.tf`), the instance-wide resources (`main.tf`: default permission template, global and secured settings, new code period, GitHub integrations). Outputs `alm_keys`. |
| `modules/data` | No provider, no resources. Reads the data files (`data/`) and `var.folders`, and outputs what they set, checked: `quality.tf` (gates, profiles), `folders.tf` (the folder tree: defaults, applications, portfolios per folder path), `projects.tf` (precedence down the tree, extra folders, excludes, overrides; gate and profile slugs to names), `views.tf` (applications and portfolios from their files and from folders), `outputs.tf`. |
| `modules/stack` | The content, one file per stage: `quality.tf` (gates, profiles), `projects.tf` (the conventions applied: standard groups and tags, permission sets into permissions; then one `module.project` per key), `views.tf` (applications, portfolios), `outputs.tf`. Takes `conventions`, `alm` (`modules/defaults` outputs, checked against the projects in `variables.tf`) and `quality`, `projects`, `views` (`modules/data` outputs); called with `depends_on = [module.platform]`. `moved.tf` holds key renames. |
| `modules/project` | One project from its resolved config: tags, settings, permissions, gate, profiles, links, main branch, new code period, GitHub binding. |
| `tools/` | Day-to-day helpers ([tools/README.md](tools/README.md)). |
| `bootstrap/` | One-time bootstrap from an existing instance, including `bootstrap.yaml`. Delete it when done ([bootstrap/README.md](bootstrap/README.md)). |
| `.github/` | Issue form, issue-to-PR workflow, CI validation. |

The platform data is the `default` of a typed variable, HCL with literal values only: `tools/schemas.py`
reads it, and an expression fails. Keep `default` the variable's last attribute: the bootstrap rewrites it
there. Until the first `generate`, the defaults and `data/` hold an empty skeleton, so CI can validate. Gates, profiles, views and projects are YAML, for the issue form.
Every module directory has `main.tf`, `locals.tf`, `variables.tf` and `outputs.tf`.

### Project file

```yaml
# data/projects/s4711/my-org_billing.yaml
key: my-org:billing          # required
name: Billing Service        # required; set at creation only
sof_code: SOF-12             # tag sof-sof-12
service_id: "4711"           # tag service-4711
quality_gate: strict         # slug = file name in data/quality_gates/
quality_profiles: { java: my-java }
tags: [pci]
group_roles: { Team Search: reader }   # group => permission set (modules/defaults/variables.tf (conventions))
user_roles: { ci-billing: scanner }    # lower-case logins only
exclude_standard_groups: []
settings: { sonar.dbcleaner.daysBeforeDeletingClosedIssues: "90" }
multi_settings: { sonar.exclusions: ["**/generated/**", "**/*.min.js"] }
field_settings:
  sonar.issue.ignore.multicriteria: [{ ruleKey: "java:S1135", resourceKey: "**/legacy/**" }]
links: { Runbook: https://wiki.example.com/billing }   # no built-in types
main_branch: master
new_code_period: { type: NUMBER_OF_DAYS, value: "14" }
binding: { alm: my-github, repository: my-org/billing }   # key in modules/defaults/variables.tf (alm)
cleanup_exempt: "kept for the audit until 2027-06-30"     # ignored by OpenTofu
```

A folder's `_defaults.yml` takes the same fields except `key`, `name`, `sof_code`, `service_id` and
`cleanup_exempt`. The schemas in `schemas/` are the complete definition.

### Folder tree

`data/projects/` is a tree of folders of any depth, for example department / team / application. A
folder's meaning comes from the files in it, not from its depth:

```
data/projects/
  payments/
    _defaults.yml           # inherited by every project below payments/
    _portfolio.yml          # a portfolio of what is below payments/
    checkout/
      _defaults.yml
      web/
        _application.yml    # an application of the projects below web/
        my-org_checkout-ui.yaml
      my-org_checkout-tools.yaml
```

| File | Fields | Effect |
|---|---|---|
| `_defaults.yml` | Those of a project file, except `key`, `name`, `sof_code`, `service_id`, `cleanup_exempt` | Inherited by every project below the folder, outermost folder first (see [Precedence](#precedence)). |
| `_application.yml` | `key`, `name`, `description`, `visibility`, `tags` | An application of every project below the folder. Developer edition or higher. |
| `_portfolio.yml` | `key`, `name`, `description`, `visibility` | A portfolio of the folder applications below the folder, and of the projects below it that are in none of them. Enterprise edition or higher. A folder portfolio inside another one fails the plan: the provider has no sub-portfolios. |

Application and portfolio keys are unique among projects, applications and portfolios, folder ones and
those in `data/applications/` and `data/portfolios/`; a clash fails the plan. The state address of a project
or view is its key, never its folder, so moving files or folders replaces nothing.

`extra_projects_dirs` and the environment option `folders` join the same tree: a folder path means the same
folder in each. `folders` defines folders in HCL instead of files, one object per folder with its `path`
and, optionally, `defaults`, `application`, `portfolio` (the fields of the files above) and `projects`
(key => the fields of a project file). `environments/example` shows one. The tools (schemas, issue form,
rename, cleanup) only read files: a project defined in HCL is edited by hand.

### Environment variables

Connection details and secrets are environment variables in `.mise.local.toml`. That file is git-ignored,
and mise loads it for every `mise run` and `mise exec`. The template is `.mise.local.toml.example`.

| Variable | Required | Value |
|---|---|---|
| `SONAR_HOST` | Yes | URL of the SonarQube instance. Used by the bootstrap fetch and by OpenTofu. |
| `SONAR_TOKEN` | Yes | User token of an admin, not an analysis token: *Administer System*, plus *Browse* on every project, including new ones. The default template must grant *Browse* to a group of the token's user, and no other template's key pattern may match. |
| `TF_VAR_sonar_host`, `TF_VAR_sonar_token` | Yes | Keep as in the example: `"{{ env.SONAR_HOST }}"`, `"{{ env.SONAR_TOKEN }}"`. |
| `GH_TOKEN` | No | Read access to the orgs' custom properties, for the bootstrap fetch. Default: your `gh auth login`. For GitHub Enterprise Server, use `GH_ENTERPRISE_TOKEN`. |
| `TF_VAR_secured_settings` | Once the environment's overlay lists `instance.secured_settings` | JSON map `{"<key>.secured": "<value>"}`. The API never returns these values. |
| `TF_VAR_alm_secrets` | Once `alm` in `modules/defaults/variables.tf` has integrations | JSON `{"<alm key>": {"client_secret": "…", "private_key": "…", "webhook_secret": "…"}}`. `webhook_secret` is optional. |

After a bootstrap, `.bootstrap/reports/config.md` lists exactly which secret keys the generated data needs.
CI needs none of them: `check`, `validate` and `tools:test` run without SonarQube.

### Environment options

Options in `environments/<env>/main.tf`: `overlay` of `module "defaults"`, the others of `module "data"`.

| Option | Effect |
|---|---|
| `overlay.conventions`, `overlay.instance`, `overlay.alm` | Merged over the shared platform data in `modules/defaults/variables.tf`. Maps merge per key, lists and scalars replace, `null` removes. `environments/main` passes `var.overlay` (`terraform.auto.tfvars.json`). |
| `extra_projects_dirs` | More project trees, laid out like `data/projects/` and joining its folder paths (a project in `<dir>/payments/` inherits `data/projects/payments/_defaults.yml`). A key, or a folder file, in both fails the plan. |
| `folders` | Folders in HCL instead of files, joining the same tree: `path`, and optionally `defaults`, `application`, `portfolio`, `projects`. See [Folder tree](#folder-tree). |
| `exclude_projects` | Keys not managed in this environment. They also leave its applications and portfolios. Excluding a project the environment already manages needs the `state rm` from [Delete a project](#delete-a-project). |
| `project_overrides` | Per key, fields that win over the project file. An unknown key, or a field a project file can't have, fails the plan. |

CI validates every tracked `environments/*/`, and the project schemas also check `environments/<env>/projects/`.

### Checks

| Command | What it runs |
|---|---|
| `mise run check` | pre-commit: schemas, generated files up to date, ruff, mypy, `tofu fmt`, `tofu validate` per environment, `tofu test` of the modules (a mock provider where a module has resources). It also fails on a file under `data/projects/` or `data/` that OpenTofu wouldn't read, such as a `.yml` project file or a folder nested too deep. |
| `mise run tools:test` | Every `test_*.py`. |

CI runs both.

### Limits

- **DevOps platforms.** Only GitHub is supported. The provider can't import a GitHub integration, so the
  bootstrap's `manage_alm` defaults to `false`: the integration is written key-only (unmanaged) and its
  bindings are managed, until you
  [manage it](bootstrap/README.md#manage-the-github-integration-and-bindings).
- **Permission templates.** Only the default project permission template is modelled. The bootstrap's
  `config.md` lists everything else that stays unmanaged.
- **Web API v2.** The provider uses the v1 Web API, so what only v2 can set can't be managed, and the schemas
  refuse it: the permission `architectureadmin` (listed, never granted) and the setting
  `sonar.multi-quality-mode.enabled` (MQR mode).
- **Upper-case logins.** Project grants to logins with upper-case letters (`user_roles`) are refused.
  Provider 0.16.30 creates them but can't read them back, so every apply would fail. Grant through a group.
- **Built-in link types.** Project links named like a built-in type (`homepage`, `ci`, `issue`, `scm`,
  `scm_dev`, any case) are refused by the schema and the plan. SonarQube types a link by its lower-cased
  name and refuses to delete these types (`Provided link cannot be deleted`), so deleting the project or the
  link would fail the apply. The scanner sets them (`sonar.links.*`). See
  [Stop managing built-in project links](#stop-managing-built-in-project-links).
- **Project names.** A project's `name` is set at creation only. Provider 0.16.30 would replace the
  project, which `prevent_destroy` refuses, so later changes in its file are ignored. Rename it in the UI.
- **Quality profiles.** A profile is never replaced. Provider 0.16.30 replaces on a `name`, `language` or
  `is_default` change, and a replace deletes its UI-tuned rules and every profile inheriting from it. So
  `parent` and `is_default` are set at creation only (move the default in the UI), and a changed `name` stops
  the plan (rename in the UI first, then in its file). To stop managing a profile, `tofu state rm` it before
  you delete its file.

## Explanation

### How the pieces fit

The data files describe what should exist. `environments/<env>` is the root module OpenTofu runs. It calls
four modules, top to bottom:

1. `modules/defaults` holds the platform data (`conventions`, `instance`, `alm` in `variables.tf`: typed
   variables whose defaults are the data) and applies the environment's `overlay` (`locals.tf`). It has no
   provider and no resources. Environment resources that need the platform data use its outputs.
2. `modules/platform` checks that data and creates the instance-wide resources (`main.tf`). Groups the
   template grants must wait for go in its `after` input.
3. `modules/data` reads the data files (`data/`) and the folders given in HCL (`folders`), applies the
   environment's project options (extra folders, excludes, overrides) and the precedence down the folder
   tree: only what the files set, gate and profile slugs as names, and the applications and portfolios of
   folders. It checks the data and has no provider and no resources.
4. `modules/stack` gets the conventions from `modules/defaults` and the data, one typed variable per
   domain. It applies the conventions to each project (standard groups and tags, permission sets into
   permissions; checked in `variables.tf`) and creates the content, one file per stage: the gates and
   profiles (`quality.tf`), then the projects (`projects.tf`, one `modules/project` each), then the
   applications and portfolios (`views.tf`). The environment calls
   it with `depends_on = [module.platform]`, so new projects get the template's grants and bindings find
   their integration; the projects also wait for the gates and profiles. Any value of the same shape can replace a `module.defaults` or `module.data`
   output, one domain at a time.

Nothing checks the SonarQube edition: what the data files contain is applied. Applications and bindings
need Developer edition or higher, portfolios Enterprise or higher; on a lower edition, their apply fails.

Resources only one environment has go in plain `.tf` files in `environments/<env>/`, next to
`module "stack"`. The outputs of `module "stack"` (`projects`, `projects_resolved`, `quality_gate_names`, `quality_profile_names`)
`module "defaults"` (`conventions`, `instance`, `alm`) and `module "platform"` (`alm_keys`) give them the keys and
names to refer to.

Groups and users are never created. They exist in SonarQube (local, AD or SCIM), and the data refers to them
by name.

### Precedence

A project's final configuration is built in this order, later wins: the conventions (`modules/stack`), the
`_defaults.yml` of each folder above the project from the outermost one in, the project file, the
environment's `project_overrides` (`modules/data`).

- **Maps** (`group_roles`, `settings`, `multi_settings`, …) merge key by key.
- **Scalars** (`visibility`, `quality_gate`, …): the last layer that sets one wins; `null` unsets it.
- **Tags** and `exclude_standard_groups` are the union of every layer, so an inner layer can't remove one.
  Tags: `standard_tags`, the folders', the project's, and the ones derived from `sof_code` and `service_id`;
  all lower-cased, and characters SonarQube rejects become `-`.
- **Standard groups** from `conventions` in `modules/defaults/variables.tf` are on every project, unless the project lists them in
  `exclude_standard_groups`.

`environments/main` outputs `projects_resolved` (`module.stack`), the final configuration of each project.

### GitHub integration and bindings

SonarQube calls the link to GitHub, GitLab, Azure DevOps or Bitbucket a *DevOps Platform integration*. Its
API and the provider use the older name ALM (Application Lifecycle Management), as in `sonarqube_alm_github`
and `alm` in `modules/defaults/variables.tf`. The integration enables pull request decoration, importing repositories as projects,
and GitHub login.

It has two parts:

- **The integration**, in `alm` in `modules/defaults/variables.tf`: one GitHub App registration, with secrets from
  `TF_VAR_alm_secrets`, or a key-only entry for one OpenTofu leaves alone. Its key is the name bindings
  refer to.
- **Bindings**, in project files: each links one project to one repository through that key.

The provider can't import an integration, and the API never returns its secrets. So OpenTofu can only
create an integration, and every create or update writes the secrets you give it.

### What is not managed, and why

- **Rules in quality profiles, and custom rules.** OpenTofu creates a profile, which starts with its
  parent's rules. Admins and the profile's `editors` tune its rules in the UI. A real profile holds
  hundreds of activations that break on SonarQube upgrades (deprecated, removed or re-keyed rules), and the
  UI shows rule docs, comparison and a changelog.
- **Gate editors.** Gates are code, so the next apply would revert a UI edit by an editor.
- **Plugins.** They are part of the server deployment (image, Helm chart), and installing one needs a
  restart.
