# environments/example

An example of a second environment: the same platform data (`modules/defaults`) and data files (`data/`)
as [environments/main](../main/README.md), plus what this instance changes. Copy it to
`environments/<env>` and keep only what you need (see [Add another environment](../../README.md#add-another-environment)).

| Where | What it shows |
|---|---|
| `main.tf`, `module "defaults"` `overlay` | Changes to the shared platform data: an extra permission set and standard group (`conventions`), standard tags replaced; this instance's own URL, with its secured settings and GitHub integration details commented (`instance`, `alm`). Maps merge per key, `null` removes a key, lists and scalars replace. |
| `main.tf`, `module "platform"` `after` | The template grants wait for a group this environment creates. |
| `main.tf`, `module "data"` | `extra_projects_dirs`: projects only this environment has (`projects/`). `folders`: a folder and its project in HCL instead of files, joining the same tree (`showcase/hcl` inherits `showcase/_defaults.yml`). `project_overrides`: fields that win over a project file. `exclude_projects` (commented): keys of `data/projects` not managed here. |
| `main.tf`, `module "stack"` | `conventions` after the overlay, applied to every project (the extra group and tag). `depends_on`: the content after the instance-wide resources and this environment's own group. |
| `custom.tf` | Resources only this environment has: the extra standard group, and a webhook on the extra project from `module.stack.projects`. |
| `projects/showcase/` | A folder tree: `_defaults.yml` (inherited by every project below), `_portfolio.yml` (a portfolio of what is below), `demo/_application.yml` (an application of the projects below), `demo/example_demo.yaml` (a project file). |
| `outputs.tf` | The resolved projects and the standard groups after the overlay. |

Run it like `environments/main`, with its own backend in `versions.tf` and its own `TF_VAR_*` values:

```bash
mise exec -- tofu -chdir=environments/example init
mise exec -- tofu -chdir=environments/example plan
```
