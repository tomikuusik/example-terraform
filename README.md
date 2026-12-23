# SonarQube in OpenTofu, all in HCL

OpenTofu manages what everyone shares on a SonarQube Server, and the projects of the teams. [REQUIREMENTS.md](REQUIREMENTS.md) says what
the example holds.

| Folder | Holds |
|---|---|
| `platform/` | What everyone shares: gates, profiles, permission template, settings. Its outputs are what a team can use |
| `teams/<team>/` | One team: its projects, and whatever else it has. The name of the folder is the name of the team |
| `modules/team/` | What every project of a team gets: private, tag, gate, profiles, access. And the portfolio of the team |
| `modules/quality_profile/` | A profile with its rules, linked to its parent |
| `environments/<env>/` | Root module: one instance, one state. `main.tf` says which teams it manages |
| `imports/` | Templates to copy, for what an instance has already |

`platform/` and `teams/` are the same code in every environment. A team refers to an object, never to its name:
`var.platform.quality_gates.strict`, `sonarqube_qualitygate.shop`, `module.team.projects["mobile:app"]`. So OpenTofu knows the order, and a
reference to something that does not exist fails in the plan.

## Plan and apply

The versions and the variables come from [mise](https://mise.jdx.dev).

```sh
cp .mise.local.toml.example environments/test/.mise.local.toml   # git-ignored: the token of an administrator, and the secret
cd environments/test
tofu init
tofu plan -out=tfplan
tofu apply tfplan
```

**Read every plan for one thing:** a project that is to be *created* must be new. If SonarQube has it already, stop: it needs a `moved` or
an `import` block.

The webhook secret ends up in the state and in the saved plan: keep both private. Git ignores both.

## Add a project

Add a line to `projects` in `teams/<team>/main.tf`. It gets the gate, the profiles and the groups of the team, its tag, and a place in
its portfolio. Write down only what differs:

```hcl
"payments:refunds" = { name = "Refunds" }
"payments:ledger" = {
  name     = "Ledger"
  gate     = var.platform.quality_gates.strict
  profiles = [var.platform.quality_profiles.company_java] # replaces the profile of the same language
  access   = { auditors = "viewers" }                     # another group = its tier: ci, developers, security, viewers
}
"payments:docs" = { name = "Docs", public = true, tags = ["docs"] } # the tags come on top of that of the team
```

- **Permissions that no tier has:** add a tier, one line in `tiers` of [`modules/team/main.tf`](modules/team/main.tf), never with `admin`.
- **Another gate until a date:** `gate = timecmp(plantimestamp(), "2027-04-01T00:00:00Z") < 0 ? var.platform.quality_gates.standard : null`. `null` is the gate of the team; a project with its own gate names that instead. The first apply after the date changes it back, not the date itself.

## Add a team

1. Make sure that SonarQube has the groups `<team>-developers` and `<team>-ci`.
2. Copy `teams/payments`, write the projects of the team, and delete the links.
3. Copy a `module` block in `environments/<env>/main.tf`, in each environment that manages the team. Keep its `depends_on`. Run `tofu init`.

## Give a team something of its own

Write it next to the projects, as a resource of the provider, and take the project from `module.team.projects["<key>"].project`:

| | Example |
|---|---|
| Gate | [`teams/shop`](teams/shop/main.tf). Keep its `destroy = false` |
| Profile | [`teams/identity`](teams/identity/main.tf), with `modules/quality_profile`. `params` sets parameters of its rules, `deactivate` switches rules of the parent off |
| Editors of a profile | `sonarqube_qualityprofile_usergroup_association` with `profile_name = module.java.name`, `language = module.java.language`, and `group_name` or `login_name`. No plan shows what an editor changes in the rules |
| New code definition | `sonarqube_new_code_periods` with `project`, `type = "NUMBER_OF_DAYS"` and `value = "14"`. Give it `destroy = false`, so that a project that leaves the code keeps it |
| GitHub binding | `sonarqube_github_binding` with `project`, `repository = "acme/api"`, `monorepo = false`, `summary_comment_enabled = true`, and as `alm_setting` the key of the integration: an output of `platform/`, also in the type of `platform` in the team's `variables.tf`. Give it `destroy = false` |
| Application | `sonarqube_application` with `key`, `name`, `visibility = "private"` and `projects = [for project in module.team.projects : project.project]`. Give it `destroy = false`. With projects of several teams: in `environments/<env>/main.tf`, from an output of each team |
| Another portfolio | Copy `sonarqube_portfolio` from [`modules/team`](modules/team/main.tf) with its `lifecycle`. For several teams: in `platform/`, with `tags = ["team-payments", "team-shop"]` |
| Link for each project | [`teams/payments`](teams/payments/main.tf) |
| Webhook with a secret | [`teams/mobile`](teams/mobile/main.tf). The secret is a `sensitive` variable of the team and of each environment, and an argument of the module call |

## Add something that everyone shares

Write it in `platform/`, as a resource of the provider. A secret goes the way of `ci_webhook_secret` of `mobile`, with `platform/` in place of the
team, and needs a value in `tests/environment.tftest.hcl` of each environment.

| | |
|---|---|
| GitHub integration | `sonarqube_alm_github` with `key`, `url`, `app_id`, `client_id`, and the secrets `client_secret`, `private_key` and `webhook_secret` |
| Secured setting | `sonarqube_secured_setting`: its `key` ends in `.secured`, its `value` is a secret. A `sonarqube_setting` that switches on what needs it, such as `sonar.auth.github.enabled`, gets a `depends_on` |
| Gate like another | `dynamic "condition"` with `for_each = merge({ for c in sonarqube_qualitygate.standard.condition : c.metric => c }, { new_coverage = { op = "LT", threshold = "70" } })`, and in `content` `metric = condition.key`, `op = condition.value.op`, `threshold = condition.value.threshold`. A team that does this adds `condition = set(object({ metric = string, op = string, threshold = string }))` to the type of `quality_gates` in its `variables.tf` |

## Move a project to another team

Move its line, and add to `main.tf` of each environment that manages both teams:

```hcl
moved {
  from = module.payments.module.team.sonarqube_project.this["payments:reports"]
  to   = module.shop.module.team.sonarqube_project.this["payments:reports"]
}
```

The rest needs no block: the gate and the profiles of the new team are assigned, and the access and links of the old team end. Only another
group in `access` that the project keeps needs the same block, for `sonarqube_permissions.this["<project key>/<group>"]` (`"<project key>/<group>/public"` for a public project). Delete the blocks once
every environment has applied them.

- **An environment that manages only the old team** forgets the project and takes its access away: let it manage the new team first.
- **One that manages only the new team** needs an `import` block instead.
- **A language for which the new team has no profile** keeps the profile of the old team, and no code says so. Take it away in SonarQube.

**Forgotten?** The plan shows the project under `will be created`. The apply takes the access of the old team away, and then fails with
"already exists", also when it runs again. Import the project (the first two blocks of [`imports/team.tf.example`](imports/team.tf.example)) and apply.

## Remove a project or a team

Delete the line, or the folder and its `module` blocks. The project, its gate and profile assignments, the portfolio, a profile and the
gate of a team stay in SonarQube, and OpenTofu forgets them. The access of the groups, links and webhooks are deleted. A project that stays
keeps its tag, so it stays in the portfolio.

When a **profile** leaves, tell each environment to leave its rules active, or the apply switches them off:

```hcl
removed {
  from = module.identity.module.java.sonarqube_qualityprofile_activate_rule.this

  lifecycle {
    destroy = false
  }
}
```

A profile with `deactivate` needs the same block for `sonarqube_qualityprofile_deactivate_rule.this`.

## Import what exists

1. The platform first, once per instance: copy [`imports/platform.tf.example`](imports/platform.tf.example) to `environments/<env>/import_platform.tf` and fill it in.
2. Then one team after the other: copy [`imports/team.tf.example`](imports/team.tf.example) to `environments/<env>/import_<team>.tf`.
3. Plan. A project, gate, profile, permission template, portfolio, application, link or webhook under `will be created` is missing in the import: the apply would
   fail, or make a second one. Everything else may be created: SonarQube takes it for what it has already.
   Read `will be updated` too: a project loses the tags that are not in the code.
4. Apply, and plan again. The first apply only adds to the permissions of a group; the second plan shows what it takes away.
5. Delete the copies. `tofu test` cannot run while they are there: OpenTofu crashes when it imports with a mock provider.

## What is not protected

- A move without `moved`, and a profile that leaves without `removed`: only a look at the plan finds them.
- One project key in two teams: the plan passes, the apply fails. Twice in one team: only TFLint finds it.
- A misspelled attribute of a project is a warning in the plan (`Object attribute is ignored`), and the project gets what its team has.
- A rule that leaves `activate` is switched off in that profile, also when the parent has it. To have the parent's severity again, write that severity.
- A rule that leaves `deactivate` is switched **on**, also when it was off before. To leave it off, keep it there.
- The provider does not read the rules of a profile: one that somebody switches off in SonarQube appears in no plan.
- The name of a project or profile, the parent of a profile and the visibility of a portfolio are set at creation only. A plan warns, but after an
  import it cannot see the parent.
- What is not in the code, also the access of a group that is not, stays as it is on the instance and appears in no plan.
- A team's code can do whatever the token can. A test refuses the word `sonarqube_permission` in `teams/`; the real protection is that the platform team
  reviews every change. This example has no `CODEOWNERS` and no CI for that.

**Tried on SonarQube Community Build 26.11:** all of this but portfolios, applications, the GitHub binding and secured settings; the first three need a paid edition.

## Checks

None of them needs SonarQube:

```sh
tofu fmt -check -recursive
tflint --recursive --config "$PWD/.tflint.hcl"                      # also finds a project key that is written twice
(cd environments/test && tofu init && tofu validate && tofu test)   # the same in environments/prod
(cd modules/team && tofu init && tofu test)                         # the same in modules/quality_profile
```
