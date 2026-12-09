# environments/test

The root module of the test instance: a second SonarQube that runs the same `data/` as
[environments/prod](../prod/README.md). A change is applied here first, then in `prod`.

| What | Where |
|---|---|
| The data (gates, profiles, projects, views) | `data/`, shared: `main.tf` calls the same folders as `main`'s, `teams.tf` every `data/projects/<team>` |
| Where this instance differs from the platform data | `terraform.auto.tfvars.json`, over `../base.tfvars.json`: its URL (`sonar_host`, required, and `sonar.core.serverBaseURL`), and whatever else differs (`sonar.auth.*`, `secured_setting_keys`, `alm`) |
| Projects only this instance has | `projects/<team>/`, called from `teams.tf` (`mise run folders`) |
| Views (applications, portfolios) only this instance manages yet | `applications/`, `portfolios/`, called from `teams.tf`; `mise run project:promote -- test --view <key>` moves one to `data/` |
| Its state | Its own backend workspace (`terraform.tf`) |
| Its test | `tests/test.tftest.hcl`: the same `data/` as `prod`, the committed `base.tfvars.json` with this root's `terraform.auto.tfvars.json` over it, against a mock provider (`mise run modules:test`) |
| Its secrets | The GitHub Environments `test` and `test-plan`, or `secrets.enc.json` here; on a machine `SONAR_TOKEN_TEST` (and `SONAR_HOST_TEST` for the bootstrap) in `.mise.local.toml`, else `SONAR_TOKEN` |

## Run OpenTofu

`mise run tofu:check -- test`, `mise run tofu:plan -- test`, `mise run tofu:apply -- test`; CI runs the same
scripts for every environment.

## Adopt the instance

`data/` is generated once, by the bootstrap's source (`prod` by default). For this instance the bootstrap only adopts what the data files
describe and the instance already has:

```bash
mise run bootstrap -- all test      # fetch to .bootstrap/test/, then environments/test/imports.tf
```

It writes no data file. What the instance lacks is created by the apply; what only this instance has is not
managed until it gets a file ([Bootstrap](../../bootstrap/README.md#bootstrap-another-environment)).
Apply `imports.tf` once, then delete it.

## Files

As in [environments/prod](../prod/README.md#files). `base.tf` and `variables.tf` are the same in every root, `unmanaged.tf` in
every root with a `teams.tf`; `teams.tf` is generated here too, because this root has one (`mise run folders`).
