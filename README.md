# SonarQube configuration as code

This repository manages SonarQube with OpenTofu and the
[`jdamata/sonarqube`](https://registry.terraform.io/providers/jdamata/sonarqube) provider. Four folders have
separate jobs:

- `platform/` says **what everyone shares**: gates, profiles, permission templates and settings. Values only, no
  resources, nothing about one environment, no secrets.
- `teams/` says **who has which projects**: values in `teams/<team>/data/`, and a folder of code for each project that
  needs more.
- `modules/` says **how it is built**: resources and variable types only, no values.
- `environments/` says **where it goes**: root modules that read `platform/` and `teams/` and pass the values
  to `modules/`.

The values and `modules/` never refer to each other. Each environment is one root module with one state:
`environments/test` today.

A project is one JSON file. You create, change and remove a project by editing files in a pull request. CI shows the
plan of the pull request and applies the change after the merge ([CI](#ci)).

| You want to | Read |
|---|---|
| Add, change, move or remove a project | [Add a project](#add-a-project), [Change or move a project](#change-or-move-a-project), [Remove a project](#remove-a-project) |
| Add a team | [Add a team folder](#add-a-team-folder) |
| Handle a project without an owner, or one to delete | [Sort out unowned and cleanup projects](#sort-out-unowned-and-cleanup-projects) |
| Change a gate, profile, permission template or setting | [Change the platform data](#change-the-platform-data) |
| Manage a GitHub integration | [Manage a GitHub integration](#manage-a-github-integration) |
| Start by hand, or write the platform or a project in HCL | [teams/README.md](teams/README.md) |
| Fill the repository from an existing instance | [bootstrap/README.md](bootstrap/README.md) | <!-- dev-only -->
| Plan and apply, create prod, propagate projects to prod, refresh test | [environments/README.md](environments/README.md) |
| Look up a file, an attribute, a variable or a limit | [Reference](#reference) |
| Understand the design | [Explanation](#explanation) |

## Tutorial: plan the test environment

You connect the repository to the test instance and read what OpenTofu would change. Nothing changes in
SonarQube: you stop before `apply`.

If `teams/` holds no project yet, [onboard by hand](teams/README.md) first. It ends with this plan.
The [bootstrap tutorial](bootstrap/README.md#tutorial-bootstrap-the-test-instance) fills the folders from an existing instance. <!-- dev-only -->

1. Install [mise](https://mise.jdx.dev) and run `mise install`. It installs the tools of `mise.toml`.
2. Get a user token of an admin of the test instance: *Administer System*, plus *Browse* on every project.
3. Copy `.mise.local.toml.example` to `.mise.local.toml` and set its values. The file is
   git-ignored. mise loads it in a shell with mise activated, and for every `mise exec`.
4. Set the URL of the test instance as the default of `sonar_host` in `environments/test/variables.tf`, and your
   state backend in `environments/test/backend.tf`.
5. Plan:

   ```bash
   scripts/plan test
   ```

The plan ends with a line such as `Plan: 12 to import, 30 to add, 2 to change, 0 to destroy`. To apply, see
[Plan and apply](environments/README.md#plan-and-apply).

## How-to guides

### Add a project

1. Create `teams/<team>/data/generated/<name>.json`. The file name is free; the `key` inside is the project key.

   ```json
   {
     "key": "acme:billing",
     "name": "Billing",
     "gate": "Strict",
     "profiles": { "java": "Team Java" },
     "alm": "github",
     "repo": "acme/billing"
   }
   ```

   Only `key` and `name` are required ([Project file](#project-file)).
2. Run `scripts/check teams`. A misspelled attribute, a key that another team holds, or a gate or profile that
   `platform/` does not have fails here. Before the commit, run all of `scripts/check`.
   Run `scripts/test` too. <!-- dev-only -->
3. Open a pull request. After the merge, CI applies it in every environment.

An entry that needs a loop or a computed value goes in the team's `custom.tf` instead: a map from project key to
the same attributes, without `key`. An entry of `custom.tf` wins over a file with the same key.

A project that needs more than the attributes of a [project file](#project-file) gets a folder `teams/<team>/<project>/`
([A project that uses the modules directly](teams/README.md#6-a-project-that-uses-the-modules-directly)).

### Change or move a project

- **Change:** edit the file. `name` is set at creation only ([Limits](#limits)). An edited `key` is a new, empty project: see
  *Change the key* below.
- **Move to another team:** `git mv` the file to the other team's `generated/` folder. A folder path is never
  part of a resource address, so nothing is replaced: the plan changes the tag `team-<team>` only. An environment that
  does not manage the other team forgets the project ([Bring teams to prod one at a time](environments/README.md#bring-teams-to-prod-one-at-a-time)).
- **Stop managing its gate, a profile or its binding:** remove the attribute. The plan forgets it, and SonarQube
  keeps what it has ([What leaving the data means](#what-leaving-the-data-means)).
- **Change the key:** the provider renames it in SonarQube, and the project keeps its history. Do not rename it there yourself,
  except in an environment that does not manage the project yet (`managed`): there the block does nothing, so rename the key
  in SonarQube (*Project Settings > Update Key*). Else that environment later creates an empty project under the new key.
  1. In one change, write the new key in the file and wherever `applications.json`, `portfolios.json`,
     `platform/gate_exceptions.json` or an `adopt.auto.tfvars.json` lists the old one, and add this to
     `environments/<env>/moves.tf` of every environment:

     ```hcl
     moved {
       from = module.project["<old key>"]
       to   = module.project["<new key>"]
     }
     ```

  2. The plan updates the project in place. It assigns the gate, the profiles and the rest again, and replaces the
     webhooks and links: only these are `to destroy`. From that apply on, the scanners must use the new key.
  3. Delete the block when every environment has applied it.

  An application or portfolio that lists the project may fail in that apply, because SonarQube has the new key there already
  (not tried: Community edition has neither). Plan and apply again.

### Set defaults for a team

`teams/<team>/data/defaults.json` holds attributes that every project of the team has, unless it says otherwise:

```json
{ "gate": "Strict", "tags": ["payments"] }
```

- A project that names an attribute has its own value only: `"tags": ["java"]` replaces the tags of the team.
- `null` in a project stands for the usual value: `"gate": null` is a project without a gate of its own.
- A change of the file changes every project that says nothing. Read the plan.
- A project that moves to another team gets the defaults of that team.

### Remove a project

OpenTofu never deletes a project, because that would delete its analysis history: `modules/project`
has `destroy = false`. A project that leaves the data is forgotten: it stays in SonarQube with its gate, profiles and binding.

1. Delete the project's file (or its `custom.tf` entry), and its key in `applications.json` and `portfolios.json`.
2. Plan each environment. The plan ends with a line such as
   `Plan: 0 to add, 0 to change, 0 to destroy, 8 to forget`: the project and each of its associations. Apply it.
3. Optional: delete the project in SonarQube.

The key may stay in `adopt.auto.tfvars.json`: a key without a file is ignored. When the file comes back, the plan
imports the project again.

### Add a team folder

1. Copy the template: `cp -R teams/_template teams/<team>`. A team name takes lower-case letters, digits and `-`,
   and starts with a letter. `generated` and `for` are not team names.
2. Register it in `teams/teams.tf`: one `module` block, and one line in `local.teams`. Write `-` as `_` in the module
   name: `module "team_a"` for `teams/team-a`.

   ```hcl
   module "payments" {
     source = "./payments/data"
   }

   locals {
     teams = {
       cleanup  = module.cleanup.projects
       payments = module.payments.projects
       unowned  = module.unowned.projects
     }
   }
   ```

3. Plan with `scripts/plan <env>`. Before a `tofu` command of your own, run `tofu init` again in the root module: a new
   team folder is a new module.

The plan fails when a folder is not registered or a registered folder is missing. Every project of the team gets
the tag `team-<team>`, and the team gets a portfolio `team-<team>` that selects by that tag
([Team portfolios](#team-portfolios)).
The bootstrap does steps 1 and 2 for a team folder it creates. <!-- dev-only -->

### Sort out unowned and cleanup projects

Two team folders are not teams. They work like any other: their projects are managed, and get the tag `team-unowned`
or `team-cleanup` and that team's portfolio, so SonarQube can list them.

| Folder | For |
|---|---|
| `teams/unowned/` | Projects that no team claims yet. |
| `teams/cleanup/` | Projects that are to be deleted, until somebody confirms it. |

- **A team claims a project:** `git mv teams/unowned/data/generated/<name>.json teams/<team>/data/generated/`.
- **Propose a project for deletion:** `git mv` its file to `teams/cleanup/data/generated/`. The plan changes its team
  tag only.
- **Keep it after all:** move the file back.
- **Delete it:** [Remove a project](#remove-a-project), in that order. While its file exists, the next apply creates a
  project again that was deleted in SonarQube.

Nothing sorts projects into these folders, and nothing in `cleanup` is deleted by itself.
The bootstrap puts projects into `unowned` with `--team unowned`. <!-- dev-only -->

### Change the platform data

Quality gates, quality profiles, permission templates and global settings are JSON files in
`platform/generated/` ([Platform data files](#platform-data-files)). Edit the file, run `scripts/check`, open a
pull request. After the merge, CI applies it in every environment.

- **Add a gate or profile, then use it:** one pull request and one apply are enough: gates and profiles are
  built before the projects.
- **Change the rules of a profile:** [Change the rules of a quality profile](#change-the-rules-of-a-quality-profile).
- **Retire a gate:** two changes, each applied. First give its projects another gate. Then delete the gate.
  Removing `gate` from a project is not enough: the project then stays on the gate in SonarQube
  ([What leaving the data means](#what-leaving-the-data-means)).
- **Retire or rename a quality profile:** [Retire or rename a quality profile](#retire-or-rename-a-quality-profile).
- **A value for one environment only:** [Override a value in one environment](environments/README.md#override-a-value-in-one-environment).
- **A secured setting:** add its key to `secured_settings` in `settings.json`, and its value to
  `TF_VAR_secured_setting_values` in every environment ([Environment variables](#environment-variables)).

### A gate like another

A gate that differs a little from another one names it in `like`, and holds only what differs. `null` leaves a condition out:

```json
{
  "Standard": { "is_default": true, "conditions": { "new_coverage": { "op": "LT", "threshold": "80" }, "new_violations": { "op": "GT", "threshold": "0" } } },
  "Payments strict": { "like": "Standard", "conditions": { "new_coverage": { "op": "LT", "threshold": "90" } } },
  "No coverage": { "like": "Standard", "conditions": { "new_coverage": null } }
}
```

When `Standard` changes, the others follow. A gate can be like one that has all its conditions itself, not like a gate that has a
`like` of its own.
<!-- dev-only:start -->
The bootstrap knows no `like`: it writes every condition again. Run `gates` with names to leave these gates alone.
<!-- dev-only:end -->

### Allow a project another gate for a while

`platform/gate_exceptions.json` belongs to the platform team. Until the end of the day `until` (UTC), the project has this gate:

```json
[{ "project": "payments:api", "gate": "No coverage", "until": "2027-06-30", "why": "The tests are being migrated, PAY-1432" }]
```

- The exception ends with the first apply after that day, not by itself. Then the project has its own gate again, or the
  default one.
- Leave the entry in the file until that apply has run. When you take it out before, a project without a gate of its own keeps
  the exception's gate.
- The default gate must be in the data (`is_default`). With a built-in default gate, give the project a `gate` of its own.

### Change the rules of a quality profile

`quality_profiles.json` holds each profile relative to its parent, `parent` for another profile of the data and
`built_in_parent` for one of SonarQube's own:

```json
{
  "java": {
    "Team Java": {
      "built_in_parent": "Sonar way",
      "activate": {
        "java:S100": { "severity": "MAJOR", "params": { "format": "^[a-z]+$" } },
        "java:S1135": {}
      },
      "deactivate": ["java:S125"]
    }
  }
}
```

- `activate`: the rules the profile switches on or changes. Write `severity` or a param only where it differs
  from what the profile would get without it: the parent's value when the parent has the rule, else the rule's
  default. `{}` means exactly that, but a rule that someone switched on in SonarQube before keeps its severity.
- `deactivate`: rules of the parent that the profile switches off.

Edit the file, run `scripts/check`, and apply. What to expect:

- **A change in a profile that others inherit from applies their rules again.** SonarQube copies a rule change of
  a parent to its children, so the plan replaces every rule of the children and grandchildren, parent first. On
  one changed severity in a profile with a child and a grandchild, the plan was `26 to add, 2 to change, 26 to
  destroy`. For a moment during the apply, a rule is off in such a profile.
- **A rule taken out of `deactivate`** is inherited again. If the parent does not have the rule, the provider
  switches it on in the profile, and no plan shows it: list only rules that the parent has active.
- **A rule taken out of `activate`** is switched off in that profile, also when the parent has it. To inherit it
  again, use *Revert to Parent Definition* in SonarQube.
- **A rule changed in the UI is not seen.** The provider reads no rule back: a plan shows `No changes`.
  Compare the profile in SonarQube with the file.
  A new bootstrap shows the difference as a diff of the file ([Refresh the platform data](bootstrap/README.md#refresh-the-platform-data)). <!-- dev-only -->

### Retire or rename a quality profile

An apply never deletes a profile: one that leaves the data is forgotten and stays in SonarQube. Its rules and its
editor grants are not forgotten: the plan switches the rules off and takes the grants away.

To retire a profile:

1. Give its projects another profile, or remove the language from their `profiles`, and apply in each
   environment. A project whose attribute was only removed stays on the profile in SonarQube until step 3.
   Give its children another parent, in SonarQube and in the data: they would lose the rules that they inherit. The plan
   fails while a `parent` names a profile that the data lacks.
2. Delete the profile from `quality_profiles.json` and apply.
3. Delete the profile in SonarQube. SonarQube deletes the profiles that inherit from it too: retire those first.

To rename a profile (run on an instance, with 290 projects that used the profile):

1. Rename it in SonarQube, in each environment. Its projects and its children stay with it.
2. In one change, rename it in `quality_profiles.json`, in every `parent` that names it and in every project
   file that names it.
3. In the same change, rename its entry in `environments/<env>/adopt.auto.tfvars.json`, and add this to
   `environments/<env>/moves.tf` of every environment. The number is the depth of the profile: 0, or 1 when its `parent` is in
   the data, 2 when that one has such a parent too:

   ```hcl
   moved {
     from = module.quality_profiles.sonarqube_qualityprofile.this["<language>/<old name>"]
     to   = module.quality_profiles.sonarqube_qualityprofile.this["<language>/<new name>"]
   }

   moved {
     from = module.quality_profiles.module.rules_depth_0["<language>/<old name>"]
     to   = module.quality_profiles.module.rules_depth_0["<language>/<new name>"]
   }
   ```

4. Only when it has `editors`: forget the grants in each environment, because the provider looks them up by the old name:

   ```bash
   cd environments/<env>
   tofu state list | grep -F '"<language>/<old name>/' > old-addresses.txt
   xargs -d '\n' tofu state rm < old-addresses.txt
   ```

   Each `state rm` leaves the state from before in `*.backup`, with its secrets. Delete these files after step 5.
5. Plan: the profile and its rules `has moved`, `to add` every editor grant and the profile association of each project that
   names it, `0 to destroy`. Apply it; the next plan shows `No changes`. Then delete the blocks.

### Team portfolios

Portfolios need Enterprise edition. `teams/` offers one portfolio per team as its output
`team_portfolios`, and `environments/<env>/locals.tf` decides whether the environment takes them:

```hcl
locals {
  portfolios = merge(module.projects_data.team_portfolios, module.projects_data.portfolios)
}
```

For an instance below Enterprise edition, write `portfolios = {}`. Without that change, the first apply
fails on the first portfolio.

### Manage a GitHub integration

Integration details differ per environment, so they are in the root module, not in `platform/`. In
`environments/<env>/locals.tf`:

```hcl
locals {
  github_integrations = {
    github = {
      url       = "https://api.github.com"
      app_id    = "12345"
      client_id = "Iv1.0123456789abcdef"
    }
  }
}
```

Give its secrets in `TF_VAR_github_secrets`. Declare the same keys in every environment, each with the details of
that environment's own GitHub app. Then a project's `alm` is valid everywhere, bindings survive a database clone,
and the test plan after a [refresh](environments/README.md#refresh-test-from-prod) changes the integration to the
test app and does not destroy it.

`scripts/check tofu-test` needs each key in `github_secrets` of `environments/<env>/tests/test.tftest.hcl` too. <!-- dev-only -->

The provider cannot import a GitHub integration. An integration that exists already is not listed here: projects
still name its key in `alm`, and OpenTofu manages their bindings. To manage the integration itself, delete it in
SonarQube during a maintenance window, add it here and apply: that creates the integration and restores the
bindings.

<!-- dev-only:start -->
### Export a clean copy

```bash
./export ../sonarqube-config
```

It writes the last commit to a new or empty folder, for use outside this workspace: without the bootstrap, the tests,
the agent rules, `docs/` and itself. The copy has no git history. Run it on the branch you want to copy.

- A file that must not be in the copy gets an `export-ignore` line in `.gitattributes`.
- A line that must not be in the copy ends in a `dev-only` comment. A longer part goes between `dev-only:start` and
  `dev-only:end`. Write the rest so that it reads well without those lines.
- `tests/test_export.py` fails on a new file nobody decided about, on words such as the name of the bootstrap, on a broken
  link, and when `scripts/check` fails in the copy.
<!-- dev-only:end -->

### Fix a plan that fails after a change in the UI

| Error | Cause | Fix |
|---|---|---|
| `No quality gate has been found for name X` | The gate was renamed in the UI. Gates are read by name. | Rename it back in the UI. |
| The plan creates a project that the data has had for long | The project was deleted in the UI. The provider drops it from the state without an error. | To let it go: [Remove a project](#remove-a-project), step 1. To get an empty project back: apply. |
| `Cannot import non-existent remote object` | A key of the adopt file is in the data but no longer on the instance. | Remove the key from `adopt.auto.tfvars.json` of that environment. |
| `Could not create Project with key: "X". A similar key already exists` | The project exists on the instance and its key is missing from the adopt file. | Add the key to `projects` in `adopt.auto.tfvars.json` of that environment ([Adopt files](#adopt-files)). |
| `Insufficient privileges` reading a project just created | The token's user has no *Browse* on it. | Grant it. The default permission template must grant *Browse* to a group of the token's user. |
| `Project 'X' not found` or `Quality Profile … does not exist`, reading an association or an editor grant | The project key or the profile was renamed in the UI. The provider cannot read what the state holds under the old name. | A key: rename it back in the UI, then [change the key](#change-or-move-a-project) in the data. A profile: [rename it in the data too](#retire-or-rename-a-quality-profile). |

`mise run bootstrap -- projects X --env <env> --adopt-only` adds a missing key too, and `all` in place of `projects X` writes the whole adopt file again. <!-- dev-only -->

## Reference

### Repository layout

| Path | What it holds |
|---|---|
| `platform/` | The platform values: one-line `.tf` loaders, the JSON files in `generated/`, `like` of the gates (`like.tf`), and the check of the attributes (`attributes.tf`). |
| `teams/` | `README.md`: how to onboard by hand, and the ways to write a project. The `.tf` files gather the projects of every team: `teams.tf` (the team registry), `main.tf` (adds team and team tag, checks duplicates and references), `generated/portfolios.json`, `generated/applications.json`. |
| `teams/<team>/data/` | `generated/*.json` (one project each), `custom.tf` (hand-written entries, empty by default), `defaults.json` (optional: [Set defaults for a team](#set-defaults-for-a-team)), `outputs.tf` (the loader). |
| `teams/<team>/<project>/` | Optional: one project as code, with calls of `modules/` and resources of its own. Called from `teams.tf` of each root module. |
| `teams/unowned/`, `teams/cleanup/` | Projects without an owner, and projects to delete ([Sort out unowned and cleanup projects](#sort-out-unowned-and-cleanup-projects)). |
| `teams/_schema/` | The type of a project and its checks. `teams/main.tf` passes the projects of every team through it. |
| `teams/_template/` | The team folder to copy. |
| `modules/platform/` | Gates, permission templates, settings, GitHub integrations: one `.tf` file each. |
| `modules/quality_profiles/` | The profiles and their editors (`main.tf`), and their rules by inheritance depth (`rules.tf`, with the nested module `modules/rules` for the rules of one profile). |
| `modules/project/` | One project with its gate association, profile associations, GitHub binding, webhooks, links, access and new code definition. Called with `for_each`, with one variable per attribute. |
| `modules/application/`, `modules/portfolio/` | One application, one portfolio. Called with `for_each`, after the projects, with one variable per attribute. |
| `environments/test/` | The root module of the test environment: one state ([environments/README.md](environments/README.md)). |
| `bootstrap/` | The one-time, read-only export from an existing instance ([bootstrap/README.md](bootstrap/README.md)). | <!-- dev-only -->
| `scripts/` | `check` ([Checks](#checks)), `plan`, `apply` and `docker-run` ([Scripts](#scripts)), and `functions.sh`, which every script sources. |
| `scripts/test` | pytest ([Checks](#checks)). | <!-- dev-only -->
| `export` | Writes a clean copy for use elsewhere ([Export a clean copy](#export-a-clean-copy)). | <!-- dev-only -->
| `tests/` | pytest: the data aggregator on a temporary copy, the docs' links, the `.tf` style, the two copies of the project attributes and that the root modules pass each one on, the files the environments share. | <!-- dev-only -->
| `docs/` | `BACKLOG.md`, `DECISIONS.md`, `badges/`, `work/`. | <!-- dev-only -->
| `README.md` | This file. |
| `AGENTS.md`, `CLAUDE.md` | The rules for agents. | <!-- dev-only -->
| `CODEOWNERS` | Who reviews what ([Ownership](#ownership)). |
| `Dockerfile` | The image with the tools of CI. |
| `.github/` | The example workflow, and the scripts that only it uses ([CI](#ci)). |
| `mise.toml` | Tool versions, the same as in the `Dockerfile`. |
| `mise.lock`, `pyproject.toml`, `uv.lock`, `.python-version` | Checksums of the tools, and the Python dependencies of the checks. The bootstrap has its own. | <!-- dev-only -->
| `.mise.local.toml.example` | Template for the git-ignored file with the connection details. |
| `.tflint.hcl`, `.gitignore`, `.gitattributes` | Linter and git configuration. |
| `.shellcheckrc` | ShellCheck configuration. | <!-- dev-only -->
| `catalog-info.yaml`, `mkdocs.yml` | The owner's Backstage catalog entry and docs site. | <!-- dev-only -->

Every root module and module has `terraform.tf` (versions), `variables.tf` and, where it has any, `outputs.tf`.
A root module also has `backend.tf`, `providers.tf`, `locals.tf` (the values of the environment), `main.tf` (the module
calls, the same in every environment), `teams.tf` (the project folders it calls), `imports.tf` and `adopt.auto.tfvars.json`.

### Ownership

`CODEOWNERS` gives everything to the platform team. Its handle is an example: replace it. Give each team its
project files with one more line, `/teams/<team>/data/generated/ @<organization>/<team>`, when you add the
folder, and `/teams/<team>/data/defaults.json` with another one. The `.tf` files of a team folder stay with the platform team: they are code that every environment loads
and that runs with the admin token. The same goes for `teams/<team>/<project>/`. CI plans a pull request before anyone has reviewed it, so whoever can push a branch can use that token.

### Project file

`teams/<team>/data/generated/<name>.json`, or an entry of the team's `custom.tf`.

| Attribute | Required | Meaning |
|---|---|---|
| `key` | Yes (files only) | The project key: letters, digits, `-` `_` `.` `:`, at least one non-digit. In `custom.tf` it is the map key. |
| `name` | Yes | Display name. Set at creation only. |
| `visibility` | No | `private` (default) or `public`. |
| `tags` | No | Extra tags: lower-case letters, digits, `+` `#` `.` `-`. The tag `team-<team>` is added. |
| `gate` | No | Name of a quality gate of `platform/`. Absent: not managed, the instance's default gate applies. |
| `profiles` | No | Language key => name of a quality profile of `platform/`. A language left out keeps its default profile. |
| `alm`, `repo` | No, both or neither | Key of the GitHub integration, and the repository as `<organization>/<repository>`. |
| `monorepo` | No | `true` when the bound repository is a monorepo. Default `false`. |
| `summary_comment_enabled` | No | `false` when SonarQube writes no summary comment on pull requests of the bound repository. Absent: the default of SonarQube. |
| `webhooks` | No | Name => URL. A webhook with a secret needs [code](teams/README.md#6-a-project-that-uses-the-modules-directly): a secret must not be in the data. |
| `links` | No | Name => URL, on the page of the project. |
| `permissions` | No | Group => all permissions it has on the project, also those that the permission template gave it: `user`, `codeviewer`, `issueadmin`, `scan`, `securityhotspotadmin`. `admin` comes from a permission template only. |
| `new_code_days` | No | New code is what changed in this many days. Absent: not managed. |

Another attribute, such as a misspelled one, fails the plan. A new optional attribute is added to the type in
`teams/_schema/variables.tf`, as a variable of the same name in `modules/project/variables.tf`, and to the
`module "project"` call in `environments/<env>/main.tf` of every environment.
`scripts/test` fails when one is missing. <!-- dev-only -->

A webhook or link that leaves the file is deleted, also when the whole project does. Access and the new code definition stay as
they are, like the gate: take access away in SonarQube too. Delete a webhook or link that somebody made in the UI before you
write it into the file, or the project has it twice.

### Platform data files

All in `platform/generated/`. The types are the variables of `modules/platform` and `modules/quality_profiles`. An attribute
that they lack fails the plan: add a new one to the list in `platform/attributes.tf` too, or in `teams/main.tf` for the files below the table.

| File | Shape |
|---|---|
| `quality_gates.json` | Gate name => `is_default`, `conditions` (metric key => `op` `GT` or `LT`, `threshold`), `like` ([A gate like another](#a-gate-like-another)). |
| `quality_profiles.json` | Language => profile name => `parent` (a profile of the data) or `built_in_parent`, `is_default`, `editors` (`groups`, `users`), `activate` (rule key => `severity`, `params`), `deactivate` (rule keys) ([Change the rules of a quality profile](#change-the-rules-of-a-quality-profile)). |
| `permission_templates.json` | Template name => `description`, `project_key_pattern`, `default` (the template of new projects, one at most), `groups` (group => permissions). |
| `settings.json` | `settings` (key => one of `value`, `values`, `field_values`), `secured_settings` (keys only), `new_code_period` (`type`, `value`, or `null`). |

`platform/gate_exceptions.json` is a list of `project`, `gate`, `until` and `why`
([Allow a project another gate for a while](#allow-a-project-another-gate-for-a-while)).

`teams/generated/portfolios.json` holds portfolio key => `name`, `description`, `visibility`,
`selection_mode` (`NONE`, `MANUAL`, `REGEXP`, `TAGS`, `REST`), `regexp`, `tags`, `projects`, `applications`.
`teams/generated/applications.json` holds application key => `name`, `description`, `visibility`,
`tags`, `projects`, all five always.
`teams/generated/github.json`, if there is one, holds `repositories` (`<organization>/<repository>` => its GitHub custom
properties) and `projects` (project key => `repository`, or `candidates`). OpenTofu does not read it.

### Adopt files

`environments/<env>/adopt.auto.tfvars.json` lists what exists on that environment's instance. The
`import` blocks in `imports.tf` import an object that is both in the list and in the
data, and ignore the rest of the list. An object in the data only is created.

| List | Holds | Where to read it |
|---|---|---|
| `quality_gates` | Gate names | `api/qualitygates/list`: `name` |
| `permission_templates` | Template name => template ID | `api/permissions/search_templates`: `id` |
| `quality_profiles` | `<language>/<name>` => profile key | `api/qualityprofiles/search`: `key` |
| `projects` | Project keys | `api/projects/search`: `key` |
| `applications`, `portfolios` | Keys | `api/components/search?qualifiers=APP` or `VW`: `key` |

Only objects whose create would fail or duplicate are imported. Settings, template grants, profile editors, gate
and profile associations and bindings are applied again with the values of the data, which changes nothing when
the data matches the instance.

The files are plain lists: to adopt an object, add it to the list of that environment. Leave out what is built in
(`isBuiltIn`).
The bootstrap fills them all with `--adopt-only`. <!-- dev-only -->

### Environment variables

| Variable | Used by | Value |
|---|---|---|
| `SONAR_TOKEN` | OpenTofu (the provider reads it) | User token of an admin of the instance. Never an analysis token. |
| `SONAR_HOST` | The bootstrap, with `SONAR_TOKEN` | URL of the instance it reads. OpenTofu takes the URL from `sonar_host` of the root module. | <!-- dev-only -->
| `TF_VAR_secured_setting_values` | OpenTofu | JSON `{"<key>.secured": "<value>"}`, one entry per key of `secured_settings` in `settings.json`. The API never returns these values. The plan fails while a key has no value. |
| `TF_VAR_github_secrets` | OpenTofu | JSON `{"<integration key>": {"client_secret": "…", "private_key": "…", "webhook_secret": "…"}}`. `webhook_secret` is optional. |
| `TF_TOKEN_<host>` | OpenTofu | Token of the state backend, with `_` for each `.` and `__` for each `-` of the host: `TF_TOKEN_artifactory_example_com`. Not needed after `tofu login`, except in a container. |
| `TF_VAR_sonar_host` | OpenTofu | Only to point a root module at another instance than its default, such as a throwaway one. |

Keep them in `.mise.local.toml` (git-ignored). The checks need none of them.

With more than one environment, give each its own file, `.mise.test.local.toml` and `.mise.prod.local.toml`
(both git-ignored), and put `MISE_ENV=<env>` before every `mise exec` of this repository:
`MISE_ENV=prod mise exec -- scripts/plan prod`. The scripts refuse another environment than `MISE_ENV`. Then delete these variables from the
shared `.mise.local.toml`: mise loads it under every environment file, and with a misspelled `MISE_ENV` it is
all that loads. A secured value there would reach prod unseen, because a plan does not show a sensitive value.
Put it before `mise run bootstrap` too: the bootstrap refuses to run when `MISE_ENV` and `--env` differ. <!-- dev-only -->

### Checks

`scripts/check` runs without SonarQube and without a token. Run it before a commit.
The same goes for `scripts/test`. <!-- dev-only -->

| Command | Checks |
|---|---|
| `scripts/check` | TFLint, `tofu fmt`, `tofu validate` of every root module, and `teams`: a plan of `teams/`, which reads every `teams/<team>/data`, needs no provider and checks the real project files against each other and against `platform/`. `scripts/check --list` names them; `scripts/check teams` runs one. |
| `scripts/check`, in this repository only | Also ruff, mypy, shellcheck, and `tofu test` of every folder with `tests/` (mock provider). | <!-- dev-only -->
| `scripts/test` | pytest: `tests/` and `bootstrap/tests/`. | <!-- dev-only -->

### Scripts

| Command | What it does |
|---|---|
| `scripts/plan <env> [<option>...]` | `tofu init`, then `tofu plan` with the options, such as `-lock=false`. Saves the plan as `environments/<env>/plan.tfplan`, which holds secrets and is git-ignored. |
| `scripts/apply <env> [<option>...]` | `tofu apply` of the saved plan with the options, without asking. |
| `scripts/docker-run <command>` | Builds the image of CI with Docker and runs a command in it, on this checkout: `scripts/docker-run scripts/plan test`. The machine needs no other tool. The command gets `MISE_ENV` and the variables that start with `SONAR_`, `TF_VAR_` or `TF_TOKEN_`. |

The image has the tools for `scripts/plan`, `scripts/apply` and `scripts/check tflint tofu-fmt tofu-validate teams`.

### CI

`.github/workflows/ci.yml` is an example for GitHub Actions. For each environment of its matrix, in parallel, it
builds the image with buildah and runs the checks and `scripts/plan` in it, with podman. The page of the run shows the
number of changes per resource type and the address of each change, at most 1 MB of them. The full plan is in the log
of the step *Plan*.

| Run | Applies the plan |
|---|---|
| Pull request | No |
| Push to `main` | Yes: the merge is the approval, so read the plan of every environment in the pull request. |
| By hand: *Actions > CI > Run workflow* | Only on `main` with *Apply* ticked |

A run by hand takes one environment or all, and options for `tofu plan`: `-lock=false` plans while another run holds the
state lock, `'-target=<address>'`, with the single quotes, plans a part (only to get out of a problem: it hides the other changes). With *Apply*, exactly that plan is applied, without a pull request,
also one with `-destroy`. Whoever can push a branch can start such a run.

Before CI can pass, set your state backend in `environments/<env>/backend.tf`, and replace the step *Read secrets*,
which sets dummy values, with one that reads your secret store ([Environment variables](#environment-variables)).

Before you rely on CI:

- **Protect `main`** with a ruleset that requires a reviewed pull request. CI applies every push to `main`, also a direct one.
- **Limit who can push a branch:** the plan of a pull request uses the admin token ([Ownership](#ownership)).
- **After a cancelled apply,** expect a locked state that can lack what was just created: GitHub ends the step after
  10 seconds. Make sure that no run is still applying. `scripts/plan <env>` then fails with
  `workspace already locked (lock ID: "<organization>/<workspace>")`. Run
  `tofu -chdir=environments/<env> force-unlock <organization>/<workspace>`, not with the `ID` under `Lock Info`, and read a
  fresh plan before you apply.
- **When the backend refuses the state** at the end of an apply, OpenTofu leaves the state locked, and the last step of the run
  pushes the state once more. Unlock it as after a cancelled apply. When the push fails too, the next plan creates what exists
  already. Add it to the [adopt file](#adopt-files), and first delete the webhooks, links and GitHub integrations of that run in
  SonarQube: the adopt file does not cover them.
- **A new provider or version** needs its entry in `.terraform.lock.hcl` in the same change: CI does not write that file.

### Limits

- **DevOps platforms.** Only GitHub integrations and bindings are built. The provider cannot import an
  integration ([Manage a GitHub integration](#manage-a-github-integration)).
- **Project names.** `name` is set at creation only: the provider would replace the project, so a later change is ignored and
  the plan warns. Set `sonar.projectName` in the scanner, and the next analysis renames the project.
- **Quality profiles.** `parent` and `is_default` are set at creation only: the provider replaces a profile on an
  `is_default` change and does not read `parent` back. The plan warns while `is_default` differs, or the name in SonarQube does. A changed
  `parent` is ignored without a warning: nothing in OpenTofu can see it, so change the parent in SonarQube. A new
  profile whose parent is a new profile of the same change may be created before its parent: apply again. A profile is never
  destroyed by an apply ([Change the platform data](#change-the-platform-data)).
- **Quality profile rules.** The provider reads no rule back, so a rule changed in the UI is not seen by a plan,
  and a rule taken out of `activate` is switched off, not inherited again
  ([Change the rules of a quality profile](#change-the-rules-of-a-quality-profile)). Rules are applied by
  inheritance depth, five levels of managed profiles at most; a deeper chain fails the plan. A rule parameter
  with `;` or `=` in its name or value fails the plan: the provider sends parameters as `name=value;name=value`.
- **Gate and profile names with `/`.** The gate or profile is managed, but it cannot be assigned to a project:
  the provider splits the association ID on `/`.
- **Built-in gates and profiles.** They are not in the data, so a project's `gate` and `profiles` cannot name
  one. Leave the attribute out and assign it in the UI.
- **Permissions.** Only permission templates are managed, and none per team: a template matches projects by a
  key pattern, and the project keys carry no team. A template applies when a project is created; a
  later change of a template needs a bulk re-apply in SonarQube. Grants to users and global permissions are not managed. A group gets
  more on a single project with `permissions` in its [project file](#project-file).
- **Impacts and priority of a rule.** The provider activates a rule with a severity and params only. An apply of a rule, the
  first one included, removes its priority, and sets its impacts from the severity where the data has one (SonarQube 26.11).
- **Web API v2.** The provider uses API v1, so `sonar.multi-quality-mode.enabled` fails the plan and the
  permission `architectureadmin` is never granted.
- **Portfolios and applications.** They need Enterprise edition ([Team portfolios](#team-portfolios)). A
  portfolio or application that lists project keys needs those projects to exist in SonarQube, in the data or
  not: a misspelled key fails at apply, not at plan. Both are built after the projects.
- **Import blocks and the offline tests.** OpenTofu's mock provider cannot run an `import`, so `tofu test` does <!-- dev-only -->
  not cover `imports.tf`. A plan against a real instance does. <!-- dev-only -->
- **State size and plan time.** A project is one resource plus one per gate, per profile and per binding: 4.4 on
  average on an instance with 2,245 projects. With everything in one state (10,759 resources there), the first
  plan took just under 4 minutes, and every later plan reads every project too. Most of that time is OpenTofu's
  own work, about 17 ms per resource, not API calls, so it grows with the number of resources: a straight-line
  estimate is 15 minutes at 10,000 such projects. When that is too long, split the root module
  ([One root module, one state](#one-root-module-one-state)).

## Explanation

### How the pieces fit

```
platform ───────────────────┐                           ┌► modules/platform
      │                     │                           ├► modules/quality_profiles
      │ gate and            ├► environments/<env> ──────┼► modules/project
      ▼ profile names       │   one root module,        ├► modules/application
teams ──────────────────────┘   one state               └► modules/portfolio
   ▲                                 ▲
   │                                 └ teams/<team>/<project> ─► modules/
   └ teams/<team>/data, checked by teams/_schema
```

- The `data/` folder of a team loads its JSON files and `custom.tf`. `teams/` passes the result through the schema module, which
  gives the attributes their types and defaults.
- `teams/` compares what went into the schema module with what came out, because a type drops an unknown attribute silently. It registers the team folders, adds `team` and the tag `team-<team>` to each project, refuses a
  key in two folders, and refuses a gate or profile that `platform/` does not have. A value that it refuses
  stops the plan of every environment.
- A project folder `teams/<team>/<project>/` is code: it calls `modules/` and may hold resources of its project. It has
  no provider, backend or state, and reads no data: the root module that calls it passes what it needs. The root
  module lists its key in `team_projects`, and `outputs.tf` refuses a key that the data has too.
- The root module of an environment holds the backend, the provider, the values of that environment and the
  module calls. It has no resources of its own. `module.project` waits for `module.platform` and
  `module.quality_profiles`, because a project names its gate and profiles by name only.
- A resource address is a module call, a resource name and a `for_each` key:
  `module.project["acme:billing"].sonarqube_project.this`. Keys hold nothing that changes; org structure is in
  tags. An optional single resource of a project (its gate association, its binding) uses `enabled`.

### One root module, one state

An environment is one root module with one state: one plan shows everything, one apply puts a new gate and the
project that uses it in place in the right order, and a test refresh copies one state.

The price is the plan time. Every plan reads every project: on an instance with 2,245 projects the first plan
took about 4 minutes ([Limits](#limits), State size), also for a change of one setting.

Splitting later needs no state surgery. The modules are already apart (`modules/platform`,
`modules/quality_profiles`, `modules/project`), nothing shares state, and an object that leaves a root module can
be adopted by another through its adopt list. For projects and quality profiles that is a plan with `to forget`
in the old root module and `to import` in the new one. A gate or a permission template has no
`destroy = false`: move those with `tofu state rm` in the old root module before the new one
imports them.

### Why profile rules are applied by depth

SonarQube copies a rule change of a profile to every profile that inherits from it, and the provider cannot read
a rule back. Applied in any order, a parent's rule switched a rule back on that its child had switched off, and
a child's deactivation removed a rule its own child had. So `modules/quality_profiles/rules.tf` gives every
profile an inheritance depth and applies depth 0 first. Each profile also carries a hash of its ancestors' rules:
when it changes, the rules of that profile are applied again.

### What leaving the data means

Gates, permission templates, settings, profile rules and editor grants are deleted, switched off or reset in
SonarQube when they leave the data. Projects, applications, portfolios and quality profiles are not: they are
forgotten (`destroy = false`), and the plan counts them as `to forget`.

| What leaves the data | In SonarQube |
|---|---|
| A project file | The project stays, with its history, gate, profiles and binding. |
| `gate`, a language of `profiles`, or `alm` and `repo` of a project | The project keeps the gate, the profile, the binding. To change one, name another; to drop a binding, use the UI. |
| `permissions` or `new_code_days` of a project | They stay. |
| `webhooks` or `links` of a project, or the project that has them | They are deleted. |
| An application or a portfolio | It stays. Delete it in the UI. When it comes back to the data, its key must be in the adopt file. |
| A quality profile | The profile stays; the rules the data held for it are switched off ([Retire or rename a quality profile](#retire-or-rename-a-quality-profile)). |

So a deleted file loses no project, application, portfolio or profile, only webhooks and links, and a plan is refused only while something in the data still names what was deleted. The price: taking an attribute
away does not undo it in SonarQube.

### What is not managed, and why

- **Users, group membership, tokens.** They come from SSO. The data names groups only.
- **The licence, plugins, the server installation.** They belong to the deployment.
- **Custom rules.** Create them in the UI; a profile activates one by its key.
- **The settings and the main branch of a project.** Taking a setting out of the code resets every setting of the project, and
  the main branch follows the scanner.
- **Whatever no file describes.** It stays in SonarQube as it is, in every environment.
