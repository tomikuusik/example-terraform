# environments/main

The root module for the instance the data describes. It sets up the provider, the backend and the secrets,
takes the platform data as its variables (`../base.tfvars.json`, with its own `terraform.auto.tfvars.json` over it:
`base.tf`), and calls `modules/platform` with one input
per value (their checks and the instance-wide resources), `modules/data` with the data folder (`data/`), and
`modules/stack` with the conventions and the data. To add another instance, see
[Add another environment](../../README.md#add-another-environment).

## Run OpenTofu

CI plans this environment on a pull request and applies it on `main`. To run it yourself:
`mise run tofu:check -- main`, `mise run tofu:plan -- main` and `mise run tofu:apply -- main`, or the same `bin/tofu-*` commands in Docker
([Run OpenTofu in Docker](../../README.md#run-opentofu-in-docker)).

The state is in Artifactory (`backend "remote"` in `terraform.tf`). Before the first apply, replace its
placeholders ([Run OpenTofu in CI](../../README.md#run-opentofu-in-ci)).

## Files

| File | Contents |
|---|---|
| `main.tf` | `module "platform"` (the instance-wide resources), `module "data"` (reads the data files) and `module "stack"` (applies the conventions; gates, profiles, projects, views). |
| `*.tf` (your own) | Resources only this environment has; they may use `local.*` (the merged platform data), `var.*`, `module.platform` and `module.stack` outputs. |
| `moved_layout.tf` | Moves the instance-wide resources from `module.stack` to `module.platform`. Delete it once applied. |
| `moved.tf` | Not committed: the blocks `mise run moved:generate` writes between its markers. Delete them once applied. |
| `moved_imports.tf` | Written by `mise run moved:generate` where a move would still replace: `import` plus `removed { destroy = false }`. Delete it once applied. |
| `imports.tf` | Written by `bootstrap/generate/imports.py`. Apply it once, then delete it. |
| `variables.tf` | Connection, the platform data (one variable per value, over the base), secrets. |
| `base.tf` | Merges `../base.tfvars.json` and the variables: maps by key (this root wins, `null` removes a key), any other variable replaced when set. The same file in every root. |
| `outputs.tf` | `projects_resolved`: the final merged configuration per project. |
| `terraform.tf` | OpenTofu and provider versions, backend. |
| `providers.tf` | Provider configuration. |
| `terraform.auto.tfvars.json` | Optional, not there yet: where production differs from the base. No secrets; committed. |
| `../base.tfvars.json` | The platform data every environment starts from: written whole by `bootstrap/generate/config/` from this instance, then edited by hand (a starter until then). No secrets; committed. |

## Variables

| Variable | Set through | Value |
|---|---|---|
| `sonar_host` | base | URL OpenTofu connects to (the bootstrap's `SONAR_HOST`). |
| `permission_template_name` | base | Name of the instance's default project permission template. |
| `permission_sets`, `standard_groups`, `standard_tags`, `project_key_pattern` | base | The conventions: permission sets, the groups on every project (and the default template), the tags on every project, the key pattern. |
| `settings`, `multi_settings`, `field_settings` | base | Global settings, the instance's URL and `sonar.auth.*` included. |
| `secured_setting_keys` | base | Keys of the secured settings. |
| `new_code_period` | base | The instance's new-code period; unset: not managed. |
| `alm` | base | GitHub integrations: key => `url`, `app_id`, `client_id`, or `managed = false`. |
| `secured_settings` | `TF_VAR_secured_settings` | JSON map, keys from `secured_setting_keys`. |
| `alm_secrets` | `TF_VAR_alm_secrets` | JSON, one entry per managed `alm` key. |

base: `../base.tfvars.json`, with this root's `terraform.auto.tfvars.json` over it.

The provider reads its token from `SONAR_TOKEN`. It and the `TF_VAR_*` values come from `.mise.local.toml`, `.env` (Docker) or the GitHub Environments `main` and `main-plan` (CI).
`secured_settings` and `alm_secrets` can instead be committed encrypted in `secrets.enc.json`
([Keep secrets encrypted in the repository](../../README.md#keep-secrets-encrypted-in-the-repository)). For a variable set in both a `TF_VAR_*` environment
variable and a `*.tfvars` file, the file wins.

Groups and users are never created here. They exist in SonarQube (local, AD or SCIM), and the data refers to
them by name.
