# Move, rename or delete a project

Each of these changes the project's address in OpenTofu, so use the issue form or the tool: they write the `moved` or `removed` block that keeps the plan at 0 to destroy. Never only move or delete the file.

## Move a project to another team

Use the issue form with action `move` and the new team, or a `move` row in a `project:cleanup` CSV. The
project's address includes its team folder, so the tool writes a `moved` block into `moved_projects.tf` of
each environment that calls both folders; the plan shows a move, 0 to destroy. The old team's values are
written into the file; the new team's `_team.tf` values apply on top. Moving the file by hand plans a delete,
which `bin/tofu-plan` and `bin/tofu-apply` refuse (`bin/project-guard`); `prevent_destroy` does not stop it, because
it goes with the module block.

## Rename a project key

Run the following command, or use the issue form with action `rename`:

```bash
mise run project:rename -- OLD_KEY NEW_KEY
```

The tool changes the file and its name, updates the applications and portfolios that list the key, and adds
a `moved` block to the team folder's `moved.tf`. The provider renames the key in place; permissions, links and
associations attached to the project are recreated. For details, see
[Tools reference](../reference/tools.md#projectrename).

## Delete a project

OpenTofu forgets the project and it stays in SonarQube, with its history.

1. Use the issue form with action `delete`. It deletes the file and the key in applications and portfolios, and
   appends to the team folder's `moved.tf`:

   ```hcl
   removed {
     from = module.<module>
     lifecycle {
       destroy = false
     }
   }
   ```

   By hand: the same three edits, then `mise run folders`.
2. Plan and apply each environment as for any change (`bin/tofu-plan`, `bin/tofu-apply`): the plan shows
   `1 to forget, 0 to destroy`. No state command is needed.
3. Optional: delete the project in SonarQube.

Keep the `removed` block: a project created later in the folder gets another module name (the tools choose one).
Deleting only the file plans a destroy of the project: its `prevent_destroy` goes with the module block, and only
`bin/project-guard` stops that plan. To process many projects at once, use
`mise run project:cleanup -- decisions.csv`. See [Tools reference](../reference/tools.md#projectcleanup).
