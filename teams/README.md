# Onboard by hand

How to fill `platform/` and `teams/` yourself: the platform in HCL, then three projects, each written in another way.
The [bootstrap](../bootstrap/README.md) fills them from an existing instance. <!-- dev-only -->

## What works out of the box

| You want | Possible | How |
|---|---|---|
| The platform in HCL, not JSON | Yes | Write the values in `platform/*.tf`; the `.json` loaders go ([step 2](#2-write-the-platform-in-hcl)) |
| A project as JSON | Yes, the default | A file in the team's `generated/` ([step 4](#4-a-project-as-json)) |
| A project in HCL | Yes | An entry in the team's `custom.tf` ([step 5](#5-a-project-in-hcl)) |
| A project as code, in a project folder | Yes | A folder `teams/<team>/<project>/` next to the team's data ([step 6](#6-a-project-in-a-project-folder)) |
| That project with a gate or permission template of its own | Yes | `sonarqube_qualitygate` or `sonarqube_permission_template` in the same folder |
| That project with profiles of its own | Yes | The same folder calls `modules/quality_profiles` too |
| A project with webhooks, links, permissions or a new code definition | Yes | `webhooks`, `links`, `permissions`, `new_code_days` in JSON or HCL ([Project file](../README.md#project-file)) |
| The same with a loop or a computed value | Yes | HCL, or resources in a project folder |
| The same with a secret | Yes | Resources in a project folder |
| A project with settings | No | With one setting in the code, the provider resets every other setting of the project. Exclusions belong in the scanner configuration next to the code |

**Which way to use:**

| | JSON or `custom.tf` | Project folder |
|---|---|---|
| Environments | One entry serves all of them | One folder; each environment that wants it calls it |
| Checked before the apply | Attributes, duplicate keys, gate and profile names | Duplicate keys, and the types of the module's variables |
| Team tag `team-<team>` | Added | Write it in `tags` |
| Team defaults, gate exceptions, `managed` | Apply | Do not apply |
| Order to applications and portfolios that list it | After the projects | None: apply the project folder first |
| A gate or other resources of its own, references between them | No | Yes |
| Resource address | `module.project["<key>"]` | `module.<team>_<project>.module.project` |

Start with JSON: it cannot hold code, and a team can own its `generated/` folder in
`CODEOWNERS`. Use `custom.tf` for a loop, a computed value or a comment. Use a project folder for the few projects
that need more than the attributes of a [project file](../README.md#project-file). A change from JSON to `custom.tf`
or back shows no change in the plan.

## Steps

### 1. Connect

Do steps 1 to 4 of [Tutorial: plan the test environment](../README.md#tutorial-plan-the-test-environment). Below
Enterprise edition, also set `portfolios = {}` ([Team portfolios](../README.md#team-portfolios)).

### 2. Write the platform in HCL

Each file of `platform/` sets locals of a fixed name, and `outputs.tf` passes them on. Replace each
`jsondecode(…)` with the value. The shapes are those of the JSON files
([Platform data files](../README.md#platform-data-files)).

`quality_gates.tf`:

```hcl
locals {
  quality_gates = {
    Standard = {
      conditions = {
        new_violations = { op = "GT", threshold = "0" }
      }
    }

    Strict = {
      conditions = {
        new_violations               = { op = "GT", threshold = "0" }
        new_coverage                 = { op = "LT", threshold = "80" }
        new_duplicated_lines_density = { op = "GT", threshold = "3" }
      }
    }
  }
}
```

`quality_profiles.tf`. Take the parent's name from *Quality Profiles* of your instance: the built-in names differ
between versions. List under `deactivate` only rules that the parent has active:

```hcl
locals {
  quality_profiles = {
    java = {
      "Team Java" = {
        built_in_parent = "Sonar way core"
        activate = {
          "java:S100" = { severity = "MAJOR", params = { format = "^[a-z]+$" } }
        }
        deactivate = ["java:S1313"]
      }
    }
  }
}
```

`permission_templates.tf`. The groups must exist in SonarQube:

```hcl
locals {
  permission_templates = {
    Payments = {
      description = "Projects of the payments team"
      groups = {
        sonar-administrators = ["admin", "codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"]
        sonar-users          = ["codeviewer", "user"]
      }
    }
  }
}
```

`settings.tf` sets three locals. All three must be there: write `{}`, `[]` or `null` for what you do not manage:

```hcl
locals {
  settings = {
    "sonar.dbcleaner.daysBeforeDeletingClosedIssues" = { value = "45" }
    "sonar.exclusions"                               = { values = ["**/gen/**", "**/vendor/**"] }
  }

  secured_settings = []

  new_code_period = { type = "NUMBER_OF_DAYS", value = "30" }
}
```

Then delete the four files that nothing reads any more:

```bash
git rm platform/generated/*.json
```

You can do this for one file and keep the others as JSON. `is_default = true` on a gate or profile, and
`default = true` on a template, make it the default of the instance.

### 3. Add a team folder

```bash
cp -R teams/_template teams/payments
```

Register it in `teams/teams.tf`, next to `cleanup` and `unowned`:

```hcl
module "payments" {
  source = "./payments/data"
}

locals {
  teams = {
    cleanup  = module.cleanup.projects
    payments = module.payments.projects
    unowned  = module.unowned.projects
  }
}
```

### 4. A project as JSON

`teams/payments/data/generated/billing.json`:

```json
{
  "key": "payments:billing",
  "name": "Billing",
  "tags": ["json"],
  "gate": "Strict",
  "profiles": { "java": "Team Java" }
}
```

### 5. A project in HCL

`teams/payments/data/custom.tf`. The project key is the map key:

```hcl
locals {
  custom = {
    "payments:invoices" = {
      name     = "Invoices"
      tags     = ["hcl"]
      gate     = "Standard"
      profiles = { java = "Team Java" }
    }
  }
}
```

### 6. A project in a project folder

The project gets a folder next to the team's `data/`. It is code, so it can hold more than values:

```bash
mkdir teams/payments/checkout
cp modules/project/terraform.tf teams/payments/checkout/
```

A folder that only calls modules takes `teams/_template/data/terraform.tf` instead: TFLint refuses a provider that no resource uses.

`checkout/main.tf`:

```hcl
resource "sonarqube_qualitygate" "checkout" {
  name = "Checkout"

  condition {
    metric    = "new_violations"
    op        = "GT"
    threshold = "0"
  }

  condition {
    metric    = "new_coverage"
    op        = "LT"
    threshold = "90"
  }
}

module "project" {
  source = "../../../modules/project"

  key      = "payments:checkout"
  name     = "Checkout"
  tags     = ["module", "team-payments"]
  gate     = sonarqube_qualitygate.checkout.name
  profiles = { java = "Team Java" }
}

resource "sonarqube_permissions" "users" {
  project_key = module.project.key
  group_name  = "sonar-users"
  permissions = ["codeviewer", "issueadmin", "user"] # all that the group has: what is missing here is taken away
}

resource "sonarqube_project_links" "docs" {
  project_key = module.project.key
  name        = "Docs"
  url         = "https://example.com/docs"
}

resource "sonarqube_webhook" "ci" {
  project = module.project.key
  name    = "CI"
  url     = "https://ci.example.com/hook"
}
```

`checkout/outputs.tf`:

```hcl
output "key" {
  description = "Project key."
  value       = module.project.key
}
```

Each environment that wants the project calls the folder in `environments/<env>/teams.tf`, and lists the key:

```hcl
locals {
  team_projects = [module.payments_checkout.key]
}

module "payments_checkout" {
  source = "../../teams/payments/checkout"

  depends_on = [module.quality_profiles]
}
```

- `depends_on` names the modules that build what the project uses by name: `module.quality_profiles` for a profile,
  `module.platform` for a gate, a permission template or a GitHub integration. A name alone gives OpenTofu no order. Here the
  profile `Team Java` comes from the platform data.
- `team_projects` is what the duplicate check reads: a key that is in the data too fails the plan.
  `scripts/test` fails when a call is not listed. <!-- dev-only -->
- **Create a project only through `modules/project`**, also in a module that a team brings. A `sonarqube_project` of your own
  has no protection: a new `name`, or the end of the folder, deletes the project with its history. The module has
  `ignore_changes = [name]` against the first and `destroy = false` against the second. Read `to destroy` in the plan.
- Do not call `modules/platform` here: it configures the whole instance. Leave `is_default` out of a gate of your own, although
  the example of the provider has it: it makes the gate the default of every project.
- A profile of its own goes in a call of `modules/quality_profiles`, and `module "project"` gets
  `depends_on = [module.quality_profiles]`: it knows the profile by name only. Give it a built-in parent: when the parent is in
  `platform/`, a change of the parent's rules does not apply the child's rules again
  ([Rules by inheritance depth](../DESIGN.md#rules-by-inheritance-depth)).
- For a value that differs per environment, give the folder a `variables.tf` and set the variable in the call. A secret, such as the
  `secret` of a webhook, is a `sensitive` variable of the folder and of the root module, and its value is in `TF_VAR_<name>`.

**A project that the team's data holds already** moves without a loss. Delete it from the data. In every environment that manages it, call the
folder and add this block to the root module for one apply. An environment without the call forgets the project and deletes its
webhooks and links.

```hcl
moved {
  from = module.project["payments:checkout"]
  to   = module.payments_checkout.module.project
}
```

**A project that exists on the instance only** needs its own `import` block in the root module, because `imports.tf`
covers the projects of the data:

```hcl
import {
  to = module.payments_checkout.module.project.sonarqube_project.this
  id = "payments:checkout?retrieve_badge_token=false"
}
```

Remove the block after the apply: `scripts/check tofu-test` cannot run while it is there. <!-- dev-only -->

**To remove the folder,** remove its call and its key in `environments/<env>/teams.tf` of every environment too. The project is forgotten and
stays in SonarQube. Its own gate, links and webhooks are deleted, and the groups of its `sonarqube_permissions` lose every permission
listed there, *Browse* included. To leave the permissions as they are, first replace that resource by `permissions` in the call of
`modules/project`, apply, and plan until it shows `No changes`: these are forgotten. A quality profile of its own stays and keeps the
project, but its rules are switched back ([Retire or rename a quality profile](../README.md#retire-or-rename-a-quality-profile)): give the
project another profile first.

### 7. Adopt what the instance already has

A gate, profile, template or project *of the data* that exists on the instance is imported, not created, when its name is in
`environments/test/adopt.auto.tfvars.json` too ([Adopt files](../README.md#adopt-files)). Without the entry, the apply fails.

What a project folder builds needs `import` blocks of its own, whatever the adopt file lists: the project as in
[step 6](#6-a-project-in-a-project-folder), its gate with `to = module.payments_checkout.sonarqube_qualitygate.checkout` and
`id = "Checkout"`. Delete its webhooks and links in SonarQube first, or the project has them twice.
`mise run bootstrap -- all --env test --adopt-only` fills the adopt file and writes no data. <!-- dev-only -->

### 8. Check, plan and apply

```bash
scripts/check
scripts/plan test
scripts/apply test
```

Run `git add`, then `scripts/test` too. <!-- dev-only -->
The steps above add 26 resources, and on Enterprise edition 3 team portfolios more:

| Part | To add |
|---|---|
| 3 gates, 1 template with 2 grants, 2 settings and the server base URL, the new code definition | 10 |
| 1 profile, 2 rules, 1 internal marker (`terraform_data`) | 4 |
| 3 projects, each with its gate and its profile | 9 |
| 1 permission grant, 1 link, 1 webhook | 3 |

A second plan shows `No changes`, or takes permissions away from `sonar-users` that your permission template gives and the
example does not list.

## Limits

- **The bootstrap writes JSON only.** After step 2, nothing reads what it writes to `platform/generated/`. Give it <!-- dev-only -->
  `--adopt-only`, and do not run `settings`: it has nothing to adopt. <!-- dev-only -->
- **`custom.tf` wins over a file** of the same team with the same key, without a message. When you move a project
  from JSON to HCL, delete the file.
- **A project folder separates no access.** It is in the same state and is applied with the same admin token as the
  rest. A `CODEOWNERS` line can say who reviews it. A team that needs its own token needs its own root module and state.
- **A misspelled attribute** fails the plan, in JSON as in HCL, of a project and of the platform data. In a project folder, a
  misspelled argument of a module is an error too, but an attribute inside `quality_profiles` of `modules/quality_profiles` gives only
  the warning `Object attribute is ignored`.
- **A new private project needs a permission template that lets the token's user in.** Else the apply fails with
  `Insufficient privileges` ([Fix a plan that fails](../README.md#fix-a-plan-that-fails)).
  SonarQube prefers a template whose key pattern matches over the default one.
