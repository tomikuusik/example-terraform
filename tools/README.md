# tools/

Scripts grouped by what they do. Each is run as a module from the repository root
(`uv run python -m tools.<group>.<name> --help`), has a `CONFIG` block at the top with its
defaults (CLI flags override them), and the ones with real logic have a `--self-test`.
They talk to each other only through files, so every step can be run, inspected and
re-run on its own.

**Strictly read-only.** SonarQube and GitHub are only read. The SonarQube client uses
`lib/common.py`'s `ReadOnlySession`, which refuses every HTTP method but GET / HEAD
(`lib.common --self-test` checks it); GitHub is read with `gh api --method GET` and no
request body (`fetch.github --self-test` checks the command). No script runs `tofu`; `generate/imports.py` only
reads a plan JSON you produced. The only writes are local files: `.bootstrap/`, `config/`,
`projects/`, `schemas/`, the issue form, `environments/main/terraform.auto.tfvars.json` and
`environments/main/imports.tf`.

| Group | Rule |
|---|---|
| `fetch/` | **only grab raw data** from an API and write it unchanged - no interpretation |
| `transform/` | raw data → derived data (`.bootstrap/derived/`), offline |
| `generate/` | raw / derived data → files of this repository, offline |
| `ci/` | used by GitHub Actions |
| `lib/` | shared code, no scripts |

| Script | Reads | Writes |
|---|---|---|
| `fetch/sonarqube.py` | SonarQube Web API (read-only) | `.bootstrap/raw/sonarqube/*.json` |
| `fetch/github.py` | `gh api --method GET --paginate orgs/<org>/properties/values` (read-only) | `.bootstrap/raw/github/<org>.json` |
| `transform/github_properties.py` | `.bootstrap/raw/github/` | `.bootstrap/derived/github_properties.json` (`<org>:<repo>` → `sof_code`, `service_id`) |
| `transform/match_projects.py` | raw SonarQube projects + GitHub properties | `.bootstrap/derived/project_properties.json`, `.bootstrap/reports/match.md` |
| `generate/config.py` | raw SonarQube + project properties + `bootstrap.yaml` | `config/`, `projects/`, `environments/main/terraform.auto.tfvars.json`, `.bootstrap/reports/config.md` |
| `generate/schemas.py` | `config/`, `projects/` | `schemas/`, `.github/ISSUE_TEMPLATE/sonarqube-project.yml` |
| `generate/imports.py` | **your** `environments/main/plan.json` + raw SonarQube | `environments/main/imports.tf` |
| `ci/issue_to_project.py` | parsed issue form (`$ISSUE_JSON`) | `projects/<team>/<KEY>.yaml` |
| `lib/common.py` | - | YAML in/out, dotenv, read-only SonarQube API client |
| `lib/sonar_ids.py` | - | provider import ID formats, what can safely be created instead |
| `bootstrap.sh` | wrapper: `fetch`, `transform`, `generate`, `imports`, `all` (= fetch + transform + generate); prints the tofu commands, never runs them | - |

```bash
mise run bootstrap -- all       # = tools/bootstrap.sh all
mise run tools:test             # every --self-test (no SonarQube or GitHub needed)
```

## Bootstrapping, step by step

Run everything through mise (`mise run bootstrap -- <step>`, `mise run tools:test`): it loads
the variables from `.mise.local.toml` - see the table in the [README](../README.md#what-to-set-in-miselocaltoml).
Scripts never read a dotenv file; run directly, they need the variables exported.

1. **`fetch`** - `SONAR_HOST` / `SONAR_TOKEN` from the environment (admin token with Browse on every
   project; unreadable projects are listed in `unreadable.json` and stop `generate`, because
   every project must be imported). Also records each project's last analysis date and the
   fetch time. GitHub is read with `gh api` (your `gh auth login`, or `GH_TOKEN`); orgs and
   host from `bootstrap.yaml`.
2. **`transform`** - which GitHub custom property holds `sof_code` / `service_id` is set in
   `bootstrap.yaml` (`github.properties`). Which project belongs to which repository:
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
   (it never deletes). `reports/config.md` lists why each project landed in `_cleanup` /
   `_conflict` / `_unowned`, what stays unmanaged and which secrets you must provide.
4. **Plan - by hand.** In `environments/main`: `mise exec -- tofu init`,
   `mise exec -- tofu plan -out=plan.tfplan`, `mise exec -- tofu show -json plan.tfplan > plan.json`.
   Against an empty state, everything is a create.
5. **`imports`** - reads that `plan.json` (`PLAN=...` for another path); for every planned
   create, `generate/imports.py` decides:

   | Class | Meaning |
   |---|---|
   | import | exists and the provider can import it → `import` block |
   | idempotent | exists, cannot be imported (e.g. permissions on keys with `:`, rule activations), but creating it only re-applies the same state |
   | new | not in SonarQube - a normal create (also every project added later) |
   | conflict | exists, cannot be imported, create would fail → exit 1 (GitHub integration with `manage_alm: true`) |

   Plan again by hand. Expected result: **0 to destroy**; updates only where the importer does
   not read a value back (project settings, custom rule params), for tags derived from
   `sof_code` / `service_id`, and for secured settings (written from `TF_VAR_secured_settings`).

Re-running any step is safe: `imports` keeps the import blocks it wrote before, `generate`
overwrites file by file with `FORCE=1`. After the first apply, delete
`environments/main/imports.tf`.

## Settings

| Where | What |
|---|---|
| `bootstrap.yaml` | GitHub host, orgs, property names; `cleanup_after_days`, key pattern, permission set names, ignored groups, `standard_tags`, team defaults, `manage_alm`, skipped settings |
| `.mise.local.toml` | `SONAR_HOST`, `SONAR_TOKEN`, `TF_VAR_sonar_host`, `TF_VAR_sonar_token`, `GH_TOKEN` (optional), `TF_VAR_secured_settings`, `TF_VAR_alm_secrets` |
| `tools/bootstrap.sh` environment | `SETTINGS` (default `bootstrap.yaml`), `PLAN` (default `environments/main/plan.json`), `FORCE=1`, `NO_GITHUB=1` |
| `CONFIG` in each script / CLI flags | input and output paths, `--workers` (parallel SonarQube requests, default 8) |
