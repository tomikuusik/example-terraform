# environments/example

An example of a second environment: the same modules and data files (`data/`) as
[environments/prod](../prod/README.md), the shared platform data (`../base.tfvars.json`) with its own differences over it, plus what this instance changes. Copy it to
`environments/<env>` and keep only what you need (see [Work with the environments](../../README.md#work-with-the-environments)).

| Where | What it shows |
|---|---|
| `terraform.auto.tfvars.json` | Where this instance differs from `../base.tfvars.json` (merged in `base.tf`): its `sonar_host`; a permission set and a standard group added (`example-auditors`, created in `custom.tf`); standard tags and a key pattern; `settings` with its URL, one value changed and one base key removed (`null`); `multi_settings` replacing the base's list; `field_settings`; one secured setting key; its new-code period; a managed GitHub integration and a key-only one (`alm`). `permission_template_name`, the other sets, groups and settings come from the base. |
| `main.tf`, `module "platform"` | Each root variable passed to its own input. |
| `main.tf`, `module "platform"` `after` | The template grants wait for a group this environment creates. |
| `main.tf`, the folders | The shared `data/quality_gates` and `data/quality_profiles`; none of `data/projects`' teams, its own `projects/demo` instead (environments differ by whole folders); views get its project keys. `depends_on`: the projects after the instance-wide resources and this environment's own group. |
| `custom.tf` | Resources only this environment has: the extra standard group, and a webhook on the extra project from `module.team_demo.projects`. |
| `projects/demo/` | Its own team folder, in the usual layout: `example_demo.tf` (public, tags, a setting, a link, main branch, new-code period; the conventions add the extra group and tag), `variables.tf`, `outputs.tf`, `terraform.tf`. |
| `outputs.tf` | What the conventions made of its projects. |
| `tests/example.tftest.hcl` | Plans the committed data against a mock provider (`mise run modules:test`): the merge with the base, and every platform and project check. |

Run it like `environments/prod`, with its own backend in `terraform.tf` and its own secrets: `TF_VAR_secured_settings` with
`sonar.auth.github.clientSecret.secured`, `TF_VAR_alm_secrets` with `example-github`:

```bash
mise exec -- tofu -chdir=environments/example init
mise exec -- tofu -chdir=environments/example plan
```
