# SonarQube in OpenTofu, all in HCL

OpenTofu manages what everyone shares on a SonarQube Server, and the projects of the teams. [REQUIREMENTS.md](REQUIREMENTS.md) says what
the example holds.

```
platform/                  what everyone shares: gates, profiles, permission template, settings. Its outputs are what a team can use
teams/<team>/              one module per team: its projects, and whatever else it has
modules/team/              the projects of a team with their gate, profiles and access, and its portfolio
modules/quality_gate/      a gate of a team's own
modules/quality_profile/   a profile with its rules, linked to its parent
environments/<env>/        root module: one instance, one state. main.tf says which teams it manages
```

`platform/` and `teams/` are the same code in every environment. A team refers to an object, never to its name:
`var.platform.quality_gates.strict`, `module.gate`, `module.team.projects["mobile:app"]`. So OpenTofu knows the order, and a reference
to something that does not exist fails in the plan.

## Plan and apply

```sh
cp .mise.local.toml.example .mise.local.toml   # git-ignored: fill in the token of an administrator, and the secret
cd environments/test
tofu init
tofu plan -out=tfplan
tofu apply tfplan
```

The webhook secret ends up in the state and in a saved plan: keep both private.

## Add a project

Add a line to `projects` in `teams/<team>/main.tf`. It gets the gate, the profiles and the groups of the team, its tag, and a place in
its portfolio. Write down only what differs:

```hcl
"payments:refunds" = { name = "Refunds" }
"payments:ledger" = {
  name     = "Ledger"
  gate     = var.platform.quality_gates.strict
  profiles = [var.platform.quality_profiles.company_java] # replaces the profile of the same language
  access   = { auditors = "viewers" }                     # group = tier: ci, developers, security, viewers
}
```

## Add a team

1. Make sure that SonarQube has the groups `<team>-developers` and `<team>-ci`.
2. Copy a folder in `teams/` and write its projects. The name of the folder is the name of the team.
3. Copy a `module` block in `environments/<env>/main.tf`, in each environment that manages the team. Keep its `depends_on`.

## Give a team a gate, a profile or something else of its own

A gate is a module next to the projects, a profile likewise ([`teams/identity`](teams/identity/main.tf)):

```hcl
module "gate" {
  source = "../../modules/quality_gate"

  name       = "Shop"
  conditions = { new_coverage = { op = "LT", threshold = 70 } }
}
```

Then `gate = module.gate` for the whole team, or for one project. Anything else is a resource of the provider, linked to the projects:
a link for each project in [`teams/payments`](teams/payments/main.tf), a webhook in [`teams/mobile`](teams/mobile/main.tf). The folder
then needs the provider in its `terraform.tf`. `a_team_writes_only_these_resources` in
[the tests](environments/test/tests/environment.tftest.hcl) lists the types that a team may use.

## Import what exists

1. In `environments/<env>/imports.tf`, fill in the `default` of `existing`: keys, names and IDs. A new team needs its own
   `import` blocks there too: projects, gate and profile assignments, portfolio.
2. Plan. `will be imported` is taken over, `will be updated` or `must be replaced` shows what the apply changes on the instance, and an
   object that exists but shows `will be created` is missing in `existing`: the apply would fail, or make a second link or webhook.
3. Apply, and plan again. The first apply only adds permissions to a group; the second plan shows what it takes away.
4. Empty `existing`. The `import` blocks may go too.

What is not in the code, also the access of a group that is not, stays as it is on the instance and appears in no plan.

## What a team can and cannot do

| In its own folder, a team can | It cannot |
|---|---|
| add, change and drop projects | rename a project: the apply ignores it, and the plan warns |
| choose the gate and profiles of each project, or make its own | make its gate the default of the instance |
| give any group a tier on its projects | give `admin`, or a permission outside the tiers |
| add links and webhooks, computed over its projects if it likes | write another type of resource, unless the platform team lists it |

These are guards against mistakes, not against intent: the owner of a folder decides who may change it, so let the platform team review
`platform/`, `modules/` and `environments/` (CODEOWNERS), and look for project keys in quotes outside `projects` in a team's change.

What leaves the code: a project, its gate and profile assignments, a portfolio, a profile and a team's gate stay in SonarQube, and
OpenTofu forgets them. The access of the groups, links and webhooks are deleted.

## Checks

None of them needs SonarQube:

```sh
tofu fmt -check -recursive
tflint --recursive --config "$PWD/.tflint.hcl"                             # also finds a project key that is written twice
(cd environments/test && tofu init && tofu validate && tofu test)          # the same in environments/prod
(cd modules/team && tofu init && tofu test)                                # the same in the other modules
```

`Object attribute is ignored` in a plan is a typo in a project, and does not stop it: read the warnings.
