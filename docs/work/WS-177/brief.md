# SonarQube Terraform architecture brief

Dec 21, 2026 · @tomi

## Purpose and context

This repository manages SonarQube Enterprise configuration with Terraform for thousands of projects owned by many teams, across a prod and a test instance.

- **Provider:** `jdamata/sonarqube`, a community provider with no vendor support. Pin an exact version (0.16.21 was current in April 2026).
- **Environments:** prod and test. The test database is cloned from prod regularly, so test always starts as a copy of prod.
- **Identity:** users and group membership come from SSO. Terraform only refers to group names.
- **Goal:** a simple, working first build that can be extended and upgraded later without restructuring or manual state surgery.
- **Status:** the design below was agreed in discussion. No code has been run. Every HCL snippet here is illustrative and must be checked with `terraform validate` and the provider documentation.

**Scope of this guide:** the simple first build only. That is three folders (`data/`, `modules/`, `environments/`) and two stacks per environment, applied by hand. Every SonarQube Enterprise feature has a defined place in this structure. Further layers are listed under Later iterations and must not be built yet.

## Core principles

Three top-level folders have strictly separate jobs: `data/` says what exists, `modules/` says how it is built, and `environments/` says where it goes.

1. **`data/` holds values only.** It contains data-only modules (locals and outputs). It must never contain `resource`, `data`, `provider` or backend blocks, anything environment-specific, or secrets. Several root modules load it, so anything with side effects would be created once per loader.
2. **`modules/` holds resource blocks and variable types only.** No values, no provider configuration, no backends.
3. **`environments/` holds root modules.** Each has a backend, provider configuration, environment values, overrides and module calls. A root module reads values from `data/` and passes them into `modules/`. `data/` and `modules/` never reference each other.
4. **One root module is one state and one blast radius.**
5. **Stacks share names, not state.** Gate names, profile names, integration keys, project keys and tags are the contracts. Do not use `terraform_remote_state`.
6. **Resource addresses come from `for_each` keys, never `count`.** Keys must not encode anything that changes, such as org structure. Tags carry org structure because they are cheap to change.
7. **Prefer defaults to per-project resources.** A default gate, default profiles, permission templates matched by key pattern and portfolios selected by tag keep each project at one to three resources.
8. **Out of scope for Terraform:** users, group membership, tokens, the licence, and server installation (database, JVM, cluster, plugins).

## Repository layout

Each leaf folder under `environments/` is one root module with its own state, giving four states in total.

```
sonarqube-config/
  CODEOWNERS
  data/                    values only
    schema/
      projects/main.tf     typed pass-through + key check
    platform/
      quality_gates.tf
      quality_profiles.tf
      permissions.tf
      settings.tf
      outputs.tf
    projects/
      main.tf              registers teams, adds key prefix and team tag
      portfolios.tf        one per team, derived from the team tag
      applications.tf
      outputs.tf
      <team>/
        generated/*.json   one file per project
        custom.tf          optional hand-written entries, empty by default
        outputs.tf         standard loader + schema check
  modules/                 resources and types only
    platform/              gates, profiles, permission templates, settings,
                           new code, DevOps integrations, auth, webhooks,
                           portfolios
    projects/              project, binding, gate and profile associations,
                           applications
  environments/
    prod/
      platform/            main.tf, versions.tf (backend + provider)
      projects/
    test/                  same shape, test values and overrides
```

## Stacks and state

Each environment has two stacks, platform and projects, always applied in that order.

| Stack | Owns | Reads from `data/` | Changes |
| --- | --- | --- | --- |
| Platform | Quality gates, quality profiles, permission templates, global settings, new code default, DevOps integrations, SSO settings, webhooks, portfolios | `data/platform`, plus team names and portfolios from `data/projects` | Rarely |
| Projects | Projects, repository bindings, gate and profile associations, applications | `data/projects`, plus gate and profile names from `data/platform` | Daily |

- **Why two stacks and not one:** the projects stack grows to thousands of resources and changes daily. Keeping platform apart keeps its plans fast and its blast radius small. Splitting a state later is manual work, so this split is made from the start.
- **Portfolios and applications:** portfolios select projects by tag, so they do not depend on project resources and sit in platform. Applications list project keys, so they sit in projects.
- **Additions** follow the apply order, so a new gate exists before a project uses it.
- **Removals that cross stacks take two changes in reverse order.** To retire a gate, first move projects off it and apply projects, then delete the gate and apply platform.
- **Addresses** are built from the module call name, the resource name and the `for_each` key, for example `module.projects.sonarqube_project.this["payments.ledger"]`. Folder paths under `data/` never appear in state, so moving data folders is safe.
- **Identifiers inside resources:** projects, portfolios and usually gates use natural keys. Quality profiles, permission templates and webhooks have server-generated IDs. This matters for the test refresh.

## Data model

The contract for a team folder is its `projects` output, a map from project name to an object, checked by the shared schema module.

**Project fields**

| Field | Required | Meaning |
| --- | --- | --- |
| `name` | Yes | Display name |
| `alm` | Yes | Key of the DevOps integration, same key in prod and test |
| `repo` | Yes | Repository to bind |
| `gate` | No | Quality gate name. Absent means not managed, so the server default applies |
| `profiles` | No | Map of language to quality profile name |
| `tags` | No | Extra tags |

New optional fields are added to the schema when a feature needs them. Adding an optional field never breaks existing data.

**Inside a team folder**

- `generated/*.json`: one file per project. Plain JSON is preferred because values are inert and creating or deleting a project is adding or removing a file.
- `custom.tf`: a `local.custom` map, empty by default, for entries that need loops or computed values.
- `outputs.tf`: the standard loader. It merges generated and custom entries (custom wins), passes the result through the schema module and outputs it.

**Schema module (`data/schema/projects`)**

A typed input variable plus an output that returns it. A second untyped input carries the same value so a validation can reject unknown keys, because type conversion silently drops attributes that are not in the type.

**Aggregator (`data/projects/main.tf`)**

- Registers every team folder with an explicit `module` block. Terraform cannot discover folders, so this file is the registry.
- Stamps each project: the key becomes `<team>.<name>`, and tags gain `team-<team>`.
- Outputs `projects` and `teams`.
- `portfolios.tf` derives one portfolio per team from the team tag. `applications.tf` lists applications by project key.

```hcl
projects = merge([
  for team, list in local.teams : {
    for key, p in list :
    "${team}.${key}" => merge(p, {
      team = team
      tags = concat(p.tags, ["team-${team}"])
    })
  }
]...)
```

**References instead of bare strings**

`data/platform` exports each gate and profile name as a constant, so a team’s `custom.tf` writes `module.platform.gate.legacy`. A typo fails at `terraform validate`. The projects module also looks each used gate up with a data source, so the plan fails if the gate is missing on the server.

## Enterprise features and where they live

Every SonarQube Enterprise feature has a place in the two stacks, so supporting one means adding a file to an existing module and not a new layer.

| Feature | Values come from | Built in | Notes |
| --- | --- | --- | --- |
| Portfolios | `data/projects/portfolios.tf` | `modules/platform` | Selected by tag. Start with one per team |
| Applications | `data/projects/applications.tf` | `modules/projects` | Each lists its project keys |
| Several DevOps platform integrations | Environment root (URLs, app IDs, secrets) | `modules/platform` | A map of instances. Each project names one in `alm`. GitHub, GitLab, Azure DevOps and Bitbucket each have their own integration and binding resources |
| SSO and group provisioning | Environment root (endpoints) and `data/platform/settings.tf` | `modules/platform` | Groups come from the identity provider. Terraform uses group names only |
| Permission templates | `data/platform/permissions.tf` and team names | `modules/platform` | One per team, matched by key prefix, plus the default |
| Branch analysis and new code definition | `data/platform` | `modules/platform` | A global default. A per-project override is a later optional field |
| Licence, audit logs, server and cluster configuration | Not in this repository | Not Terraform | Handled by deployment tooling or by hand |

Add these one at a time, after the two stacks work end to end for a handful of projects.

## Environments and the test refresh

Prod and test load the same `data/`, so they differ only in what `environments/test` states explicitly, and after every database clone the test state is replaced with a copy of prod’s.

**What differs per environment**

- Base URL, webhooks, SSO endpoints and DevOps integration details. Integration keys stay the same in both, pointing at test apps on test, so project bindings survive a clone.
- Setting overrides, merged at the environment level: `settings = merge(module.platform_data.settings, { ... })`. The platform module filters out null values, so null means unset in this environment.
- Secrets, supplied as environment variables when applying.
- Temporary experiments are not overrides. Change shared data on a branch and apply that branch to test only.

**Why the clone needs handling**

A clone does not touch the test state. Afterwards, resources with natural keys are simply reset to the test configuration, but resources with server-generated IDs no longer match, so Terraform would try to recreate them and fail or duplicate. Objects that came from prod and are absent from the test state are never cleaned up.

**Refresh procedure**

1. Restore the prod database into test and restart SonarQube. Keep test closed to users and scanners.
2. For each stack in order (platform, then projects): `terraform state pull` from prod, then `terraform state push -force` into test.
3. Apply each test stack. The only changes are the intended test differences.
4. Re-apply the test licence if the edition requires it, then reopen test.

**Rules**

- Run the refresh from the main branch only, and make no prod applies between the database dump and the state copy.
- State flows from prod to test only, never the reverse.
- After a clone, prod user tokens work on test and the copied state holds prod’s secrets. Protect test state to the prod standard.
- An alternative for disposable resources such as webhooks is to delete them through the API after the restore and let Terraform recreate them.

## Workflow and ownership

Every change is a pull request, and after merge the platform team applies it by hand, on test first and then on prod.

**Applying changes**

- Run `terraform plan` and `terraform apply` from the main branch, platform first and then projects.
- Apply test before prod, and treat the test plan as the rehearsal for prod.
- Plan every state from time to time to spot changes made in the UI.

**Ownership (CODEOWNERS)**

| Path | Owner |
| --- | --- |
| `modules/`, `environments/` | Platform team |
| `data/platform/`, `data/schema/` and the top-level files in `data/projects/` | Platform team |
| `data/projects/<team>/` | The team |

**Adding or removing a project**

- A project is one JSON file in the team’s folder, or one entry in its `custom.tf`.
- Projects carry `prevent_destroy`, because deleting a project deletes its analysis history. Removing one is a deliberate, reviewed change.

**Adopting what already exists**

- Export projects from the SonarQube API into JSON files and adopt them with `import` blocks using `for_each`.
- Old quality gates: inventory gates and their projects; choose a target gate for each; record exceptions in data; import the old gates and then delete them from code so the removals appear in a reviewed plan; rehearse on test; then restrict who can administer gates.
- Mark gates being retired as deprecated and use a `check` block to warn while projects still use them.

## Open decisions and risks

Two decisions are still open, and both set state addresses, so they must be made before the first apply of the projects stack.

**Open decisions**

| Decision | Options | Note |
| --- | --- | --- |
| Shape of the projects module | Plural `projects` taking the whole map, or singular `project` called with `for_each` | Singular suits growing per-project logic. Switching later needs one `moved` block per project |
| Project key format | `<team>.<name>`, or keep existing keys | Renaming existing keys breaks scanner configuration. If keys stay, add a duplicate check across teams |

Already decided: project data is JSON, projects are managed in Terraform, and team folders are flat.

**Risks and things to verify**

- Provider attribute names and import ID formats in this guide are from memory. Check each resource in the provider documentation.
- Type conversion drops unknown attributes silently. The key check in the schema module is what catches misspelled fields.
- `moved` blocks cannot loop, and `removed` blocks are believed not to target single `for_each` instances. Confirm on the Terraform version in use.
- Confirm that projects on a deleted quality gate fall back to the default gate.
- Confirm whether the server ID changes after a database clone and a test licence must be re-applied.
- Permission templates apply when a project is created. Changing a template later needs a bulk re-apply through the API.
- A projects state with thousands of projects plans slowly, because every refresh is an API call per resource. Split it if plans exceed a couple of minutes.
- DevOps integration secrets are stored in state. Restrict access to the state backend.
- A project with no `gate` or `profiles` in data is not forced to the default. It keeps whatever SonarQube currently has.

## Suggested build order

Build one layer at a time on the test instance, and get a complete path working for a handful of projects before adding features.

1. **Set up.** Pin Terraform and the provider version. Create the state backend. Create a service account and admin token in SonarQube by hand and keep the token in a secret store.
2. **Platform, minimal.** Write `data/platform` with quality gates only, `modules/platform` and `environments/test/platform`. Import the existing gates you keep. Apply on test.
3. **Data.** Write `data/schema/projects`, one team folder with two or three JSON files, and the aggregator. Check the merged output with `terraform console`, with no provider involved.
4. **Decide.** Settle the two open decisions on module shape and key format.
5. **Projects, minimal.** Write `modules/projects` with the project resource and the gate association, and `environments/test/projects`. Adopt the existing projects with `import` blocks. Apply on test.
6. **Prod.** Create the prod root modules and adopt the same scope with the same imports. The plan should show imports and nothing else.
7. **Refresh.** Rehearse a full database clone and test refresh by hand. Before step 6 there is no prod state to copy, so a clone before then means importing into test again.
8. **Extend platform,** one file at a time, test then prod: quality profiles, permission templates per team, settings, new code default, DevOps integrations, SSO settings, webhooks.
9. **Extend projects:** repository bindings, then profile associations.
10. **Enterprise features:** portfolios, then applications.
11. **Scale up.** Export the remaining projects from the SonarQube API into JSON files and import them, one team at a time.
12. **Clean up.** Run the quality gate cleanup on test, then prod.

## Later iterations

None of these belong to the first build. The structure leaves room for each one, and none needs existing folders renamed or project keys changed.

- A separate governance stack for portfolios and applications, if they grow or change on their own rhythm. This is a state move between stacks.
- Team defaults and presets: shared bundles of gate, profiles and settings.
- A free-form per-project `settings` map and other optional schema fields.
- Kinds: alternative project modules selected by a field.
- Extensions: team-specific resources in a reviewed folder.
- A separate stack and state for a single team.
- Org or group folders above teams that add tags to their teams’ projects.
- CI pipelines, onboarding automation and policy checks.
