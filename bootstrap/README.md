# bootstrap/

One-time tools that build this repository's data files from an existing SonarQube (+ GitHub)
and adopt the existing objects into OpenTofu (imports, moves). Nothing day to day depends on
them: `tools/` never imports `bootstrap/` (ruff enforces it), so when the bootstrap is done the
whole folder can go - see [Decommission](#decommission).

Each script is run as a module from the repository root (`uv run python -m bootstrap.<group>.<name> --help`),
has a `CONFIG` block with its defaults (CLI flags override them) and a `test_<name>.py` beside it.
They talk to each other only through files, so every step can be run, inspected and re-run on its own.

**Strictly read-only.** SonarQube and GitHub are only read. The SonarQube client
(`lib/sonar.py`) uses `ReadOnlySession`, which refuses every HTTP method but GET / HEAD
(`lib/test_sonar.py` checks it); GitHub is read with `gh api --method GET` and no request body
(`fetch/test_github.py` checks the command). No script runs `tofu`; `generate/moved.py` only
reads a plan JSON you produced. The only writes are local files: `.bootstrap/` (incl. every
report, see "Audit trail"), `platform/`, `config/`, `projects/`, `environments/main/terraform.auto.tfvars.json`,
`imports.tf`, `moved.tf` and `moved_imports.tf` (and, through `tools.schemas`, `schemas/` and the issue form).

| Group | Rule |
|---|---|
| `fetch/` | **only grab raw data** from an API and write it unchanged - no interpretation |
| `transform/` | raw data → derived data (`.bootstrap/derived/`), offline |
| `generate/` | raw / derived data → files of this repository, offline |
| `lib/` | shared code, no scripts |

| Script | Reads | Writes |
|---|---|---|
| `fetch/sonarqube.py` | SonarQube Web API (read-only) | `.bootstrap/raw/sonarqube/*.json` |
| `fetch/github.py` | `gh api --method GET --paginate orgs/<org>/properties/values` and `orgs/<org>/repos` (read-only; a repo list the token cannot read only warns) | `.bootstrap/raw/github/<org>.json`, `.bootstrap/raw/github_repos/<org>.json` |
| `transform/github_properties.py` | `.bootstrap/raw/github/` | `.bootstrap/derived/github_properties.json` (`<org>:<repo>` → `sof_code`, `service_id`) |
| `transform/match_projects.py` | raw SonarQube projects + GitHub properties | `.bootstrap/derived/project_properties.json`, `.bootstrap/reports/match.md` |
| `generate/config/` (`context`, `platform`, `projects`, `run`, `write`) | raw SonarQube + project properties + `bootstrap.yaml` | `platform/`, `config/`, `projects/`, `environments/main/terraform.auto.tfvars.json`, `.bootstrap/reports/config.md` |
| `generate/imports.py` | the data files (`platform/`, `config/`, `projects/`) + raw SonarQube - **no plan** | `environments/main/imports.tf` |
| `generate/cleanup.py` | raw SonarQube (incl. `measures.json`) + project properties + GitHub repo lists + `bootstrap.yaml` | `.bootstrap/reports/projects.csv`, `quality_gates.csv`, `quality_profiles.csv` (cleanup tables, see "Audit trail") |
| `generate/moved.py` | **your** `environments/main/plan.json` + `generate/moved_rules.toml` | `moved` blocks in `environments/main/moved.tf` (+ `moved_imports.tf`) |
| `lib/sonar.py` | - | read-only SonarQube API client, progress output |
| `lib/sonar_ids.py` | - | provider import ID formats, what can safely be created instead |
| `bootstrap.sh` | wrapper: `fetch`, `transform`, `generate` (incl. schemas and imports), `all` (= all three); prints the tofu commands, never runs them | - |
| `bootstrap.yaml` | settings for all of the above | - |
| `try.sh` | offline dry run of all steps on a snapshot folder, in a temp dir (`mise run bootstrap:try`) | a temp dir |
| `tasks.toml` | the mise tasks `bootstrap`, `bootstrap:try` and `moved:generate` (included by the root `mise.toml`) | - |

```bash
mise run bootstrap -- all       # = bootstrap/bootstrap.sh all
mise run bootstrap:try -- <snapshot dir> [settings.yaml]   # offline dry run in a temp dir
```

`bootstrap:try` (`try.sh`) runs transform → generate → schemas → imports on a raw snapshot folder
(`sonarqube/` + optional `github/`, as `fetch` writes them) in a temp dir, and fails if any project
of the snapshot does not get exactly one file. Use it to try settings, or at scale on a large
fake snapshot. After a refactor, compare two runs' `OUT=` folders with `diff -r`.

## Against the testbed

[`../sonarqube-iac-testbed`](../sonarqube-iac-testbed) runs a throwaway SonarQube with messy fake data
(`localhost:9110`, login `admin` / `admin`) and writes fake GitHub custom properties to `seed/out/github/<org>.json`
(the body of `GET /orgs/{org}/properties/values`, property names `sof_code` / `service_id`). It does not know this
repo; this branch only uses its instance, its credentials and those files.

Do not reset or reseed the instance while someone else uses it. Steps, from this repository on `experiment`:

1. **A throwaway worktree**, so 2000+ generated project files, `imports.tf` and the state never reach a commit.
   `--detach` because `experiment` is already checked out here:

   ```bash
   git worktree add --detach ../iac-live experiment && cd ../iac-live
   ```

2. **Connect**: `bootstrap/testbed.sh` (needs `curl`, `jq`; re-runnable, ~2 min). Against the instance it creates a
   token and gives `admin` Browse on every private project, which [fetch](#bootstrapping-step-by-step) needs and the
   testbed does not grant, through a group `iac-bootstrap`. Locally it writes `.mise.local.toml` (git-ignored, so
   the worktree has none; from the example if missing, other values kept), with `SETTINGS` pointing at
   `.bootstrap/settings.yaml`, which ignores that group so it never reaches the data. It also copies the fake
   GitHub files to `.bootstrap/raw/github/`. Keep the example's fake `TF_VAR_secured_settings`: the testbed's
   one secured setting is that key.
3. **Bootstrap** as in the standard case, except that GitHub is not fetched (the files are in place).
   `unreadable.json` must be `[]`:

   ```bash
   NO_GITHUB=1 mise run bootstrap -- fetch
   mise run bootstrap -- transform
   FORCE=1 mise run bootstrap -- generate          # prints the expected first plan: N import, M idempotent
   ```

   Unscanned, every project lands in `projects/_cleanup/` (never analyzed).

4. **Plan, then apply** by hand ([step 4 below](#bootstrapping-step-by-step)), and compare with what `generate`
   printed: `mise run plan:csv`. The plan takes ~7 min; it must show 0 to destroy and only the updates listed there.
5. **Day 2**, once per seed: `(cd ../sonarqube-iac-testbed && mise run seed -- --drift)`, then plan again.

Done: `cd - && git worktree remove --force ../iac-live` (the state goes with it).

## Bootstrapping, step by step

Run everything through mise (`mise run bootstrap -- <step>`): it loads
the variables from `.mise.local.toml` - see the table in the [README](../README.md#what-to-set-in-miselocaltoml).
Scripts never read a dotenv file; run directly, they need the variables exported.

1. **`fetch`** - `SONAR_HOST` / `SONAR_TOKEN` from the environment (admin token with Browse on every
   project; unreadable projects are listed in `unreadable.json` and stop `generate`, because
   every project must be imported). Also records each project's last analysis date and the
   fetch time. GitHub is read with `gh api` (your `gh auth login`, or `GH_TOKEN`); orgs and
   host from `bootstrap/bootstrap.yaml`.
2. **`transform`** - which GitHub custom property holds `sof_code` / `service_id` is set in
   `bootstrap/bootstrap.yaml` (`github.properties`). Which project belongs to which repository:
   **its GitHub binding** in SonarQube if it has one (strongest; several projects bound to
   one repository = monorepo, fine); otherwise `github.match.key_patterns`: regexes on the
   SonarQube key, tried in order, whose `repo` group is compared with the repository name
   (case-insensitive unless `ignore_case: false`; an optional `org` group must equal the org).
   Defaults: `<org>:<repo>`, `FOO:<repo>` / `FOO_<repo>`, `<repo>`. A clean key-pattern match
   of an unbound project carries a `suggested_binding`; with `add_matched_bindings: true`
   (off by default, needs `manage_alm: true`) `generate` writes it as a real binding, which
   the next plan creates (`imports` lists it as new). **Conflicts** - one key matching a repo name in several orgs, or
   several keys (`FOO:pay`, `FOO_pay`) matching one repository - are kept and flagged
   (`conflict` in `project_properties.json`, own sections in `reports/match.md`).
   `NO_GITHUB=1` skips GitHub entirely.
3. **`generate`** - writes **every** SonarQube project, each into exactly one folder (first rule wins):

   | Folder | When |
   |---|---|
   | `projects/_cleanup/` | never analyzed, or the last analysis is more than `cleanup_after_days` (default 180) before the fetch |
   | `projects/_conflict/` | the GitHub match is ambiguous (see above): the project is generated, with the values it has; fix the key, the repository or the pattern and re-run `transform` + `generate` |
   | `projects/_unowned/` | no GitHub repository for the key, or the repository has no `service_id` |
   | `projects/s<service_id>/` | otherwise; values shared by all its projects go to its `_team.yml` |

   `_cleanup/`, `_conflict/` and `_unowned/` get no shared defaults, so a file can be moved out of them
   without changing the project. Refuses to overwrite existing data files unless `FORCE=1`
   (it never deletes; files it did not write this run are listed under "Stale files"). `reports/config.md` lists why each project landed in `_cleanup` /
   `_conflict` / `_unowned`, what stays unmanaged (e.g. project links of built-in types: `homepage`, `ci`, `issue`, `scm`, `scm_dev`, set by the
   scanner; SonarQube cannot delete them), what to check before the apply and which secrets you must provide.
   A state that already manages such links (an earlier bootstrap, an old setup): README *Built-in project links*
   (`moved:generate` cannot forget them: `removed {}` takes the whole `sonarqube_project_links.this`).
   `generate` also writes `environments/main/imports.tf` (`generate/imports.py`) - **no plan
   needed**: it computes every resource address from the data files the same way the modules
   build their `for_each` keys, and looks each object up in the raw SonarQube data:

   | Class | Meaning |
   |---|---|
   | import | exists and the provider can import it → `import` block |
   | idempotent | exists, cannot be imported (e.g. permissions on keys with `:`, global and secured settings - the last two fail to import on SonarQube 26.11), but creating it only re-applies the same state |
   | new | not in SonarQube - a normal create (also every project added later) |
   | conflict | exists, cannot be imported, create would fail → exit 1 (GitHub integration with `manage_alm: true`) |

   It prints what the first plan must show, e.g. `2262 import, 4006 idempotent, 0 new` →
   **2263 to import**, **4006 to add**, **0 to
   destroy**. More adds mean an address did not match.
4. **Plan - by hand.** In `environments/main`: `mise exec -- tofu init`,
   `mise exec -- tofu plan -out=plan.tfplan`, `mise exec -- tofu show -json plan.tfplan > plan.json`.
   Updates are expected only where the importer does not read a value back, and are one-time:

   | Update | Why |
   |---|---|
   | `sonarqube_project` `tags` | tags derived from `sof_code` / `service_id` are added; and the factory sorts tags while `tags` is a list, so a project whose tags SonarQube returns in another order is rewritten once (likely - confirm on a live run) |
   | `sonarqube_project` `setting` | project settings are not read back by the importer |
   | `sonarqube_permission_template` `description` | the module sets "Managed by OpenTofu from platform/conventions.tf" - a real, intended change |
   | `sonarqube_secured_setting` | written from `TF_VAR_secured_settings` (the API never returns the value) |

   On the testbed's first plan (2222 projects) these were all the updates: 1834 tags, 1178 `setting`,
   1 description (and 16 custom-rule updates, gone since SQ-21), and one template permission adding `architectureadmin` (gone: the API never grants it).
5. **Review as a spreadsheet** - `mise run plan:csv` → `.reports/plan.csv`, one row
   per resource: `change` (import, move, create, update, replace, delete - combined like
   `import, update`), address, module, type, key, project, import ID, moved from, the
   **names** of changed attributes (never values - they may be secret), what forces a
   replace. Risky rows (delete, replace, forget) come first. Measured on 1000 projects:
   `4006 create, 26 update, 2263 import` - the creates were exactly the idempotent set.

Re-running any step is safe: `generate` rewrites `imports.tf` and overwrites data files file
by file with `FORCE=1`. After the first apply, delete `environments/main/imports.tf`.

### Moving resources at takeover (`mise run moved:generate`)

When a refactor changes resource addresses (a module restructure, a `for_each` key change),
plan first, then `mise run moved:generate` (`generate/moved.py`, the same tool as in
example-2; a plain project key change does not need it, see `mise run project:rename`): it matches every planned delete to a planned create of the same type by
**identity** - rules per resource type in `bootstrap/generate/moved_rules.toml`, e.g.
`identity = ["project"]` for projects, `["group_name|login_name", "project_key|template_name"]`
for permissions - and writes `moved` blocks into `environments/main/moved.tf`, between its markers (an `import` +
`removed { destroy = false }` into `moved_imports.tf` where a move would still replace).
Deletes without a rule or a single partner are listed and the tool exits 1 - unless a
`[[forget]]` rule matches: those get `removed { lifecycle { destroy = false } }` in `moved.tf`
and stay as they are, unmanaged. A rule matches by `type` and/or `provider` (regexes) and
optional `where` (regexes on the old values). Defaults: the built-in "Sonar way" gate /
profiles and assignments to them (the generated data does not manage built-ins). For
resources of **another provider** the new code does not use (e.g. an in-house one), one rule
covers all of them - uncomment and adapt the example at the end of the rules file:

```toml
[[forget]]
provider = "artifactory\\.acme\\.example/.*"   # provider address as in the plan
```

That provider must stay installable (mirror + token) until the apply that forgets its
resources: `tofu init` installs it for everything still in the state, even with no
`required_providers` entry left (checked with OpenTofu 1.13.9).

### Taking over from an old setup and dropping its provider

The old state (old code, maybe another provider) under `environments/main`, then:

```bash
rm -f environments/main/imports.tf                                  # the state manages things already
# 1. plan (new code vs old state) -> environments/main/plan.json
mise run moved:generate -- --forget-unmatched                       # moves what pairs, forgets ALL the rest
# 2. plan again -> plan.json: no deletes left; the forgotten objects the new data has are creates now
uv run python -m bootstrap.generate.imports --only-creates environments/main/plan.json   # imports for exactly those
# 3. plan again: moves + forgets + imports (+ idempotent creates), 0 to destroy -> apply
```

`--forget-unmatched` turns every unpaired delete into `removed { destroy = false }` (the
reason is in `moved.md`), so after the apply nothing in the state uses the old provider any
more - remove it from `required_providers` / the mirror then (`tofu providers` must not list
it). Keep it installable until that apply. `--only-creates` writes import blocks only for
what that plan creates; planned creates it does not know are listed as "not covered" in
`imports.csv` - check those before applying (a create of an existing object fails or
duplicates). Without the flags, both tools behave as before.

## Audit trail: `.bootstrap/reports/`

Every tool writes its report here (git-ignored - values may be sensitive), and a copy of each
run to `.bootstrap/reports/history/<UTC time>/`, so earlier runs can be audited later:

| File | From | What |
|---|---|---|
| `match.md` | `transform/match_projects.py` | GitHub ↔ SonarQube: by binding, by key pattern, conflicts, unmatched |
| `config.md` | `generate/config/` | where each project went and why, what is left as is / not managed, permissions that differ, what to check before the apply, secrets to provide |
| `needs_rename.csv` | `generate/config/` | gates / profiles with `/` in the name (their associations are left out) |
| `projects.csv` | `generate/cleanup.py` | one row per project, to decide what to delete or move (`tools/cleanup.py` applies the decisions): folder and why, last analysis and days since, branches, gate, non-default profiles, tags, applications / portfolios, `sof_code` / `service_id`, matched repository, conflict, binding, lines of code, issues, repo archived / last push, `action` / `team` pre-filled with the suggestion (`keep`, `delete`, `move` + `team`, `decide`; rules in the script's docstring): review, then `mise run project:cleanup -- projects.csv`, which refuses `decide` rows |
| `quality_gates.csv` | `generate/cleanup.py` | default, built-in, projects (count + keys), conditions, CaYC status, `same_as` (another gate with the same conditions), `suggested_action` (`keep`, `delete`, `merge` + `merge_into`) |
| `quality_profiles.csv` | `generate/cleanup.py` | language, parent, default, built-in, projects, active / deprecated rules, rules updated, `suggested_action` (`delete` only if unused and no profile inherits from it) |
| `imports.csv` | `generate/imports.py` | every resource of the first apply: `import` (with ID), `idempotent`, `new`, `conflict` |
| `moved.md` | `generate/moved.py` | moved, imported instead of moved, forgotten (with the rule and provider), unmatched |

The plan JSON itself is not copied: it contains attribute values, including sensitive ones. `--dry-run`
prints instead of writing; `--config` takes your own rules file.

## Project permissions and the standard

`generate` takes the **standard groups** from the default permission template
(`platform/conventions.tf` `standard_groups`). Every project whose standard groups have exactly
those permissions gets **nothing written** for them: the factory adds them to every project
(`data_merges`), so changing `standard_groups` changes all those projects at once.

- **The project creator.** If the template grants the project creator permissions (the
  "Project Creators" entry, e.g. `admin`), every project has that user with those
  permissions. They are recognised, not written per project, and stay as they are in
  SonarQube (`config.md` "Left as is").
- **Projects that differ** (an older template, manual changes) are listed in `config.md`.
  `follow_standard_permissions: false` (default) keeps their permissions, written per project
  (`group_roles` / `exclude_standard_groups`). `true` gives them the standard on the next
  apply; `config.md` "Permissions set to the standard" lists every change (`group: current ->
  standard`). Projects whose key contains `:` cannot import permissions (the provider's import
  ID splits on `:`), so there the first apply only *adds* the missing permissions and the
  second removes the extra ones (plan, apply, plan, apply - `plan:csv` shows what is left;
  from the provider source: its create only adds, its update applies the difference - not yet tested).

## Troubleshooting

**`resourceSonarqubeQualityGateProjectAssociationRead: Project '...' not found`** - two causes:

1. **The gate name contains `/`.** The provider (v0.16.30) builds the ID as `<gate>/<project>`
   and splits it on `/`, so "Team A/B" + `PAY:x` reads project `B`. Not fixable by an import ID;
   a created association fails the same way on every later plan. The same split breaks
   **quality profile** associations whose profile name contains `/` (silently: the association
   disappears from the state and is planned again every time). `generate` therefore leaves
   those associations out (they stay as they are in SonarQube) and lists the names in
   **`.bootstrap/reports/needs_rename.csv`** (kind, name, language, suggested name, projects).
   Rename them in SonarQube (UI, or `api/qualitygates/rename` / `api/qualityprofiles/rename`),
   then `fetch` + `generate` again - the associations come back. Then rename the slug in
   `config/` too if you want.
2. **The project does not exist under that key** (deleted or renamed after the fetch). The
   provider fails instead of dropping it. Fetch again shortly before planning; for an
   existing state, `tofu state rm` the project's resources or fix the key.

Other ID formats are safe: main branches (`release/1.0`), bindings (`org/repo`) and links
split only on the first `/`, and project keys cannot contain `/`.

## Settings

| Where | What |
|---|---|
| `bootstrap/bootstrap.yaml` | GitHub host, orgs, property names; `cleanup_after_days`, key pattern, permission set names, ignored groups, `standard_tags`, team defaults, `manage_alm`, skipped settings |
| `.mise.local.toml` | `SONAR_HOST`, `SONAR_TOKEN`, `TF_VAR_sonar_host`, `TF_VAR_sonar_token`, `GH_TOKEN` (optional), `TF_VAR_secured_settings`, `TF_VAR_alm_secrets` |
| `bootstrap/bootstrap.sh` environment | `SETTINGS` (default `bootstrap/bootstrap.yaml`), `FORCE=1`, `NO_GITHUB=1` |
| `CONFIG` in each script / CLI flags | input and output paths, `--workers` (parallel SonarQube requests, default 8) |

## Decommission

When the first apply is done and the state manages everything:

1. `git rm -r bootstrap/` - the code, its tests, `bootstrap.yaml`, the mise tasks.
2. Delete `environments/main/imports.tf`, and `moved.tf` / `moved_imports.tf` once applied.
3. In `pyproject.toml`: drop `"bootstrap"` from `[tool.mypy] files` and the `bootstrap/**` ruff
   lines; in `mise.toml`: the `[task_config]` include (mise ignores a missing file, but it is dead).
4. `rm -rf .bootstrap/` (git-ignored local data; values may be sensitive).
5. `mise run check` and `mise run tools:test` pass.
