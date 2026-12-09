# Quick start: teams

Your project's SonarQube configuration is one file in this repository. To change it, open the issue form or a
pull request; you never need OpenTofu or a SonarQube token.

## Find your project

Your project is `data/projects/<team>/<KEY>.tf`, the key with `:` replaced by `_` (`my-org:billing` is
`my-org_billing.tf`). `<team>` is your service's folder (`s<service_id>`). A project that is not there is
[not onboarded yet](../user-guide/onboarding-and-promotion.md).

## Change it in five minutes

1. Open a new issue in this repository and pick the form **SonarQube project**.
2. Choose the **Action** (`create`, `update`, `rename`, `move`, `delete`, or `team` for a new team folder), the
   team and the project key, and fill in only the fields you want to change. Say why.
3. A maintainer reviews the issue and adds the label `approved-request`. A workflow turns it into a pull request.
4. CI plans the pull request on every environment: `test`, then `main`. The plan summary shows what changes.
5. When the pull request is merged, a reviewer approves the apply for each environment. Your change is live.

Prefer editing the file? Change it in a pull request; the [Project file](../reference/data-files.md#project-file)
lists every field. Run `mise run folders` if you add or delete a file.

## What to read next

- [Request a project](../user-guide/request-a-project.md)
- [Change a project](../user-guide/change-a-project.md): fields, team values, GitHub binding
- [Move, rename or delete a project](../user-guide/move-rename-delete.md)
- [Onboarding and promotion](../user-guide/onboarding-and-promotion.md): projects not managed as code yet
- [Issue form actions](../reference/tools.md#issue): what each action writes
