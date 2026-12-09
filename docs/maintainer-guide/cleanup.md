# Clean up projects

Sort out what the bootstrap could not place, and find what could be deleted.

## Sort out `_cleanup`, `_conflict` and `_unowned`

After the bootstrap, these folders hold the projects that need a decision. `.bootstrap/main/reports/config.md`
says why each project landed there.

- To keep a project, move it into its `s<service_id>/` folder with a `move` row in the CSV below, or the issue
  form's `move` ([Move a project to another team](../user-guide/move-rename-delete.md#move-a-project-to-another-team)). Moving the file by hand
  plans a delete.
- To remove a project, follow [Delete a project](../user-guide/move-rename-delete.md#delete-a-project).
- To decide many at once, fill in `.bootstrap/main/reports/projects.csv` and run
  `mise run project:cleanup -- .bootstrap/main/reports/projects.csv`.

## Find what could be deleted

```bash
mise run cleanup:candidates                    # unused gates and profiles, identical gates
mise run cleanup:candidates -- --usage FILE    # also stale projects and projects without a file
```

The tool writes `.reports/candidates.json`. It only suggests: check each candidate, then delete it by hand.
To keep a project, gate or profile off the list, add `cleanup_exempt = "<reason> until <YYYY-MM-DD>"` to its
module block. For the rules and the `--usage` format, see [Tools reference](../reference/tools.md#cleanupcandidates).

On GitHub, the `cleanup-scan` workflow runs this every Monday with `--usage`, and keeps one issue labelled
`cleanup-candidate` per candidate. It needs the repository variable `SONAR_HOST` and the secret
`SONAR_READ_TOKEN`, a token with *Administer System*. The workflow only reads SonarQube. To act on a
candidate, add the `approved-cleanup` label to its issue: the `cleanup-to-pr` workflow opens a pull request
that deletes it, or merges a duplicate gate into its `merge_into`. See
[Tools reference](../reference/tools.md#approve-cleanup).
