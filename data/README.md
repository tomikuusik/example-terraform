# data/: onboard by hand

How to fill `data/` yourself, without the [bootstrap](../bootstrap/README.md): the platform in HCL, then three
projects, each written in another way. The steps were run on an instance. The result is the branch
`onboarding-example`.

## What works out of the box

| You want | Possible | How |
|---|---|---|
| The platform in HCL, not JSON | Yes | Write the values in `data/platform/*.tf`; the `.json` loaders go ([step 2](#2-write-the-platform-in-hcl)) |
| A project as JSON | Yes, the default | A file in the team's `generated/` ([step 4](#4-a-project-as-json)) |
| A project in HCL | Yes | An entry in the team's `custom.tf` ([step 5](#5-a-project-in-hcl)) |
| A project that uses the modules directly | Yes | A `.tf` file with module calls in `environments/<env>/` ([step 6](#6-a-project-that-uses-the-modules-directly)) |
| That project with its own gate, profiles or permission template | Yes | The same file calls `modules/platform` or `modules/quality_profiles` too |
| That project with its own permissions, links or webhooks | Not yet | The provider can do it, but no module covers it ([More than the modules cover](#more-than-the-modules-cover)) |

**Which way to use:**

| | JSON or `custom.tf` | The modules directly |
|---|---|---|
| Environments | One entry serves all of them | One file per environment, so values may differ |
| Checked before the apply | Attributes, duplicate keys, gate and profile names | The types of the module's variables only |
| Team tag `team-<team>` | Added | Write it in `tags` |
| Own gate, own dependencies, references to other resources | No | Yes |
| Resource address | `module.project["<key>"]` | `module.<name>` |

Start with JSON: the bootstrap writes it, it cannot hold code, and a team can own its `generated/` folder in
`CODEOWNERS`. Use `custom.tf` for a loop, a computed value or a comment. Use the modules directly for the few projects
that need more than the attributes of a [project file](../README.md#project-file). A change from JSON to `custom.tf`
or back shows no change in the plan.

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

### 6. A project that uses the modules directly

`environments/test/checkout.tf`. `data/` does not know this project; the file holds all of it, with a gate of its own:

```hcl
module "checkout_platform" {
  source = "../../modules/platform"

  quality_gates = {
    Checkout = {
      conditions = {
        new_violations = { op = "GT", threshold = "0" }
        new_coverage   = { op = "LT", threshold = "90" }
      }
    }
  }
}

module "checkout" {
  source = "../../modules/project"

  key      = "payments:checkout"
  name     = "Checkout"
  tags     = ["module", "team-payments"]
  gate     = "Checkout"
  profiles = { java = "Team Java" }

  depends_on = [module.checkout_platform, module.quality_profiles]
}
```

- `depends_on` names every module that builds a gate or profile the project uses: a name alone gives OpenTofu no
  order.
- Pass `modules/platform` only what belongs to the project. Settings, the new code definition and the defaults of the
  instance stay in `data/platform`.
- A profile of its own goes in a call of `modules/quality_profiles`. Give it a built-in parent: when the parent is in
  `data/platform`, a change of the parent's rules does not apply the child's rules again
  ([Why profile rules are applied by depth](../README.md#why-profile-rules-are-applied-by-depth)).

**A project that `data/` holds already** moves without a loss. Delete it from the data and add this block for one
apply:

```hcl
moved {
  from = module.project["payments:checkout"]
  to   = module.checkout
}
```

**A project that exists on the instance only** needs its own `import` block, because `imports.tf` covers the projects
of `data/`:

```hcl
import {
  to = module.checkout.sonarqube_project.this
  id = "payments:checkout?retrieve_badge_token=false"
}
```

#### More than the modules cover

`sonarqube_permissions`, `sonarqube_project_links` and `sonarqube_webhook` take a project key. As resources in the
file above, with `module.checkout.key`, they were applied on an instance and the next plan showed `No changes`. But a
root module here has no resource of its own ([How the pieces fit](../README.md#how-the-pieces-fit)), so put them in a
new module under `modules/` and call that. The provider has no project-level settings: `sonarqube_setting` is global.

### 7. Check, plan and apply

```bash
bin/check
bin/test
tofu -chdir=environments/test init
tofu -chdir=environments/test plan -out=plan.tfplan
tofu -chdir=environments/test apply plan.tfplan
```

`init` is needed after every new team folder or module call. The steps above add 23 resources:

| Part | To add |
|---|---|
| 3 gates, 1 template with 2 grants, 2 settings and the server base URL, the new code definition | 10 |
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
- **A key in `data/` and in a file of step 6** is not refused: the plan creates the project a second time, and the
  apply fails because the key exists.
- **Step 6 separates no access.** The file is in the same state and is applied with the same admin token as the rest.
  A `CODEOWNERS` line can say who reviews it.
- **A misspelled attribute** fails the plan for a project, in all three ways. In the platform data it is ignored, in
  HCL as in JSON.
- **A new private project needs a permission template that lets the token's user in.** Else the apply fails with
  `Insufficient privileges` ([Fix a plan that fails](../README.md#fix-a-plan-that-fails-after-a-change-in-the-ui)).
  SonarQube prefers a template whose key pattern matches over the default one. The instance used for the branch
  `onboarding-example` has such a template (`.*`), so the projects there are `public`.
