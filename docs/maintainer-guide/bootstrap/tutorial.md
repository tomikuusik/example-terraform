# Tutorial: bootstrap from an existing instance

Read an existing instance, generate the data files and apply a first plan that only imports. About an hour for the first run; nothing is written to SonarQube until the apply, and the apply only imports.

In this tutorial, you read an existing instance, generate the data files, and apply a first plan that only
imports what exists. It assumes an empty state, so no older OpenTofu code manages the instance. If one
does, follow [Take over an existing state](existing-state.md#take-over-an-existing-state) from step 5 instead.
It bootstraps prod, the default source; to bootstrap `test` first and onboard prod after it, set
`source_environment: test` and follow [Bootstrap from test first](onboarding.md#bootstrap-from-test-first).

## Before you begin

- Complete steps 1 and 2 of the [root tutorial](../../getting-started/maintainers.md): `.mise.local.toml`
  with `SONAR_HOST` and `SONAR_TOKEN`.
- The token's user needs *Browse* on every project. Projects it can't read stop `generate`, because every
  project must be imported.
- For GitHub: `gh auth login`, or `GH_TOKEN` in `.mise.local.toml`, with read access to the orgs' custom
  properties. Without GitHub, set `NO_GITHUB=1` for the `fetch` and `transform` steps; projects then get no
  `sof_code` or `service_id`.

Run every step through mise (`mise run bootstrap -- <step>`), so the variables in `.mise.local.toml` are
loaded. The scripts never read a dotenv file.

## 1. Configure the bootstrap

Edit `bootstrap/bootstrap.yaml`. Every key is optional; for the full list, see [Settings](../../reference/bootstrap.md#settings). Set at
least:

- `github.orgs`: the orgs whose repositories you read.
- `github.properties`: the names of the custom properties that hold `sof_code` and `service_id`.
- `github.match.key_patterns`, if your project keys don't follow `<org>:<repo>`, `FOO:<repo>`,
  `FOO_<repo>` or `<repo>`.
- `manage_alm`: leave it `false` for now. See
  [Manage the GitHub integration and bindings](github.md#manage-the-github-integration-and-bindings).

## 2. Read SonarQube and GitHub

```bash
mise run bootstrap -- fetch
```

The step writes the raw API data to `.bootstrap/prod/raw/`, and nothing else. Check that
`.bootstrap/prod/raw/sonarqube/unreadable.json` is `[]` and `unreadable_bindings.json` is `{}`. If the first lists
projects, give the token's user *Browse* on them and fetch again; for the second, see
[Troubleshooting](../troubleshooting.md#bootstrap-errors).

## 3. Match projects to repositories

```bash
mise run bootstrap -- transform
```

Open `.bootstrap/prod/reports/match.md`. It lists each project's repository (by binding or by key pattern), the
conflicts, and the projects without a match. If too few projects match, adjust
`github.match.key_patterns` and run `transform` again.

## 4. Generate the data files

```bash
mise run bootstrap -- generate
```

The step writes `data/`, the issue form, `environments/base.tfvars.json` (the platform data)
and `environments/prod/imports.tf`. It prints what the first plan must show, for example
`2262 import, 4006 idempotent, 0 new`.

Open `.bootstrap/prod/reports/config.md`. It says where each project went and why, what stays unmanaged, what to
check before the apply, and which secrets to provide. Put those secrets in `.mise.local.toml`.

To generate again after a change, add `FORCE=1`: without it, `generate` keeps every data file that exists
and writes only the rest ([Onboard step by step](onboarding.md#onboard-step-by-step)).

Delete the example environment: `git rm -r environments/example`. It shows every environment option against
the starter data, and its test in `mise run check` fails once `data/` and `environments/base.tfvars.json` hold
your instance. To add an environment later, copy `environments/prod`.

## 5. Plan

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
[expected ones](../../reference/bootstrap.md#expected-first-plan-updates).

## 6. Apply

1. Configure a real backend in `environments/prod/terraform.tf`.
2. Apply the plan:

   ```bash
   cd environments/prod
   mise exec -- tofu apply plan.tfplan
   ```

3. Delete `environments/prod/imports.tf`.
4. Commit the data files.

Next, sort out the `_cleanup`, `_conflict` and `_unowned` folders (see
[Clean up projects](../cleanup.md#sort-out-_cleanup-_conflict-and-_unowned)), then
[decommission the bootstrap](operations.md#decommission-the-bootstrap).
