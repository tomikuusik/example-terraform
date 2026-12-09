# Run, check and retire the bootstrap

Run against the testbed, check what the fetch read, rerun one step, try settings offline, and delete the bootstrap when it is done.

## Bootstrap against the testbed

`../sonarqube-iac-testbed` runs a throwaway SonarQube with messy fake data
(`localhost:9110`, login `admin` / `admin`). It writes fake GitHub custom properties to
`seed/out/github/<org>.json`: the body of `GET /orgs/{org}/properties/values`, with property names
`sof_code` and `service_id`. It doesn't know this repository; this branch only uses its instance, its
credentials and those files.

Don't reset or reseed the instance while someone else uses it. From this repository, on `experiment`:

1. Create a throwaway worktree, so the 2000+ generated project files, `imports.tf` and the state never reach
   a commit. Use `--detach`, because `experiment` is already checked out here:

   ```bash
   git worktree add --detach ../iac-live experiment && cd ../iac-live
   ```

2. Connect with `bootstrap/testbed.sh` (needs `curl` and `jq`; re-runnable; about 2 minutes). On the instance,
   it creates a token and, through a group `iac-bootstrap`, gives `admin` *Browse* on every private project,
   which `fetch` needs and the testbed doesn't grant. Locally, it writes `.mise.local.toml` (from the example
   if missing; other values kept), with `SETTINGS` pointing at `.bootstrap/settings.yaml`, which ignores
   that group. It also copies the fake GitHub files to `.bootstrap/main/raw/github/`. Keep the example's fake
   `TF_VAR_secured_settings`: the testbed's one secured setting is that key.

3. Bootstrap as in the tutorial, but don't fetch GitHub, because the files are in place.
   `unreadable.json` must be `[]`:

   ```bash
   NO_GITHUB=1 mise run bootstrap -- fetch
   mise run bootstrap -- transform
   FORCE=1 mise run bootstrap -- generate
   ```

   The projects are never scanned, so every project lands in `data/projects/_cleanup/`.

4. Plan and apply as in the tutorial, and compare with what `generate` printed: `mise run plan:csv`. The plan
   takes about 7 minutes. It must show 0 to destroy, and only the expected updates.

5. Day 2, once per seed: `(cd ../sonarqube-iac-testbed && mise run seed -- --drift)`, then plan again.

When you're done, remove the worktree and its state: `cd - && git worktree remove --force ../iac-live`.

Settings that the testbed run uses live in `.bootstrap/settings.yaml`, not `bootstrap/bootstrap.yaml`.

## Check what the fetch read

The raw data is plain JSON in `.bootstrap/main/raw/sonarqube/`. `projects.json` is a list with one object per
project. Examples:

```bash
# projects with a binding, and per DevOps platform
jq '[.[] | select(.binding != null)] | length' .bootstrap/main/raw/sonarqube/projects.json
jq -r '[.[] | .binding.alm // "none"] | group_by(.) | map("\(.[0]): \(length)")[]' .bootstrap/main/raw/sonarqube/projects.json

# one project's binding
jq '.[] | select(.key == "PROJECT_KEY") | .binding' .bootstrap/main/raw/sonarqube/projects.json

# the GitHub integration keys
jq -r '.github[].key' .bootstrap/main/raw/sonarqube/alm.json

# gates and profiles, and how many are built in (built-ins get no file)
jq '[length, (map(select(.isBuiltIn)) | length)]' .bootstrap/main/raw/sonarqube/quality_gates.json
jq '[length, (map(select(.isBuiltIn)) | length)]' .bootstrap/main/raw/sonarqube/quality_profiles.json
```

A GitHub binding looks like `{"key": "<integration key>", "alm": "github", "repository": "my-org/my-repo", …}`.
`binding.key` is the integration key.

## Rerun a step

Each step reads only files, so you can rerun any step on its own:

| You changed | Rerun |
|---|---|
| SonarQube or GitHub (new projects, bindings, properties), the token, `github.host`, `github.orgs` | `fetch`, `transform`, `FORCE=1 … generate` |
| `github.properties`, `github.match` | `transform`, `FORCE=1 … generate` |
| Any other setting, including `manage_alm` and `add_matched_bindings` | `FORCE=1 … generate` |

`FORCE=1` overwrites data files one by one, so hand edits to generated files are lost. Commit or back them up
first, and diff afterwards. Without `FORCE=1`, only what is not on disk yet is written. `generate` never deletes a file; files it didn't write in this run are listed under
"Stale files" in `config.md`.

## Try settings offline

To try settings without touching the repository, run every step after `fetch` on a raw snapshot in a temp
directory:

```bash
mise run bootstrap:try -- SNAPSHOT_DIR [SETTINGS_FILE]
```

`SNAPSHOT_DIR` holds `sonarqube/` and, optionally, `github/`, as `fetch` writes them. The run fails if any
project of the snapshot doesn't get exactly one file. After a refactor, compare two runs' `OUT=` folders with
`diff -r`.

## Decommission the bootstrap

When the first apply is done and the state manages everything:

1. `git rm -r bootstrap/`: the package `sonar_iac_bootstrap`, its tests, `bootstrap.yaml` and the mise tasks.
2. Delete `environments/main/imports.tf`, and `moved.tf` and `moved_imports.tf` once applied.
3. In `pyproject.toml`, drop the `sonar-iac-bootstrap` script, the `bootstrap/…` entries of the wheel's `packages`,
   `[tool.mypy] files` and `mypy_path` and pytest's `testpaths`, and the `bootstrap/**` ruff lines; then `uv lock`. In
   `mise.toml`, drop the `[task_config]` include: mise ignores a missing file, but the line is dead.
4. `rm -rf .bootstrap/`. It is git-ignored local data, and its values may be sensitive.
5. Run `mise run check` and `mise run tools:test`. Both must pass.
