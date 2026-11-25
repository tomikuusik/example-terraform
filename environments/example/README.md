# environments/example

An example of a second environment: the same modules and data files (`data/`) as
[environments/main](../main/README.md), its own platform data, plus what this instance changes. Copy it to
`environments/<env>` and keep only what you need (see [Add another environment](../../README.md#add-another-environment)).

| Where | What it shows |
|---|---|
| `terraform.auto.tfvars.json` | This instance's platform data, one root variable each (`variables.tf`): its URL (`sonar_host`, `sonar.core.serverBaseURL` in `settings`), a permission set and standard group of its own, standard tags. Its secured setting keys (`secured_setting_keys`) and GitHub integrations (`alm`) go here too. A variable it leaves out has the default in `variables.tf`. |
| `main.tf`, `module "platform"` | Each root variable passed to its own input. |
| `main.tf`, `module "platform"` `after` | The template grants wait for a group this environment creates. |
| `main.tf`, `module "data"` | `extra_projects_dirs`: projects only this environment has (`projects/`). `project_overrides`: fields that win over a project file. `exclude_projects` (not used here): keys of `data/projects` not managed here. |
| `main.tf`, `module "stack"` | The conventions (root variables) and the `modules/data` outputs, one input each; the conventions apply to every project (the extra group and tag). `depends_on`: the content after the instance-wide resources and this environment's own group. |
| `custom.tf` | Resources only this environment has: the extra standard group, and a webhook on the extra project from `module.stack.projects`. |
| `projects/demo/example_demo.yaml` | The extra project, in the usual project file format. |
| `outputs.tf` | The resolved projects. |

Run it like `environments/main`, with its own backend in `versions.tf` and its own `TF_VAR_*` values:

```bash
mise exec -- tofu -chdir=environments/example init
mise exec -- tofu -chdir=environments/example plan
```
