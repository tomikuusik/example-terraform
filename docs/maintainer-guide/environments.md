# Work with the environments

A change goes to `test` first, then `prod`. Per-environment files: [Environments reference](../reference/environments.md).

An environment is one root module per SonarQube instance. The repository has two, on the same `data/`:

| Environment | Instance | Its bootstrap |
|---|---|---|
| `prod` | The one the data describes. | Generates `data/` and the platform data, and `environments/prod/imports.tf`. |
| `test` | A second instance that runs the same data; a change goes there first. | Only adopts: `environments/test/imports.tf` for what the data files describe and the instance has. No data file. |

The bootstrap's source is `prod` unless `source_environment` in `bootstrap/bootstrap.yaml` says `test`: then test's
bootstrap generates `data/` and prod's only adopts it ([Bootstrap from test first](bootstrap/onboarding.md#bootstrap-from-test-first)).

[`environments/example`](../reference/environments.md#environmentsexample) is a sample, never applied: it shows every option once.

Every command that touches one instance takes the environment; without one it is `prod`:

| Command | Environment |
|---|---|
| `mise run tofu:init`, `tofu:check`, `tofu:plan`, `tofu:apply -- <env>` (`bin/tofu-*`) | Required. |
| `mise run plan:csv -- [<env>]` | `environments/<env>/plan.json` to `.reports/<env>/plan.csv`. |
| `mise run bootstrap -- <step> [<env>]`, `mise run moved:generate -- [--env <env>]` | `.bootstrap/<env>/`, `environments/<env>/imports.tf` ([Bootstrap](bootstrap/onboarding.md#bootstrap-another-environment)). |
| `mise run project:promote -- <env> <team>` (`sonar-iac promote`) | Moves `environments/<env>/projects/<team>` to `data/projects/<team>` and its keys out of every `unmanaged.auto.tfvars.json`, with `moved` blocks ([Tools reference](../reference/tools.md#projectpromote)). |
| `bin/sonar-usage [<env>]`, `bin/environments [<env>]` | The instance's project list; the environments `ci.yml` must have a job for. |
| CI | One job per environment. |

Commands on the shared data (`folders`, `issue-form`, `project:rename`, `project:cleanup`, `cleanup:candidates`)
take none: `data/` is the same for every environment. A rename checks the key pattern of each; a move writes its
`moved` block into each root; a delete writes one `removed` block, into the team folder, which each applies.

An environment keeps only what differs: its `terraform.auto.tfvars.json` over `environments/base.tfvars.json`
(`base.tf` merges them: maps by key, the environment wins, `null` removes a base key; any other variable, lists
included, replaced whole; `new_code_period = { type = "NONE" }` opts out of the base's period; a key in the base that
`base.tf` does not know fails the plan), its own `projects/<team>/`, its backend, secrets and state. A change to the base reaches
every environment: try it in `test`'s file first, then move it. `base.tf` rebuilds the base's `new_code_period`
object, because it may lack `value` and both branches of a conditional need one type.

The connection is per environment. In CI the GitHub Environment `<env>` holds `SONAR_TOKEN`. On a machine,
`SONAR_TOKEN_<ENV>` and `SONAR_HOST_<ENV>` (the name in upper case, `-` as `_`: `SONAR_TOKEN_TEST`) win over
`SONAR_TOKEN` and `SONAR_HOST`, so one `.mise.local.toml` holds every instance.

To add another environment:

1. Copy `environments/test` to `environments/<env>`: it shares all of `data/` because it has a `teams.tf`, which
   `mise run folders` keeps in step. For an instance with its own projects only, copy `environments/example`
   instead, delete `teams.tf` if there is one, and call the folders it manages in its `main.tf`.
2. Give it its own backend workspace in `terraform.tf`, and the GitHub Environments `<env>` and
   `<env>-plan` with its secrets ([Run OpenTofu in CI](ci.md#run-opentofu-in-ci)).
3. Write where it differs from `environments/base.tfvars.json` to its `terraform.auto.tfvars.json` (at least
   `sonar_host` (required: a root without its own, or any root but `prod` with prod's, fails the plan), `sonar.core.serverBaseURL` and the `sonar.auth.*` settings in `settings`,
   `secured_setting_keys`, the GitHub integration details in `alm`).
   Keep `base.tf` and `variables.tf` as copied: every root has the same two files (`mise run check` compares them).
4. Put resources only it has in their own `.tf` files next to `main.tf`; they may use the modules' outputs. Run
   `mise run folders`, then `mise run bootstrap -- all <env>` to adopt what its instance already has.
