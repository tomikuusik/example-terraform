# SonarQube configuration as code

This repository manages SonarQube with OpenTofu and the
[`jdamata/sonarqube`](https://github.com/jdamata/terraform-provider-sonarqube/tree/v0.16.30/docs) provider. Four folders have
separate jobs:

- `platform/` says **what everyone shares**: gates, profiles, permission templates and settings. Values only, no
  resources, nothing about one environment, no secrets.
- `teams/` says **who has which projects**: values in `teams/<team>/data/`, and a *project folder* of code,
  `teams/<team>/<project>/`, for a project that needs more.
- `modules/` says **how it is built**: resources and variable types only, no values but what a tier of access may do.
- `environments/` says **where it goes**: root modules that read `platform/` and `teams/` and pass the values
  to `modules/`.

The values in `platform/` and `teams/` are *the data*. The data and `modules/` never refer to each other. Each environment is
one root module, the folder in which `tofu` runs, with one state; `environments/test` is the only one so far.

Most projects are one JSON file each, in a folder `generated/`: the files there hold values only, and you edit them by hand. You
create, change and remove a project in a pull request. CI shows the plan of the pull request and applies the change after the merge
([CI](#ci)).

| You want to | Read |
|---|---|
| Add, change, move or remove a project | [Add a project](#add-a-project), [Change or move a project](#change-or-move-a-project), [Remove a project](#remove-a-project) |
| Give a project another gate for a while | [Allow a project another gate for a while](#allow-a-project-another-gate-for-a-while) |
| Say who may see a project, or submit analyses | [Set who can access the projects of a team](#set-who-can-access-the-projects-of-a-team) |
| Add a team, or give it defaults | [Add a team folder](#add-a-team-folder), [Set defaults for a team](#set-defaults-for-a-team) |
| Handle a project without an owner, or one to delete | [Sort out unowned and cleanup projects](#sort-out-unowned-and-cleanup-projects) |
| Change a gate, profile, permission template or setting | [Change the platform data](#change-the-platform-data) |
| Add an application or a portfolio | [Add an application or a portfolio](#add-an-application-or-a-portfolio) |
| Manage a GitHub integration | [Manage a GitHub integration](#manage-a-github-integration) |
| Write the first platform data and projects, or write them in HCL | [teams/README.md](teams/README.md) |
| Fill the repository from an existing instance | [bootstrap/README.md](bootstrap/README.md) | <!-- dev-only -->
| Repair a plan or an apply that fails, or was cancelled | [Fix a plan that fails](#fix-a-plan-that-fails), [CI](#ci) |
| Plan and apply, create prod, propagate projects to prod, refresh test | [environments/README.md](environments/README.md) |
| Look up a file, an attribute, a variable or a limit | [Reference](#reference) |
| Understand why it is built this way, or change the code | [DESIGN.md](DESIGN.md) |

## Tutorial: plan the test environment

You connect the repository to the test instance and read what OpenTofu would change. Nothing changes in
SonarQube: you stop before `apply`.

If `teams/` holds no project yet, follow [teams/README.md](teams/README.md) first, up to its plan: it ends with an apply.
The [bootstrap tutorial](bootstrap/README.md#tutorial-bootstrap-the-test-instance) fills the folders from an existing instance. <!-- dev-only -->

1. Install [mise](https://mise.jdx.dev) and run `mise install`. It installs the tools of `mise.toml`.
2. Get a user token of an admin of the test instance: *Administer System*, plus *Browse* and *Administer* on every project.
3. Copy `.mise.local.toml.example` to `.mise.local.toml`, set its values and run `mise trust`. The file is git-ignored. mise
   loads it for every `mise exec`, and in a shell with mise activated.
4. Once per repository: set the URL of the test instance as the default of `sonar_host` in `environments/test/variables.tf`, and your state backend
   in `environments/test/backend.tf`. Log in to the backend with `tofu login <host>`, or set `TF_TOKEN_<host>`
   ([Environment variables](#environment-variables)).
5. Plan:

   ```bash
   mise exec -- scripts/plan test
   ```

The plan ends with a line such as `Plan: 12 to import, 30 to add, 2 to change, 0 to destroy`. To apply, see
[Plan and apply](environments/README.md#plan-and-apply).

## How-to guides

### Add a project

1. Create `teams/<team>/data/generated/<name>.json`. The team folder must exist ([Add a team folder](#add-a-team-folder)): a file
   anywhere else is ignored without a message. The file name is free; the `key` inside is the project key.

   ```json
   {
     "key": "acme:billing",
     "name": "Billing",
     "gate": "Strict",
     "profiles": { "java": "Team Java" },
     "alm": "github",
     "repo": "acme/billing",
     "webhooks": { "CI": "https://ci.example.com/hook" }
   }
   ```

   Only `key` and `name` are required ([Project file](#project-file)). The gate and the profile must be in `platform/`. `alm` is the key
   of a GitHub integration, and binds the project to the repository `repo`. Every environment gets the same values.
2. Run `scripts/check teams`. A misspelled attribute, a key that another team holds, or a gate or profile that
   `platform/` does not have fails here; an unknown `alm` fails at the apply. Before the commit, run all of `scripts/check`.
   Run `git add`, then `scripts/test` too: the test of the clean copy sees tracked files only. <!-- dev-only -->
3. Open a pull request. After the merge, CI applies it in every environment of its matrix ([CI](#ci)) that manages the team.

An entry that needs a loop or a computed value goes in the team's `custom.tf` instead: a map from project key to
the same attributes, without `key`. An entry of `custom.tf` wins over a file with the same key.

A project that needs more than the attributes of a [project file](#project-file) gets a project folder
([A project in a project folder](teams/README.md#6-a-project-in-a-project-folder)).

### Change or move a project

- **Change:** edit the file, but not its `name` ([Limits](#limits)). An edited `key` alone is a new, empty project: see
  *Change the key* below.
- **Move to another team:** `git mv` the file to the other team's `generated/` folder. A folder path is never part of a
  resource address, so nothing is replaced. The plan changes the tag `team-<team>` and applies the
  [team defaults](#set-defaults-for-a-team) of the new team. What only the defaults of the old team gave goes: the project becomes
  `private`, its tags, webhooks and links are deleted, the groups of the old team lose their access, and the rest is forgotten and stays in SonarQube. Write into the file what must
  stay managed. An environment that does not manage the other team forgets the project, deletes its webhooks and
  links, and takes the access of its groups away ([Bring teams to prod one at a time](environments/README.md#bring-teams-to-prod-one-at-a-time)).
- **Stop managing its gate, a profile or its binding:** remove the attribute. When there is a team default for it, write `null` instead; for a
  binding, in both `alm` and `repo`. A single language takes no `null`: write `profiles` without it. The plan forgets it, and SonarQube
  keeps what it has ([What leaving the data means](#what-leaving-the-data-means)).
- **Change the key:** the provider renames it in SonarQube, and the project keeps its history. Do not rename it there yourself.
  The exception is an environment that does not manage the team yet ([`managed`](environments/README.md#bring-teams-to-prod-one-at-a-time)):
  the `moved` block below does nothing there, so rename the key in SonarQube (*Project Settings > Update Key*). Otherwise that
  environment later fails on the import, or creates an empty project under the new key.
  1. In one change, write the new key in the file and wherever `applications.json`, `portfolios.json`,
     `platform/gate_exceptions.json` or an [adopt file](#adopt-files) lists the old one, and add this to
     `environments/<env>/moves.tf` of every environment:

     ```hcl
     moved {
       from = module.project["<old key>"]
       to   = module.project["<new key>"]
     }
     ```

  2. The plan updates the project in place. It assigns the gate, the profiles and the rest again, and replaces the
     webhooks, the links and the access of its groups: only these are `to destroy`. From that apply on, the scanners must use the new key.
  3. Delete the block when every environment has applied it.

  The apply fails on an application that lists the project: the provider takes the old key out of it, which SonarQube no longer knows.
  Plan and apply again. (Tried with a stand-in for SonarQube, not with a commercial edition.)

### Set defaults for a team

`teams/<team>/data/defaults.json` holds the *team defaults*: attributes that every project in the `data/` of the team has, unless
the project names them itself.

```json
{ "gate": "Strict", "tags": ["payments"] }
```

- A project that names an attribute has only its own value: `"tags": ["java"]` replaces the tags of the team defaults.
- `null` in a project undoes a team default, as if nobody had set the attribute: with `"gate": null`, the gate is not managed.
- A change of the file changes every project of the team that does not name the attribute. `tofu -chdir=teams plan` lists every
  project with the result, without a token (`tofu -chdir=teams init` first).
- A project folder gets no team defaults.

### Set who can access the projects of a team

`access` gives groups a *tier*. In the team's `defaults.json` it counts for every project of the team:

```json
{ "access": { "viewers": ["auditors"], "developers": ["payments-developers"], "ci": ["payments-ci"] } }
```

| Tier | Permissions | The group may |
|---|---|---|
| `viewers` | `user` | See the project |
| `developers` | `user`, `codeviewer`, `issueadmin` | Also read the code and change issues, such as mark one as a false positive |
| `security` | `user`, `codeviewer`, `securityhotspotadmin` | Also read the code and review security hotspots |
| `ci` | `scan` | Submit analyses and read the result of the gate, but not see the project |

`permissions` of a project adds to its tiers. Here the CI group may also see this project:

```json
{ "key": "payments:ledger", "name": "Ledger", "permissions": { "payments-ci": ["user"] } }
```

- An `access` in the project file replaces the one of the team defaults: list every tier again.
- A group that leaves the data loses its access with the next apply.
- What a group outside the data has from a permission template stays, and no plan shows it. `"permissions": { "sonar-users": [] }` takes it away, in two
  applies: the first only adds.
- Never name the group of the user of OpenTofu: it would lose *Administer* on the project, and every plan would fail when it loses *Browse*.
- A single tier takes no `null`: to undo one of the team defaults, write `access` without it.
- When a project changes between private and public, the plan replaces the access of its groups. They have none for a moment.
- The groups must exist in SonarQube. For CI, create a user, put it into the group and give it a token there
  ([What is not managed](#what-is-not-managed)).

**So that a project changes in the code only,** nobody but the user of OpenTofu and one emergency admin may have an admin permission. No
tier has one, and the data refuses `admin`. What is left is set once in SonarQube:

1. Make a permission template the default that grants only a group of administrators, with the user of OpenTofu in it
   ([Change the platform data](#change-the-platform-data)). It must grant that group *Browse* and *Administer*: else OpenTofu cannot read a project that it creates, or cannot set its tags and webhooks. *Administer System* does not include them.
2. In *Administration > Security > Global Permissions*, leave *Administer System*, *Administer* quality gates and quality profiles and *Create Projects*
   to that group. Whoever has *Execute Analysis* there may submit analyses of every project.
3. Existing projects keep what they have, `admin` included. Apply the template to them (*Administration > Projects > Management*, *Bulk Apply
   Permission Template*), then run an apply at once: the template replaces every permission, so the teams have no access in between.

An admin can still use the UI, and a plan does not show everything: not a setting or a webhook of a project, nor what a user or a group outside the
data was given.

### Remove a project

OpenTofu never deletes a project, because that would delete its analysis history: `modules/project`
has `destroy = false`. A project that leaves the data is forgotten: it stays in SonarQube with its gate, profiles and binding, but the groups
of its data lose all access to it.

1. Delete the project's file (or its `custom.tf` entry), its key in `applications.json` and `portfolios.json`, and its entry in
   `platform/gate_exceptions.json`: the plan fails while an exception names a project that the data lacks. A portfolio with `MANUAL`
   needs at least one project: with the last one, take out the portfolio too.
2. Plan each environment. The plan ends with a line such as
   `Plan: 0 to add, 0 to change, 0 to destroy, 8 to forget`: the project and each of its associations. Webhooks, links and
   the access of its groups are `to destroy`. Apply it.
3. Optional: delete the project in SonarQube.

The key may stay in the [adopt file](#adopt-files): a key without a project file is ignored. When the file comes back, the plan imports
the project again if the key is there; add it if it is not.

### Add a team folder

1. Copy the template: `cp -R teams/_template teams/<team>`. A team name takes lower-case letters, digits and `-`,
   and starts with a letter. `generated` and `for` are not team names. No check
   tests the name: with a `_`, the apply creates the projects and then fails on their tag.
2. Register it in `teams/teams.tf`: one `module` block, and one line in `local.teams` with the exact name of the folder. Write
   `-` as `_` in the module name only: for `teams/team-a`, `module "team_a"` and `team-a = module.team_a.projects`. Then run
   `tofu fmt teams`.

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

3. Run `scripts/check teams`. It fails when a team folder is not in `local.teams`, or a name there has no folder. Before a `tofu`
   command of your own, run `tofu init` again in the root module: a new team folder is a new module.
4. Give the team its files in `CODEOWNERS` ([Ownership](#ownership)). An environment whose `managed` is a list gets the team when
   you add it there ([Bring teams to prod one at a time](environments/README.md#bring-teams-to-prod-one-at-a-time)).

Every project of the team gets the tag `team-<team>`, and the team gets a portfolio `team-<team>` that selects by that tag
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
  tag, and what it had from the team defaults.
- **Keep it after all:** move the file back.
- **Delete it:** [Remove a project](#remove-a-project), in that order. While its file exists, the next apply creates a
  project again that was deleted in SonarQube.

Nothing sorts projects into these folders, and nothing in `cleanup` is deleted by itself.
The bootstrap puts projects into `unowned` with `--team unowned`. <!-- dev-only -->

### Change the platform data

Quality gates, quality profiles, permission templates and global settings are JSON files in
`platform/generated/` ([Platform data files](#platform-data-files)). Edit the file, run `scripts/check`, open a
pull request. The check finds a misspelled attribute, and a `like` or `parent` that does not exist. Another `op`
than `GT` or `LT`, or an unknown permission, fails in the plan of the environment, which CI shows in the pull request. A metric, rule or
group that SonarQube does not have fails only at the apply. After the merge, CI applies the change in every environment of its matrix.

- **Add a gate or profile, then use it:** one pull request and one apply are enough: gates and profiles are
  built before the projects. A new profile whose `parent` is new too takes two changes, each applied: the parent first.
- **Change the rules of a profile:** [Change the rules of a quality profile](#change-the-rules-of-a-quality-profile).
- **Retire a gate:** two changes, each applied. First give its projects another gate. Then delete the gate.
  Removing `gate` from a project is not enough: the project then stays on the gate in SonarQube
  ([What leaving the data means](#what-leaving-the-data-means)). When it is the default gate, first move `is_default` to another one and apply:
  else SonarQube's `Sonar way` can become it. Two gates with `is_default` fail with `Invalid value for "list" parameter`.
- **Rename a gate:** in one change, write the new name in `quality_gates.json` and wherever a project, a `defaults.json`, a `like`,
  `gate_exceptions.json` or an adopt file names the old one, and add this to `environments/<env>/moves.tf` of every environment:

  ```hcl
  moved {
    from = module.platform.sonarqube_qualitygate.this["<old name>"]
    to   = module.platform.sonarqube_qualitygate.this["<new name>"]
  }
  ```

  SonarQube renames the gate, and its projects stay on it. Without the block it is deleted and created, and a project that got it in
  the UI falls back to the default gate. Delete the block when every environment has applied it.
- **Rename or remove the default permission template:** two changes, each applied. First give another template `"default": true` and
  take `default` off the old one, then remove the old one. In one change the apply fails, and the old template loses its grants.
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
The bootstrap knows no `like`: it writes every condition out. To leave these gates alone, run `gates` with the names of the others.
<!-- dev-only:end -->

### Allow a project another gate for a while

`platform/gate_exceptions.json` belongs to the platform team: a team asks for an entry with a pull request. The gate must be in
`platform/`. Until the end of the day `until` (UTC), the project has it:

```json
[{ "project": "payments:api", "gate": "No coverage", "until": "2027-06-30", "why": "The tests are being migrated, PAY-1432" }]
```

- All four attributes are required. A project has one entry at most, and is in the `data/` of a team, not in a project folder.
- The exception ends with the first apply after that day, not by itself: without a merge, start one by hand. Then the project has the
  gate that its file names, or the gate that is `is_default` in the data.
- Leave the entry in the file until that apply has run. When you take it out before, a project that names no gate keeps the
  gate of the exception. The same happens when no gate of the data is `is_default`: then name a `gate` in the project file.
- A project that names no gate has the default gate assigned by name from then on. Once the entry is gone, it does not follow when
  another gate becomes the default.
- While an exception holds, do not bootstrap the project again: its file would name the gate of the exception. <!-- dev-only -->

### Change the rules of a quality profile

`quality_profiles.json` holds each profile relative to its parent, `parent` for another profile of the data and
`built_in_parent` for one of SonarQube's own:

```json
{
  "java": {
    "Team Java": {
      "built_in_parent": "Sonar way core",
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
  from what the profile would get without it. `{}` activates the rule with the severity and params of the parent, or with the
  defaults of the rule when the parent lacks it. A rule that someone switched on in SonarQube before keeps its severity.
- `deactivate`: rules of the parent that the profile switches off.
- `built_in_parent`: take the name from *Quality Profiles* of your instance. It differs between versions of SonarQube.

Edit the file, run `scripts/check`, and apply. What to expect:

- **A change in a profile that others inherit from applies their rules again.** SonarQube copies a rule change of
  a parent to its children, so the plan replaces every rule of the children and grandchildren, parent first. On
  one changed severity in a profile with a child and a grandchild, the plan was `26 to add, 2 to change, 26 to
  destroy`. For a moment during the apply, a rule is off in such a profile.
- **A rule taken out of `deactivate`** is inherited again. If the parent does not have the rule, the provider
  switches it on in the profile, and no plan shows it: list only rules that the parent has active.
- **A rule taken out of `activate`** is switched off in that profile, also when the parent has it. To give it the severity and
  params of the parent again, write `{}` instead.
- **A rule of `activate` that someone changes or switches off in the UI is not seen:** the plan shows `No changes`. Compare the profile in
  SonarQube with the file.
  A new run of the bootstrap shows the difference as a diff of the file ([Refresh the platform data](bootstrap/README.md#refresh-the-platform-data)). <!-- dev-only -->
  A rule of `deactivate` that is on again is seen, and the plan switches it off.

### Retire or rename a quality profile

An apply never deletes a profile: one that leaves the data is forgotten and stays in SonarQube. Its rules and its
editor grants are not forgotten: the plan switches off what the profile activated, switches on what it deactivated, and takes
the grants away.

To retire a profile:

1. Give its projects another profile, or remove the language from their `profiles`, and apply in each
   environment. A project whose attribute was only removed stays on the profile in SonarQube until step 3.
   Give its children another parent, in SonarQube and in the data: they would lose the rules that they inherit. The plan
   fails while a `parent` names a profile that the data lacks.
2. Delete the profile from `quality_profiles.json` and apply.
3. Delete the profile in SonarQube. It deletes the profiles that still inherit from it too, and refuses while one of them is the
   default of its language.

To rename a profile:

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

4. Only when it has `editors`: forget the grants in each environment, because the provider looks them up by the old name. Save
   the state first: `state rm` keeps no backup with a remote backend.

   ```bash
   cd environments/<env>
   tofu state pull > ~/<env>-before.tfstate
   tofu state list | grep -F '"<language>/<old name>/' > old-addresses.txt
   xargs -d '\n' tofu state rm < old-addresses.txt
   ```

   The way back is `tofu state push -force ~/<env>-before.tfstate`. Delete both files after step 5: the state holds secrets.
5. Plan: the profile and its rules `has moved`, `to add` every editor grant and the profile association of each project that
   names it, `0 to destroy`. Apply it; the next plan shows `No changes`. Then delete the blocks.

### Team portfolios

Portfolios need Enterprise edition or higher. `teams/` offers one portfolio per team as its output `team_portfolios`, and
`environments/<env>/locals.tf` decides whether the environment takes them:

```hcl
locals {
  portfolios = merge(module.projects_data.team_portfolios, module.projects_data.portfolios)
}
```

For an instance below Enterprise edition, write `portfolios = {}`. Without that change, the first apply
fails on the first portfolio.

### Add an application or a portfolio

Applications need Developer edition or higher, portfolios Enterprise edition. The key is the key in SonarQube.
`teams/generated/applications.json`:

```json
{ "payments-app": { "name": "Payments", "projects": ["acme:billing", "acme:ledger"] } }
```

`teams/generated/portfolios.json`:

```json
{
  "java": { "name": "Java projects", "selection_mode": "TAGS", "tags": ["java"] },
  "payments": { "name": "Payments", "selection_mode": "MANUAL", "projects": ["acme:billing"], "applications": ["payments-app"] }
}
```

All attributes: [Applications and portfolios](#applications-and-portfolios). A misspelled project key fails at the apply, not in
the plan, and leaves a half-made application or portfolio: correct the key, and `tofu untaint` it before you plan again
([Fix a plan that fails](#fix-a-plan-that-fails)). An entry that you take out stays in SonarQube: delete it in the UI.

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
that environment's own GitHub app: then a project's `alm` is valid everywhere.

A change of `url`, `app_id`, `client_id`, `client_secret` or `private_key` replaces the integration (`1 to add, 1 to destroy`), and
SonarQube deletes its bindings with it. Plan and apply twice: the second plan creates the bindings again. Bindings of projects
that are not in the data are lost. A change of `webhook_secret` alone keeps the bindings, but its apply ends with
`statusCode: 204 does not match expectedResponseCode: 200`: SonarQube has the new secret, and the next plan shows `No changes`.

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
- `tests/test_export.py` fails on a new top-level entry or script nobody decided about, on words such as the name of the bootstrap, on a broken
  link, and when `scripts/check` fails in the copy.
<!-- dev-only:end -->

### Fix a plan that fails

Run the `tofu` commands below with `-chdir=environments/<env>`, and save the state first: `tofu state pull > ~/before.tfstate`. Delete
that file afterwards: it holds secrets. Write an address in single quotes: without them the shell removes its double quotes.

| Error | Cause | Fix |
|---|---|---|
| `No quality gate has been found for name X` | Gates are read by name. The gate was renamed or deleted in the UI, or the adopt file lists one that the instance lacks. | Renamed: rename it back. Deleted: take it off `quality_gates` in the adopt file, `tofu state rm 'module.platform.sonarqube_qualitygate.this["X"]'`, plan again. |
| `Project 'X' not found` | The project was deleted in the UI, or its key was changed there. | Changed: change it back, then [change the key](#change-or-move-a-project) in the data. Deleted: `tofu state rm 'module.project["X"].sonarqube_qualitygate_project_association.this'`. The next plan creates an empty project; to let it go, delete its file first ([Remove a project](#remove-a-project)). |
| No error, but the plan creates a project that the data has had for long | The project names no `gate`, and it was deleted in the UI or its key was changed there. | Look in SonarQube first. Key changed: change it back, do not apply. Deleted: apply to get an empty project, or delete its file. |
| `Quality Profile … does not exist`, reading an editor grant | The profile was renamed in the UI. | Rename it back, or [rename it in the data too](#retire-or-rename-a-quality-profile). |
| `Failed to call quality profile usergroup association api: <nil>` | An editor of a profile was taken away in the UI, or the profile has more than 25 editor groups or 25 editor users. | Taken away: `tofu state rm` the address that the error names, then plan. More than 25: use one group. |
| `Failed to call api/views/show` for a portfolio | It was deleted in the UI, or the adopt file lists one that the instance lacks. | Take it off `portfolios` in the adopt file, `tofu state rm 'module.portfolio["X"].sonarqube_portfolio.this'`, plan again. |
| An error of `resourceSonarqubeQualityProfileDeactivateRuleRead` | An upgrade of SonarQube removed a rule that `deactivate` names. | Take the rule out of `quality_profiles.json`, `tofu state rm` the address that the error names, plan again. |
| `'q' length (2) is shorter than the minimum authorized (3)` | `access` or `permissions` in a project folder names a group with fewer than 3 characters; in a project file the plan refuses it. | Take it out of the code, `tofu state rm` the address that the error names, plan again. |
| `Cannot import non-existent remote object`, or `The provider returned a resource missing an identifier during ImportResourceState` | A key or ID of the adopt file is in the data but not on the instance. | The key was changed in the data: change it in SonarQube too (*Project Settings > Update Key*). The ID changed, as after a clone: write the new one ([Adopt files](#adopt-files)). The object is gone: remove it from the adopt file. |
| `Could not create Project with key: "X". A similar key already exists: "Y"`, `Name has already been taken`, `… already exists` | The object exists on the instance and is missing from the adopt file. | Add it to its list in the adopt file of that environment ([Adopt files](#adopt-files)). When `Y` is `X` in another case, write `Y` in the project file. |
| `is tainted, so it must be replaced`, in the plan | An apply stopped after it had created the object. | `tofu untaint` the address before you apply. Else the apply forgets the object and fails to create it again: then add its key to the adopt file. |
| `It is not possible to delete the default permission template for projects` | The default template was renamed or removed in one change. It has lost its grants. | Put the old one back without `default`, apply, then remove it. |
| `Moved object still exists`, from `scripts/check tofu-test` | `environments/<env>/tests/test.tftest.hcl` uses the old name of the `moved` block. | Use another name in the test. | <!-- dev-only -->
| `Insufficient privileges` | The token's user lacks *Administer System*, or *Browse* or *Administer* on a project that exists. | Grant it through a group. |
| The same, in the apply that creates a project | The token's user has no *Browse* on it. | Grant it, and let the default permission template grant *Browse* and *Administer* to a group of that user. Then run `tofu untaint 'module.project["X"].sonarqube_project.this'` before the next plan: else the apply forgets the project and fails to create it again. |
| `Quality profile already exists: X` | The profile was created before its new parent ([Limits](#limits)), or it is missing from the adopt file. | Delete the half-made profile in SonarQube, or add the existing one to the adopt file. |

`mise run bootstrap -- projects X --env <env> --adopt-only` adds a missing key too, and `all` in place of `projects X` writes the whole adopt file again. <!-- dev-only -->

## Reference

### Repository layout

| Path | What it holds |
|---|---|
| `platform/` | The platform values: the JSON files in `generated/` and their `.tf` loaders, `gate_exceptions.json`, `like` of the gates (`like.tf`), and the known attributes (`attributes.tf`). |
| `teams/` | `README.md`: how to onboard by hand, and the ways to write a project. `teams.tf`: the team registry. `main.tf`: gathers the projects of every team. `outputs.tf`: the checks across teams and against `platform/`. `generated/applications.json`, `generated/portfolios.json`. |
| `teams/<team>/data/` | `generated/*.json` (one project each), `custom.tf` (hand-written entries, empty by default), `defaults.json` (optional: [Set defaults for a team](#set-defaults-for-a-team)), `outputs.tf` (the loader). |
| `teams/<team>/<project>/` | Optional: a project folder, one project as code, with calls of `modules/` and resources of its own. Called from `environments/<env>/teams.tf`. |
| `teams/unowned/`, `teams/cleanup/` | Projects without an owner, and projects to delete ([Sort out unowned and cleanup projects](#sort-out-unowned-and-cleanup-projects)). |
| `teams/_schema/` | The type of a project and its checks. `teams/main.tf` passes the projects of every team through it. |
| `teams/_template/` | The team folder to copy. |
| `modules/platform/` | Gates, permission templates, settings, GitHub integrations: one `.tf` file each. |
| `modules/quality_profiles/` | The profiles and their editors (`main.tf`), and their rules by inheritance depth (`rules.tf`, with the nested module `modules/rules` for the rules of one profile). |
| `modules/project/` | One project with its gate association, profile associations, GitHub binding, webhooks, links, access and new code definition. `access.tf` says what a tier may do. Called with `for_each`, with one variable per attribute. |
| `modules/application/`, `modules/portfolio/` | One application, one portfolio. Called with `for_each`, after the projects, with one variable per attribute. |
| `environments/test/` | The root module of the test environment: one state ([environments/README.md](environments/README.md)). |
| `bootstrap/` | Fills the data and the adopt files from an existing instance, read-only ([bootstrap/README.md](bootstrap/README.md)). | <!-- dev-only -->
| `scripts/` | `check` ([Checks](#checks)), `plan`, `apply` and `docker-run` ([Scripts](#scripts)), and `functions.sh`, which every script sources. |
| `scripts/test` | pytest ([Checks](#checks)). | <!-- dev-only -->
| `export` | Writes a clean copy for use elsewhere ([Export a clean copy](#export-a-clean-copy)). | <!-- dev-only -->
| `tests/` | pytest: `teams/` on a temporary copy, the scripts with stub programs, the clean copy, the links of the docs, the `.tf` style, and that the files that must agree do. | <!-- dev-only -->
| `docs/` | `BACKLOG.md`, `DECISIONS.md`, `badges/`. | <!-- dev-only -->
| `README.md` | Guides and reference. |
| `DESIGN.md` | Why each part is built as it is, and how to change the code. |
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

Every module has `terraform.tf` (versions); its variables are in `variables.tf`, its outputs in `outputs.tf`. A root module also
has `backend.tf`, `providers.tf`, `locals.tf` (the values of the environment), `main.tf` (the module calls, the same in every
environment), `teams.tf` (the project folders it calls), `imports.tf`, `adopt.auto.tfvars.json` and `.terraform.lock.hcl` (the
checksums of the provider).

### Ownership

`CODEOWNERS` gives everything to the platform team. Its handle is an example: replace it. Give each team its
project files with one more line, `/teams/<team>/data/generated/ @<organization>/<team>`, when you add the
folder, and `/teams/<team>/data/defaults.json` with another one. The `.tf` files of a team folder stay with the platform team:
they are code that every environment loads and that runs with the admin token. The same goes for a project folder.

### Project file

`teams/<team>/data/generated/<name>.json`, or an entry of the team's `custom.tf`.

| Attribute | Required | Meaning |
|---|---|---|
| `key` | Yes (files only) | The project key: letters, digits, `-` `_` `.` `:`, at least one non-digit. In `custom.tf` it is the map key. |
| `name` | Yes | Display name, set at creation only ([Limits](#limits)). |
| `visibility` | No | `private` (default) or `public`. |
| `tags` | No | Tags: lower-case letters, digits, `+` `#` `.` `-`. The tag `team-<team>` is added. An apply removes a tag that someone added in SonarQube. |
| `gate` | No | Name of a quality gate of `platform/`. Absent: not managed. A new project has the default gate; one that had a gate keeps it. |
| `profiles` | No | Language key => name of a quality profile of `platform/`. A language left out is not managed: a new project has the default profile of the language, one that had another keeps it. |
| `alm`, `repo` | No, both or neither | Key of the GitHub integration, and the repository as `<organization>/<repository>`. |
| `monorepo` | No | `true` when the bound repository is a monorepo. Default `false`. |
| `summary_comment_enabled` | No | `false` when SonarQube writes no summary comment on pull requests of the bound repository. Absent: `true`. |
| `access` | No | Tier => groups: `viewers`, `developers`, `security`, `ci` ([Set who can access the projects of a team](#set-who-can-access-the-projects-of-a-team)). |
| `webhooks` | No | Name => URL. The same in every environment. A webhook with a secret, or with another URL per environment, needs a [project folder](teams/README.md#6-a-project-in-a-project-folder). |
| `links` | No | Name => URL, on the page of the project. |
| `permissions` | No | Group => `user`, `codeviewer`, `issueadmin`, `scan`, `securityhotspotadmin`, on top of its tiers. Together they are all that the group has: list also what the permission template gives it, because the first apply adds, and the next one takes away what is not listed. On a public project `user` and `codeviewer` are left out, because everyone has them. `admin` comes from a permission template only. |
| `new_code_days` | No | The new code definition of the project: what changed in this many days, 1 to 90. Absent: not managed. |

Another attribute, such as a misspelled one, fails the plan. To add one: [Add an attribute to the project file](DESIGN.md#add-an-attribute-to-the-project-file).

A webhook, a link or the access of a group that leaves the file is deleted, also when the whole project does. The new code definition stays
as it is, like the gate. Delete a webhook or link that somebody made in the UI before
you write it into the file, or the project has it twice.

### Platform data files

All in `platform/generated/`. The types are the variables of `modules/platform` and `modules/quality_profiles`. An attribute
that they lack fails the plan.

| File | Shape |
|---|---|
| `quality_gates.json` | Gate name => `is_default`, `conditions` (at least one: metric key => `op` `GT` or `LT`, `threshold`), `like` ([A gate like another](#a-gate-like-another)). |
| `quality_profiles.json` | Language => profile name => `parent` (a profile of the data) or `built_in_parent`, `is_default`, `editors` (`groups`, `users`), `activate` (rule key => `severity`, `params`), `deactivate` (rule keys) ([Change the rules of a quality profile](#change-the-rules-of-a-quality-profile)). |
| `permission_templates.json` | Template name => `description`, `project_key_pattern`, `default` (the template of new projects, one at most), `groups` (group => permissions). |
| `settings.json` | `settings` (key => one of `value`, `values`, `field_values`), `secured_settings` (keys only), `new_code_period` (`type`, `value`). All three are required: write `{}`, `[]` or `null`. |

`platform/gate_exceptions.json` is a list of `project`, `gate`, `until` and `why`
([Allow a project another gate for a while](#allow-a-project-another-gate-for-a-while)).

### Applications and portfolios

Both in `teams/generated/`.

| File | Shape |
|---|---|
| `applications.json` | Application key => `name`, `projects` (project keys); optional: `description`, `visibility` (default `private`), `tags`. |
| `portfolios.json` | Portfolio key => `name`; optional: `description`, `visibility` (default `private`), `applications`, and `selection_mode` with what it selects by: `NONE` (default), `MANUAL` (`projects`, at least one), `REGEXP` (`regexp`), `TAGS` (`tags`) or `REST`. An entry `team-<team>` replaces the portfolio of that team. |

`teams/generated/github.json` holds what the bootstrap read from GitHub ([Files it writes](bootstrap/README.md#files-it-writes)). OpenTofu does not read it. <!-- dev-only -->

### Adopt files

`environments/<env>/adopt.auto.tfvars.json` lists what exists on that environment's instance. The
`import` blocks in `imports.tf` import an object that is both in this adopt file and in the
data, and ignore the rest of the file. An object in the data only is created.

| List | Holds | Where to read it |
|---|---|---|
| `quality_gates` | Gate names | `api/qualitygates/list`: `name` |
| `permission_templates` | Template name => template ID | `api/permissions/search_templates`: `id` |
| `quality_profiles` | `<language>/<name>` => profile key | `api/qualityprofiles/search`: `key` |
| `projects` | Project keys | `api/projects/search`: `key` |
| `applications`, `portfolios` | Keys | `api/components/search?qualifiers=APP` or `VW`: `key` |

Imported are only objects whose create would fail or duplicate. Webhooks, links and GitHub integrations would too, but are not
imported: delete them in SonarQube before you write them into the data. Settings, template grants, profile editors, gate
and profile associations and bindings are applied again with the values of the data, which changes nothing when
the data matches the instance.

To adopt an object, add it to its list in the adopt file of that environment. Leave out what is built in (`isBuiltIn`).
The bootstrap fills them all with `--adopt-only`. <!-- dev-only -->

### Environment variables

| Variable | Used by | Value |
|---|---|---|
| `SONAR_TOKEN` | OpenTofu (the provider reads it) | User token of an admin of the instance. Never an analysis token. |
| `SONAR_HOST` | The bootstrap, with `SONAR_TOKEN` | URL of the instance it reads. OpenTofu takes the URL from `sonar_host` of the root module. | <!-- dev-only -->
| `TF_VAR_secured_setting_values` | OpenTofu | JSON `{"<key>.secured": "<value>"}`, one entry per key of `secured_settings` in `settings.json`. The API never returns these values. The plan fails while a key has no value. |
| `TF_VAR_github_secrets` | OpenTofu | JSON `{"<integration key>": {"client_secret": "…", "private_key": "…", "webhook_secret": "…"}}`. `webhook_secret` is optional. Write the line breaks of `private_key` as `\n`. |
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

`scripts/check` runs without SonarQube and without a token. Run it before a commit. The first run downloads the provider.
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
| `scripts/docker-run <command>` | Builds the image of CI with Docker and runs a command in it, on this checkout: `scripts/docker-run scripts/plan test`. The command gets `MISE_ENV` and the variables that start with `SONAR_`, `TF_VAR_` or `TF_TOKEN_`: export them, or put `mise exec --` in front. |

The image has the tools for `scripts/plan`, `scripts/apply` and `scripts/check tflint tofu-fmt tofu-validate teams`.

### CI

`.github/workflows/ci.yml` is an example for GitHub Actions. For each environment of its matrix, in parallel, it
builds the image with buildah and runs the checks and `scripts/plan` in it, with podman.
The job summary shows the number of changes per resource type and the address of each change, at most 1 MB of them. The full plan
is in the log of the step *Plan*.

| Run | Applies the plan |
|---|---|
| Pull request | No |
| Push to `main` | Yes: the merge is the approval, so read the plan of every environment of the matrix in the pull request. |
| By hand: *Actions > CI > Run workflow* | Only on `main` with *Apply* ticked |

A run by hand takes one environment or all, and options for `tofu plan`. `-lock=false` plans while another run holds the state lock.
`'-target=<address>'`, with the single quotes, plans only a part: use it only to get out of a problem, because it hides the other
changes. With *Apply*, the run applies that plan without a pull request, also one with `-destroy`. Whoever can push a branch can start
such a run.

Before CI can pass:

- Set the URL of the instance in `environments/<env>/variables.tf` and your state backend in `environments/<env>/backend.tf`.
- Replace the step *Read secrets*, which sets dummy values, with one that reads your secret store
  ([Environment variables](#environment-variables)). Mask every single value with `::add-mask::`, not only the JSON that holds it: an error of the
  provider can print one ([Limits](#limits), Secrets in logs).
- Choose a runner in `runs-on` that reaches the instance, the state backend, `docker.io`, `ghcr.io` and `dl-cdn.alpinelinux.org` (the
  image), `registry.opentofu.org` and `github.com` (the provider), and the hosts to which these redirect a download, such as
  `pkg-containers.githubusercontent.com` and `release-assets.githubusercontent.com`.

Before you rely on CI:

- **Protect `main`** with a ruleset that requires a reviewed pull request. CI applies every push to `main`, also a direct one.
- **Limit who can push a branch:** the plan of a pull request runs the code of the branch with the admin token. A pull request from
  a fork gets no secrets of GitHub, so its plan fails.
- **After a cancelled apply,** the state may be locked, and lack what was just created: GitHub ends the step after
  10 seconds, which can be too short for `tofu` to finish. `scripts/plan <env>` then fails after five minutes with
  `workspace already locked (lock ID: "<organization>/<workspace>")`. A run that is still applying gives the same message: make sure that
  there is none. Then run `tofu -chdir=environments/<env> force-unlock <organization>/<workspace>`, not with the `ID` under
  `Lock Info`, and read a fresh plan before you apply. What it wants to create may exist already: see the next point.
- **When the backend refuses the state** at the end of an apply, OpenTofu leaves the state locked, and the last step of the run
  pushes the state once more. Unlock it as after a cancelled apply. When the push fails too, the next plan creates what exists
  already. Add it to the [adopt file](#adopt-files), and first delete the webhooks, links and GitHub integrations of that run in
  SonarQube: the adopt file does not cover them.
- **A new version of the provider or a tool:** [Update a version](DESIGN.md#update-a-version). CI fails when
  `.terraform.lock.hcl` lacks an entry, and does not write that file.

### What leaving the data means

A project with its gate, profiles, binding and new code definition, an application, a portfolio and a quality profile are
*forgotten* (`destroy = false`): they leave the state and stay in SonarQube, and the plan counts them as `to forget`
([why](DESIGN.md#forget-not-delete)). Everything else is deleted or reset.

| What leaves the data | In SonarQube |
|---|---|
| A project file | The project stays, with its history, gate, profiles, binding and new code definition. Its webhooks and links are deleted, and the groups of its data lose all access to it. |
| `gate`, a language of `profiles`, `alm` and `repo`, or `new_code_days` of a project | They stay. To change one, name another; to drop one, use the UI. |
| `webhooks`, `links`, `access` or `permissions` of a project, or one group of them | They are deleted. A group has nothing left on the project, also not what a template gave it. |
| An application or a portfolio | It stays. Delete it in the UI. |
| A quality profile | The profile stays. The rules of `activate` are switched off, those of `deactivate` on, and its editors lose their grants ([Retire or rename a quality profile](#retire-or-rename-a-quality-profile)). |
| A quality gate | It is deleted. Its projects fall back to the default gate. When it was the default gate itself, make another one the default in an earlier apply: in the same one, `Sonar way` can end up as the default. |
| A permission template | It is deleted. Projects keep the permissions that they got from it. For the default one: [two changes](#change-the-platform-data). |
| `is_default` of a gate, `default` of a template | `Sonar way` or `Default template` becomes the default, unless the data names another one. |
| A setting, a secured setting, the default new code definition | It is reset to SonarQube's default. |
| A GitHub integration | It is deleted, and SonarQube deletes every binding to it. |

A project, an application, a portfolio or a quality profile that was forgotten and comes back to the data must be in the
[adopt file](#adopt-files) first, also when OpenTofu created it: otherwise the apply fails. The gate, profiles, binding, permissions and
new code definition of a project need no entry.

### What is not managed

- **Users, group membership, tokens.** Users and groups come from SSO, tokens from the users. The data names groups, and users only as
  `editors` of a quality profile.
- **The licence, plugins, the server installation.** They belong to the deployment.
- **Custom rules.** Create them in the UI; a profile activates one by its key.
- **Editors of quality gates.** Only those of quality profiles are in the data.
- **The settings and the main branch of a project.** With one setting in the code, the provider resets every other setting of the
  project; the main branch follows the scanner.
- **Whatever no file describes.** It stays in SonarQube as it is, in every environment.

### Limits

- **GitHub only.** Other DevOps platforms are not built. Bindings need Developer edition or higher. The provider sets them through an
  endpoint that SonarQube deprecated in 2026.5 (`api/alm_settings/set_github_binding`): check before an upgrade of SonarQube that the
  provider supports the new one.
- **Project names.** `name` is set at creation only: the provider would replace the project, so a later change is ignored and
  the plan warns. Set `sonar.projectName` in the scanner, and the next analysis of the main branch renames the project.
- **Links.** Do not name a link `homepage`, `ci`, `issue`, `scm` or `scm_dev`, in any letter case: SonarQube keeps these for the scanner and refuses to
  delete them, so a later change of the link, of the project key or of the file fails the apply.
- **Quality profiles.** `parent` and `is_default` are set at creation only. The plan warns while `is_default` or the name differs in
  SonarQube. A changed `parent` is ignored without a warning, because the provider does not read it: change the parent in
  SonarQube too. A new profile with a new parent may be created before it: the apply fails, and the child stays in SonarQube without
  its parent. Delete it there and apply again.
- **Quality profile rules.** Five levels of profiles at most inherit from each other in the data; a deeper chain fails the plan. So does
  a rule parameter with `;` or `=` in its name or value: the provider sends parameters as `name=value;name=value`. More:
  [Change the rules of a quality profile](#change-the-rules-of-a-quality-profile).
- **Impacts and priority of a rule.** The provider activates a rule with a severity and params only. An apply of a rule, the
  first one included, removes its priority, and sets its impacts from the severity where the data has one (SonarQube 26.11).
- **Gate and profile names with `/`.** The gate or profile is managed, but it cannot be assigned to a project:
  the provider splits the association ID on `/`.
- **Built-in gates and profiles.** They are not in the data, so a project's `gate` and `profiles` cannot name
  one. Leave the attribute out and assign it in the UI.
- **Permissions.** Managed are permission templates, and the groups of a project (`access` and `permissions` in its
  [project file](#project-file)). There is no template per team: a template matches projects by a key pattern, and the keys carry no
  team. A template applies when a project is created; a later change of it needs a bulk re-apply in SonarQube. Grants to users and global
  permissions are not managed. The data cannot grant `architectureadmin`, which commercial editions have from 2026.5.
- **Web API v2.** The provider uses API v1, which refuses four settings. `sonar.multi-quality-mode.enabled` fails the plan;
  `sonar.auth.github.apiUrl`, `sonar.auth.github.webUrl` and `sonar.auth.gitlab.url` fail the apply. Set them in SonarQube.
- **Portfolios and applications.** Portfolios need Enterprise edition, applications Developer edition, or higher. One that lists
  project keys needs those projects to exist in SonarQube, in the data or not. Both are built after the projects of the data, but without
  an order to the project folders: apply a new project folder first.
- **Secrets in the state.** The state and a saved plan hold the secured settings and the GitHub secrets in plain text. Limit who can
  read the state backend.
- **Secrets in logs.** The provider sends every value in the URL. When the connection breaks, or SonarQube or a proxy answers with a 5xx
  or 429, while it sends a secured setting or a GitHub secret, OpenTofu prints that URL, unmasked. With `TF_LOG=DEBUG` it prints every URL, and
  the token with it. Keep the CI log as private as the secrets, never set `TF_LOG` in CI, and keep query strings out of the access log
  of a proxy in front of SonarQube.
- **A secret whose apply failed.** When an apply fails while it changes a secured setting, the next plan shows `No changes`, but SonarQube may
  still have the old value. Send it again with
  `scripts/plan <env> '-replace=module.platform.sonarqube_secured_setting.this["<key>"]'`, then `scripts/apply <env>`. After such a failure of a
  `webhook_secret`, set it in SonarQube: `-replace` would delete the bindings. A secret that somebody changes in SonarQube is not seen either.
- **Short and long names.** `access` and `permissions` of a project cannot name a group with fewer than 3 characters: the plan refuses it. Nothing
  refuses it in a project folder: there the apply fails, and so does every plan after it. A project whose key has more than 100 characters cannot have `profiles`.
- **Import blocks and the offline tests.** OpenTofu 1.13 cannot run an `import` with a mock provider, so `tofu test` does <!-- dev-only -->
  not cover `imports.tf`. A plan against a real instance does. <!-- dev-only -->
- **State size and plan time.** A project is one resource, plus one each for its gate, binding and new code definition, and one for each
  profile, webhook, link and group: 4.4 on average on an instance with 2,245 projects. With everything in one state (10,759
  resources there), the first plan took 3 min 51 s, and every later plan reads every project too. Most of that time is OpenTofu's own
  work, not API calls, and it grows faster than the number of projects, because all of them are behind one `module "project"` call: with made-up data, 340
  projects took 24 s of CPU time, 1,020 took 117 s and 2,040 took 429 s. Extrapolated, 10,000 projects would take over an hour. When that is too long,
  [split the root module](DESIGN.md#split-the-root-module).
