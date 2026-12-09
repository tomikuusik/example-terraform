# Request a project

A new project is one file. Use the issue form, or add the file in a pull request; CI plans it on every environment and a merge to `main` applies it.

## Add a project

1. Open the GitHub issue form; a maintainer's `approved-request` label turns it into a pull request. Or, by
   hand, create `data/projects/<team>/<KEY>.tf` (`:` becomes `_`) with one `module` block (see
   [Project file](../reference/data-files.md#project-file)) and run `mise run folders`, which adds the key to the folder's `outputs.tf`.
2. Open a pull request: CI plans it in every environment. Merging it to `main` applies it.
