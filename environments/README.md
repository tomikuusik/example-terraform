# environments/

Each folder `environments/<env>` is one root module with one state, for one SonarQube instance. It manages the quality gates, permission
templates, global settings, default new code definition and GitHub integrations (`module.platform`), the quality profiles with their
editors and rules (`module.quality_profiles`), the projects with all that a [project file](../README.md#project-file) holds
(`module.project`), the applications and the portfolios.

Only `test` exists. Every environment loads the same `platform/` and `teams/`. Its own are the URL, the backend, the adopt file, the
values in `locals.tf` (the teams it manages, setting overrides, integrations, portfolios), the project folders in `teams.tf`, and the
secrets, which are environment variables.

| You want to | Read |
|---|---|
| Plan and apply | [Plan and apply](#plan-and-apply) |
| Create `environments/prod` and adopt the production instance | [Initialise prod](#initialise-prod) |
| Let prod manage one team after the other | [Bring teams to prod one at a time](#bring-teams-to-prod-one-at-a-time) |
| Bring a project from test to prod, or from prod's UI into the data | [Propagate projects into prod](#propagate-projects-into-prod) |
| Reset test after its database was cloned from prod | [Refresh test from prod](#refresh-test-from-prod) |
| Give one environment another value | [Override a value in one environment](#override-a-value-in-one-environment) |

## Plan and apply

After a merge, CI does this for every environment of its matrix, in parallel ([CI](../README.md#ci)). By hand, run it from the
`main` branch, test before prod. `SONAR_TOKEN` is the admin token of that environment's instance;
the URL is `sonar_host` in the root module's `variables.tf`. Once there is more than one environment, put
`MISE_ENV=<env> mise exec --` before every command
([Environment variables](../README.md#environment-variables)).

```bash
scripts/plan test
scripts/apply test
```

- `scripts/apply` applies exactly the plan that `scripts/plan` saved. OpenTofu refuses it with `Saved plan is stale` when the state
  changed since: plan again. Both scripts take options of `tofu` ([Scripts](../README.md#scripts)).
- Read the plan before you apply it. `to destroy` is expected when
  - something left the data that is not forgotten ([What leaving the data means](../README.md#what-leaving-the-data-means));
  - profile rules are applied again ([Change the rules of a quality profile](../README.md#change-the-rules-of-a-quality-profile));
  - something changed that the provider can only replace: the URL of a link, a GitHub integration
    ([Manage a GitHub integration](../README.md#manage-a-github-integration)), the webhooks, links and access of a project whose key
    changes, the access of one that becomes private or public.

  The first plan must show `0 to destroy`.
- `to forget` deletes nothing in SonarQube ([What leaving the data means](../README.md#what-leaving-the-data-means)).
- The first plan imports what the adopt file lists, and applies settings, grants, rules, associations and bindings
  again with the values the data holds.
  An example: [what the first plan shows](../bootstrap/README.md#what-the-first-plan-shows). <!-- dev-only -->
- Plan from time to time also without a change: the plan shows what someone changed in the UI.

## Initialise prod

Test is a clone of prod, so the data that describes test describes prod too. Prod gets its own
root module and its own list of what to import. It gets no data of its own.

1. Copy the tracked files of the test environment. A plain `cp -R` would also copy `.terraform/`, override
   files and saved plans of test:

   ```bash
   mkdir environments/prod
   git ls-files -z environments/test | tar -c --null -T - | tar -x --strip-components=2 -C environments/prod
   ```

2. In `environments/prod`, edit:

   | File | Change |
   |---|---|
   | `backend.tf` | The name of the remote workspace: `sonarqube-prod`. Two environments never share a state. |
   | `variables.tf` | The default of `sonar_host`: the URL of the production instance. |
   | `locals.tf` | `managed`: the teams prod starts with, `[]` for the platform only ([Bring teams to prod one at a time](#bring-teams-to-prod-one-at-a-time)). The values of prod: `github_integrations`, `{}` as long as prod's integrations are the ones made in its UI, because the provider cannot import them; projects still name them in `alm` ([Manage a GitHub integration](../README.md#manage-a-github-integration)). The setting overrides, and `portfolios` when prod's edition differs from test's ([Team portfolios](../README.md#team-portfolios)). Delete the overrides that only test needs. |
   | `teams.tf` | The project folders `teams/<team>/<project>/` that prod gets: one module call and one key each. What prod has of them already needs an `import` block ([Adopt what the instance already has](../teams/README.md#7-adopt-what-the-instance-already-has)). |
   | `adopt.auto.tfvars.json` | Nothing. Step 4 replaces the list of test in it. |

3. Create `.mise.prod.local.toml` with `SONAR_TOKEN` and the secrets of prod, and move test's into
   `.mise.test.local.toml` ([Environment variables](../README.md#environment-variables)). From now on every
   command names its environment with `MISE_ENV`.
   The bootstrap needs `SONAR_HOST` there too. <!-- dev-only -->

4. List what exists on the production instance in `environments/prod/adopt.auto.tfvars.json`
   ([Adopt files](../README.md#adopt-files)). An object that the data and prod have and the list lacks makes the
   apply fail. Webhooks and links have no list: delete in prod those that the data holds for the teams in `managed`, or prod has them twice.
   The bootstrap writes the whole list, with GET requests only: `MISE_ENV=prod mise run bootstrap -- all --env prod --adopt-only`. <!-- dev-only -->

5. Plan and apply by hand as in [Plan and apply](#plan-and-apply): `MISE_ENV=prod mise exec -- scripts/plan prod`, then the
   same with `scripts/apply`. What the data holds and prod has is imported. What the data
   holds and prod lacks is created. What only prod has is left as it is: the plan does not show it.

6. In `.github/workflows/ci.yml`, let *Read secrets* read prod's secrets and choose how a change reaches prod:
   - At the same time as test: add `prod` to the last list of the matrix.
   - After test: leave the list as it is. A merge then applies to test only. When test is right, start the workflow by
     hand on `main` for `prod`, with *Apply*. A pull request then shows the plan of test only.

   Run `scripts/check`, then commit both. Keep `imports.tf`, `main.tf`, `outputs.tf`, `providers.tf`, `terraform.tf`
   and `.terraform.lock.hcl` the same in every environment, and give each its own instance and its own backend. The import blocks stay: an import of an object that is in the state already does nothing.
   `scripts/test` checks both rules. <!-- dev-only -->

If prod has objects that test lacks and you want them managed, add them to `platform/` or to a team folder, and to
prod's adopt file. The next apply of test creates them there.
<!-- dev-only:start -->

The bootstrap can write the data from prod instead: run it as in step 4 without `--adopt-only` (add `--team <team>` for
projects that no team folder holds). That rewrites the shared data. Then run
`MISE_ENV=test mise run bootstrap -- all --env test --adopt-only`.
<!-- dev-only:end -->

## Bring teams to prod one at a time

A root module says in `locals.tf` which teams of `teams/` it manages:

```hcl
locals {
  managed = ["payments", "search"]
}
```

`null` means every team, `[]` none; a name that is not a team fails the plan. The platform is always managed. `managed` covers the
projects in `teams/<team>/data/`: a project folder is managed in every environment whose `teams.tf` calls it. To bring a team to prod:

1. Get its projects right in test, with `managed = null` there or the team in the list.
2. Add the team to `managed` in `environments/prod/locals.tf`. The plan of prod imports its projects, adds the tag
   `team-<team>` to them and creates the team's portfolio. A project that is on the instance but not in the adopt file must be added there first
   ([Propagate projects into prod](#propagate-projects-into-prod)). Call the team's project folders in `environments/prod/teams.tf`.
   A webhook or link of the data that prod has already would be created a second time: delete it in prod first.
3. When every team is in, write `managed = null`, so that a new team reaches prod without this step.

An environment leaves out an application or portfolio until it manages the teams of all listed projects. When a listed project later
moves to a team that prod does not manage, prod forgets the application or portfolio.

What an environment stops managing stays in SonarQube, except the webhooks and links of its projects and the access of their groups: they are deleted. Before the
environment manages it again, its key must be in the adopt file.

## Propagate projects into prod

A project is managed as soon as its file is in `teams/<team>/data/generated/`, in every environment that manages the team. What
happens in prod depends on whether prod has the project already:

| Case | Do this | The prod plan shows |
|---|---|---|
| A new project, added as a file | Merge the pull request. | `module.project["<key>"]` created |
| A project in the data that prod has too | Nothing more: its key is in prod's `adopt.auto.tfvars.json` from [Initialise prod](#initialise-prod). | The project imported |
| A project that someone created in prod's UI later | Add its project file, and its key to `projects` in prod's `adopt.auto.tfvars.json`. Commit both. Test creates the project. | The project imported |
| A project in the data that prod got after its adopt file was written | Add the key to `projects` in prod's `adopt.auto.tfvars.json`. Commit the adopt file. | The project imported |

<!-- dev-only:start -->
The bootstrap does the last two: `MISE_ENV=prod mise run bootstrap -- projects <key> --env prod --team <team>` writes the
project file and adds the key; with `--adopt-only` it adds the key only.

<!-- dev-only:end -->
A project that no file describes stays in SonarQube untouched, in every environment.

When a plan or apply fails: [Fix a plan that fails](../README.md#fix-a-plan-that-fails).

## Refresh test from prod

A database clone replaces what the test instance holds, but not the test state. Objects with server-generated IDs
(quality profiles, permission templates) then no longer match the state. Copy the state from prod as well:

1. Restore the prod database into test and start SonarQube. Keep test closed to users and scanners.
2. Copy the state from prod to test, after a backup. Never copy in the other direction. Both root modules must be initialised on this
   machine: run `scripts/plan` for each first. The plan of test may fail, because its old state does not fit the restored database: only
   its `tofu init` counts here.

   ```bash
   MISE_ENV=test mise exec -- tofu -chdir=environments/test state pull > ~/test-before.tfstate
   MISE_ENV=prod mise exec -- tofu -chdir=environments/prod state pull |
     MISE_ENV=test mise exec -- tofu -chdir=environments/test state push -force -
   ```

3. Prod can manage less than test: a team that is not in its `managed`, or an integration that was made in its UI. The copied state lacks
   these, but the restored database has them. Write the adopt file of test again ([Adopt files](../README.md#adopt-files)). It does not cover
   integrations, webhooks and links, so delete in test's SonarQube each GitHub integration that test declares and prod does not, and the
   webhooks and links of each project that test manages and prod does not. Else the apply fails on the integration, and the project has
   the others twice.
   The bootstrap writes the file: `MISE_ENV=test mise run bootstrap -- all --env test --adopt-only`. <!-- dev-only -->
4. Plan and apply test, twice. The first plan writes the settings of test, resets a setting that only prod has, and replaces each GitHub
   integration (`1 to add, 1 to destroy`). The second creates the bindings that SonarQube deleted with them. An integration that is
   only destroyed, not replaced, is a key that prod has and test does not declare: add it, do not apply.
5. Delete `~/test-before.tfstate`: it holds secrets.
6. Apply the test licence again if the edition needs it, then reopen test.

Rules for the refresh:

- Run it from the `main` branch, and apply nothing to prod between the database dump and the state copy.
- The copied state holds prod's secrets, and prod's user tokens work on test after the clone. Protect the test
  state and the test instance to the prod standard.
- Before prod has a state, there is nothing to copy. After a clone, the quality profiles and permission
  templates of the test state hold IDs that are gone. Save the state, make OpenTofu forget them, with the rules and editor
  grants of the profiles, and import them again:

  ```bash
  MISE_ENV=test mise exec -- tofu -chdir=environments/test state pull > ~/test-before.tfstate
  MISE_ENV=test mise exec -- tofu -chdir=environments/test state rm \
    module.platform.sonarqube_permission_template.this module.quality_profiles
  ```

  Put their new IDs and keys in the adopt file of test ([Adopt files](../README.md#adopt-files)).
  The bootstrap does that: `MISE_ENV=test mise run bootstrap -- all --env test --adopt-only`. <!-- dev-only -->
  Delete in test's SonarQube the webhooks and links that the data holds, or the projects have them twice.

  Then plan and apply test, twice as in step 4. The plan imports every permission template and profile and applies the rules and
  editor grants of the profiles again. When test is right, delete `~/test-before.tfstate`: it holds secrets.

## Override a value in one environment

Shared values live in `platform/`. A root module states only what differs, in its `locals.tf`:

```hcl
locals {
  settings = merge(module.platform_data.settings, {
    "sonar.core.serverBaseURL"                        = { value = var.sonar_host }
    "sonar.forceAuthentication"                       = { value = "false" }
    "sonar.dbcleaner.weeksBeforeDeletingAllSnapshots" = null
  })
}
```

A value replaces the shared one. `null` means that this environment does not manage the setting; when an earlier
apply managed it here, the next apply resets it to the default of SonarQube. `sonar.core.serverBaseURL` is set
from `sonar_host`: override it here when the public URL differs from the URL that OpenTofu calls. A temporary
experiment is not an override: change the shared data on a branch and apply that branch to test only.

Quality gates and permission templates work the same way: `merge` replaces the whole gate or template. Quality profiles have one level
more, the language. Merge inside it: otherwise every other profile of that language leaves the environment, and its rules are switched
off.

```hcl
locals {
  quality_profiles = merge(module.platform_data.quality_profiles, {
    java = merge(module.platform_data.quality_profiles.java, {
      "Team Java" = { built_in_parent = "Sonar way core", activate = { "java:S100" = {} } }
    })
  })
}
```

`null` works for a setting only. Write every condition and attribute out: `like` works in `platform/` only, and nothing reports a misspelled attribute here. A gate or
profile that only one environment adds cannot be named in a project file, because `teams/` checks the names against `platform/`. The
default new code definition and the list of secured settings are the same in every environment.
