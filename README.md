# SonarQube configuration as code

OpenTofu (provider [`jdamata/sonarqube`](https://registry.terraform.io/providers/jdamata/sonarqube))
manages a SonarQube instance from YAML data files: one file per project, team defaults per
folder, instance-wide conventions, quality gates and profiles. The data is **bootstrapped
from an existing instance** (plus GitHub repository custom properties) and then maintained
here; the first apply only imports what exists.

**The tools are strictly read-only.** They only send GET requests to SonarQube and GitHub
(enforced: any other HTTP method is refused) and never run OpenTofu. They write local files
only. Every `tofu plan` / `apply` is run by hand.

## Bootstrap

```bash
cp .mise.local.toml.example .mise.local.toml && mise trust   # then fill it in (see below)
$EDITOR bootstrap.yaml            # github.orgs, property names, cleanup_after_days
mise run bootstrap -- all         # fetch -> transform -> generate (read-only, local files only)
```

### What to set in `.mise.local.toml`

All connection details and secrets are environment variables, defined in `.mise.local.toml`
(git-ignored; mise loads it for every `mise run ...`). `.mise.local.toml.example` is the template.

| Variable | Required | Used by | Value |
|---|---|---|---|
| `SONAR_HOST` | yes | fetch, your tofu runs | URL of the SonarQube instance |
| `SONAR_TOKEN` | yes | fetch, your tofu runs | admin token: *Administer System* + Browse on every project |
| `TF_VAR_sonar_host`, `TF_VAR_sonar_token` | yes | your tofu runs (provider) | keep as in the example: `"{{ env.SONAR_HOST }}"` / `"{{ env.SONAR_TOKEN }}"` |
| `GH_TOKEN` | no | `tools/fetch/github.py` (via `gh api`) | read access to the orgs' custom properties; default: your `gh auth login` (GitHub Enterprise: `GH_ENTERPRISE_TOKEN`) |
| `TF_VAR_secured_settings` | once `config/instance.yaml` lists `secured_settings` | your tofu runs | JSON map `{"<key>.secured": "<value>"}` - the API never returns these values |
| `TF_VAR_alm_secrets` | only with `manage_alm: true` | your tofu runs | JSON `{"<alm key>": {"client_secret", "private_key", "webhook_secret"}}` |

`.bootstrap/reports/config.md` lists exactly which secret keys the generated data needs.
CI needs none of them: `check`, `validate` and `tools:test` run without SonarQube.

| Step | Scripts | Result |
|---|---|---|
| `fetch` | `tools/fetch/sonarqube.py`, `tools/fetch/github.py` | raw API data in `.bootstrap/raw/` - nothing else |
| `transform` | `tools/transform/github_properties.py`, `tools/transform/match_projects.py` | `<org>:<repo>` → `sof_code` / `service_id`, matched to project keys (`.bootstrap/derived/`, `.bootstrap/reports/match.md`) |
| `generate` | `tools/generate/config.py`, `tools/generate/schemas.py`, `tools/generate/imports.py` | `config/`, `projects/`, `schemas/`, `environments/main/terraform.auto.tfvars.json`, `environments/main/imports.tf` (from the data + raw data, no plan needed), `.bootstrap/reports/config.md` |
| *(you)* | `tofu plan` | plan of `environments/main` against an empty state → `plan.json` |
| `plan:csv` | `tools/report/plan_csv.py` | `.bootstrap/reports/plan.csv`: one row per resource - import / move / create / update / replace / delete - for Excel |

The plan, by hand (`mise exec` loads `.mise.local.toml`):

```bash
cd environments/main
mise exec -- tofu init
mise exec -- tofu plan -out=plan.tfplan
mise exec -- tofu show -json plan.tfplan > plan.json
```

Then `mise run plan:csv` and open `.bootstrap/reports/plan.csv` (filter the `change` column).
Read the two reports, put the secret values into `.mise.local.toml`, re-run `generate` (with
`FORCE=1`) and plan until the plan shows **0 to destroy** and only updates you accept. Configure a real backend in
`environments/main/versions.tf`, apply yourself, delete `imports.tf`, commit.
Details: [tools/README.md](tools/README.md).

## Layout

| Path | What |
|---|---|
| `bootstrap.yaml` | bootstrap settings: GitHub host, orgs and property names, `cleanup_after_days`, permission set names |
| `config/conventions.yaml` | permission sets, standard groups (→ set; also the default permission template), standard tags, `project_key_pattern` |
| `config/instance.yaml` | global settings, secured setting keys (values via `TF_VAR_secured_settings`), new-code period, plugins |
| `config/quality_gates/<slug>.yaml` | one gate per file; at most one `is_default` (none: the built-in default stays) |
| `config/quality_profiles/<lang>/<slug>.yaml` | one profile per file, with rule activations / deactivations against its parent |
| `config/rules/<key>.yaml` | custom rules (instances of template rules) |
| `config/alm/<key>.yaml` | GitHub integration (only with `manage_alm: true`); secrets via `TF_VAR_alm_secrets` |
| `config/applications/`, `config/portfolios/` | Developer / Enterprise edition only |
| `projects/s<service_id>/` | the projects of one service (from the GitHub match); `_team.yml` = defaults for every project in the folder |
| `projects/_cleanup/` | no analysis within `cleanup_after_days` (or never analyzed) - candidates for deletion |
| `projects/_conflict/` | the GitHub match is ambiguous (one key, several repositories; or several keys like `FOO:pay` / `FOO_pay`, one repository) - generated anyway, fix by hand (`.bootstrap/reports/match.md`) |
| `projects/_unowned/` | no GitHub repository matches the key (`bootstrap.yaml` `github.match.key_patterns`), or one without `service_id` |
| `projects/<folder>/<KEY>.yaml` | one project; file name = key with `:` → `_` (`__2`, `__3`, … when two keys give the same name; the key inside the file is what counts). Every SonarQube project gets a file, so all of them are imported |
| `schemas/` | **generated** JSON Schemas + issue form dropdowns (`mise run schemas`) |
| `environments/main/` | the root module ([README](environments/main/README.md)) |
| `modules/platform` | permission template, gates, profiles, custom rules, settings, plugins, GitHub integration |
| `modules/project-factory` | reads `projects/`, applies precedence, one `module.project` per key |
| `modules/project` | one project: tags, settings, permissions, gate, profiles, links, main branch, new-code period, GitHub binding |
| `modules/views` | applications and portfolios |
| `tools/` | scripts, grouped by what they do ([README](tools/README.md)) |
| `.github/` | issue form → PR flow, CI validation |

Every directory with `.tf` files has `main.tf`, `locals.tf`, `variables.tf` and `outputs.tf`.
Until the first `generate`, `config/` holds an empty skeleton so CI can validate.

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
links: { Runbook: https://wiki.example.com/billing }
main_branch: master
new_code_period: { type: NUMBER_OF_DAYS, value: "14" }
binding: { alm: my-github, repository: my-org/billing }   # Developer edition+, manage_alm
```

**Precedence:** `_team.yml` → project file. Maps (`group_roles`, `settings`, ...) merge key by
key; tags are the union of `standard_tags`, the team's, the project's and the ones derived
from `sof_code` / `service_id` (lower-cased, characters SonarQube rejects become `-`).
Standard groups from `conventions.yaml` are on every project unless listed in
`exclude_standard_groups`.

## Day to day

- **Add a project:** a new file under `projects/<team>/` (or the issue form → PR flow),
  `tofu plan` / `tofu apply` by hand in `environments/main` (`mise exec -- tofu ...`).
- **Add a gate, profile or service folder:** add the file / folder, `mise run schemas`.
- **Sort out `_cleanup` / `_unowned`:** move a file into its `s<service_id>/` folder (the state
  address is the key, so moving changes nothing but the folder defaults), or delete the project
  (below). `.bootstrap/reports/config.md` says why each project landed there.
- **Delete a project:** `sonarqube_project` has `prevent_destroy`; remove it from the state
  first (`tofu -chdir=environments/main state rm 'module.project_factory.module.project["KEY"]'`),
  then delete the file and, if wanted, the project in SonarQube.
- **Rename a project key:** change `key:` and add a `moved` block in `environments/main`
  from `module.project_factory.module.project["OLD"]` to `["NEW"]` - the provider renames
  the key in place; attached permissions / links / associations are recreated.

Checks: `mise run check` (pre-commit: schemas, generated files up to date, `tofu fmt`,
`tofu validate`), `mise run tools:test` (script self-tests). CI runs both.

## Limits

- Only GitHub is supported as DevOps platform. The provider cannot import a GitHub
  integration, so `manage_alm` defaults to `false` (integration and bindings stay unmanaged).
- Only the default project permission template is modelled; the generation report lists
  everything else that stays unmanaged.
- The modules ignore later changes of a profile's `parent` and a custom rule's `custom_key`:
  the importer cannot read them back, and changing them meant destroy + recreate anyway.
