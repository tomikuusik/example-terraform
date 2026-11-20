# environments/main

The root module. Reads the data files at the repository root (`config/`, `projects/`) and
applies them with the modules in `../../modules`. Groups and users are never created: they
exist in SonarQube (local, AD, SCIM) and are referenced by name.

| File | What |
|---|---|
| `main.tf` | module calls, plugin imports, edition checks |
| `locals.tf` | reads the data files; edition features |
| `variables.tf` | connection, edition, permission template name, secrets |
| `outputs.tf` | `projects_resolved` - final merged config per project |
| `providers.tf`, `versions.tf` | provider and backend - **set a real backend before the first apply** |
| `terraform.auto.tfvars.json` | written by `bootstrap/generate/config/` (permission template name, edition) |
| `imports.tf` | written by `bootstrap/generate/imports.py` - apply once, then delete |

Secrets: `TF_VAR_secured_settings` (JSON map, keys from `config/instance.yaml`) and
`TF_VAR_alm_secrets` (JSON, per `config/alm/<key>.yaml`), and the connection
(`TF_VAR_sonar_host`, `TF_VAR_sonar_token`) come from `.mise.local.toml` - run tofu by hand as
`mise exec -- tofu ...` so they are loaded (the tools never run tofu).
`instance_settings` (map) adds environment-specific global settings on top of
`config/instance.yaml`.
