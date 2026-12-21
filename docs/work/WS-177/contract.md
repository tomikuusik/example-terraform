# WS-177 contract: what the bootstrap writes and what OpenTofu reads

The design source is [brief.md](brief.md). This file fixes the interface between `bootstrap/` (Python, GET
requests only) and the Terraform folders. The bootstrap writes JSON files, one team scaffold and `teams.tf`.
It writes no other HCL and never runs OpenTofu.

## Owner decisions (2026-12-21)

- Top-level folders: `data/`, `modules/`, `environments/`, plus `bin/`, `bootstrap/`, `tests/`, `docs/`. No `tools/`.
- `modules/project` is singular and called with `for_each`.
- Only `environments/test` exists: `environments/test/platform` and `environments/test/projects`.
- Tools: the bootstrap only, with three commands: one project, the platform, or all.
- Tracked files may be removed with `git rm`.

## Agent decisions

- OpenTofu stays. Existing SonarQube project keys stay.
- Bootstrap output is JSON only: `data/platform/*.tf` are one-line `jsondecode(file(...))` loaders.
- A project file holds its `key`; the file name is free, so a key with `:` is safe on every file system.
- Imports are static `import` blocks with `for_each` in each root. They read `var.adopt`, which lists what exists
  on that environment's instance. Listed and in the data: imported. In the data only: created.
- Only objects whose create would fail or duplicate are adopted: quality gates, quality profiles, permission
  templates, portfolios, projects, applications. Associations, bindings, settings and grants are re-applied.
- No profile rules (see `quality_profiles.json`).
- No per-project permissions, settings, links, main branch or new code period. No GitHub repository matching.

## Command line

```
sonar-iac-bootstrap platform    --env ENV [--adopt-only]
sonar-iac-bootstrap project KEY --env ENV [--team TEAM] [--adopt-only]
sonar-iac-bootstrap all         --env ENV [--team TEAM] [--adopt-only]
```

- The instance is `SONAR_HOST` with `SONAR_TOKEN`. `--env` names the folder `environments/ENV`, which must exist.
- `all` is `platform`, then every project.
- `--team` is the folder for a project that no team folder holds yet. A project that a team folder holds is
  rewritten in place. `--team` is required when such a new project exists, unless `--adopt-only`.
- `--adopt-only` writes the two adopt files and no data: for a second environment that shares `data/`.
- Fail closed: read everything first, write last. A project that does not exist or that the token cannot read stops
  the run with exit 1, the keys listed, nothing written. A new project without `--team` stops it before any read.
- At the end it prints what it wrote and, under `Left as is`, what the instance has that the data cannot hold.

## Files the bootstrap writes

All JSON is written with `indent=2`, `sort_keys=True` and a final newline. Optional attributes are left out when
they are empty, null or the default.

### `data/platform/generated/quality_gates.json`

Every gate that is not built in.

```json
{"Strict": {"is_default": true, "conditions": {"new_coverage": {"op": "LT", "threshold": "80"}}}}
```

### `data/platform/generated/quality_profiles.json`

Every profile that is not built in: language, then name.

```json
{"java": {"Team Java": {"parent": "Sonar way", "is_default": false, "editors": {"groups": ["g"], "users": ["u"]}}}}
```

The rules of a profile are not exported and not managed (changed on 2026-12-21 after the testbed run: applying a
parent profile's rules again removed rule activations of its grandchildren, and the provider did not see it).

### `data/platform/generated/permission_templates.json`

Every permission template.

```json
{"Default template": {"description": "...", "project_key_pattern": "acme\\..*", "default": true,
  "groups": {"sonar-users": ["codeviewer", "user"]}}}
```

- `default` is true on the default template for projects (qualifier `TRK`) and left out elsewhere.
- `groups` holds only `admin`, `codeviewer`, `issueadmin`, `scan`, `securityhotspotadmin`, `user`. The group
  `Anyone`, grants to users and project-creator grants go under `Left as is`.

### `data/platform/generated/settings.json`

```json
{"settings": {"sonar.a": {"value": "1"}, "sonar.b": {"values": ["x"]}, "sonar.c": {"field_values": [{"k": "v"}]}},
 "secured_settings": ["sonar.auth.github.clientSecret.secured"],
 "new_code_period": {"type": "NUMBER_OF_DAYS", "value": "30"}}
```

- `settings`: the global settings that are set (not inherited), with a key that starts with `sonar.` or
  `provisioning.`. Left out: `sonar.core.id`, `sonar.core.startTime`, `sonar.core.serverBaseURL` (each
  environment root sets it) and `sonar.multi-quality-mode.enabled` (API v2 only).
- `secured_settings`: the keys of the secured settings that are set. The API never returns the values.
- `new_code_period`: `null` when the instance has none.

### `data/projects/generated/portfolios.json` and `applications.json`

`{}` on an edition without them. An application always holds all five attributes, because the projects root
reads each one; a portfolio leaves out what is empty.

```json
{"pf": {"name": "P", "description": "", "visibility": "private", "selection_mode": "MANUAL",
  "regexp": "x", "tags": ["t"], "projects": ["key"], "applications": ["app"]}}
{"app": {"name": "A", "description": "", "visibility": "private", "tags": [], "projects": ["key"]}}
```

### `data/projects/<team>/generated/<slug>.json`

One file per project. `<slug>` is the key with every character outside `A-Za-z0-9._-` replaced by `_`, cut at 200
characters; when that file holds another key, add `-2`, `-3`.

```json
{"key": "acme:billing", "name": "Billing", "visibility": "public", "tags": ["java"],
 "gate": "Strict", "profiles": {"java": "Team Java"},
 "alm": "github", "repo": "acme/billing", "monorepo": true}
```

- Required: `key`, `name`. The rest is optional.
- `visibility` only when `public`. `monorepo` only when true. `summary_comment_enabled` only when false. `tags`
  without the `team-<team>` tag of any team folder, and only tags that match `^[a-z0-9+#.-]+$`.
- `gate` only when the project's gate is not the default, is not built in and has no `/` in its name.
- `profiles` only the profiles that are not the language's default, are not built in and have no `/`.
- `alm` and `repo` only for a GitHub binding whose repository is `<organization>/<repository>`.
- What is left out for these reasons goes under `Left as is`.

### The team folder and `data/projects/teams.tf`

- A team name matches `^[a-z][a-z0-9-]*$` and is not `generated` or `for`.
- A missing team folder is a copy of `data/projects/_template`.
- After a folder is added, rewrite `data/projects/teams.tf` from the folder names (every folder of
  `data/projects` with an `outputs.tf`, except names that start with `_`), sorted, in `tofu fmt` style:

```hcl
module "alpha" {
  source = "./alpha"
}

module "beta-team" {
  source = "./beta-team"
}

locals {
  teams = {
    alpha     = module.alpha.projects
    beta-team = module.beta-team.projects
  }
}
```

With no team: `locals {\n  teams = {}\n}\n`.

### `environments/<env>/platform/adopt.auto.tfvars.json`

What exists on the instance, whether the data holds it or not. Built-in gates and profiles are left out.

```json
{"adopt": {"quality_gates": ["Strict"], "quality_profiles": {"java/Team Java": "<profile key>"},
  "permission_templates": {"Default template": "<template id>"}, "portfolios": ["pf"]}}
```

### `environments/<env>/projects/adopt.auto.tfvars.json`

```json
{"adopt": {"projects": ["acme:billing"], "applications": ["app"]}}
```

- `platform` rewrites the platform file and the `applications` list.
- `project KEY` adds `KEY` to `projects` and keeps the rest.
- `all` rewrites both files.
