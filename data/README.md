# data/: onboard by hand

How to fill `data/` yourself, without the [bootstrap](../bootstrap/README.md): the platform in HCL, then three
projects, each written in another way. The steps were run in this order on an instance. The result is the branch
`onboarding-example`.

## What works out of the box

| You want | Possible | How |
|---|---|---|
| The platform in HCL, not JSON | Yes | Write the values in `data/platform/*.tf`; the `.json` loaders go ([step 2](#2-write-the-platform-in-hcl)) |
| A project as JSON | Yes, the default | A file in the team's `generated/` ([step 4](#4-a-project-as-json)) |
| A project in HCL | Yes | An entry in the team's `custom.tf` ([step 5](#5-a-project-in-hcl)) |
| A project as a module of its own, with all its data | Yes | A folder inside the team folder ([step 6](#6-a-project-as-its-own-module)) |
| A project module that also holds its gate or profile | No | Gates and profiles are platform data: every project may use them, and `data/projects` checks the names against `data/platform` |
| A project module with resources | No | `data/` holds values only; `modules/project` builds every project |

The three ways end in the same place: the schema (`data/schema/projects`) checks them all, and the resource address
is `module.project["<key>"]` for each. So a project can change from one way to another later, and the plan shows
no change.

**Which way to use:** JSON, unless you have a reason. The bootstrap writes it, it cannot hold code, and a team can own
its `generated/` folder in `CODEOWNERS`. Use `custom.tf` for a loop, a computed value or a comment. Use a module
when one project, or a group of them, has enough data to want its own folder.

## Steps

### 1. Connect

Do steps 1 to 4 of [Tutorial: plan the test environment](../README.md#tutorial-plan-the-test-environment). Below
Enterprise edition, also set `portfolios = {}` ([Team portfolios](../README.md#team-portfolios)).

### 2. Write the platform in HCL

Each file of `data/platform/` sets locals of a fixed name, and `outputs.tf` passes them on. Replace each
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
        parent = "Sonar way core"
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
git rm data/platform/generated/*.json
```

You can do this for one file and keep the others as JSON. `is_default = true` on a gate or profile, and
`default = true` on a template, make it the default of the instance.

### 3. Add a team folder

```bash
cp -R data/projects/_template data/projects/payments
```

Register it in `data/projects/teams.tf`:

```hcl
module "payments" {
  source = "./payments"
}

locals {
  teams = {
    payments = module.payments.projects
  }
}
```

### 4. A project as JSON

`data/projects/payments/generated/billing.json`:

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

`data/projects/payments/custom.tf`. The project key is the map key:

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

### 6. A project as its own module

The module is a folder **inside** the team folder. Directly under `data/projects/` it would count as a team.

```bash
mkdir data/projects/payments/checkout
cp data/projects/payments/terraform.tf data/projects/payments/checkout/
```

`checkout/main.tf` holds all data of the project:

```hcl
locals {
  projects = {
    "payments:checkout" = {
      name     = "Checkout"
      tags     = ["module"]
      gate     = "Strict"
      profiles = { java = "Team Java" }
    }
  }
}
```

`checkout/outputs.tf`:

```hcl
output "projects" {
  description = "Project key => project: the projects this module holds."
  value       = local.projects
}
```

The team's `custom.tf` calls the module and adds its projects to the entries of step 5:

```hcl
module "checkout" {
  source = "./checkout"
}

locals {
  custom = merge(module.checkout.projects, {
    "payments:invoices" = {
      name     = "Invoices"
      tags     = ["hcl"]
      gate     = "Standard"
      profiles = { java = "Team Java" }
    }
  })
}
```

### 7. Check, plan and apply

```bash
bin/check
bin/test
tofu -chdir=environments/test init
tofu -chdir=environments/test plan -out=plan.tfplan
tofu -chdir=environments/test apply plan.tfplan
```

`init` is needed after every new team folder or project module. With the data above the plan was
`22 to add, 0 to change, 0 to destroy`:

| Part | To add |
|---|---|
| 2 gates, 1 template with 2 grants, 2 settings and the server base URL, the new code definition | 9 |
| 1 profile, 2 rules, 1 internal marker (`terraform_data`) | 4 |
| 3 projects, each with its gate and its profile | 9 |

A second plan shows `No changes`.

### 8. Take over what the instance already has

A gate, profile, template or project that exists on the instance is imported, not created, when its name is in
`environments/test/adopt.auto.tfvars.json` too ([Adopt files](../README.md#adopt-files)).
`mise run bootstrap -- all --env test --adopt-only` fills that file and writes no data. Without the entry, the
apply fails or creates a duplicate.

## Limits

- **The bootstrap writes JSON only.** After step 2, nothing reads what its `platform` and `all` commands write to
  `data/platform/generated/`. Use them with `--adopt-only`.
- **`custom.tf` wins over a file** of the same team with the same key, without a message. When you move a project
  from JSON to HCL, delete the file.
- **A misspelled attribute** fails the plan for a project, in all three ways. In the platform data it is ignored, in
  HCL as in JSON.
- **A new private project needs a permission template that lets the token's user in.** Else the apply fails with
  `Insufficient privileges` ([Fix a plan that fails](../README.md#fix-a-plan-that-fails-after-a-change-in-the-ui)).
  SonarQube prefers a template whose key pattern matches over the default one. The instance used for the branch
  `onboarding-example` has such a template (`.*`), so the projects there are `public`.
