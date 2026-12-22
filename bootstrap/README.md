# bootstrap/

`sonar-iac-bootstrap` reads an existing SonarQube instance and writes the data files that OpenTofu applies. It has
three commands: one project, the platform, or all.

- It sends GET requests only. Any other HTTP method is refused in code.
- It reads GitHub only when you ask for it with `--github-org`.
- It never runs OpenTofu and writes local files only ([Files it writes](#files-it-writes)).
- Nothing else depends on it. When the instance is adopted, you can delete the folder
  ([Decommission the bootstrap](#decommission-the-bootstrap)).

| You want to | Read |
|---|---|
| Fill an empty repository from the test instance | [Tutorial: bootstrap the test instance](#tutorial-bootstrap-the-test-instance) |
| Bring one project, or a team's projects, into the data | [Bootstrap one project](#bootstrap-one-project) |
| Let GitHub say which team owns a project | [Sort projects into teams with GitHub](#sort-projects-into-teams-with-github) |
| Adopt a second environment that shares the data | [Initialise prod](../environments/README.md#initialise-prod) |
| Try it on the throwaway testbed | [Bootstrap against the testbed](#bootstrap-against-the-testbed) |
| Look up a command, a file or a message | [Reference](#reference) |

## Tutorial: bootstrap the test instance

You export the test instance into `platform/` and `teams/`, review the first plan and apply it. After the apply,
OpenTofu manages what the data describes and has changed nothing that the data matched.

### Before you begin

- `mise install` has run, and `environments/test` names your state
  backend and the URL of the test instance ([Tutorial: plan the test environment](../README.md#tutorial-plan-the-test-environment), steps 1 to 4).
- `.mise.local.toml` holds `SONAR_HOST` and `SONAR_TOKEN`. The token's user needs *Administer System* and
  *Browse* on every project: the run stops, and writes nothing, when it cannot read one.

### 1. Export the instance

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

`Left as is` lists what the instance has and the data cannot hold ([Left as is](#left-as-is)). Read it: these
things stay as they are in SonarQube.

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

- **Imported:** quality gates, quality profiles and permission templates; projects. A plan line `0 to change`
  for them means the data matches the instance.
- **Added:** what the provider cannot import and what is safe to apply again: settings, the secured settings,
  the new code definition, the default template, template grants, profile rules and editors, gate and profile
  associations, bindings. Each is written with the value the instance has already. For the profile rules this
  was checked: an export after the apply was identical to the one before it.
- **Changed:** every project gets the tag `team-unowned`. Nothing else may change.
- **Not measured:** bindings. That instance has no GitHub integration, so a binding was never applied again.
- **Destroyed:** always 0. Stop if it is not.

A second plan after the apply shows `No changes`.

### 4. Sort the projects into teams

Create the team folders ([Add a team folder](../README.md#add-a-team-folder)) and move each project file with
`git mv`. A move changes only the project's `team-<team>` tag. A project that can go moves to `teams/cleanup`
([Sort out unowned and cleanup projects](../README.md#sort-out-unowned-and-cleanup-projects)).

## How-to guides

### Bootstrap one project

```bash
mise run bootstrap -- project acme:billing --env test --team payments
```

It writes the project's file into `teams/payments/data/generated/`, creates and registers the team folder when
it is new, and adds the key to `environments/test/adopt.auto.tfvars.json`. A project that a team folder
holds already is rewritten where it is; `--team` is then not needed. The gate and profiles it names must be in
`platform/`: run `platform` first on an empty repository.

To onboard an instance team by team and not all at once, loop over a list of keys:

```bash
while read -r key; do
  MISE_ENV=test mise run bootstrap -- project "$key" --env test --team payments
done < payments-keys.txt
```

### Sort projects into teams with GitHub

When the custom property `service_id` of a repository names its owner, the bootstrap puts the project into the team
folder `s<service_id>`: `42` becomes `s42`.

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

`teams/generated/github.json` keeps every custom property of every repository of the organization, as GitHub returns
it, and the repository of each project. A later run adds and updates entries. It drops one only when the project is
now bound to a repository that was not read. To start afresh, delete the file. Nothing reads it yet. To use it in a
`.tf` file of `teams/`:

```hcl
locals {
  github     = jsondecode(file("${path.module}/generated/github.json"))
  properties = { for key, project in local.github.projects : key => local.github.repositories[project.repository] if can(project.repository) }
}
```

A project that a team folder holds stays there. To sort the projects that already lie in `unowned`, delete
their files in `teams/unowned/data/generated/` and run the command again: it writes them anew from the instance, so a
change made by hand in them is lost.

### Refresh the platform data

```bash
mise run bootstrap -- platform --env test
```

It rewrites the six files of the platform data from the instance, and every list of the adopt file but `projects`. Review the diff
before you commit: a hand-made change that was never applied is overwritten.

Where `platform/*.tf` holds the values in HCL, nothing reads the JSON files it writes. Use `--adopt-only` there
([Limits of onboarding by hand](../teams/README.md#limits)).

### Bootstrap against the testbed

`../sonarqube-iac-testbed` runs a throwaway SonarQube with messy fake data on `http://localhost:9110` (login
`admin` / `admin`, Community edition). This repository uses only its instance and its credentials. Don't reset
or reseed the instance while someone else uses it.

1. Start it when it is down: `(cd ../sonarqube-iac-testbed && mise run up)`.
2. Create a throwaway worktree, so that the 2,000 generated project files and the state never reach a commit:

   ```bash
   git worktree add --detach ../iac-live && cd ../iac-live
   ```

3. Connect: `bootstrap/testbed.sh` (needs `curl` and `jq`; re-runnable; about 2 minutes). On the instance it
   creates a token and, through a group `iac-bootstrap`, gives `admin` *Browse* on every private project.
   Locally it writes `SONAR_HOST`, `SONAR_TOKEN` and a fake `TF_VAR_secured_setting_values` for the testbed's one
   secured setting to `.mise.local.toml`.
4. Point the root module at the testbed with two git-ignored override files. The backend becomes a local
   file, and the team portfolios are dropped, which Community edition does not have:

   ```bash
   printf 'terraform {\n  backend "local" {}\n}\n' > environments/test/backend_override.tf
   printf 'locals {\n  portfolios = {}\n}\n' > environments/test/community_override.tf
   export TF_VAR_sonar_host=http://localhost:9110
   ```

5. Follow the tutorial from step 1. Skip the commit.

When you're done: `cd - && git worktree remove --force ../iac-live`.

### Decommission the bootstrap

When every environment is adopted and new projects are added as files:

1. Delete `bootstrap/` and the `bootstrap` task in `mise.toml`.
2. In `pyproject.toml`, delete `[project.scripts]`, `[build-system]`, `[tool.hatch.build.targets.wheel]` and the
   two runtime dependencies, set `package = false` under `[tool.uv]`, and take `bootstrap` out of the mypy,
   pytest and ruff paths. In `scripts/check`, take `bootstrap` out of the ruff and shellcheck lines.
3. Remove the links to `bootstrap/README.md` from the other docs.
4. Run `uv lock`, `scripts/check` and `scripts/test`.

The `import` blocks and the adopt file can stay: an import of an object that the state holds does nothing.

## Reference

### Commands

```
sonar-iac-bootstrap platform    --env ENV [--adopt-only]
sonar-iac-bootstrap project KEY --env ENV [--team TEAM] [--github-org ORG]... [--adopt-only]
sonar-iac-bootstrap all         --env ENV [--team TEAM] [--github-org ORG]... [--adopt-only]
```

Run it from the repository root, as `mise run bootstrap -- …` or `uv run sonar-iac-bootstrap …`.

| Argument | Meaning |
|---|---|
| `SONAR_HOST`, `SONAR_TOKEN` | The instance to read, from the environment. With one file per environment ([Environment variables](../README.md#environment-variables)), `MISE_ENV` must name the same environment as `--env`, or the run stops. |
| `--env ENV` | The environment whose adopt file is written. `environments/ENV` must exist. |
| `--team TEAM` | The team folder for a project that no team folder holds yet. Required when there is one. Lower-case letters, digits and `-`, starting with a letter; not `generated` or `for`. Ignored for a project that a team folder holds. |
| `--github-org ORG` | Read the custom properties of the organization's repositories and use `service_id` as the team; `--team` is then for the rest. Ignored with `--adopt-only`. |
| `GITHUB_TOKEN` | Needed by `--github-org`. |
| `GITHUB_API_URL` | Only for GitHub Enterprise Server: `https://<host>/api/v3`. Default `https://api.github.com`. It must be the URL that the GitHub integration in SonarQube has, or its bindings do not count. |
| `--adopt-only` | Write the adopt file and no data file: for an environment that shares the data with the one already bootstrapped. |

`all` is `platform`, then every project. Everything is read before anything is written, so a run that fails
while it reads leaves the files as they were.

### Files it writes

| Command | Files |
|---|---|
| `platform` | `platform/generated/quality_gates.json`, `quality_profiles.json`, `permission_templates.json`, `settings.json`; `teams/generated/portfolios.json`, `applications.json`; every list of `environments/ENV/adopt.auto.tfvars.json` but `projects` |
| `project KEY` | `teams/TEAM/data/generated/<key>.json`; one more key in the `projects` list of `environments/ENV/adopt.auto.tfvars.json` |
| `all` | Both, with the `projects` list rewritten |
| `project` and `all` with `--github-org` | `teams/generated/github.json`: `projects` (project key => `repository`, or `candidates`) and `repositories` (`<organization>/<repository>` => custom properties). Entries are added and updated; one goes when its project is bound to a repository that was not read. |
| A new team | `teams/TEAM/data/` as a copy of `teams/_template/data`, and `teams/teams.tf` rewritten from the folder names |

A project's file name is the key in lower case, with every character outside `a-z0-9._-` as `_`, cut at 200 characters;
a second key with the same file name gets `-2`. Only the `generated/` folders are searched for a key: a project
that a `custom.tf` holds is written again as a file. In the same team the `custom.tf` entry wins over it; in
another team the plan refuses the key. The shapes are in [Project file](../README.md#project-file),
[Platform data files](../README.md#platform-data-files) and [Adopt files](../README.md#adopt-files). The adopt
files list everything of the instance, whether the data holds it or not. A file of a project that the instance no
longer has is never deleted.

### What it exports

| Object | Exported | Not exported |
|---|---|---|
| Quality gates | Name, default flag, conditions | Built-in gates; gate editors |
| Quality profiles | Language, name, parent, default flag, editor groups and users, and the rules: what the profile activates, with a severity or a param only where it differs from what the profile would inherit, and what it deactivates of its parent | Built-in profiles |
| Permission templates | Name, description, key pattern, the default for projects, group grants | Grants to `Anyone`, to users and to the project creator; the defaults for applications and portfolios |
| Global settings | Every setting that is set and whose key starts with `sonar.` or `provisioning.`; the keys of the secured settings; the new code definition | `sonar.core.id`, `sonar.core.startTime`; `sonar.core.serverBaseURL` and every `sonar.auth.*` setting (they differ per environment: each root module sets its own); `sonar.multi-quality-mode.enabled` |
| Portfolios, applications | All, on an edition that has them | The `team-<team>` portfolios of the team folders (`teams/` derives them); sub-portfolios; application branches |
| Projects | Key, name, visibility, tags (without the `team-<team>` tag of any team folder), gate, profiles, GitHub binding | Permissions, settings, links, branches, new code definition, webhooks |

### Left as is

| Line | Meaning | What to do |
|---|---|---|
| `gate with / in its name`, `profile with / in its name` | The project uses it, but the provider cannot assign such a name. | Nothing: the assignment stays. To manage it, rename the gate or profile in SonarQube and bootstrap the project again. |
| `built-in gate assigned`, `built-in profile assigned` | The project uses a built-in one that is not the default. Built-in objects are not in the data. | Nothing: the assignment stays. |
| `binding that is not GitHub`, `binding without <organization>/<repository>` | Only GitHub bindings to `<organization>/<repository>` are built. | Nothing: the binding stays. |
| `tag the data cannot hold` | A tag with a character outside lower-case letters, digits, `+` `#` `.` `-`. | The tags of a project are managed as one list, so the next apply removes this tag. To keep it, rename it in SonarQube and bootstrap the project again. |
| `permission template grants` | A grant to `Anyone`, to a user or to the project creator. | Nothing, or move the grant to a group in SonarQube. |
| `settings` | A setting that only API v2 can set, one without a value, or one whose key does not start with `sonar.` or `provisioning.`. | Nothing: it stays as it is. |
| `settings of one environment` | A `sonar.auth.*` setting: sign-in endpoints and app IDs differ between test and prod, so they are not shared data. | It stays as it is. To manage it, add it to `settings` in `environments/<env>/main.tf` of each environment ([Override a value in one environment](../environments/README.md#override-a-value-in-one-environment)). |
| `no GitHub repository` | With `--github-org`: no repository has the project's key, or the one it is bound to is not among the repositories read: another organization or integration, or renamed. | Add the organization with `--github-org`, or move the file to its team. |
| `GitHub repository of the same name only` | The name fits, the organization does not. | Compare the properties of the `candidates` in `teams/generated/github.json`, then move the file. |
| `GitHub repository without a usable service_id` | The property is missing or empty, has several values, or holds more than letters, digits and `-`. | Set it in GitHub and bootstrap the project again, or move the file. |
| `sub-portfolios` | A portfolio inside a portfolio. | Manage it in the UI. |

### Troubleshooting

| Message | Cause | Fix |
|---|---|---|
| `SONAR_HOST and SONAR_TOKEN must be set` | The shell has no mise environment. | Run through `mise run` or `mise exec --`. |
| `N project(s) that do not exist or that the token cannot read, nothing written` | A misspelled key, or the token's user has no *Browse* on those projects. | Correct the key, or grant *Browse* through a group, and run again. |
| `N project(s) that no team folder holds …: pass --team TEAM` | Projects are new to the data. | Name their team. |
| `GitHub answers 403` or `404 for the custom properties of ORG` | The name is misspelled, or the token cannot read the custom properties of that organization. | Correct the name, or give the token the organization permission *Custom properties* (read). |
| `environments/ENV is missing` | The environment has no root modules yet, or you are not in the repository root. | [Initialise prod](../environments/README.md#initialise-prod), steps 1 and 2. |
| The plan fails with `gate names a quality gate of …` | The project was bootstrapped before its gate or profile was in `platform/`. | Run `platform`, then the project again. |
