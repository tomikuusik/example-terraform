# environments/

Each folder `environments/<env>/<stack>` is one root module with its own state. An environment has three stacks,
always applied in this order:

| Stack | Manages | Reads |
|---|---|---|
| `platform` | Quality gates, permission templates, global settings, the default new code definition, GitHub integrations | `data/platform` |
| `profiles` | Quality profiles with their editors and their rules | `data/platform` (`quality_profiles.json`) |
| `projects` | Projects with their gate, profiles and binding; applications; portfolios | `data/projects`, which checks gate and profile names against `data/platform` |

Only `test` exists today. Every environment loads the same `data/`, so two environments differ only in what their
root modules say: the URL, the backend, the setting overrides, the integrations and the secrets.

| You want to | Read |
|---|---|
| Plan and apply a stack | [Plan and apply](#plan-and-apply) |
| Create `environments/prod` and adopt the production instance | [Initialise prod](#initialise-prod) |
| Bring a project from test to prod, or from prod's UI into the data | [Propagate projects into prod](#propagate-projects-into-prod) |
| Reset test after its database was cloned from prod | [Refresh test from prod](#refresh-test-from-prod) |
| Give one environment another value | [Override a value in one environment](#override-a-value-in-one-environment) |

## Plan and apply

Run from the `main` branch, in the order `platform`, `profiles`, `projects`, test before prod. `SONAR_TOKEN` is
the admin token of that
environment's instance; the URL is `sonar_host` in the root module's `variables.tf`. Once there is more than one
environment, put `MISE_ENV=<env> mise exec --` before every `tofu` command
([Environment variables](../README.md#environment-variables)).

```bash
tofu -chdir=environments/test/platform init
tofu -chdir=environments/test/platform plan -out=plan.tfplan
tofu -chdir=environments/test/platform apply plan.tfplan
```

Then the same three commands with `profiles`, then with `projects`, in the path. A change that touches one stack
needs only that stack.

- Run `init` again after a team folder was added: it is a new module.
- Read the plan before you apply it. `to destroy` is expected in two cases only: a gate, template, setting,
  editor grant, application or portfolio that left the data, and profile rules that are applied again
  ([Change the rules of a quality profile](../README.md#change-the-rules-of-a-quality-profile)). The first plan
  after a bootstrap must show `0 to destroy`.
- After a bootstrap, the first plan of a stack imports what the instance has and applies settings, grants,
  associations and bindings again with the values the data holds
  ([what the first plan shows](../bootstrap/README.md#what-the-first-plan-shows)).
- Plan every stack from time to time also without a change: the plan shows what someone changed in the UI.

A removal that crosses the stacks takes two changes in reverse order. To retire a quality gate, first give its
projects another gate and apply `projects`, then delete the gate and apply `platform`.

A plan line such as `8 to forget` is not a deletion: a project or a quality profile that left the data leaves the
state and stays in SonarQube ([What leaving the data means](../README.md#what-leaving-the-data-means)).

## Initialise prod

Test is a clone of prod, so the data that the bootstrap wrote from test describes prod too. Prod gets its own three
root modules and its own list of what to import. It gets no data of its own.

1. Copy the tracked files of the test environment. A plain `cp -R` would also copy `.terraform/`, override
   files and saved plans of test:

   ```bash
   mkdir environments/prod
   git archive HEAD environments/test | tar -x --strip-components=2 -C environments/prod
   ```

2. In each of `environments/prod/platform`, `environments/prod/profiles` and `environments/prod/projects`, edit:

   | File | Change |
   |---|---|
   | `backend.tf` | The workspace name: `sonarqube-prod-platform`, `sonarqube-prod-profiles`, `sonarqube-prod-projects`. No two root modules share a state. |
   | `variables.tf` | The default of `sonar_host`: the URL of the production instance. |
   | `variables.tf` | Also the descriptions that say `test`. |
   | `main.tf` (`platform` only) | The values of prod in `locals`: the details of prod's GitHub apps under the same `github_integrations` keys as test ([Manage a GitHub integration](../README.md#manage-a-github-integration)), and the setting overrides. Delete the overrides that only test needs. |
   | `main.tf` (`projects` only) | `portfolios`, when prod's edition differs from test's ([Team portfolios](../README.md#team-portfolios)). |
   | `adopt.auto.tfvars.json` | Nothing. The next step rewrites it. |

3. Create `.mise.prod.local.toml` with `SONAR_HOST`, `SONAR_TOKEN` and the secrets of prod, and move test's into
   `.mise.test.local.toml` ([Environment variables](../README.md#environment-variables)). From now on every
   command names its environment with `MISE_ENV`.

4. List what exists on the production instance. `--adopt-only` writes the three `adopt.auto.tfvars.json` files of
   `environments/prod` and no data file. The bootstrap sends GET requests only.

   ```bash
   MISE_ENV=prod mise run bootstrap -- all --env prod --adopt-only
   ```

5. Plan and apply `platform`, `profiles`, then `projects`, as in [Plan and apply](#plan-and-apply) with `prod` in the paths
   and `MISE_ENV=prod mise exec --` before each `tofu`.
   What the data holds and prod has is imported. What the data holds and prod lacks is created. What only prod
   has is left as it is: the plan does not show it.

6. Run `bin/check` and `bin/test`, then commit `environments/prod`. `tests/test_environments.py` keeps
   `imports.tf`, `providers.tf` and `terraform.tf` of the environments the same. The import blocks stay: an
   import of an object that is in the state already does nothing.

If prod has objects that test lacks and you want them managed, bootstrap the data from prod instead: run step 4
without `--adopt-only` (add `--team <team>` for projects that no team folder holds). That rewrites the shared
data from prod. Then run `MISE_ENV=test mise run bootstrap -- all --env test --adopt-only`.

## Propagate projects into prod

A project is managed in every environment as soon as its file is in `data/projects/<team>/generated/`. What
happens in prod depends on whether prod has the project already:

| Case | Do this | The prod plan shows |
|---|---|---|
| A new project, added as a file | Merge the pull request. Apply test, then prod. | `module.project["<key>"]` created |
| A project that the bootstrap wrote from test and prod has too | Nothing more: its key is in prod's `adopt.auto.tfvars.json` from [Initialise prod](#initialise-prod). | The project imported |
| A project that someone created in prod's UI later | `MISE_ENV=prod mise run bootstrap -- project <key> --env prod --team <team>`. It writes the project file and adds the key to prod's adopt list. Commit both. Apply test (it creates the project there), then prod. | The project imported |
| A project in the data that prod got after its adopt list was written | `MISE_ENV=prod mise run bootstrap -- project <key> --env prod --adopt-only`. Commit the adopt file. | The project imported |

To onboard an instance team by team and not all at once, bootstrap one project at a time into its team folder:

```bash
while read -r key; do
  MISE_ENV=test mise run bootstrap -- project "$key" --env test --team payments
done < payments-keys.txt
```

A project that no file describes stays in SonarQube untouched, in every environment.

When a create fails with `Could not create Project with key: "<key>". A similar key already exists`, the project
exists on that instance and its key is missing from that environment's adopt list: run the `--adopt-only` command
of the table.

## Refresh test from prod

A database clone replaces what the test instance holds, but not the test state. Objects with server-generated IDs
(quality profiles, permission templates) then no longer match the state. Copy the state from prod as well:

1. Restore the prod database into test and start SonarQube. Keep test closed to users and scanners.
2. For each stack, in the order `platform`, `profiles`, `projects`, copy the state from prod to test. Never copy
   in the other direction.

   ```bash
   tofu -chdir=environments/prod/platform state pull > platform.tfstate
   tofu -chdir=environments/test/platform state push -force platform.tfstate
   ```

3. Plan and apply each test stack. The only changes are the values that test states: its settings, and the
   details and secrets of its GitHub apps. A plan that destroys an integration means that test does not declare
   a key that prod has: add it, do not apply.
4. Delete the state files you pulled.
5. Apply the test licence again if the edition needs it, then reopen test.

Rules for the refresh:

- Run it from the `main` branch, and apply nothing to prod between the database dump and the state copy.
- The copied state holds prod's secrets, and prod's user tokens work on test after the clone. Protect the test
  state and the test instance to the prod standard.
- Before prod has a state, there is nothing to copy. After a clone, the quality profiles and permission
  templates of the test state hold IDs that are gone. Make OpenTofu forget and import them again:

  ```bash
  MISE_ENV=test mise exec -- tofu -chdir=environments/test/platform state rm \
    module.platform.sonarqube_permission_template.this
  MISE_ENV=test mise exec -- tofu -chdir=environments/test/profiles state rm module.quality_profiles
  MISE_ENV=test mise run bootstrap -- all --env test --adopt-only
  ```

  Then plan and apply the test stacks. The `profiles` plan imports every profile and applies its rules and editor
  grants again.

## Override a value in one environment

Shared values live in `data/`. A root module states only what differs, in the `locals` of its `main.tf`:

```hcl
locals {
  settings = merge(module.platform_data.settings, {
    "sonar.core.serverBaseURL"         = { value = var.sonar_host }
    "sonar.forceAuthentication"        = { value = "false" }
    "sonar.dbcleaner.weeksBeforeDeletingAllSnapshots" = null
  })
}
```

A value replaces the shared one. `null` means that this environment does not manage the setting; when an earlier
apply managed it here, the next apply resets it to the default of SonarQube. `sonar.core.serverBaseURL` is set
from `sonar_host`: override it here when the public URL differs from the URL that OpenTofu calls. A temporary
experiment is not an override: change the shared data on a branch and apply that branch to test only.
