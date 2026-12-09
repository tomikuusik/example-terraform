# Change a project

Your project's settings, permissions, tags, links, gate and profiles are fields of its file ([Project file](../reference/data-files.md#project-file)). Change them with the issue form's `update`, or edit the file in a pull request.

## Edit the project file

1. Open `data/projects/<team>/<KEY>.tf` (the key with `:` as `_`). Change the fields you need; the
   [Project file](../reference/data-files.md#project-file) shows every field, and `modules/project/variables.tf` is
   the complete definition with its checks.
2. A field written `local.team.<field>`, or `merge(local.team.<field>, { … })` / `concat(…)`, takes the team's value
   from `_team.tf`, with your own entries over it. Remove the `local.team` part to stop following the team.
   Which value wins: [Precedence](../explanation/architecture.md#precedence).
3. Open a pull request. CI plans it on `test` and `prod`; read the plan summary, then merge.

The issue form's `update` does the same without editing HCL: the fields you fill replace the file's
([what each action writes](../reference/tools.md#issue)). It rewrites the whole block, so comments in the file are lost.

A project's `name` is set at creation only: rename it in the UI ([Limits](../reference/limits.md)).

## Bind a project to a GitHub repository

A binding links a project to a repository, so SonarQube decorates its pull requests. Bindings need
Developer edition or higher. Nothing checks the edition: on Community Build, a binding fails the apply.

1. Make sure the GitHub integration is in `alm` in `environments/base.tfvars.json` (or the environment's file), managed or key-only. See
   [Add the GitHub integration](../maintainer-guide/platform.md#add-the-github-integration).
2. Add a `binding` to the project's module block:

   ```hcl
   binding = {
     alm                     = "my-github"      # key in alm (platform data)
     repository              = "my-org/billing" # <org>/<repo>
     monorepo                = false            # true: several projects share the repository
     summary_comment_enabled = true             # optional
   }
   ```

3. Plan and apply. The plan creates `sonarqube_github_binding.this[0]` in the project's module.

To change a binding, edit its fields. The plan may replace the binding, which changes only the link, not the
project. To remove a binding, delete the `binding` block; the project stays.

## Remove a user who leaves

Remove their `user_roles` entries in the same change that deactivates them. SonarQube drops a deactivated
user's grants, so otherwise the plan creates them again and the apply fails with `User with login '...' is
not found`.
