# sonarqube-iac-example

A small but complete **reference** for managing SonarQube configuration with OpenTofu
using a data-driven **project factory**: one YAML file per SonarQube project, conventions
in one place, quality gates and profiles as data, JSON Schemas for editor autocompletion,
an issue → PR flow, and a scripted **migration** from a naive legacy layout with
`moved`/`import` blocks and **0 to destroy**.

Everything uses the fictional company **ACME** and runs locally: a SonarQube Community
container plus local OpenTofu state. Validation, schemas and unit tests (mocked provider)
need no SonarQube at all.

> Demo, not production code. See [Limitations](#limitations-of-the-demo).

---

## Contents

- [Quick start](#quick-start)
- [Example data at scale](#example-data-at-scale) (~1000 projects, ~100 gates)
- [Provider coverage](#provider-coverage) (all 35 resource types, where each is configured)
- [Architecture](#architecture)
- [Folder guide](#folder-guide)
- [Conventions and precedence](#conventions-and-precedence) (worked example: `PAY:billing`)
- [Day-to-day changes](#day-to-day-changes) (add / change / move / delete a project, add a gate or profile)
- [Escape hatch: `custom_*.tf`](#escape-hatch-custom_tf)
- [Editor setup](#editor-setup)
- [Checks: pre-commit, tests, CI](#checks-pre-commit-tests-ci)
- [Issue → PR → apply](#issue--pr--apply)
- [Migration demo](#migration-demo) and [mapping to a real migration](#mapping-to-a-real-migration)
- [Test environment overlay](#test-environment-overlay)
- [Cleaning up](#cleaning-up)
- [Limitations of the demo](#limitations-of-the-demo)
- [Relation to Cloud Foundation Fabric's project factory](#relation-to-cloud-foundation-fabrics-project-factory)
- [Provider notes](#provider-notes)

---

## Quick start

Prerequisites: [`mise`](https://mise.jdx.dev), Docker with Compose. Everything else
(OpenTofu, Python, uv, jq, pre-commit) is pinned in [`mise.toml`](mise.toml).

```bash
mise trust && mise install
cp .env.example .env            # optional: change SONAR_PORT/SONAR_HOST if port 9000 is taken
mise run sonar:up               # SonarQube Community + Postgres (docker compose)
mise run sonar:bootstrap        # waits for UP, replaces admin/admin, creates a token -> .env,
                                #   installs plugins (+ restart), adds DUMMY demo secrets
mise run demo:plan
mise run demo:apply
mise run demo:plan              # -> "No changes."
```

Or all in one go, **including example data**: `mise run demo:up` (= `sonar:up`,
`sonar:bootstrap`, `demo:apply`, `sonar:seed`). `sonar:seed` scans the tiny code bases in
[`examples/sources/`](examples/sources/README.md) with the official scanner container
(compose profile `seed`, on the compose network), so the managed projects show real
issues, duplications and gate results. Then open <http://localhost:9000> (or your
`SONAR_HOST`) and log in as `admin` with `SONAR_ADMIN_PASSWORD` from `.env`. Scans don't
touch what OpenTofu manages: `demo:plan` stays at `No changes`. Links in scanner output
point at `https://sonarqube.acme.example` - that is the managed instance setting
`sonar.core.serverBaseURL` (demo.tfvars) doing its job.

**Linux:** SonarQube's embedded Elasticsearch needs `vm.max_map_count >= 524288`:

```bash
sudo sysctl -w vm.max_map_count=524288   # persist it in /etc/sysctl.d/ if you like
```

Secrets only travel via environment variables: `mise` loads `.env` (git-ignored, written
by the bootstrap script) and maps it to `TF_VAR_sonar_host` / `TF_VAR_sonar_token`. The
token and admin password are masked in task output. The same goes for the secret values of
secured settings and DevOps integrations: `TF_VAR_secured_settings` and `TF_VAR_alm_secrets`
(JSON maps in `.env`, see `.env.example`). The bootstrap fills them with the dummy value
`demo-not-a-secret` for the local demo - in a real setup they come from a vault / CI secret.

All tasks: `mise tasks`.

| Task | What it does |
|---|---|
| `sonar:up` / `sonar:down` | start / stop the local SonarQube |
| `sonar:bootstrap` | wait for UP, change the default admin password, create a token, write `.env`, install plugins from `config/instance.yaml` (+ restart), add dummy demo secrets (idempotent) |
| `sonar:seed` | example data: scan `examples/sources/*` into the managed projects (after `demo:apply`) |
| `demo:up` | `sonar:up` + `sonar:bootstrap` + `demo:apply` + `sonar:seed` |
| `data:generate` | (re)generate the [large example data set](#example-data-at-scale) (~1000 projects, ~100 gates) |
| `schemas` | regenerate `schemas/` and the issue form dropdowns |
| `check` | all pre-commit hooks on all files (no SonarQube needed) |
| `validate` | `tofu validate` every root with `-backend=false` |
| `test` | `tofu test` with `mock_provider` (no SonarQube needed) |
| `demo:plan` / `demo:apply` | plan (also writes `plan.json`) / apply `environments/demo` |
| `show -- <KEY>` | resolved config + effective permissions of one project |
| `legacy:apply`, `legacy:copy-state`, `migrate:generate`, `migrate:clean` | migration demo |
| `clean` | throw everything away (SonarQube volumes + local state) |

### The demo in five minutes

1. **Plan → apply → plan** shows `No changes` (see above).
2. **One change, everything follows.** In `config/conventions.yaml`, drop `issueadmin`
   from the `developer` set and run `mise run demo:plan`:
   ```
   # module.platform.sonarqube_permissions.template["ACME.SonarQube Developer"] will be updated in-place
   # module.project_factory.module.project["PAY:checkout"].sonarqube_permissions.groups["ACME.SonarQube Developer"] will be updated in-place
   # module.project_factory.module.project["PAY:checkout"].sonarqube_permissions.groups["ACME.Team Payments"] will be updated in-place
   ...
   Plan: 0 to add, 8 to change, 0 to destroy.
   ```
   The default permission template (new projects) **and** every existing project change.
   Revert with `git checkout config/conventions.yaml`.
3. **Resolved config:** `mise run show -- PAY:billing`.
4. **Validation:** in `projects/team_payments/PAY_billing.yaml` rename `quality_gate` to
   `qualtiy_gate`, or set a group to `superuser`, then `mise run check`:
   ```
   projects/team_payments/PAY_billing.yaml::$: Additional properties are not allowed ('qualtiy_gate' was unexpected)
   projects/team_payments/PAY_billing.yaml::$.group_roles['ACME.Team Search']: 'superuser' is not one of ['admin', 'developer', 'reader', 'scanner']
   ```
   Your editor shows the same error while you type (see [Editor setup](#editor-setup)).
   If the schema is bypassed, `tofu plan` still stops:
   `Project PAY:billing: group 'ACME.Team Search' uses unknown permission set 'superuser'. Known: admin, developer, reader, scanner.`

---

## Example data at scale

Next to the hand-written examples, the repo has a generated data set that shows the
factory with realistic volume: **1000 projects** in 44 team folders and **100 quality
gates** (`config/quality_gates/gen-*.yaml`). `tools/gen_example_data.py` produces it
deterministically (fixed seed); its files start with a `# GENERATED` header and are the only
ones the script ever rewrites or deletes. Variety: ~60% of teams set a team gate, ~25% of
projects override it, ~30% pick a quality profile, ~20% add tags, ~5% set a setting. The
team groups (`ACME.Team <Domain>`) are created from the `_team.yml` files
(`local.team_groups` in `environments/demo/main.tf`, demo only).

```bash
mise run data:generate                                    # regenerate (no diff if unchanged)
uv run tools/gen_example_data.py --projects 200 --gates 20 && mise run schemas   # other size
uv run tools/gen_example_data.py --projects 0 --gates 0 && mise run schemas      # remove it
```

Measured on a laptop against the local container: the first apply creates 6402 resources in
about 6.5 minutes, a no-change plan (with refresh) takes about 40 seconds, and `mise run check`
validates all 1100+ files in a few seconds. The migration demo numbers below were measured with
the hand-written data only; the generated projects add creates, never moves or destroys.
Removing generated projects later is a normal project deletion (`prevent_destroy`, see
[Day-to-day changes](#day-to-day-changes)).

## Provider coverage

Every resource type of `jdamata/sonarqube` v0.16.30 is driven by data. Applied = in the
state of the local demo (Community Build 26.11), verified with `demo:apply` + `No changes`.

| Resource type | Configured in | Applied |
|---|---|---|
| `sonarqube_project` | `projects/<team>/<KEY>.yaml` | yes |
| `sonarqube_qualitygate_project_association` | project / `_team.yml` `quality_gate` | yes |
| `sonarqube_qualityprofile_project_association` | project / `_team.yml` `quality_profiles` | yes |
| `sonarqube_permissions` (project) | `group_roles`, `user_roles` + `config/conventions.yaml` | yes |
| `sonarqube_project_links` | project `links` | yes |
| `sonarqube_project_main_branch` | project `main_branch` | yes |
| `sonarqube_new_code_periods` (project) | project `new_code_period` | yes |
| `sonarqube_github_binding`, `_gitlab_`, `_azure_`, `_bitbucket_binding` | project `binding` (type from `config/alm/`) | no - Developer edition+ |
| `sonarqube_qualitygate` | `config/quality_gates/<slug>.yaml` | yes |
| `sonarqube_qualitygate_usergroup_association` | gate `editors` | yes |
| `sonarqube_qualityprofile` | `config/quality_profiles/<lang>/<slug>.yaml` | yes |
| `sonarqube_qualityprofile_activate_rule` / `_deactivate_rule` | profile `rules.activate` / `rules.deactivate` | yes |
| `sonarqube_qualityprofile_usergroup_association` | profile `editors` | yes |
| `sonarqube_rule` | `config/rules/<key>.yaml` | yes |
| `sonarqube_permission_template` + `sonarqube_permissions` (template) | `config/conventions.yaml` | yes |
| `sonarqube_permission_template_default` | always (the managed template is the project default) | yes |
| `sonarqube_setting` | `config/instance.yaml` `settings` + `instance_settings` (tfvars, per env) | yes |
| `sonarqube_secured_setting` | `config/instance.yaml` `secured_settings` (keys) + `TF_VAR_secured_settings` (values) | yes |
| `sonarqube_new_code_periods` (instance) | `config/instance.yaml` `new_code_period` | yes |
| `sonarqube_plugin` | `config/instance.yaml` `plugins` (installed by bootstrap, imported) | yes |
| `sonarqube_alm_github`, `_gitlab`, `_azure`, `_bitbucket` | `config/alm/<key>.yaml` + `TF_VAR_alm_secrets` | github + gitlab (no azure/bitbucket file in the demo) |
| `sonarqube_application` | `config/applications/<key>.yaml` | no - Developer edition+ |
| `sonarqube_portfolio` | `config/portfolios/<key>.yaml` | no - Enterprise edition+ |
| `sonarqube_group`, `sonarqube_group_member` | `demo.tfvars` + `_team.yml` groups (demo only) | yes |
| `sonarqube_user`, `sonarqube_user_external_identity`, `sonarqube_user_token` | `demo.tfvars` `demo_users` (demo only) | yes |
| `sonarqube_webhook` | `custom_*.tf` (escape hatch example) | yes |

Edition-gated data is not silently ignored: with `edition = "community"` a plan shows a
`check` warning listing the skipped applications, portfolios and bindings. Set
`edition = "developer"` / `"enterprise"` on such an instance and they are applied.

## Architecture

```mermaid
flowchart LR
  subgraph data["Data (YAML, schema-checked)"]
    conv["config/conventions.yaml<br/>permission sets, standard groups, standard tags"]
    gates["config/quality_gates/*.yaml"]
    profiles["config/quality_profiles/&lt;lang&gt;/*.yaml"]
    projects["projects/&lt;team&gt;/_team.yml<br/>projects/&lt;team&gt;/&lt;KEY&gt;.yaml"]
  end

  subgraph root["environments/demo (root module, state)"]
    platform["module.platform<br/>default permission template + grants<br/>gates, profiles, instance settings<br/>(demo-only groups/users)"]
    factory["module.project_factory<br/>load files, precedence,<br/>for_each by project key"]
    project["module.project[KEY]<br/>project, gate + profile associations,<br/>group/user permissions, settings"]
    custom["custom_*.tf<br/>escape hatch (e.g. webhook)"]
  end

  conv --> platform
  gates --> platform
  profiles --> platform
  conv -- "data_merges" --> factory
  projects --> factory
  platform -- "conventions, gate/profile names<br/>(after they exist)" --> factory
  factory --> project
  factory -- "outputs.projects[KEY]" --> custom
  data -. "gen_schema.py" .-> schemas["schemas/*.schema.json<br/>+ issue form options"]
  schemas -. "IntelliJ / VS Code / pre-commit / CI" .-> projects
```

## Folder guide

| Path | Purpose |
|---|---|
| `config/conventions.yaml` | **single source of truth**: permission sets, standard groups (→ set), standard tags |
| `config/quality_gates/<slug>.yaml` | one gate per file: `name`, `is_default` (exactly one), `conditions` |
| `config/quality_profiles/<lang>/<slug>.yaml` | one profile per file: `name`, `language`, `parent`, `is_default` |
| `config/instance.yaml` | instance settings, secured setting keys, new-code period, plugins |
| `config/rules/<key>.yaml` | custom rules (from template rules) |
| `config/alm/<key>.yaml` | DevOps platform integrations (GitHub/GitLab/Azure/Bitbucket); secrets via env |
| `config/applications/`, `config/portfolios/` | applications / portfolios (edition-gated) |
| `projects/<team>/_team.yml` | team defaults (`.yml` so editor schema mappings don't overlap with projects) |
| `projects/<team>/<KEY>.yaml` | one project; file name = key with `:` → `_` (`PAY:checkout` → `PAY_checkout.yaml`) |
| `projects/area_unowned/`, `projects/area_cleanup/` | projects without an owning team / candidates for deletion |
| `schemas/` | **generated** JSON Schemas (committed; CI fails if stale) |
| `modules/platform` | instance-wide things: template + default + grants, gates (+ editors), profiles (+ rules, editors), custom rules, settings, secured settings, new-code period, plugins, DevOps integrations, demo groups/users/tokens |
| `modules/project-factory` | reads `projects/`, applies precedence, one `module.project` per key |
| `modules/project` | one project and everything attached to it (links, branch, new-code period, binding) |
| `modules/views` | applications and portfolios (after the projects exist) |
| `environments/demo` | the prod-like root used by the demo (local state) |
| `environments/test-overlay` | illustrative: test-only differences ([details](#test-environment-overlay)) |
| `legacy/` | the "before" picture for the migration demo |
| `tests/` | `tofu test` files with `mock_provider` |
| `projects/team_*` with a `# GENERATED` header, `config/quality_gates/gen-*` | [large example data set](#example-data-at-scale) from `tools/gen_example_data.py` |
| `examples/sources/` | seed data: tiny code bases scanned by `mise run sonar:seed` |
| `tools/` | Python helpers (`uv run tools/<script>.py --help`) and `show_project.sh` |
| `.github/` | issue form (generated), CI, issue → PR, CODEOWNERS |

Gates and profiles are referenced by **slug** (the file name): `quality_gate: acme-strict`,
`quality_profiles: { java: acme-java }`. Built-in gates/profiles ("Sonar way") are never
managed; they are only referenced by name, e.g. as a profile `parent`.

## Conventions and precedence

`config/conventions.yaml`:

```yaml
permission_sets:
  admin:     [admin, codeviewer, issueadmin, scan, securityhotspotadmin, user]
  developer: [codeviewer, issueadmin, scan, securityhotspotadmin, user]
  reader:    [codeviewer, user]
  scanner:   [codeviewer, scan, user]
standard_groups:
  ACME.SonarQube Admin: admin
  ACME.SonarQube Developer: developer
  ACME.SonarQube Service: admin
standard_tags: [managed-by-opentofu]
```

It is used twice, which is the point:

- `modules/platform` grants `standard_groups` on the **default permission template**, so a
  project created outside OpenTofu (e.g. by a first scan) gets the right permissions.
- `environments/demo` passes the same map as `data_merges.group_roles` to the factory, so
  **every managed project** gets them too, and later changes reach existing projects
  (a template only applies when a project is created).

Precedence (lowest → highest), as in Fabric's project factory:

| Layer | Where | Demo value |
|---|---|---|
| `data_merges` (additive) | `environments/demo/main.tf` | `tags = standard_tags`, `group_roles = standard_groups` |
| `data_defaults` | `environments/demo/main.tf` | `{ quality_gate = "acme-default" }` |
| `_team.yml` | `projects/<team>/` | e.g. `quality_gate: acme-strict`, team group |
| project file | `projects/<team>/<KEY>.yaml` | |
| `data_overrides` | `environments/demo/main.tf` | `{ visibility = "private" }` |

Rules: scalars → the last layer that sets them wins. Maps (`group_roles`, `user_roles`,
`quality_profiles`, `settings`) → merged key by key in the same order. Tags → all layers
concatenated, lower-cased, de-duplicated, sorted. `data_merges.group_roles` is the base
of the map, so a project may change the level of a standard group, and can drop one only
explicitly via `exclude_standard_groups`. Errors stop the plan: duplicate project keys,
unknown gate/profile slugs, unknown permission sets, bad key format.

### Worked example: `PAY:billing`

Inputs (`projects/team_payments/_team.yml` + `PAY_billing.yaml`, comments shortened):

```yaml
# _team.yml
quality_gate: acme-strict
tags: [team-payments]
group_roles:
  ACME.Team Payments: developer
```

```yaml
# PAY_billing.yaml - uses every optional field
key: PAY:billing
name: Billing Service
visibility: public
quality_gate: acme-default
quality_profiles: { java: acme-java, js: acme-javascript }
tags: [PCI, billing, team-payments]
group_roles: { ACME.Team Search: reader }
user_roles: { ci-billing: scanner }
exclude_standard_groups: [ACME.SonarQube Developer]
settings:
  sonar.cpd.cross_project: "true"
  sonar.dbcleaner.daysBeforeDeletingClosedIssues: "90"
links: { Runbook: https://wiki.acme.example/pay-billing/runbook, Dashboard: https://grafana.acme.example/d/pay-billing }
main_branch: main
new_code_period: { type: NUMBER_OF_DAYS, value: "14" }   # instance default: 30 days
binding: { alm: acme-gitlab, repository: "4711" }        # skipped on Community Build
```

Result (`mise run show -- PAY:billing`, abbreviated):

| Field | Resolved | Why |
|---|---|---|
| `visibility` | `private` | `data_overrides` beats `public` in the file |
| `quality_gate` | `acme-default` → "ACME Default" | project file beats `_team.yml` (`acme-strict`) |
| `tags` | `billing, managed-by-opentofu, pci, team-payments` | merged, lower-cased (`PCI`), de-duplicated |
| `group_roles` | Admin=admin, Service=admin, Team Payments=developer, Team Search=reader | standard groups + team + project, **minus** `ACME.SonarQube Developer` (excluded) |
| `user_roles` | `ci-billing` = scanner → `[codeviewer, scan, user]` | |
| `quality_profiles` | java = "ACME Java", js = "ACME JavaScript" | |
| `binding` | `acme-gitlab` → `sonarqube_gitlab_binding` | type comes from `config/alm/acme-gitlab.yaml`; only with `edition` ≠ community |

## Day-to-day changes

**Add a project.** Create `projects/<team>/<KEY_with_underscore>.yaml` with at least `key`
and `name` (or use the [issue form](#issue--pr--apply)). Your editor autocompletes fields
and values. `mise run check`, open a PR; CODEOWNERS asks the team to review.

**Change a project.** Edit its file; `mise run show -- <KEY>` shows the effective result.
Note: `name` is force-new in the provider (SonarQube cannot rename via API) - changing it
would recreate the project, which `prevent_destroy` blocks. Let the scanner set
`sonar.projectName` instead.

**Move a project to another team.** `git mv` the file to the other team folder. The
`for_each` key is the project key, not the path, so the state address stays the same;
only the inherited team defaults change (visible in the plan).

**Delete a project.** `sonarqube_project` has `prevent_destroy`, so removing a file makes
the plan fail with *Resource instance cannot be destroyed* - deliberately. To delete:

```bash
tofu -chdir=environments/demo state rm 'module.project_factory.module.project["OLD:archive"]'
git rm projects/area_cleanup/OLD_archive.yaml
# then delete the project in SonarQube (UI or api/projects/delete) - or keep it, unmanaged
```

(Order matters: forget first, delete second; the provider's gate-association refresh
errors if the project vanished while it is still in state. A `removed` block cannot be
used here because OpenTofu does not allow instance keys in `removed.from`.)

**Add a quality gate / profile.** Add `config/quality_gates/<slug>.yaml` or
`config/quality_profiles/<lang>/<slug>.yaml`, run `mise run schemas` (new slug appears in
schemas and the issue form), commit both. A profile inherits all rules from its parent
("Sonar way"); only the **differences** go into the profile file (`rules.activate` with
optional severity/params, `rules.deactivate`), so a profile file stays short. Custom rules
(instances of template rules such as `java:S124`) live in `config/rules/<key>.yaml` and are
activated like any other rule. `editors` on a gate or profile lets groups/users edit it
without being admins. See [Provider coverage](#provider-coverage) for everything else.

## Escape hatch: `custom_*.tf`

Not everything belongs in the factory. Put one-offs into `environments/demo/custom_*.tf`,
referencing the factory output so OpenTofu tracks the dependency:

```hcl
# environments/demo/custom_pay_checkout.tf
resource "sonarqube_webhook" "pay_checkout_deploy" {
  name    = "deploy-gate"
  url     = "https://ci.acme.example/hooks/sonarqube"
  project = module.project_factory.projects["PAY:checkout"]
}
```

If several projects need the same thing, it is time to add a field to the factory.

## Editor setup

Every data file starts with a modeline, e.g.
`# yaml-language-server: $schema=../../schemas/project.schema.json`, and the schemas are
also mapped per folder:

- **IntelliJ IDEA / PyCharm:** works out of the box via `.idea/jsonSchemas.xml`
  (Settings → Languages & Frameworks → Schemas and DTDs → JSON Schema Mappings).
- **VS Code:** install the *YAML* extension (`redhat.vscode-yaml`); `.vscode/settings.json`
  maps `yaml.schemas`.

You get completion for fields, permission sets, gate slugs, profile slugs per language and
standard groups (for `exclude_standard_groups`), and red squiggles for typos.

The schemas are generated from the data - `mise run schemas` after adding a gate, profile,
team folder or permission set. Draft-07 is used for the best editor support.

## Checks: pre-commit, tests, CI

```bash
pre-commit install     # once, to run the hooks on every commit
mise run check         # all hooks, all files
mise run test          # tofu test, mocked provider
```

Hooks (`.pre-commit-config.yaml`): `check-jsonschema` per data folder,
`gen_schema.py --check` (schemas and issue form up to date), `tofu fmt -check -recursive`,
`tofu validate` for every root (`init -backend=false`).

Tests (`tests/*.tftest.hcl`, `mock_provider "sonarqube"`): standard groups on every
project, `exclude_standard_groups`, team defaults merged, `data_overrides` wins, tags
normalised, duplicate keys fail, unknown permission set fails, invalid key fails.
`tofu test` runs inside a module directory, so `mise run test` runs each file against its
module (`tofu -chdir=modules/<m> test -test-directory=../../tests`).

CI (`.github/workflows/validate.yml`) installs the tools with `mise` and runs `check` and
`test`. No SonarQube in CI.

## Issue → PR → apply

1. Someone opens the **SonarQube project request** issue form
   (`.github/ISSUE_TEMPLATE/sonarqube-project.yml`). Its dropdowns (teams, gates,
   profiles) are generated by `gen_schema.py`, so they only offer valid values.
2. A maintainer reviews and adds the label **`approved-request`** (only maintainers can
   label, so the label is the approval).
3. `.github/workflows/issue-to-pr.yml` parses the form, passes the JSON to
   `tools/issue_to_project.py` **via `env:`** (never interpolated into `run:`), which
   validates it against the schema and writes/updates `projects/<team>/<KEY>.yaml`. Issue
   content is data only; nothing from it is executed.
4. The workflow re-runs the checks and opens a PR (`peter-evans/create-pull-request`,
   actions pinned by SHA). CODEOWNERS routes it to the team + platform.
5. After merge, the normal pipeline plans and applies (not part of this demo).

Try the script locally:

```bash
ISSUE_JSON='{"action":"create","team":"team_search","key":"SRCH:api","name":"Search API","tags":"Search, api"}' \
  uv run tools/issue_to_project.py
uv run tools/issue_to_project.py --self-test
```

## Migration demo

Scenario: projects already exist and are managed by an old, naive root (`legacy/`): one
flat `for_each` per type, permission sets copy-pasted, the permission template referenced
by **ID**. We switch to the new layout **without destroying anything**.

Start from an empty SonarQube (the legacy root creates the same projects as the demo):

```bash
mise run clean && mise run sonar:up && mise run sonar:bootstrap

# 1. the old world: 26 resources (groups, template + grants, gate, 3 projects, permissions)
mise run legacy:apply

# 2. simulate "the existing state": copy legacy/terraform.tfstate into environments/demo
mise run legacy:copy-state

# 3. naive plan with the new code: everything would be recreated
mise run demo:plan
#   Plan: 49 to add, 0 to change, 26 to destroy.
uv run tools/analyze_plan.py          # summary + plan_report_*.csv + plan_report.xlsx
#   Why things are destroyed:
#     26  resource block no longer in the code (removed or renamed - missing `moved`?)

# 4. generate the migration blocks
mise run migrate:generate
#   23 moved, 3 imported, 1 legacy resources forgotten, 0 unmatched

# 5. plan again: the target state of the real migration
mise run demo:plan
#   Plan: 3 to import, 23 to add, 20 to change, 0 to destroy, 3 to forget.
mise run demo:apply
mise run demo:plan                    # No changes.
mise run migrate:clean                # delete migration_*.tf
mise run demo:plan                    # still No changes.
```

What `tools/gen_migration.py` does: it matches each legacy instance the plan wants to
delete with an instance it wants to create, by type and **identity** (project key; group
name; principal + scope for permissions; gate/template name; ...). Then:

- same identity, no force-new attribute differs → **`moved`** (`migration_moved.tf`), e.g.
  `sonarqube_project.projects["PAY:checkout"]` → `module.project_factory.module.project["PAY:checkout"].sonarqube_project.this`;
- a force-new attribute differs, so `moved` would plan a *replace* → **`import`** +
  **`removed { lifecycle { destroy = false } }`** for the old address
  (`migration_imports.tf`). In the demo: the legacy template grants used `template_id`,
  the new code uses `template_name` (both force-new in the provider);
- no partner → listed as **unmatched** (exit code 1) - handle by hand.

The 23 creates left are new things (gates, profiles, the two projects legacy did not
manage). The 20 in-place updates are the new conventions landing: tags added, visibility
`public` → `private`, gate associations, permission sets.

`moved`/`import`/`removed` blocks must live in the **root module directory**; OpenTofu does
not read sub-folders, which is why the files are generated into `environments/demo/`.

### Mapping to a real migration

| Demo | Real migration |
|---|---|
| `legacy/` root | the old solution (old repo / old module structure, maybe a custom provider) |
| `legacy:copy-state` | nothing to copy: point the new root at the **real remote state** (or `tofu state pull` it into the new backend) |
| local SonarQube | rehearse against the **test instance cloned from prod** first, with a copy of the prod state; apply to prod only once the test plan shows **0 to destroy** |
| `analyze_plan.py` CSV/XLSX | attach to the change request; reviewers check every delete/replace reason |
| same provider in both | if the old code used a custom/forked provider, run `tofu state replace-provider <old> registry.opentofu.org/jdamata/sonarqube` first, then plan |
| `import` + `removed` | the same pattern for anything that cannot be moved (other resource type, force-new change); `removed { destroy = false }` also for objects you stop managing |
| unmatched list | resources nobody owns any more: decide per item (adopt via file, `removed`, or delete deliberately) |
| `migrate:clean` | delete the migration files in a follow-up PR once prod is applied |

## Test environment overlay

In the real setup the **test SonarQube's database is cloned from prod every night**, so
everything the prod root manages is already on test. Running the full root against test
would fight the restore. Instead `environments/test-overlay/` is a tiny separate root with
its own state that holds **only the differences** (here: `sonar.core.serverBaseURL` and an
admin group for testers) and is re-applied after each restore. It is illustrative and not
part of the demo flow (only validated).

## Cleaning up

`prevent_destroy` is set on every `sonarqube_project` and on the default permission
template, and Terraform/OpenTofu do not allow `prevent_destroy` to come from a variable, so
`tofu destroy` is blocked by design. For this throwaway demo `mise run clean` therefore
wipes the SonarQube volumes (`docker compose down -v`) and deletes all local state and
generated files. `.env` is kept; the next `sonar:bootstrap` reuses the stored admin password
for the fresh instance.

To really `tofu destroy` a root (never needed for the demo): temporarily set
`prevent_destroy = false` in `modules/project/main.tf` and `modules/platform/main.tf`,
destroy, and revert.

## Limitations of the demo

- **SonarQube Community Build**: no branches, portfolios, applications or repository
  bindings; permission `architectureadmin` etc. not available. Their data is modelled and
  tested (mocks) and skipped with a warning (`edition` in `demo.tfvars`).
- **Demo-created identities**: `modules/platform` creates the groups (standard + team), the
  users in `demo_users` (with group memberships, an external identity and a token), and puts
  `admin` into `ACME.SonarQube Service` (`demo.tfvars`). User token values end up in the
  (sensitive) state. Real
  setups get groups from AD/SCIM and users from SSO; delete those resources there.
  Why the service group matters: global admin does **not** grant project permissions on
  private projects; the account OpenTofu runs as needs them via the template.
- **GitHub login is enabled with dummy credentials** (`config/instance.yaml`) so that the
  demo user can carry a GitHub external identity; the "Log in with GitHub" button does not work.
- **Settings**: only single-value `sonar.*` settings (string → `value`). Multi-value
  settings such as `sonar.exclusions` need `values` - extend the model if needed.
- **Local state**, no locking. A remote backend goes into `environments/*/versions.tf`.
- **Issue → PR** is illustrative; it has not run against a real GitHub repository.

## Relation to Cloud Foundation Fabric's project factory

| Fabric project factory | Here |
|---|---|
| one YAML per GCP project in a folder tree | one YAML per SonarQube project in `projects/<team>/` |
| `data_defaults` / `data_overrides` / `data_merges` | same names, same precedence (`modules/project-factory/variables.tf`) |
| folder-level defaults | `_team.yml` |
| factory module → `project` module with `for_each` | `modules/project-factory` → `modules/project` |
| shared context (org policies, IAM principals) | `config/conventions.yaml`, `config/quality_*` via `modules/platform` |
| JSON schemas for the YAML | `schemas/` generated by `tools/gen_schema.py` |
| extra resources outside the factory | `custom_*.tf` |

## Provider notes

Checked against `jdamata/sonarqube` **v0.16.30** docs and source (`~> 0.16.30`). Differences
from what one might expect:

- `sonarqube_setting` is **global only** (no project/component argument). Project settings
  use the inline `setting {}` block of `sonarqube_project`.
- `sonarqube_project.name` is force-new (SonarQube cannot rename projects).
- `retrieve_badge_token = false` on projects keeps the badge token (a credential) out of
  state and avoids needing project Browse permission.
- `sonarqube_permissions` import ID is `principal(:scope)` with `p_<project key>`,
  `t_<template id>` or `tn_<template name>`; the importer splits on `:`, so **project
  permissions for keys containing `:` (like `PAY:checkout`) cannot be imported** - they
  have to be moved. `gen_migration.py` reports such cases as unmatched.
- Quality gate association import ID `<gate name>/<project key>`; profile association
  `<profile name>/<project key>/<language>`; gate, group: name; template, profile,
  webhook: server-side ID.
- Gate condition `op` is `LT`/`GT` only; rating metrics need `GT`.
- `sonarqube_plugin` cannot work alone: SonarQube lists a plugin as installed only after a
  restart, so the create returns "inconsistent result". Hence: bootstrap installs and
  restarts, the root `import`s (`for_each` over `config/instance.yaml` plugins).
- `sonarqube_rule`: the provider reads a custom rule's severity from its profile activation.
  A different activation severity drifts forever - a precondition forbids it.
- `sonarqube_user_external_identity` only accepts providers that are enabled (LDAP or an
  enabled `sonar.auth.*`). Changing a user's identity provider revokes the user's tokens,
  so tokens are created after identities.
- `sonarqube_permission_template.default` is never read back; the default template is set
  with `sonarqube_permission_template_default` instead.
- `sonarqube_new_code_periods` with `project`: SonarQube 26.x stores it on the main branch
  (`api/new_code_periods/list`); `show` without a branch reports the inherited value.
- Binding `monorepo` is a bool for Azure but a string for the others; the module converts.
- If a project create fails half-way (e.g. on settings), the project exists in SonarQube
  but not in state; delete it (or import it) before re-applying.
