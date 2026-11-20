# SonarQube configuration as code

OpenTofu (provider [`jdamata/sonarqube`](https://registry.terraform.io/providers/jdamata/sonarqube))
manages a SonarQube instance from YAML data files: one file per project, team defaults per
folder, instance-wide conventions, quality gates and profiles. **The data files are the
source of truth**: projects are created, changed, renamed and removed by editing them, by hand
or through the GitHub issue form → PR flow, with `tools/` as helpers.

No tool runs OpenTofu or talks to SonarQube: they read and write local files, and every
`tofu plan` / `apply` is run by hand.

## Setup

```bash
cp .mise.local.toml.example .mise.local.toml && mise trust   # then fill it in (see below)
cd environments/main
mise exec -- tofu init                                       # mise exec loads .mise.local.toml
mise exec -- tofu plan -out=plan.tfplan
mise exec -- tofu show -json plan.tfplan > plan.json
cd ../.. && mise run plan:csv                                # -> .reports/plan.csv, one row per resource
```

Configure a real backend in `environments/main/versions.tf` before the first apply.

### What to set in `.mise.local.toml`

All connection details and secrets are environment variables, defined in `.mise.local.toml`
(git-ignored; mise loads it for every `mise run ...` and `mise exec`). `.mise.local.toml.example` is the template.

| Variable | Required | Used by | Value |
|---|---|---|---|
| `SONAR_HOST` | yes | your tofu runs | URL of the SonarQube instance |
| `SONAR_TOKEN` | yes | your tofu runs | admin token: *Administer System* + Browse on every project, new ones too: the default template must grant it to a group of the token's user, and no other template's key pattern may match |
| `TF_VAR_sonar_host`, `TF_VAR_sonar_token` | yes | your tofu runs (provider) | keep as in the example: `"{{ env.SONAR_HOST }}"` / `"{{ env.SONAR_TOKEN }}"` |
| `TF_VAR_secured_settings` | once `config/instance.yaml` lists `secured_settings` | your tofu runs | JSON map `{"<key>.secured": "<value>"}` - the API never returns these values |
| `TF_VAR_alm_secrets` | once `config/alm/` has files | your tofu runs | JSON `{"<alm key>": {"client_secret", "private_key", "webhook_secret"}}` |

CI needs none of them: `check`, `validate` and `tools:test` run without SonarQube.

## Layout

| Path | What |
|---|---|
| `config/conventions.yaml` | permission sets, standard groups (→ set; also the default permission template), standard tags, `project_key_pattern` |
| `config/instance.yaml` | global settings (`settings`, `multi_settings`, `field_settings`), secured setting keys (values via `TF_VAR_secured_settings`), new-code period |
| `config/quality_gates/<slug>.yaml` | one gate per file (`-2`, `-3`, … when two names give the same slug); at most one `is_default` (none: the built-in default stays) |
| `config/quality_profiles/<lang>/<slug>.yaml` | one profile per file (slug clashes as for gates): name, parent, default, editors; its rules are tuned in the UI |
| `config/alm/<key>.yaml` | GitHub integration; secrets via `TF_VAR_alm_secrets` |
| `config/applications/`, `config/portfolios/` | Developer / Enterprise edition only |
| `projects/<team>/` | the projects of one team or service; `_team.yml` = defaults for every project in the folder |
| `projects/_<name>/` | folders starting with `_` (e.g. projects waiting for an owner) are not offered as teams in the issue form |
| `projects/<folder>/<KEY>.yaml` | one project; file name = key with `:` → `_` (`__2`, `__3`, … when two keys give the same name; the key inside the file is what counts). |
| `schemas/` | **generated** JSON Schemas + issue form dropdowns (`mise run schemas`) |
| `environments/main/` | the root module ([README](environments/main/README.md)) |
| `modules/platform` | permission template, gates, profiles, settings, GitHub integration |
| `modules/project-factory` | reads `projects/`, applies precedence, one `module.project` per key |
| `modules/project` | one project: tags, settings, permissions, gate, profiles, links, main branch, new-code period, GitHub binding |
| `modules/views` | applications and portfolios |
| `tools/` | day-to-day tools: schemas, issue form, project rename, plan → CSV ([README](tools/README.md)) |
| `.github/` | issue form → PR flow, CI validation |

Every directory with `.tf` files has `main.tf`, `locals.tf`, `variables.tf` and `outputs.tf`.
`config/conventions.yaml` and `config/instance.yaml` start as an empty skeleton, so CI can validate.

## Project files

```yaml
# projects/s4711/my-org_billing.yaml
key: my-org:billing          # matches GitHub repo my-org/billing
name: Billing Service
sof_code: SOF-12             # from GitHub custom properties -> tag sof-sof-12
service_id: "4711"           #                                -> tag service-4711
quality_gate: strict         # slug = file name in config/quality_gates/
quality_profiles: { java: my-java }
tags: [pci]
group_roles: { Team Search: reader }   # group => permission set (config/conventions.yaml)
user_roles: { ci-billing: scanner }
exclude_standard_groups: []
settings: { sonar.dbcleaner.daysBeforeDeletingClosedIssues: "90" }
multi_settings: { sonar.exclusions: ["**/generated/**", "**/*.min.js"] }   # multi-value settings
field_settings:                                                          # field sets, e.g. issue exclusions
  sonar.issue.ignore.multicriteria: [{ ruleKey: "java:S1135", resourceKey: "**/legacy/**" }]
links: { Runbook: https://wiki.example.com/billing }
main_branch: master
new_code_period: { type: NUMBER_OF_DAYS, value: "14" }
binding: { alm: my-github, repository: my-org/billing }   # Developer edition+, alm = file in config/alm/
```

**Precedence:** `_team.yml` → project file. Maps (`group_roles`, `settings`, `multi_settings`, ...) merge key by
key; tags are the union of `standard_tags`, the team's, the project's and the ones derived
from `sof_code` / `service_id` (lower-cased, characters SonarQube rejects become `-`).
Standard groups from `conventions.yaml` are on every project unless listed in
`exclude_standard_groups`.

## Day to day

- **Add a project:** a new file under `projects/<team>/` (or the issue form → PR flow),
  `tofu plan` / `tofu apply` by hand in `environments/main` (`mise exec -- tofu ...`).
- **Add a gate, profile or service folder:** add the file / folder, `mise run schemas`.
- **Move a project to another team:** move its file to the other folder (the state address is
  the key, so moving changes nothing but the folder defaults).
- **Delete a project:** delete its file and its key in applications / portfolios (or the issue
  form, action `delete`). `sonarqube_project` has `prevent_destroy`, and OpenTofu cannot `removed {}`
  a single module instance, so before the apply remove it from the state
  (`tofu -chdir=environments/main state rm 'module.project_factory.module.project["KEY"]'`; the PR
  says so). The project stays in SonarQube - delete it there if wanted.
- **A user leaves:** remove their `user_roles` entries in the same change that deactivates them.
  SonarQube drops a deactivated user's grants, so the plan creates them again and the apply
  fails ("User with login '...' is not found").
- **Rename a project key:** `mise run project:rename -- OLD NEW` (or the issue form, action `rename`): changes the file, its name,
  the applications / portfolios listing it, and adds a `moved` block from
  `module.project_factory.module.project["OLD"]` to `["NEW"]`, so the provider renames the key
  in place; attached permissions / links / associations are recreated.

Checks: `mise run check` (pre-commit: schemas, generated files up to date, ruff, mypy, `tofu fmt`,
`tofu validate`), `mise run tools:test` (every `test_*.py`). CI runs both.

### When a plan fails after a change in the UI

The provider errors on some objects changed outside OpenTofu instead of planning a fix:

| Error | Cause | Fix |
|---|---|---|
| `No quality gate has been found for name X` | gate renamed in the UI (gates are read by name) | rename it back in the UI |
| `Project 'X' not found` (reading an association) | project deleted in the UI | `tofu state rm 'module.project_factory.module.project["X"]'`; the plan recreates it (its history is gone) |
| `User with login 'X' is not found` | user deactivated | remove their `user_roles` entries |
| `Insufficient privileges` reading a project just created | the token's user has no Browse on it (template, above) | grant it, then `tofu untaint` the project: it exists, a replace would hit `prevent_destroy` |

## Limits

- Only GitHub is supported as DevOps platform. The provider cannot import a GitHub
  integration: an existing one stays unmanaged (no file in `config/alm/`), with its bindings.
- Only the default project permission template is modelled.
- The provider uses the v1 Web API, so what only v2 sets cannot be managed (the schemas refuse it):
  the permission `architectureadmin` (listed, never granted) and the setting
  `sonar.multi-quality-mode.enabled` (MQR mode).
- Project grants to logins with upper-case letters (`user_roles`) are refused: provider 0.16.30
  creates them but cannot read them back, so every apply would fail. Grant through a group.
- The modules ignore later changes of a profile's `parent`: the importer cannot read it
  back, and changing it meant destroy + recreate anyway.

## Not managed on purpose

- **Rules in quality profiles and custom rules**: OpenTofu creates a profile (it starts with its
  parent's rules); admins and the profile's `editors` tune its rules in the UI. A real profile
  holds hundreds of activations that break on SonarQube upgrades (deprecated, removed, re-keyed
  rules), and the UI shows rule docs, comparison and a changelog (`api/qualityprofiles/changelog`).
- **Gate editors**: gates are code, so a UI edit by an editor would be reverted by the next apply.
- **Plugins**: part of the server deployment (image, Helm); installing one needs a restart.
