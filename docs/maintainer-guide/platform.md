# Gates, profiles, teams and the GitHub integration

The shared objects: quality gates, quality profiles, team folders and the GitHub integration. Each is a data file; after adding one, regenerate the folders and the issue form.

## Add a quality gate, quality profile or team folder

1. Add the file or the folder, one `module` block per file:

   - a gate: `data/quality_gates/<slug>.tf`, `module "<slug>"` with `source = "../../modules/gate"`, `name`,
     `conditions` keyed by metric (`{ new_coverage = { op = "LT", threshold = "80" } }`);
   - a profile: `data/quality_profiles/<language>_<slug>.tf`, `module "<language>_<slug>"` with
     `source = "../../modules/profile"`. Its rules are relative to its parent; a managed parent is a reference:

     ```hcl
     module "java_strict" {
       source     = "../../modules/profile"
       name       = "Strict Java"
       language   = "java"
       parent     = module.java_base.name # or a built-in profile's name, "Sonar way"
       activate   = { "java:S138" = { severity = "MAJOR", params = { max = "100" } }, "java:S1192" = {} }
       deactivate = ["java:S1186"] # parent rules turned off
     }
     ```

   - a team: the folder `data/projects/<team>/`, optionally with a `_team.tf` (see [Project file](../reference/data-files.md#project-file)).
     Or use the issue form with action `team`: it writes the folder and its `_team.tf` from the form's gate,
     profiles, tags and group permissions, and step 2 happens in its pull request.

2. Regenerate the folders' generated files (`outputs.tf`, `variables.tf`, `terraform.tf`, `environments/main/teams.tf`)
   and the issue form dropdowns:

   ```bash
   mise run folders
   mise run issue-form
   ```

## Rename a team folder

No tool does it; it is a manual step. The folder's name is in the address of every project in it
(`module.team_<folder>.module.<project>`), so a plain rename plans a delete of all of them. Instead:

1. `git mv data/projects/OLD data/projects/NEW` (and `environments/<env>/projects/OLD` where the environment has one).
2. `mise run folders` regenerates `environments/main/teams.tf` with the new module call.
3. In `moved_projects.tf` of each environment root that calls the folder, add one block for the whole module call
   (`team_<folder>` is `teams.tf`'s name; an environment's own `main.tf` uses the name it gave the call):

   ```hcl
   moved {
     from = module.team_OLD
     to   = module.team_NEW
   }
   ```

4. Plan each environment: every project must show a move, 0 to destroy. A folder name that is not a valid module
   name part becomes `_` (see `ident`). Delete the block after the apply.

## Add the GitHub integration

The GitHub integration (SonarQube calls it a DevOps Platform integration; the API calls it ALM) is the
GitHub App registration that bindings point to. See
[GitHub integration and bindings](../explanation/architecture.md#github-integration-and-bindings).

1. Add the integration to `alm` in the environment's `terraform.auto.tfvars.json`. The key is the
   integration's key in SonarQube, the *Configuration name* under **Administration > DevOps Platform
   Integrations > GitHub**. It is case-sensitive, and bindings name it, so every environment that has those
   projects uses the same key, each with its own GitHub App details:

   ```json
   "alm": {"my-github": {"url": "https://api.github.com/", "app_id": "123456", "client_id": "Iv1.abc"}}
   ```

   A managed integration without them fails the plan.

2. Set its secrets in `.mise.local.toml`, under the same key:

   ```toml
   TF_VAR_alm_secrets = '{"my-github": {"client_secret": "...", "private_key": "...", "webhook_secret": "..."}}'
   ```

3. Run `mise run issue-form`, then plan and apply.

The provider can't import an integration. If the integration already exists in SonarQube, creating it fails:
delete it in SonarQube before the apply, or adopt it from an existing state with a `moved` block.

Each apply that creates or updates the integration sends its secrets to SonarQube. Placeholder secrets
replace the real ones and break pull request decoration until you apply the real values. A change of
`client_secret` or `private_key` replaces the integration (the provider treats them as force-new); a change
of `webhook_secret` alone updates it.

You can set `alm_secrets` in `environments/main/terraform.tfvars` (or `*.local.tfvars`, passed with
`-var-file`) instead; values there override `TF_VAR_alm_secrets`. Both are git-ignored.

To bind projects to an integration whose secrets you don't have, or that you want to keep as it is in
SonarQube, add it by key only, with no secrets:

```json
"alm": {"my-github": {"managed": false}}
```

OpenTofu then never creates, changes or deletes it, and bindings may name it; a binding's apply fails if
the integration doesn't exist in SonarQube. To manage it later, replace the entry with its
`url`, `app_id` and `client_id` (the create fails while it exists, as above). The reverse, `managed = false` on a managed
integration, deletes it in SonarQube unless you first run
`tofu state rm 'module.platform.sonarqube_alm_github.this["my-github"]'`.
