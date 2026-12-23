# bootstrap/

`sonar-iac-bootstrap` reads an existing SonarQube instance and writes the data files that OpenTofu applies: everything,
one kind, or the objects you name.

- It sends GET requests only: its HTTP session refuses every method that writes.
- It reads GitHub only when you ask for it with `--github-org`.
- It never runs OpenTofu and writes local files only ([Files it writes](#files-it-writes)).
- Nothing else depends on it. When the instance is adopted, you can delete the folder
  ([Decommission the bootstrap](#decommission-the-bootstrap)).

| You want to | Read |
|---|---|
| Fill an empty repository from the test instance | [Tutorial: bootstrap the test instance](#tutorial-bootstrap-the-test-instance) |
| Go in small steps, and try each in test before prod | [Go step by step](#go-step-by-step-platform-then-teams-test-before-prod) |
| Bring one kind, or a few gates, profiles or projects into the data | [Bootstrap one kind or a few objects](#bootstrap-one-kind-or-a-few-objects) |
| Take over what older code manages, with `moved` and `removed` blocks | [Take over the state of older code](#take-over-the-state-of-older-code) |
| Let GitHub say which team owns a project | [Sort projects into teams with GitHub](#sort-projects-into-teams-with-github) |
| Adopt a second environment that shares the data | [Initialise prod](../environments/README.md#initialise-prod) |
| Try it on the throwaway testbed | [Bootstrap against the testbed](#bootstrap-against-the-testbed) |
| Look up a command, a file or a message | [Reference](#reference) |

## Tutorial: bootstrap the test instance

You read the test instance into `platform/` and `teams/`, review the first plan and apply it. After the apply,
OpenTofu manages what the data describes and has changed nothing that the data matched.

### Before you begin

- `mise install` has run, and `environments/test` names your state
  backend and the URL of the test instance ([Tutorial: plan the test environment](../README.md#tutorial-plan-the-test-environment), steps 1 to 4).
- `.mise.local.toml` holds `SONAR_HOST` and `SONAR_TOKEN`. The token's user needs *Administer System* and
  *Browse* on every project: the run stops, and writes nothing, when it cannot read one.
- Below Enterprise edition, `environments/test/locals.tf` says `portfolios = {}` ([Team portfolios](../README.md#team-portfolios)).
  Else the first apply fails on the first team portfolio.

### 1. Read the instance

```bash
mise run bootstrap -- all --env test --team unowned
```

Every project goes into the team folder `unowned`, because the instance does not say which team owns a
project. If your GitHub repositories do, add `--github-org`
([Sort projects into teams with GitHub](#sort-projects-into-teams-with-github)). On an instance with 2,245 projects this takes about 20 seconds. The command ends with a summary:

```
Wrote 1 adopt file, 0 applications, 6 permission templates, 0 portfolios, 2245 projects, 124 quality gates, 66 quality profiles, 5 settings
Left as is
  gate with / in its name: 60  e.g. ACME_batch-1525: Gate 55/C; ...
```

`Left as is` lists what the instance has and the data cannot hold ([Left as is](#left-as-is)). Read it: most of it stays as it is in
SonarQube, but the first apply removes a tag that the data cannot hold and the priority of a rule.

### 2. Check and commit

```bash
scripts/check
scripts/test
git add platform teams environments
git commit -m "Bootstrap the data from the test instance"
```

### 3. Plan and apply

Give the values of the secured settings that `platform/generated/settings.json` lists, in
`TF_VAR_secured_setting_values` ([Environment variables](../README.md#environment-variables)). Then follow
[Plan and apply](../environments/README.md#plan-and-apply).

### What the first plan shows

On the instance above, the first plan was `2441 to import, 8318 to add, 2245 to change, 0 to destroy`, in just
under 4 minutes:

| Part | To import | To add |
|---|---|---|
| Gates, permission templates, settings | 130 | 17 |
| Quality profiles with their rules and editors | 66 | 681 |
| Projects with their gate and profile associations | 2,245 | 7,620 |

- **Imported:** quality gates, quality profiles, permission templates and projects, and applications and portfolios where the edition
  has them.
- **Added:** what has no `import` block, because an apply writes the value that the instance has already: settings, the new code
  definition, the default template, template grants, profile rules and editors, gate and profile associations, bindings. For the
  profile rules this was checked: what the bootstrap read after the apply was identical to what it read before.
- **Added, with a value that may be new:** `sonar.core.serverBaseURL`, which the environment sets to its `sonar_host`; the secured
  settings, with the values you give; on Enterprise edition, one portfolio `team-<team>` per team folder.
- **Changed:** every project gets the tag `team-<team>`, here `team-unowned`, and loses a tag that the data cannot hold. Nothing else
  may change.
- **Not measured:** bindings. That instance has no GitHub integration, so a binding was never applied again.
- **Destroyed:** always 0. Stop if it is not.

A second plan after the apply shows `No changes`, or takes away a permission that a template of the data cannot hold
([Left as is](#left-as-is)).

### 4. Sort the projects into teams

Create the team folders ([Add a team folder](../README.md#add-a-team-folder)) and move each project file with
`git mv`. Without [team defaults](../README.md#set-defaults-for-a-team), a move changes only the project's `team-<team>` tag. A project that can go moves to `teams/cleanup`
([Sort out unowned and cleanup projects](../README.md#sort-out-unowned-and-cleanup-projects)).

## How-to guides

### Go step by step: platform, then teams, test before prod

The tutorial does everything at once. To take smaller steps, bootstrap and apply a part, then the next. Do
[Before you begin](#before-you-begin) first. After each step, commit, then plan and apply as in
[Plan and apply](../environments/README.md#plan-and-apply). From the step that writes `settings.json` on,
`TF_VAR_secured_setting_values` must hold a value for each key of its `secured_settings`.

1. **The platform in test.** `mise run bootstrap -- platform --env test`, or one kind at a time:
   `templates`, `gates`, `profiles`, `settings`.
2. **The projects in test**, all with `projects --env test --team unowned`, sorted
   [with GitHub](#sort-projects-into-teams-with-github), or a few at a time
   ([Bootstrap one kind or a few objects](#bootstrap-one-kind-or-a-few-objects)).
3. **Applications and portfolios in test**, if you took one kind at a time in step 1: `applications` (Developer edition),
   `portfolios` (Enterprise edition). `platform` has written them already.
4. **The platform in prod.** Follow [Initialise prod](../environments/README.md#initialise-prod) with `managed = []` in
   `environments/prod/locals.tf`: prod then has the platform and no project.
5. **The teams in prod**, one or more at a time: add the team to `managed`
   ([Bring teams to prod one at a time](../environments/README.md#bring-teams-to-prod-one-at-a-time)).

A project needs its gate and profiles in `platform/`, and a profile its parent, unless that is built in. The bootstrap says
so when you name a profile without its parent, and `scripts/check teams` finds everything that is missing.

### Bootstrap one kind or a few objects

Every kind is a command: `gates`, `profiles`, `templates`, `settings`, `applications`, `portfolios`, `projects`. Without
names it writes all of the kind and replaces its file. With names it adds or updates those and leaves the rest; `settings` takes no
names:

```bash
mise run bootstrap -- gates --env test
mise run bootstrap -- gates "Strict" "Team gate" --env test
mise run bootstrap -- profiles "java/Team Java" --env test
mise run bootstrap -- projects acme:billing acme:shop --env test --team payments
```

A project's file goes into `teams/payments/data/generated/`, and its key into `environments/test/adopt.auto.tfvars.json`. A new
team folder is created and registered.

A project that a team folder holds already is rewritten where it is; `--team` is then not needed. The file keeps its `webhooks`,
`links`, `access`, `permissions` and `new_code_days`, which the bootstrap does not read. Every other attribute is written from the instance, so a
change that was never applied is lost. When the team has [defaults](../README.md#set-defaults-for-a-team), the file says `null` for
each that the project does not have, but not for these five: a default webhook of the team reaches the project with the next apply.

### Take over the state of older code

When older OpenTofu or Terraform code manages the instance already, its state has other addresses. A plan of this
code would destroy the old resources. `moves` reads the plan and prints the blocks that prevent it:

- `moved`, when this code builds the same object at another address;
- `removed` with `destroy = false`, when it does not: OpenTofu forgets the object, and it stays in SonarQube.

**When the older code used another provider,** choose first:

- **A fork, with the same resource types and attributes:** go on below, and after the `state push` of step 1 name this provider in the state. Without it, the
  plan destroys every object, and `moves` can only forget them:

  ```bash
  mise exec -- tofu -chdir=environments/test state replace-provider <old address> registry.opentofu.org/jdamata/sonarqube
  ```

- **Other resource types:** do not copy the state. Start with an empty one and follow the [tutorial](#tutorial-bootstrap-the-test-instance): the bootstrap reads the
  instance, not the state, and the plan imports what exists. Webhooks and links that you add to the data would be created a second time: delete them in
  SonarQube first. Then empty the old state with `tofu state rm`, which leaves SonarQube as it is. Never run `tofu destroy` there.

1. Stop the pipeline of the older code. Copy its state into the new, still empty backend, and keep the file as the backup.
   It holds secrets: store it outside the repository.

   ```bash
   tofu state pull > ~/before.tfstate                                    # in the old root module
   mise exec -- tofu -chdir=environments/test init
   mise exec -- tofu -chdir=environments/test state push ~/before.tfstate
   ```

2. Bootstrap the data. Use the secrets of the old state for a GitHub integration: with other ones it is forgotten, and
   the provider cannot import it. To go [step by step](#go-step-by-step-platform-then-teams-test-before-prod), do steps 3 to 5
   for the first part. What the data does not have yet is forgotten then, and imported by a later part.
3. Plan, but do not apply. The plan shows `to destroy`. When it stops with `Provider configuration not present`, the older code had a
   provider, or an alias of one, that this code lacks: copy that `provider` block into `environments/test/moves.tf` and plan again.
   Write the blocks from the plan:

   ```bash
   mise exec -- scripts/plan test
   mise exec -- tofu -chdir=environments/test show -json plan.tfplan | mise run bootstrap -- moves >> environments/test/moves.tf
   ```

   The summary names each object that would still be destroyed. Either the code declares it and the data lacks it: add it to
   the data, or accept the deletion. Or it is replaced, such as the rules of a profile whose parent was added.
4. Plan again. It must show `0 to destroy`, or only what you accepted in step 3. Read also what it changes and forgets, then apply.
5. Delete `moves.tf` and plan once more: `No changes`. Restore `.terraform.lock.hcl` if `git status` shows it. Remove the
   old root module without a `destroy`.

The plan counts objects and `moves` counts blocks, so one `removed` block can be several objects `to forget`. The rules of
quality profiles are forgotten and applied again with the same values.

Do the same for prod after test, with `prod` for `test` in every path and `MISE_ENV=prod` before every command.

`moves` also helps when a project becomes [a project folder](../teams/README.md#6-a-project-in-a-project-folder),
or when you rename a module call.

### Sort projects into teams with GitHub

When the custom property `service_id` of a repository names its owner, the bootstrap puts the project into the team
folder `s<service_id>`: `42` becomes `s42`. The name of the property is a constant in `src/sonar_iac_bootstrap/github.py`.

1. Create a token that can read the organization's custom properties: a fine-grained token with the organization
   permission *Custom properties* (read). Put it into `.mise.local.toml` as `GITHUB_TOKEN`.
2. Run the bootstrap with the organization. Repeat `--github-org` for more than one:

   ```bash
   mise run bootstrap -- all --env test --team unowned --github-org acme
   ```

3. Read the summary. A project without an owner is in the folder of `--team`, and `Left as is` counts the reasons.
   Where only the name of a repository fits, `teams/generated/github.json` lists the `candidates`. Compare their
   properties in the same file, then move the project's file with `git mv`.

The repository of a project is, in this order:

1. The one it is bound to in SonarQube.
2. The one whose organization and name are its key: `acme:billing` or `acme_billing` is `acme/billing`.

A repository that shares only the name is never used, because it may be another team's. A `service_id` that a folder
name cannot hold, such as `4.2` or `n/a`, is not used either: changed to fit, two owners could share a folder.

`teams/generated/github.json` holds every custom property of every repository that was read, and the repository of each project
([Files it writes](#files-it-writes)). To start afresh, delete the file. OpenTofu does not read it. To use it in a `.tf` file of `teams/`:

```hcl
locals {
  github     = jsondecode(file("${path.module}/generated/github.json"))
  properties = { for key, project in local.github.projects : key => local.github.repositories[project.repository] if can(project.repository) }
}
```

A project that a team folder holds stays there. To sort the projects that already lie in `unowned`, delete
their files in `teams/unowned/data/generated/` and run
`mise run bootstrap -- projects --env test --team unowned --github-org acme`: it writes them anew from the instance, so what was
written by hand in them is lost.

### Refresh the platform data

```bash
mise run bootstrap -- platform --env test
```

It rewrites the four files of `platform/generated/`, and `applications.json` and `portfolios.json` of `teams/generated/`, from the
instance, and every list of the adopt file but `projects`. Review the diff before you commit: what was never applied is lost, and a
[gate like another](../README.md#a-gate-like-another) gets all its conditions written out. To leave some objects alone, name the others
([Bootstrap one kind or a few objects](#bootstrap-one-kind-or-a-few-objects)).

Where `platform/*.tf` holds the values in HCL, nothing reads the JSON files. Use `--adopt-only` there.

### Bootstrap against the testbed

`../sonarqube-iac-testbed` runs a throwaway SonarQube with messy fake data on `http://localhost:9110` (login
`admin` / `admin`, Community Build). This repository uses only its instance and its credentials. Don't reset
or reseed the instance while someone else uses it.

1. Start it when it is down: `(cd ../sonarqube-iac-testbed && mise run up)`.
2. Create a throwaway worktree, so that the 2,000 generated project files and the state never reach a commit:

   ```bash
   git worktree add --detach ../iac-live && cd ../iac-live
   ```

   Take another name when `../iac-live` exists: somebody uses it.

3. Connect: `bootstrap/testbed.sh` (needs `curl` and `jq`; re-runnable; about 2 minutes). On the instance it
   creates a token and, through a group `iac-bootstrap`, gives `admin` *Browse* on every private project.
   Locally it writes `SONAR_HOST`, `SONAR_TOKEN` and a fake `TF_VAR_secured_setting_values` for the testbed's one
   secured setting to `.mise.local.toml`, and trusts the folder in mise.
4. Point the root module at the testbed with two git-ignored override files. The backend becomes a local
   file, and the team portfolios are dropped, which Community Build does not have:

   ```bash
   printf 'terraform {\n  backend "local" {}\n}\n' > environments/test/backend_override.tf
   printf 'locals {\n  portfolios = {}\n}\n' > environments/test/community_override.tf
   export TF_VAR_sonar_host=http://localhost:9110
   ```

   A second environment, such as `environments/prod`, needs both files too.
5. Follow the tutorial from step 1. Skip the commit.

When you're done: `cd - && git worktree remove --force ../iac-live`.

### Decommission the bootstrap

When every environment is adopted and new projects are added as files:

1. Delete `bootstrap/` and the `bootstrap` task in `mise.toml`.
2. Remove what the other files say about it: `git grep -in bootstrap -- ':!docs/DECISIONS.md'`.
3. Run `scripts/check` and `scripts/test`.

The `import` blocks and the adopt file can stay: an import of an object that the state holds does nothing.

## Reference

### Commands

```
sonar-iac-bootstrap all                                --env ENV [--adopt-only] [--team TEAM] [--github-org ORG]...
sonar-iac-bootstrap platform                           --env ENV [--adopt-only]
sonar-iac-bootstrap gates|templates|applications|portfolios [NAME...] --env ENV [--adopt-only]
sonar-iac-bootstrap profiles [LANGUAGE/NAME...]        --env ENV [--adopt-only]
sonar-iac-bootstrap settings                           --env ENV
sonar-iac-bootstrap projects [KEY...]                  --env ENV [--adopt-only] [--team TEAM] [--github-org ORG]...
sonar-iac-bootstrap moves < plan.json
```

Run it from the repository root, as `mise run bootstrap -- …` or `uv run --project bootstrap sonar-iac-bootstrap …`.

| Argument | Meaning |
|---|---|
| `SONAR_HOST`, `SONAR_TOKEN` | The instance to read, from the environment. With one file per environment ([Environment variables](../README.md#environment-variables)), `MISE_ENV` must name the same environment as `--env`, or the run stops. |
| `--env ENV` | The environment whose adopt file is written. `environments/ENV` must exist. |
| `--team TEAM` | The team folder for a project that no team folder holds yet. Required when the run has such a project, ignored for the others and with `--adopt-only`. Lower-case letters, digits and `-`, starting with a letter; not `generated` or `for`. |
| `--github-org ORG` | Read the custom properties of the organization's repositories and use `service_id` as the team; `--team` is then for the rest. Ignored with `--adopt-only`. |
| `GITHUB_TOKEN` | Needed by `--github-org`. |
| `GITHUB_API_URL` | Only for GitHub Enterprise Server: `https://<host>/api/v3`. Default `https://api.github.com`. It must be the URL that the GitHub integration in SonarQube has, or its bindings do not count. |
| `--adopt-only` | Write the adopt file and no data file: for an environment that shares the data with the one already bootstrapped. |

`all` is `platform` and `projects`; `platform` is every kind but the projects. `moves` reads the JSON of a plan and
prints HCL: it needs no instance and writes no file. Everything is read before anything is written, so a run that fails
while it reads leaves the files as they were.

### Files it writes

| Command | Files |
|---|---|
| `gates`, `profiles`, `templates` | `platform/generated/quality_gates.json`, `quality_profiles.json`, `permission_templates.json`, and the list of the same name in `environments/ENV/adopt.auto.tfvars.json` |
| `settings` | `platform/generated/settings.json` |
| `applications`, `portfolios` | `teams/generated/applications.json`, `portfolios.json`, and their adopt lists |
| `projects` | `teams/TEAM/data/generated/<key>.json` for each, and the adopt list `projects` |
| `projects` and `all` with `--github-org` | `teams/generated/github.json`: `projects` (project key => `repository`, or `candidates`) and `repositories` (`<organization>/<repository>` => custom properties). Entries are added and updated; one goes when its project is bound to a repository that was not read. |
| A new team | `teams/TEAM/data/` as a copy of `teams/_template/data`, and `teams/teams.tf` rewritten from the folder names |

A project's file name is the key in lower case, with every character outside `a-z0-9._-` as `_`, cut at 200 characters;
a second key with the same file name gets `-2`. Only the `generated/` folders are searched for a key: a project
that a `custom.tf` holds is written again as a file. In the same team the `custom.tf` entry wins over it; in
another team the plan refuses the key. The same goes for a project with a project folder `teams/<team>/<project>/`: delete the file
that the bootstrap wrote for it. The shapes are in [Project file](../README.md#project-file),
[Platform data files](../README.md#platform-data-files) and [Adopt files](../README.md#adopt-files). The adopt
file lists everything of the instance, whether the data holds it or not; a command with names adds only those. A file of a project that the instance no
longer has is never deleted.

### What it reads

| Object | In the data | Left out |
|---|---|---|
| Quality gates | Name, default flag, conditions | Built-in gates; gate editors |
| Quality profiles | Language, name, parent, default flag, editor groups and users, and the rules: what the profile activates, with a severity or a param only where it differs from what the profile would inherit, and what it deactivates of its parent | Built-in profiles; the impacts and the priority of a rule |
| Permission templates | Name, description, key pattern, the default for projects, group grants | Grants to `Anyone` (before SonarQube 2026.6), to users and to the project creator; a permission that a template of the data cannot hold, such as `architectureadmin`; the defaults for applications and portfolios |
| Global settings | Every setting that is set and whose key starts with `sonar.` or `provisioning.`; the keys of the secured settings, also those of `sonar.auth.*`; the new code definition | `sonar.core.id`, `sonar.core.startTime`; `sonar.core.serverBaseURL` (each root module sets it to its `sonar_host`); the other `sonar.auth.*` settings (they differ per environment); `sonar.multi-quality-mode.enabled` |
| Portfolios, applications | All, on an edition that has them | The `team-<team>` portfolios of the team folders (`teams/` derives them); sub-portfolios; application branches |
| Projects | Key, name, visibility, tags (without the `team-<team>` tag of any team folder), gate, profiles, GitHub binding | Permissions, settings, links, branches, new code definition, webhooks; a gate or profile that is the default |

### Left as is

| Line | Meaning | What to do |
|---|---|---|
| `gate with / in its name`, `profile with / in its name` | The project uses it, but the provider cannot assign such a name. | Nothing: the assignment stays. To manage it, rename the gate or profile in SonarQube and bootstrap the project again. |
| `built-in gate assigned`, `built-in profile assigned` | The project uses a built-in one that is not the default. Built-in objects are not in the data. | Nothing: the assignment stays. |
| `binding that is not GitHub`, `binding without <organization>/<repository>` | Only GitHub bindings to `<organization>/<repository>` are built. | Nothing: the binding stays. |
| `tag the data cannot hold` | A tag with a character outside lower-case letters, digits, `+` `#` `.` `-`. | The tags of a project are managed as one list, so the next apply removes this tag. To keep it, rename it in SonarQube and bootstrap the project again. |
| `permission template grants` | A grant to `Anyone`, to a user or to the project creator, or a permission that the data cannot hold. | Move a grant to a group in SonarQube, or do nothing. A permission that the data cannot hold, of a group that the data names, goes with the second apply: the plan after the first one shows it. |
| `settings` | A setting that only API v2 can set, one without a value, or one whose key does not start with `sonar.` or `provisioning.`. | Nothing: it stays as it is. |
| `settings of one environment` | A `sonar.auth.*` setting: sign-in endpoints and app IDs differ between test and prod, so they are not shared data. | It stays as it is. To manage it, add it to `settings` in `environments/<env>/locals.tf` of each environment ([Override a value in one environment](../environments/README.md#override-a-value-in-one-environment)), except the three that API v1 refuses ([Limits](../README.md#limits), Web API v2). |
| `no GitHub repository` | With `--github-org`: no repository has the project's key, or the one it is bound to is not among the repositories read: another organization or integration, or renamed. | Move the file to its team. Or delete it and run again with the organization in `--github-org`. |
| `GitHub repository of the same name only` | The name fits, the organization does not. | Compare the properties of the `candidates` in `teams/generated/github.json`, then move the file. |
| `GitHub repository without a usable service_id` | The property is missing or empty, has several values, or holds more than letters, digits and `-`. | Move the file. Or set the property in GitHub, delete the file and bootstrap the project again. |
| `quality profile whose parent must be in the data too` | A profile named without its parent. | Nothing when `quality_profiles.json` has the parent. Else run `profiles` with the parent, before you apply. |
| `rule whose priority the first apply removes` | A prioritized rule. The provider cannot set the priority, and activating a rule again removes it. | Set it again in SonarQube after the first apply, or leave the profile out of the data. |
| `sub-portfolios` | A portfolio inside a portfolio. | Manage it in the UI. |

### Troubleshooting

| Message | Cause | Fix |
|---|---|---|
| `SONAR_HOST and SONAR_TOKEN must be set` | The shell has no mise environment. | Run through `mise run` or `mise exec --`. |
| `N project(s) that do not exist or that the token cannot read, nothing written` | The token's user has no *Browse* on those projects, or they were deleted during the run. | Grant *Browse* through a group, and run again. |
| `projects that the instance does not have, nothing written: …` | A misspelled key. | Correct it. |
| `quality gates that the instance does not have, or that are built in, nothing written: …` | A misspelled name, or a built-in object, which is not in the data. | Correct the name. A profile is `<language>/<name>`. |
| `N project(s) that no team folder holds …: pass --team TEAM` | Projects are new to the data. | Name their team. |
| `GitHub answers 403` or `404 for the custom properties of ORG` | The name is misspelled, or the token cannot read the custom properties of that organization. | Correct the name, or give the token the organization permission *Custom properties* (read). |
| `environments/ENV is missing`, `teams/_template/data is missing` | The environment does not exist yet, or you are not in the repository root. | [Initialise prod](../environments/README.md#initialise-prod), steps 1 and 2, or change the folder. |
| The plan fails with `gate names a quality gate of …` | The project was bootstrapped before its gate or profile was in `platform/`. | Run `platform`, or `gates` and `profiles` with its name, then plan again. |

## Design

Why the bootstrap is as it is. The design of the rest: [DESIGN.md](../DESIGN.md).

- **It only reads.** It runs with the token of an administrator, so the limit is in the code: `ReadOnlySession` in `sonar.py` refuses every method
  but GET and HEAD, for GitHub too. Every change of SonarQube goes through a plan. `testbed.sh` is no part of this: it writes to the testbed.
- **It writes JSON.** The standard library writes it, and values are inert: a team can own the files. A writer for HCL was built and dropped, because
  alignment and escaping took 400 lines.
- **It writes no `import` blocks.** `imports.tf` is written once, with `for_each` over the adopt file. So the bootstrap knows no resource address, and test and
  prod import with the same blocks. What exists, and its IDs, differ per instance: hence one adopt file per environment.
- **It never runs OpenTofu.** A tool that only writes files can be reviewed as a diff, and needs no state. `moves` reads a plan on standard input, because the
  plan has old and new addresses already.
- **`moves` moves only what stays the same.** Two objects match when what names them is equal, and every attribute whose change would replace or reset the object
  (`IDENTITY` in `moves.py`). What `modules/` ignores, such as the name of a project, does not count. Profile rules are not moved: a moved rule was replaced, a forgotten one is applied again. A `removed` block
  [takes no instance key](https://opentofu.org/docs/language/resources/syntax/#removing-resources), so one block covers all instances of a resource.
- **It collects first and writes at the end,** and it stops rather than guess: a project it cannot read, a rule without its activation, an unknown
  error of a binding. A gap would look like a choice: a rule that was not read would be written to `deactivate` and switched off by the first apply, and a project or
  binding would be left out without a word. What the data cannot hold is reported under `Left as is`.
- **`null` for a team default that a project does not have.** Otherwise the default would change a gate or make a private project public.
- **GitHub names a team only when it is certain:** by the binding, or by organization and name together. A repository that shares only the name is a
  candidate for a person to look at: `acme:billing` once got the repository `other/billing` and its team.
- **It stops when `MISE_ENV` and `--env` differ.** Nothing else ties the connection to the adopt file, and after a clone the token of prod works on test.
- **It is a Python project of its own,** so that it can be deleted as one folder. The price is a second lock file.
