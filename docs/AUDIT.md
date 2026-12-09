# Audit: what could be deleted

How to find projects, quality gates, quality profiles and permission templates that are no longer needed,
and how to remove them with the tools that exist today. Open work is in [BACKLOG.md](BACKLOG.md).

## Finding candidates

```bash
mise run cleanup:candidates                         # gates / profiles, from the data files only
mise run cleanup:candidates -- --usage usage.json   # + projects, from SonarQube's project list
```

Writes `.reports/candidates.json` (`candidates`, `exempt`). A suggestion, never a decision. Rules:
[tools/README.md](../tools/README.md) (`cleanup:candidates`).

| Kind | Rule | Source |
|---|---|---|
| gate | `unused`: no project's `quality_gate` (its own or its team's `local.team`) refers to it, not `is_default` | data files |
| gate | `duplicate`: same conditions as another gate, `merge_into` = the default, else most used, else first module name | data files |
| profile | `unused`: no project uses it, not a default, no profile's `parent` | data files |
| project | `never_analyzed`, `stale` (no analysis for 180 days), `empty` (0 lines of code) | `--usage` |
| project | `unmanaged`: in SonarQube, no project file | `--usage` |

- **Usage is complete only if every SonarQube project has a file.** An `unmanaged` project's gate / profile is not
  counted: give it a file, or delete it, before deleting a gate or profile.
- **`/` in a gate / profile name:** never a candidate. The provider cannot associate it, so the files do not show
  who uses it. Rename it in SonarQube first.
- **Exemption:** `cleanup_exempt = "<reason> until <YYYY-MM-DD>"` in a project, gate or profile module block keeps it in
  `exempt` through that date, then it is a candidate again with the reason in its evidence.
- **`never_analyzed`** is listed at once: the API gives no creation date, so a project created through a PR shows
  up until its first analysis.
- **Extra project folders** are found only at `environments/<env>/projects/`. Projects kept elsewhere are not
  counted, which can list a gate as unused wrongly. So are projects that name a gate or profile by anything but
  `var.gates.<module>.name` / `var.profiles.<module>.name`.

### The usage file

A JSON list of `{key, name?, lastAnalysisDate?, ncloc?}`: `api/projects/search` (paged, `ps=500`) joined with
`api/measures/search?metricKeys=ncloc` (100 keys per call): `.github/scripts/sonar-usage.sh`.

**The token needs *Administer System*.** `api/projects/search` refuses anything less. A Browse-only token can call
`api/components/search_projects`, but that lists only the projects the token can browse, so stale and unmanaged
projects are silently missed.

## Cleaning up, per kind

Nothing deletes automatically: no tool writes to SonarQube or runs OpenTofu. Before every apply, read
`mise run plan:csv` (the risky rows - delete, replace, forget - come first).

### Projects

```bash
jq -r '["key","action"], (.candidates[] | select(.kind=="project" and .rule!="unmanaged")
       | [(.id|ltrimstr("project:")), "delete"]) | @csv' .reports/candidates.json > decisions.csv
# review: set rows to keep
mise run project:cleanup -- decisions.csv
```

`project:cleanup` deletes the files and the keys in applications / portfolios, writes a `removed` block per project
into its team folder's `moved.tf`, rewrites the folders' generated files, and lists the projects in
`.reports/delete_in_sonarqube.csv`. Plan and apply every environment (each forgets the projects), then delete them
in SonarQube by hand: OpenTofu never deletes a project.
An `unmanaged` project has no file: delete it in SonarQube, or give it a file.

### Gates (`unused`)

```bash
jq -r '.candidates[] | select(.kind=="gate" and .rule=="unused") | .file' .reports/candidates.json | xargs rm
mise run folders
mise run issue-form
```

The only kind removed end to end: the apply deletes the gates in SonarQube (`bin/project-guard` guards projects
and profiles only).

### Gates (`duplicate`)

Two passes:

1. Point every use at `merge_into`: `var.gates.<gate>.name` in project files and `_team.tf`. The
   `approved-cleanup` label does it for one gate (`tools/approve_cleanup.py`, tested); for all of them:

   ```bash
   jq -r '.candidates[] | select(.rule=="duplicate") | "\(.id|ltrimstr("gate:")) \(.merge_into)"' .reports/candidates.json |
   while read -r g t; do
     grep -rlE "\bvar\.gates\.$g\.name\b" data/projects environments --include='*.tf' |
       xargs -r sed -i -E "s/\bvar\.gates\.$g\.name\b/var.gates.$t.name/g"
   done
   ```

   Check `git diff` before committing (the loop was tried once on sample files, not tested in CI).
2. Run `cleanup:candidates` again: the merged gates are now `unused`; delete them as above. One apply moves the
   projects to the kept gate and deletes the duplicates.

Not seen: a gate identical to a **built-in** one (*Sonar way* is not in the data files; the bootstrap's report did
see those), and gates with `/` in the name. Profiles are never compared: their files hold rules relative to the parent, so two files can differ for
identical profiles (that needs `api/qualityprofiles/compare`).

### Profiles (`unused`)

1. Delete its file, append its `removed { from = module.<module>  lifecycle { destroy = false } }` block to
   `data/quality_profiles/moved.tf`, then run `mise run folders` and `mise run issue-form`. The `approved-cleanup`
   label does this for one profile.
2. Plan and apply every environment: the profile, its editor grants and rules are forgotten, not destroyed.
3. Delete the profile in SonarQube by hand.

## Permission templates

Only the **default project template** is managed (`modules/platform/main.tf`): the template, its default flag
for projects, and one grant per standard group. Everything else on it (user grants, `ignore_groups`, the project
creator grants, a `projectKeyPattern`) and every other template is left as is; the bootstrap lists each under
"Not managed".

**Recommendation: do not model the other templates; retire them in SonarQube.** Project permissions are already
code (each file's `group_roles` / `user_roles` plus the standard groups). A template acts once, when a project is
created; SonarQube then forgets which one it applied. The default template is managed because it covers the gap
before the first apply and projects created outside this repository (a scanner's first analysis). Another
template is a second source of grants that only acts at creation, and what it grants is not in the files.

- **A template with a `projectKeyPattern` (e.g. `.*`)** is applied instead of the default to every new project
  whose key matches. The managed default then never takes effect; the new projects get that template's groups
  (a group no project file names likely keeps its access unnoticed - not checked against the provider), and if it
  grants no Browse (`user`), the token's user may lose Browse on them. Remove the pattern, or the template, once
  its groups are covered by the standard groups or the project files.
- **Templates without a pattern** do nothing unless someone applies them by hand (Project Settings → Permissions
  → Apply template). Check that nobody does, then delete them.
- `cleanup:candidates` does not list templates: their list is not in the data files.

## Suggestions (not done)

| What | Where |
|---|---|
| Weekly scan: fetch the usage file, one issue per candidate | SQ-44 |
| `approved-cleanup` label on an issue → decommission PR | SQ-45 |
| Gate merge as a PR | SQ-46 |
| `project:cleanup` actions for gates and profiles: delete their files, write the profile's `removed` block | not filed |
| `project:cleanup` `merge` action: repoint a duplicate gate's uses to `merge_into`, list the `project_overrides` to edit | not filed (the non-GitHub half of SQ-46) |
| `--usage` also reports non-default templates and any template with a `projectKeyPattern` | not filed |
| Duplicate profiles via `api/qualityprofiles/compare` in the usage file | not filed |
| Duplicates of built-in gates: the built-in gates' conditions in the usage file | not filed |
