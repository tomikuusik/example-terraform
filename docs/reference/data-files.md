# Data files

The data files describe the instance: one `module` block per object.

## Data files

| Path | Contents |
|---|---|
| `environments/base.tfvars.json` | The platform data every environment starts from, one root variable each (types in `variables.tf`): `permission_sets`, `standard_groups` (also the default permission template), `standard_tags`, `project_key_pattern`; global settings `settings` (`sonar.auth.*` included), `multi_settings`, `field_settings`; `secured_setting_keys`; `new_code_period`; `alm` (GitHub integrations with `url`, `app_id`, `client_id`, or `managed = false`); `permission_template_name`. Written by the bootstrap from the instance it reads, then edited by hand; the instance's own `sonar_host`, `sonar.core.serverBaseURL` and `sonar.lf.logoUrl` go to `environments/main/terraform.auto.tfvars.json` instead. Each environment's `terraform.auto.tfvars.json` overrides it (`base.tf`). No secrets. |
| `data/quality_gates/<slug>.tf` | One gate per file, one `module` block (`_2`, `_3`, … when two names give the same slug); `outputs.tf` lists them as `all`. At most one has `is_default` (a second fails at plan); with none, the built-in default stays. |
| `data/quality_profiles/<language>_<slug>.tf` | One profile per file: name, parent (a managed parent as `module.<x>.name`), default, editors, `activate` (rule key to `severity` / `params` where they differ from the rule's default) and `deactivate` (parent rules turned off). The apply reverts a rule changed in the UI. |
| `data/applications/`, `data/portfolios/` | Applications (Developer edition or higher) and portfolios (Enterprise edition or higher). Applied as they are; on a lower edition the apply fails. |
| `data/projects/s<service_id>/` | The projects of one service, from the GitHub match; a module the environment calls as `team_s<service_id>`. `_team.tf` holds `local.team`, the values its projects share; each project file names the ones it uses. |
| `data/projects/_cleanup/` | No analysis within `cleanup_after_days`, or never analyzed: candidates for deletion. |
| `data/projects/_conflict/` | Ambiguous GitHub match: one key, several repositories, or several keys (`FOO:pay`, `FOO_pay`) for one repository. Generated anyway; fix by hand (`.bootstrap/main/reports/match.md`). |
| `data/projects/_unowned/` | No GitHub repository matches the key, or the repository has no `service_id`. |
| `data/projects/_<name>/` | Folders starting with `_` are not offered as teams in the issue form. |
| `data/projects/<folder>/<KEY>.tf` | One project, one `module` block. File name: the key with `:` replaced by `_`, plus `__2`, `__3` when two keys give the same name or the name is a generated file's (`moved`, `outputs`, `terraform`, `variables`, `_team`). A key used twice fails `folders`. `variables.tf`, `outputs.tf` and `terraform.tf` of each folder, and `environments/main/teams.tf`, are generated: `mise run folders` after adding or deleting a file or a team folder (`--check` in `mise run check`). |
| `environments/<env>/` | One root module per SonarQube instance: backend, secrets, its differences from the platform data in `terraform.auto.tfvars.json` ([environments/main](environments.md#environmentsmain), [environments/test](environments.md#environmentstest); [environments/example](environments.md#environmentsexample) shows every option). |
| `modules/platform` | One input per platform value: the checks of each, the template name and the secrets (`variables.tf`), the instance-wide resources (`main.tf`: default permission template, global and secured settings, new code period, GitHub integrations). Outputs `alm_keys` and `conventions` (what every `modules/project` follows). |
| `modules/profile` | One quality profile: the profile (`prevent_destroy`; `parent` and `is_default` at creation only), its editor grants, its rule activations and deactivations, keyed by rule. |
| `modules/project` | One project (`prevent_destroy`), one input per field: key, name, visibility, tags, roles, settings, gate, profiles, links, main branch, new code period, GitHub binding, and `conventions`. Project settings are inline `setting` blocks, because `sonarqube_setting` is global only. Applies them (standard groups and tags, permission sets into permissions) and checks its inputs: the key pattern, set and standard group names, `binding.alm`, tags, links, the new-code period value per type. Outputs `key` and `resolved`. |
| `modules/unmanaged` | The catch-all: the projects not onboarded yet, keyed by project key (`sonarqube_project.this[key]`, `prevent_destroy`, `ignore_changes = all`: the UI keeps editing them), and the rules every one of them gets: a guide link (`sonarqube_project_links.guide[key]`), group permissions (`sonarqube_permissions.groups["<key>/<group>"]`, codeviewer and user left out on public projects) and a quality gate (`sonarqube_qualitygate_project_association.this[key]`). Checks visibility, empty names and the link. Outputs `keys`. |
| `modules/gate`, `modules/application`, `modules/portfolio` | One gate (outputs `name`, `is_default`), application or portfolio (output `key`); views take the keys of their projects and applications. |

The platform data is JSON with literal values: `src/sonar_iac/platform.py` reads the base and an environment's own
file and merges them as `base.tf` does. Until the first `generate`, `base.tfvars.json` and `data/` hold a starter,
so the checks pass.

## Project file

```hcl
# data/projects/s4711/my-org_billing.tf
module "my_org_billing" {
  source           = "../../../modules/project"
  key              = "my-org:billing"      # required
  name             = "Billing Service"     # required; set at creation only
  conventions      = var.conventions       # required: the platform's conventions
  quality_gate     = var.gates.strict.name # a gate module in data/quality_gates
  quality_profiles = { java = var.profiles.java_my_java.name }
  tags             = concat(local.team.tags, ["pci", "sof-sof-12", "service-4711"])
  group_roles = merge(local.team.group_roles, {
    "Team Search" = "reader" # group => permission set (permission_sets, platform data)
  })
  user_roles              = { ci-billing = "scanner" } # lower-case logins only
  exclude_standard_groups = []
  settings                = { "sonar.dbcleaner.daysBeforeDeletingClosedIssues" = "90" }
  multi_settings          = { "sonar.exclusions" = ["**/generated/**", "**/*.min.js"] }
  field_settings = {
    "sonar.issue.ignore.multicriteria" = [{ ruleKey = "java:S1135", resourceKey = "**/legacy/**" }]
  }
  links           = { Runbook = "https://wiki.example.com/billing" } # no built-in types
  main_branch     = "master"
  new_code_period = { type = "NUMBER_OF_DAYS", value = "14" }
  binding         = { alm = "my-github", repository = "my-org/billing" } # key in alm (platform data)
  cleanup_exempt  = "kept for the audit until 2027-06-30"                # no effect on SonarQube
}
```

`_team.tf` holds the values a team's projects share, as `locals { team = { … } }` with the same fields as a
project except `key`, `name`, `conventions` and `cleanup_exempt`. A project uses only what it names:
`local.team.<field>`, or `merge(…)` / `concat(…)` with its own values. The variables of `modules/project` (and
their validations) are the complete definition. The tools read and rewrite these forms; other expressions in a
project file are kept, but a tool that has to change that attribute refuses (edit it by hand).
