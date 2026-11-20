# environments/main

The root for the instance the data describes: provider, backend, secrets, and a call of
`modules/stack` with the platform data (`platform/`) and the data files at the repository root
(`config/`, `projects/`). Another environment is a copy of this directory that adds an overlay,
extra / excluded / overridden projects (README "Environments"). Groups and users are never
created: they exist in SonarQube (local, AD, SCIM) and are referenced by name.

| File | What |
|---|---|
| `main.tf` | `module "platform_data"` (platform/) and `module "stack"` |
| `moved.tf` | the move of the former root wiring into `module.stack` - delete once applied |
| `variables.tf` | connection, edition, permission template name, secrets |
| `outputs.tf` | `projects_resolved` - final merged config per project |
| `providers.tf`, `versions.tf` | provider and backend - **set a real backend before the first apply** |
| `terraform.auto.tfvars.json` | written by `bootstrap/generate/config/` (permission template name, edition) |
| `imports.tf` | written by `bootstrap/generate/imports.py` - apply once, then delete |

Secrets: `TF_VAR_secured_settings` (JSON map, keys from `platform/instance.tf`) and
`TF_VAR_alm_secrets` (JSON, per `platform/alm.tf` key), and the connection
(`TF_VAR_sonar_host`, `TF_VAR_sonar_token`) come from `.mise.local.toml` - run tofu by hand as
`mise exec -- tofu ...` so they are loaded (the tools never run tofu).
