# Bootstrap reference

The bootstrap's steps, settings, reports and rules, and its limits.

## Steps and scripts

The code is the package `bootstrap/src/sonar_iac_bootstrap`, run as `sonar-iac-bootstrap` from the repository root
(`uv run sonar-iac-bootstrap --help` lists the steps and their parts). A step (`fetch`, `transform`, `generate`,
`all`) runs its parts in order; a part is one module whose paths are the repository's layout (`.bootstrap/<env>/`; only `bootstrap_settings` is a key of
`sonar-iac.toml`; its own flags override them: `uv run sonar-iac-bootstrap <part> --help`) and its tests in `tests/<group>/test_<name>.py`. Parts talk to
each other only through files.

| Group | Rule |
|---|---|
| `fetch/` | Only grabs raw data from an API and writes it unchanged. No interpretation. |
| `transform/` | Raw data to derived data (`.bootstrap/<source>/derived/`), offline. |
| `generate/` | Raw and derived data to files of this repository, offline. |
| `lib/` | Shared code, no command. |

| Part or file | Reads | Writes |
|---|---|---|
| `fetch-sonarqube` | SonarQube Web API (GET only) | `.bootstrap/prod/raw/sonarqube/*.json` (`quality_profiles.json` holds each managed profile's and parent's `active_rules`) |
| `fetch-github` | `gh api --method GET --paginate orgs/<org>/properties/values` and `orgs/<org>/repos`. A repository list the token can't read only warns. | `.bootstrap/<source>/raw/github/<org>.json`, `.bootstrap/<source>/raw/github_repos/<org>.json` |
| `transform-properties` | `.bootstrap/<source>/raw/github/` | `.bootstrap/<source>/derived/github_properties.json` (`<org>:<repo>` to `sof_code`, `service_id`) |
| `transform-match` | Raw SonarQube projects, GitHub properties | `.bootstrap/<source>/derived/project_properties.json`, `.bootstrap/<source>/reports/match.md` |
| `generate-config` | The source's raw SonarQube data, project properties, settings | `data/`, `environments/<source>/terraform.auto.tfvars.json` (`sonar_host` from `SONAR_HOST`, `sonar.core.serverBaseURL`, `sonar.lf.logoUrl`; other keys there are kept), `environments/base.tfvars.json` (the other platform data, one variable each: `permission_template_name`, `permission_sets`, `standard_groups`, `standard_tags`, `project_key_pattern`, `settings`, `multi_settings`, `field_settings`, `secured_setting_keys`, `new_code_period`, `alm`), `environments/prod/main.tf` and `outputs.tf`, and the files `sonar-iac folders` generates (each folder's `variables.tf`, `outputs.tf`, `terraform.tf`, `environments/prod/teams.tf`), `.bootstrap/<source>/derived/model.json` (what the data files were written from), `.bootstrap/<source>/reports/config.md`. With a source other than `prod` (`source_environment: test`): `data/` without projects (as `ONBOARD=none`: a view only once its projects are all in `data/projects`), then the source's projects into its own team folders, as `--into`; never `data/projects` |
| `generate-config --into <env>` | The environment's raw SonarQube data, the source's project properties, settings, the gates, profiles and projects of `data/` | `environments/<env>/projects/<team>/` (the projects `data/projects` does not define; a project whose team is in `data/projects`, or that names a gate or profile `data/` lacks, is reported, not written) and their generated files, `.bootstrap/<env>/derived/model.json` and `written.json`, `.bootstrap/<env>/reports/config.md` |
| `generate-imports` | `.bootstrap/<source>/derived/model.json`, the platform data and raw SonarQube data. For the source, what its runs wrote; for another environment, every object of that model whose file is in `data/`, and its own `.bootstrap/<env>/derived/model.json` (from `--into`). No plan. | `environments/<env>/imports.tf`, `.bootstrap/<env>/reports/imports.csv`; for `prod` when it is not the source, its own `sonar_host`, `sonar.core.serverBaseURL` and `sonar.lf.logoUrl` from its fetch into `environments/prod/terraform.auto.tfvars.json` (other keys kept) |
| `generate-unmanaged` | The environment's raw SonarQube data, `data/projects`, `environments/<env>/projects` | `environments/<env>/unmanaged.auto.tfvars.json`: the catch-all map, each fetched project no data file defines, with its `name` and `visibility`; keys sorted |
| `generate-cleanup` | The source's raw SonarQube data (including `measures.json`), project properties, GitHub repository lists, settings | `.bootstrap/<source>/reports/projects.csv`, `quality_gates.csv`, `quality_profiles.csv` |
| `moved` | Your `environments/prod/plan.json`, `generate/moved_rules.toml` | `moved` blocks in `environments/prod/moved.tf`, plus `moved_imports.tf` |
| `lib/sonar.py` | — | Read-only SonarQube API client, progress output |
| `generate/resources.py` | — | The registry of resource kinds: for each, where its instances are, whether one exists in the raw data, its import ID, and whether it can safely be created instead |
| `generate/config/` | — | The generator's parts, one module each: `placement` (the folder of a project), `onboarding` (what a run writes), `shared` (what `data/` defines, for `--into`), `projects` and `platform` (the mappers), `teams` (shared values), `permissions` (set names), `model` (the result and the report), `run` (composes them), `hcl` (renders), `write` (writes) |
| `lib/snapshot.py` | — | The raw SonarQube data and its lookups |
| `cli.py` | — | The steps `fetch`, `transform`, `generate` (including the issue form, imports and the catch-all map) and `all`, which prints the `tofu` commands, never runs them. |
| `try.sh` | A raw snapshot folder | A temp directory (`mise run bootstrap:try`) |
| `reset` | What `generate` wrote for an environment | Deletes it ([Start again](../maintainer-guide/bootstrap/onboarding.md#start-again-reset-an-environment)) |
| `tasks.toml` | — | The mise tasks `bootstrap`, `bootstrap:reset`, `bootstrap:try` and `moved:generate`, included by the root `mise.toml` |

`mise run bootstrap -- all` runs `fetch`, `transform` and `generate`, then prints the plan commands.

## Settings

`bootstrap/bootstrap.yaml` (or the file in `SETTINGS`, or `bootstrap_settings` in `sonar-iac.toml`). Every key is
optional; the file shows the defaults. A key without a value (`key:`) keeps its default. A key the tools don't know,
or a value of the wrong type, stops the step with the key and the file named.

| Key | Default | Effect |
|---|---|---|
| `source_environment` | empty: `prod` | The environment whose bootstrap reads GitHub and generates `data/` and the platform data. Another environment's bootstrap only adopts them. `test`: [Bootstrap from test first](../maintainer-guide/bootstrap/onboarding.md#bootstrap-from-test-first). |
| `github.host` | `github.com` | GitHub Enterprise Server: your host name. |
| `github.orgs` | `[]` | Orgs whose repository custom properties are fetched. |
| `github.properties` | `sof_code`, `service_id` | Project field to the name of the custom property that holds it. |
| `github.match.ignore_case` | `true` | Case-insensitive repository name match. |
| `github.match.key_patterns` | `<org>:<repo>`, `FOO:<repo>` / `FOO_<repo>`, `<repo>` | Regexes on the project key, tried in order. Group `repo` is the repository name; optional group `org` must equal the org. |
| `cleanup_after_days` | `180` | Projects without an analysis for this long before the fetch, or never analyzed, go to `data/projects/_cleanup/`. |
| `project_key_pattern` | `^[A-Za-z0-9_.:-]+$` | Written to `project_key_pattern` in `environments/base.tfvars.json`. Existing keys can't change by importing, so the default is SonarQube's own key rule, which every key it created matches (an old instance may have others: then `^\S+$`). |
| `permission_set_names` | `admin`, `developer`, `reader`, `scanner` | Name for a set of permissions. Other combinations get `set-<permissions>` in `permission_sets` of `environments/base.tfvars.json`; rename them there freely. |
| `ignore_groups` | `[Anyone]` | Groups never managed. `Anyone` can't hold permissions on a private project, and on a public one it is implicit. |
| `standard_tags` | `[]` | Tags every project must carry. |
| `factor_team_defaults` | `true` | Values shared by every project of an `s<service_id>` folder go to its `_team.tf` (`local.team`), and each project names them. |
| `min_projects_for_team_defaults` | `2` | Fewest projects a folder needs for a `_team.tf`. |
| `manage_alm` | `false` | `false` writes the GitHub integrations key-only (`managed = false`) to `alm` in `environments/base.tfvars.json`; `true` writes each key with its `url`, `app_id`, `client_id`, to be managed. GitHub bindings are written to project files either way. |
| `add_matched_bindings` | `false` | `true` writes each `suggested_binding` (a project without a binding that the key patterns matched to exactly one repository) as a real binding, so the next plan creates it. An existing binding is never replaced; a conflict gets none. |
| `matched_binding_alm` | empty | Integration key for those bindings. Empty: the only GitHub integration in SonarQube. |
| `follow_standard_permissions` | `false` | `true` gives projects whose standard groups differ the standard permissions on the next apply. See [Project permissions and the standard](../explanation/bootstrap.md#project-permissions-and-the-standard). |
| `skip_settings` | `sonar.core.id`, `sonar.core.startTime` | Global settings never managed: not written to `settings`, `multi_settings`, `field_settings` in `environments/base.tfvars.json`, nor, for a `.secured` key, to `secured_setting_keys` (no `TF_VAR_secured_settings` value needed; SonarQube keeps the stored one). |

Environment variables of the steps (each also a flag: `--settings`, `--into`, `--onboard`, `--force`, `--no-github`):

| Variable | Effect |
|---|---|
| `SETTINGS` | Settings file. Default: `bootstrap_settings` of `sonar-iac.toml`, `bootstrap/bootstrap.yaml`. |
| `INTO` | An environment other than the source: every step works on it, and `generate` writes its projects into its own team folders, `environments/<env>/projects/<team>/`, from its own fetch (`generate-config --into`). Default: unset. |
| `ONBOARD` | What `generate` adds: team folders and project keys, or `none` (the platform, gates and profiles). Default: every project. [Onboard step by step](../maintainer-guide/bootstrap/onboarding.md#onboard-step-by-step). |
| `FORCE=1` | Lets `generate` overwrite existing data files. It never deletes any. |
| `NO_GITHUB=1` | Skips the GitHub fetch and match: no `sof_code` or `service_id`. |

The parts' flags set input and output paths (default: under `bootstrap_dir` of `sonar-iac.toml`, `.bootstrap/`),
the environment (`fetch-sonarqube --env`, `generate-imports --env`, `moved --env`; default `main_environment`; the steps take it as an argument), the
move rules (`moved --rules`) and `--workers` (parallel SonarQube requests, default 8).

## Project folders

`generate` places every SonarQube project it writes in exactly one folder, first rule wins (a project already on disk keeps its folder):

| Folder | When |
|---|---|
| `data/projects/_cleanup/` | Never analyzed, or the last analysis is more than `cleanup_after_days` before the fetch. |
| `data/projects/_conflict/` | The GitHub match is ambiguous. The project is generated with the values it has. Fix the key, the repository or the pattern, then run `transform` and `generate` again. |
| `data/projects/_unowned/` | No GitHub repository for the key, or the repository has no `service_id`. |
| `data/projects/s<service_id>/` | Otherwise. Values shared by all its projects go to its `_team.tf`. |

`_cleanup/`, `_conflict/` and `_unowned/` get no shared values. To move a project out of one, use a `move` row in
`mise run project:cleanup` or the issue form's `move`: the address includes the team folder, so the move needs a
root `moved` block, which they write.

What `generate` writes for gates and profiles:

- `data/quality_gates/<slug>.tf`: every gate except built-in ones such as "Sonar way". Name, default flag,
  conditions.
- `data/quality_profiles/<language>_<slug>.tf`: every profile except built-in ones. Name, language,
  parent (a managed parent as `module.<x>.name`), default flag, editors, the rules that differ from the parent
  (`activate`, `deactivate`).

## Import classes

`generate-imports` computes every resource address from the model `generate-config` wrote the data files from
(`.bootstrap/prod/derived/model.json`), with the same module names (`module.team_<folder>.module.<key>…`) and the modules'
`for_each` keys, and looks each object up in the raw data. Run it right after `generate-config`, before any hand edit:

| Class | Meaning |
|---|---|
| import | Exists, and the provider can import it: an `import` block. |
| idempotent | Exists, can't be imported, but creating it only reapplies the same state. Examples: permissions on keys with `:`, global and secured settings (both fail to import on SonarQube 26.11), every profile rule activation and deactivation (no importer). |
| new | Not in SonarQube: a normal create, as for every project added later. |
| conflict | Exists, can't be imported, and a create would fail. `generate` exits 1. Today only the GitHub integration with `manage_alm: true`. |

It covers only the objects `generate` wrote in its last run (`.bootstrap/prod/derived/written.json`), and the platform
only if that run wrote it.

With `--only-creates PLAN_JSON`, the script keeps only what that plan creates, and lists planned creates it
doesn't know as "not covered".

Every resource kind is one entry of `KINDS` in `generate/resources.py`: its type and name in its module, the
instances an object has (the `for_each` keys), the lookup in the raw data and the import ID. To manage a new
resource, add it to its module and add its `Kind` next to the kinds of the same scope; the order of `KINDS` is the
order of `imports.tf`.

## Expected first-plan updates

Updates are expected only where the importer doesn't read a value back. They happen once:

| Update | Why |
|---|---|
| `sonarqube_project` `tags` | Tags derived from `sof_code` and `service_id` are added. The stack also sorts tags, so a project whose tags SonarQube returns in another order is rewritten once. |
| `sonarqube_project` `setting` | The importer doesn't read project settings back. |
| `sonarqube_permission_template` `description` | The module sets "Managed by OpenTofu (modules/platform)". An intended change. |
| `sonarqube_secured_setting` | Written from `TF_VAR_secured_settings`. The API never returns the value. |
| `sonarqube_alm_github` | With `manage_alm: true`, after a move, when `webhook_secret` in `TF_VAR_alm_secrets` differs from the old state: written to SonarQube. Other secrets are force-new: a difference is unmatched. |

On the testbed's first plan (2222 projects), these were the only updates: 1834 tags, 1178 `setting`, 1
description. Measured on 1000 projects: `4006 create, 26 update, 2263 import`, where the creates were exactly
the idempotent set.

## Move rules

`bootstrap/src/sonar_iac_bootstrap/generate/moved_rules.toml` has one table per resource type. `moved:generate` pairs a planned delete
with a planned create of the same type and provider whose identity matches, never by address. Types without a table are
never paired. To use your own file, pass `--config`.

```toml
[types.sonarqube_project]
identity  = ["project"]
force_new = ["name"]
import_id = ["{project}?retrieve_badge_token=false"]
```

| Field | Meaning |
|---|---|
| `identity` | Attribute expressions old and new must agree on. `"a\|b\|c"` is the first non-empty one; its name counts too, so `project_key=X` never equals `template_name=X`. |
| `force_new` | Attributes the provider replaces the object on. If one differs, a `moved` would still plan a replace, so the tool writes `import` plus `removed` instead. |
| `import_id` | Import ID templates; the first whose placeholders are all non-empty wins. `{a\|b}` is the first non-empty attribute of the new values; `{old.a}` is from the old. Without it, a force-new difference is unmatched. |
| `import_id_reject` | Regex; an import ID that matches is unusable (unmatched). |
| `resolve.<attr>` | `{ type, match, use, as }`: before matching, replace `<attr>` by attribute `use` of the `type` instance in the prior state whose `match` equals it, stored as `as`. For example, a template ID to the template name. |

The default rules are for `jdamata/sonarqube` 0.16.30; their `force_new` lists and import ID formats come from the
provider source. Copy the file for another provider. Where a rule is not what it seems:

- `sonarqube_permissions` rejects an import ID with two `:`: the importer splits on `:`, so a key such as
  `PAY:checkout` can't be expressed.
- `sonarqube_permission_template`, `sonarqube_qualityprofile` and `sonarqube_webhook` import by `{old.id}`, the
  server-side ID, which a move doesn't change. A profile rule's `key` is its profile's server-side key, for the
  same reason.
- `sonarqube_setting` and `sonarqube_secured_setting` have no `import_id`: their import fails on SonarQube 26.11.
  A setting has no force-new attribute, so a move is enough.
- An empty `project` and `branch` (`sonarqube_new_code_periods`) or `component` (`sonarqube_secured_setting`) is
  the instance-wide setting.
- The profile rule activations, deactivations and editor grants have no importer, and `sonarqube_alm_github` is
  not importable: a force-new difference is unmatched.

## Forget rules

A `[[forget]]` rule writes `removed { lifecycle { destroy = false } }` for a delete that didn't pair. The
object stays in SonarQube, unmanaged. Rules apply only to deletes without a partner, so a resource that pairs
is always moved.

```toml
[[forget]]
provider = 'artifactory\.acme\.example/acme/sonar'   # the old provider

[[forget]]
type  = "sonarqube_webhook"
where = { name = "legacy-.*" }                         # only some of them
```

| Field | Matches |
|---|---|
| `type` | Regex on the resource type. |
| `provider` | Regex on `provider_name` in the plan JSON, the full address such as `registry.opentofu.org/jdamata/sonarqube`. |
| `where` | Regexes on the old attribute values. |

A rule needs `type`, `provider` or both. Every regex must match the whole value. To write `provider`:

1. Copy the name from the plan:

   ```bash
   jq -r '.resource_changes[] | select(.change.actions==["delete"]) | .provider_name' environments/prod/plan.json | sort | uniq -c
   ```

   It is also in `.terraform.lock.hcl` and the output of `tofu providers`.

2. Escape each `.` as `\.`. In a TOML literal string (`'…'`) write `\.`; in a basic string (`"…"`) write
   `\\.`.

3. Check it with `mise run moved:generate -- --dry-run`. The forgotten count should be that provider's deletes,
   minus any that paired. If it is 0, the regex doesn't match.

The default rules forget the built-in "Sonar way" gate and profiles and assignments to them, because the
generated data doesn't manage built-ins.

## Reports

Every tool writes its report to `.bootstrap/prod/reports/`, and a copy of each run to
`.bootstrap/prod/reports/history/<UTC time>/`. The folder is git-ignored, because values may be sensitive.

| File | From | Contents |
|---|---|---|
| `match.md` | `transform-match` | GitHub to SonarQube: by binding, by key pattern, conflicts, unmatched, suggested bindings. |
| `config.md` | `generate-config` | Where each project went and why, what is left as is or not managed, permissions that differ, what to check before the apply, secrets to provide. |
| `needs_rename.csv` | `generate-config` | Gates and profiles with `/` in the name, whose associations are left out. |
| `projects.csv` | `generate-cleanup` | One row per project, to decide what to delete or move: folder and reason, last analysis, branches, gate, profiles, tags, views, `sof_code`, `service_id`, repository, conflict, binding, lines of code, issues, repository archived or last push, and `action` / `team` filled in with a suggestion (`keep`, `delete`, `move` + `team`, `decide`). Review it, then run `mise run project:cleanup -- .bootstrap/prod/reports/projects.csv`, which refuses `decide` rows. |
| `quality_gates.csv` | `generate-cleanup` | Default, built-in, projects, conditions, CaYC status, `same_as`, `suggested_action` (`keep`, `delete`, `merge` + `merge_into`). |
| `quality_profiles.csv` | `generate-cleanup` | Language, parent, default, built-in, projects, active and deprecated rules, rules updated, `suggested_action` (`delete` only if unused and no profile inherits from it). |
| `imports.csv` | `generate-imports` | Every resource of the first apply: `import` with ID, `idempotent`, `new`, `conflict`, and planned creates not covered. |
| `moved.md` | `moved` | Moved, imported instead of moved, forgotten (with rule and provider), unmatched (with reason). |

The plan JSON itself is never copied: it contains attribute values, including sensitive ones.

## Limits

- **Built-in project links.** `generate` leaves links of built-in types (`homepage`, `ci`, `issue`, `scm`,
  `scm_dev`) out, because SonarQube can't delete them. A taken-over state that manages such links plans their
  delete; `moved:generate` can't forget them, because `removed {}` takes the whole `sonarqube_project_links.this`.
  Remove the planned link deletes from the state instead (the links stay in SonarQube), in a change of their own:

  ```bash
  jq -r '.resource_changes[] | select(.type=="sonarqube_project_links" and .change.actions==["delete"]) | .address' \
    environments/<env>/plan.json | xargs -d '\n' tofu -chdir=environments/<env> state rm
  ```

- **Staged onboarding.** `generate` counts the platform as onboarded once `data/` holds an object file. A
  new project whose file name another project's file on disk has (keys such as `a:b` and `a_b`) stops the run:
  use `FORCE=1`.
