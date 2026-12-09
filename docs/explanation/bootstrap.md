# How the bootstrap works

Why the bootstrap only reads, how it matches projects to repositories, and what it works around.

## Read-only by design

SonarQube and GitHub are only read. The SonarQube client (`lib/sonar.py`) uses `ReadOnlySession`, which refuses
every HTTP method except GET and HEAD (`tests/lib/test_sonar.py` checks it). GitHub is read with
`gh api --method GET` and no request body (`tests/fetch/test_github.py` checks the command). No script runs `tofu`;
`moved` only reads a plan JSON you produced. The only writes are local files: `.bootstrap/`,
`data/`, `environments/base.tfvars.json`, `imports.tf`, `moved.tf`,
`moved_imports.tf`, and, through `sonar-iac issue-form`, the issue form.

## How projects are matched to repositories

A project's repository comes from its GitHub binding in SonarQube, if it has one. That is the strongest signal;
several projects bound to one repository are a monorepo, which is fine. Otherwise `github.match.key_patterns`
apply: regexes on the key, tried in order, whose `repo` group is compared with the repository name.

A match is a conflict when one key matches a repository name in several orgs, or several keys (`FOO:pay`,
`FOO_pay`) match one repository. Conflicts are kept and flagged: `conflict` in `project_properties.json`, own
sections in `match.md`, and the `data/projects/_conflict/` folder.

## Project permissions and the standard

`generate` takes the standard groups from the default permission template (`standard_groups` in
`environments/base.tfvars.json`). A project whose standard groups have exactly those permissions gets nothing written
for them: the stack adds them to every project, so changing `standard_groups` changes all those projects at
once.

- **The project creator.** If the template grants the project creator permissions (the "Project Creators"
  entry, for example `admin`), every project has that user with those permissions. They are recognized, not
  written per project, and stay as they are in SonarQube (`config.md` "Left as is").
- **Projects that differ** (an older template, manual changes) are listed in `config.md`. With
  `follow_standard_permissions: false`, their permissions are kept and written per project (`group_roles`,
  `exclude_standard_groups`). With `true`, they get the standard on the next apply; `config.md` "Permissions
  set to the standard" lists every change.
- **Keys with `:`** can't import permissions, because the provider's import ID splits on `:`. For them, the
  first apply only adds the missing permissions, and the second removes the extra ones. From the provider
  source, not yet tested.

## Why moves work only within one provider

A `moved` block changes a resource's address in the state. It can't change the resource type or the provider,
so `acme_sonar_project.x` can't become `sonarqube_project.x`. Nor can a `sonarqube_project` of an in-house
provider become one of `jdamata/sonarqube`: OpenTofu then asks the provider for a cross-type move, which fails
with `does not support moving resource state across resource types`. That is why `moved:generate` pairs only
deletes and creates of the same type and the same provider, and why a takeover from another provider forgets the old resources and imports
the objects again under the new one. Nothing in SonarQube changes either way.

## What the fetch and generate work around

- **Certificates.** The fetch uses the operating system's certificate store (`truststore`), so a company CA or a
  TLS-inspecting proxy works without extra settings.
- **Built-in gates** have no editors: the API answers 400, so the fetch doesn't ask.
- **Profile rules.** The fetch reads the rules of every managed profile and of its parents, built-in ones too: a
  child's deactivated rules are only visible against its parent's.
- **Bindings.** A 404 that says `is not bound` means the project has no binding; any other 404 (a project gone,
  an endpoint missing) is an error.
- **Editions.** Applications and portfolios are fetched only where `components/search` knows their qualifier;
  a lower edition has none.
- **Last analysis.** `lastAnalysisDate` is only in the `projects/search` listing; without it, the project was never
  analyzed.
- **Gate conditions** are a map keyed by metric, which the gate module passes on sorted by metric: the
  provider reads them back in that order, so their order in the file plans no change.
- **Permission imports.** The importer splits its ID on `:`, so a key such as `org:repo` can't be expressed, and
  a login with upper-case letters is not found back (SonarQube 26.11: `resource missing an identifier`). Both
  are idempotent creates instead.
- **Profile rules are idempotent.** `activate_rule` updates an active rule in place, and deactivating an inactive
  rule changes nothing, so creating them against the existing profile only reapplies the same state.
- **CSV reports** are UTF-8 with a BOM, so Excel opens them as UTF-8, and a cell is cut at 32,000 characters
  (Excel's limit is 32,767).

## Why the GitHub integration needs special handling

The provider can't import `sonarqube_alm_github`, and the API never returns its secrets. An existing
integration can therefore enter the state only by a move from an older state, or by being deleted and created
again. Every create or update sends the secrets in `TF_VAR_alm_secrets`. That is why `manage_alm` defaults to
`false` (the integration is written key-only), and why `generate` reports the integration as a conflict when it is on.
