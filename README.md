# SonarQube configuration as code

OpenTofu (provider [`jdamata/sonarqube`](https://registry.terraform.io/providers/jdamata/sonarqube))
manages a SonarQube instance from YAML data files: one file per project, team defaults per
folder, instance-wide conventions, quality gates and profiles. **The data files are the
source of truth**: projects are created, changed, renamed and removed by editing them, by hand
or through the GitHub issue form → PR flow, with `tools/` as helpers.

The data is **bootstrapped once from an existing instance** (plus GitHub repository custom
properties) by [`bootstrap/`](bootstrap/README.md), and the first apply only imports what exists.
After that `bootstrap/` can be deleted ([Decommission](bootstrap/README.md#decommission)):
nothing else depends on it. It only sends GET requests to SonarQube and GitHub (enforced: any
other HTTP method is refused). No tool runs OpenTofu or writes to SonarQube; every `tofu plan` /
`apply` is run by hand.

## Bootstrap

```bash
cp .mise.local.toml.example .mise.local.toml && mise trust   # then fill it in (see below)
$EDITOR bootstrap/bootstrap.yaml  # github.orgs, property names, cleanup_after_days
mise run bootstrap -- all         # fetch -> transform -> generate (read-only, local files only)
```

### What to set in `.mise.local.toml`

All connection details and secrets are environment variables, defined in `.mise.local.toml`
(git-ignored; mise loads it for every `mise run ...`). `.mise.local.toml.example` is the template.

| Variable | Required | Used by | Value |
|---|---|---|---|
| `SONAR_HOST` | yes | fetch, your tofu runs | URL of the SonarQube instance |
| `SONAR_TOKEN` | yes | fetch, your tofu runs | admin token: *Administer System* + Browse on every project, new ones too: the default template must grant it to a group of the token's user, and no other template's key pattern may match |
| `TF_VAR_sonar_host`, `TF_VAR_sonar_token` | yes | your tofu runs (provider) | keep as in the example: `"{{ env.SONAR_HOST }}"` / `"{{ env.SONAR_TOKEN }}"` |
| `GH_TOKEN` | no | `bootstrap/fetch/github.py` (via `gh api`) | read access to the orgs' custom properties; default: your `gh auth login` (GitHub Enterprise: `GH_ENTERPRISE_TOKEN`) |
| `TF_VAR_secured_settings` | once `platform/instance.tf` lists `secured_settings` | your tofu runs | JSON map `{"<key>.secured": "<value>"}` - the API never returns these values |
| `TF_VAR_alm_secrets` | only with `manage_alm: true` | your tofu runs | JSON `{"<alm key>": {"client_secret", "private_key", "webhook_secret"}}` |

`.bootstrap/reports/config.md` lists exactly which secret keys the generated data needs.
CI needs none of them: `check`, `validate` and `tools:test` run without SonarQube.

| Step | Scripts | Result |
|---|---|---|
| `fetch` | `bootstrap/fetch/sonarqube.py`, `bootstrap/fetch/github.py` | raw API data in `.bootstrap/raw/` - nothing else |
| `transform` | `bootstrap/transform/github_properties.py`, `bootstrap/transform/match_projects.py` | `<org>:<repo>` → `sof_code` / `service_id`, matched to project keys (`.bootstrap/derived/`, `.bootstrap/reports/match.md`) |
| `generate` | `bootstrap/generate/config/`, `tools/schemas.py`, `bootstrap/generate/imports.py` | `config/`, `projects/`, `schemas/`, `environments/main/terraform.auto.tfvars.json`, `environments/main/imports.tf` (from the data + raw data, no plan needed), `.bootstrap/reports/config.md` |
| *(you)* | `tofu plan` | plan of `environments/main` against an empty state → `plan.json` |
| `plan:csv` | `tools/plan_csv.py` | `.reports/plan.csv`: one row per resource - import / move / create / update / replace / delete - for Excel |

The plan, by hand (`mise exec` loads `.mise.local.toml`):

```bash
cd environments/main
mise exec -- tofu init
mise exec -- tofu plan -out=plan.tfplan
mise exec -- tofu show -json plan.tfplan > plan.json
```

Then `mise run plan:csv` and open `.reports/plan.csv` (filter the `change` column).
Read the two reports, put the secret values into `.mise.local.toml`, re-run `generate` (with
`FORCE=1`) and plan until the plan shows **0 to destroy** and only updates you accept. Configure a real backend in
`environments/main/versions.tf`, apply yourself, delete `imports.tf`, commit.
Details: [bootstrap/README.md](bootstrap/README.md).

## Layout

| Path | What |
|---|---|
| `platform/conventions.tf` | permission sets, standard groups (→ set; also the default permission template), standard tags, `project_key_pattern` |
| `platform/instance.tf` | global settings (`settings`, `multi_settings`, `field_settings`), secured setting keys (values via `TF_VAR_secured_settings`), new-code period |
| `platform/alm.tf` | GitHub integrations; secrets via `TF_VAR_alm_secrets` |
| `config/quality_gates/<slug>.yaml` | one gate per file (`-2`, `-3`, … when two names give the same slug); at most one `is_default` (none: the built-in default stays) |
| `config/quality_profiles/<lang>/<slug>.yaml` | one profile per file (slug clashes as for gates): name, parent, default, editors; its rules are tuned in the UI |
| `config/applications/`, `config/portfolios/` | Developer / Enterprise edition only |
| `projects/s<service_id>/` | the projects of one service (from the GitHub match); `_team.yml` = defaults for every project in the folder |
| `projects/_cleanup/` | no analysis within `cleanup_after_days` (or never analyzed) - candidates for deletion |
| `projects/_conflict/` | the GitHub match is ambiguous (one key, several repositories; or several keys like `FOO:pay` / `FOO_pay`, one repository) - generated anyway, fix by hand (`.bootstrap/reports/match.md`) |
| `projects/_unowned/` | no GitHub repository matches the key (`bootstrap/bootstrap.yaml` `github.match.key_patterns`), or one without `service_id` |
| `projects/<folder>/<KEY>.yaml` | one project; file name = key with `:` → `_` (`__2`, `__3`, … when two keys give the same name; the key inside the file is what counts). Every SonarQube project gets a file, so all of them are imported |
| `schemas/` | **generated** JSON Schemas + issue form dropdowns (`mise run schemas`) |
| `environments/<env>/` | one root per SonarQube instance: backend, secrets, and its overlay, extra / excluded / overridden projects ([main](environments/main/README.md), [Environments](#environments)) |
| `modules/stack` | one instance: reads `config/` and `projects/`, applies the overlay, calls the modules below; `moved.tf` for key renames |
| `modules/platform` | permission template, gates, profiles, settings, GitHub integration |
| `modules/project-factory` | reads `projects/`, applies precedence, one `module.project` per key |
| `modules/project` | one project: tags, settings, permissions, gate, profiles, links, main branch, new-code period, GitHub binding |
| `modules/views` | applications and portfolios |
| `tools/` | day-to-day tools: schemas, issue form, project rename, plan → CSV ([README](tools/README.md)) |
| `bootstrap/` | one-time bootstrap from an existing instance, incl. `bootstrap.yaml`; delete when done ([README](bootstrap/README.md)) |
| `.github/` | issue form → PR flow, CI validation |

Platform owners edit `platform/` (HCL, literal values only: `tools/schemas.py` reads it, an
expression fails); gates, profiles, views and projects stay YAML for the issue → PR flow.
Every module directory has `main.tf`, `locals.tf`, `variables.tf` and `outputs.tf`; `platform/`
is data only (one file per area + `outputs.tf`). Until the first `generate`, `platform/` and `config/` hold an empty skeleton so CI can validate.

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
group_roles: { Team Search: reader }   # group => permission set (platform/conventions.tf)
user_roles: { ci-billing: scanner }
exclude_standard_groups: []
settings: { sonar.dbcleaner.daysBeforeDeletingClosedIssues: "90" }
multi_settings: { sonar.exclusions: ["**/generated/**", "**/*.min.js"] }   # multi-value settings
field_settings:                                                          # field sets, e.g. issue exclusions
  sonar.issue.ignore.multicriteria: [{ ruleKey: "java:S1135", resourceKey: "**/legacy/**" }]
links: { Runbook: https://wiki.example.com/billing }
main_branch: master
new_code_period: { type: NUMBER_OF_DAYS, value: "14" }
binding: { alm: my-github, repository: my-org/billing }   # Developer edition+, manage_alm
```

**Precedence:** `_team.yml` → project file → the environment's `project_overrides`. Maps (`group_roles`, `settings`, `multi_settings`, ...) merge key by
key; tags are the union of `standard_tags`, the team's, the project's and the ones derived
from `sof_code` / `service_id` (lower-cased, characters SonarQube rejects become `-`).
Standard groups from `platform/conventions.tf` are on every project unless listed in
`exclude_standard_groups`.

## Day to day

- **Add a project:** a new file under `projects/<team>/` (or the issue form → PR flow),
  `tofu plan` / `tofu apply` by hand in each `environments/<env>` (`mise exec -- tofu ...`).
- **Add a gate, profile or service folder:** add the file / folder, `mise run schemas`.
- **Sort out `_cleanup` / `_unowned`** (after the bootstrap): move a file into its `s<service_id>/`
  folder or delete the project (below). `.bootstrap/reports/config.md` says why each project landed there.
- **Move a project to another team:** move its file to the other folder (the state address is
  the key, so moving changes nothing but the folder defaults).
- **Delete a project:** delete its file and its key in applications / portfolios (or the issue
  form, action `delete`). `sonarqube_project` has `prevent_destroy`, and OpenTofu cannot `removed {}`
  a single module instance, so before the apply remove it from the state
  (`tofu -chdir=environments/<env> state rm 'module.stack.module.project_factory.module.project["KEY"]'`, in each environment; the PR
  says so). The project stays in SonarQube - delete it there if wanted. Many at once:
  `mise run project:cleanup -- decisions.csv` (tools/README).
- **Find what could be deleted:** `mise run cleanup:candidates` lists gates and profiles no project uses,
  and identical gates; with `-- --usage FILE` (SonarQube's project list) also stale projects and projects without a file (`.reports/candidates.json`, rules in tools/README). A suggestion: check, then delete by hand.
  To keep one off the list, put `cleanup_exempt: "<reason> until <YYYY-MM-DD>"` in its file (project, gate or profile).
- **A user leaves:** remove their `user_roles` entries in the same change that deactivates them.
  SonarQube drops a deactivated user's grants, so the plan creates them again and the apply
  fails ("User with login '...' is not found").
- **Rename a project key:** `mise run project:rename -- OLD NEW` (or the issue form, action `rename`): changes the file, its name,
  the applications / portfolios listing it, and adds a `moved` block to `modules/stack/moved.tf` from
  `module.project_factory.module.project["OLD"]` to `["NEW"]` (relative to the stack, so every
  environment gets it), so the provider renames the key in place; attached permissions / links /
  associations are recreated.

Checks: `mise run check` (pre-commit: schemas, generated files up to date, ruff, mypy, `tofu fmt`,
`tofu validate` per environment, `tofu test` of the modules with a mock provider), `mise run tools:test`
(every `test_*.py`). CI runs both.

## Environments

`environments/main` manages the instance the data describes. Another instance (a test one) is a
copy of that directory with its own backend and secrets; in its `main.tf`, `module "stack"` says
only what differs:

```hcl
module "stack" {
  # ... as in environments/main
  overlay = {
    instance = { settings = { "sonar.core.serverBaseURL" = "https://sonar-test.example.com", "sonar.x" = null } }
    alm      = { github = null }                       # null removes; maps merge per key, lists replace
  }
  extra_projects_dirs = ["${path.root}/projects"]     # projects only this environment has, same layout
  exclude_projects    = ["acme:legacy"]                # not managed here
  project_overrides   = { "acme:billing" = { quality_gate = "relaxed" } }   # wins over the project file
}
```

`platform/conventions.tf` is never overlaid. An unknown key in `exclude_projects` /
`project_overrides` fails the plan, and so do an override field a project file cannot have and a key
both `projects/` and an extra folder have.
An excluded project also leaves that environment's applications / portfolios. Excluding a project
an environment already manages needs the `state rm` of *Delete a project*.
CI validates every tracked `environments/*/`, and the project schemas check `environments/<env>/projects/`
too. `mise run check` fails on a file under `projects/` or `config/` OpenTofu would not read (a `.yml`
project file, a folder too deep).

### When a plan fails after a change in the UI

The provider errors on some objects changed outside OpenTofu instead of planning a fix:

| Error | Cause | Fix |
|---|---|---|
| `No quality gate has been found for name X` | gate renamed in the UI (gates are read by name) | rename it back in the UI |
| `Project 'X' not found` (reading an association) | project deleted in the UI | `tofu state rm 'module.stack.module.project_factory.module.project["X"]'`; the plan recreates it (its history is gone) |
| `User with login 'X' is not found` | user deactivated | remove their `user_roles` entries |
| `Insufficient privileges` reading a project just created | the token's user has no Browse on it (template, above) | grant it, then `tofu untaint` the project: it exists, a replace would hit `prevent_destroy` |

## Limits

- Only GitHub is supported as DevOps platform. The provider cannot import a GitHub
  integration, so `manage_alm` defaults to `false` (integration and bindings stay unmanaged).
- Only the default project permission template is modelled; the generation report lists
  everything else that stays unmanaged.
- The provider uses the v1 Web API, so what only v2 sets cannot be managed (the schemas refuse it):
  the permission `architectureadmin` (listed, never granted) and the setting
  `sonar.multi-quality-mode.enabled` (MQR mode).
- Project grants to logins with upper-case letters (`user_roles`) are refused: provider 0.16.30
  creates them but cannot read them back, so every apply would fail. Grant through a group.
- Project links named like a built-in type (`homepage`, `ci`, `issue`, `scm`, `scm_dev`, any case)
  are refused (schema and plan): SonarQube types a link by its lower-cased name, and refuses to
  delete these types (`Provided link cannot be deleted`), so deleting the project or the link would
  fail the apply. The scanner sets them (`sonar.links.*`). See *Built-in project links*.
- A project's `name` is set at creation only (provider 0.16.30 would replace the project, which
  `prevent_destroy` refuses): later changes in its file are ignored; rename it in the UI.
- A quality profile is never replaced (provider 0.16.30 replaces on a `name`, `language` or
  `is_default` change, and a replace deletes its UI-tuned rules and every profile inheriting
  from it): `parent` and `is_default` are set at creation only (move the default in the UI), and a
  changed `name` stops the plan (rename in the UI first, then in its file). To stop managing one,
  `tofu state rm` it before deleting its file.

### Built-in project links

One-time migration for links of built-in types that an environment already manages:

1. Remove them from the project files (`mise run check` names each one).
2. Plan to a file, then remove the planned link deletes from the state, in each environment
   (OpenTofu cannot `removed {}` an instance key); the links stay in SonarQube:
   ```sh
   tofu -chdir=environments/<env> plan -out=plan.tfplan
   tofu -chdir=environments/<env> show -json plan.tfplan > plan.json
   jq -r '.resource_changes[] | select(.type=="sonarqube_project_links" and .change.actions==["delete"]) | .address' plan.json \
     | xargs -d '\n' tofu -chdir=environments/<env> state rm
   ```
   This also stops managing custom links removed in the same change: plan it on its own.
3. Plan again: no link changes.

## Not managed on purpose

- **Rules in quality profiles and custom rules**: OpenTofu creates a profile (it starts with its
  parent's rules); admins and the profile's `editors` tune its rules in the UI. A real profile
  holds hundreds of activations that break on SonarQube upgrades (deprecated, removed, re-keyed
  rules), and the UI shows rule docs, comparison and a changelog (`api/qualityprofiles/changelog`).
- **Gate editors**: gates are code, so a UI edit by an editor would be reverted by the next apply.
- **Plugins**: part of the server deployment (image, Helm); installing one needs a restart.
