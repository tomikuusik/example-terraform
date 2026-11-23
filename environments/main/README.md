# environments/main

The root module for the instance the data describes. It sets up the provider, the backend and the secrets,
and calls `modules/stack` with the platform data (`platform/`) and the data folders at the repository root
(`config/`, `projects/`). To add another instance, see
[Add another environment](../../README.md#add-another-environment).

## Run OpenTofu

Run `tofu` in this directory through mise, so it loads `.mise.local.toml`:

```bash
mise exec -- tofu init
mise exec -- tofu plan -out=plan.tfplan
mise exec -- tofu apply plan.tfplan
```

Before the first apply, set a real backend in `versions.tf`.

## Files

| File | Contents |
|---|---|
| `main.tf` | `module "platform_data"` (`platform/`) and `module "stack"`. |
| `moved.tf` | The move of the former root wiring into `module.stack`, and the blocks `mise run moved:generate` writes between its markers. Delete them once applied. |
| `moved_imports.tf` | Written by `mise run moved:generate` where a move would still replace: `import` plus `removed { destroy = false }`. Delete it once applied. |
| `imports.tf` | Written by `bootstrap/generate/imports.py`. Apply it once, then delete it. |
| `variables.tf` | Connection, edition, permission template name, secrets. |
| `outputs.tf` | `projects_resolved`: the final merged configuration per project. |
| `providers.tf`, `versions.tf` | Provider and backend. |
| `terraform.auto.tfvars.json` | Permission template name and edition, written by `bootstrap/generate/config/`. No secrets; committed. |

## Variables

| Variable | Set through | Value |
|---|---|---|
| `sonar_host`, `sonar_token` | `TF_VAR_sonar_host`, `TF_VAR_sonar_token` | Connection. |
| `edition` | `terraform.auto.tfvars.json` | `community` (default), `developer`, `enterprise` or `datacenter`. Decides whether applications, portfolios and bindings are applied. |
| `permission_template_name` | `terraform.auto.tfvars.json` | Name of the instance's default project permission template. |
| `secured_settings` | `TF_VAR_secured_settings` | JSON map, keys from `platform/instance.tf`. |
| `alm_secrets` | `TF_VAR_alm_secrets` | JSON, one entry per `platform/alm.tf` key. |

All `TF_VAR_*` values come from `.mise.local.toml`. For a variable set in both a `TF_VAR_*` environment
variable and a `*.tfvars` file, the file wins.

Groups and users are never created here. They exist in SonarQube (local, AD or SCIM), and the data refers to
them by name.
