# environments/example

An example of a second environment: the same modules and data files (`data/`) as
[environments/main](../main/README.md), its own platform data, plus what this instance changes. Copy it to
`environments/<env>` and keep only what you need (see [Add another environment](../../README.md#add-another-environment)).

| Where | What it shows |
|---|---|
| `terraform.auto.tfvars.json` | This instance's platform data, every root variable once (`variables.tf`): `sonar_host`, `permission_template_name`; permission sets, standard groups (one of them, `example-auditors`, created in `custom.tf`), standard tags, a key pattern; global `settings` (its URL included), `multi_settings`, `field_settings`; one secured setting key; the new-code period; a managed GitHub integration and a key-only one (`alm`). A variable left out gets the default in `variables.tf`. |
| `main.tf`, `module "platform"` | Each root variable passed to its own input. |
| `main.tf`, `module "platform"` `after` | The template grants wait for a group this environment creates. |
| `main.tf`, `module "data"` | `extra_projects_dirs`: projects only this environment has (`projects/`). `project_overrides`: fields that win over a project file. `exclude_projects` (not used here): keys of `data/projects` not managed here. |
| `main.tf`, `module "stack"` | The conventions (root variables) and the `modules/data` outputs, one input each; the conventions apply to every project (the extra group and tag). `depends_on`: the content after the instance-wide resources and this environment's own group. |
| `custom.tf` | Resources only this environment has: the extra standard group, and a webhook on the extra project from `module.stack.projects`. |
| `projects/demo/example_demo.yaml` | The extra project, in the usual project file format: a setting, a link, main branch, new-code period. No roles or binding: the schemas only know `environments/main`'s names (SQ-54). |
| `outputs.tf` | The resolved projects. |
| `tests/example.tftest.hcl` | Plans the committed data against a mock provider (`mise run modules:test`), so the data passes every platform and project check. |

Run it like `environments/main`, with its own backend in `versions.tf` and its own secrets: `TF_VAR_secured_settings` with
`sonar.auth.github.clientSecret.secured`, `TF_VAR_alm_secrets` with `example-github`:

```bash
mise exec -- tofu -chdir=environments/example init
mise exec -- tofu -chdir=environments/example plan
```
