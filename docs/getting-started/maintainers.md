# Quick start: maintainers

Connect the repository to a SonarQube instance and read your first plan in about ten minutes. Nothing changes in SonarQube: you stop before `bin/tofu-apply`. If `data/` is still the starter, start with the [bootstrap tutorial](../maintainer-guide/bootstrap/tutorial.md) (prod first, the default), or [Bootstrap from test first](../maintainer-guide/bootstrap/onboarding.md#bootstrap-from-test-first) to try the platform on `test` before prod.

## Before you begin

- Install [mise](https://mise.jdx.dev). It installs OpenTofu, Python and uv from `mise.toml`.
- Get an admin token for the instance: *Administer System*, plus *Browse* on every project, including new
  ones. For new projects, the default permission template must grant *Browse* to a group of the token's user.

## Steps

1. Create your local settings file and allow mise to load it:

   ```bash
   cp .mise.local.toml.example .mise.local.toml
   mise trust
   ```

2. In `.mise.local.toml`, set `SONAR_HOST` and `SONAR_TOKEN`. For the other variables, see
   [Environment variables](../reference/environment-variables.md).

3. Initialize the root module and create a plan:

   ```bash
   mise run tofu:plan -- prod
   ```

   `mise run` loads `.mise.local.toml`, so OpenTofu gets the connection details and secrets. `bin/tofu-plan`
   writes `environments/prod/plan.json` and stops if the plan deletes a project or profile.

4. Turn the plan into a spreadsheet:

   ```bash
   mise run plan:csv
   ```

5. Open `.reports/prod/plan.csv` and filter the `change` column. Risky rows (`delete`, `replace`, `forget`) come
   first.

Before your first `mise run tofu:apply -- prod`, replace the Artifactory placeholders of the backend in
`environments/prod/terraform.tf` ([Run OpenTofu in CI](../maintainer-guide/ci.md#run-opentofu-in-ci)).
